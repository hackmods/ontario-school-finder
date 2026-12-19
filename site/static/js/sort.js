// Sortable tables: <table data-sortable> whose column headings hold a <button> inside <th data-sort="text|num">.
// Each cell carries its sort value in data-v (empty = no figure; those rows always sort last).
// Without this script the table is simply shown in its built order (A to Z).
import { earlyPress } from "./lib.js";

const LANG = document.documentElement.lang.startsWith("fr") ? "fr" : "en";
const collator = new Intl.Collator(LANG, { sensitivity: "base", numeric: true });

for (const table of document.querySelectorAll("table[data-sortable]")) {
  const heads = [...table.tHead.rows[0].cells];
  const body = table.tBodies[0];
  heads.forEach((th, col) => {
    const btn = th.querySelector("button");
    if (!btn || !th.dataset.sort) return;
    btn.addEventListener("click", () => {
      const dir = th.getAttribute("aria-sort") === "ascending" ? "descending" : th.getAttribute("aria-sort") === "descending" ? "ascending" : th.dataset.sort === "num" ? "descending" : "ascending";
      for (const h of heads) h.removeAttribute("aria-sort");
      th.setAttribute("aria-sort", dir);
      const sign = dir === "ascending" ? 1 : -1;
      const rows = [...body.rows].map((tr) => ({ tr, v: tr.cells[col].dataset.v ?? "" }));
      rows.sort((a, b) => {
        if ((a.v === "") !== (b.v === "")) return a.v === "" ? 1 : -1; // no figure: always last
        return sign * (th.dataset.sort === "num" ? Number(a.v) - Number(b.v) : collator.compare(a.v, b.v));
      });
      body.append(...rows.map((r) => r.tr));
      table.dispatchEvent(new Event("sorted", { bubbles: true })); // filter.js keeps a capped list's top rows

    });
  });
  earlyPress(table.tHead)?.click();
}
