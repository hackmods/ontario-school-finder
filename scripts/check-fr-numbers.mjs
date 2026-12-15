// French pages write decimals with a comma: "4,5 %", "1,7 km", "23,5". This reads every built French page and
// checks the places the site prints its own figures (numeric table cells, figure tiles, chart labels and tooltips,
// badges, distances). Names, addresses and board policy numbers ("Policy 108.0") are text from sources and are not
// checked. Run by check.sh after the build; exits 1 and lists what it found.
import fs from "node:fs";
import path from "node:path";

const ROOT = process.argv[2] || "site/dist/fr";
// one pass per page: each alternative captures the text right after an element that holds a figure
const SPOTS = new RegExp(
  [
    '<td class="n"[^>]*>([^<]*)', // numeric table cells
    '<div class="v">([^<]*)', // figure tiles
    '<b class="tnum">([^<]*)', // big figures in a sentence
    '<text class="(?:v-label|axis-label)"[^>]*>([^<]*)', // chart labels and axis ticks
    '<(?:circle|rect) [^>]*><title>([^<]*)', // chart tooltips
    '<span class="side">([^<]*)', // distances in nearby lists
    '<span class="badge">([^<]*)', // badges (file sizes on the data page)
  ].join("|"),
  "g",
);
const DOT = /(?<![\d.])\d+\.\d+(?![\d.])/;

function* pages(dir) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) yield* pages(p);
    else if (e.name === "index.html") yield p;
  }
}

let n = 0;
const found = [];
for (const p of pages(ROOT)) {
  n++;
  const h = fs.readFileSync(p, "utf8");
  for (const m of h.matchAll(SPOTS)) {
    const text = m.slice(1).find((x) => x !== undefined) || "";
    if (DOT.test(text)) found.push(`${path.relative(ROOT, p)}: "${text.trim()}"`);
  }
}
if (found.length) {
  console.log(`${found.length} French figures written with a decimal point (French uses a comma):`);
  for (const f of found.slice(0, 25)) console.log("  " + f);
  if (found.length > 25) console.log(`  … and ${found.length - 25} more`);
  process.exit(1);
}
console.log(`${n} French pages, every figure written with a decimal comma.`);
