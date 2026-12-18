// Merge hand-read facts that a SECOND reader confirmed into site/post-secondary/institutions.json (docs/PLAYBOOK.md §3).
//   node scripts/two-reader-merge.mjs university-links first.json second.json --date 2026-12-16
//   institution-links accepts college admissions too. Both link modes take independent readings [{id, kind, url, verdict, read}] on the same day.
//   node scripts/two-reader-merge.mjs fees       confirmed.json [--date 2026-12-10]
//   node scripts/two-reader-merge.mjs campus-kpi confirmed.json [--date 2026-12-10]
// confirmed.json lists ONLY items the second reader confirmed (drop rejected and unverifiable ones first):
//   fees:       [{"id": "mohawk-college", "fees_url": "https://…" | null, "fees_intl_url": "https://…" | null}]
//   campus-kpi: [{"id": "sault-college", "campus": "Brampton", "url": "https://…", "period": "2022-2023",
//                 "employment_rate": 88, "satisfaction_rate": 86, "graduation_rate": null}]   (rates exactly as printed)
// It writes read_by "agent (first reader, DATE)" and checked_by "agent (second reader, DATE)"; edit those when people
// did the reading. The build then validates every field and shows a fact only when the checker differs from the reader.
// The file keeps its one-space JSON formatting; the script refuses to write if that would reformat it.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const FILE = path.join(ROOT, "site/post-secondary/institutions.json");
const [kind, list, ...rest] = process.argv.slice(2);
const di = rest.indexOf("--date");
const date = di >= 0 ? rest[di + 1] : new Date().toISOString().slice(0, 10);
// student-resources first.json second.json --date YYYY-MM-DD replaces the full reviewed snapshot.
// Keep the two readings outside the public site. A rejected or missing second reading must be
// resolved or removed from both inputs before writing the snapshot.
if (["student-resources", "career-sources", "sector-sources", "observed-sources"].includes(kind) && list && rest[0]) {
  const read = (file) => JSON.parse(fs.readFileSync(file, "utf8"));
  const first = read(list), second = read(rest[0]);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || !first.length || first.length !== second.length ||
      fs.realpathSync(list) === fs.realpathSync(rest[0])) throw Error("Expected two distinct matching review files and a date");
  const seen = new Set();
  const links = first.map((row) => {
    const { id, kind, url } = row;
    const key = id + "/" + kind;
    const matches = second.filter((r) => r.id === id && r.kind === kind);
    if (seen.has(key) || matches.length !== 1 || matches[0].url !== url ||
        !/^https:\/\/\S+$/.test(url) ||
        ![row, matches[0]].every((r) => r.verdict === "confirmed" && r.read === date && r.evidence?.trim())) {
      throw Error(key + ": expected two matching, dated confirmations with evidence");
    }
    seen.add(key);
    return { id, kind, url, read: date, read_by: "first reader", checked_on: date, checked_by: "second reader" };
  });
  links.sort((a, b) => a.id.localeCompare(b.id) || a.kind.localeCompare(b.kind));
  const output = path.join(ROOT, "site/post-secondary", kind + ".json");
  fs.writeFileSync(output, "[\n" + links.map((r) => " " + JSON.stringify(r)).join(",\n") + "\n]\n");
  console.log("Wrote", links.length, "confirmed", kind);
  process.exit(0);
}
if (!["fees", "campus-kpi", "university-links", "institution-links"].includes(kind) || !list) {
  console.error("usage: node scripts/two-reader-merge.mjs fees|campus-kpi|institution-links|student-resources|career-sources|sector-sources|observed-sources first.json [second.json] [--date YYYY-MM-DD]");
  process.exit(2);
}
if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) throw new Error(`--date must be YYYY-MM-DD, found ${date}`);

const raw = fs.readFileSync(FILE, "utf8");
const dump = (o) => JSON.stringify(o, null, 1) + (raw.endsWith("\n") ? "\n" : "");
const data = JSON.parse(raw);
if (dump(data) !== raw) throw new Error("institutions.json would be reformatted by this script: edit it by hand instead");
const items = JSON.parse(fs.readFileSync(list, "utf8"));
const who = { read: date, read_by: `agent (first reader, ${date})`, checked_by: `agent (second reader, ${date})`, checked_on: date };
const https = (u) => u == null || /^https:\/\/\S+$/.test(u);

const checks = ["university-links", "institution-links"].includes(kind) ? JSON.parse(fs.readFileSync(rest[0], "utf8")) : [];
const seen = new Set();
let n = 0;
for (const it of items) {
  const inst = data.institutions.find((x) => x.id === it.id);
  if (!inst) throw new Error(`no institution with id ${it.id}`);
  if (["university-links", "institution-links"].includes(kind)) {
    const key = it.id + "/" + it.kind;
    const matches = checks.filter((x) => x.id === it.id && x.kind === it.kind);
    const collegeAdmissions = kind === "institution-links" && inst.type === "college" && it.kind === "admissions";
    if ((!collegeAdmissions && inst.type !== "university") || !["calendar", "admissions"].includes(it.kind) || seen.has(key) ||
        !it.url || !https(it.url) || matches.length !== 1 || matches[0].url !== it.url ||
        ![it, matches[0]].every((r) => r.verdict === "confirmed" && r.read === date && r.evidence?.trim())) {
      throw new Error(key + ": expected two confirmed, matching readings");
    }
    seen.add(key);
    const record = { url: it.url, ...who };
    if (it.kind === "admissions") {
      inst.admissions_url = it.url;
      inst.admissions_source = record;
    } else {
      inst.academic_resource = { ...record, kind: it.resource || "calendar" };
    }
  } else if (kind === "fees") {
    if (!https(it.fees_url) || !https(it.fees_intl_url) || !https(it.fees_calculator_url) || !(it.fees_url || it.fees_intl_url || it.fees_calculator_url)) throw new Error(`${it.id}: needs an https fees_url or fees_intl_url`);
    Object.assign(inst, { fees_url: it.fees_url ?? null, fees_intl_url: it.fees_intl_url ?? null, fees_calculator_url: it.fees_calculator_url ?? null, fees_read: who.read, fees_read_by: who.read_by, fees_checked_by: who.checked_by, fees_checked_on: who.checked_on });
  } else {
    const c = inst.campuses.find((x) => x.name === it.campus);
    if (!c) throw new Error(`${it.id}: no campus named ${JSON.stringify(it.campus)} (match the record's name exactly; never guess)`);
    if (c.kind !== "partner") throw new Error(`${it.id} / ${it.campus}: not a partner campus`);
    if (!https(it.url) || !it.url || !String(it.period || "").trim()) throw new Error(`${it.id} / ${it.campus}: needs an https url and the period as printed`);
    const rate = (v) => (v == null ? null : Number(v));
    c.kpi = { url: it.url, read: who.read, read_by: who.read_by, checked_by: who.checked_by, checked_on: who.checked_on, period: it.period,
      employment_rate: rate(it.employment_rate), satisfaction_rate: rate(it.satisfaction_rate), graduation_rate: rate(it.graduation_rate) };
  }
  n++;
}
fs.writeFileSync(FILE, dump(data));
console.log(`${kind}: wrote ${n} record(s) to site/post-secondary/institutions.json, read and checked ${date}. Now run the pipeline and ./check.sh.`);
