// A static build may outlive a provider's reviewed intake. Local time is Ontario time.
const parts = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Toronto",
  year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(new Date());
const today = ["year", "month", "day"].map(type => parts.find(part => part.type === type).value).join("-");
for (const group of document.querySelectorAll("[data-partner-group]")) {
  const rows = [...group.querySelectorAll("[data-partner-row]")];
  const filter = document.querySelector(`[data-partner-available="${group.dataset.partnerGroup}"]`);
  const usable = row => today <= row.dataset.agreement;
  const current = row => usable(row) && row.dataset.current === "yes" && today <= row.dataset.valid;
  const available = row => current(row) && !!row.dataset.openFrom &&
    row.dataset.openFrom <= today && today <= row.dataset.openTo;
  for (const row of rows) {
    row.querySelectorAll("[data-partner-current]").forEach(el => { el.hidden = !current(row); });
    row.querySelector("[data-partner-recheck]").hidden = current(row);
    const badge = row.querySelector("[data-partner-open]");
    if (badge) badge.hidden = !available(row);
  }
  function refresh() {
    let count = 0;
    for (const row of rows) {
      row.hidden = !usable(row) || (!current(row) && row.dataset.archive !== "yes") ||
        (filter?.checked && !available(row));
      if (!row.hidden) count++;
    }
    group.querySelector("[data-partner-none]").hidden = count > 0;
  }
  if (filter) {
    filter.closest("label").hidden = false;
    filter.addEventListener("change", refresh);
  }
  refresh();
}
