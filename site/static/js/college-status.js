// A college's intake statuses always show the day they were read and never lapse with age. Each goes when its month begins.
import { qs, qsa } from "./lib.js";

const month = new Intl.DateTimeFormat("sv-SE", { timeZone: "America/Toronto" }).format(new Date()).slice(0, 7);
for (const row of qsa("[data-starts]")) row.hidden = row.dataset.starts <= month;
for (const box of qsa("[data-college-status]")) {
  const over = !qs("tbody tr:not([hidden])", box);
  qs("[data-status-over]", box).hidden = !over;
  qs(".table-wrap", box).hidden = over;
}
