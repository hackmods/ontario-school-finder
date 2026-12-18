import { norm, num, qs, qsa } from "./lib.js";

// A historical campus name is never a live registration match.
const controls = qs(".archive-controls");
const field = qs("#archive-query");
const groups = qsa("#archive-list details").map(group => ({
  group, title: qs("summary", group).textContent.replace(/ \(\d+\)$/, ""),
  rows: qsa("li", group).map(row => ({ row, text: norm(row.innerText || row.textContent) })),
}));

function filter() {
  const tokens = norm(field.value).split(/\s+/).filter(Boolean);
  let total = 0;
  for (const { group, title, rows } of groups) {
    let count = 0;
    for (const { row, text } of rows) {
      row.hidden = !tokens.every(t => text.includes(t) || norm(title).includes(t));
      if (!row.hidden) count++;
    }
    group.hidden = !count;
    group.open = !!count && tokens.length > 0;
    qs("summary", group).textContent = title + " (" + num(count) + ")";
    total += count;
  }
  qs("#archive-count").textContent = num(total);
}
field.addEventListener("input", filter);
qs("#archive-clear").onclick = () => { field.value = ""; filter(); field.focus(); };
controls.hidden = false;
filter();
