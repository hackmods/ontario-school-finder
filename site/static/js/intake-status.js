// A status always shows the date it was checked and does not lapse with age. It goes once its term starts.
import { qs, qsa } from "./lib.js";

const toronto = new Intl.DateTimeFormat("sv-SE", { timeZone: "America/Toronto" });
function update() {
  const today = toronto.format(new Date());
  for (const notice of qsa("[data-intake-status]")) {
    const card = notice.closest("[data-term]");
    const started = card.dataset.term <= today.slice(0, 7);
    qs("[data-current]", notice).hidden = started;
    qs("[data-ps-save]", card).disabled = started;
  }
  const table = qs("[data-coverage-dates]");
  if (table) {
    for (const row of qsa("[data-days]", table)) {
      const count = row.dataset.days.split(" ").filter((day) => day >= today).length;
      row.hidden = !count;
      qs("td.n", row).textContent = count;
    }
    table.parentElement.hidden = !qs("[data-days]:not([hidden])", table);
    qs("[data-expired]").hidden = !table.parentElement.hidden;
  }
}
addEventListener("pageshow", update);
addEventListener("beforeprint", update);
document.addEventListener("visibilitychange", update);
setInterval(update, 30000);
update();
