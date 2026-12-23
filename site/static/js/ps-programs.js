// The approved college programs, ready to search: the program search page and the site search share this list.
import { LANG, dataUrl, norm, num, t, u } from "./lib.js";
import { searcher, pad } from "./ps-query.js";

const fr = LANG === "fr";
let programs, subjects, degrees, careers;

// Intake statuses from colleges' own sites: [["2027-09", 0], …]. A start month that has begun is left out.
const thisMonth = new Intl.DateTimeFormat("sv-SE", { timeZone: "America/Toronto" }).format(new Date()).slice(0, 7);
const upcoming = (list) => (list || []).filter(([term]) => !term || term > thisMonth);
/** "September 2027: open · January 2028: suspended · as of December 21, 2026", or "" */
export function statusLine(list, checked) {
  const words = [t("Open"), t("Waitlisted"), t("Opening soon"), t("Closed"), t("Suspended")];
  const day = (s, options) => new Intl.DateTimeFormat(fr ? "fr-CA" : "en-CA", { ...options, timeZone: "UTC" }).format(new Date(s + "T00:00:00Z"));
  const terms = Map.groupBy ? Map.groupBy(upcoming(list), ([term]) => term) : upcoming(list).reduce((m, x) => m.set(x[0], [...(m.get(x[0]) || []), x]), new Map());
  const parts = [...terms].map(([term, found]) => {
    const word = found.map(([, s]) => words[s]).join(" / ");
    return term ? t("{when}: {status}", { when: day(term + "-01", { month: "long", year: "numeric" }), status: word }) : word;
  });
  return parts.length ? [...parts, t("as of {date}", { date: day(checked, { dateStyle: "long" }) })].join(" · ") : "";
}

/** { colleges, creds, rows, search } or null when the list doesn't load. The rows are A to Z by title, then college. */
export function loadPrograms() {
  programs ||= fetch(dataUrl("/data/college-programs-index.json")).then((r) => (r.ok ? r.json() : null)).catch(() => null).then((data) => {
    if (!data) return (programs = null);
    const colleges = data.colleges.map((c) => ({ ...c, name: (fr && c.nf) || c.n }));
    const creds = data.creds.map((c) => (fr ? c[1] : c[0]));
    const rows = data.rows.map(([ci, cr, title, cip, id, aps, ministry, statuses]) => {
      const [en, french, code] = data.cips[cip];
      const c = colleges[ci];
      const name = title.replace(/^\((?:P-T|T-P)\)\s*/i, ""); // the Ministry's list marks part-time programs in the title, in English or French
      return { ci, cr, title, name, partTime: name !== title, id, aps, ministry, code, field: fr ? french : en, credential: data.creds[cr][0], cities: c.c, statuses: upcoming(statuses), checked: c.sd,
        topic: pad(title, en, french), text: pad(title, en, french, c.n, c.nf) };
    });
    return { colleges, creds, rows, search: searcher(rows) };
  });
  return programs;
}

/** University subjects from the Ministry's enrolment file: { rows, search } or null. */
export function loadSubjects() {
  subjects ||= fetch(dataUrl("/data/university-subjects-index.json")).then((r) => (r.ok ? r.json() : null)).catch(() => null).then((data) => {
    if (!data) return (subjects = null);
    const rows = data.map(([en, french, code, href, n]) => ({ title: fr ? french : en, code, href, n, text: pad(en, french, code) }));
    return { rows, search: searcher(rows) };
  });
  return subjects;
}

/** Undergraduate programs as each university's own site listed them: { rows, search } or null. A to Z by name, then university. */
export function loadDegrees() {
  degrees ||= fetch(dataUrl("/data/degree-programs-index.json")).then((r) => (r.ok ? r.json() : null)).catch(() => null).then((data) => {
    if (!data) return (degrees = null);
    const unis = data.unis.map((x) => ({ ...x, name: (fr && x.nf) || x.n }));
    const rows = data.rows.map(([i, name, credential, url, lang, areas, key, nameFr]) => {
      const uni = unis[i];
      return { uni, key: `${uni.id}/${key}`, name: (fr && nameFr) || name, credential, url, lang: fr && nameFr ? "fr" : lang, areas, cities: uni.c,
        topic: pad(name, nameFr), text: pad(name, nameFr, credential, credential?.replaceAll(".", ""), uni.n, uni.nf) };
    });
    return { rows, search: searcher(rows) };
  });
  return degrees;
}

/** "Also: 17 university programs", under one program search, for the same words in the other. to: "colleges" or "universities". */
export async function alsoFound(el, query, to) {
  el.dataset.for = query;
  const data = query ? await (to === "colleges" ? loadPrograms() : loadDegrees()) : null;
  if (el.dataset.for !== query) return; // the words changed while the list loaded
  const n = data?.search(query)?.topical.length || 0;
  el.hidden = !n;
  if (!n) return;
  const label = to === "colleges" ? (n === 1 ? t("1 approved college program also matches") : t("{n} approved college programs also match", { n: num(n) }))
    : n === 1 ? t("1 listed university program also matches") : t("{n} listed university programs also match", { n: num(n) });
  el.innerHTML = `<a href="${u(to === "colleges" ? "/colleges-universities/programs/" : "/postsecondary/universities/programs/")}?q=${encodeURIComponent(query)}">${label}</a>`;
}

/** The career pages: { rows, search } or null. A to Z by title in the page's language. */
function loadCareers() {
  careers ||= fetch(dataUrl("/data/careers-index.json")).then((r) => (r.ok ? r.json() : null)).catch(() => null).then((data) => {
    if (!data) return (careers = null);
    const rows = data.map(([en, french, href, words]) => ({ title: fr ? french : en, href, text: pad(en, french, words) })).sort((a, b) => a.title.localeCompare(b.title, LANG));
    return { rows, search: searcher(rows) };
  });
  return careers;
}

// Jobs with a licence of their own and no career page here. The everyday words tie each to a neighbour (a dentist to dental
// hygiene), which suits a list of programs but would send someone to another job's requirements. Written as norm() leaves them.
const OTHER_JOBS = ["dentist", "dentists", "dentiste", "dentistes", "social worker", "social workers", "travailleur social", "travailleuse sociale", "travailleurs sociaux",
  "registered nurse", "registered nurses", "infirmiere autorisee", "infirmier autorise"];

/** Everything the site search offers about studying for q: { careers, programs, subjects, degrees }, each a search() result (or
    undefined when its list didn't load). A career follows the words the program lists understood: their spelling correction, and
    without the campus city ("plumber toronto"). It corrects a word itself only when no program matched at all. */
export async function searchStudy(q) {
  const [work, ...lists] = await Promise.all([loadCareers(), loadPrograms(), loadSubjects(), loadDegrees()]);
  const [a, b, c] = lists.map((l) => l?.search(q));
  const found = [a, b, c].filter((x) => x?.topical.length);
  const read = found.find((x) => !x.fixed) || found[0];
  const city = norm(read?.city || "");
  const words = norm(read?.fixed || q);
  const hit = work?.search(city ? ` ${words} `.replace(` ${city} `, " ") : words);
  const usable = hit && !(hit.fixed && read) && !OTHER_JOBS.some((job) => ` ${hit.fixed || words} `.includes(` ${job} `));
  return { careers: hit && { ...hit, topical: usable ? hit.topical : [], fixed: (usable && (hit.fixed || read?.fixed)) || null }, programs: a, subjects: b, degrees: c };
}
