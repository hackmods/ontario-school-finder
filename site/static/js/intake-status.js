// The static fallback links directly to the publisher. Never carry an opening status forward.
import { qs, qsa } from "./lib.js";

const toronto = new Intl.DateTimeFormat("sv-SE", { timeZone: "America/Toronto" });
function update() {
  const today = toronto.format(new Date());
  for (const notice of qsa("[data-reviewed]")) {
    const days = (Date.parse(today) - Date.parse(notice.dataset.reviewed)) / 86400000;
    const expired = notice.closest("[data-term]").dataset.term <= today.slice(0, 7);
    const fresh = !expired && days >= 0 && days < 7;
    qs("[data-current]", notice).hidden = !fresh;
    qs("[data-recheck]", notice).hidden = fresh;
    qs("[data-ps-save]", notice.closest("[data-term]")).disabled = expired;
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
