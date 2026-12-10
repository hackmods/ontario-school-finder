// Program search: which of Ontario's public colleges the Ministry has approved to offer a program.
// Sorts: A to Z, or nearest (from "Use my location": the position stays in memory in this tab, never stored or sent).
// No other sort, ever: a program search is not a ranking.
import { LANG, t, u, esc, norm, num, km, fmtKm, dataUrl, qs } from "./lib.js";

const form = qs("[data-pg-form]");
if (form) {
  const $q = qs("[data-pg-q]");
  const $cred = qs("[data-pg-cred]");
  const $college = qs("[data-pg-college]");
  const $sort = qs("[data-pg-sort]");
  const $status = qs("[data-pg-status]");
  const $count = qs("[data-pg-count]");
  const $list = qs("[data-pg-results]");
  const $more = qs("[data-pg-more]");
  const PAGE = 60;
  let shown = PAGE;
  let at = null; // [lon, lat], this tab only
  const idle = $status.textContent;

  const data = await fetch(dataUrl("/data/college-programs-index.json")).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  if (!data) {
    $count.textContent = t("The program list didn’t load. Try again in a moment.");
  } else {
    const fr = LANG === "fr";
    const colleges = data.colleges.map((c) => ({ ...c, name: (fr && c.nf) || c.n }));
    const creds = data.creds.map((c) => (fr ? c[1] : c[0]));
    const rows = data.rows.map(([ci, cr, title, cip]) => ({
      ci,
      cr,
      title,
      field: data.cips[cip][fr ? 1 : 0],
      _f: norm(`${data.cips[cip][0]} ${data.cips[cip][1]}`), // the field, in both languages
      _t: norm(title),
    }));
    const collegeIndex = Object.fromEntries(colleges.map((c, i) => [c.id, i]));
    const nameKey = colleges.map((c) => norm(c.name));

    const distances = () => colleges.map((c) => (at && c.p.length ? Math.min(...c.p.map((p) => km(at, p))) : null));

    function render() {
      const words = norm($q.value).split(" ").filter(Boolean);
      const cred = $cred.value === "" ? null : Number($cred.value);
      const col = $college.value === "" ? null : collegeIndex[$college.value];
      let hits = rows.filter((r) => (cred === null || r.cr === cred) && (col === null || r.ci === col) && (words.every((w) => r._t.includes(w)) || words.every((w) => r._f.includes(w))));
      const dist = $sort.value === "near" && at ? distances() : null;
      if (dist) {
        // colleges with no campus pin yet have no distance and go last
        hits = hits.slice().sort((a, b) => (dist[a.ci] ?? 1e9) - (dist[b.ci] ?? 1e9) || a._t.localeCompare(b._t) || nameKey[a.ci].localeCompare(nameKey[b.ci]));
      }
      // the index is already A to Z by program title, then college
      $count.textContent = hits.length === 0 ? t("No approved program matches that.") : hits.length === 1 ? t("1 approved program") : t("{n} approved programs", { n: num(hits.length) });
      const page = hits.slice(0, shown);
      $list.innerHTML = page
        .map((r) => {
          const c = colleges[r.ci];
          const d = dist && dist[r.ci] != null ? `<span class="side">${esc(fmtKm(dist[r.ci]))}</span>` : "";
          return `<li><a class="row-link" href="${esc(u(`/college/${c.id}/`))}#programs"><span class="main"><span class="t">${esc(r.title)}</span><span class="s">${esc(c.name)} · ${esc(creds[r.cr])} · ${esc(r.field)}</span></span>${d}</a></li>`;
        })
        .join("");
      $more.hidden = hits.length <= shown;
    }

    const reset = () => {
      shown = PAGE;
      render();
    };

    function locate() {
      if (!("geolocation" in navigator)) return Promise.reject(t("This browser can’t share its location."));
      if (!window.isSecureContext) return Promise.reject(t("Location only works on the secure (https) address of this site."));
      $status.textContent = t("Asking your browser for your location…");
      return new Promise((resolve, reject) =>
        navigator.geolocation.getCurrentPosition(
          (pos) => resolve([pos.coords.longitude, pos.coords.latitude]),
          () => reject(t("Your browser didn’t share a location.")),
          { enableHighAccuracy: false, timeout: 15000, maximumAge: 300000 },
        ),
      );
    }

    $sort.addEventListener("change", async () => {
      if ($sort.value === "near" && !at) {
        try {
          at = await locate();
          $status.textContent = t("Colleges nearest first, measured in a straight line to each college’s closest campus pin. A college with no campus pin yet comes last.");
        } catch (why) {
          $sort.value = "az";
          $status.textContent = `${why} ${t("Showing A to Z.")}`;
        }
      } else if ($sort.value === "az") {
        $status.textContent = idle;
      }
      reset();
    });
    $q.addEventListener("input", reset);
    $cred.addEventListener("change", reset);
    $college.addEventListener("change", reset);
    $more.addEventListener("click", () => {
      shown += PAGE;
      render();
    });
    const q = new URLSearchParams(location.search).get("q");
    if (q) $q.value = q;
    render();
  }
}
