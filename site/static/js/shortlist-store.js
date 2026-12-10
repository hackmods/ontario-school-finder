// The shortlist and the "schools you've viewed" list: kept only in this browser's local storage (same approach as
// compare-store.js). No account, nothing sent anywhere.
import { store } from "./lib.js";

export const MAX_SHORTLIST = 50;
export const MAX_VIEWED = 8;

const clean = (v, max) => (Array.isArray(v) ? v.filter((x) => x && x.id).slice(0, max) : []);

export const getShortlist = () => clean(store.get("osf-shortlist", []), MAX_SHORTLIST);

export function setShortlist(list) {
  const l = clean(list, MAX_SHORTLIST);
  store.set("osf-shortlist", l);
  document.dispatchEvent(new CustomEvent("osf:shortlist", { detail: l }));
}

export function toggleShortlist(id, name) {
  const list = getShortlist();
  const i = list.findIndex((x) => x.id === id);
  if (i >= 0) list.splice(i, 1);
  else list.push({ id, name });
  setShortlist(list);
}

export const getViewed = () => clean(store.get("osf-viewed", []), MAX_VIEWED);

/** A school page was opened: remember it (newest first) so Compare can offer "Schools you've viewed". */
export function recordViewed(id, name) {
  const list = getViewed().filter((x) => x.id !== id);
  list.unshift({ id, name });
  store.set("osf-viewed", list.slice(0, MAX_VIEWED));
}
