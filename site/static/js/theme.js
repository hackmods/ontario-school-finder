/* Loaded in <head>, before anything shows, so kept tiny. Applies the saved light/dark choice before first paint. */
try { var t = localStorage.getItem("osf-theme"); if (t) document.documentElement.dataset.theme = t; } catch (e) {}
/* A page's own script loads after its buttons show. In a [data-early] group, remember the last button pressed until
   that script takes over: it presses the button again (see the end of explore.js). */
document.addEventListener("click", function (e) {
  var b = e.target.closest && e.target.closest("[data-early] button");
  if (!b) return;
  var old = b.closest("[data-early]").querySelector("[data-pressed]");
  if (old) old.removeAttribute("data-pressed");
  b.setAttribute("data-pressed", "");
}, true);
