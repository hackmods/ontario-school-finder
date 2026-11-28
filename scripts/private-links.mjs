// Turn a website check of the private school directory into the short list the site reads.
//   node scripts/check-school-links.mjs <raw.json> --private
//   node scripts/private-links.mjs <raw.json>            -> site/private-links.json
// Only links that are dead (no such domain, 404/410) or parked (a domain-for-sale page) are listed; the site
// hides those and says so. A link that could not be checked (a bot filter, a time-out) is never listed.
// Links that land on another site ("elsewhere") are printed for a person to look at: on 2026-11-28 all seven
// were the school's own new address, so they stay. If one is ever an unrelated site, add its school number to
// the output by hand with the status "elsewhere".
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const raw = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const schools = {};
for (const r of raw.results) {
  if (r.category === "elsewhere") console.log(`look at: ${r.url} -> ${r.final} (${(r.title || "").slice(0, 60)})`);
  if (!["dead", "parked"].includes(r.category)) continue;
  for (const n of r.schools) schools[n] = r.category;
}
const out = {
  _about: "Private school websites from the Ministry's list that no longer work or lead somewhere unrelated. Built by scripts/private-links.mjs from a run of scripts/check-school-links.mjs --private. The site hides these links.",
  checked: raw.checked,
  counts: raw.counts,
  schools: Object.fromEntries(Object.entries(schools).sort()),
};
fs.writeFileSync(path.join(ROOT, "site/private-links.json"), JSON.stringify(out, null, 1) + "\n");
console.log(`${Object.keys(schools).length} links hidden of ${raw.results.length} checked`, JSON.stringify(raw.counts));
