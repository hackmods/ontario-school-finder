// List schools whose own map point is far from their street address in the National Address Register.
//   node scripts/school-point-check.mjs [km]     # default 1 km; writes JSON lines to stdout
// Places every school in site/data/downloads/schools.csv with the browser's matcher (site/static/js/address.js)
// against site/addresses/ (node scripts/address-index.mjs), as that script's self-check does, and prints the exact
// matches that land more than `km` from the school's coordinates. The pipeline's corrections live in
// pipeline/sources.py (SCHOOL_POINT_FIXES); each one was found this way and confirmed with NRCan's geolocator.
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { locate } from "../site/static/js/address.js";

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const IDX = path.join(ROOT, "site", "addresses");
const LIMIT = +(process.argv[2] || 1);
if (!existsSync(path.join(IDX, "towns.json"))) {
  console.error("school-point-check: no site/addresses/. Run `node scripts/address-index.mjs` first.");
  process.exit(1);
}
const cache = new Map();
const load = (rel) => { if (!cache.has(rel)) { try { cache.set(rel, JSON.parse(readFileSync(path.join(IDX, rel), "utf8"))); } catch { cache.set(rel, null); } } return cache.get(rel); };
const io = { towns: new Set(load("towns.json")), loadShard: async (k) => load(`streets/${k}.json`), loadBucket: async (id) => load(`n/${id}.json`) };

const lines = readFileSync(path.join(ROOT, "site", "data", "downloads", "schools.csv"), "utf8").split(/\r?\n/);
const head = parseCsv(lines[0]);
const col = (n) => head.indexOf(n);
for (const line of lines.slice(1)) {
  if (!line) continue;
  const f = parseCsv(line);
  const lat = +f[col("lat")], lon = +f[col("lon")];
  if (!f[col("address")] || !lat) continue;
  const q = `${f[col("address")]}, ${f[col("city")]} ${f[col("postal_code")]}`;
  const r = await locate(q, io);
  if (r.status !== "exact") continue;
  const d = km(lat, lon, r.lat, r.lon);
  if (d <= LIMIT) continue;
  console.log(JSON.stringify({ bsid: f[col("bsid")], name: f[col("name")], board: f[col("board_name")], address: f[col("address")], city: f[col("city")],
    postal: f[col("postal_code")], geocoded: f[col("geocoded")], from: [lat, lon], nar: [r.lat, r.lon], label: r.label, km: +d.toFixed(2) }));
}

function km(a, b, c, d) {
  const r = Math.PI / 180;
  return 6371 * Math.hypot((d - b) * r * Math.cos(((a + c) / 2) * r), (c - a) * r);
}
function parseCsv(line) {
  const out = [];
  let cur = "", q = false;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (q) { if (c === '"') { if (line[i + 1] === '"') { cur += '"'; i++; } else q = false; } else cur += c; }
    else if (c === '"') q = true;
    else if (c === ",") { out.push(cur); cur = ""; }
    else cur += c;
  }
  out.push(cur);
  return out;
}
