const controls = document.querySelector("[data-research-controls]");
if (controls) {
  const query = controls.querySelector("#research-q");
  const sector = controls.querySelector("#research-sector");
  const status = controls.querySelector("[data-research-status]");
  const cards = [...document.querySelectorAll("[data-research-measure]")];
  const normal = s => s.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLocaleLowerCase().trim();
  const records = cards.map(card => ({ card, search: normal(card.querySelector("h3").textContent + " " + card.querySelector("p").textContent) }));
  const update = () => {
    const terms = normal(query.value).split(/\s+/);
    let count = 0;
    for (const { card, search } of records) {
      const show = terms.every(term => search.includes(term)) && (!sector?.value || card.dataset.sector === sector.value);
      card.hidden = !show;
      count += Number(show);
    }
    status.textContent = count
      ? status.dataset.some.replace("{n}", count).replace("{total}", cards.length)
      : status.dataset.none;
  };
  query.addEventListener("input", update);
  sector?.addEventListener("change", update);
  controls.querySelector("#research-reset").addEventListener("click", () => {
    query.value = "";
    if (sector) sector.value = "";
    update();
    query.focus();
  });
  controls.hidden = false;
  update();
}
