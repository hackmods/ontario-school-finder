// The browser side of address search: fetches the address index files (/data/addresses/, built by
// scripts/address-index.mjs) on first use and runs address.js against them. Only file names leave the page, never what
// was typed: a street name's first two letters, a file of house numbers, a postal area's file.
import { dataUrl } from "./lib.js";
import { locate, suggest, looksLikeCorner } from "./address.js";

const files = new Map();
function get(rel) {
  if (!files.has(rel)) files.set(rel, fetch(dataUrl(`/data/addresses/${rel}`)).then((r) => (r.ok ? r.json() : null)).catch(() => null));
  return files.get(rel);
}

let ioPromise;
function io() {
  ioPromise ||= get("towns.json").then((list) => (list ? { towns: new Set(list), loadShard: (k) => get(`streets/${k}.json`), loadBucket: (id) => get(`n/${id}.json`) } : null));
  return ioPromise;
}

/** Up to `limit` complete addresses for what has been typed so far: [{ label }]. Empty when the index is missing. */
export async function addressSuggestions(q, limit = 4) {
  const x = await io();
  return x ? suggest(q, x, { limit }) : [];
}

/**
 * Place a typed address on this site. status: exact | between | approx (with lat, lon, label), choices (choices[]),
 * not-found, not-an-address, corner (two streets: the index has no corners), unavailable (no index here).
 */
export async function placeAddress(q) {
  if (looksLikeCorner(q)) return { status: "corner" };
  const x = await io();
  if (!x) return { status: "unavailable" };
  return locate(q, x);
}

/** A full postal code's point (the building nearest the middle of its addresses), or null. "K7L2Z3" or "K7L 2Z3". */
export async function placePostal(code) {
  const c = String(code).toUpperCase().replace(/\s+/g, "");
  const f = await get(`postal/${c.slice(0, 3)}.json`);
  const p = f && f[c.slice(3)];
  return p ? { lat: p[0], lon: p[1], addresses: p[2], rural: c[1] === "0" } : null;
}
