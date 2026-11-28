// Filter a long list on the page by name as you type (city pages: schools; the cities index: places).
// Markup: a [data-filter] section holding one [data-filter-input], items with data-filter-item="<name>",
// optional [data-filter-group] wrappers (hidden when none of their items match), [data-filter-hide] blocks
// (hidden while filtering), [data-filter-reveal] blocks (shown only while filtering: a list too long to show
// in full) and a [data-filter-status] line with data-some / data-none wording.
// Without this script the full list is simply shown.
import { norm, num, debounce } from "./lib.js";

for (const root of document.querySelectorAll("[data-filter]")) {
  const input = root.querySelector("[data-filter-input]");
  if (!input) continue;
  const items = [...root.querySelectorAll("[data-filter-item]")].map((el) => ({ el, key: norm(el.dataset.filterItem) }));
  const groups = [...root.querySelectorAll("[data-filter-group]")];
  const extras = [...root.querySelectorAll("[data-filter-hide]")];
  const reveals = [...root.querySelectorAll("[data-filter-reveal]")];
  const status = root.querySelector("[data-filter-status]");

  const apply = () => {
    const words = norm(input.value).split(" ").filter(Boolean);
    let shown = 0;
    for (const it of items) {
      const on = words.every((w) => it.key.includes(w));
      it.el.hidden = !on;
      if (on) shown++;
    }
    for (const g of groups) g.hidden = !g.querySelector("[data-filter-item]:not([hidden])");
    for (const x of extras) x.hidden = words.length > 0;
    for (const x of reveals) x.hidden = words.length === 0;
    if (status) {
      status.textContent = !words.length ? "" : shown ? status.dataset.some.replace("{n}", num(shown)).replace("{total}", num(items.length)) : status.dataset.none;
    }
  };
  input.addEventListener("input", debounce(apply, 80));
  input.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && input.value) {
      input.value = "";
      apply();
    }
  });
  if (input.value) apply(); // text typed before the script loaded, or restored by the browser
}
