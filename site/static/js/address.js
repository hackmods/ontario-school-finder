// Street addresses, matched in the browser against the address index the build writes to /data/addresses/ (from
// Statistics Canada's National Address Register: every Ontario civic address with a point for its building).
// Nothing typed leaves the page: the browser asks for /data/addresses/streets/<first two letters>.json and a file of
// house numbers. scripts/address-index.mjs builds the index with these same functions, so both sides normalise a
// street name the same way. No imports, no DOM: Node runs this file too.

// Street types as the register writes them (ST, AVE, CRES...), from every spelling people type. French types map to
// the register's English form: it stores "Rue Principale" as "Principale ST".
const TYPES = {
  STREET: "ST", ST: "ST", STR: "ST", AVENUE: "AVE", AVE: "AVE", AV: "AVE", ROAD: "RD", RD: "RD", DRIVE: "DR", DR: "DR",
  CRESCENT: "CRES", CRES: "CRES", CRESC: "CRES", CR: "CRES", COURT: "CRT", CRT: "CRT", CT: "CRT", BOULEVARD: "BLVD", BLVD: "BLVD",
  PLACE: "PL", PL: "PL", LANE: "LANE", LN: "LANE", WAY: "WAY", LINE: "LINE", CIRCLE: "CIR", CIR: "CIR", CIRCT: "CIRCT", TRAIL: "TRAIL",
  TRL: "TRAIL", HIGHWAY: "HWY", HWY: "HWY", TERRACE: "TERR", TERR: "TERR", TER: "TERR", PRIVATE: "PVT", PVT: "PVT", PARKWAY: "PKY",
  PKY: "PKY", PKWY: "PKY", SQUARE: "SQ", SQ: "SQ", SIDEROAD: "SIDERD", SIDERD: "SIDERD", SDRD: "SIDERD", GATE: "GATE", GARDENS: "GDNS",
  GDNS: "GDNS", QUAY: "QUAY", MEWS: "MEWS", GROVE: "GROVE", CONCESSION: "CONC", CONC: "CONC", HEIGHTS: "HTS", HTS: "HTS",
  TOWNLINE: "TLINE", PATH: "PATH", ROW: "ROW", WALK: "WALK", HILL: "HILL", CLOSE: "CLOSE", COMMON: "COMMON", COMMONS: "COMMON",
  PARK: "PK", PK: "PK", ESPLANADE: "ESPL", LANDING: "LANDNG", VIEW: "VIEW", RIDGE: "RIDGE", CROSSING: "CROSS", POINT: "PT", PT: "PT",
  EXPRESSWAY: "EXPY", WOOD: "WOOD", WOODS: "WOOD", GLEN: "GLEN", GREEN: "GREEN", ISLAND: "ISLAND", CHASE: "CHASE", ACRES: "ACRES",
  RUE: "ST", CHEMIN: "RD", CH: "RD", BOUL: "BLVD", PROMENADE: "PRMNDE", PROM: "PROM", CROISSANT: "CROIS", IMPASSE: "CRT", MONTEE: "MONTEE",
  PATHWAY: "PTWAY", DRIVEWAY: "DRVWAY", LANEWAY: "LANEWY", VILLAGE: "VILLGE", GREENWAY: "GRNWAY", PASSAGE: "PSSGE", ROUTE: "ROUTE",
  RTE: "RTE", WALKWAY: "WLKWAY", CROSSROAD: "CRSSRD", CROSSROADS: "CRSSRD", EXTENSION: "EXTEN", GATEWAY: "GTEWAY", CORNERS: "CRNRS",
  HARBOUR: "HARBR", HARBOR: "HARBR", ROADWAY: "RDWAY", LOOKOUT: "LKOUT", HIGHLANDS: "HGHLDS", TURNABOUT: "TRNABT", SUBDIVISION: "SUBDIV",
  ORCHARD: "ORCH", TURNPIKE: "TRNPKE", CIRCUIT: "CIRCT", POINTE: "POINTE", COUR: "COUR", CERCLE: "CERCLE", ESTATES: "ESTATE",
};
// every type code the register uses (June 2026) is also a word the matcher takes as a type, so a label like
// "12 Smith Wharf" parses back to its street
for (const c of ("FRRTE PTWAY ROUTE BAY DRVWAY LANEWY GREEN CHASE LOOP HOLLOW MANOR PRMNDE WHARF VISTA COVE BEND PASS VILLGE GRNWAY RISE CREST " +
  "ESTATE END PSSGE RTE CROSS BEACH WLKWAY DOWNS ALLEY CRSSRD MEADOW ACCESS KEY LINK EXTEN GTEWAY CRNRS ACRES HARBR GARDEN CROIS RDWAY KNOLL " +
  "VALE HAVEN LKOUT REACH TRACE CROFT HGHLDS BYPASS TRNABT CDS SUBDIV WYND PLAZA ORCH TRNPKE FRONT DELL CERCLE LAWN ABBEY STRIP POINTE EXPY COUR " +
  "RUN ISLAND CRSSNG LANDNG").split(" ")) TYPES[c] ||= c;
// two-word types
const MULTI_TYPES = [["FIRE ROUTE", "FRRTE"], ["CUL DE SAC", "CDS"]];
const DIRS = { N: "N", NORTH: "N", S: "S", SOUTH: "S", E: "E", EAST: "E", W: "W", WEST: "W", NE: "NE", NW: "NW", SE: "SE", SW: "SW",
  NORTHEAST: "NE", NORTHWEST: "NW", SOUTHEAST: "SE", SOUTHWEST: "SW", NORD: "N", SUD: "S", EST: "E", OUEST: "W", O: "W" };
const NUM_WORDS = { FIRST: "1ST", SECOND: "2ND", THIRD: "3RD", FOURTH: "4TH", FIFTH: "5TH", SIXTH: "6TH", SEVENTH: "7TH", EIGHTH: "8TH",
  NINTH: "9TH", TENTH: "10TH", ELEVENTH: "11TH", TWELFTH: "12TH" };
const NAME_WORDS = { SAINT: "ST", SAINTE: "STE", MOUNT: "MT", FORT: "FT" };
// French street types come before the name ("Rue Principale", "Chemin du Lac")
const FR_LEAD = new Set(["RUE", "CHEMIN", "CH", "BOUL", "BOULEVARD", "AVENUE", "PROMENADE", "PROM", "PLACE", "CROISSANT", "IMPASSE", "MONTEE"]);
// how a street type reads on screen
const TYPE_LABEL = { ST: "St", AVE: "Ave", RD: "Rd", DR: "Dr", CRES: "Cres", CRT: "Crt", BLVD: "Blvd", PL: "Pl", LANE: "Lane", WAY: "Way",
  LINE: "Line", CIR: "Cir", TRAIL: "Trail", TERR: "Terr", PVT: "Private", PKY: "Pkwy", SQ: "Sq", SIDERD: "Sideroad", GATE: "Gate",
  GDNS: "Gdns", CONC: "Concession", HTS: "Hts", TLINE: "Townline", PK: "Park", ESPL: "Esplanade", LANDNG: "Landing", PT: "Point",
  EXPY: "Expressway", CROSS: "Cross", CIRCT: "Circuit", MONTEE: "Montée", FRRTE: "Fire Route", PTWAY: "Pathway", DRVWAY: "Driveway",
  LANEWY: "Laneway", PRMNDE: "Promenade", VILLGE: "Village", GRNWAY: "Greenway", PSSGE: "Passage", RTE: "Rte", CRSSNG: "Crossing",
  WLKWAY: "Walkway", CRSSRD: "Crossroad", EXTEN: "Extension", GTEWAY: "Gateway", CRNRS: "Corners", HARBR: "Harbour", CROIS: "Croissant",
  RDWAY: "Roadway", LKOUT: "Lookout", HGHLDS: "Highlands", TRNABT: "Turnabout", CDS: "Cul-de-sac", SUBDIV: "Subdivision",
  ORCH: "Orchard", TRNPKE: "Turnpike", AV: "Av" };

/** Upper case, no accents. */
export const up = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toUpperCase();
/** Words of A-Z and digits ("St. Clair" -> ST CLAIR, "Notre-Dame" -> NOTRE DAME). */
export const words = (s) => up(s).replace(/[.'’]/g, "").replace(/[^A-Z0-9/]+/g, " ").trim().split(" ").filter(Boolean);
const keyWord = (w) => NUM_WORDS[w] || NAME_WORDS[w] || w;
/** A street name the way the index keys it: "Saint Clair" and "St. Clair" -> ST CLAIR, "Fifth" -> 5TH. */
export const nameKey = (s) => words(s).map(keyWord).join(" ");
/** A town the way the index keys it ("City of Kingston" -> KINGSTON, "Sault Ste. Marie" -> SAULT STE MARIE). */
export const townKey = (s) => nameKey(s).replace(/^(CITY|TOWN|TOWNSHIP|MUNICIPALITY|VILLAGE) OF /, "").trim();
/** Which streets file holds a name: its first two letters or digits. */
export const shardOf = (key) => key.replace(/[^A-Z0-9]/g, "").slice(0, 2).padEnd(2, "_");
/** Title case for the register's capitalised mailing towns ("NIAGARA-ON-THE-LAKE" -> Niagara-On-The-Lake, then fixed). */
export const titleCase = (s) => String(s || "").toLowerCase().replace(/(^|[\s\-/(])(\p{L})/gu, (m, a, b) => a + b.toUpperCase())
  .replace(/\b(On|The|Of|And|De|Du|Des|La|Le|Les)\b(?!$)/g, (w, _x, i) => (i ? w.toLowerCase() : w));

const POSTAL = /\b([A-Z]\d[A-Z])\s?(\d[A-Z]\d)\b/;
const UNIT_WORD = "(?:UNIT|APT|APARTMENT|SUITE|STE|PH|#)";

/** "Main St W" -> { name: "MAIN", type: "ST", dir: "W" }; keeps type-like words that are part of a name ("St Clair"). */
export function splitStreet(str) {
  const w = words(String(str).replace(/\b(?:R\.?\s?R\.?|RURAL ROUTE)\s*#?\s*\d+\b/i, " ").replace(/#/g, " "));
  const all = w.join(" ");
  // the register names a provincial highway by its number ("7", type HWY)
  const hj = all.match(/^(?:HWY|HIGHWAY|HW Y|KINGS HWY|KINGS HIGHWAY)\s+(\d+[A-Z]?)(?:\s+(N|S|E|W|NORTH|SOUTH|EAST|WEST))?$/);
  if (hj) return { name: hj[1], type: "HWY", dir: hj[2] ? DIRS[hj[2]] : "", words: w };
  // county and regional roads: "Grey Rd 7" and "County Road 10" are stored as "Grey 7 RD" and "County 10 RD"
  const cr = all.match(/^([A-Z][A-Z ]*?)\s+(?:RD|ROAD)\s+(\d+[A-Z]?)$/);
  if (cr) return { name: nameKey(`${cr[1]} ${cr[2]}`), type: "RD", dir: "", words: w };
  // "Concession 2", "Sideroad 15", "Line 20": stored as "2 CONC", "15 SIDERD", "20 LINE"
  const nl = all.match(/^(CONCESSION|CONC|SIDEROAD|SIDERD|LINE)\s+(\d+[A-Z]?)(?:\s+(N|S|E|W|NORTH|SOUTH|EAST|WEST))?$/);
  if (nl) return { name: nl[2], type: TYPES[nl[1]], dir: nl[3] ? DIRS[nl[3]] : "", words: w };
  let dir = "", type = "", typeWord = "";
  if (w.length > 1 && DIRS[w[w.length - 1]]) dir = DIRS[w.pop()];
  for (const [phrase, code] of MULTI_TYPES) {
    const n = phrase.split(" ").length;
    if (w.length > n && w.slice(-n).join(" ") === phrase) { type = code; typeWord = phrase; w.splice(-n); }
  }
  if (!type && w.length > 1 && TYPES[w[w.length - 1]]) { typeWord = w[w.length - 1]; type = TYPES[w.pop()]; }
  if (!dir && type && w.length > 1 && DIRS[w[w.length - 1]]) dir = DIRS[w.pop()];
  if (!type && w.length > 1 && FR_LEAD.has(w[0])) { typeWord = w[0]; type = TYPES[w.shift()] || ""; }
  // "Rue Principale Est" leaves the direction after the name
  if (!dir && type && w.length > 1 && DIRS[w[w.length - 1]]) dir = DIRS[w.pop()];
  return { name: w.map(keyWord).join(" "), type, dir, typeWord, words: w };
}

/**
 * Free text -> { unit, civic, sfx, postal, town, town2, name, type, dir, words } or null when it doesn't start with a civic
 * number. Handles "4-71 Main St", "Unit 4, 71 Main St", "71 Main St W #4", a postal code and ", ON" anywhere, and
 * "Main St, Toronto (North York)" as the suggestions write it.
 */
export function parse(q) {
  let s = up(q).replace(/\s+/g, " ").trim();
  let postal = "";
  const pm = s.match(POSTAL);
  if (pm) { postal = pm[1] + pm[2]; s = s.replace(pm[0], " ").replace(/\s+/g, " ").trim(); }
  // ", ON" or "Ontario, Canada" at the end is the province, unless it is the street itself ("216 Ontario")
  for (let i = 0; i < 2; i++) {
    const cut = s.replace(/[,\s]*\b(ONTARIO|ONT|ON|CANADA)\b[,\s]*$/, "").trim();
    if (cut !== s && /\d\s*[A-Z]?\s*,?\s+[A-Z0-9]/.test(cut)) s = cut;
  }
  let unit = "";
  let m = s.match(new RegExp(`^${UNIT_WORD}\\s*([A-Z]?\\d+[A-Z]?)\\s*[,-]?\\s*(?=\\d)`));
  if (m) { unit = m[1]; s = s.slice(m[0].length); }
  m = s.match(/^([A-Z]{0,2}\d+[A-Z]?)\s*-\s*(?=\d)/);
  if (m) { unit = m[1]; s = s.slice(m[0].length); }
  m = s.match(/^(\d+)\s*(?:([A-Z])(?![A-Z0-9])|(1\/2))?\s*,?\s+(.*)$/);
  if (!m) return null;
  const civic = +m[1];
  const sfx = m[2] || m[3] || "";
  let rest = m[4];
  // a unit after the street ("71 Main St W Unit 4", "... #4"), but not "Hwy #38" or the "Ste" in "Sault Ste Marie"
  rest = rest.replace(new RegExp(`^([^,]*?)(?<!\\b(?:HWY|HIGHWAY|RD|ROAD|Y)\\.?\\s?),?\\s*${UNIT_WORD}\\s*([A-Z]?\\d+[A-Z]?)\\b`), (x, before, u) => { unit ||= u; return before; });
  let town2 = "";
  rest = rest.replace(/\(([^)]*)\)/, (x, inner) => { town2 = inner.trim(); return " "; });
  const parts = rest.split(",").map((p) => p.trim()).filter(Boolean);
  return { unit, civic, sfx, postal, town: parts.slice(1).join(" "), town2, ...splitStreet(parts[0] || "") };
}

/** Does the text read like a street address (a civic number, then a word)? "4-71 Main" and "Unit 4, 71 Main" count. */
export function looksLikeAddress(q) {
  const s = String(q || "").trim();
  if (/^\d+\s*(km|m)$/i.test(s)) return false;
  return /^(?:(?:unit|apt|apartment|suite|ste|ph|#)\s*[a-z]?\d+[a-z]?\s*[,-]?\s*|[a-z]{0,2}\d+[a-z]?\s*-\s*)?\d+\s*[a-z]?(?:\s*1\/2)?\s*,?\s+(?:[a-zà-ÿ]|\d+(?:st|nd|rd|th)\b)/i.test(s);
}

/** Two streets joined by "and", "&" or "at": the index has no corners, so these go to the geolocation service. */
export const looksLikeCorner = (q) => /\S\s+(?:&|and|at|et|@)\s+\S/i.test(String(q || "")) && !/^\s*\d/.test(String(q || ""));

/** How a street reads: "Main St W", "Highway 7", "Grey Road 7", "Concession 2". */
export function streetLabel(name, type, dir) {
  if (type === "HWY" && /^\d+[A-Z]?$/.test(name)) return `Highway ${name}${dir ? ` ${dir}` : ""}`;
  const county = type === "RD" && String(name).match(/^(.*\D)\s+(\d+[A-Z]?)$/);
  if (county) return `${county[1]} Road ${county[2]}`;
  if ((type === "CONC" || type === "SIDERD" || type === "LINE") && /^\d+[A-Z]?$/.test(name)) return `${TYPE_LABEL[type]} ${name}${dir ? ` ${dir}` : ""}`;
  const ty = type ? TYPE_LABEL[type] || type.charAt(0) + type.slice(1).toLowerCase() : "";
  return [name, ty, dir].filter(Boolean).join(" ");
}

/** "Yonge St, Toronto (North York)": the town is the municipality, the mailing town follows when it says more. */
export const placeLabel = (s) => `${s.n}, ${s.c}${s.m ? ` (${s.m})` : ""}`;

/** House numbers of one street: [number steps, suffixes or 0, latitude steps, longitude steps] in 1e-5 degrees. */
export function decode(e) {
  const [dn, sx, dl, dg] = e;
  const out = [];
  let n = 0, la = 0, lo = 0;
  for (let i = 0; i < dn.length; i++) {
    n += dn[i]; la += dl[i]; lo += dg[i];
    out.push({ n, s: (sx && sx[i]) || "", lat: la / 1e5, lon: lo / 1e5 });
  }
  return out;
}

const km = (a, b) => {
  const r = Math.PI / 180;
  return 6371 * Math.hypot((b.lon - a.lon) * r * Math.cos(((a.lat + b.lat) / 2) * r), (b.lat - a.lat) * r);
};

/** Where on one street a civic number is: the building itself, or between the nearest numbers on the same side. */
export async function onStreet(s, civic, sfx, loadBucket) {
  const bucket = await loadBucket(s.b);
  const pts = bucket && bucket[s.i] ? decode(bucket[s.i]) : [];
  if (!pts.length) return null;
  const label = `${civic}${sfx} ${placeLabel(s)}`;
  const same = pts.filter((x) => x.n === civic);
  const hit = same.find((x) => x.s === sfx) || same[0];
  if (hit) return { exact: true, approx: false, lat: hit.lat, lon: hit.lon, label, street: s };
  const side = pts.filter((x) => x.n % 2 === civic % 2);
  const pool = side.length >= 2 ? side : pts;
  let lo = null, hi = null;
  for (const x of pool) {
    if (x.n < civic && (!lo || x.n > lo.n)) lo = x;
    if (x.n > civic && (!hi || x.n < hi.n)) hi = x;
  }
  if (lo && hi) {
    const f = (civic - lo.n) / (hi.n - lo.n);
    // far-apart neighbours (a rural road) say little about where a number between them is
    const approx = hi.n - lo.n > 100 || km(lo, hi) > 1;
    return { exact: false, approx, lat: lo.lat + f * (hi.lat - lo.lat), lon: lo.lon + f * (hi.lon - lo.lon), label, street: s };
  }
  const near = lo || hi;
  return { exact: false, approx: true, lat: near.lat, lon: near.lon, label, street: s };
}

/**
 * Place a typed address. Returns { status, ... }:
 *   exact | between (a point between neighbouring numbers) | approx (only roughly placed) — with lat, lon, label
 *   choices — several streets fit ("5 Main St" with no town); `choices` holds each one's label
 *   not-found — the index has no such street; not-an-address — no civic number
 * `io` = { loadShard(key) -> street list, loadBucket(id) -> house numbers, towns: Set of town keys }.
 */
export async function locate(q, io) {
  const p = parse(q);
  if (!p || !p.name) return { status: "not-an-address" };
  const tries = [];
  if (p.town) tries.push({ ...p, tk: townKey(p.town), tk2: p.town2 ? townKey(p.town2) : "" });
  else {
    // no comma: the town may be the last words ("71 Main St W Hamilton"); try the longest street first
    const all = p.words;
    for (let k = all.length; k >= 1; k--) {
      const townWords = all.slice(k).join(" ");
      if (townWords && !io.towns.has(townKey(townWords))) continue;
      tries.push({ ...p, ...splitStreet(all.slice(0, k).join(" ")), tk: townWords ? townKey(townWords) : "", tk2: p.town2 ? townKey(p.town2) : "" });
    }
    if (!tries.length) tries.push({ ...p, tk: "", tk2: "" });
  }
  for (const t0 of tries) {
    if (!t0.name) continue;
    let t = t0;
    let cands = ((await io.loadShard(shardOf(t.name))) || []).filter((s) => s.k === t.name);
    if (!cands.length && t.typeWord) {
      // the "type" was part of the name ("Lake Front", "Fairway Heights"): try the whole thing as the name
      const whole = FR_LEAD.has(t.typeWord) ? nameKey(`${t.typeWord} ${t.name}`) : nameKey(`${t.name} ${t.typeWord}`);
      cands = ((await io.loadShard(shardOf(whole))) || []).filter((s) => s.k === whole);
      if (cands.length) t = { ...t, name: whole, type: "" };
    }
    if (!cands.length) continue;
    const narrow = (list, f) => { const x = list.filter(f); return x.length ? x : list; };
    if (t.tk) {
      const byCsd = cands.filter((s) => s.ct.includes(t.tk));
      const byTown = byCsd.length ? byCsd : cands.filter((s) => s.t.includes(t.tk));
      if (byTown.length) cands = byTown;
      // a hamlet or an old township the register doesn't use as a mailing town: the postal code still places it
      else if (t.postal) { cands = cands.filter((s) => s.f.includes(t.postal.slice(0, 3))); if (!cands.length) continue; }
      else continue;
    }
    if (t.tk2) cands = narrow(cands, (s) => s.t.includes(t.tk2));
    if (t.postal) cands = narrow(cands, (s) => s.f.includes(t.postal.slice(0, 3)));
    if (t.type) cands = narrow(cands, (s) => s.y === t.type);
    cands = t.dir ? narrow(cands, (s) => s.d === t.dir) : narrow(cands, (s) => !s.d);
    const inRange = cands.filter((s) => t.civic >= s.lo - 20 && t.civic <= s.hi + 20);
    if (inRange.length) cands = inRange;
    // one street can be split by mailing town (Yonge St in Toronto and in North York): the one holding the number wins
    const placed = [];
    // with no town to go on, the biggest streets of that name are the likeliest (87 Main Streets have no direction)
    if (cands.length > 16) cands = [...cands].sort((a, b) => (b.r || 0) - (a.r || 0));
    for (const s of cands.slice(0, 16)) { const h = await onStreet(s, t.civic, t.sfx, io.loadBucket); if (h) placed.push(h); }
    if (!placed.length) continue;
    const exact = placed.filter((h) => h.exact);
    const pick = exact.length === 1 ? exact[0] : placed.length === 1 ? placed[0] : null;
    if (pick) return { status: pick.exact ? "exact" : pick.approx ? "approx" : "between", parsed: t, ...pick };
    const list = exact.length ? exact : placed;
    return { status: "choices", parsed: t, choices: list.map((h) => ({ label: h.label, exact: h.exact, lat: h.lat, lon: h.lon })) };
  }
  return { status: "not-found", parsed: p };
}

/**
 * Suggestions while typing "71 Main St W Ham…": streets whose name starts with what was typed, then words of the type,
 * direction or town. Returns up to `limit` { label, street } with the civic number in front.
 */
export async function suggest(q, io, { limit = 4 } = {}) {
  if (!looksLikeAddress(q)) return [];
  const p = parse(q);
  if (!p) return [];
  // the words after the civic number (a unit in front taken off first), commas dropped; the last word may be partial
  const text = up(q).replace(POSTAL, " ").trim()
    .replace(new RegExp(`^${UNIT_WORD}\\s*[A-Z]?\\d+[A-Z]?\\s*[,-]?\\s*(?=\\d)`), "")
    .replace(/^[A-Z]{0,2}\d+[A-Z]?\s*-\s*(?=\d)/, "");
  const afterCivic = text.replace(/^\d+\s*(?:[A-Z](?![A-Z0-9])|1\/2)?\s*,?\s+/, "");
  let u = words(afterCivic.replace(new RegExp(`\\b${UNIT_WORD}\\s*[A-Z]?\\d+[A-Z]?\\b`, "g"), " "));
  // a province typed at the end ("… Kingston ON"), not the street itself
  while (u.length > 2 && /^(ONTARIO|ONT|ON|CANADA)$/.test(u[u.length - 1])) u.pop();
  if (!u.length) return [];
  let typeHint = "";
  if (u.length > 1 && FR_LEAD.has(u[0])) typeHint = TYPES[u.shift()] || "";
  if (u.length > 1 && /^(HWY|HIGHWAY)$/.test(u[0])) { typeHint = "HWY"; u.shift(); }
  const first = keyWord(u[0]);
  if (first.replace(/[^A-Z0-9]/g, "").length < 2) return [];
  const shard = (await io.loadShard(shardOf(first))) || [];
  const partialLast = !/[\s,]$/.test(q);
  const out = [];
  for (const s of shard) {
    const nameT = s.k.split(" ");
    let i = 0, ok = true, partial = false;
    for (; i < nameT.length && i < u.length; i++) {
      if (keyWord(u[i]) === nameT[i]) continue;
      if (i === u.length - 1 && partialLast && nameT[i].startsWith(u[i])) { partial = true; continue; }
      ok = false; break;
    }
    if (!ok) continue;
    const fullName = !partial && i >= nameT.length;
    // the rest: type, direction, town words, in any order
    const tail = new Set([s.y, s.d, ...s.t.flatMap((x) => x.split(" "))].filter(Boolean));
    let townHit = false, tailOk = true;
    for (let j = i; j < u.length; j++) {
      const w = u[j];
      const last = j === u.length - 1 && partialLast;
      if (TYPES[w] && TYPES[w] === s.y) continue;
      if (DIRS[w] && DIRS[w] === s.d) continue;
      if (tail.has(keyWord(w))) { if (s.t.some((x) => x.split(" ").includes(keyWord(w)))) townHit = true; continue; }
      if (last && [...tail].some((x) => x.startsWith(w))) { if (s.t.some((x) => x.split(" ").some((y) => y.startsWith(w)))) townHit = true; continue; }
      if (last && (Object.keys(TYPES).some((x) => x.startsWith(w) && TYPES[x] === s.y) || Object.keys(DIRS).some((x) => x.length > 1 && x.startsWith(w) && DIRS[x] === s.d))) continue;
      tailOk = false; break;
    }
    if (!tailOk) continue;
    // "Rue …" or "Highway …" typed first: streets of that type come first, others still show (old Highway 38 is "38 Rd")
    const typeOk = !typeHint || s.y === typeHint;
    const inRange = p.civic >= s.lo && p.civic <= s.hi;
    const score = (townHit ? 1000 : 0) + (inRange ? 400 : 0) + (typeOk ? 300 : 0) + (fullName ? 200 : 0) + Math.min(199, Math.log2(1 + (s.r || 1)) * 12);
    out.push({ s, score });
  }
  out.sort((a, b) => b.score - a.score || a.s.n.localeCompare(b.s.n));
  // the best few: is the number itself on the street? (one small file each, cached). A street split by mailing town
  // (Yonge St in Toronto and in North York, Notre Dame St in Russell and Embrun) is offered only where the number is.
  const top = out.slice(0, limit * 3);
  for (const o of top) { const h = await onStreet(o.s, p.civic, p.sfx, io.loadBucket); o.exact = !!h?.exact; if (o.exact) o.score += 500; }
  const group = (o) => `${o.s.k}|${o.s.y}|${o.s.d}|${o.s.c}`;
  const has = new Set(top.filter((o) => o.exact).map(group));
  const kept = top.filter((o) => o.exact || !has.has(group(o)));
  out.length = 0;
  out.push(...kept);
  out.sort((a, b) => b.score - a.score || a.s.n.localeCompare(b.s.n));
  const seen = new Set();
  const res = [];
  for (const { s } of out) {
    const label = `${p.civic}${p.sfx} ${placeLabel(s)}`;
    if (seen.has(label)) continue;
    seen.add(label);
    res.push({ label, street: s });
    if (res.length >= limit) break;
  }
  return res;
}
