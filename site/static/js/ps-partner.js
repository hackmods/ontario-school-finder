// Recheck a retained page just like the other intake notices, including on history restore.
const toronto = new Intl.DateTimeFormat("sv-SE", { timeZone: "America/Toronto" });
const groups = [...document.querySelectorAll("[data-partner-group]")].map(group => {
  const category = group.dataset.partnerGroup;
  const filter = document.querySelector(`[data-partner-available="${category}"]`);
  const heading = document.querySelector(`[data-partner-heading="${category}"]`);
  const rows = [...group.querySelectorAll("[data-partner-row]")];
  filter?.addEventListener("change", update);
  return { group, rows, filter, heading };
});

function update() {
  const today = toronto.format(new Date());
  for (const { group, rows, filter, heading } of groups) {
    let count = 0;
    if (heading) heading.hidden = false;
    if (filter) filter.closest("label").hidden = false;
    for (const row of rows) {
      const data = row.dataset;
      const authorized = data.checked <= today && today <= data.agreement;
      const current = authorized && data.current === "yes" && today <= data.valid;
      const open = current && !!data.openFrom && data.openFrom <= today && today <= data.openTo;
      for (const detail of row.querySelectorAll("[data-partner-current]")) detail.hidden = !current;
      row.querySelector("[data-partner-recheck]").hidden = current;
      const badge = row.querySelector("[data-partner-open]");
      if (badge) badge.hidden = !open;
      row.hidden = !authorized || (!current && data.archive !== "yes") || (filter?.checked && !open);
      if (!row.hidden) count++;
    }
    group.querySelector("[data-partner-none]").hidden = count > 0;
  }
}

if (groups.length) {
  addEventListener("pageshow", update);
  addEventListener("beforeprint", update);
  document.addEventListener("visibilitychange", update);
  setInterval(update, 30000);
  update();
}
