import { norm, t } from "./lib.js";

const controls = document.querySelector("[data-resource-filters]");
const search = document.getElementById("resource-search");
const sector = document.getElementById("resource-sector");
const topic = document.getElementById("resource-topic");
const matches = document.querySelector("[data-matches]");
const rows = [...document.querySelectorAll(".student-row")].map(row => ({
  row, name: norm(row.dataset.search), links: row.dataset.links.split(" "),
}));

function filter() {
  const query = norm(search.value);
  let count = 0;
  for (const { row, name, links } of rows) {
    row.hidden = !name.includes(query) || (sector.value && sector.value !== row.dataset.sector)
      || (topic.value && !links.includes(topic.value));
    if (!row.hidden) count++;
    for (const item of row.querySelectorAll("[data-topic]")) {
      item.hidden = Boolean(topic.value && topic.value !== item.dataset.topic);
    }
  }
  document.querySelector('[href="#resource-results"]').hidden = count === 0;
  matches.textContent = count
    ? t("Showing {n} of {total} institutions", { n: count, total: rows.length })
    : t("No matches. Try another name or reset the filters.");
}

controls.addEventListener("input", filter);
document.getElementById("resource-reset").addEventListener("click", () => {
  search.value = sector.value = topic.value = "";
  filter();
  search.focus();
});
controls.hidden = document.querySelector("[data-summary]").hidden = false;
filter();
