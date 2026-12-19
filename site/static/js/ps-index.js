// Colleges and universities index: every campus with a pin on one map; a tap opens its college or university.
import { lazyMap, addCampuses, boundsOf } from "./maps.js";
import { dataUrl, t, km, fmtKm } from "./lib.js";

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

// Filter chips (filter.js) and "Near me": hidden until this script runs, so the A to Z list works without JavaScript.
// Near me sorts each list by the straight-line distance from the browser's own location to the institution's closest campus on the
// map. The position stays in memory in this tab, never stored or sent. An institution with no campus on the map yet comes last.
// The only sorts are A to Z and nearest: this list is never ranked.

const controls = document.querySelector("[data-ps-controls]");
if (controls) {
  controls.hidden = false;
  const root = controls.closest("[data-filter]");
  const status = root.querySelector("[data-ps-status]");
  status.hidden = false;
  const idle = status.textContent;
  const sortBtns = [...controls.querySelectorAll("[data-sort]")];
  const lists = [...root.querySelectorAll("[data-filter-group] > ul")];
  const rows = lists.map((ul) => [...ul.children].map((li, i) => ({
    li,
    i,
    pins: (li.dataset.pins || "").split(" ").filter(Boolean).map((p) => p.split(",").map(Number)),
    sub: li.querySelector(".s"),
  })));
  let at = null; // [lon, lat], this tab only

  const pressed = (v) => {
    for (const b of sortBtns) {
      b.classList.toggle("on", b.dataset.sort === v);
      b.setAttribute("aria-pressed", String(b.dataset.sort === v));
    }
  };

  function apply(mode) {
    lists.forEach((ul, k) => {
      const withDist = rows[k].map((r) => ({ ...r, d: mode === "near" && r.pins.length ? Math.min(...r.pins.map((p) => km(at, p))) : null }));
      withDist.sort((a, b) => (mode === "near" ? (a.d ?? 1e9) - (b.d ?? 1e9) : 0) || a.i - b.i);
      for (const r of withDist) {
        r.sub?.querySelector(".ps-dist")?.remove();
        if (r.d !== null && r.sub) {
          const d = document.createElement("span");
          d.className = "ps-dist";
          d.textContent = ` · ${fmtKm(r.d)}`;
          r.sub.append(d);
        }
        ul.append(r.li);
      }
    });
  }

  function locate() {
    if (!("geolocation" in navigator)) return Promise.reject(t("This browser can’t share its location."));
    if (!window.isSecureContext) return Promise.reject(t("Location only works on the secure (https) address of this site."));
    status.textContent = t("Asking your browser for your location…");
    return new Promise((resolve, reject) =>
      navigator.geolocation.getCurrentPosition(
        (pos) => resolve([pos.coords.longitude, pos.coords.latitude]),
        () => reject(t("Your browser didn’t share a location.")),
        { enableHighAccuracy: false, timeout: 15000, maximumAge: 300000 },
      ),
    );
  }

  for (const b of sortBtns) {
    b.addEventListener("click", async () => {
      if (b.dataset.sort === "near") {
        try {
          at = at || (await locate());
        } catch (why) {
          pressed("az");
          apply("az");
          status.textContent = `${why} ${t("Showing A to Z.")}`;
          return;
        }
        pressed("near");
        apply("near");
        status.textContent = t("Nearest first, as the crow flies to each one’s closest campus on the map. An institution with no campus on the map yet comes last.")
          + (root.querySelector("#institutes") ? ` ${t("Indigenous Institutes are not on the map yet, so they stay A to Z.")}` : "");
      } else {
        pressed("az");
        apply("az");
        status.textContent = idle;
      }
    });
  }
}
