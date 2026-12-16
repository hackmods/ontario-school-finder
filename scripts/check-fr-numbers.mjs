// French pages write decimals with a comma: "4,5 %", "1,7 km", "23,5". This reads every built French page and
// checks the places the site prints its own figures (numeric table cells, figure tiles, chart labels and tooltips,
// badges, distances). Names, addresses and board policy numbers ("Policy 108.0") are text from sources and are not
// checked. In tables, figure tiles and big figures a percent also takes its space ("91 %"); chart labels keep a bare
// "%" to fit. Run by check.sh after the build; exits 1 and lists what it found.
import fs from "node:fs";
import path from "node:path";

const ROOT = process.argv[2] || "site/dist/fr";
// one pass per page: each alternative captures the text right after an element that holds a figure
const SPOTS = new RegExp(
  [
    '<td class="n"[^>]*>()([^<]*)', // numeric table cells (an empty first group: a percent here takes its space)
    '<div class="v">()([^<]*)', // figure tiles
    '<b class="tnum">()([^<]*)', // big figures in a sentence
    '<text class="(?:v-label|axis-label)"[^>]*>([^<]*)', // chart labels and axis ticks
    '<(?:circle|rect) [^>]*><title>([^<]*)', // chart tooltips
    '<span class="side">([^<]*)', // distances in nearby lists
    '<span class="badge">([^<]*)', // badges (file sizes on the data page)
  ].join("|"),
  "g",
);
const DOT = /(?<![\d.])\d+\.\d+(?![\d.])/;
const BARE_PCT = /\d%/;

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
    const i = m.slice(1).findIndex((x) => x !== undefined);
    const spaced = m[i + 1] === ""; // the spot's empty marker group: tables, tiles, big figures
    const text = (spaced ? m[i + 2] : m[i + 1]) || "";
    if (DOT.test(text)) found.push(`${path.relative(ROOT, p)}: "${text.trim()}"`);
    else if (spaced && BARE_PCT.test(text)) found.push(`${path.relative(ROOT, p)}: "${text.trim()}" (no space before %)`);
  }
}
if (found.length) {
  console.log(`${found.length} French figures written the English way (French uses "4,5" and "91 %"):`);
  for (const f of found.slice(0, 25)) console.log("  " + f);
  if (found.length > 25) console.log(`  … and ${found.length - 25} more`);
  process.exit(1);
}
console.log(`${n} French pages, every figure written with a decimal comma and a spaced percent.`);
