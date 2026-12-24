// Search engine + accessible combobox. Auto-attaches to every [data-search] on the page.
import { asTyped, esc, norm, debounce, loadIndex, loadBoards, loadPostSecondary, loadPhones, levelName, gradesText, SYSTEMS, icon, qsa, t, u, num } from "./lib.js";
import { looksLikeAddress } from "./address.js";
import { addressSuggestions } from "./address-search.js";
import { readQuery, mendQuery, phoneIn, FILTERS } from "./school-query.js";
import { topics } from "./search-topics.js";

export { looksLikeAddress };

// First Nation schools are left out of search unless asked for, as private schools are (they have their own
// lists: /first-nation-schools/ and /private-schools/). A suggestion row and the results page offer them.
export const inDefaultSearch = (r) => r.sys !== "first-nation";

const SOFT = new Set(["school", "schools", "ecoles", "collegiate", "ps", "public", "catholic", "elementary", "secondary", "high", "the", "of", "cs", "ss", "es", "css", "chs", "ces", "hs", "sch", "college", "academy", "ecole", "elementaire", "secondaire", "catholique", "publique", "intermediate", "middle", "senior", "junior", "and", "de", "du", "la", "le"]);
const FSA_RE = /^[a-z]\d[a-z]$/;
const POSTAL_RE = /^[a-z]\d[a-z]\d[a-z]\d$/;

// Colleges and universities for the search box: every word typed starts a word of the name (or its French or legal
// name), or the words name a place with a campus. Words like "college" alone match nothing (the list page is offered).
const PS_GENERIC = new Set(["college", "colleges", "university", "universities", "universite", "universites", "of", "the", "de", "l", "campus", "polytechnic", "in", "near", "around", "at", "by", "for", "to", "a", "au", "en", "pour", "and", "et", "des", "les", "all", "list", "best", "top", "which", "what", "downtown", "city", "tous", "toutes", "liste", "meilleurs", "meilleures"]);
export function searchPostSecondary(list, q) {
  const words = norm(q).split(/[^a-z0-9]+/).filter(Boolean);
  let real = words.filter((w) => !PS_GENERIC.has(w));
  if (!words.length || norm(q).length < 3) return { names: [], places: [], campuses: [], generic: false };
  // "colleges in ontario", "which university": no name at all. "ontario tech" is one.
  const says = (kind) => words.some((w) => w.startsWith(kind)), plural = words.some((w) => /^(colleges|universit(ies|es))$/.test(w));
  if (!real.length || (words.length > 1 && real.every((w) => w === "ontario"))) return { names: [], places: [], campuses: [], generic: plural || says("college") || says("universit") || real.length > 0, bare: true };
  // "colleges in ottawa ontario"
  if (plural && real.includes("ontario")) real = real.filter((w) => w !== "ontario");
  const starts = (text) => { const ws = norm(text).split(/[^a-z0-9]+/); return real.every((w) => ws.some((x) => x.startsWith(w))); };
  const qn = real.join(" ");
  const hit = (x) => x && (starts(x) || norm(x).includes(qn));
  // where the town stands in its list of campuses, its main one first; -1 when it isn't there. "scarboro" is Scarborough.
  const inTown = (r) => (r.p || []).findIndex((p) => { const at = norm(p).split(/[^a-z0-9]+/).filter(Boolean).join(" "); return at === qn || (qn.length > 6 && at.startsWith(qn)); });
  const isPlace = (r) => inTown(r) >= 0;
  // r.a holds legal and former names ("Queen's University at Kingston", "UOIT"): a match there that is only one of
  // the institution's towns is a place match, so "Kingston" keeps the schools first
  // the words may say which kind ("colleges in toronto" isn't the University of Toronto), when there is one of that kind
  const kind = says("college") === says("universit") ? null : says("college") ? "c" : "u";
  let names = list.filter((r) => [r.n, r.nf].some(hit) || (hit(r.a) && !isPlace(r))), places = list.filter((r) => !names.includes(r) && isPlace(r)).sort((a, b) => inTown(a) - inTown(b));
  if (kind && [...names, ...places].some((r) => r.t === kind)) {
    // "windsor college": St. Clair College is there; the University of Windsor comes after it
    const others = plural || words.some((w) => /^(in|near|around|at|a|au)$/.test(w)) || names.some((r) => r.t === kind) ? [] : names;
    names = names.filter((r) => r.t === kind);
    places = [...places.filter((r) => r.t === kind), ...others];
  }
  const exact = (r) => [r.n, r.nf, ...(r.a || "").split(" · ")].some((x) => x && norm(x) === norm(q)); // "u of t" is one of them
  names.sort((x, y) => exact(y) - exact(x));
  // r.u: a university's affiliated colleges ("Huron University College"), each a result of its own. Many schools share
  // these names, so they come first only when the words also say it is a college or university.
  // r.sc: the short name of a university's own campus and its full name (["UTSC", "University of Toronto Scarborough"])
  const own = list.flatMap((r) => (r.sc || []).filter(([short]) => starts(short)).map(([short, name]) => ({ r, name: `${name} (${short})`, own: true })));
  const campuses = [...own, ...list.flatMap((r) => (r.u || []).filter(starts).map((name) => ({ r, name })))];
  return { names, places, campuses, campusFirst: own.length > 0 || (campuses.length > 0 && words.length > real.length),
    kind, generic: plural, rest: names.length ? undefined : qn }; // more than one: the list of all of them helps too, or answers it when none is in that town
}

/** Is it about colleges and universities whatever else it says ("best colleges in ontario")? */
export const ASKS_COLLEGES = /\b(colleges|universities|universites)\b/;

/** The colleges and universities the words mean, the same for the box and the results page: searchPostSecondary's answer; else a college's
    name among other words ("mcmaster nursing", with `rest`: "nursing"); else the same for the words put right (`fixed`), with `mend` or
    when the words ask for colleges ("colleges in hamiltn"). */
export async function findColleges(list, q, mend = false) {
  const out = searchPostSecondary(list, q), any = (x) => x.names.length + x.campuses.length + x.places.length > 0;
  if (any(out) || out.bare || !list.length || norm(q).length < 3) return out;
  const find = (await import("./ps-query.js")).collegeNamed(list);
  const named = (words) => { const hit = find(words); return hit ? { ...out, names: [hit.school.r], rest: hit.rest } : null; };
  const typed = named(q), fixed = typed || !(mend || out.generic) ? null : find.mend(q);
  const again = typed || (fixed && (named(fixed) || searchPostSecondary(list, fixed)));
  return again && any(again) ? { ...again, fixed } : out;
}

export function acronym(name) {
  const words = name.split(/[\s-]+/).filter(Boolean);
  if (words.length < 2) return "";
  const last = words[words.length - 1];
  const head = words.slice(0, -1).filter((w) => !/^(of|and|de|du|des|la|le)$/i.test(w));
  return (/^[A-Z]{2,}$/.test(last) ? head.map((w) => w[0]).join("") + last : words.map((w) => w[0]).join("")).toLowerCase();
}

export function classify(q) {
  const compact = q.toLowerCase().replace(/\s+/g, "");
  if (POSTAL_RE.test(compact)) return { kind: "postal", fsa: compact.slice(0, 3).toUpperCase(), postal: compact.toUpperCase() };
  if (FSA_RE.test(compact)) return { kind: "fsa", fsa: compact.toUpperCase() };
  return { kind: "text" };
}

/** A postal code among other words ("high schools near L5B 3C1"): { code, rest }, or null. The code by itself is classify()'s,
    and one after a street address is that address's. */
export function codeIn(q) {
  if (classify(q).kind !== "text" || looksLikeAddress(q)) return null;
  const m = /(?:^|\s)([klmnp]\d[a-z])(?:[\s-]?(\d[a-z]\d))?(?=$|[\s,.?!])/i.exec(q);
  return m && { code: (m[1] + (m[2] || "")).toUpperCase(), rest: (q.slice(0, m.index) + " " + q.slice(m.index + m[0].length)).trim() };
}

/** Every school whose name, other names or city has all the words, best match first. */
function match(rows, tokens, { qn, place, want = {}, initials = false }) {
  const hard = tokens.filter((t) => !SOFT.has(t));
  const useTokens = hard.length ? hard : tokens;
  const cities = new Map();
  const scored = [];
  for (const r of rows) {
    const nameT = r._nt || (r._nt = r._a ? [...r._n.split(" "), ...r._a.split(" ")] : r._n.split(" "));
    const cityT = r._ct || (r._ct = r._c.split(" "));
    let score = 0;
    let ok = true;
    for (const t of useTokens) {
      // "ab lucas" is A B Lucas: the letters of a short word start the words of the name, in order
      const inName = nameT.some((w) => w.startsWith(t)) || (initials && t.length < 4 && nameT.some((_, i) => [...t].every((c, j) => nameT[i + j]?.startsWith(c))));
      const inCity = cityT.some((w) => w.startsWith(t));
      if (!inName && !inCity && !(r.f && r.f.toLowerCase() === t)) {
        ok = false;
        break;
      }
      score += inName ? 25 : 0;
      score += inCity ? 12 : 0;
      if (nameT.includes(t)) score += 8;
    }
    if (!ok) continue;
    for (const t of tokens) if (SOFT.has(t) && nameT.some((w) => w.startsWith(t))) score += 6;
    if (r._n.startsWith(qn)) score += 60;
    if (r._n === qn) score += 80;
    if (r._c === place) {
      score += 30;
      cities.set(r.c, (cities.get(r.c) || 0) + 1);
    }
    // "westdale high school": the secondary school comes before the elementary one of the same name
    if (want.level && (r.l === want.level || r.l === "B")) score += 40;
    if (want.catholic && /catholic/.test(r.sys)) score += 20;
    if (want.lang && r.lang === want.lang) score += 20;
    score -= r.n.length / 50;
    scored.push([score, r]);
  }
  scored.sort((x, y) => y[0] - x[0] || x[1].n.localeCompare(y[1].n));
  return { list: scored.map((x) => x[1]), cities };
}

/** The boards with schools in a town, most schools first; the public, Catholic and French-language ones only. Words that ask
    for a board narrow them: "french school board toronto". */
function townBoards(rows, boards, place, read) {
  const asked = read?.topics.includes("board") ? read : {};
  const here = rows.filter((r) => r._c === place && /^(english|french)-/.test(r.sys) && (!asked.lang || r.sys.startsWith(asked.lang === "F" ? "french" : "english")) && (!asked.catholic || /catholic/.test(r.sys)));
  const count = {};
  for (const r of here) count[r.b] = (count[r.b] || 0) + 1;
  const list = Object.keys(count).sort((a, b) => count[b] - count[a]).map((n) => boards?.find((b) => b.n === n)).filter(Boolean);
  return list.length ? { name: here[0].c, boards: list } : null;
}

/** "écoles d'Ottawa": the article is taken off a town's name, unless a school's name has the words as they are typed. */
function towns(rows, q) {
  if (!/(^|\s)[dl]['’`]/i.test(q) || rows.some((r) => ` ${r._n}`.includes(` ${norm(q)}`))) return q;
  return q.replace(/(^|\s)([dl])['’`](\p{L}+)/giu, (all, space, article, word) => {
    const w = norm(word), joined = norm(article + word);
    return rows.some((r) => r._c.split(" ")[0] === w) && !rows.some((r) => r._c.split(" ")[0] === joined) ? `${space}${article} ${word}` : all;
  });
}

/**
 * What the query finds: schools, best match first, plus city and board matches.
 *   town       { name, boards }: the town the words name, with the boards that run schools there, most schools first
 *   read       what the words mean (school-query.js), or null when they are only a name or a place
 *   filters    the level, grade, program and language to start with; allSchools is the list before them
 *   narrow     true for a school the other words allow (Catholic, a board, the GTA)
 *   missing    a filter asked for that no school here has, so it was left out
 *   plain      searches the words as names only
 *   typing     the suggestion box: a lone word that starts a school's name is a name ("ib", "best")
 */
export function searchAll(rows, boards, q, { limit = 50, plain = false, typing = false } = {}) {
  q = towns(rows, q);
  const qn = norm(q);
  const out = { q, qn, ...classify(q), schools: [], allSchools: [], cities: [], boards: [], town: null, read: null, filters: {}, missing: [], total: 0, narrow: () => true };
  if (!qn) return out;
  if (out.kind !== "text") {
    out.schools = rows.filter((r) => r.f === out.fsa).sort((a, b) => a.n.localeCompare(b.n));
    return out;
  }
  const done = (list) => {
    const shown = list.filter((r) => Object.entries(out.filters).every(([k, v]) => FILTERS[k](r, v)));
    out.allSchools = list;
    out.total = shown.length;
    out.schools = shown.slice(0, limit);
    return out;
  };
  // the Ministry's school number, with or without its first zeros
  if (/^\d{4,6}$/.test(q.trim())) {
    const id = q.trim().padStart(6, "0");
    const found = rows.filter((r) => r.id === id);
    if (found.length) return done(found);
  }
  if (boards) {
    out.boards = boards
      .filter((b) => {
        const bn = norm(b.name);
        return bn.includes(qn) || acronym(b.name) === qn.replace(/\s/g, "") || (qn.length >= 3 && bn.split(" ").some((w) => w.startsWith(qn)));
      })
      .slice(0, 4);
  }
  const tokens = qn.split(" ").filter(Boolean);
  const inFull = rows.some((r) => ` ${r._n}`.includes(` ${qn}`)); // the words as typed are in a school's name
  let read = plain ? null : readQuery(q, boards);
  if (read && /\b(region|county)\b/.test(qn)) read = region(rows, q, read, inFull);
  // "ottawa school board": only the Catholic board has just the town's name, and no one said Catholic. The town and all its
  // boards answer that, not one of them.
  // So do "french school board toronto" and "conseil scolaire de Toronto", when the board with that name is an English one.
  const catholicOnly = () => read.boards.every((b) => /catholic/.test(b.sys)) && !/cathol|separate|cdsb|csb|csdc/.test(qn);
  const notFrench = () => (read.lang === "F" || /\bconseils?\b/.test(qn)) && !read.boards.some((b) => b.sys.startsWith("french"));
  if (read?.boards.length && (catholicOnly() || notFrench())) {
    const loose = readQuery(q);
    const named = loose.rest.filter((w) => !/^(boards?|conseils?)$/.test(w));
    if (named.length && rows.some((r) => r._c === named.join(" "))) read = { ...loose, rest: named, kept: named, topics: [...new Set([...loose.topics, "board"])] };
    else if (read.slip) read = loose; // "sudburu school board": the town is put right first, and then it has more boards than that one
  }
  // "wat school is near me": a word that is no school's and no place's says nothing beside "near me"
  if (read?.near && read.rest.length && !rows.some((r) => r._c === read.rest.join(" ") || read.rest.every((w) => ` ${r._n} `.includes(` ${w} `)))) read.rest = read.kept = [];
  const place = read ? read.rest.join(" ") : qn;
  const isPlace = !!place && rows.some((r) => r._c === place);
  if (isPlace) out.town = townBoards(rows, boards, place, read);
  const asName = plain || !read.any || (inFull && !read.boards.length && ((read.rest.length && !isPlace) || (typing && tokens.length === 1)));
  if (asName) {
    if (read?.both && !plain) out.read = { ...read, byName: true }; // its guide shows above the schools of that name
    const words = plain || inFull || !read.kept.length ? tokens : read.kept;
    // "schools in hamilton" means the town, not a school elsewhere with Hamilton in its name; "hamilton" alone keeps both
    const town = !plain && !inFull && isPlace && place !== qn;
    let m = match(town ? rows.filter((r) => r._c === place) : rows, words, { qn, place: plain ? qn : place });
    if (!m.list.length && words.length > 1) m = match(rows, words, { qn, place, initials: true });
    out.cities = [...m.cities].map(([name, count]) => ({ name, count }));
    // "viamonde", "trillium lakelands": a board's name and no school's
    if (!m.list.length && !plain && out.boards.length) {
      const named = out.boards;
      out.read = { ...read, boards: named, any: true };
      out.narrow = (r) => named.some((b) => b.n === r.b);
      return done(rows.filter(out.narrow));
    }
    return done(m.list);
  }
  out.read = read;
  if (read.boards.length) out.boards = read.boards;
  const named = new Set(read.boards.map((b) => b.n));
  const byName = (read.byName = read.rest.length > 0 && !isPlace);
  out.narrow = (r) => (!named.size || named.has(r.b)) && (!read.towns || read.towns.has(r._c)) && (!read.gta || !!r.gta) && (!read.catholic || byName || /catholic/.test(r.sys));
  const pool = rows.filter(out.narrow);
  if (!read.rest.length) {
    // only a guide or "near me": no list of every school in Ontario
    if (!["level", "grade", "prog", "lang", "catholic", "gta"].some((k) => read[k]) && !named.size) {
      if (read.topics.includes("board")) out.boards = []; // "conseil scolaire": every board, not the one with the words in its short name
      return out;
    }
    out.allSchools = [...pool].sort((a, b) => a.n.localeCompare(b.n));
  } else {
    let m = match(pool, read.rest, { qn, place, want: read });
    if (!m.list.length && tokens.length > 1) m = match(pool, read.rest, { qn, place, want: read, initials: true });
    out.allSchools = m.list;
    out.cities = [...m.cities].map(([name, count]) => ({ name, count }));
  }
  // a name keeps every school that has it, the asked-for kind first; a place, a board or no name at all is narrowed
  let left = out.allSchools;
  for (const k of byName ? ["prog", "grade"] : ["prog", "grade", "lang", "level"]) {
    if (!read[k] || !left.length) continue;
    const some = left.filter((r) => FILTERS[k](r, read[k]));
    if (some.length) [out.filters[k], left] = [read[k], some];
    else out.missing.push(k);
  }
  return done(out.allSchools);
}

/** What "region" or "county" means beside the other words: the area's boards, unless the words are a school's name or another town's. */
function region(rows, q, read, inFull) {
  const loose = readQuery(q);
  if (inFull && (read.orName || !read.region)) return loose; // "Renfrew County Adult Day School" is a school, not the county's boards
  if (!read.region && read.boards.length) return read; // "conseil scolaire de la région de Durham"
  const isTown = (words) => words.length > 0 && rows.some((r) => r._c === words.join(" "));
  const bare = loose.rest.filter((w) => !/^(region|county)$/.test(w));
  // "thunder bay region", "north york region": a town, and no board has that name. Not a county: Perth and Wellington are towns elsewhere.
  if (isTown(bare) && !/\bcounty\b/.test(norm(q)) && (!read.region || read.rest.length)) return { ...loose, rest: bare, kept: bare };
  if (!read.region) return read;
  const theirs = new Set(read.boards.map((b) => b.n)), there = rows.filter((r) => theirs.has(r.b)), words = read.rest;
  if (isTown(words) && !there.some((r) => r._c === words.join(" "))) return { ...read, boards: [], region: false }; // "hamilton niagara region"
  if (words.length && !there.some((r) => words.every((w) => ` ${r._n} ${r._a} ${r._c}`.includes(` ${w}`)))) return loose; // "durham region nursing"
  // "york region french schools": other boards run those. The English ones say which towns the region has.
  if (read.lang === "F") return { ...read, boards: [], region: false, towns: new Set(there.map((r) => r._c)) };
  return read;
}

/** Do the words beside a postal code only say a kind of school or a town ("high schools", "Ottawa, ON")? Then the code says where. */
export function onlyKind(rows, boards, words) {
  const { rest } = readQuery(words, boards);
  return !rest.length || rows.some((r) => r._c === rest.join(" "));
}

/** The words with their spelling put right, when that finds schools or a guide; null otherwise. */
export function mended(rows, boards, q) {
  if (classify(q).kind !== "text") return null;
  const tried = (fixed) => {
    const found = fixed && searchAll(rows, boards, fixed), schools = found ? found.allSchools.length : 0, guide = !!found?.read?.topics.length;
    return schools || guide ? { fixed, schools, guide } : null;
  };
  const joined = tried(mendQuery(rows, boards, q));
  // "écoles d'Otawa": norm() joins the article to the word. Without it the word can be put right; then the article goes back.
  const split = q.replace(/(^|\s)([dl])['’`](?=\p{L}{4})/giu, "$1$2 ");
  const apart = split === q ? null : tried(mendQuery(rows, boards, split)?.replace(/(^| )([dl]) (?=\w{4})/g, "$1$2'"));
  return (apart && (!joined || apart.schools > joined.schools || (apart.guide && !joined.guide)) ? apart : joined)?.fixed || null;
}

/** How many First Nation schools the results page has for the same words: it leaves them out and offers them. */
function firstNation(rows, boards, q) {
  const all = searchAll(rows, boards, q);
  return (all.kind === "text" ? all.allSchools : all.schools).filter((r) => !inDefaultSearch(r) && Object.entries(all.filters).every(([k, v]) => FILTERS[k](r, v))).length;
}

/** Schools with this phone number, when the words are one; null when they aren't. */
export async function phoneSearch(rows, q) {
  const phone = phoneIn(q);
  if (!phone) return null;
  const ids = (await loadPhones())[phone] || [];
  return rows.filter((r) => ids.includes(r.id));
}

function highlight(text, qn) {
  const safe = esc(text);
  if (!qn) return safe;
  const toks = qn.split(" ").filter((t) => t.length > 1 && !SOFT.has(t));
  if (!toks.length) return safe;
  // highlight on the normalized form by walking words
  return safe.replace(/[\p{L}\p{N}]+/gu, (w) => (toks.some((t) => norm(w).startsWith(t)) ? `<mark>${w}</mark>` : w));
}

export function schoolSub(r) {
  return [levelName(r.l), gradesText(r.g), t(SYSTEMS[r.sys] || ""), r.c].filter(Boolean).join(" · ");
}

class Combobox {
  constructor(root) {
    this.root = root;
    this.input = root.querySelector("input[type=search]");
    this.list = root.querySelector(".suggest");
    this.form = root.querySelector("form");
    this.mode = root.hasAttribute("data-search-compare") ? "compare" : "go";
    this.items = [];
    this.active = -1;
    if (!this.input || !this.list) return;
    const run = debounce(() => this.update(), 90);
    this.input.addEventListener("input", run);
    this.input.addEventListener("focus", () => {
      loadIndex();
      if (this.input.value.trim()) this.update();
    });
    this.input.addEventListener("keydown", (e) => this.key(e));
    document.addEventListener("click", (e) => {
      if (!root.contains(e.target)) this.close();
    });
    // typed before this script arrived (it loads after the page, so on a slow connection the first
    // letters can land first): catch up, or the list wouldn't open until the next key press
    if (this.input.value.trim() && document.activeElement === this.input) this.update();
    this.form?.addEventListener("submit", (e) => {
      if (this.active >= 0 && this.items[this.active]) {
        e.preventDefault();
        this.choose(this.items[this.active]);
      } else if (this.mode === "compare") {
        e.preventDefault();
        if (this.items[0]) this.choose(this.items[0]);
      }
    });
  }

  // Tells the page what the box matched (the home map lights these up); null when the box is empty.
  emit(name, detail) {
    this.root.dispatchEvent(new CustomEvent(name, { bubbles: true, detail }));
  }

  async update() {
    const q = this.input.value.trim();
    if (!q) {
      this.emit("osf:results", null);
      return this.close();
    }
    let rows, boards;
    if (!this.loaded) {
      this.list.innerHTML = `<div class="empty" role="status">${t("Loading the school list…")}</div>`;
      this.open();
    }
    // whole addresses from the address index, fetched alongside the school list ("71 Main St W, Hamilton")
    const addrP = this.mode !== "compare" && looksLikeAddress(q) ? addressSuggestions(q, 4).catch(() => []) : Promise.resolve([]);
    try {
      [rows, boards, this.ps] = await Promise.all([loadIndex(), loadBoards(), this.mode === "compare" ? [] : loadPostSecondary()]);
      this.loaded = true;
    } catch {
      this.list.innerHTML = `<div class="empty">${t("Search is unavailable right now. Check your connection and try again.")}</div>`;
      return this.open();
    }
    const addr = await addrP;
    if (this.input.value.trim() !== q) return;
    // the compare picker finds every school; the site search leaves First Nation schools out until asked
    const pool = this.mode === "compare" ? rows : rows.filter(inDefaultSearch);
    let asked = q; // what is searched: the words typed, or their spelling put right
    let res = searchAll(pool, this.mode === "compare" ? null : boards, q, { limit: 7, typing: true });
    let fnTotal = this.mode === "compare" ? 0 : firstNation(rows, boards, q);
    // a postal code beside other words. When they only say a kind of school, the schools are the area's, as on the results page;
    // when they are a name, that page lists it everywhere, so no total is promised here.
    const code = this.mode === "compare" ? null : codeIn(q), area = code && onlyKind(rows, boards, code.rest);
    if (code) fnTotal = 0;
    if (area) {
      const says = searchAll(rows, boards, code.rest);
      const here = rows.filter((r) => r.f === code.code && says.narrow(r) && Object.entries(says.filters).every(([k, v]) => FILTERS[k](r, v))).sort((a, b) => a.n.localeCompare(b.n));
      const list = here.filter(inDefaultSearch);
      res = { ...says, allSchools: list, schools: list.slice(0, 7), total: list.length, cities: [] };
      fnTotal = here.length - list.length;
    }
    const byPhone = await phoneSearch(rows, q).catch(() => null);
    if (this.input.value.trim() !== q) return;
    if (byPhone) Object.assign(res, { schools: byPhone, allSchools: byPhone, total: byPhone.length });
    // no name fits: a career or a program may ("plumber"), and only then is the spelling put right
    let study = {}, college = null;
    const nothing = () => !fnTotal && res.kind === "text" && !res.allSchools.length && !res.boards.length && (!res.read?.any || res.read.rest.length > 0) && !byPhone && !code && q.length > 1;
    const asks = ASKS_COLLEGES.test(norm(q)), listed = (x) => x.names.length + x.campuses.length + x.places.length > 0 || x.bare;
    if (nothing() && !addr.length && !looksLikeAddress(q) && !(this.mode !== "compare" && this.ps?.length && listed(searchPostSecondary(this.ps, q)))) {
      const colleges = (mend) => (this.ps?.length && (asks || !res.read?.any) ? findColleges(this.ps, q, mend).then((x) => (x.names.length || x.fixed ? x : null)).catch(() => null) : null);
      if (this.mode !== "compare") [study, college] = await Promise.all([import("./ps-programs.js").then((m) => m.searchStudy(q)).catch(() => ({})), colleges(false)]);
      if (college?.fixed) ({ study, fixed: asked } = (await import("./ps-query.js")).sameCorrection(study, q, college.fixed)); // "colleges in hamiltn"
      else if (college) study = (await import("./ps-query.js")).besideName(study, q, college.rest); // "mcmaster nursing": spelled right
      if (this.input.value.trim() !== q) return;
      const exact = college || Object.values(study).some((x) => x?.topical?.length && !x.fixed);
      const better = exact ? null : mended(rows, this.mode === "compare" ? null : boards, q);
      if (better) {
        [asked, res, study] = [better, searchAll(pool, this.mode === "compare" ? null : boards, better, { limit: 7 }), {}];
        if (this.mode !== "compare") fnTotal = firstNation(rows, boards, better);
      } else if (!exact && this.mode !== "compare") { // "brok university": the college the name means, and its programs
        college = await colleges(true);
        if (college) ({ study, fixed: asked } = (await import("./ps-query.js")).sameCorrection(study, q, college.fixed));
        if (this.input.value.trim() !== q) return;
      }
    }
    this.emit("osf:results", { q, kind: res.kind, fsa: res.fsa, schools: res.kind === "text" ? res.allSchools.filter((r) => Object.entries(res.filters).every(([k, v]) => FILTERS[k](r, v))) : res.schools });
    const items = [];
    let html = asked === q ? "" : `<div class="empty" role="status">${t("Showing results for “{q}”", { q: esc(asTyped(q, asked)) })}</div>`;
    const add = (group, item) => {
      if (group && !html.includes(`data-g="${group}"`)) html += `<div class="grp" data-g="${group}" role="presentation">${t(group)}</div>`;
      const i = items.length;
      items.push(item);
      html += `<a id="${this.list.id}-o${i}" role="option" aria-selected="false" href="${item.href}" data-i="${i}"><span class="ico">${icon(item.icon)}</span><span><span class="t" style="display:block">${item.t}</span><span class="s" style="display:block">${item.s}</span></span></a>`;
    };
    if (this.mode !== "compare" && res.read) {
      if (res.read.near) add("Schools", { href: u("/search/?near=me"), icon: "locate", t: t("Schools near me"), s: t("Uses your location, in this tab only") });
      for (const x of topics(res.read, asked, code?.code)) add("Guides", { href: x.href, icon: x.icon, t: esc(x.title), s: esc(x.text) });
    }
    if (code) add("Postal area", { href: u(`/search/?q=${encodeURIComponent(q)}`), icon: "pin", t: t("Search near {code}", { code: esc(code.code.replace(/^(...)(...)$/, "$1 $2")) }), s: "" });
    // what looks like an address is most likely one: its matches come first
    for (const a of addr) add("Address", { href: u(`/search/?q=${encodeURIComponent(a.label)}&address=1`), icon: "pin", t: esc(a.label), s: t("Schools nearest this address") });
    if (this.mode !== "compare") {
      if (res.kind !== "text") {
        add("Postal area", { href: u(`/fsa/${res.fsa}/`), icon: "pin", t: t("Postal area {fsa}", { fsa: esc(res.fsa) }), s: res.schools.length === 1 ? t("1 school · map, census and child care") : t("{n} schools · map, census and child care", { n: num(res.schools.length) }) });
      }
      for (const c of res.cities.slice(0, 2)) add("Cities", { href: u(`/search/?q=${encodeURIComponent(c.name)}`), icon: "city", t: t("Schools in {city}", { city: esc(c.name) }), s: c.count === 1 ? t("1 school") : t("{n} schools", { n: num(c.count) }) });
      for (const b of res.boards.slice(0, 2)) add("Boards", { href: u(`/board/${b.n}/`), icon: "board", t: highlight(b.name, res.qn), s: t("{system} · {n} schools", { system: t(SYSTEMS[b.sys] || ""), n: num(b.count) }) });
    }
    // Colleges and universities, in their own group: above the schools when the words name one ("McMaster"),
    // below them when they only match a town ("Kingston"), so the first schools stay where they were
    const ps = this.mode !== "compare" && res.kind === "text" && this.ps?.length && (asks || !res.read?.any) ? college || searchPostSecondary(this.ps, asked) : null;
    const addPs = () => {
      const fr = document.documentElement.lang.startsWith("fr");
      for (const r of [...ps.names, ...ps.campuses, ...ps.places].slice(0, 3)) {
        if (r.r) {
          add("Colleges and universities", { href: u(`/university/${r.r.id}/#campuses`), icon: "school", t: highlight(r.name, res.qn),
            s: esc(`${r.own ? t("Campus") : t("Affiliated college")} · ${fr && r.r.nf ? r.r.nf : r.r.n}`) });
          continue;
        }
        const name = fr && r.nf ? r.nf : r.n;
        add("Colleges and universities", { href: u(`/${r.t === "c" ? "college" : "university"}/${r.id}/`), icon: "school", t: highlight(name, res.qn),
          s: esc([r.t === "c" ? t("Public college") : t("Public university"), (r.p || []).slice(0, 3).join(", ")].filter(Boolean).join(" · ")) });
      }
      if (ps.generic) add("Colleges and universities", { href: u("/colleges-universities/"), icon: "school", t: t("All colleges and universities"), s: t("Ontario’s public colleges and universities, A to Z") });
    };
    const psFirst = ps && (ps.names.length || ps.campusFirst || ps.generic || (ps.kind && ps.places.length));
    if (psFirst) addPs();
    // "kindergarten" or a board's name fits thousands of schools or hundreds: the list of all of them says more than seven do
    const many = this.mode !== "compare" && res.read && !res.read.rest.length && !byPhone && !code;
    for (const r of many ? [] : res.schools.slice(0, res.kind === "text" ? 7 : 5)) {
      add("Schools", { href: u(`/school/${r.id}/`), icon: "school", t: highlight(r.n, res.qn), s: esc(schoolSub(r)), id: r.id, name: r.n });
    }
    if (ps && !psFirst) addPs();
    if (this.mode !== "compare" && looksLikeAddress(q) && !addr.length) {
      add("Address", { href: u(`/search/?q=${encodeURIComponent(q)}&address=1`), icon: "search", t: t("Find schools near “{q}”", { q: esc(q) }), s: t("Schools nearest this address") });
    }
    if (this.mode !== "compare" && ((res.total > 7 && (!code || area)) || (many && res.total))) {
      add(null, { href: u(`/search/?q=${encodeURIComponent(q)}`), icon: "search", t: t("See all {n} results", { n: num(res.total) }), s: t("Filter by level, language and board") });
    }
    if (fnTotal) {
      add(null, { href: u(`/search/?q=${encodeURIComponent(asked)}&fn=1`), icon: "search", t: fnTotal === 1 ? t("1 First Nation school matches") : t("{n} First Nation schools match", { n: num(fnTotal) }), s: t("Left out of search unless you ask for them") });
    }
    // nothing on the school side: a career page or a program ("nursing"), from the lists loaded above. Beside a guide or a college,
    // only what the words say as they are ("techniques d'éducation spécialisée")
    const alone = !items.length, beside = college || ps?.generic; // "nursing colleges": the list of colleges, and what they teach
    if (alone || beside || (res.read?.rest.length && !res.allSchools.length)) {
      const { careers, programs, subjects, degrees } = Object.fromEntries(Object.entries(study).map(([k, x]) => [k, x?.fixed && !alone && !beside ? undefined : x]));
      const say = (r) => (r.fixed ? t("Showing results for “{q}”", { q: esc(asTyped(q, r.fixed)) }) : t("Matching “{q}”", { q: esc(asTyped(q, asked)) }));
      const words = encodeURIComponent(asked);
      for (const c of (careers?.topical || []).slice(0, 3)) add("Careers", { href: u(c.href), icon: "work", t: highlight(c.title, res.qn), s: careers.fixed ? say(careers) : t("Requirements, pay and related programs") });
      if (programs?.topical.length) add("College and university programs", { href: u(`/colleges-universities/programs/?q=${words}`), icon: "school", t: programs.topical.length === 1 ? t("1 approved college program") : t("{n} approved college programs", { n: num(programs.topical.length) }), s: say(programs) });
      if (degrees?.topical.length) add("College and university programs", { href: u(`/postsecondary/universities/programs/?q=${words}`), icon: "school", t: degrees.topical.length === 1 ? t("1 university program") : t("{n} university programs", { n: num(degrees.topical.length) }), s: say(degrees) });
      if (subjects?.topical.length) add("College and university programs", { href: u(`/postsecondary/universities/subjects/?q=${words}`), icon: "school", t: subjects.topical.length === 1 ? t("1 university subject") : t("{n} university subjects", { n: num(subjects.topical.length) }), s: say(subjects) });
    }
    if (!items.length) html = byPhone ? `<div class="empty">${t("No school in the Ministry’s list has the phone number {phone}.", { phone: esc(q) })}</div>` : `<div class="empty">${t("No matches for “{q}”. Try a shorter name, a city, or the first 3 characters of a postal code.", { q: esc(q) })}</div>`;
    this.items = items;
    this.active = -1;
    this.list.innerHTML = html;
    this.list.querySelectorAll("a[role=option]").forEach((a) => {
      a.addEventListener("click", (e) => {
        const it = this.items[+a.dataset.i];
        if (this.mode === "compare") {
          e.preventDefault();
          this.choose(it);
        }
      });
      a.addEventListener("mouseenter", () => this.emit("osf:active", { id: this.items[+a.dataset.i]?.id || null }));
      a.addEventListener("mouseleave", () => this.emit("osf:active", { id: null }));
    });
    this.open();
  }

  choose(item) {
    if (this.mode === "compare" && item.id) {
      document.dispatchEvent(new CustomEvent("osf:pick", { detail: { id: item.id, name: item.name } }));
      this.input.value = "";
      this.close();
      return;
    }
    location.href = item.href;
  }

  key(e) {
    if (this.list.hidden && e.key === "ArrowDown") return this.update();
    const n = this.items.length;
    if (e.key === "ArrowDown" && n) {
      e.preventDefault();
      this.move((this.active + 1) % n);
    } else if (e.key === "ArrowUp" && n) {
      e.preventDefault();
      this.move((this.active - 1 + n) % n);
    } else if (e.key === "Escape") {
      this.close();
    }
  }

  move(i) {
    const opts = this.list.querySelectorAll("[role=option]");
    opts.forEach((o) => o.setAttribute("aria-selected", "false"));
    this.active = i;
    const o = opts[i];
    if (o) {
      o.setAttribute("aria-selected", "true");
      o.scrollIntoView({ block: "nearest" });
      this.input.setAttribute("aria-activedescendant", o.id);
    }
    this.emit("osf:active", { id: this.items[i]?.id || null });
  }

  open() {
    this.list.hidden = false;
    this.input.setAttribute("aria-expanded", "true");
  }

  close() {
    if (this.active >= 0) this.emit("osf:active", { id: null });
    this.list.hidden = true;
    this.active = -1;
    this.input.setAttribute("aria-expanded", "false");
    this.input.removeAttribute("aria-activedescendant");
  }
}

export function attachAll() {
  for (const root of qsa("[data-search]")) {
    if (!root._cb) root._cb = new Combobox(root);
  }
}

attachAll();
