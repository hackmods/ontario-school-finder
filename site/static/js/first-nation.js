// /first-nation-schools/: the communities with a school on this site (reserve boundaries, Natural Resources Canada),
// each listing its schools when selected, and a pin only for schools where two sources agree on the building.
import { dataUrl } from "./lib.js";
import { lazyMap, readMapData, addSchoolLayer, addCommunities, pointsFC, boundsOf } from "./maps.js";

const data = readMapData();
const container = document.querySelector('[data-map="first-nation"]');
if (data && container) {
  const communities = fetch(dataUrl("/data/geo/first-nation-communities.geojson")).then((r) => r.json());
  lazyMap(container, { map: { center: [-85.5, 49.5], zoom: 4.6 } }, async (map, gl) => {
    let fc;
    try {
      fc = await communities;
      addCommunities(map, gl, "communities", fc, data.names || {});
    } catch {
      /* outlines failed to load; pins and the list still work */
    }
    addSchoolLayer(map, gl, "schools", pointsFC(data.schools), { radius: 6 });
    const coords = data.schools.map((s) => [s.x, s.y]); // every school's point, pinned or not, frames the map
    if (fc) coords.push(...fc.features.map((f) => f.geometry.coordinates));
    if (coords.length) map.fitBounds(boundsOf(coords), { padding: 30, maxZoom: 9, duration: 0 });
  });
}
