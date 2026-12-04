// Build the committed AP Course Ledger snapshot from what a browser reading of the Ledger wrote down.
//   node scripts/ap-ledger-snapshot.mjs <ap-list.txt> <ap-courses.json> --year 2027-28 --read 2027-11-15 [--out <file>]
// How to read the Ledger (in a browser, like a person; it has no public download): docs/board-info-briefs/ap-ledger.md.
//
// ap-list.txt: one line per search result, "AI code | school name | [In Person and Online Provider | Online Provider |]
//   address | City, Ontario [postal code]".
// ap-courses.json: {"<AI code>": {"courses_this_year": [...], "courses_last_year_only": [...], "pre_ap": [...], "note": ""}}
//   (the 2026-27 read used courses_2026_27 / courses_2025_26_only; both spellings are accepted).
// Writes pipeline/programs/ap-ledger-<year>.json, the file pipeline/loaders.py load_ap_ledger reads. Facts only:
// which school has which authorized course this year, and which it had last year but has not renewed yet.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const args = process.argv.slice(2);
const opt = (name) => { const i = args.indexOf(name); return i >= 0 ? args.splice(i, 2)[1] : null; };
const year = opt("--year");
const read = opt("--read");
const outArg = opt("--out");
const [listPath, coursesPath] = args;
if (!listPath || !coursesPath || !/^\d{4}-\d{2}$/.test(year || "") || !/^\d{4}-\d{2}-\d{2}$/.test(read || "")) {
  console.error("usage: node scripts/ap-ledger-snapshot.mjs <ap-list.txt> <ap-courses.json> --year YYYY-YY --read YYYY-MM-DD [--out file]");
  process.exit(1);
}
const prevYear = `${+year.slice(0, 4) - 1}-${year.slice(2, 4)}`; // 2027-28 -> 2026-27
const courses = JSON.parse(fs.readFileSync(coursesPath, "utf8"));
const pick = (c, ...keys) => { for (const k of keys) if (Array.isArray(c[k])) return c[k]; return null; };

const rows = [];
const problems = [];
for (const line of fs.readFileSync(listPath, "utf8").split(/\r?\n/).filter((l) => l.trim())) {
  const parts = line.split(" | ").map((p) => p.trim());
  const ai = parts.shift();
  const name = parts.shift();
  let delivery = "in person";
  if (parts[0] === "In Person and Online Provider") { delivery = "in person and online"; parts.shift(); }
  else if (parts[0] === "Online Provider") { delivery = "online"; parts.shift(); }
  const last = parts.pop() || "";
  const m = /^(.*), Ontario\s*([A-Z]\d[A-Z]\s*\d[A-Z]\d)?\s*$/.exec(last);
  if (!/^\d{6}$/.test(ai || "") || !name || !m) { problems.push(`can't read: ${line}`); continue; }
  const c = courses[ai];
  if (!c) { problems.push(`no course page read for ${ai} ${name}`); continue; }
  const now = pick(c, "courses_this_year", `courses_${year.replace("-", "_")}`);
  const lastOnly = pick(c, "courses_last_year_only", `courses_${prevYear.replace("-", "_")}_only`) || [];
  if (!now) { problems.push(`no course list for ${ai} ${name}`); continue; }
  // the street line only: a second line ("RR 2", "Unit 4") would only blur the address match
  rows.push({ ai, name, address: parts[0] || null, city: m[1].trim(), postal: m[2] || null, delivery, courses: now, last_year_only: lastOnly });
}
const extra = Object.keys(courses).filter((ai) => !rows.some((r) => r.ai === ai) && !problems.some((p) => p.includes(ai)));
if (extra.length) problems.push(`course pages read for codes not in the search list: ${extra.join(", ")}`);
if (problems.length) {
  console.error(problems.join("\n"));
  process.exit(1);
}

const out = {
  _about: `College Board AP Course Ledger, Country Canada, Province Ontario, school year ${year}, read in a browser one school page at a time (the Ledger has no public download). Facts only: which school has which authorized AP course. courses = authorized for ${year}; last_year_only = authorized for ${prevYear} but not (yet) for ${year}. Refresh each November and February (see docs/HANDOFF.md).`,
  source: {
    url: "https://apcourseaudit.inflexion.org/ledger/", school_year: year, retrieved: read,
    note: `Read in a browser: the Ledger's search (Canada, Ontario, ${year}) listed ${rows.length} schools; each school's Authorized AP Courses page was read.`,
  },
  rows,
};
const file = outArg || path.join(ROOT, "pipeline", "programs", `ap-ledger-${year}.json`);
fs.writeFileSync(file, JSON.stringify(out, null, 1) + "\n");
const empty = rows.filter((r) => !r.courses.length);
console.log(`wrote ${path.relative(ROOT, file)}: ${rows.length} schools, ${rows.filter((r) => r.delivery !== "in person").length} with online delivery, ` +
  `${rows.filter((r) => r.last_year_only.length).length} with last year's courses not yet renewed, ${empty.length} with no ${year} course yet`);
console.log(`next: set AP_RESOURCE in pipeline/sources.py and AP_YEAR in site/family.py and site/static/js/lib.js to "${year}", ` +
  "then run scripts/program_match_dry_run.py ap");
