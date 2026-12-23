// /shortlist/: the schools saved on this device (local storage only). Works from the compact school index; nothing is sent.
import { qs, esc, loadIndex, settled, t, u } from "./lib.js";
import { schoolSub } from "./search.js";
import { getShortlist, setShortlist } from "./shortlist-store.js";
import { setCompare, MAX_COMPARE } from "./compare-store.js";

const root = qs("[data-shortlist-root]");
const actions = qs("[data-sl-actions]");
let rows = null;
let failed = false; // the school list didn't load: the saved names still show, without their details

function row(item) {
  const r = rows?.find((x) => x.id === item.id);
  const name = r ? r.n : item.name || item.id;
  const sub = r ? `<span class="s" style="display:block">${esc(schoolSub(r))}${r.bn ? ` · ${esc(r.bn)}` : ""}</span>` : "";
  return `<li class="row-wrap"><a class="row-link" href="${u(`/school/${encodeURIComponent(item.id)}/`)}"><span class="pin sys-${esc(r?.sys || "other")}"></span><span class="main"><span class="t">${esc(name)}</span>${sub}</span></a><button type="button" class="icon-btn" data-sl-remove="${esc(item.id)}" title="${esc(t("Remove from shortlist"))}"><span class="visually-hidden">${esc(t("Remove {name} from the shortlist", { name }))}</span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button></li>`;
}

function render() {
  const list = getShortlist();
  if (actions) actions.hidden = list.length === 0;
  const label = qs("[data-sl-compare] span");
  // one school can't be compared yet: the button opens Compare with it, ready for a second
  if (label) label.textContent = list.length === 1 ? t("Add one more to compare") : list.length > MAX_COMPARE ? t("Compare the first {n}", { n: MAX_COMPARE }) : t("Compare these");
  if (!list.length) {
    root.innerHTML = `<div class="note"><div><p>${t("Nothing on your shortlist yet. Press {button} on a school page to keep it here.", { button: `<strong>${t("Add to shortlist")}</strong>` })}</p><p style="margin:8px 0 0"><a class="btn btn-sm" href="${u("/search/")}">${t("Find a school")}</a></p></div></div>`;
    return;
  }
  const notice = failed ? `<div class="note note-warn" role="status" style="margin-bottom:12px"><div><p>${t("The school details didn’t load. Your list is still saved: check your connection and reload the page.")}</p></div></div>` : "";
  root.innerHTML = `${notice}<p class="small muted" style="margin:0 0 10px">${list.length === 1 ? t("1 school on your shortlist, in the order you added it.") : t("{n} schools on your shortlist, in the order you added them.", { n: list.length })}</p><div class="card" style="padding:4px 16px"><ul class="list" data-sl-list>${list.map(row).join("")}</ul></div>`;
}

root.addEventListener("click", (e) => {
  const b = e.target.closest("[data-sl-remove]");
  if (!b) return;
  setShortlist(getShortlist().filter((x) => x.id !== b.dataset.slRemove));
  render();
  qs("[data-sl-list] a, a.btn", root)?.focus();
});
qs("[data-sl-clear]")?.addEventListener("click", () => {
  setShortlist([]);
  render();
});
qs("[data-sl-compare]")?.addEventListener("click", () => {
  const ids = getShortlist().slice(0, MAX_COMPARE);
  setCompare(ids);
  location.href = u(`/compare/?ids=${ids.map((x) => encodeURIComponent(x.id)).join(",")}`);
});

render();
loadIndex().then((r) => { rows = r; }).catch(() => { failed = true; }).then(render).finally(settled);
