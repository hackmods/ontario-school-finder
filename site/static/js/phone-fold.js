// Shorter long pages on phones (app.js loads this only at phone width, and only where the markup asks for it).
//   data-fold on a section or card:   its heading becomes a button that opens the rest
//   data-phone-limit="12" on a list:  its first 12 entries, then a "Show all" button
//     data-phone-items="li" beside it: the entries sit deeper, in groups; a group with none left to show goes too
//   data-phone-closed on a <details open>: starts closed
// Without this script, on a wider screen and in print, everything is shown. A link to something inside opens it.
import { arriving, land, qsa, t, num } from "./lib.js";

const openers = new Map(); // the box that hides things -> what opens it

for (const section of qsa("[data-fold]")) {
  const h = section.querySelector("h2, h3");
  if (!h || !h.nextElementSibling) continue;
  const box = h.parentElement;
  const b = document.createElement("button");
  b.type = "button";
  b.className = "fold-btn";
  b.append(...h.childNodes);
  h.append(b);
  const set = (open) => {
    box.classList.toggle("folded", !open);
    b.setAttribute("aria-expanded", String(open));
  };
  b.addEventListener("click", () => set(box.classList.contains("folded")));
  openers.set(section, () => set(true));
  set(false);
}

const lists = [];
for (const list of qsa("[data-phone-limit]")) {
  const items = [...(list.dataset.phoneItems ? list.querySelectorAll(list.dataset.phoneItems) : list.children)];
  const rest = items.slice(Number(list.dataset.phoneLimit));
  if (rest.length < 3) continue; // a button to show two more rows saves nothing
  const hide = new Set(rest);
  if (list.dataset.phoneItems) {
    const kept = new Set();
    for (const el of items.slice(0, -rest.length)) for (let p = el.parentElement; p !== list; p = p.parentElement) kept.add(p);
    for (const el of rest) for (let p = el.parentElement; p !== list; p = p.parentElement) if (!kept.has(p)) hide.add(p);
  }
  for (const el of hide) el.classList.add("over-limit");
  const b = document.createElement("button");
  b.type = "button";
  b.className = "btn btn-sm limit-more";
  b.textContent = t("Show all {n}", { n: num(items.length) });
  const open = () => {
    for (const el of hide) el.classList.remove("over-limit");
    b.remove();
  };
  b.addEventListener("click", () => {
    open();
    (rest[0].matches("a, button") ? rest[0] : rest[0].querySelector("a, button"))?.focus(); // the button is gone: carry on from the first new entry
  });
  (list.closest("table")?.parentElement ?? list).after(b); // a button can't sit inside a table
  openers.set(list, open);
  lists.push(open);
}
// searching, filtering or sorting works on the whole list
const all = (e) => {
  if (e.type === "click" && !e.target.closest("[data-value], [data-sort], button[data-filter]")) return;
  for (const open of lists) open();
};
for (const type of ["input", "change", "click"]) document.querySelector("main").addEventListener(type, all, { capture: true });
// a filter already in use (typed or pressed before this loaded, kept by the browser, or from the address): its matches may be past the limit
const chosen = (s) => s.selectedIndex !== Math.max(0, [...s.options].findIndex((o) => o.defaultSelected));
if (qsa("main input[type=search], main input[type=text]").some((el) => el.value) || qsa("main select").some(chosen)
  || qsa('main button[aria-pressed="true"]').some((b) => b.dataset.value || (b.dataset.filter && b.dataset.filter !== "all"))) for (const open of lists) open();

for (const d of qsa("details[data-phone-closed]")) d.open = false;

// `first`: the page has just loaded. The browser has jumped to the target, or is still scrolling to where it was before the lists
// above it got shorter, so go there again.
function reveal(hash, first) {
  const target = hash.length > 1 && document.getElementById(decodeURIComponent(hash.slice(1)));
  if (!target) return;
  let opened = false;
  for (const [box, open] of openers) {
    if (box !== target && !box.contains(target) && !target.contains(box)) continue;
    // a link to a list itself keeps its short form; a link to an entry of it needs the rest
    if (box.dataset.phoneLimit && !box.contains(target)) continue;
    open();
    opened = true;
  }
  for (let d = target.closest("details"); d; d = d.parentElement.closest("details")) d.open = true;
  if (first) {
    if (arriving()) land(target);
  } else if (opened) land(target); // the page is longer now, maybe by 50,000 pixels: no point in watching it scroll
}
addEventListener("hashchange", () => reveal(location.hash));
document.addEventListener("click", (e) => {
  const a = e.target.closest('a[href^="#"]');
  if (a) reveal(a.hash);
});
reveal(location.hash, true);
