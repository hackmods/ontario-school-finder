// Shared rendering of school result rows.
import { esc, fmtKm, icon, badgesHTML, t, u } from "./lib.js";
import { schoolSub } from "./search.js";

export function schoolRow(r, { distance } = {}) {
  // pk "c": a First Nation school with no agreed pin yet, measured to a point inside its community or postal area
  const approx = r.pk === "c";
  const side = distance != null ? `<span class="side" title="${esc(approx ? t("Approximate: measured to a point inside the school’s community or postal area until its map pin is checked") : t("Straight-line distance"))}">${approx ? "≈ " : ""}${fmtKm(distance)}</span>` : "";
  return `<li class="row-wrap"><a class="row-link" href="${u(`/school/${encodeURIComponent(r.id)}/`)}"><span class="pin sys-${esc(r.sys)}"></span><span class="main"><span class="t">${esc(r.n)}</span><span class="s" style="display:block">${esc(schoolSub(r))}${r.bn ? ` · ${esc(r.bn)}` : ""}</span>${badgesHTML(r)}</span>${side}</a><button type="button" class="icon-btn" data-compare-toggle="${esc(r.id)}" data-compare-name="${esc(r.n)}" aria-pressed="false" title="${esc(t("Add to compare"))}"><span class="visually-hidden">${esc(t("Compare {name}", { name: r.n }))}</span>${icon("plus")}</button></li>`;
}
