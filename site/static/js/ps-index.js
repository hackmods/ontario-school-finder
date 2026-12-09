// Colleges and universities index: every campus with a pin on one map; a tap opens its college or university.
import { lazyMap, addCampuses, boundsOf } from "./maps.js";
import { dataUrl } from "./lib.js";

const container = document.querySelector('[data-map="ps-index"]');
if (container) {
  lazyMap(container, { map: { center: [-80.5, 45.5], zoom: 4.5 } }, async (map, gl) => {
    try {
      const fc = await fetch(dataUrl("/data/geo/post-secondary.geojson")).then((r) => r.json());
      addCampuses(map, gl, "campuses", fc);
      if (fc.features.length) map.fitBounds(boundsOf(fc.features.map((f) => f.geometry.coordinates)), { padding: 28, duration: 0 });
    } catch {
      /* the list below still has every campus */
    }
  });
}
