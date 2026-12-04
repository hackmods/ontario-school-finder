// Merge researchers' board AP/IB lists (docs/board-info-briefs/program-lists.md) into site/board-info/<board>.json.
//   node scripts/merge-program-lists.mjs <folder of researcher files> [--dry] [--skip B66206,B66176]
// Takes "ap"/"ib" lists from files whose outcome is "listed" and puts them in the board file's school_programs,
// replacing a list with the same program and url (so running it again is safe). Every school number must belong to
// that board (site/data/boards). Review each list against the board's page first; --skip leaves a board out.
// Afterwards: node scripts/program-sources-rows.mjs <folder> prints the table for docs/program-sources.md.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const [dir, ...rest] = process.argv.slice(2);
if (!dir) {
  console.error("usage: node scripts/merge-program-lists.mjs <folder> [--dry] [--skip B66206,...]");
  process.exit(1);
}
const dry = rest.includes("--dry");
const skip = new Set(rest.includes("--skip") ? (rest[rest.indexOf("--skip") + 1] || "").split(",").filter(Boolean) : []);
const out = [];
for (const f of fs.readdirSync(dir).filter((f) => /^B\d{5}\.json$/.test(f)).sort()) {
  const j = JSON.parse(fs.readFileSync(path.join(dir, f), "utf8"));
  if (j.outcome !== "listed" || skip.has(j.board)) {
    out.push(`${j.board} ${j.outcome}${skip.has(j.board) ? " (skipped)" : ""}`);
    continue;
  }
  const bf = path.join(ROOT, "site", "board-info", `${j.board}.json`);
  if (!fs.existsSync(bf)) throw new Error(`${j.board}: no board records file (site/board-info/${j.board}.json)`);
  const text = fs.readFileSync(bf, "utf8");
  const b = JSON.parse(text);
  const own = new Set(JSON.parse(fs.readFileSync(path.join(ROOT, "site", "data", "boards", `${j.board.toLowerCase()}.json`), "utf8")).schools);
  const incoming = j.school_programs || [];
  const lists = (b.school_programs || []).filter((l) => !incoming.some((n) => n.program === l.program && n.url === l.url));
  for (const l of incoming) {
    if (!["ap", "ib"].includes(l.program)) throw new Error(`${j.board}: program ${l.program} (only ap and ib are merged here)`);
    if (!l.url?.startsWith("https://") || !/^\d{4}-\d{2}-\d{2}$/.test(l.verified || "") || !l.title) throw new Error(`${j.board}: a list needs title, https url and verified date`);
    for (const id of Object.keys(l.schools || {})) if (!own.has(id)) throw new Error(`${j.board}: ${id} is not a school of this board`);
    lists.push({ program: l.program, title: l.title, url: l.url, verified: l.verified, schools: l.schools });
  }
  // same key order as the hand-written files: school_programs right after records
  const ordered = {};
  for (const k of Object.keys(b)) {
    if (k === "school_programs") continue;
    ordered[k] = b[k];
    if (k === "records") ordered.school_programs = lists;
  }
  if (!("school_programs" in ordered)) ordered.school_programs = lists;
  if (!dry) fs.writeFileSync(bf, JSON.stringify(ordered, null, 2) + (text.endsWith("\n") ? "\n" : ""));
  out.push(`${j.board} listed: ${incoming.map((l) => `${l.program} ${Object.keys(l.schools).length}`).join(", ")}${dry ? " (dry run)" : ""}`);
}
console.log(out.join("\n"));
