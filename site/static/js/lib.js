// Small shared helpers. No dependencies.

// ---- language: pages under /fr/ are French (machine translation, unreviewed; English is the reference).
// t(text, vars) translates with the same catalogue the server pages use (site/i18n/fr/js-*.json
// and data.json, built into i18n-fr.js), falling back to English; u("/school/1/") links in the page's language.
export const LANG = document.documentElement.lang.startsWith("fr") ? "fr" : "en";
const DICT = LANG === "fr" ? (await import("./i18n-fr.js")).default : {};
export function t(s, vars) {
  let out = DICT[s] ?? s;
  if (vars) out = out.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? String(vars[k]) : m));
  return out;
}
const SHARED = /^\/data\/(?!(dictionary\/)?([?#]|$))|^\/static\/|^\/(favicon\.ico|sitemap\.xml|robots\.txt|build\.json)/;
export const u = (path) => (LANG !== "en" && path.startsWith("/") && !path.startsWith("//") && !SHARED.test(path) && !path.startsWith(`/${LANG}/`) ? `/${LANG}${path}` : path);
/** Numbers in the page's language (French: 1 234,5). */
export const num = (n, opts) => (n == null ? "" : Number(n).toLocaleString(LANG === "fr" ? "fr-CA" : "en-CA", opts));

export const SYSTEMS = {
  "english-public": "English public",
  "english-catholic": "English Catholic",
  "french-public": "French public",
  "french-catholic": "French Catholic",
  "first-nation": "First Nation",
  other: "Provincial or other",
};

export const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

/** Lower-case, strip accents and punctuation, unify "Saint/St./Ste" so searches forgive spelling. */
export function norm(s) {
  return String(s ?? "")
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/[’'`]/g, "")
    .replace(/[^a-z0-9]+/g, " ")
    .replace(/\b(saint|sainte|ste|st)\b/g, "st")
    .replace(/\s+/g, " ")
    .trim();
}

/** Corrected words (from norm) as the reader typed them: the words that didn't change keep their accents, capitals and apostrophes. */
export function asTyped(q, fixed) {
  const words = fixed.split(" ");
  if (norm(q).split(" ").length !== words.length) return fixed;
  return q.trim().split(/\s+/).map((typed) => {
    const was = norm(typed).split(" ").filter(Boolean), now = words.splice(0, was.length).join(" ").replace(/^([dl])'/, "$1");
    if (was.join(" ") === now) return typed;
    const [, open, bare, close] = /^([^\p{L}\p{N}]*)(.*?)([^\p{L}\p{N}]*)$/u.exec(typed); // the comma of "Otawa, ON" stays
    const article = now[0] === was[0][0] ? (/^[dl]['’]/i.exec(bare) || [""])[0] : ""; // "d'otawa"
    const word = article ? now.slice(1) : now;
    return open + article + (/^\p{Lu}/u.test(bare.slice(article.length)) ? word[0].toUpperCase() + word.slice(1) : word) + close;
  }).join(" ");
}

export const debounce = (fn, ms = 120) => {
  let t;
  return (...a) => {
    clearTimeout(t);
    t = setTimeout(() => fn(...a), ms);
  };
};

/** Local storage that never throws (private windows, blocked storage). */
export const store = {
  get(k, fallback = null) {
    try {
      const v = localStorage.getItem(k);
      return v == null ? fallback : JSON.parse(v);
    } catch {
      return fallback;
    }
  },
  set(k, v) {
    try {
      localStorage.setItem(k, JSON.stringify(v));
    } catch {
      /* storage unavailable: feature just won't persist */
    }
  },
};

export function km(a, b) {
  // haversine, a/b = [lon, lat]
  const R = 6371;
  const toR = (d) => (d * Math.PI) / 180;
  const dLat = toR(b[1] - a[1]);
  const dLon = toR(b[0] - a[0]);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(toR(a[1])) * Math.cos(toR(b[1])) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}

export const fmtKm = (d) => (d < 1 ? `${num(Math.round(d * 1000), { useGrouping: false })} m` : `${d < 10 ? num(d, { minimumFractionDigits: 1, maximumFractionDigits: 1 }) : num(Math.round(d), { useGrouping: false })} km`);

/** A grade range as the Ministry writes it ("JK-8"), in the page's language (French: "M-8"; JE = senior kindergarten). */
export const gradesText = (g) => (LANG === "fr" && g ? String(g).replace(/\bJK\b/g, "M").replace(/\bSK\b/g, "JE") : g || "");

export const levelName = (l) => (l === "E" ? t("Elementary") : l === "S" ? t("Secondary") : l === "B" ? t("Elementary and secondary") : l === "U" ? t("Level not confirmed") : l);
/** A level filter ("E" or "S") matches a school of that level, one that teaches both ("B") and one whose level isn't confirmed ("U"). */
export const levelMatches = (want, l) => want === "all" || l === want || l === "B" || l === "U";

// One program vocabulary for search, maps, school pages and Compare. Keep in step with
// PROGRAM_LABELS in site/family.py (pipeline/tests/test_family.py checks they match).
export const PROGRAM_LABELS = {
  "french-language": "French-language school",
  "french-immersion": "French Immersion",
  "extended-french": "Extended French",
  shsm: "Specialist High Skills Major",
  ap: "Advanced Placement (AP)",
  ib: "International Baccalaureate (IB)",
};
// IB programmes as the IB Schools of Ontario list writes them (keep in step with IB_NAMES in site/family.py)
export const IB_NAMES = { PYP: "Primary Years", MYP: "Middle Years", DP: "Diploma", CP: "Career-related" };
// the AP Course Ledger snapshot's school year (keep in step with AP_YEAR in site/family.py)
export const AP_YEAR = "2026-27";

/** Program badges for a search-index row or map point: fi/fb = French Immersion, ef/eb = Extended French (Ministry list / board's list). */
export function programBadges(r) {
  const out = [];
  if (r.lang === "F") out.push({ key: "french-language", label: t(PROGRAM_LABELS["french-language"]) });
  if (r.fi || r.fb) out.push({ key: "french-immersion", label: t(PROGRAM_LABELS["french-immersion"]) });
  if (r.ef || r.eb) out.push({ key: "extended-french", label: t(PROGRAM_LABELS["extended-french"]) });
  if (r.sh) out.push({ key: "shsm", label: +r.sh === 1 ? t("SHSM · 1 sector") : t("SHSM · {n} sectors", { n: r.sh }) });
  // ap = authorized AP courses (College Board Ledger), ib = IB programmes ("MYP,DP"); apb/ibb = the board's own list
  if (r.ap || r.apb) out.push({ key: "ap", label: !r.ap ? t("AP") : +r.ap === 1 ? t("AP · 1 course") : t("AP · {n} courses", { n: r.ap }) });
  if (r.ib || r.ibb) out.push({ key: "ib", label: r.ib ? t("IB · {programmes}", { programmes: String(r.ib).split(",").map((p) => t(IB_NAMES[p] || p)).join(", ") }) : t("IB") });
  return out;
}

export const badgesHTML = (r) => {
  const b = programBadges(r);
  return b.length ? `<span class="prog-badges">${b.map((x) => `<span class="badge badge-prog prog-${x.key}">${esc(x.label)}</span>`).join("")}</span>` : "";
};

// Grades in order; "K" is senior kindergarten (SK).
export const GRADE_ORDER = ["JK", "K", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"];
export const gradeName = (g) => (g === "JK" ? t("Junior kindergarten") : g === "K" ? t("Senior kindergarten") : t("Grade {g}", { g }));

/** "JK-8" -> ["JK", "K", "1", ... "8"]; null when the range is missing or unreadable (unknown, not "none"). */
export function gradesOffered(range) {
  const m = /^\s*(JK|SK|K|\d{1,2})\s*-\s*(JK|SK|K|\d{1,2})\s*$/i.exec(range || "");
  if (!m) return null;
  const fix = (g) => (g.toUpperCase() === "SK" ? "K" : g.toUpperCase());
  const i = GRADE_ORDER.indexOf(fix(m[1]));
  const j = GRADE_ORDER.indexOf(fix(m[2]));
  return i < 0 || j < 0 || i > j ? null : GRADE_ORDER.slice(i, j + 1);
}

// Every page carries the build's data version (<html data-v>). Data fetched with it can be cached
// for good, and the next build's pages ask for fresh copies straight away.
const DATA_V = document.documentElement.dataset.v || "";
export const dataUrl = (path) => (DATA_V ? `${path}${path.includes("?") ? "&" : "?"}v=${DATA_V}` : path);

let indexPromise;
/** The compact school index (one fetch, cached for the page). */
export function loadIndex() {
  indexPromise ||= fetch(dataUrl("/data/schools-index.json"))
    .then((r) => {
      if (!r.ok) throw new Error(`index ${r.status}`);
      return r.json();
    })
    .then((rows) => {
      for (const r of rows) {
        r._n = norm(r.n);
        r._c = norm(r.c);
        r._a = r.a ? norm(r.a) : ""; // First Nation schools: other names, community and sites
        r._b = norm(r.bn);
      }
      return rows;
    });
  return indexPromise;
}

let phonesPromise;
/** Phone number (ten digits) -> school ids. Loaded only when someone types a phone number. */
export function loadPhones() {
  return (phonesPromise ||= fetch(dataUrl("/data/school-phones.json")).then((r) => {
    if (!r.ok) throw new Error(`phones ${r.status}`);
    return r.json();
  }));
}

let boardsPromise;
// colleges and universities: a small list of their own (never mixed into the schools' index); empty if it fails
let psPromise;
export function loadPostSecondary() {
  psPromise ||= fetch(dataUrl("/data/post-secondary-index.json")).then((r) => (r.ok ? r.json() : [])).catch(() => []);
  return psPromise;
}

export function loadBoards() {
  boardsPromise ||= fetch(dataUrl("/data/boards-index.json")).then((r) => r.json());
  return boardsPromise;
}

export function el(html) {
  const t = document.createElement("template");
  t.innerHTML = html.trim();
  return t.content.firstElementChild;
}

export const icon = (name) => {
  const p = {
    school: '<path d="m3 10 9-5 9 5-9 5-9-5Z"/><path d="M7 12.5V17c0 1 2.2 2.5 5 2.5s5-1.5 5-2.5v-4.5"/>',
    pin: '<path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21Z"/><circle cx="12" cy="9.5" r="2.5"/>',
    city: '<path d="M4 21V9l6-3v15M10 21V4l10 4v13M3 21h18"/>',
    board: '<path d="M4 21V5l8-2v18M12 8l8 2v11M3 21h18"/>',
    work: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a1.5 1.5 0 0 1 1.5-1.5h3A1.5 1.5 0 0 1 15 5v2M3 12.5h18"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
    locate: '<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2.5"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>',
    check: '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    chev: '<path d="m9 6 6 6-6 6"/>',
    x: '<path d="M6 6l12 12M18 6 6 18"/>',
    heart: '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10Z"/>',
  }[name];
  return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${p}</svg>`;
};

export const qs = (s, r = document) => r.querySelector(s);
export const qsa = (s, r = document) => [...r.querySelectorAll(s)];
// Buttons show before the script that runs them has loaded, and theme.js remembers the last one pressed in a
// [data-early] group, or a lone button marked that way. Call this once the group's buttons work, then click what it returns (null = none was pressed).
export function earlyPress(group) {
  const b = group?.matches("[data-pressed]") ? group : group?.querySelector("[data-pressed]") || null;
  group?.removeAttribute("data-early");
  b?.removeAttribute("data-pressed");
  return b;
}

/** A page's results are in, or won't come: let go of the room held for them ([data-wait] in app.css). */
export const settled = () => document.querySelectorAll("[data-wait]").forEach((el) => el.removeAttribute("data-wait"));

/** Someone following a link here. Back and reload keep the place the reader had, so nothing should scroll then. */
export const arriving = () => !/reload|back/.test(performance.getEntriesByType("navigation")[0]?.type);

/** Go to an element on a page whose length has just changed, and stay there while things settle: the browser can still be running its
    own smooth scroll to where the element used to be, and adds the last step of it to ours (thousands of pixels on a slow phone).
    Lets go once the place has held for 10 frames, after 1.5 seconds, or as soon as the reader scrolls, taps or types. */
export function land(target) {
  const go = () => { target.scrollIntoView({ behavior: "instant" }); return scrollY; };
  const until = performance.now() + 1500, stop = new AbortController();
  for (const type of ["wheel", "touchstart", "pointerdown", "keydown"]) addEventListener(type, () => stop.abort(), { passive: true, signal: stop.signal });
  let held = 0;
  const hold = () => {
    if (stop.signal.aborted) return;
    const was = scrollY;
    held = Math.abs(go() - was) < 2 ? held + 1 : 0;
    if (held < 10 && performance.now() < until) requestAnimationFrame(hold);
    else stop.abort();
  };
  go();
  requestAnimationFrame(hold);
}
