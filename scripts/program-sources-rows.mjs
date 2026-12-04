// Print the per-board table for docs/program-sources.md from researchers' board AP/IB list files.
//   node scripts/program-sources-rows.mjs <folder of researcher files>
// Boards with no researcher file (no board records file yet, or not read) are added to the table by hand.
import fs from "node:fs";
import path from "node:path";

const dir = process.argv[2];
if (!dir) {
  console.error("usage: node scripts/program-sources-rows.mjs <folder>");
  process.exit(1);
}
const short = (d) => (d.length > 240 ? d.slice(0, 237).replace(/\s+\S*$/, "") + "…" : d);
const rows = [];
for (const f of fs.readdirSync(dir).filter((f) => /^B\d{5}\.json$/.test(f))) {
  const j = JSON.parse(fs.readFileSync(path.join(dir, f), "utf8"));
  const lists = (j.school_programs || []).map((l) => `${l.program.toUpperCase()} ${Object.keys(l.schools).length}: [${l.title}](${l.url})`);
  const outcome = { listed: "Listed", none_published: "None published", blocked: "Blocked" }[j.outcome] || j.outcome;
  const diff = (j.differs_from_official || []).length;
  const note = [
    ...((j.blocked || []).length ? [`blocked: ${j.blocked.join(", ")}`] : []),
    ...(diff ? [`${diff} differ from the official lists`] : []),
    ...(j.doubts || []).slice(0, 1).map(short),
  ].join("; ").replace(/\|/g, "/").replace(/\s+/g, " ");
  rows.push({ short: j.short, line: `| ${j.short} | ${j.board} | ${outcome} | ${lists.join("<br>") || "—"} | ${note} |` });
}
rows.sort((a, b) => a.short.localeCompare(b.short, "en-CA", { sensitivity: "base" }));
console.log("| Board | Number | Outcome | Board's own list | Notes |\n|---|---|---|---|---|");
console.log(rows.map((r) => r.line).join("\n"));
