// Runs on every page: menu, theme, compare tray, and search boxes.
import { store, qs, qsa, t, u, earlyPress } from "./lib.js";
import { getCompare, setCompare, toggleCompare } from "./compare-store.js";
import { MAX_SHORTLIST, getShortlist, toggleShortlist, recordViewed } from "./shortlist-store.js";

// ---- mobile menu --------------------------------------------------------
// Drops over the page; the page behind is dimmed and held still while it is open. Closes on a second tap of
// the button, a tap outside, Escape, choosing a link, or the screen growing past the phone layout.
const toggle = qs("[data-menu-toggle]");
const menu = qs("#mobile-menu");
const scrim = qs("[data-menu-scrim]");
function setMenu(open, { focus = false } = {}) {
  if (!toggle || !menu) return;
  menu.classList.toggle("open", open);
  toggle.setAttribute("aria-expanded", String(open));
  document.documentElement.classList.toggle("menu-open", open);
  if (scrim) scrim.hidden = !open;
  if (open) menu.scrollTop = 0;
  if (focus) (open ? qs("a", menu) : toggle)?.focus({ preventScroll: true });
}
toggle?.addEventListener("click", () => setMenu(!menu.classList.contains("open")));
scrim?.addEventListener("click", () => setMenu(false));
menu?.addEventListener("click", (e) => { if (e.target.closest("a")) setMenu(false); });
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && menu?.classList.contains("open")) setMenu(false, { focus: true });
});
for (const width of [1060, 1160]) {
  matchMedia(`(min-width: ${width}px)`).addEventListener("change", (e) => { if (e.matches) setMenu(false); });
}
// back/forward cache: a page restored with the menu open would come back dimmed and stuck
addEventListener("pageshow", (e) => { if (e.persisted) setMenu(false); });
earlyPress(toggle)?.click(); // tapped before this script loaded (on French pages that can be after the page counts as loaded)

// ---- header "Browse" menu: closes on Escape (focus back to its button) and on a tap or click outside it
const browse = qs("[data-nav-browse]");
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && browse?.open) {
    browse.open = false;
    qs("summary", browse).focus();
  }
});
document.addEventListener("click", (e) => { if (browse?.open && !browse.contains(e.target)) browse.open = false; });

// ---- theme --------------------------------------------------------------
const themeBtn = qs("[data-theme-toggle]");
const order = ["auto", "light", "dark"];
function applyTheme(choice) {
  if (choice === "auto") delete document.documentElement.dataset.theme;
  else document.documentElement.dataset.theme = choice;
  if (themeBtn) themeBtn.querySelector("span").textContent = choice === "light" ? t("Theme: light") : choice === "dark" ? t("Theme: dark") : t("Theme: auto");
  document.dispatchEvent(new CustomEvent("osf:theme", { detail: choice }));
}
applyTheme(store.get("osf-theme-choice", "auto"));
themeBtn?.addEventListener("click", () => {
  const cur = store.get("osf-theme-choice", "auto");
  const next = order[(order.indexOf(cur) + 1) % order.length];
  store.set("osf-theme-choice", next);
  try {
    if (next === "auto") localStorage.removeItem("osf-theme");
    else localStorage.setItem("osf-theme", next);
  } catch {}
  applyTheme(next);
});

// a list button that changed nothing (private windows and some settings block saving): it says so instead of staying silent
function notSaved(btn, why = t("This browser won’t save lists")) {
  const label = btn.querySelector("span:not(.visually-hidden)");
  if (label) label.textContent = why;
  btn.title = why;
}

// ---- compare list (max 6, saved only in this browser) ------------------
function renderCompare() {
  const list = getCompare();
  for (const b of qsa("[data-compare-count]")) {
    b.textContent = String(list.length);
    b.hidden = list.length === 0;
  }
  for (const btn of qsa("[data-compare-toggle]")) {
    const on = list.some((x) => x.id === btn.dataset.compareToggle);
    btn.setAttribute("aria-pressed", String(on));
    const label = btn.querySelector("span:not(.visually-hidden)");
    if (label) label.textContent = on ? t("Added to compare") : t("Compare");
    btn.title = on ? t("Remove from compare") : t("Add to compare");
  }
  const tray = qs("[data-compare-tray]");
  if (tray) {
    // Not on the compare page itself, nor on any postsecondary page (every page_kind there starts "ps-" or "post-secondary"):
    // colleges and universities have a compare of their own. The saved schools stay in the list.
    const noTray = /(^|\s)page-(compare(\s|$)|ps-|post-secondary)/.test(document.body.className);
    tray.hidden = list.length === 0 || noTray;
    document.body.classList.toggle("has-tray", !tray.hidden);
    // phones get the short form: the long one was cut to "3 of 6 schools to comp…"
    const narrow = matchMedia("(max-width: 480px)").matches;
    qs("[data-compare-label]", tray).textContent =
      list.length === 1 ? (narrow ? t("1 school · add another") : t("1 school: {name} · add another", { name: list[0].name })) : narrow ? t("{n} of 6 schools", { n: list.length }) : t("{n} of 6 schools to compare", { n: list.length });
    qs("[data-compare-link]", tray).href = u(`/compare/?ids=${list.map((x) => encodeURIComponent(x.id)).join(",")}`);
  }
}
document.addEventListener("click", (e) => {
  const btn = e.target.closest("[data-compare-toggle]");
  if (btn) {
    const was = btn.getAttribute("aria-pressed");
    toggleCompare(btn.dataset.compareToggle, btn.dataset.compareName || btn.dataset.compareToggle);
    if (btn.getAttribute("aria-pressed") === was) notSaved(btn);
  }
  if (e.target.closest("[data-compare-clear]")) setCompare([]);
});
window.addEventListener("storage", (e) => e.key === "osf-compare" && renderCompare());
document.addEventListener("osf:compare", renderCompare);
renderCompare();

// ---- shortlist (saved only in this browser) and recently viewed schools -----
function renderShortlist() {
  const list = getShortlist();
  for (const c of qsa("[data-shortlist-count]")) {
    c.textContent = String(list.length);
    c.hidden = list.length === 0;
  }
  for (const l of qsa("[data-shortlist-link]")) if (!l.hasAttribute("aria-current")) l.hidden = list.length === 0;
  for (const btn of qsa("[data-shortlist-toggle]")) {
    const on = list.some((x) => x.id === btn.dataset.shortlistToggle);
    btn.setAttribute("aria-pressed", String(on));
    const label = btn.querySelector("span:not(.visually-hidden)");
    if (label) label.textContent = on ? t("On your shortlist") : t("Add to shortlist");
    btn.title = on ? t("Remove from shortlist") : t("Add to shortlist");
  }
}
document.addEventListener("click", (e) => {
  const btn = e.target.closest("[data-shortlist-toggle]");
  if (!btn) return;
  const was = btn.getAttribute("aria-pressed");
  const full = was !== "true" && getShortlist().length >= MAX_SHORTLIST;
  toggleShortlist(btn.dataset.shortlistToggle, btn.dataset.shortlistName || btn.dataset.shortlistToggle);
  if (btn.getAttribute("aria-pressed") === was) notSaved(btn, full ? t("Your shortlist is full") : undefined);
});
window.addEventListener("storage", (e) => e.key === "osf-shortlist" && renderShortlist());
document.addEventListener("osf:shortlist", renderShortlist);
renderShortlist();
// "Compare" and "Add to shortlist" pressed before this script loaded: each counts, once
for (const b of qsa("button[data-early][data-compare-toggle], button[data-early][data-shortlist-toggle]")) earlyPress(b)?.click();
{
  const here = qs("[data-shortlist-toggle]");
  if (here && document.body.classList.contains("page-school")) recordViewed(here.dataset.shortlistToggle, here.dataset.shortlistName || here.dataset.shortlistToggle);
}

// ---- search boxes: load the search module only when a page has one -------
if (qs("[data-search]")) import("./search.js");

// ---- sideways-scrolling strips: fade the edge that has more to show -----
// Tables, the section nav and the letter bar scroll sideways on phones; without a cue people
// never find the columns or links past the edge. Tables with a sticky first column only fade right.
const seen = new WeakSet();
// measure every strip first and only then change them: turn about, each change made the browser lay out the whole page again
const fadeAll = (els) => els.map((el) => [el, el.scrollWidth - el.clientWidth, el.scrollLeft]).forEach(([el, max, left]) => el._fade?.(max, left));
const ro = "ResizeObserver" in window ? new ResizeObserver((es) => fadeAll(es.map((e) => e.target))) : null;
function fadeEdges(el) {
  if (seen.has(el)) return;
  seen.add(el);
  const keepLeft = !!el.querySelector(".sticky"), table = el.matches(".table-wrap") && !el.hasAttribute("tabindex");
  const name = table && (qs("caption", el) || qs("h2, h3", el.closest("section, .card, details") || el))?.textContent.trim();
  el._fade = (max, left) => {
    el.classList.toggle("fade-l", !keepLeft && max > 2 && left > 2);
    el.classList.toggle("fade-r", max > 2 && left < max - 2);
    if (!table) return; // a table that scrolls has to be reachable by keyboard; one that fits must not be a stop
    if (max > 2) { el.tabIndex = 0; if (name) { el.setAttribute("role", "region"); el.setAttribute("aria-label", name); } }
    else for (const a of ["tabindex", "role", "aria-label"]) el.removeAttribute(a);
  };
  el.addEventListener("scroll", () => fadeAll([el]), { passive: true });
  if (ro) ro.observe(el); // calls back once straight away, with the page already laid out
  else fadeAll([el]);
}
const scanStrips = () => qsa(".table-wrap, .subnav .wrap, .az").forEach(fadeEdges);
scanStrips();
const mainEl = qs("#main");
if (mainEl && "MutationObserver" in window) {
  let raf = 0;
  new MutationObserver(() => { cancelAnimationFrame(raf); raf = requestAnimationFrame(scanStrips); }).observe(mainEl, { childList: true, subtree: true });
}

// ---- sticky sub-navigation highlight -------------------------------------
const sub = qsa(".subnav a");
if (sub.length && "IntersectionObserver" in window) {
  const map = new Map(sub.map((a) => [a.getAttribute("href").slice(1), a]));
  const strip = qs(".subnav .wrap");
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  // A nested menu (college and university profiles): the strip shows only the current section's own headings.
  const groups = qsa(".subnav-sub");
  const nav = qs(".subnav");
  if (groups.length) nav.classList.add("is-nested");
  const mark = (a) => {
    sub.forEach((x) => x.classList.toggle("active", x === a));
    groups.forEach((g) => {
      const open = g.contains(a) || g.previousElementSibling === a;
      g.classList.toggle("open", open);
      g.previousElementSibling.classList.toggle("parent", open && g.contains(a));
    });
    if (groups.length) strip.dispatchEvent(new Event("scroll")); // the arrows and faded edges measure again
    // keep the current section visible in the strip on phones
    if (strip && strip.scrollWidth > strip.clientWidth) strip.scrollTo({ left: a.offsetLeft - (strip.clientWidth - a.offsetWidth) / 2, behavior: calm.matches ? "auto" : "smooth" });
  };
  // A tapped tab stays lit while the page scrolls to it. Short sections at the foot of a page never reach the
  // middle band below, so without this, tapping "School boards" on a city page lit "Nearby places" instead.
  // Once the visitor scrolls on their own, the section in the band takes over again.
  let held = null;
  let release = 0;
  let current = null; // the tab of the section last seen entering the band, held or not
  const hold = () => { clearTimeout(release); release = setTimeout(() => (held = null), 150); };
  sub.forEach((a) => a.addEventListener("click", () => { held = a; mark(a); hold(); }));
  addEventListener("scroll", () => {
    if (held) hold();
    else if (current && !current.classList.contains("active")) mark(current);
  }, { passive: true });
  // A heading's part sits inside its section, so both can be in the band: the one that starts lowest is the
  // closest match, and the section takes over again when its part leaves.
  const inBand = new Set();
  const io = new IntersectionObserver(
    (entries) => {
      entries.forEach((en) => inBand[en.isIntersecting ? "add" : "delete"](en.target));
      let best = null;
      let top = -Infinity;
      for (const id of map.keys()) {
        const el = document.getElementById(id);
        if (!inBand.has(el)) continue;
        const y = el.getBoundingClientRect().top;
        if (y > top + 1) { best = el; top = y; }
      }
      if (!best) return;
      const a = map.get(best.id);
      if (a === current && a.classList.contains("active")) return;
      current = a;
      if (!held) mark(a);
    },
    { rootMargin: "-40% 0px -55% 0px" },
  );
  map.forEach((_, id) => {
    const target = document.getElementById(id);
    if (target) io.observe(target);
  });
}


// ---- print: show every "Show the numbers" table, then put them back --------
// Phones fold the year tables; a printed page should carry the numbers whatever the screen was.
let printOpened = [];
window.addEventListener("beforeprint", () => {
  printOpened = qsa("details.data-table:not([open])");
  printOpened.forEach((d) => (d.open = true));
});
window.addEventListener("afterprint", () => {
  printOpened.forEach((d) => (d.open = false));
  printOpened = [];
});

// ---- copy buttons: <button data-copy="#id"> copies that element's text ----------
document.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-copy]");
  if (!b) return;
  const src = document.querySelector(b.dataset.copy);
  const label = b.querySelector("span");
  if (!src) return;
  const says = (b.dataset.says ||= label?.textContent || "");
  try {
    await navigator.clipboard.writeText(src.textContent.trim());
    if (label) label.textContent = t("Copied");
  } catch {
    // no clipboard permission: select the text so the visitor can copy it themselves
    const r = document.createRange();
    r.selectNodeContents(src);
    getSelection().removeAllRanges();
    getSelection().addRange(r);
    if (label) label.textContent = t("Selected: press copy");
  }
  setTimeout(() => label && (label.textContent = says), 2500);
});

// ---- section tabs: arrow buttons when the strip still runs past an edge ------------------
// Wide screens wrap the tabs (CSS); narrower ones scroll sideways. Without a cue, desktop visitors never
// found the tabs past the edge ("Questions" and "Sources" were hidden at 1,920 px), so show arrows.
const CHEVRON = (d) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`;
qsa(".subnav").forEach((nav) => {
  const strip = qs(".wrap", nav);
  if (!strip) return;
  const mk = (cls, label, d, dir) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = `subnav-arrow ${cls}`;
    b.setAttribute("aria-label", label);
    b.tabIndex = -1; // keyboard users already move through the tabs with Tab
    b.innerHTML = CHEVRON(d);
    b.addEventListener("click", () => strip.scrollBy({ left: dir * strip.clientWidth * 0.7, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }));
    nav.append(b);
  };
  mk("prev", t("Earlier sections"), "M15 18l-6-6 6-6", -1);
  mk("next", t("More sections"), "M9 18l6-6-6-6", 1);
  const update = () => {
    const max = strip.scrollWidth - strip.clientWidth;
    nav.classList.toggle("is-overflowing", max > 2);
    nav.classList.toggle("can-prev", strip.scrollLeft > 2);
    nav.classList.toggle("can-next", strip.scrollLeft < max - 2);
  };
  strip.addEventListener("scroll", update, { passive: true });
  if ("ResizeObserver" in window) new ResizeObserver(update).observe(strip);
  update();
});

// ---- the section tabs' height: where a link lands (scroll-padding) and what sticks below the tabs (A to Z strip) ----
// Wide screens can wrap the tabs onto two lines, and very wide ones move them into the left margin (0 then).
const tabs = qs(".subnav:not([hidden])");
if (tabs) {
  const setH = () => document.documentElement.style.setProperty("--subnav-h", getComputedStyle(tabs).position === "sticky" ? `${tabs.offsetHeight}px` : "0px");
  if ("ResizeObserver" in window) new ResizeObserver(setH).observe(tabs);
  addEventListener("resize", setH, { passive: true });
  setH();
  // The browser jumps to a #section in the address before this runs, with the CSS guess of one line of tabs.
  // When French labels made two, jump again so the section isn't left under them.
  if (location.hash.length > 1 && getComputedStyle(tabs).position === "sticky" && tabs.offsetHeight > 60) {
    let el = null;
    try { el = document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch { /* not an id */ }
    if (el) requestAnimationFrame(() => el.scrollIntoView({ behavior: "instant" }));
  }
}

// ---- closed boxes open themselves when a link points inside them ------------------------
// The Sources list sits in a closed <details>; tables and notes link to its rows (#src-<id>). When the address
// (on load, on a hash change, or a click on a link to the hash already in the address) targets something
// inside a closed box, open every box around it and bring it into view.
function revealHash(hash = location.hash) {
  if (!hash || hash.length < 2) return;
  let el;
  try { el = document.getElementById(decodeURIComponent(hash.slice(1))); } catch { return; }
  if (!el) return;
  let d = el.parentElement?.closest("details:not([open])");
  if (!d && !(el.tagName === "DETAILS" && !el.open)) return;
  if (el.tagName === "DETAILS") el.open = true;
  for (; d; d = d.parentElement?.closest("details:not([open])")) d.open = true;
  requestAnimationFrame(() => el.scrollIntoView({ block: el.getBoundingClientRect().height > innerHeight / 2 ? "start" : "center" }));
}
revealHash();
window.addEventListener("hashchange", () => revealHash());
document.addEventListener("click", (e) => {
  const a = e.target.closest('a[href^="#"]');
  if (a && a.getAttribute("href") === location.hash) revealHash(location.hash);
});
// every link to a source row says which file it is when hovered (the chip itself just says "source")
qsa('a[href^="#src-"]:not([title])').forEach((a) => a.setAttribute("title", a.getAttribute("href").slice(5)));

// ---- phones: long postsecondary pages start folded ----
if (matchMedia("(max-width: 640px)").matches && qs("[data-fold], [data-phone-limit], [data-phone-closed]")) import("./phone-fold.js");

document.documentElement.dataset.ready = "app"; // menus, saved lists and scrolling tables work from here on (tests wait for it)
