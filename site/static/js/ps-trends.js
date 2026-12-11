// College pages with partner campuses: a Domestic / International / All toggle over the students-each-year panels.
// The panels are plain headings, charts and tables in the page, all visible without JavaScript; this script shows one at a time.
for (const root of document.querySelectorAll("[data-ps-trend]")) {
  const toggle = root.querySelector("[data-ps-trend-toggle]");
  const panels = [...root.querySelectorAll(".ps-trend-panel")];
  if (!toggle || panels.length < 2) continue;
  const buttons = [...toggle.querySelectorAll("button[data-view]")];
  const show = (view) => {
    for (const p of panels) p.hidden = p.dataset.view !== view;
    for (const b of buttons) b.setAttribute("aria-pressed", String(b.dataset.view === view));
  };
  toggle.hidden = false;
  root.classList.add("is-toggled");
  for (const p of root.querySelectorAll(".ps-trend-h")) p.hidden = true; // the buttons name the view
  for (const b of buttons) b.addEventListener("click", () => show(b.dataset.view));
  show("all");
}
