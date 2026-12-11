// Which board-published attendance area covers a point? Tested in the browser against /data/official-areas.json (the same
// geometry each school page draws). The point never leaves the page. Only boards that publish their areas appear.
import { dataUrl } from "./lib.js";

// ray casting; a ring is [[lon, lat], ...]
function inRing(p, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i];
    const [xj, yj] = ring[j];
    if (yi > p[1] !== yj > p[1] && p[0] < ((xj - xi) * (p[1] - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

// a polygon is its outer ring plus holes
const inPolygon = (p, rings) => inRing(p, rings[0]) && !rings.slice(1).some((h) => inRing(p, h));

export function inGeometry(p, g) {
  if (!g) return false;
  if (g.type === "Polygon") return inPolygon(p, g.coordinates);
  if (g.type === "MultiPolygon") return g.coordinates.some((poly) => inPolygon(p, poly));
  return false;
}

let areasPromise;
export function loadAreas() {
  areasPromise ||= fetch(dataUrl("/data/official-areas.json")).then((r) => (r.ok ? r.json() : { areas: [] })).then((j) => j.areas || []).catch(() => []);
  return areasPromise;
}

/** The areas that contain the point [lon, lat]: [{id, n (school name), b (board), l (level), e (edited)}]. */
export async function areasAt(at) {
  const areas = await loadAreas();
  return areas.filter((a) => inGeometry(at, a.g)).map(({ g, ...rest }) => rest);
}
