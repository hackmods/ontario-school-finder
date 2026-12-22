// /map/ — every school, with optional area layers. Each layer is labelled with exactly what it is.
import { qs, qsa, loadIndex, dataUrl, num, t, levelMatches, earlyPress } from "./lib.js";
import { lazyMap, addSchoolLayer, addArea, removeArea, pointsFC, LAYER_COLORS, setSchoolFilter, addCommunities, addCampuses, removeCampuses } from "./maps.js";

const container = qs('[data-map="explore"]');
// every system starts ticked, First Nation schools included (they were off until 2026-12-14): the boxes say what shows
const state = { level: "all", prog: "all", systems: new Set(qsa("[data-system]").filter((x) => x.checked).map((x) => x.dataset.system)), area: qs('input[name="area"]:checked')?.value || "none" };
// the same program flags as search: fi/ef = Ministry FSL list, fb/eb = the board's own Immersion / Extended French list
const PROG_FILTERS = {
  fi: ["any", [">", ["get", "fi"], 0], [">", ["get", "fb"], 0]],
  ef: ["any", [">", ["get", "ef"], 0], [">", ["get", "eb"], 0]],
  sh: [">", ["get", "sh"], 0],
  // ap/ib = the College Board's AP Course Ledger / the IB Schools of Ontario list, apb/ibb = the board's own list
  ap: ["any", [">", ["get", "ap"], 0], [">", ["get", "apb"], 0]],
  ib: ["any", ["!=", ["get", "ib"], ""], [">", ["get", "ibb"], 0]],
  // in the building, from the licensed child care file and the EarlyON list, matched by street address
  cc: [">", ["get", "cc"], 0],
  ba: ["any", [">", ["get", "ba"], 0], [">", ["get", "bab"], 0]],  // licensed, or a program the board runs itself
  eo: [">", ["get", "eo"], 0],
};
// the same tests on a search-index row, for the count under the filters
const PROG_TESTS = { fi: (r) => r.fi || r.fb, ef: (r) => r.ef || r.eb, sh: (r) => r.sh, ap: (r) => r.ap || r.apb, ib: (r) => r.ib || r.ibb, cc: (r) => r.cc, ba: (r) => r.ba || r.bab, eo: (r) => r.eo };
// whole sentences per program, so each language can word them its own way
const SHOWING = {
  all: (what) => t("Showing {what}", { what }),
  fi: (what) => t("Showing {what} with French Immersion", { what }),
  ef: (what) => t("Showing {what} with Extended French", { what }),
  sh: (what) => t("Showing {what} with a Specialist High Skills Major (SHSM)", { what }),
  ap: (what) => t("Showing {what} with Advanced Placement (AP) courses", { what }),
  ib: (what) => t("Showing {what} with an International Baccalaureate (IB) programme", { what }),
  cc: (what) => t("Showing {what} with licensed child care in the building", { what }),
  ba: (what) => t("Showing {what} with before- or after-school care in the building (licensed, or run by the board)", { what }),
  eo: (what) => t("Showing {what} with an EarlyON centre in the building", { what }),
};
const cache = new Map();
let allRows = [];

// "Showing 114 schools with Advanced Placement (AP) courses": a tap on a filter says what it did,
// even before the map has loaded or when the matching schools are off screen
function showCount() {
  const el = qs("[data-map-count]");
  if (!el || !allRows.length) return;
  const n = allRows.filter((r) => state.systems.has(r.sys) && levelMatches(state.level, r.l) && (!PROG_TESTS[state.prog] || PROG_TESTS[state.prog](r))).length;
  const what = n === 1 ? t("1 school") : t("{n} schools", { n: num(n) });
  let msg = (SHOWING[state.prog] || SHOWING.all)(what);
  if (!n && state.level === "E" && ["sh", "ap"].includes(state.prog)) msg += ". " + t("This is a high school program: choose Secondary or All.");
  else if (!n && !state.systems.size) msg += ". " + t("Tick a school system below to show its schools.");
  el.textContent = msg;
}
function update() {
  if (mapRef) setSchoolFilter(mapRef, "schools", schoolFilter());
  showCount();
}
let mapRef, glRef;

async function geo(name) {
  if (!cache.has(name)) cache.set(name, fetch(dataUrl(`/data/geo/${name}`)).then((r) => r.json()));
  return cache.get(name);
}

function schoolFilter() {
  const f = ["all", ["in", ["get", "sys"], ["literal", [...state.systems]]]];
  if (state.level !== "all") f.push(["in", ["get", "l"], ["literal", [state.level, "B", "U"]]]); // "B": teaches both levels; "U": level not confirmed
  if (PROG_FILTERS[state.prog]) f.push(PROG_FILTERS[state.prog]);
  return f;
}

// First Nation schools: most have no agreed pin yet, so their communities are drawn whenever the system is shown
let names;
async function drawCommunities() {
  const map = mapRef;
  if (!map) return;
  if (!state.systems.has("first-nation")) return removeArea(map, "communities");
  try {
    addCommunities(map, glRef, "communities", await geo("first-nation-communities.geojson"), names || {});
  } catch {
    /* layer failed to load; schools still shown */
  }
}

// colleges and universities: their own layer, off until ticked (never counted as schools); one box per kind
const campusKinds = () => new Set(qsa("[data-campuses]").filter((x) => x.checked).map((x) => x.dataset.campuses));
async function drawCampuses() {
  const map = mapRef;
  if (!map) return;
  const kinds = campusKinds();
  if (!kinds.size) return removeCampuses(map, "campuses");
  try {
    addCampuses(map, glRef, "campuses", await geo("post-secondary.geojson"), { kinds });
  } catch {
    /* layer failed to load; schools still shown */
  }
}

async function drawArea() {
  const map = mapRef;
  if (!map) return;
  for (const id of ["area-fsa", "area-board", "area-nearest", "area-official"]) removeArea(map, id);
  const opts = qs("[data-area-options]");
  opts.hidden = !["board", "nearest", "official"].includes(state.area);
  qs("[data-area-level-wrap]").hidden = !["nearest", "official"].includes(state.area);
  // official areas come per level from each board, so the system choice doesn't apply
  for (const el of [qs('label[for="area-system"]'), qs("[data-area-system]")]) if (el) el.hidden = state.area === "official";
  const sys = qs("[data-area-system]").value;
  const lvl = qs("[data-area-level]").value;
  try {
    if (state.area === "fsa") addArea(map, "area-fsa", await geo("fsa.geojson"), { color: LAYER_COLORS.fsa, fill: 0.05, width: 1.2 });
    if (state.area === "board") {
      const fc = await geo("boards.geojson");
      addArea(map, "area-board", { type: "FeatureCollection", features: fc.features.filter((f) => f.properties.system === sys) }, { color: LAYER_COLORS.board, fill: 0.07, width: 1.6 });
    }
    if (state.area === "nearest") addArea(map, "area-nearest", await geo(`nearest-${sys}-${lvl}.geojson`), { color: LAYER_COLORS.nearest, dashed: true, fill: 0.06, width: 1 });
    if (state.area === "official") addArea(map, "area-official", await geo(`official-${lvl}.geojson`), { color: LAYER_COLORS.official, fill: 0.08, width: 1.4 });
  } catch {
    /* layer failed to load; schools still shown */
  }
}

if (container) {
  lazyMap(container, { cooperative: false, locate: true, map: { center: [-79.6, 44.2], zoom: 6.2, minZoom: 4 } }, async (map, gl, info) => {
    mapRef = map;
    glRef = gl;
    const rows = allRows.length ? allRows : await loadIndex().catch(() => []);
    names = Object.fromEntries(rows.filter((r) => r.sys === "first-nation").map((r) => [r.id, r.n]));
    for (const k of qsa("[data-system]").map((x) => x.dataset.system)) {
      const c = qs(`[data-system-count="${k}"]`);
      if (c) c.textContent = num(rows.filter((r) => r.sys === k).length);
    }
    addSchoolLayer(map, gl, "schools", pointsFC(rows), { radius: 4.5, labels: 12 });
    map.setPaintProperty("schools", "circle-radius", ["interpolate", ["linear"], ["zoom"], 5, 2.2, 9, 4.5, 13, 7]);
    setSchoolFilter(map, "schools", schoolFilter());
    drawCommunities();
    drawCampuses();
    if (info?.restyle || state.area !== "none") drawArea();
  });
}

for (const b of qsa("[data-level]")) {
  b.addEventListener("click", () => {
    state.level = b.dataset.level;
    qsa("[data-level]").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", String(x === b)); });
    update();
  });
}
for (const b of qsa("[data-prog]")) {
  b.addEventListener("click", () => {
    state.prog = b.dataset.prog;
    qsa("[data-prog]").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", String(x === b)); });
    const about = qs("[data-prog-about]");
    if (about) about.hidden = state.prog === "all";
    for (const p of qsa("[data-about]")) p.hidden = p.dataset.about !== state.prog;
    const note = qs("[data-prog-note]");
    if (note) note.hidden = state.prog === "all";
    update();
  });
}
for (const c of qsa("[data-system]")) {
  c.addEventListener("change", () => {
    if (c.checked) state.systems.add(c.dataset.system);
    else state.systems.delete(c.dataset.system);
    update();
    if (c.dataset.system === "first-nation") drawCommunities();
  });
}
for (const r of qsa('input[name="area"]')) {
  r.addEventListener("change", () => {
    state.area = r.value;
    drawArea();
  });
}
qs("[data-area-system]")?.addEventListener("change", drawArea);
for (const c of qsa("[data-campuses]")) c.addEventListener("change", drawCampuses);
// how many campuses each box adds (the file is small; the layer itself waits for a tick)
geo("post-secondary.geojson").then((fc) => {
  for (const k of ["c", "u"]) {
    const el = qs(`[data-campus-count="${k}"]`);
    if (el) el.textContent = num(fc.features.filter((f) => f.properties.t === k).length);
  }
}).catch(() => {});
qs("[data-area-level]")?.addEventListener("change", drawArea);

// filters pressed before this script loaded; taken first, so the link's own press isn't one
const early = qsa(".map-filters [data-early]").map(earlyPress);
// a link can open the map on one program (/map/?prog=ap, from the AP and IB guide); a filter pressed early wins over it
const startProg = new URLSearchParams(location.search).get("prog");
if (startProg && startProg !== "all") qsa("[data-prog]").find((b) => b.dataset.prog === startProg)?.click();
for (const b of early) b?.click();

// the count needs only the index, not the map, so it shows straight away
loadIndex().then((rows) => { allRows = rows; showCount(); }).catch(() => {
  const el = qs("[data-map-count]");
  if (!el) return;
  el.classList.add("map-count-failed");
  el.textContent = t("The list of schools didn’t load, so the map shows none. Check your connection and reload the page.");
});
