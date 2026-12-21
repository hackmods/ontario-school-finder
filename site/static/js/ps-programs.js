// The approved college programs, ready to search: the program search page and the site search share this list.
import { LANG, dataUrl } from "./lib.js";
import { searcher, pad } from "./ps-query.js";

const fr = LANG === "fr";
let programs, subjects;

/** { colleges, creds, rows, search } or null when the list doesn't load. The rows are A to Z by title, then college. */
export function loadPrograms() {
  programs ||= fetch(dataUrl("/data/college-programs-index.json")).then((r) => (r.ok ? r.json() : null)).catch(() => null).then((data) => {
    if (!data) return (programs = null);
    const colleges = data.colleges.map((c) => ({ ...c, name: (fr && c.nf) || c.n }));
    const creds = data.creds.map((c) => (fr ? c[1] : c[0]));
    const rows = data.rows.map(([ci, cr, title, cip, id, aps, ministry]) => {
      const [en, french, code] = data.cips[cip];
      const c = colleges[ci];
      const name = title.replace(/^\(P-T\)\s*/i, ""); // the Ministry's list marks part-time programs in the title
      return { ci, cr, title, name, partTime: name !== title, id, aps, ministry, code, field: fr ? french : en, credential: data.creds[cr][0], cities: c.c,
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
