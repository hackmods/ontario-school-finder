// Build the address search index (site/addresses/, copied to /data/addresses/ by site/generate.py) from the Ontario
// extract of Statistics Canada's National Address Register that `python -m pipeline.addresses` writes.
//   node scripts/address-index.mjs           # rebuilds only when the extract or the matching code changed
//   node scripts/address-index.mjs --force
// Files:
//   streets/XX.json  every street whose name starts with XX: name, type, direction, town, postal areas, number range,
//                    and where its house numbers are (the browser's suggestions and first step of a match)
//   n/<id>.json      house numbers with a point each, a few thousand per file
//   postal/<FSA>.json  each full postal code's point: the building nearest the middle of its addresses
//   towns.json       every town name the matcher knows, so "71 Main St W Hamilton" can split off its town
// Then it places every school's own address with the same code the browser runs and stops if too few land near the
// school: a broken index never reaches the site.
import { createReadStream, existsSync, mkdirSync, readFileSync, readdirSync, renameSync, rmSync, statSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { createInterface } from "node:readline";
import { gzipSync } from "node:zlib";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { nameKey, townKey, shardOf, streetLabel, titleCase, locate } from "../site/static/js/address.js";

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const CACHE = process.env.OSF_CACHE || path.join(ROOT, "pipeline", "cache");
const OUT = path.join(ROOT, "site", "addresses");
const PER_FILE = 3000; // house numbers per n/ file: about 25 KB, 5 KB compressed

const tsvs = existsSync(path.join(CACHE, "nar")) ? readdirSync(path.join(CACHE, "nar")).filter((f) => /^ontario-\d+\.tsv$/.test(f)).sort() : [];
if (!tsvs.length) {
  console.error("address-index: no pipeline/cache/nar/ontario-<release>.tsv. Run `python -m pipeline.addresses` first.");
  process.exit(1);
}
const src = path.join(CACHE, "nar", tsvs[tsvs.length - 1]);
const release = tsvs[tsvs.length - 1].match(/\d+/)[0];
const st = statSync(src);
const code = createHash("sha256").update(readFileSync(path.join(ROOT, "site/static/js/address.js"))).update(readFileSync(fileURLToPath(import.meta.url))).digest("hex").slice(0, 12);
const stamp = { release, source: path.basename(src), bytes: st.size, mtime: Math.round(st.mtimeMs), code };
const metaPath = path.join(OUT, "meta.json");
if (!process.argv.includes("--force") && existsSync(metaPath)) {
  const old = JSON.parse(readFileSync(metaPath, "utf8"));
  if (Object.keys(stamp).every((k) => old.stamp?.[k] === stamp[k])) {
    console.log(`address index is current (release ${release}, ${old.counts.addresses.toLocaleString("en")} addresses)`);
    process.exit(0);
  }
}

const t0 = Date.now();
// ---- read the extract: group by street (name, type, direction, municipality) and mailing town ----
const groups = new Map(); // base key -> { k, name, y, d, csd, muns: Map(munKey -> { mun, pts: Map, fsas: Set }) }
const towns = new Set();
const postal = new Map(); // postal code -> Map("lat,lon" -> [lat, lon])
let rows = 0;
const rl = createInterface({ input: createReadStream(src), crlfDelay: Infinity });
let header = null;
for await (const line of rl) {
  if (!header) { header = line.split("\t"); continue; }
  const [civic, sfx, street, type, dir, csd, mun, pc, lat, lon] = line.split("\t");
  rows++;
  const k = nameKey(street);
  if (!k) continue;
  const csdName = csd.split(" / ")[0];
  const base = `${k}|${type}|${dir}|${csdName}`;
  let g = groups.get(base);
  if (!g) {
    g = { k, name: street, y: type, d: dir, csd: csdName, csdKeys: [...new Set(csd.split(" / ").map(townKey).filter(Boolean))], muns: new Map() };
    groups.set(base, g);
    g.csdKeys.forEach((x) => towns.add(x));
  }
  const mk = townKey(mun);
  let m = g.muns.get(mk);
  if (!m) { m = { mun, pts: new Map(), fsas: new Set(), rows: 0 }; g.muns.set(mk, m); }
  m.rows++;
  if (pc) m.fsas.add(pc.slice(0, 3));
  const la = Math.round(+lat * 1e5), lo = Math.round(+lon * 1e5);
  const pk = `${+civic}|${sfx}`;
  if (!m.pts.has(pk)) m.pts.set(pk, [+civic, sfx, la, lo]);
  if (pc && /^[A-Z]\d[A-Z]\d[A-Z]\d$/.test(pc)) {
    let p = postal.get(pc);
    if (!p) postal.set(pc, (p = new Map()));
    p.set(`${la},${lo}`, [la, lo]);
  }
}

// ---- streets: one entry per mailing town; a stray row or two under another town joins the street's main part ----
const streets = [];
for (const g of groups.values()) {
  const parts = [...g.muns.entries()].sort((a, b) => b[1].rows - a[1].rows);
  const total = parts.reduce((n, [, m]) => n + m.rows, 0);
  const keep = parts.filter(([, m], i) => i === 0 || m.rows >= 3 || m.rows / total >= 0.2);
  const main = keep[0][1];
  for (const [mk, m] of parts) {
    if (keep.some(([k2]) => k2 === mk)) continue;
    for (const [pk, v] of m.pts) if (!main.pts.has(pk)) main.pts.set(pk, v);
    m.fsas.forEach((f) => main.fsas.add(f));
    main.rows += m.rows;
  }
  for (const [mk, m] of keep) {
    if (mk) towns.add(mk);
    const c = g.csd || titleCase(m.mun) || "Ontario";
    const ct = g.csdKeys.length ? g.csdKeys : mk ? [mk] : [];
    const label = mk && !ct.includes(mk) ? titleCase(m.mun) : "";
    streets.push({ k: g.k, n: streetLabel(g.name, g.y, g.d), y: g.y, d: g.d, c, m: label, ct, t: [...new Set([...ct, ...(mk ? [mk] : [])])], f: [...m.fsas].sort(), pts: [...m.pts.values()].sort((a, b) => a[0] - b[0] || a[1].localeCompare(b[1])), r: m.rows });
  }
}

// ---- write into a fresh folder, then swap it in ----
const work = `${OUT}.building`;
rmSync(work, { recursive: true, force: true });
for (const d of ["streets", "n", "postal"]) mkdirSync(path.join(work, d), { recursive: true });
let bytes = 0, gz = 0, files = 0;
const write = (rel, data) => {
  const raw = Buffer.from(JSON.stringify(data));
  writeFileSync(path.join(work, rel), raw);
  bytes += raw.length; gz += gzipSync(raw).length; files++;
};
const byShard = new Map();
for (const s of streets) {
  const sh = shardOf(s.k);
  if (!byShard.has(sh)) byShard.set(sh, []);
  byShard.get(sh).push(s);
}
let points = 0;
for (const [sh, list] of byShard) {
  list.sort((a, b) => a.k.localeCompare(b.k) || a.c.localeCompare(b.c) || a.m.localeCompare(b.m));
  let bucket = [], count = 0, bi = 0;
  const flush = () => { if (bucket.length) { write(`n/${sh}${bi}.json`, bucket); bucket = []; count = 0; bi++; } };
  const entries = [];
  for (const s of list) {
    if (count && count + s.pts.length > PER_FILE) flush();
    let pn = 0, pl = 0, pg = 0, anySfx = false;
    const dn = [], sx = [], dl = [], dg = [];
    for (const [n, x, la, lo] of s.pts) { dn.push(n - pn); dl.push(la - pl); dg.push(lo - pg); sx.push(x); if (x) anySfx = true; pn = n; pl = la; pg = lo; }
    bucket.push([dn, anySfx ? sx : 0, dl, dg]);
    points += s.pts.length;
    entries.push({ k: s.k, n: s.n, y: s.y, d: s.d, c: s.c, m: s.m, ct: s.ct, t: s.t, f: s.f, lo: s.pts[0][0], hi: s.pts[s.pts.length - 1][0], r: s.r, b: `${sh}${bi}`, i: bucket.length - 1 });
    count += s.pts.length;
  }
  flush();
  write(`streets/${sh}.json`, entries);
}
const byFsa = new Map();
for (const [pc, pts] of postal) {
  const list = [...pts.values()];
  const mla = list.reduce((a, p) => a + p[0], 0) / list.length, mlo = list.reduce((a, p) => a + p[1], 0) / list.length;
  let best = list[0], bd = Infinity;
  for (const p of list) { const d = (p[0] - mla) ** 2 + (p[1] - mlo) ** 2; if (d < bd) { bd = d; best = p; } }
  const fsa = pc.slice(0, 3);
  if (!byFsa.has(fsa)) byFsa.set(fsa, {});
  byFsa.get(fsa)[pc.slice(3)] = [best[0] / 1e5, best[1] / 1e5, list.length];
}
for (const [fsa, codes] of byFsa) write(`postal/${fsa}.json`, codes);
write("towns.json", [...towns].sort());

// ---- check: every school's own address, placed with the browser's code ----
const cache = new Map();
const load = (rel) => { if (!cache.has(rel)) { try { cache.set(rel, JSON.parse(readFileSync(path.join(work, rel), "utf8"))); } catch { cache.set(rel, null); } } return cache.get(rel); };
const io = { towns, loadShard: async (k) => load(`streets/${k}.json`), loadBucket: async (id) => load(`n/${id}.json`) };
const check = { schools: 0, exact: 0, between: 0, approx: 0, choices: 0, notFound: 0, exactWithin500m: 0 };
const csvPath = path.join(ROOT, "site", "data", "downloads", "schools.csv");
if (existsSync(csvPath)) {
  const lines = readFileSync(csvPath, "utf8").split(/\r?\n/);
  const head = parseCsv(lines[0]);
  const col = (n) => head.indexOf(n);
  for (const line of lines.slice(1)) {
    if (!line) continue;
    const f = parseCsv(line);
    const lat = +f[col("lat")], lon = +f[col("lon")];
    if (!f[col("address")] || !lat) continue;
    const r = await locate(`${f[col("address")]}, ${f[col("city")]} ${f[col("postal_code")]}`, io);
    if (r.status === "not-an-address") continue;
    check.schools++;
    const key = { exact: "exact", between: "between", approx: "approx", choices: "choices" }[r.status] || "notFound";
    check[key]++;
    if (r.status === "exact" && km(lat, lon, r.lat, r.lon) <= 0.5) check.exactWithin500m++;
  }
}
const counts = { addresses: points, streets: streets.length, postalCodes: postal.size, towns: towns.size, files, mb: +(bytes / 1048576).toFixed(1), gzipMb: +(gz / 1048576).toFixed(1), rows };
writeFileSync(path.join(work, "meta.json"), JSON.stringify({ release, built: new Date().toISOString().slice(0, 19), stamp, counts, check }, null, 1));
console.log(`address index: ${counts.addresses.toLocaleString("en")} addresses on ${counts.streets.toLocaleString("en")} streets, ${counts.postalCodes.toLocaleString("en")} postal codes; ${files} files, ${counts.mb} MB (${counts.gzipMb} MB compressed) in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
if (check.schools) {
  const placed = (check.exact + check.between + check.approx) / check.schools;
  const near = check.exactWithin500m / Math.max(1, check.exact);
  console.log(`  schools' own addresses: ${check.exact} exact, ${check.between} between numbers, ${check.approx} approximate, ${check.choices} several streets, ${check.notFound} not found of ${check.schools}; ${(near * 100).toFixed(1)}% of exact ones within 500 m of the school`);
  // the June 2026 release places 93% of schools and puts 96% of exact matches within 500 m
  if (placed < 0.85 || near < 0.9) {
    console.error(`address-index: only ${(placed * 100).toFixed(1)}% of schools placed, ${(near * 100).toFixed(1)}% near: the index or the matcher is broken. Not replacing site/addresses.`);
    process.exit(1);
  }
}
rmSync(OUT, { recursive: true, force: true });
renameSync(work, OUT);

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
