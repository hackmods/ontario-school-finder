// Merge two independent readings of universities' undergraduate program lists (docs/PLAYBOOK.md, "Undergraduate program lists").
//   node scripts/merge-degree-lists.mjs <first folder> <second folder> <resolved.json> [--write]
// Each folder holds <id>.json: {id, status, list_url, read, programs: [{name, credential, url, lang}]}.
// resolved.json settles every difference after a third look: {"<id>": {"use": "first"|"second", "why": "…"}} for a whole list, or
//   {"<id>": {"drop": ["name", …], "set": {"name": {"credential": "…", "url": "…"}}, "why": "…"}} for rows, or
//   {"<id>": {"reason": "refused"|"no-list", "list_url": "https://…", "why": "…"}} for a school with no list.
// Without --write it only prints what still differs. It refuses to write while anything does.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const [first, second, resolvedFile] = process.argv.slice(2);
const write = process.argv.includes("--write");
const read = (f) => JSON.parse(fs.readFileSync(f, "utf8"));
const maybe = (f) => (fs.existsSync(f) ? read(f) : null);
const resolved = maybe(resolvedFile) || {};
const universities = read(path.join(ROOT, "site/post-secondary/institutions.json")).institutions.filter((i) => i.type === "university");
const clean = (s) => (s == null ? null : s.normalize("NFC").replace(/[\s ]+/g, " ").trim() || null);
const link = (u) => (u ? u.replace(/#.*$/, "").replace(/\/$/, "").replace(/^https:\/\/www\./, "https://") : null);
const tidy = (rows) => {
  const seen = new Set();
  return (rows || []).map((r) => ({ name: clean(r.name), ...(r.name_fr ? { name_fr: clean(r.name_fr) } : {}), credential: clean(r.credential), url: r.url || null, lang: r.lang || "en" }))
    .filter((r) => { const k = JSON.stringify([r.name, r.credential, r.url]); return !seen.has(k) && seen.add(k); });
};
const key = (r) => JSON.stringify([r.name.toLowerCase(), (r.credential || "").toLowerCase(), link(r.url)]);
let open = 0;
for (const { id } of universities) {
  const a = maybe(path.join(first, id + ".json")), b = maybe(path.join(second, id + ".json")), fix = resolved[id] || {};
  if (fix.reason) {
    const data = { id, reason: fix.reason, list_url: fix.list_url, read: fix.read || a?.read || b?.read, checked_on: fix.read || b?.read || a?.read, read_by: "", checked_by: "", programs: [] };
    if (write) save(id, data);
    console.log(`${id}: no list (${fix.reason})`);
    continue;
  }
  if (!a || !b) { console.log(`${id}: waiting for ${!a ? "the first" : ""}${!a && !b ? " and " : ""}${!b ? "the second" : ""} reading`); open++; continue; }
  let A = tidy(a.programs), B = tidy(b.programs);
  if (fix.use) A = B = fix.use === "first" ? A : B;
  const change = (rows) => rows.filter((r) => !(fix.drop || []).includes(r.name)).map((r) => ({ ...r, ...(fix.set?.[r.name] || {}) }));
  A = change(A); B = change(B);
  const ka = new Set(A.map(key)), kb = new Set(B.map(key));
  const onlyA = A.filter((r) => !kb.has(key(r))), onlyB = B.filter((r) => !ka.has(key(r)));
  if (!A.length || a.status !== "complete" || b.status !== "complete" || onlyA.length || onlyB.length) {
    open++;
    console.log(`${id}: first ${A.length} (${a.status}), second ${B.length} (${b.status}); only first ${onlyA.length}, only second ${onlyB.length}`);
    if (process.argv.includes("--show")) for (const [n, rows] of [["1", onlyA], ["2", onlyB]]) for (const r of rows.slice(0, 12)) console.log(`   ${n} ${r.name} | ${r.credential} | ${r.url}`);
    if (!fix.accept) continue;
  }
  console.log(`${id}: ${A.length} agreed${fix.why ? " (" + fix.why + ")" : ""}`);
  if (write) save(id, { id, reason: null, list_url: a.list_url, read: a.read, checked_on: b.read, read_by: `agent (first reader, ${a.read})`, checked_by: `agent (second reader, ${b.read})`, programs: A });
}
function save(id, data) {
  if (open) return;
  const { programs, ...head } = data;
  const dir = path.join(ROOT, "site/post-secondary/degree-programs");
  fs.mkdirSync(dir, { recursive: true });
  const top = Object.entries(head).map(([k, v]) => ` ${JSON.stringify(k)}: ${JSON.stringify(v)},`).join("\n");
  fs.writeFileSync(path.join(dir, id + ".json"), `{\n${top}\n "programs": [${programs.length ? "\n  " + programs.map((r) => JSON.stringify(r)).join(",\n  ") + "\n " : ""}]\n}\n`);
}
console.log(open ? `\n${open} universities still differ or wait.` : write ? "\nWritten." : "\nEverything agrees.");
process.exitCode = open ? 1 : 0;
