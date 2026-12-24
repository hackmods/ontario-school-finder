// Filter a long list on the page by name as you type (city pages: schools; the cities index: places).
// Markup: a [data-filter] section holding one [data-filter-input], items with data-filter-item="<name>",
// optional [data-filter-group] wrappers (hidden when none of their items match), [data-filter-hide] blocks
// (hidden while filtering), [data-filter-reveal] blocks (shown only while filtering: a list too long to show
// in full) and a [data-filter-status] line with data-some / data-none wording.
// Optional [data-filter-chips] groups of buttons with data-value: an item shows only when its space-separated
// data-filter-tags include the pressed value ("" = any). The input's data-placeholder-short replaces a
// placeholder that would be cut off in a phone-width box.
// When nothing matches, the spelling is put right ("tornto"), and a postal code falls back to its first three characters, then two;
// a kind of school beside it ("montessori K4A 1A1") is then looked for everywhere.
// data-filter-words on the section adds everyday words too (ps-query.js), for lists of subjects.
// Without this script the full list is simply shown.
import { asTyped, norm, num, t, debounce, earlyPress } from "./lib.js";
import { respell } from "./spelling.js";

const AREA = /^[a-z]\d[a-z]$/, CODE = /^ ?[a-z]\d[a-z]?$/, LOCAL = /^\d([a-z]\d?)?$/; // the halves of a postal code, the second one maybe half typed
const typed = (value) => norm(value).replace(/\b([a-z]\d[a-z])(\d[a-z]\d)\b/g, "$1 $2").split(" ").filter(Boolean);

for (const root of document.querySelectorAll("[data-filter]")) {
  const input = root.querySelector("[data-filter-input]");
  if (!input) continue;
  for (const controls of root.querySelectorAll("[data-filter-controls]")) controls.hidden = false;
  if (input.dataset.placeholderShort && matchMedia("(max-width: 480px)").matches) input.placeholder = input.dataset.placeholderShort;
  const items = [...root.querySelectorAll("[data-filter-item]")].map((el) => ({ el, key: norm(el.dataset.filterItem), tags: (el.dataset.filterTags || "").split(" ").filter(Boolean) }));
  const query = "filterWords" in root.dataset ? await import("./ps-query.js").then((m) => m.searcher(items.map((it) => Object.assign(it, { text: m.pad(it.el.dataset.filterItem) })))).catch(() => null) : null;
  const groups = [...root.querySelectorAll("[data-filter-group]")];
  const extras = [...root.querySelectorAll("[data-filter-hide]")];
  const reveals = [...root.querySelectorAll("[data-filter-reveal]")];
  const status = root.querySelector("[data-filter-status]");
  const chipGroups = [...root.querySelectorAll("[data-filter-chips]")];
  // a group with data-filter-limit shows only its first rows until filtered or opened (where its
  // data-filter-limit-media matches, e.g. phones), with its [data-filter-more] button for the rest
  const limited = groups.filter((g) => g.dataset.filterLimit).map((g) => ({
    el: g, n: Number(g.dataset.filterLimit), open: false, btn: g.querySelector("[data-filter-more]"), mq: matchMedia(g.dataset.filterLimitMedia || "all"),
  }));

  const having = (words) => items.filter((it) => words.every((w) => it.key.includes(w)));
  // the closest words that do match something, when the typed ones don't
  const nearest = (words) => {
    const at = words.findIndex((w) => AREA.test(w));
    // " k4" with its space: K4 begins a code there, and isn't the end of L1C 3K4
    const shorter = (list) => (at < 0 ? [] : [[list[at]], [` ${list[at].slice(0, 2)}`], []].map((code) => list.flatMap((w, i) => (i === at ? code : i === at + 1 && LOCAL.test(w) ? [] : w)))).find((x) => x.length && having(x).length);
    const near = shorter(words);
    if (near) return near;
    const right = respell(words, items.map((it) => it.key));
    return right && !having(right).length ? shorter(right) : right; // "montesori L5B 3X1"
  };

  const apply = () => {
    const words = typed(input.value);
    const picks = chipGroups.map((g) => g.querySelector('[aria-pressed="true"]')?.dataset.value || "").filter(Boolean);
    const active = words.length > 0 || picks.length > 0;
    const found = words.length && query ? query(input.value) : null;
    let list = found?.asked ? found.hits : having(words), fixed = found?.fixed;
    if (!list.length && !query) {
      const again = nearest(words), others = again ? having(again) : [];
      if (others.length) [list, fixed] = [others, again.map((w) => (CODE.test(w) ? w.trim().toUpperCase() : w)).join(" ")];
    }
    const hits = new Set(list);
    let shown = 0;
    for (const it of items) {
      const on = ((found && !found.asked) || hits.has(it)) && picks.every((p) => it.tags.includes(p));
      it.el.hidden = !on;
      if (on) shown++;
    }
    for (const g of groups) g.hidden = !g.querySelector("[data-filter-item]:not([hidden])");
    for (const g of limited) {
      const cap = !active && !g.open && g.mq.matches;
      let k = 0;
      for (const el of g.el.querySelectorAll("[data-filter-item]")) { // page order, so a re-sorted table keeps its new top rows
        if (el.hidden) continue;
        if (cap && ++k > g.n) el.hidden = true;
      }
      if (g.btn) g.btn.hidden = !cap || k <= g.n;
    }
    for (const x of extras) x.hidden = active;
    for (const x of reveals) x.hidden = !active;
    if (status) {
      if (fixed && shown) status.textContent = t("Nothing matches “{q}”. Showing results for “{fixed}”.", { q: input.value.trim(), fixed: asTyped(input.value, fixed) });
      else status.textContent = !active ? "" : shown ? status.dataset.some.replace("{n}", num(shown)).replace("{total}", num(items.length)) : status.dataset.none;
    }
  };
  input.addEventListener("input", debounce(apply, 80));
  input.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && input.value) {
      input.value = "";
      apply();
    }
  });
  for (const g of chipGroups) {
    for (const b of g.querySelectorAll("button[data-value]")) {
      b.addEventListener("click", () => {
        for (const x of g.querySelectorAll("button[data-value]")) {
          x.classList.toggle("on", x === b);
          x.setAttribute("aria-pressed", String(x === b));
        }
        apply();
      });
    }
  }
  for (const g of limited) {
    g.btn?.addEventListener("click", () => {
      const next = g.el.querySelectorAll("[data-filter-item]:not([hidden])").length;
      g.open = true;
      apply();
      // the button hides itself: keep the keyboard on the list, at the first row it revealed
      g.el.querySelectorAll("[data-filter-item]:not([hidden])")[next]?.querySelector("a")?.focus();
    });
    g.mq.addEventListener("change", apply);
  }
  root.addEventListener("sorted", apply); // sort.js reorders rows: the cap follows the new order
  const asked = !input.value && new URLSearchParams(location.search).get("q"); // from the site search
  if (asked) {
    input.value = asked;
    input.dispatchEvent(new Event("input", { bubbles: true })); // phone-fold.js opens its shortened lists on this
  }
  if (input.value || limited.length) apply(); // text typed before the script loaded, or restored by the browser; caps
  for (const g of chipGroups) earlyPress(g)?.click();
}
