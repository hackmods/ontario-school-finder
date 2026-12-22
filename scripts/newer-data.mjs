// Has Ontario published a newer file than the ones this site uses?
//   node scripts/newer-data.mjs
// For each Ontario Data Catalogue dataset in pipeline/sources.py it lists the English files added or changed after the
// newest one we use. A changed file at an address we already use is listed as "changed": rerun the pipeline for it.
// It only looks; pipeline/sources.py decides what is used. Run it monthly.
import fs from "node:fs";

const source = fs.readFileSync("pipeline/sources.py", "utf8");
const ids = [...new Set([...source.matchAll(/"ckan_id": "([^"]+)"/g)].map((m) => m[1]))];
const used = new Map([...source.matchAll(/resource\/([0-9a-f-]{36})/g)].map((m) => [m[1], true]));
for (const m of source.matchAll(/\.format\("([0-9a-f-]{36})"/g)) used.set(m[1], true);
const seen = fs.existsSync("site/data/meta.json") ? JSON.parse(fs.readFileSync("site/data/meta.json", "utf8")).generated || "" : "";
let any = 0;
for (const id of ids) {
  const r = await fetch(`https://data.ontario.ca/api/3/action/package_show?id=${id}`, { headers: { "User-Agent": "ontario-school-finder data check" }, signal: AbortSignal.timeout(20000) }).catch((e) => ({ ok: false, status: e.name }));
  if (!r.ok) { console.log(`${id}: could not look (${r.status})`); continue; }
  const files = (await r.json()).result.resources.map((x) => ({ id: x.id, name: x.name || x.url.split("/").pop(), on: (x.last_modified || x.created || "").slice(0, 10), format: x.format, language: x.language || "", url: x.url, used: used.has(x.id) || source.includes(x.url) }));
  const ours = files.filter((f) => f.used).map((f) => f.on).sort().pop();
  const news = files.filter((f) => !f.used && f.on > (ours || "9999") && !/french/i.test(f.language)).concat(files.filter((f) => f.used && seen && f.on > seen.slice(0, 10)).map((f) => ({ ...f, changed: true })));
  if (!ours) console.log(`${id}: none of its files is used by address`);
  for (const f of news) { any++; console.log(`${id}: ${f.changed ? "changed" : "newer"} ${f.on} ${f.format} ${f.name}\n    ${f.url}`); }
  await new Promise((r) => setTimeout(r, 1000));
}
console.log(any ? `${any} files to look at` : "Nothing newer.");
