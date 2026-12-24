// The SHSM guide (/guides/shsm/) and its sector pages. Every school is in the HTML, by board; this script only filters,
// and puts the nearest first when asked. ?board=<board number> picks a board on either page. A typed address is placed on
// this site (address-search.js), and neither it nor the browser's location is stored, sent or put in the page's address.
// The only orders are A to Z and nearest: the years a program has run are shown, never sorted or filtered by.
import { asTyped, qs, qsa, t, num, norm, km, fmtKm, debounce, esc } from "./lib.js";
import { lazyMap, readMapData, addSchoolLayer, setSchoolFilter, pointsFC, boundsOf } from "./maps.js";
import { position, inOntario } from "./near.js";
import { placeAddress, placePostal } from "./address-search.js";
import { respell } from "./spelling.js";

const schools = (n) => (n === 1 ? t("1 school") : t("{n} schools", { n: num(n) }));

/** The board select, in step with ?board=. Returns the note to show when the address names a board that isn't on the page. */
function boardFromAddress(select) {
  const want = (new URLSearchParams(location.search).get("board") || "").trim();
  const opt = [...select.options].find((o) => o.value && o.value.toLowerCase() === want.toLowerCase());
  select.value = opt ? opt.value : "";
  return want && !opt;
}

function boardToAddress(board) {
  const p = new URLSearchParams(location.search);
  if (board) p.set("board", board);
  else p.delete("board");
  history.replaceState(null, "", `${location.pathname}${p.toString() ? `?${p}` : ""}${location.hash}`);
}

function hub(root) {
  const input = qs("[data-shsm-q]", root);
  const select = qs("[data-shsm-board]", root);
  const reset = qs("[data-shsm-reset]", root);
  const status = qs("[data-shsm-count]", root);
  const cards = qsa("[data-sector]", root).map((el) => ({
    el,
    key: norm(el.dataset.sector),
    words: el.dataset.words.split(" "), // everyday words: "cooking"
    href: el.getAttribute("href"),
    n: qs("[data-n]", el),
    all: qs("[data-n]", el).textContent,
    b: qs("[data-b]", el),
    boards: new Map(el.dataset.boards.split("|").map((x) => [x.slice(0, x.lastIndexOf(":")), Number(x.slice(x.lastIndexOf(":") + 1))])),
  }));
  let unknown = boardFromAddress(select);

  const apply = () => {
    const typed = norm(input.value).split(" ").filter(Boolean);
    // the start of a word, not letters inside one: "IT" isn't hospITality. "d'agriculture" without its article too
    const says = (c, w) => ` ${c.key}`.includes(` ${w}`) || c.words.some((x) => x.startsWith(w)) || (/^[dl][aeiouh]\w{4}/.test(w) && says(c, w.slice(1)));
    const all = (words) => cards.filter((c) => words.every((w) => says(c, w)));
    const about = (words) => [all(words), all([words.join("")])].find((x) => x.length) || []; // "health care" is "healthcare"
    const again = about(typed).length ? null : respell(typed, cards.map((c) => [c.key, ...c.words].join(" ")));
    const words = again && about(again).length ? again : typed;
    const found = about(words);
    // when no sector is about every word, those about one of them: "culinary arts"
    const hits = new Set(found.length ? found : cards.filter((c) => words.some((w) => w.length > 3 && says(c, w))));
    const board = select.value;
    let shown = 0;
    for (const c of cards) {
      const on = hits.has(c) && (!board || c.boards.has(board));
      c.el.hidden = !on;
      if (on) shown++;
      c.n.textContent = board && on ? schools(c.boards.get(board)) : c.all;
      c.b.hidden = !!board;
      c.el.setAttribute("href", board ? `${c.href}?board=${encodeURIComponent(board)}` : c.href);
    }
    const name = select.selectedOptions[0].textContent;
    const active = words.length > 0 || !!board;
    reset.hidden = !active;
    const count = !shown ? t("No sector matches that.") : words !== typed ? t("Nothing matches “{q}”. Showing results for “{fixed}”.", { q: input.value.trim(), fixed: asTyped(input.value, words.join(" ")) }) : t("Showing {n} of {total} sectors", { n: shown, total: cards.length });
    status.textContent = unknown ? t("That school board has no SHSM on the list. Showing every sector.") : !active ? "" : board && shown ? `${count} · ${name}` : count;
  };
  input.addEventListener("input", debounce(apply, 80));
  select.addEventListener("change", () => {
    unknown = false;
    boardToAddress(select.value);
    apply();
  });
  reset.addEventListener("click", () => {
    input.value = "";
    select.value = "";
    unknown = false;
    boardToAddress("");
    apply();
    input.focus();
  });
  qs("[data-shsm-controls]", root).hidden = false;
  apply();
}

function sector(root) {
  const points = new Map((readMapData()?.schools || []).map((s) => [s.id, s]));
  const select = qs("[data-shsm-board]", root);
  const input = qs("[data-near-input]", root);
  const note = qs("[data-shsm-note]", root);
  const choices = qs("[data-shsm-choices]", root);
  const flat = qs("[data-shsm-flat]", root);
  const reset = qs("[data-shsm-reset]", root);
  const langBtns = qsa("[data-shsm-lang] button", root);
  const sortBtns = qsa("[data-sort]", root);
  const groups = qsa("[data-board]", root).map((el) => ({ el, board: el.dataset.board, name: qs("[data-board-name]", el).textContent, n: qs("[data-board-n]", el) }));
  const rows = groups.flatMap((g) => qsa("[data-school]", g.el).map((li) => ({ li, g, ul: li.parentElement, lang: li.dataset.lang, pt: points.get(li.dataset.school) })));
  let at = null; // [lon, lat], in this tab only
  let near = false;
  let lang = "";
  let map = null;
  let asked = 0; // the latest place asked for: a slower, older answer is dropped

  const press = (btns, attr, v) => {
    for (const b of btns) {
      b.classList.toggle("on", b.dataset[attr] === v);
      b.setAttribute("aria-pressed", String(b.dataset[attr] === v));
    }
  };

  function drawMap(fit = true) {
    if (!map) return;
    const on = rows.filter((r) => !r.li.hidden && r.pt);
    // a school with no agreed pin is measured to but never drawn (pointsFC leaves it out)
    setSchoolFilter(map, "schools", ["in", ["get", "id"], ["literal", on.map((r) => r.pt.id)]]);
    if (!fit || !on.length) return;
    // nearest first: the visitor's place and the closest few, not the whole province
    const seen = near ? [at, ...[...on].sort((a, b) => a.d - b.d).slice(0, 8).map((r) => [r.pt.x, r.pt.y])] : on.map((r) => [r.pt.x, r.pt.y]);
    map.fitBounds(boundsOf(seen), { padding: { top: 36, right: 48, bottom: 76, left: 36 }, maxZoom: 13, duration: 0 });
  }

  function apply() {
    const board = select.value;
    for (const r of rows) {
      r.li.hidden = !((!board || r.g.board === board) && (!lang || r.lang === lang));
      r.d = near && r.pt ? km(at, [r.pt.x, r.pt.y]) : Infinity;
      for (const el of qsa(".shsm-bn, .side", r.li)) el.remove();
      if (!near) r.ul.append(r.li);
    }
    if (near) {
      for (const r of [...rows].sort((a, b) => (a.d === b.d ? 0 : a.d - b.d))) {
        const bn = document.createElement("span");
        bn.className = "shsm-bn";
        bn.textContent = `${r.g.name} · `;
        qs(".s", r.li).prepend(bn);
        if (r.pt) {
          const d = document.createElement("span");
          d.className = "side";
          d.title = r.pt.pk === "c" ? t("Approximate: measured to a point inside the school’s community or postal area until its map pin is checked") : t("Straight-line distance");
          d.textContent = `${r.pt.pk === "c" ? "≈ " : ""}${fmtKm(r.d)}`;
          qs(".main", r.li).after(d);
        }
        flat.append(r.li);
      }
    }
    flat.hidden = !near;
    for (const g of groups) {
      const n = rows.filter((r) => r.g === g && !r.li.hidden).length;
      g.n.textContent = num(n);
      g.el.hidden = near || !n;
    }
    const on = rows.filter((r) => !r.li.hidden);
    const lost = near ? on.filter((r) => !r.pt).length : 0;
    qs("[data-shsm-count]", root).textContent = [
      on.length ? t("Showing {n} of {total} schools", { n: num(on.length), total: num(rows.length) }) : t("No school matches both filters."),
      lost === 1 ? t("1 has no map location and comes last.") : lost ? t("{n} have no map location and come last.", { n: num(lost) }) : "",
    ].filter(Boolean).join(" · ");
    press(langBtns, "value", lang);
    press(sortBtns, "sort", near ? "near" : "az");
    reset.hidden = !(near || board || lang);
    drawMap();
  }

  let said = ""; // the last note from this page: near.js writes its own there too, even when a location arrives too late
  const say = (text) => { note.textContent = said = text; };
  let from = ""; // the note that goes with the point, for when the list is put back in this order
  function sortFrom(point, message) {
    at = point;
    near = true;
    choices.replaceChildren();
    say(from = message);
    apply();
  }

  async function sortFromText(text) {
    const q = text.trim();
    const me = ++asked;
    choices.replaceChildren();
    if (!q) {
      say(t("Type a postal code or street address, or use your location."));
      input.focus();
      return;
    }
    say(t("Looking that up…"));
    const code = q.toUpperCase().replace(/[\s-]+/g, "");
    const postal = /^[A-Z]\d[A-Z]\d[A-Z]\d$/.test(code);
    const r = postal ? await placePostal(code) : await placeAddress(q);
    if (me !== asked) return;
    const line = (place) => t("Nearest first from {place}, in a straight line.", { place });
    if (postal && r) {
      const place = `${code.slice(0, 3)} ${code.slice(3)}`;
      return sortFrom([r.lon, r.lat], r.rural ? `${line(place)} ${t("A rural postal code covers a wide area, so distances are approximate.")}` : line(place));
    }
    if (!postal && ["exact", "between", "approx"].includes(r.status)) {
      return sortFrom([r.lon, r.lat], r.status === "approx" ? `${line(r.label)} ${t("That house number is placed only roughly.")}` : line(r.label));
    }
    if (!postal && r.status === "choices") {
      say(t("More than one street matches. Choose yours:"));
      choices.innerHTML = `<ul class="chips">${r.choices.slice(0, 8).map((c) => `<li><button class="chip" type="button">${esc(c.label)}</button></li>`).join("")}</ul>`;
      for (const b of qsa("button", choices)) {
        b.addEventListener("click", () => {
          input.value = b.textContent;
          sortFromText(b.textContent);
        });
      }
      return;
    }
    // the order on screen stays as it was: say only what went wrong
    say(!postal && r.status === "unavailable" ? t("Address search isn’t available right now. Try your location.") : t("We couldn’t place that. Try a full postal code, or a street address with the town."));
  }

  qs("[data-shsm-near]", root).addEventListener("submit", (e) => {
    e.preventDefault();
    sortFromText(input.value);
  });
  qs("[data-shsm-locate]", root).addEventListener("click", async () => {
    const me = ++asked;
    choices.replaceChildren();
    try {
      const here = await position(note);
      if (me !== asked) return say(said);
      input.value = "";
      const line = t("Nearest first from your location, in a straight line.");
      sortFrom(here, inOntario(here) ? line : `${t("You seem to be outside Ontario, so these are the closest Ontario schools.")} ${line}`);
    } catch {
      if (me !== asked) say(said); // otherwise near.js has said why
    }
  });
  for (const b of sortBtns) {
    b.addEventListener("click", () => {
      if (b.dataset.sort === "near") {
        if (!at || input.value.trim()) sortFromText(input.value);
        else sortFrom(at, from);
        return;
      }
      asked++;
      near = false;
      say("");
      choices.replaceChildren();
      apply();
    });
  }
  for (const b of langBtns) {
    b.addEventListener("click", () => {
      lang = b.dataset.value;
      apply();
    });
  }
  select.addEventListener("change", () => {
    boardToAddress(select.value);
    if (!near) say("");
    apply();
  });
  reset.addEventListener("click", () => {
    asked++;
    near = false;
    at = null;
    lang = "";
    select.value = "";
    input.value = "";
    say("");
    choices.replaceChildren();
    boardToAddress("");
    apply();
    qs("#schools", root).focus({ preventScroll: true }); // the button has just hidden itself
  });

  if (boardFromAddress(select)) say(t("That school board has no school listed in this sector. Showing every board."));
  qs("[data-shsm-controls]", root).hidden = false;
  qs("[data-shsm-bar]", root).hidden = false;
  apply();
  lazyMap(qs('[data-map="shsm"]', root), { map: { center: [-80.5, 45.5], zoom: 4.5 } }, (m, gl, { restyle } = {}) => {
    map = m;
    addSchoolLayer(m, gl, "schools", pointsFC([...points.values()]), { radius: 5 });
    drawMap(!restyle);
  });
}

const hubRoot = qs("[data-shsm-hub]");
const sectorRoot = qs("[data-shsm-sector]");
if (hubRoot) hub(hubRoot);
if (sectorRoot) sector(sectorRoot);
