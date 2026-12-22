// Intake finder: the programs colleges list with a status for a start date, as each college's own site said on the day it was read.
// A to Z only. Every result opens the college's own page. A start month goes from the list when it begins.
import { LANG, dataUrl, t, esc, icon, num, qs } from "./lib.js";
import { searcher, pad } from "./ps-query.js";

const form = qs("[data-if-form]");
const $count = qs("[data-if-count]");
const fr = LANG === "fr";
const data = await fetch(dataUrl("/data/college-intakes-index.json")).then((r) => (r.ok ? r.json() : null)).catch(() => null);
if (!data) {
  $count.textContent = t("The program list didn’t load. Try again in a moment.");
} else {
  const inputs = { q: qs("[data-if-q]"), college: qs("[data-if-college]"), start: qs("[data-if-start]"), status: qs("[data-if-status]"), credential: qs("[data-if-cred]") };
  const $note = qs("[data-if-note]"), $list = qs("[data-if-results]"), $more = qs("[data-if-more]");
  const switches = [...document.querySelectorAll(".lang-toggle a, a.lang-switch")];
  const thisMonth = new Intl.DateTimeFormat("sv-SE", { timeZone: "America/Toronto" }).format(new Date()).slice(0, 7);
  const format = (s, options) => new Intl.DateTimeFormat(fr ? "fr-CA" : "en-CA", { ...options, timeZone: "UTC" }).format(new Date(s + "T00:00:00Z"));
  const month = (term) => (term ? format(term + "-01", { month: "long", year: "numeric" }) : t("Any start date"));
  const words = [t("Open"), t("Waitlisted"), t("Opening soon"), t("Closed"), t("Suspended")];
  const colleges = data.colleges.map((c) => ({ ...c, name: (fr && c.nf) || c.n }));
  const creds = data.creds.map((c) => (fr ? c[1] : c[0]));
  const rows = data.rows.map(([ci, name, cr, raw, url, lines, approval]) => {
    const c = colleges[ci];
    return { c, name, cr, url, approval, shown: cr === null ? raw : creds[cr], lines: lines.filter(([term]) => !term || term > thisMonth),
      credential: cr === null ? null : data.creds[cr][0], cities: c.c, topic: pad(name), text: pad(name, raw, cr === null ? "" : creds[cr], c.n, c.nf) };
  }).filter((r) => r.lines.length);
  const search = searcher(rows);
  const PAGE = matchMedia("(max-width: 640px)").matches ? 10 : 24;
  let shown = PAGE;

  const option = (value, label) => `<option value="${esc(String(value))}">${esc(label)}</option>`;
  inputs.college.insertAdjacentHTML("beforeend", colleges.map((c) => option(c.id, c.name)).join(""));
  const terms = [...new Set(rows.flatMap((r) => r.lines.map(([term]) => term)))].filter(Boolean).sort();
  inputs.start.insertAdjacentHTML("beforeend", terms.map((term) => option(term, month(term))).join(""));
  inputs.credential.insertAdjacentHTML("beforeend", creds.map((label, i) => [label, i]).filter(([, i]) => rows.some((r) => r.cr === i)).map(([label, i]) => option(i, label)).join(""));
  form.hidden = false;

  function render() {
    const { college, start, status, credential } = Object.fromEntries(Object.entries(inputs).map(([k, el]) => [k, el.value]));
    const query = inputs.q.value.trim();
    const found = query ? search(query) : null;
    // the start and the status must be true of the same line; a status with no date holds for every start
    const fits = ([term, statuses]) => (!start || !term || term === start) && (!status || statuses.includes(Number(status)));
    const hits = (found?.asked ? found.hits : rows).filter((r) => (!college || r.c.id === college) && (!credential || r.cr === Number(credential)) && r.lines.some(fits));
    const notes = [];
    if (found?.fixed) notes.push(t("Nothing matches “{q}”. Showing results for “{fixed}”.", { q: query, fixed: found.fixed }));
    if (found?.city && hits.length) notes.push(t("Colleges with a campus in {city}. Ask the college which campus teaches the program.", { city: found.city }));
    $note.textContent = notes.join(" ");
    $note.hidden = !notes.length;
    $count.textContent = !hits.length ? t("No listed program matches that. It may still be offered at a college with no statuses here.") : hits.length === 1 ? t("1 program") : t("{n} programs", { n: num(hits.length) });
    $list.innerHTML = hits.slice(0, shown).map((r) => {
      const label = [r.name, r.shown, r.c.name].filter(Boolean).join(" · ");
      const lines = r.lines.filter(fits).map(([term, statuses, campuses]) =>
        `<span class="pg-intake">${esc(t("{when}: {status}", { when: month(term), status: statuses.map((s) => words[s]).join(" / ") }))}${campuses.length ? ` <span class="muted">· ${esc(campuses.join(", "))}</span>` : ""}</span>`).join("");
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
  addEventListener("pageshow", restore);
  addEventListener("popstate", restore);
  restore();
}
