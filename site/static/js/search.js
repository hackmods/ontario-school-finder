// Search engine + accessible combobox. Auto-attaches to every [data-search] on the page.
import { esc, norm, debounce, loadIndex, loadBoards, loadPostSecondary, levelName, gradesText, SYSTEMS, icon, qsa, t, u, num } from "./lib.js";
import { looksLikeAddress } from "./address.js";
import { addressSuggestions } from "./address-search.js";

export { looksLikeAddress };

// First Nation schools are left out of search unless asked for, as private schools are (they have their own
// lists: /first-nation-schools/ and /private-schools/). A suggestion row and the results page offer them.
export const inDefaultSearch = (r) => r.sys !== "first-nation";

const SOFT = new Set(["school", "schools", "ps", "public", "catholic", "elementary", "secondary", "high", "the", "of", "cs", "ss", "es", "css", "chs", "ces", "hs", "sch", "college", "academy", "ecole", "elementaire", "secondaire", "catholique", "publique", "intermediate", "middle", "senior", "junior", "and", "de", "du", "la", "le"]);
const FSA_RE = /^[a-z]\d[a-z]$/;
const POSTAL_RE = /^[a-z]\d[a-z]\d[a-z]\d$/;

// Colleges and universities for the search box: every word typed starts a word of the name (or its French or legal
// name), or the words name a place with a campus. Words like "college" alone match nothing (the list page is offered).
const PS_GENERIC = new Set(["college", "colleges", "university", "universities", "universite", "of", "the", "de", "l", "campus", "polytechnic"]);
export function searchPostSecondary(list, q) {
  const words = norm(q).split(/[^a-z0-9]+/).filter(Boolean);
  const real = words.filter((w) => !PS_GENERIC.has(w));
  if (!words.length || norm(q).length < 3) return { names: [], places: [], campuses: [], generic: false };
  if (!real.length) return { names: [], places: [], campuses: [], generic: true };
  const starts = (text) => { const ws = norm(text).split(/[^a-z0-9]+/); return real.every((w) => ws.some((x) => x.startsWith(w))); };
  const qn = real.join(" ");
  const hit = (x) => x && (starts(x) || norm(x).includes(qn));
  const isPlace = (r) => (r.p || []).some((p) => norm(p).split(/[^a-z0-9]+/).filter(Boolean).join(" ") === qn);
  // r.a holds legal and former names ("Queen's University at Kingston", "UOIT"): a match there that is only one of
  // the institution's towns is a place match, so "Kingston" keeps the schools first
  const names = list.filter((r) => [r.n, r.nf].some(hit) || (hit(r.a) && !isPlace(r)));
  const places = list.filter((r) => !names.includes(r) && isPlace(r));
  // r.u: a university's affiliated colleges ("Huron University College"), each a result of its own. Many schools share
  // these names, so they come first only when the words also say it is a college or university.
  const campuses = list.flatMap((r) => (r.u || []).filter(starts).map((name) => ({ r, name })));
  return { names, places, campuses, campusFirst: campuses.length > 0 && words.length > real.length, generic: false };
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

/** Score every school against the query. Returns sorted schools plus city and board matches. */
export function searchAll(rows, boards, q, { limit = 50 } = {}) {
  const qn = norm(q);
  const out = { q, qn, ...classify(q), schools: [], cities: [], boards: [] };
  if (!qn) return out;
  if (out.kind !== "text") {
    out.schools = rows.filter((r) => r.f === out.fsa).sort((a, b) => a.n.localeCompare(b.n));
    return out;
  }
  const tokens = qn.split(" ").filter(Boolean);
  const hard = tokens.filter((t) => !SOFT.has(t));
  const useTokens = hard.length ? hard : tokens;
  const cityCount = new Map();
  const scored = [];
  for (const r of rows) {
    const nameT = r._nt || (r._nt = r._a ? [...r._n.split(" "), ...r._a.split(" ")] : r._n.split(" "));
    const cityT = r._ct || (r._ct = r._c.split(" "));
    let score = 0;
    let ok = true;
    for (const t of useTokens) {
      const inName = nameT.some((w) => w.startsWith(t));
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
    if (r._c === qn) {
      score += 30;
      cityCount.set(r.c, (cityCount.get(r.c) || 0) + 1);
    }
    score -= r.n.length / 50;
    scored.push([score, r]);
  }
  scored.sort((a, b) => b[0] - a[0] || a[1].n.localeCompare(b[1].n));
  out.total = scored.length;
  out.schools = scored.slice(0, limit).map((x) => x[1]);
  out.allSchools = scored.map((x) => x[1]);
  out.cities = [...cityCount.entries()].map(([name, count]) => ({ name, count }));
  if (boards) {
    out.boards = boards
      .filter((b) => {
        const bn = norm(b.name);
        return bn.includes(qn) || acronym(b.name) === qn.replace(/\s/g, "") || (qn.length >= 3 && bn.split(" ").some((w) => w.startsWith(qn)));
      })
      .slice(0, 4);
  }
  return out;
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
  return [levelName(r.l), gradesText(r.g), SYSTEMS[r.sys] || "", r.c].filter(Boolean).join(" · ");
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
    const res = searchAll(pool, this.mode === "compare" ? null : boards, q, { limit: 7 });
    const fnRes = this.mode === "compare" ? null : searchAll(rows.filter((r) => !inDefaultSearch(r)), null, q, { limit: 1 });
    const fnTotal = !fnRes ? 0 : fnRes.kind === "text" ? fnRes.total || 0 : fnRes.schools.length;
    this.emit("osf:results", { q, kind: res.kind, fsa: res.fsa, schools: res.allSchools || res.schools });
    const items = [];
    let html = "";
    const add = (group, item) => {
      if (group && !html.includes(`data-g="${group}"`)) html += `<div class="grp" data-g="${group}" role="presentation">${t(group)}</div>`;
      const i = items.length;
      items.push(item);
      html += `<a id="${this.list.id}-o${i}" role="option" aria-selected="false" href="${item.href}" data-i="${i}"><span class="ico">${icon(item.icon)}</span><span><span class="t" style="display:block">${item.t}</span><span class="s" style="display:block">${item.s}</span></span></a>`;
    };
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
    const ps = this.mode !== "compare" && res.kind === "text" && this.ps?.length ? searchPostSecondary(this.ps, q) : null;
    const addPs = () => {
      const fr = document.documentElement.lang.startsWith("fr");
      for (const r of [...ps.names, ...ps.campuses, ...ps.places].slice(0, 3)) {
        if (r.r) {
          add("Colleges and universities", { href: u(`/university/${r.r.id}/#campuses`), icon: "school", t: highlight(r.name, res.qn),
            s: esc(`${t("Affiliated college")} · ${fr && r.r.nf ? r.r.nf : r.r.n}`) });
          continue;
        }
        const name = fr && r.nf ? r.nf : r.n;
        add("Colleges and universities", { href: u(`/${r.t === "c" ? "college" : "university"}/${r.id}/`), icon: "school", t: highlight(name, res.qn),
          s: esc([r.t === "c" ? t("Public college") : t("Public university"), (r.p || []).slice(0, 3).join(", ")].filter(Boolean).join(" · ")) });
      }
      if (ps.generic) add("Colleges and universities", { href: u("/colleges-universities/"), icon: "school", t: t("All colleges and universities"), s: t("Ontario’s public colleges and universities, A to Z") });
    };
    const psFirst = ps && (ps.names.length || ps.campusFirst || ps.generic);
    if (psFirst) addPs();
    for (const r of res.schools.slice(0, res.kind === "text" ? 7 : 5)) {
      add("Schools", { href: u(`/school/${r.id}/`), icon: "school", t: highlight(r.n, res.qn), s: esc(schoolSub(r)), id: r.id, name: r.n });
    }
    if (ps && !psFirst) addPs();
    if (this.mode !== "compare" && looksLikeAddress(q) && !addr.length) {
      add("Address", { href: u(`/search/?q=${encodeURIComponent(q)}&address=1`), icon: "search", t: t("Find schools near “{q}”", { q: esc(q) }), s: t("Schools nearest this address") });
    }
    if (this.mode !== "compare" && (res.total || 0) > 7) {
      add(null, { href: u(`/search/?q=${encodeURIComponent(q)}`), icon: "search", t: t("See all {n} results", { n: num(res.total) }), s: t("Filter by level, language and board") });
    }
    if (fnTotal) {
      add(null, { href: u(`/search/?q=${encodeURIComponent(q)}&fn=1`), icon: "search", t: fnTotal === 1 ? t("1 First Nation school matches") : t("{n} First Nation schools match", { n: num(fnTotal) }), s: t("Left out of search unless you ask for them") });
    }
    // nothing on the school side: look for a career page or a program ("nursing"), loading those lists only now
    if (!items.length && this.mode !== "compare" && res.kind === "text" && q.length > 1) {
      const { careers, programs, subjects, degrees } = await import("./ps-programs.js").then((m) => m.searchStudy(q)).catch(() => ({}));
      if (this.input.value.trim() !== q) return;
      const say = (r) => (r.fixed ? t("Showing results for “{q}”", { q: esc(r.fixed) }) : t("Matching “{q}”", { q: esc(q) }));
      for (const c of (careers?.topical || []).slice(0, 3)) add("Careers", { href: u(c.href), icon: "work", t: highlight(c.title, res.qn), s: careers.fixed ? say(careers) : t("Requirements, pay and related programs") });
      if (programs?.topical.length) add("College and university programs", { href: u(`/colleges-universities/programs/?q=${encodeURIComponent(q)}`), icon: "school", t: programs.topical.length === 1 ? t("1 approved college program") : t("{n} approved college programs", { n: num(programs.topical.length) }), s: say(programs) });
      if (degrees?.topical.length) add("College and university programs", { href: u(`/postsecondary/universities/programs/?q=${encodeURIComponent(q)}`), icon: "school", t: degrees.topical.length === 1 ? t("1 university program") : t("{n} university programs", { n: num(degrees.topical.length) }), s: say(degrees) });
      if (subjects?.topical.length) add("College and university programs", { href: u(`/postsecondary/universities/subjects/?q=${encodeURIComponent(q)}`), icon: "school", t: subjects.topical.length === 1 ? t("1 university subject") : t("{n} university subjects", { n: num(subjects.topical.length) }), s: say(subjects) });
    }
    if (!items.length) html = `<div class="empty">${t("No matches for “{q}”. Try a shorter name, a city, or the first 3 characters of a postal code.", { q: esc(q) })}</div>`;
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
