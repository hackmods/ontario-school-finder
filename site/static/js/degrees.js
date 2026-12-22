// University program search: the undergraduate programs each university listed on its own site when it was checked.
// A to Z only. Every result opens the university's own page.
import { t, esc, icon, num, qs } from "./lib.js";
import { loadDegrees } from "./ps-programs.js";

const form = qs("[data-dg-form]");
const data = await loadDegrees();
const $count = qs("[data-dg-count]");
if (!data) {
  $count.textContent = t("The program list didn’t load. Try again in a moment.");
} else {
  const inputs = { q: qs("[data-dg-q]"), university: qs("[data-dg-uni]"), area: qs("[data-dg-area]") };
  const $note = qs("[data-dg-note]"), $list = qs("[data-dg-results]"), $more = qs("[data-dg-more]");
  const switches = [...document.querySelectorAll(".lang-toggle a, a.lang-switch")];
  const PAGE = 60;
  let shown = PAGE;
  form.hidden = false;

  function render() {
    const query = inputs.q.value.trim();
    const found = query ? data.search(query) : null;
    let hits = found?.asked ? found.hits : data.rows;
    hits = hits.filter((r) => (!inputs.university.value || r.uni.id === inputs.university.value) && (!inputs.area.value || r.areas.includes(inputs.area.value)));
    const notes = [];
    if (found?.fixed) notes.push(t("Nothing matches “{q}”. Showing results for “{fixed}”.", { q: query, fixed: found.fixed }));
    if (found?.city && hits.length) notes.push(t("Universities with a campus in {city}. Ask the university which campus teaches the program.", { city: found.city }));
    $note.textContent = notes.join(" ");
    $note.hidden = !notes.length;
    $count.textContent = hits.length === 0 ? t("No listed program matches that.") : hits.length === 1 ? t("1 listed program") : t("{n} listed programs", { n: num(hits.length) });
    $list.innerHTML = hits.slice(0, shown).map((r) => {
      const label = [r.name, r.credential, r.uni.name].filter(Boolean).join(" · ");
      return `<li class="row-wrap"><a class="row-link" href="${esc(r.url || r.uni.l)}" rel="noopener"><span class="main"><span class="t"${r.lang === document.documentElement.lang.slice(0, 2) ? "" : ` lang="${r.lang}"`}>${esc(r.name)}</span><span class="s">${esc([r.uni.name, r.credential].filter(Boolean).join(" · "))}</span></span></a><button type="button" class="icon-btn" data-ps-save data-kind="degree" data-id="${esc(r.key)}" data-label="${esc(label)}" aria-label="${esc(t("Save {name} to your shortlist", { name: label }))}" hidden>${icon("heart")}</button></li>`;
    }).join("");
    document.dispatchEvent(new Event("ps-save-buttons"));
    $more.hidden = hits.length <= shown;
  }
  function sync() {
    const params = new URLSearchParams();
    for (const [key, input] of Object.entries(inputs)) if (input.value) params.set(key, input.value);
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
  window.addEventListener("pageshow", restore);
  window.addEventListener("popstate", restore);
  restore();
}
