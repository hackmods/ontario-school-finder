// Print the per-board table for docs/special-ed-sources.md from researchers' in-building files
// (docs/board-info-briefs/special-ed-classes.md): special education class locations and board-run
// before/after-school programs, one row per board, including boards that publish nothing.
//   node scripts/special-ed-sources-rows.mjs <folder of researcher files> [--collected site/board-info]
// --collected marks the lists that are in the board files (merged and second-read) as "Collected".
import fs from "node:fs";
import path from "node:path";

const [dir, ...rest] = process.argv.slice(2);
if (!dir) {
  console.error("usage: node scripts/special-ed-sources-rows.mjs <folder> [--collected site/board-info]");
  process.exit(1);
}
const info = rest.includes("--collected") ? rest[rest.indexOf("--collected") + 1] : null;
const short = (d) => (d.length > 220 ? d.slice(0, 217).replace(/\s+\S*$/, "") + "…" : d);
const OUT = {
  listed: "Per-school list",
  board_wide_only: "Board-wide only",
  third_party_list: "Operators listed (licensed)",
  not_found: "Not found",
  unreadable: "Couldn't read",
  blocked: "Blocked",
};
const cell = (part, collected) => {
  if (!part) return "—";
  const o = OUT[part.outcome] || part.outcome;
  const src = part.url ? ` [${part.title || "source"}](${part.url})${part.source_date ? ` (${part.source_date})` : ""}` : "";
  return `${collected ? `**Collected ${collected}**` : o}${src}`.replace(/\|/g, "/");
};
const rows = [];
for (const f of fs.readdirSync(dir).filter((f) => /^B\d{5}\.json$/.test(f))) {
  const j = JSON.parse(fs.readFileSync(path.join(dir, f), "utf8"));
  let merged = {};
  if (info && fs.existsSync(path.join(info, f))) {
    for (const l of JSON.parse(fs.readFileSync(path.join(info, f), "utf8")).school_programs || []) {
      merged[l.program] = Object.keys(l.schools).length;
    }
  }
  const sp = merged["special-ed-class"] ? `(${merged["special-ed-class"]} schools)` : null;
  const ba = merged["board-before-after"] ? `(${merged["board-before-after"]} schools)` : null;
  const note = [
    ...((j.blocked || []).length ? [`blocked: ${j.blocked.join(", ")}`] : []),
    ...[j.special_ed?.notes, ...(j.doubts || []).slice(0, 1)].filter(Boolean).map(short),
  ].join("; ").replace(/\|/g, "/").replace(/\s+/g, " ");
  rows.push({ short: j.short, line: `| ${j.short} | ${j.board} | ${cell(j.special_ed, sp)} | ${cell(j.before_after, ba)} | ${note} |` });
}
rows.sort((a, b) => a.short.localeCompare(b.short, "en-CA", { sensitivity: "base" }));
console.log("| Board | Number | Special education classes | Board-run before/after school | Notes |\n|---|---|---|---|---|");
console.log(rows.map((r) => r.line).join("\n"));
