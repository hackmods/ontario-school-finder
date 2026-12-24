// /search/ page: full results with filters, "near me", and address search: placed on this site from the address index
// (address-search.js); only what the index can't place goes to the NRCan Geolocation Service.
import { asTyped, qs, qsa, esc, icon, norm, loadIndex, loadBoards, loadPostSecondary, SYSTEMS, km, fmtKm, GRADE_ORDER, gradeName, gradesOffered, settled, t, u, num, LANG, levelMatches, earlyPress } from "./lib.js";
import { searchAll, findColleges, ASKS_COLLEGES, mended, onlyKind, phoneSearch, codeIn, looksLikeAddress, inDefaultSearch } from "./search.js";
import { PROGRAMS } from "./school-query.js";
import { topics } from "./search-topics.js";
import { nearest, locate } from "./near.js";
import { schoolRow } from "./results.js";
import { lazyMap, addSchoolLayer, pointsFC, boundsOf } from "./maps.js";
import { areasAt } from "./area-lookup.js";
import { placeAddress, placePostal } from "./address-search.js";

const root = qs("[data-results]");
const input = qs("#sq");
const params = new URLSearchParams(location.search);
const q = (params.get("q") || "").trim();
if (input) input.value = q;
// the full placeholder is cut off in a phone-width box; the hint below the box spells out every option
if (input && matchMedia("(max-width: 480px)").matches) input.placeholder = t("School, city, postal code…");

const GEOCODER = `https://www.geolocator.api.geo.ca/geolocation/${LANG}/locate`;
let lastGeocode = 0;

const filters = { level: "all", lang: "all", sys: "all", prog: "all", grade: params.get("grade") || "all", sector: "all" };
// the SHSM sectors, A to Z: c = the code in the search index (ss), s = the sector page's address, n = the name
const SHSM = JSON.parse(qs("#shsm-sectors")?.textContent || '{"sectors":[]}');
const asked = SHSM.sectors.find((x) => x.s === params.get("sector"));
if (asked) Object.assign(filters, { prog: "sh", sector: asked.c }); // an address with a sector is a search for SHSM schools
let base = [];
let distances = null;
let everyone = null; // every school, nearest first, when the results are around a point
let heading = "";
let shown = 30;
let mapRows = [];
let mapRef = null;
let sortBy = ""; // "" = the default for the kind of search: nearest first for a location, best match for text, A to Z for a postal area
let narrow = () => true; // what else the words ask for (Catholic, the GTA), for "near me"
let textSearch = true; // a postal-area search lists schools A to Z already, so it has no "best match" order
let showUnknownGrades = false;
// First Nation schools are left out unless asked for (?fn=1, the note under the filters, or the First Nation chip)
let includeFN = params.get("fn") === "1";
const fnShown = (r) => includeFN || filters.sys === "first-nation" || inDefaultSearch(r);
if (!GRADE_ORDER.includes(filters.grade)) filters.grade = "all";

// A school "offers" a grade when the Ministry's grade range includes it. A missing range is unknown, not
// "no": those schools are counted and can be shown on request instead of silently disappearing.
const gradeState = (r) => {
  if (filters.grade === "all") return "yes";
  const g = gradesOffered(r.g);
  return g == null ? "unknown" : g.includes(filters.grade) ? "yes" : "no";
};

const hasSector = (r, code) => !!r.ss && r.ss.split(",").includes(code);

// keep a choice in the address so the results can be shared or bookmarked
function keep(key, value) {
  const p = new URLSearchParams(location.search);
  if (value) p.set(key, value);
  else p.delete(key);
  history.replaceState(null, "", `${location.pathname}${p.toString() ? `?${p}` : ""}`);
}

// The 60 schools nearest to a point. With a sector chosen, the filters pick first: few schools have any one sector, so the
// nearest 60 of every kind can hold none, though one is a little farther away.
const NEAR = 60;
function closest() {
  if (!everyone) return;
  base = (filters.sector === "all" ? everyone : applyFilters(everyone, { withFN: true, withUnknown: true })).slice(0, NEAR);
  distances = new Map(base.map((r) => [r.id, r.d]));
}

function around(rows, at) {
  everyone = nearest(rows, at, { limit: Infinity });
  closest();
}

function applyFilters(rows, { withFN = false, anySector = false, withUnknown = false } = {}) {
  return rows.filter(
    (r) => (withFN || fnShown(r)) && levelMatches(filters.level, r.l) && (filters.lang === "all" || r.lang === filters.lang) && (filters.sys === "all" || r.sys === filters.sys) && (filters.prog === "all" || PROGRAMS[filters.prog](r))
      && (anySector || filters.sector === "all" || hasSector(r, filters.sector))
      && (gradeState(r) === "yes" || ((showUnknownGrades || withUnknown) && gradeState(r) === "unknown")),
  );
}

// Order: best match (the search's own order), A to Z, or nearest first (straight-line, when there is a location).
// There is deliberately no ordering by results: this is not a leaderboard.
function sorted(rows) {
  const by = sortBy || (distances ? "dist" : textSearch ? "rel" : "az");
  if (by === "az") return [...rows].sort((a, b) => a.n.localeCompare(b.n, "en-CA", { sensitivity: "base" }));
  if (by === "dist" && distances) return [...rows].sort((a, b) => (distances.get(a.id) ?? 1e9) - (distances.get(b.id) ?? 1e9));
  return rows;
}

function gradeSelect() {
  const opts = [["all", t("Any grade")], ...GRADE_ORDER.map((g) => [g, t(gradeName(g))])];
  return `<label class="sel"><span>${t("Grade")}</span><select data-grade>${opts.map(([v, name]) => `<option value="${v}"${filters.grade === v ? " selected" : ""}>${esc(name)}</option>`).join("")}</select></label>`;
}

// the sectors of the schools the other filters leave, and the one chosen even when they leave none of its schools
function sectorSelect() {
  if (filters.prog !== "sh") return "";
  const rows = applyFilters(everyone || base, { anySector: true });
  const opts = [["all", t("Any sector")], ...SHSM.sectors.filter((x) => x.c === filters.sector || rows.some((r) => hasSector(r, x.c))).map((x) => [x.c, x.n])];
  return `<label class="sel shsm-sector"><span>${t("Sector")}</span><select data-sector>${opts.map(([v, name]) => `<option value="${v}"${filters.sector === v ? " selected" : ""}>${esc(name)}</option>`).join("")}</select></label>`;
}

function sortSelect() {
  const by = sortBy || (distances ? "dist" : textSearch ? "rel" : "az");
  const opts = [...(distances ? [["dist", t("Nearest first (straight line)")]] : textSearch ? [["rel", t("Best match")]] : []), ["az", t("Name, A to Z")]];
  if (opts.length < 2) return ""; // a postal area lists A to Z only: no choice to offer
  return `<label class="sel"><span>${t("Order")}</span><select data-sort>${opts.map(([v, name]) => `<option value="${v}"${by === v ? " selected" : ""}>${esc(name)}</option>`).join("")}</select></label>`;
}

function chipGroup(name, label, opts) {
  // the label shows beside the chips (the group keeps it as its accessible name, so it is not read twice)
  return `<div class="filter-row"><span class="filter-label" aria-hidden="true">${label}</span><div class="chips" role="group" aria-label="${label}">${opts
    .map(([v, text]) => `<button class="chip${filters[name] === v ? " on" : ""}" type="button" data-f="${name}" data-v="${v}" aria-pressed="${filters[name] === v}">${text}</button>`)
    .join("")}</div></div>`;
}

function unknownNote(n) {
  if (n === 1) return showUnknownGrades ? t("1 school has no published grade range and is included.") : t("1 school has no published grade range.");
  return showUnknownGrades ? t("{n} schools have no published grade range and are included.", { n: num(n) }) : t("{n} schools have no published grade range.", { n: num(n) });
}

function unknownBtn(n) {
  return showUnknownGrades ? (n === 1 ? t("Hide it") : t("Hide them")) : n === 1 ? t("Show it") : t("Show them");
}

// "nursing" or "welding diploma": the career pages, college programs and university subjects that match, loaded after the
// schools are on the page. With no school to show they come before "No schools match"; with schools they are one line above them.
let programsHTML = "";

// The colleges and universities the words name ("mcmaster", "Queen's nursing"), each a link to its page here. The box above offers
// the same ones as you type. A town alone ("Ottawa") is a search for its schools. `few`: no school matched, so a university's
// affiliated colleges count too, and "universities in Hamilton" is a question about them. `mend`: nothing matched, so the name may be
// misspelled. Returns { shown: how many, rest: the other words, fixed: the words put right }.
let namedHTML = "";
async function collegesNamed(words, { few = false, towns = false, mend = false } = {}) {
  const list = await loadPostSecondary(), kind = /\b(college|universit|polytechnic)/.test(norm(words));
  if (!list.length || (towns && !kind)) return { shown: 0 };
  const { names, campuses, campusFirst, places, generic, rest, fixed } = await findColleges(list, words, mend);
  const whole = (r) => ({ r, name: (LANG === "fr" && r.nf) || r.n });
  let found = [...names.map(whole), ...(few || campusFirst ? campuses.map(({ r, name, own }) => ({ r, name, own, part: true })) : [])].slice(0, 3);
  // "colleges in toronto", "windsor college": the ones there, the first three when the town's schools show below
  const there = !found.length && (kind || (few && fixed)) ? places.slice(0, few ? 12 : 3).map(whole) : [], all = generic || there.length > 0; // all: the list of every one too
  found = [...found, ...there];
  const row = ({ r, name, part, own }) => `<a class="card row-link" href="${u(`/${r.t === "c" ? "college" : "university"}/${r.id}/${part ? "#campuses" : ""}`)}"><span class="main"><span class="t">${esc(name)}</span><span class="s">${esc([
    own ? t("Campus") : part ? t("Affiliated college") : r.t === "c" ? t("Public college") : t("Public university"), part ? (LANG === "fr" && r.nf) || r.n : (r.p || []).slice(0, 3).join(", ")].filter(Boolean).join(" · "))}</span></span><span class="chev">${icon("chev")}</span></a>`;
  namedHTML = found.length || all ? `<h2>${t("Colleges and universities")}</h2><div class="career-hits" data-ps-named style="margin-bottom:20px">${found.map(row).join("")}${all ? `<a class="card row-link" href="${u("/colleges-universities/")}"><span class="main"><span class="t">${t("All colleges and universities")}</span><span class="s">${t("Ontario’s public colleges and universities, A to Z")}</span></span><span class="chev">${icon("chev")}</span></a>` : ""}</div>` : "";
  return { shown: found.length + (all ? 1 : 0), rest, fixed };
}
async function programResults(alone, found) {
  const { careers: work, programs: a, subjects: b, degrees: c } = found || (await (await import("./ps-programs.js")).searchStudy(q));
  const usable = (x) => (x && (alone || !x.fixed) ? x.topical : []);
  const careers = usable(work), colleges = usable(a), unis = usable(b), listed = usable(c);
  const programs = colleges.length + unis.length + listed.length;
  if (!careers.length && !programs) return;
  const degreesUrl = u(`/postsecondary/universities/programs/?q=${encodeURIComponent(q)}`);
  const all = u(`/colleges-universities/programs/?q=${encodeURIComponent(q)}`);
  const some = [
    ...careers.slice(0, 3).map((x) => `<a href="${u(x.href)}">${t("Career: {title}", { title: esc(x.title) })}</a>`),
    colleges.length ? `<a href="${all}">${colleges.length === 1 ? t("1 approved college program") : t("{n} approved college programs", { n: num(colleges.length) })}</a>` : "",
    listed.length ? `<a href="${degreesUrl}">${listed.length === 1 ? t("1 university program") : t("{n} university programs", { n: num(listed.length) })}</a>` : "",
    unis.length ? `<a href="${u("/postsecondary/universities/subjects/")}?q=${encodeURIComponent(q)}">${unis.length === 1 ? t("1 university subject") : t("{n} university subjects", { n: num(unis.length) })}</a>` : "",
  ].filter(Boolean).join(" · ");
  if (!alone) {
    programsHTML = `<p class="small" style="margin:0 0 16px">${t("Also matching “{q}”:", { q: esc(q) })} ${some}</p>`;
  } else {
    // one row per program title, A to Z, with the number of colleges approved to offer it (the full list has the part-time versions too)
    const titles = new Map();
    for (const r of colleges) if (!r.partTime || colleges.every((x) => x.partTime)) titles.set(r.title, (titles.get(r.title) || new Set()).add(r.ci));
    const rows = [...titles].slice(0, 8);
    const list = (items) => `<ul class="tiles pg-results">${items.map(([href, title, sub]) => `<li><a class="row-link" href="${esc(href)}"><span class="main"><span class="t">${esc(title)}</span><span class="s">${esc(sub)}</span></span></a></li>`).join("")}</ul>`;
    const fixed = a?.fixed || b?.fixed || c?.fixed || work?.fixed;
    const note = fixed ? `<p class="small muted">${t("Nothing matches “{q}”. Showing results for “{fixed}”.", { q: esc(q), fixed: esc(asTyped(q, fixed)) })}</p>` : "";
    programsHTML = `${note}${careers.length ? `<h2>${t("Careers")}</h2><div class="career-hits">${careers.map((x) => `<a class="card row-link" href="${u(x.href)}"><span class="main"><span class="t">${esc(x.title)}</span><span class="s">${t("Requirements, pay and related programs")}</span></span><span class="chev">${icon("chev")}</span></a>`).join("")}</div>` : ""}
      ${programs ? `<h2>${t("College and university programs")}</h2>` : ""}
      ${colleges.length ? `<h3>${t("College programs")}</h3>${list(rows.map(([title, set]) => [u(`/colleges-universities/programs/?q=${encodeURIComponent(title)}`), title, set.size === 1 ? t("1 college approved to offer it") : t("{n} colleges approved to offer it", { n: num(set.size) })]))}
        <p><a class="btn" href="${all}">${colleges.length === 1 ? t("See the approved program") : t("See all {n} approved programs", { n: num(colleges.length) })}</a></p><p class="small muted">${t("Approved is not the same as offered. Check with the college.")}</p>` : ""}
      ${listed.length ? `<h3>${t("University programs")}</h3>${list(listed.slice(0, 8).map((r) => [r.url || r.uni.l, r.name, [r.uni.name, r.credential].filter(Boolean).join(" · ")]))}
        <p><a class="btn" href="${degreesUrl}">${listed.length === 1 ? t("See the listed program") : t("See all {n} listed programs", { n: num(listed.length) })}</a></p><p class="small muted">${t("Listed by the university when checked. Ask whether it is taking applications.")}</p>` : ""}
      ${unis.length ? `<h3>${t("University subjects")}</h3>${list(unis.slice(0, 8).map((s) => [u(s.href), s.title, s.n === 1 ? t("1 university reported students") : t("{n} universities reported students", { n: num(s.n) })]))}
        ${unis.length > 8 ? `<p><a class="btn" href="${u("/postsecondary/universities/subjects/")}?q=${encodeURIComponent(q)}">${t("See all {n} university subjects", { n: num(unis.length) })}</a></p>` : ""}` : ""}`;
  }
  const slot = qs("[data-ps-results]", root);
  if (slot) slot.innerHTML = programsHTML;
}

function render(extraTop = "") {
  closest();
  const rows = sorted(applyFilters(base));
  const unknown = filters.grade === "all" ? 0 : base.filter((r) => gradeState(r) === "unknown").length;
  // how many First Nation schools the other filters would show, for the note that offers them
  const fnHidden = includeFN || filters.sys !== "all" ? 0 : applyFilters(base, { withFN: true }).length - rows.length;
  const fnNote = fnHidden ? `<p class="small muted" style="margin:0">${fnHidden === 1 ? t("1 First Nation school also matches. First Nation schools are left out of search unless you ask for them.") : t("{n} First Nation schools also match. First Nation schools are left out of search unless you ask for them.", { n: num(fnHidden) })} <button class="linkish" type="button" data-fn>${fnHidden === 1 ? t("Show it") : t("Show them")}</button></p>`
    : includeFN && filters.sys === "all" && base.some((r) => !inDefaultSearch(r)) ? `<p class="small muted" style="margin:0">${t("First Nation schools are included.")} <button class="linkish" type="button" data-fn>${t("Leave them out")}</button></p>` : "";
  const gradeNote = filters.grade === "all" ? "" : `<p class="small muted" style="margin:0">${t("Showing schools whose Ministry grade range includes {grade}. Check with the school: grades can change, and a program may start in a later grade.", { grade: esc(t(gradeName(filters.grade)).toLowerCase()) })}${unknown ? ` ${unknownNote(unknown)} <button class="linkish" type="button" data-unknown>${unknownBtn(unknown)}</button>` : ""}</p>`;
  // the schools the language and system buttons speak for; a button in use is always shown
  const pool = everyone && filters.sector !== "all" ? everyone.filter((r) => hasSector(r, filters.sector)) : base;
  const sysOpts = [["all", t("All systems")], ...Object.entries(SYSTEMS).filter(([k]) => k === filters.sys || pool.some((r) => r.sys === k)).map(([k, v]) => [k, t(v)])];
  const progOpts = [["all", t("All programs")], ["fi", t("French Immersion")], ["ef", t("Extended French")], ["sh", t("Specialist High Skills Major")], ["ap", t("Advanced Placement (AP)")], ["ib", t("International Baccalaureate (IB)")], ["cc", t("Child care in the building")], ["ba", t("Before- or after-school care")], ["eo", t("EarlyON in the building")]].filter(([k]) => k === "all" || k === filters.prog || base.some((r) => PROGRAMS[k](r)));
  const sector = SHSM.sectors.find((x) => x.c === filters.sector);
  const sectorNote = sector ? `<p class="small muted" style="margin:0" data-sector-note>${t("Ask the school whether the program is running and has room.")} <a href="${u(`/guides/shsm/${sector.s}/`)}">${t("Every school on the {year} {sector} list", { year: SHSM.year, sector: esc(sector.n) })}</a></p>` : "";
  root.innerHTML = `${namedHTML}<div data-ps-results>${programsHTML}</div>${extraTop}
    ${base.length ? `<div class="toolbar"><h2 style="margin:0;font-size:1.25rem">${heading}</h2><span class="results-count" data-count>${rows.length === 1 ? t("1 school") : t("{n} schools", { n: num(rows.length) })}</span></div>
    <div style="display:grid;grid-template-columns:minmax(0,1fr);gap:10px;margin-bottom:14px">
      ${chipGroup("level", t("Level"), [["all", t("All levels")], ["E", t("Elementary")], ["S", t("Secondary")]])}
      ${filters.lang !== "all" || pool.some((r) => r.lang === "F") ? chipGroup("lang", t("Language"), [["all", t("English and French")], ["E", t("English")], ["F", t("French")]]) : ""}
      ${sysOpts.length > 2 ? chipGroup("sys", t("System"), sysOpts) : ""}
      ${progOpts.length > 1 ? chipGroup("prog", t("Programs"), progOpts) : ""}
      <div class="sel-row">${sectorSelect()}${gradeSelect()}${sortSelect()}</div>
      ${sectorNote}
      ${gradeNote}
      ${fnNote}
    </div>
    <div class="results-layout">
      <div class="map-shell results-map"><div class="map" data-map="results" role="group" aria-label="${esc(t("Map of these results"))}"></div><div class="map-fallback" data-map-fallback><div>${t("Map loads with JavaScript.")}</div></div><button class="btn btn-sm map-more" type="button" data-map-all hidden></button></div>
      <div class="results-list">
        ${rows.length ? `<div class="card" style="padding:4px 16px"><ul class="list">${rows.slice(0, shown).map((r) => schoolRow(r, { distance: distances?.get(r.id) })).join("")}</ul></div>` : `<div class="note"><div><p>${fnHidden ? t("No schools match with these filters. The First Nation schools that match are left out: use “Show them” above.") : t("No schools match with these filters. Try a wider choice in one of the rows above.")}</p></div></div>`}
        ${rows.length > shown ? `<p style="text-align:center;margin-top:16px"><button class="btn" type="button" data-more>${t("Show {n} more", { n: num(Math.min(30, rows.length - shown)) })}</button></p>` : ""}
      </div>
    </div>` : ""}`;
  for (const b of qsa("[data-f]", root)) {
    b.addEventListener("click", () => {
      filters[b.dataset.f] = b.dataset.v;
      if (filters.prog !== "sh" && filters.sector !== "all") {
        filters.sector = "all";
        keep("sector", "");
      }
      shown = 30;
      render(extraTop);
      qs(`[data-f="${b.dataset.f}"][data-v="${b.dataset.v}"]`, root)?.focus(); // the redraw replaced the chip that was pressed
    });
  }
  qs("[data-more]", root)?.addEventListener("click", () => {
    shown += 30;
    render(extraTop);
  });
  qs("[data-grade]", root)?.addEventListener("change", (e) => {
    filters.grade = e.target.value;
    shown = 30;
    keep("grade", filters.grade === "all" ? "" : filters.grade);
    render(extraTop);
    qs("[data-grade]", root)?.focus();
  });
  qs("[data-sector]", root)?.addEventListener("change", (e) => {
    filters.sector = e.target.value;
    shown = 30;
    keep("sector", SHSM.sectors.find((x) => x.c === filters.sector)?.s);
    render(extraTop);
    qs("[data-sector]", root)?.focus();
  });
  qs("[data-sort]", root)?.addEventListener("change", (e) => {
    sortBy = e.target.value;
    render(extraTop);
    qs("[data-sort]", root)?.focus();
  });
  qs("[data-fn]", root)?.addEventListener("click", () => {
    includeFN = !includeFN;
    keep("fn", includeFN ? "1" : "");
    shown = 30;
    render(extraTop);
    qs("[data-fn]", root)?.focus();
  });
  qs("[data-unknown]", root)?.addEventListener("click", () => {
    showUnknownGrades = !showUnknownGrades;
    render(extraTop);
  });
  document.dispatchEvent(new CustomEvent("osf:compare"));
  mapRows = rows.slice(0, 300);
  const m = qs('[data-map="results"]', root);
  if (m) {
    lazyMap(m, { map: { center: [-79.4, 44], zoom: 6 } }, (map, gl) => {
      mapRef = map;
      addSchoolLayer(map, gl, "schools", pointsFC(mapRows), { radius: 5 });
      if (!mapRows.length) return;
      // D10: a name search can match a school far from all the others ("Niagara Street" in another city). The map
      // opens on where most results are and offers the rest, instead of zooming out over half the province.
      const all = mapRows.map((r) => [r.x, r.y]);
      const main = mainCluster(mapRows);
      const away = mapRows.length - main.length;
      map.fitBounds(boundsOf(main.map((r) => [r.x, r.y])), { padding: 36, maxZoom: 14, duration: 0 });
      const btn = qs("[data-map-all]", root);
      if (away && btn) {
        btn.textContent = away === 1 ? t("1 result is outside this view: show it") : t("{n} results are outside this view: show them", { n: num(away) });
        btn.hidden = false;
        btn.onclick = () => { map.fitBounds(boundsOf(all), { padding: 36, maxZoom: 14 }); btn.hidden = true; };
      }
    });
  }
}

// The results near the middle of the group: those within three times the typical spread of the median point (and at
// least 30 km). Points beyond that are set aside only when they are a quarter of the results or fewer.
function mainCluster(rows) {
  if (rows.length < 4) return rows;
  const med = (xs) => { const v = [...xs].sort((a, b) => a - b); return v[Math.floor(v.length / 2)]; };
  const c = { y: med(rows.map((r) => r.y)), x: med(rows.map((r) => r.x)) };
  const d = rows.map((r) => km([c.x, c.y], [r.x, r.y]));
  const d80 = [...d].sort((a, b) => a - b)[Math.floor(d.length * 0.8)];
  const limit = Math.max(3 * d80, 30);
  const main = rows.filter((r, i) => d[i] <= limit);
  return main.length && rows.length - main.length <= rows.length / 4 ? main : rows;
}

function empty(msg) {
  root.innerHTML = `<div class="note"><div><p>${msg}</p></div></div>`;
}

// "Your area school (board map)": the boards that publish attendance areas, tested against one exact point. Shown only
// for an address match; for a postal code (the centre of its area) it says so and is marked approximate.
const NEAR_BOARD = 40; // km: farther than this, a French-language or Catholic board's nearest school is not a local choice
/** The board of the nearest school in each public system, without the boards already answered: [{ b, bn }]. */
async function boardsNear(at, answered) {
  const near = {};
  for (const r of await loadIndex()) {
    if (!/^(english|french)-(public|catholic)$/.test(r.sys) || r.x == null) continue;
    const d = km(at, [r.x, r.y]);
    if (d <= NEAR_BOARD && !(near[r.sys]?.d <= d)) near[r.sys] = { d, b: r.b, bn: r.bn };
  }
  return Object.values(near).sort((a, b) => a.d - b.d).filter((x) => !answered.has(x.bn));
}

// approx: true for the geolocator's postal-area centre, "rural" for a rural code placed at the middle of its addresses
// rough: the point is too far off to test against a map, so only the boards are named
async function areaCard(at, approx = false, rough = false) {
  const hits = rough ? [] : await areasAt(at);
  const others = await boardsNear(at, new Set(hits.map((a) => a.b)));
  if (!hits.length && !others.length) return "";
  const ask = others.length ? `<div data-area-ask><p>${hits.length ? t("We have no map for these other boards near here. Ask each one which school serves your address:") : t("We have no map from the boards near here. Ask each one which school serves your address:")}</p><div class="chips">${others.map((b) => `<a class="chip" href="${u(`/board/${b.b}/`)}">${esc(b.bn)}</a>`).join("")}</div><p class="small muted hint">${t("Catholic and French-language boards have their own rules on <a href=\"{url}\">who can enrol</a>.", { url: u("/guides/who-can-enrol/") })}</p></div>` : "";
  if (!hits.length) return `<div class="card area-school" data-area-school><h2>${t("Which school is yours?")}</h2>${ask}</div>`;
  const lv = { elementary: t("Elementary"), secondary: t("Secondary") };
  return `<div class="card area-school" data-area-school><h2>${t("Your area school (board map)")}</h2>${approx ? `<p class="small" style="margin:0">${approx === "rural" ? t("For the middle of this rural postal code’s addresses only: it can span several attendance areas. Use your street address for the one that applies.") : t("For the centre of the postal area only: a postal code can span several attendance areas. Use your street address for the one that applies.")}</p>` : ""}<ul>${hits
    .map((a) => `<li><a href="${u(`/school/${encodeURIComponent(a.id)}/`)}"><strong>${esc(a.n)}</strong></a> <span class="muted">· ${esc(a.b)}${lv[a.l] ? ` · ${esc(lv[a.l])}` : ""}</span></li>`)
    .join("")}</ul><p class="small muted hint">${t("From the attendance areas boards publish themselves (no licence stated; shown while we ask each board for permission). Only the board decides which school serves an address: boundaries change and some streets have exceptions.")}</p>${ask}</div>`;
}

// "Search near L2J 2Z7": placed from the address index (the building nearest the middle of the code's addresses), on this
// site. A code the index doesn't have goes to the Natural Resources Canada geolocator (as /about/#privacy says), which
// places a full postal code at the centre of its postal area (qualifier INTERPOLATED_CENTROID); the page says so.
async function postalNear(postal) {
  const code = `${postal.slice(0, 3)} ${postal.slice(3)}`;
  root.innerHTML = `<p class="loading">${t("Looking up that postal code…")}</p>`;
  const local = await placePostal(postal);
  if (local) return showNear([local.lon, local.lat], {
    heading: t("Schools nearest to {place}", { place: esc(code) }),
    // a rural code (second character 0) covers a village or a whole area; an urban one is a block or a building
    card: local.rural ? "rural" : true,
    note: local.rural
      ? t("{code} is a rural postal code, which can cover a whole village and the roads around it, so distances are measured from the middle of its addresses and are approximate. Type your street address for a closer match. The closest school is not always your designated school — check with the board.", { code: esc(code) })
      : t("Postal code placed with Statistics Canada’s National Address Register, on this site: the code was not sent anywhere. Distances are straight lines. The closest school is not always your designated school — check with the board."),
  });
  return postalNearGeocoder(code);
}

// Natural Resources Canada for a code the address index doesn't have (a brand-new one)
async function postalNearGeocoder(code) {
  // no answer, or a code it doesn't know: the schools of the code's area, rather than a dead end
  const areaOnly = async () => {
    const there = (await loadIndex()).filter((r) => r.f === code.slice(0, 3));
    base = there.filter(narrow);
    const placed = there.filter((r) => r.x != null);
    const mean = (k) => placed.reduce((sum, r) => sum + r[k], 0) / placed.length;
    const card = placed.length ? await areaCard([mean("x"), mean("y")], true, true) : ""; // too rough for a map: it names the boards
    distances = everyone = null;
    textSearch = false;
    heading = t("Schools in postal area {fsa}", { fsa: esc(code.slice(0, 3)) });
    render(`${guides}${card}<div class="note" style="margin-bottom:16px"><div><p>${t("We couldn’t place {code} right now, so these are the schools in its area, <a href=\"{url}\">{fsa}</a>. For distances, type your street address.", { code: esc(code), fsa: esc(code.slice(0, 3)), url: u(`/fsa/${encodeURIComponent(code.slice(0, 3))}/`) })}</p></div></div>`);
  };
  const wait = 2000 - (Date.now() - lastGeocode);
  if (wait > 0) await new Promise((r) => setTimeout(r, wait));
  lastGeocode = Date.now();
  root.innerHTML = `<p class="loading">${t("Looking up that postal code…")}</p>`;
  let js;
  try {
    const r = await fetch(`${GEOCODER}?q=${encodeURIComponent(code)}`, { signal: AbortSignal.timeout(12000) });
    js = await r.json();
  } catch {
    return areaOnly();
  }
  const hit = (Array.isArray(js) ? js : []).find((x) => /PostalCode/.test(x.type || "") && x.geometry);
  if (!hit) return areaOnly();
  const at = hit.geometry.coordinates;
  const rows = await loadIndex();
  around(rows.filter(narrow), at);
  textSearch = false;
  const centroid = /CENTROID/.test(hit.qualifier || "") || String(hit.title || "").replace(/\s/g, "").length < 6;
  heading = centroid ? t("Schools nearest to the centre of postal area {fsa}", { fsa: esc(code.slice(0, 3)) }) : t("Schools nearest to {place}", { place: esc(code) });
  const card = await areaCard(at, centroid);
  const note = centroid
    ? t("The Natural Resources Canada geolocation service places a postal code at the centre of its postal area ({fsa}), not at the exact code, so these distances are measured from that point and are approximate. Type your street address in the search box for a closer match. The closest school is not always your designated school — check with the board.", { fsa: esc(code.slice(0, 3)) })
    : t("Postal code matched by the Natural Resources Canada Geolocation Service. Distances are straight lines. The closest school is not always your designated school — check with the board.");
  render(`${guides}${card}<div class="note" style="margin-bottom:16px"><div><p>${note}</p></div></div>`);
}

// Results around one point: the nearest 60 schools, the board-map card (card: true, "approx" with its caveat, or false
// when the point is too rough to say), and a note.
async function showNear(at, { heading: h, note, card: withCard = true }) {
  const rows = await loadIndex();
  around(rows.filter(narrow), at);
  textSearch = false;
  heading = h;
  const card = await areaCard(at, withCard === true ? false : withCard, !withCard);
  render(`${guides}${card}<div class="note" style="margin-bottom:16px"><div><p>${note}</p></div></div>`);
}

// A typed address: placed on this site first; several streets that fit become a choice; what the index can't place
// (street corners, very new streets) goes to the geolocation service as before.
async function addressSearch(text, { fallbackToText = false } = {}) {
  root.innerHTML = `<p class="loading">${t("Looking up that address…")}</p>`;
  const r = await placeAddress(text);
  const close = t("Distances are straight lines. The closest school is not always your designated school — check with the board.");
  if (r.status === "exact") return showNear([r.lon, r.lat], { heading: t("Schools nearest to {place}", { place: esc(r.label) }), note: `${t("Address found in Statistics Canada’s National Address Register, on this site: what you typed was not sent anywhere.")} ${close}` });
  if (r.status === "between") return showNear([r.lon, r.lat], { heading: t("Schools nearest to {place}", { place: esc(r.label) }), note: `${t("That house number isn’t in Statistics Canada’s National Address Register, so it is placed between the nearest numbers on the street. What you typed was not sent anywhere.")} ${close}` });
  if (r.status === "approx") return showNear([r.lon, r.lat], { heading: t("Schools nearest to {place}", { place: esc(r.label) }), card: false, note: `${t("That house number isn’t in Statistics Canada’s National Address Register and the numbers around it are far apart, so it is placed only roughly. What you typed was not sent anywhere.")} ${close}` });
  if (r.status === "choices") {
    base = [];
    root.innerHTML = `<div class="card" data-address-choices><h2>${t("Which address?")}</h2><p class="muted" style="margin-top:0">${t("More than one street matches “{q}”. Choose yours:", { q: esc(text) })}</p><ul>${r.choices
      .slice(0, 12).map((c) => `<li><a href="${u(`/search/?q=${encodeURIComponent(c.label)}&address=1`)}">${esc(c.label)}</a></li>`).join("")}</ul><p class="small muted hint">${t("Adding the town to the address finds it directly, for example “{example}”.", { example: esc(r.choices[0].label) })}</p></div>`;
    return;
  }
  if (fallbackToText) return false;
  return addressSearchGeocoder(text);
}

async function addressSearchGeocoder(text) {
  const wait = 2000 - (Date.now() - lastGeocode);
  if (wait > 0) await new Promise((r) => setTimeout(r, wait));
  lastGeocode = Date.now();
  root.innerHTML = `<p class="loading">${t("Looking up that address…")}</p>`;
  let js;
  try {
    const r = await fetch(`${GEOCODER}?q=${encodeURIComponent(text.includes("ON") || /ontario/i.test(text) ? text : `${text}, Ontario`)}`);
    js = await r.json();
  } catch {
    return empty(t("The address service didn’t answer. Try a postal code or the name of your town instead."));
  }
  const hit = (Array.isArray(js) ? js : []).find((x) => /Ontario/.test(x.title || ""));
  if (!hit) return empty(t("We couldn’t find “{text}” in Ontario. Try adding the town, or search by postal code.", { text: esc(text) }));
  const at = hit.geometry.coordinates;
  const rows = await loadIndex();
  around(rows, at);
  heading = t("Schools nearest to {place}", { place: esc(hit.title) });
  const exact = /POSITION|ADDRESS/i.test(hit.qualifier || "");
  const card = await areaCard(at, false, !exact);
  render(`${card}<div class="note" style="margin-bottom:16px"><div><p>${exact ? t("Address matched by the Natural Resources Canada Geolocation Service. Distances are straight lines. The closest school is not always your designated school — check with the board.") : t("Address matched by the Natural Resources Canada Geolocation Service (matched to the street or area, not the exact address). Distances are straight lines. The closest school is not always your designated school — check with the board.")}</p></div></div>`);
}

// What the words were taken to mean, with the way back: "Showing: Catholic · Secondary."
function readNote(res) {
  const r = res.read, f = res.filters;
  const PROG = { fi: t("French Immersion"), ef: t("Extended French"), sh: t("Specialist High Skills Major"), ap: t("Advanced Placement (AP)"), ib: t("International Baccalaureate (IB)"), cc: t("Child care in the building"), ba: t("Before- or after-school care"), eo: t("EarlyON in the building") };
  const say = { prog: (v) => PROG[v], grade: (v) => t(gradeName(v)), lang: (v) => (v === "F" ? t("French-language schools") : t("English-language schools")), level: (v) => (v === "S" ? t("Secondary") : t("Elementary")) };
  const parts = [...r.boards.map((b) => esc(b.name)), r.gta ? t("Greater Toronto Area (Toronto, Peel, York, Durham and Halton)") : "", r.catholic && !r.byName ? t("Catholic schools") : "", ...Object.entries(f).map(([k, v]) => say[k](v))].filter(Boolean);
  const none = res.missing.map((k) => say[k](r[k]));
  if (!parts.length && !none.length) return "";
  return `<p class="small muted" style="margin:0 0 12px" data-read-note>${parts.length ? t("From your words, showing: {what}.", { what: parts.join(" · ") }) : ""} ${none.length ? t("None of these schools is listed for: {what}.", { what: none.join(" · ") }) : ""} <a href="${u(`/search/?q=${encodeURIComponent(q)}&words=1`)}">${t("Search for these words in names only")}</a></p>`;
}

let guides = ""; // the guides for the words beside a postal code, and those words put right
const guideCards = (res, code) => {
  const list = res.read ? topics(res.read, res.q, code) : [];
  return list.length ? `<div class="career-hits" data-guides style="margin-bottom:16px">${list.map((x) => `<a class="card row-link" href="${x.href}"><span class="main"><span class="t">${esc(x.title)}</span><span class="s">${esc(x.text)}</span></span><span class="chev">${icon("chev")}</span></a>`).join("")}</div>` : "";
};

const nearCard = () => `<div class="card" data-near-card style="margin-bottom:16px"><h2 style="margin-top:0">${t("Schools near you")}</h2><p>${t("Use your location, or type your address or postal code in the search box. Your position stays in this tab.")}</p><p style="margin:0"><button class="btn btn-primary" type="button" data-near-go>${icon("locate")}${t("Use my location")}</button></p></div>`;

async function run() {
  if (!q && params.get("near") === "me") { // "Schools near me" in the suggestions
    qs("[data-near-me]")?.click();
    return;
  }
  if (!q) return;
  let rows, boards;
  try {
    [rows, boards] = await Promise.all([loadIndex(), loadBoards()]);
  } catch {
    return empty(t("Search is unavailable right now. Please try again shortly."));
  }
  if (params.get("address") === "1") return addressSearch(q);
  const phoned = await phoneSearch(rows, q).catch(() => false);
  if (phoned === false) return empty(t("Phone numbers can’t be looked up right now. Try the school’s name or its city."));
  if (phoned) {
    if (!phoned.length) return empty(t("No school in the Ministry’s list has the phone number {phone}.", { phone: esc(q) }));
    includeFN = true;
    base = phoned;
    heading = t("Phone number {phone}", { phone: esc(q) });
    return render();
  }
  // what reads like a street address is searched as one; if the address index doesn't know it, the school search runs
  if (looksLikeAddress(q) && (await addressSearch(q, { fallbackToText: true })) !== false) return;
  const plain = params.get("words") === "1";
  // "catholic high schools near L5B 3C1": the code says where, the other words say which; a school's name beside it is a name
  const inWords = plain ? null : codeIn(q);
  let words = inWords ? inWords.rest : q, fixed = null; // the words to look up, without the code; and the same put right
  let res = searchAll(rows, boards, words, { limit: 5000, plain });
  const missed = () => res.kind === "text" && !res.allSchools.length && (!res.read?.any || res.read.rest.length > 0);
  const right = () => (inWords ? `${asTyped(inWords.rest, fixed)} ${inWords.code.replace(/^(...)(...)$/, "$1 $2")}` : asTyped(q, fixed));
  const note = () => (fixed ? `<p class="small muted" data-fixed>${t("Nothing matches “{q}”. Showing results for “{fixed}”.", { q: esc(q), fixed: esc(right()) })}</p>` : "");
  if (inWords) {
    if (missed() && (fixed = mended(rows, boards, words))) [words, res] = [fixed, searchAll(rows, boards, fixed, { limit: 5000 })]; // "Otawa, ON K1N 6N5"
    if (onlyKind(rows, boards, words)) {
      for (const [k, v] of Object.entries(res.filters)) if (!params.get(k)) filters[k] = v;
      narrow = res.narrow;
      guides = note() + guideCards(res, inWords.code); // "private schools near L5B 3X1": their list, above the public schools nearby
      res = searchAll(rows, boards, inWords.code);
      if (res.kind === "postal") return postalNear(res.postal);
    }
  }
  // nothing by that name: a career or a program may fit ("plumber"); only then is the spelling put right ("anna mcrea")
  const colleges = (mend) => collegesNamed(words, { few: !res.allSchools.length, towns: res.cities.length > 0, mend }).catch(() => ({ shown: 0 }));
  let named = res.kind === "text" && !plain && (!res.read?.any || ASKS_COLLEGES.test(norm(words))) ? await colleges() : { shown: 0 };
  let study;
  if (missed() && !plain) {
    if (!res.read?.any) study = await import("./ps-programs.js").then((m) => m.searchStudy(q)).catch(() => null);
    if (named.fixed) ({ study, fixed } = (await import("./ps-query.js")).sameCorrection(study, words, named.fixed)); // "colleges in hamiltn"
    else if (named.shown && study) study = (await import("./ps-query.js")).besideName(study, q, named.rest); // the college is spelled right
    const exact = named.shown || (study && Object.values(study).some((x) => x?.topical?.length && !x.fixed));
    const better = exact || inWords ? null : mended(rows, boards, q);
    if (better) {
      [fixed, words, res, study] = [better, better, searchAll(rows, boards, better, { limit: 5000 }), null];
      if (!res.read?.any) named = await colleges(); // "sheriden college": the college too, as when it is spelled right
    } else if (!exact && !res.read?.any) {
      named = await colleges(true);
      // one correction on the page, not two
      if (named.fixed) ({ study, fixed } = (await import("./ps-query.js")).sameCorrection(study, words, named.fixed));
    }
  }
  if (res.kind === "postal" && params.get("near") === "1") return postalNear(res.postal);
  let top = "";
  if (res.kind === "postal") {
    const code = `${res.postal.slice(0, 3)} ${res.postal.slice(3)}`;
    top += `<p class="search-near" style="margin:0 0 16px"><a class="btn btn-primary" data-search-near href="${u(`/search/?q=${encodeURIComponent(code)}&near=1`)}">${icon("pin")}${t("Search near {code}", { code: esc(code) })}</a> <span class="small muted">${t("Sorts schools by distance. The code is looked up on this site; only a code it doesn’t know is sent to Natural Resources Canada’s geolocation service.")}</span></p>`;
  }
  if (res.kind !== "text") {
    top += `${guides}<a class="card" href="${u(`/fsa/${res.fsa}/`)}" style="display:block;text-decoration:none;color:inherit;margin-bottom:16px"><p class="eyebrow" style="margin:0">${t("Postal area")}</p><h2 style="margin:.2em 0">${res.fsa}</h2><p class="muted" style="margin:0">${t("Map of the area, its schools, 2021 Census context and licensed child care →")}</p></a>`;
    base = res.schools.filter(narrow);
    heading = t("Schools in postal area {fsa}", { fsa: res.fsa });
    textSearch = false;
    if (!res.schools.length) top += `<div class="note"><div><p>${t("No school has a postal code starting with {fsa}. The area page lists the closest schools.", { fsa: res.fsa })}</p></div></div>`;
  } else {
    base = res.allSchools;
    narrow = res.narrow;
    for (const [k, v] of Object.entries(res.filters)) if (!params.get(k)) filters[k] = v;
    heading = res.read?.boards.length === 1 && !res.read.rest.length ? t("Schools of {board}", { board: esc(res.read.boards[0].name) })
      : res.cities.length === 1 && res.cities[0].count === base.length ? t("Schools in {city}", { city: esc(res.cities[0].name) }) : t("Results for “{q}”", { q: esc(fixed ? right() : q) });
    top += note();
    if (res.read) {
      if (res.read.near) top += nearCard();
      top += guideCards(res, inWords?.code) + readNote(res);
    }
    const townBoards = new Set(res.town?.boards.map((b) => b.n));
    if (res.town) {
      top += `<div class="town-boards" data-town-boards><h2>${t("School boards in {city}", { city: esc(res.town.name) })}</h2><div class="chips">${res.town.boards.map((b) => `<a class="chip" href="${u(`/board/${b.n}/`)}">${esc(b.name)}</a>`).join("")}</div></div>`;
    }
    res.boards = res.boards.filter((b) => !townBoards.has(b.n));
    if (res.boards.length) {
      top += `<div class="chips" style="margin-bottom:16px">${res.boards.map((b) => `<a class="chip" href="${u(`/board/${b.n}/`)}">${t("Board: {name}", { name: esc(b.name) })}</a>`).join("")}</div>`;
    }
    if (!base.length && looksLikeAddress(q)) return addressSearch(q);
    if (!base.length && (named.shown || res.read?.topics.length || res.read?.near)) {
      // the college, the guide or the button above is the answer
    } else if (!base.length) {
      top += `<div class="note"><div><p>${t("No schools match “{q}”. Try fewer words, a city, the first 3 characters of a postal code, or <a href=\"{url}\">search it as an address</a>.", { q: esc(q), url: u(`/search/?q=${encodeURIComponent(q)}&address=1`) })}</p><p>${t("Private schools have <a href=\"{url}\">their own list</a>.", { url: u(`/private-schools/?q=${encodeURIComponent(q)}`) })}</p></div></div>`;
    } else if (looksLikeAddress(q)) {
      top += `<p class="small"><a href="${u(`/search/?q=${encodeURIComponent(q)}&address=1`)}">${t("Search “{q}” as a street address instead →", { q: esc(q) })}</a></p>`;
    }
  }
  render(top);
  // colleges and careers, unless the words were plainly about schools ("schools near me" is no one's trade)
  const r = res.read;
  if (res.kind === "text" && !(r && (base.length || !r.rest.length) && (r.near || r.topics.length || r.boards.length || r.level || r.grade || r.prog || r.catholic || r.gta))) programResults(!base.length && !r?.topics.length, study).catch(() => {});
}

root.addEventListener("click", (e) => e.target.closest("[data-near-go]") && qs("[data-near-me]")?.click()); // survives a redraw

qs("[data-near-me]")?.addEventListener("click", async (e) => {
  const btn = e.currentTarget;
  btn.disabled = true;
  try {
    const { at, rows } = await locate(qs("[data-near-status]"));
    around(rows.filter(narrow), at);
    programsHTML = namedHTML = "";
    heading = t("Schools nearest to you");
    history.replaceState(null, "", u("/search/")); // the filters stay on, so they stay in the address too
    keep("sector", SHSM.sectors.find((x) => x.c === filters.sector)?.s);
    keep("grade", filters.grade === "all" ? "" : filters.grade);
    keep("fn", includeFN ? "1" : "");
    if (input) input.value = "";
    render(`<div class="note" style="margin-bottom:16px"><div><p>${t("Your location stays in this tab only. Distances are straight lines; the closest school is not always your designated school.")}</p></div></div>`);
  } catch {
    /* message shown */
  } finally {
    btn.disabled = false;
  }
});

// "Use my location" pressed before this script loaded: it waits for the page's own search, whose results would replace it
const early = earlyPress(qs(".search-actions"));
run().finally(() => { settled(); early?.click(); });
