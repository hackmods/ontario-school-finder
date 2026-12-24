// Intake finder: the programs colleges list with a status for a start date, as each college's own site said on the day it was read.
// A to Z only. Every result opens the college's own page, so a program with two pages (online, on campus) has two results and counts
// once. A start month goes from the list when it begins. A status with no start date (Mohawk) stays for every start, and says so.
import { asTyped, LANG, arriving, land, dataUrl, t, esc, icon, num, qs, settled } from "./lib.js";
import { schoolNamed, searcher, pad } from "./ps-query.js";

const form = qs("[data-if-form]");
const $count = qs("[data-if-count]");
const fr = LANG === "fr";
let moved = false;
for (const type of ["wheel", "touchmove", "keydown", "pointerdown"]) addEventListener(type, () => { moved = true; }, { once: true, passive: true });
const data = await fetch(dataUrl("/data/college-intakes-index.json")).then((r) => (r.ok ? r.json() : null)).catch(() => null);
settled();
if (!data) {
  $count.textContent = t("The program list didn’t load. Try again in a moment.");
} else {
  const inputs = { q: qs("[data-if-q]"), college: qs("[data-if-college]"), start: qs("[data-if-start]"), status: qs("[data-if-status]"), credential: qs("[data-if-cred]") };
  const $note = qs("[data-if-note]"), $list = qs("[data-if-results]"), $more = qs("[data-if-more]");
  const switches = [...document.querySelectorAll(".lang-toggle a, a.lang-switch")];
  const thisMonth = new Intl.DateTimeFormat("sv-SE", { timeZone: "America/Toronto" }).format(new Date()).slice(0, 7);
  const format = (s, options) => new Intl.DateTimeFormat(fr ? "fr-CA" : "en-CA", { ...options, timeZone: "UTC" }).format(new Date(s + "T00:00:00Z"));
  const month = (term) => (term ? format(term + "-01", { month: "long", year: "numeric" }) : t("Start date not given"));
  const words = [t("Open"), t("Waitlisted"), t("Opening soon"), t("Closed"), t("Suspended")];
  const colleges = data.colleges.map((c) => ({ ...c, name: (fr && c.nf) || c.n }));
  const creds = data.creds.map((c) => (fr ? c[1] : c[0]));
  const rows = data.rows.map(([ci, name, cr, raw, url, lines, approval]) => {
    const c = colleges[ci];
    return { c, name, cr, url, approval, program: [ci, name, cr, raw].join("|"), shown: cr === null ? raw : creds[cr], lines: lines.filter(([term]) => !term || term > thisMonth),
      credential: cr === null ? null : data.creds[cr][0], cities: c.c, topic: pad(name), text: pad(name, raw, cr === null ? "" : creds[cr], c.n, c.nf) };
  }).filter((r) => r.lines.length);
  const search = searcher(rows);
  const named = schoolNamed([...JSON.parse(form.dataset.without), ...data.colleges], rows);
  const programs = (list) => new Set(list.map((r) => r.program)).size;
  const OTHER = "other"; // a credential outside the Ministry's list, or none named
  const PAGE = matchMedia("(max-width: 640px)").matches ? 10 : 24;
  let shown = PAGE;

  const option = (value, label) => `<option value="${esc(String(value))}">${esc(label)}</option>`;
  inputs.college.insertAdjacentHTML("beforeend", colleges.map((c) => option(c.id, c.name)).join(""));
  const terms = [...new Set(rows.flatMap((r) => r.lines.map(([term]) => term)))].filter(Boolean).sort();
  inputs.start.insertAdjacentHTML("beforeend", terms.map((term) => option(term, month(term))).join(""));
  inputs.credential.insertAdjacentHTML("beforeend", creds.map((label, i) => [label, i]).filter(([, i]) => rows.some((r) => r.cr === i)).map(([label, i]) => option(i, label)).join("") + (rows.some((r) => r.cr === null) ? option(OTHER, t("Other or not named")) : ""));
  form.hidden = false;

  function render() {
    const { college, start, status, credential } = Object.fromEntries(Object.entries(inputs).map(([k, el]) => [k, el.value]));
    const query = inputs.q.value.trim();
    let { school, rest = query, fixed } = named(query) || {};
    if (!school && query && !search(query).hits.length) ({ school, rest = query, fixed } = named.respelled(query) || {});
    const missing = school?.u && school; // a college with no statuses here: nothing to list, and other colleges aren't the answer
    const found = rest && !missing ? search(rest) : null;
    // the start and the status must be true of the same line; a status with no date holds for every start
    const fits = ([term, statuses]) => (!start || !term || term === start) && (!status || statuses.includes(Number(status)));
    const near = (missing ? [] : found?.asked ? found.hits : rows).filter((r) => (!college || r.c.id === college) && (!school || r.c.id === school.id) && r.lines.some(fits));
    const other = near.filter((r) => r.cr === null);
    const hits = !credential ? near : credential === OTHER ? other : near.filter((r) => r.cr === Number(credential));
    const n = programs(hits), undated = start ? programs(hits.filter((r) => r.lines.every(([term, statuses]) => !fits([term, statuses]) || !term))) : 0;
    const unnamed = credential && credential !== OTHER ? programs(other) : 0;
    const notes = [];
    if ((fixed || found?.fixed) && hits.length) notes.push(t("Nothing matches “{q}”. Showing results for “{fixed}”.", { q: fixed ? query : rest, fixed: asTyped(fixed ? query : rest, fixed || found.fixed) }));
    if (found?.city && hits.length) notes.push(t("Colleges with a campus in {city}. Each start names its campus when the college does.", { city: found.city }));
    if (undated) notes.push(undated === 1 ? t("1 of these gives no start date.") : t("{n} of these give no start date.", { n: num(undated) }));
    if (unnamed) notes.push(unnamed === 1 ? t("1 more fits, but its college names another credential or none. Choose “Other or not named” to see it.") : t("{n} more fit, but their college names another credential or none. Choose “Other or not named” to see them.", { n: num(unnamed) }));
    $note.textContent = notes.join(" ");
    if (missing) $note.innerHTML = `<a href="${esc(missing.u)}" rel="noopener">${esc(t("Check the college’s own page"))}</a>`;
    $note.hidden = !notes.length && !missing;
    $count.textContent = missing ? t("This site has no program statuses for {college}. Its programs may still be open.", { college: (fr && missing.nf) || missing.n }) : !n ? t("No listed program matches that. It may still be offered at a college with no statuses here.") : n === 1 ? t("1 program") : t("{n} programs", { n: num(n) });
    $list.innerHTML = hits.slice(0, shown).map((r) => {
      const label = [r.name, r.shown, r.c.name].filter(Boolean).join(" · ");
      const lines = r.lines.filter(fits).map(([term, statuses, campuses]) =>
        `<span class="pg-intake">${esc(t("{when}: {status}", { when: month(term), status: statuses.map((s) => words[s]).join(" / ") }))}${campuses.length ? ` <span class="muted"${fr ? ' lang="en"' : ""}>· ${esc(campuses.join(", "))}</span>` : ""}</span>`).join("");
      const save = r.approval ? `<button type="button" class="icon-btn" data-ps-save data-kind="approval" data-id="${esc(r.approval)}" data-label="${esc(label)}" aria-label="${esc(t("Save {name} to your shortlist", { name: label }))}" hidden>${icon("heart")}</button>` : "";
      return `<li class="row-wrap"><a class="row-link" href="${esc(r.url)}" rel="noopener"><span class="main"><span class="t"${fr ? ' lang="en"' : ""}>${esc(r.name)}</span><span class="s">${esc([r.c.name, r.shown, t("as of {date}", { date: format(r.c.read, { dateStyle: "long" }) })].filter(Boolean).join(" · "))}</span>${lines}</span></a>${save}</li>`;
    }).join("");
    document.dispatchEvent(new Event("ps-save-buttons"));
    $more.hidden = hits.length <= shown;
  }
  function sync() {
    const params = new URLSearchParams(location.search);
    for (const [key, input] of Object.entries(inputs)) input.value ? params.set(key, input.value) : params.delete(key);
    const suffix = params.size ? "?" + params : "";
    history.replaceState(null, "", location.pathname + suffix + location.hash);
    for (const link of switches) link.search = suffix;
  }
  const change = () => {
    shown = PAGE;
    sync();
    render();
  };
  form.addEventListener("submit", (e) => e.preventDefault());
  for (const input of Object.values(inputs)) input.addEventListener(input.type === "search" ? "input" : "change", change);
  $more.addEventListener("click", () => {
    const next = shown;
    shown += PAGE;
    render();
    $list.children[next]?.querySelector("a").focus();
  });
  const restore = () => {
    const params = new URLSearchParams(location.search);
    for (const [key, input] of Object.entries(inputs)) {
      input.value = params.get(key) || "";
      if (input.selectedIndex === -1) input.selectedIndex = 0;
    }
    sync();
    render();
  };
  addEventListener("popstate", restore);
  addEventListener("pageshow", restore);
  restore();
  // the results push everything below them down, so a link to a school or a program lands again, unless the reader has moved on
  if (!moved && arriving() && location.hash.length > 1) {
    let target = null;
    try { target = document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch { /* not an id */ }
    if (target) land(target);
  }
}
