// Prints the date of the oldest program status the site shows (YYYY-MM-DD), for .github/workflows/status-due.yml.
import fs from "node:fs";
const at = (p) => new URL("../site/post-secondary/" + p, import.meta.url), read = (p) => JSON.parse(fs.readFileSync(at(p), "utf8"));
const rows = read("intakes.json");
const intakes = (Array.isArray(rows) ? rows : rows.intakes || Object.values(rows).find(Array.isArray)).map((r) => r.checked_on);
const colleges = fs.readdirSync(at("college-status/")).filter((f) => f.endsWith(".json")).map((f) => read("college-status/" + f).read);
const dates = [...intakes, ...colleges].filter((d) => /^\d{4}-\d{2}-\d{2}$/.test(d)).sort();
if (!dates.length) throw Error("No dated status found");
console.log(dates[0]);
