// Prints the date of the oldest program status the site shows (YYYY-MM-DD), for .github/workflows/status-due.yml.
import fs from "node:fs";
const rows = JSON.parse(fs.readFileSync(new URL("../site/post-secondary/intakes.json", import.meta.url), "utf8"));
const dates = (Array.isArray(rows) ? rows : rows.intakes || Object.values(rows).find(Array.isArray)).map((r) => r.checked_on).filter((d) => /^\d{4}-\d{2}-\d{2}$/.test(d)).sort();
if (!dates.length) throw Error("No dated status in intakes.json");
console.log(dates[0]);
