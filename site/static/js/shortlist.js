// /shortlist/: the schools saved on this device (local storage only). Works from the compact school index and each school's
// own file, for its address and phone. A copied link carries the schools after the #, which browsers never send to a site:
// opening it shows that list, and saves it only when asked.
import { dataUrl, qs, esc, loadIndex, settled, t, u } from "./lib.js";
import { schoolSub } from "./search.js";
import { MAX_SHORTLIST, getShortlist, setShortlist } from "./shortlist-store.js";
import { setCompare, MAX_COMPARE } from "./compare-store.js";

const root = qs("[data-shortlist-root]");
const actions = qs("[data-sl-actions]");
let rows = null;
const details = {}; // id -> { address, city, postal_code, phone }
let looked = false; // the school list and each school's file have been asked for
let blocked = false; // the browser refused to save the list of a link
let failed = false; // the school list didn't load: the saved names still show, without their details

const SHARED = "#schools=";
function sharedList() {
  if (!location.hash.startsWith(SHARED)) return null;
  const ids = [...new Set(location.hash.slice(SHARED.length).split(","))].filter((id) => /^[A-Za-z0-9]{3,10}$/.test(id)).slice(0, MAX_SHORTLIST);
  const own = new Set(getShortlist().map((x) => x.id));
  if (!ids.length || ids.every((id) => own.has(id))) return null; // all saved already: it is just your list
  // a school that closed, or a mistyped link: once the list has loaded, a number it doesn't have is counted, not shown
  const known = (id) => !rows || !looked || details[id] || rows.some((r) => r.id === id);
  const list = ids.filter(known).map((id) => ({ id, name: rows?.find((r) => r.id === id)?.n || id }));
  return Object.assign(list, { lost: ids.length - list.length });
}

function where(id) {
  const s = details[id];
  if (!s) return "";
  const line = [[s.address, s.city].filter(Boolean).join(", "), s.postal_code].filter(Boolean).join(" ");
  return `<span class="s sl-where">${esc([line, s.phone].filter(Boolean).join(" · "))}</span>`;
}

function row(item, shared) {
  const r = rows?.find((x) => x.id === item.id);
  const name = r ? r.n : item.name || item.id;
  const sub = r ? `<span class="s" style="display:block">${esc(schoolSub(r))}${r.bn ? ` · ${esc(r.bn)}` : ""}</span>` : "";
  return `<li class="row-wrap"><a class="row-link" href="${u(`/school/${encodeURIComponent(item.id)}/`)}"><span class="pin sys-${esc(r?.sys || "other")}"></span><span class="main"><span class="t">${esc(name)}</span>${sub}${where(item.id)}</span></a>${shared ? "" : `<button type="button" class="icon-btn" data-sl-remove="${esc(item.id)}" title="${esc(t("Remove from shortlist"))}"><span class="visually-hidden">${esc(t("Remove {name} from the shortlist", { name }))}</span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button>`}</li>`;
}

function render() {
  const linked = sharedList();
  const shared = linked?.length ? linked : null;
  const list = shared || getShortlist();
  const lost = !linked?.lost ? "" : `<div class="note note-warn" role="status" data-sl-lost style="margin-bottom:12px"><div><p>${!shared ? t("No school in this link is on this site. Ask for the link again, or find a school.") : linked.lost === 1 ? t("1 school in this link isn’t on this site. It may have closed.") : t("{n} schools in this link aren’t on this site. They may have closed.", { n: linked.lost })}</p></div></div>`;
  if (actions) actions.hidden = !!shared || list.length === 0;
  const label = qs("[data-sl-compare] span");
  // one school can't be compared yet: the button opens Compare with it, ready for a second
  if (label) label.textContent = list.length === 1 ? t("Add one more to compare") : list.length > MAX_COMPARE ? t("Compare the first {n}", { n: MAX_COMPARE }) : t("Compare these");
  if (!list.length) {
    root.innerHTML = `${lost}<div class="note"><div><p>${t("Nothing on your shortlist yet. Press {button} on a school page to keep it here.", { button: `<strong>${t("Add to shortlist")}</strong>` })}</p><p style="margin:8px 0 0"><a class="btn btn-sm" href="${u("/search/")}">${t("Find a school")}</a></p></div></div>`;
    return;
  }
  const notice = failed ? `<div class="note note-warn" role="status" style="margin-bottom:12px"><div><p>${shared ? t("The school details didn’t load. Check your connection and reload the page.") : t("The school details didn’t load. Your list is still saved: check your connection and reload the page.")}</p></div></div>` : "";
  const share = shared ? `<div class="note" data-sl-shared style="margin-bottom:12px"><div><p>${shared.length === 1 ? t("This link holds 1 school. It isn’t saved in this browser.") : t("This link holds {n} schools. They aren’t saved in this browser.", { n: shared.length })}</p>${blocked ? `<p role="status" data-sl-blocked style="margin:8px 0 0"><strong>${t("This browser won’t save lists, so nothing was added. Keep the link: it opens this list again.")}</strong></p>` : `<p style="margin:8px 0 0"><button class="btn btn-sm btn-primary" type="button" data-sl-keep>${t("Add to my shortlist")}</button></p>`}</div></div>` : "";
  if (shared) return void (root.innerHTML = `${notice}${lost}${share}<div class="card" style="padding:4px 16px"><ul class="list" data-sl-list>${list.map((x) => row(x, true)).join("")}</ul></div>`);
  root.innerHTML = `${notice}${lost}<p class="small muted" style="margin:0 0 10px">${list.length === 1 ? t("1 school on your shortlist, in the order you added it.") : t("{n} schools on your shortlist, in the order you added them.", { n: list.length })}</p><div class="card" style="padding:4px 16px"><ul class="list" data-sl-list>${list.map((x) => row(x)).join("")}</ul></div>`;
}

root.addEventListener("click", (e) => {
  const b = e.target.closest("[data-sl-remove]");
  if (!b) return;
  setShortlist(getShortlist().filter((x) => x.id !== b.dataset.slRemove));
  render();
  qs("[data-sl-list] a, a.btn", root)?.focus();
});
root.addEventListener("click", (e) => {
  if (!e.target.closest("[data-sl-keep]")) return;
  const own = getShortlist();
  const add = (sharedList() || []).filter((x) => !own.some((y) => y.id === x.id));
  setShortlist([...own, ...add]);
  // nothing was saved: the link is the only copy, so it stays in the address bar
  if (add.length && !getShortlist().some((x) => x.id === add[0].id) && own.length < MAX_SHORTLIST) {
    blocked = true;
    return render();
  }
  history.replaceState(null, "", location.pathname);
  render();
  qs("[data-sl-list] a", root)?.focus();
});
addEventListener("hashchange", () => show());
qs("[data-sl-print]")?.addEventListener("click", () => window.print());
qs("[data-sl-share]")?.addEventListener("click", async (e) => {
  const span = e.currentTarget.querySelector("span");
  const link = `${location.origin}${location.pathname}${SHARED}${getShortlist().map((x) => x.id).join(",")}`;
  try {
    await navigator.clipboard.writeText(link);
    span.textContent = t("Link copied");
  } catch {
    history.replaceState(null, "", link); // no clipboard here: the link is in the address bar instead
    span.textContent = t("Copy the address bar");
  }
  setTimeout(() => (span.textContent = t("Copy link")), 2500);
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

async function show() {
  render();
  const ids = (sharedList() || getShortlist()).map((x) => x.id).filter((id) => !details[id]);
  await Promise.all([
    loadIndex().then((r) => { rows = r; }).catch(() => { failed = true; }),
    ...ids.map((id) => fetch(dataUrl(`/data/schools/${encodeURIComponent(id)}.json`)).then((r) => (r.ok ? r.json() : null)).then((s) => { if (s) details[id] = s; }).catch(() => {})),
  ]);
  looked = true;
  render();
}
show().finally(settled);
