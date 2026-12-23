import { dataUrl, esc, LANG, norm, qs, qsa, settled, t } from "./lib.js";
import { readSaved, STORAGE_KEY } from "./ps-storage.js";
import { comparison } from "./ps-comparison-table.js";

const data = JSON.parse(qs("#cmp-data").content.textContent);
const form = qs("#cmp-kind");
const search = qs("#cmp-search");
const saved = qs("#cmp-saved");
const matches = qs("#cmp-matches");
const browse = qs("#cmp-browse");
const results = qs("#cmp-results");
const status = qs("#cmp-status");
const copy = qs("#cmp-copy");
const selected = { institutions: [], approvals: [] };
const limit = 3;
const pageSize = 6;
let shown = pageSize;
let savedKeys = new Set();
let loading = false;
let failed = false;
let request = 0;

function catalogue(items) {
  return new Map(items.map(item => [item.id, { ...item,
    tokens: norm([...item.aliases, item.title, ...(item.cities || [])].join(" ")),
  }]));
}
const lists = { institutions: catalogue(data.schools) };

// Fetch the existing approval index only when explicitly requested.
async function loadPrograms() {
  const response = await fetch(dataUrl("/data/college-programs-index.json"));
  if (!response.ok) throw Error("Approval index unavailable");
  const { rows, colleges, creds, cips } = await response.json();
  const lang = LANG === "fr" ? 1 : 0;
  return catalogue(rows.map(([ci, cr, title, field, id, aps, ministry]) => {
    const college = lists.institutions.get(colleges[ci].id);
    if (!college || !/^approval-\d+$/.test(id)) throw Error("Unknown approval");
    return {
      id, title, college, aps, ministry, cip: cips[field][2], field: cips[field][lang], credential: creds[cr][lang],
      aliases: [...college.aliases, college.title, aps, ministry, ...cips[field], ...creds[cr]],
      path: "/colleges-universities/programs/" + id + "/",
    };
  }));
}

function readShortlist() {
  try {
    savedKeys = new Set(readSaved().map(entry => entry.key));
    saved.disabled = false;
  } catch {
    saved.checked = false;
    saved.disabled = true;
    savedKeys.clear();
  }
  qs("#cmp-storage").hidden = !saved.disabled;
}

function renderMatches() {
  if (failed) return;
  matches.replaceChildren();
  const mode = form.value;
  const choices = selected[mode];
  if (loading || choices.length === limit || !browse.hidden) return;
  const words = norm(search.value).split(" ").filter(Boolean);
  const items = [...lists[mode].values()].filter(item =>
    !choices.includes(item) && (!saved.checked || savedKeys.has(mode.slice(0, -1) + ":" + item.id))
    && words.every(word => item.tokens.includes(word)));
  if (!items.length) {
    matches.textContent = saved.checked ? t("No matching saved choices. Turn off Shortlist only to search all options.")
      : t("No matches. Try another name or code.");
    return;
  }
  matches.innerHTML = items.slice(0, shown).map(item => {
    const subtitle = item.college ? `${item.college.title} · ${item.credential} · APS ${item.aps}`
      : [item.sector === "college" ? t("College") : t("University"), item.main].filter(Boolean).join(" · ");
    return `<button type="button" data-add="${esc(item.id)}"><span>${esc(item.title)}
      <small>${esc(subtitle)}</small></span><span class="cmp-plus" aria-hidden="true">+</span>
      <span class="visually-hidden">${esc(t("Add to comparison"))}</span></button>`;
  }).join("") + (items.length > shown ? `<button class="btn" type="button" id="cmp-more">${esc(t("Show more"))}</button>` : "");
}

// Build from the validated selection only, never from arbitrary query fields or local labels.
function syncLinks() {
  const mode = form.value;
  const ids = selected[mode].map(item => item.id).join(",");
  const suffix = (ids || mode === "approvals") ? "?" + mode + "=" + ids : "";
  history.replaceState(null, "", location.pathname + suffix);
  for (const a of qsa("a[hreflang]")) a.search = suffix;
}

function render(message = "") {
  const entries = selected[form.value];
  const full = entries.length === limit;
  qs("#cmp-app").classList.toggle("cmp-full", full);
  browse.hidden = entries.length !== 2;
  search.disabled = loading || failed || full;
  qs("#cmp-tally").textContent = t("{n} of 3 selected", { n: entries.length });
  qs("#cmp-clear").disabled = !entries.length;
  qs("#cmp-print").disabled = qs("#cmp-share").disabled = entries.length < 2;
  copy.hidden = true;
  const first = entries[0];
  const name = first?.college ? `${first.title} · ${first.college.title} · APS ${first.aps}` : first?.title;
  status.textContent = message || (full ? t("Remove an option to choose another.")
    : entries.length === 1 ? `${name} — ${t("Add one more option to compare.")}` : "");
  results.innerHTML = comparison(entries, form.value === "approvals", data);
  qs("#cmp-approval-note").hidden = form.value !== "approvals";
  if (!loading) { syncLinks(); settled(); }
  shown = pageSize;
  search.value = "";
  renderMatches();
}

async function activate(ids = null, warning = "") {
  const serial = ++request;
  const mode = form.value;
  qs("#cmp-search-label").textContent = mode === "approvals" ? t("Program, college or code") : t("Institution or campus city");
  failed = loading = false;
  if (!lists[mode]) {
    loading = true;
    render(t("Loading programs…"));
    try {
      const programs = await loadPrograms();
      if (request !== serial) return;
      lists[mode] = programs;
    } catch {
      if (request !== serial) return;
      failed = true;
      loading = false;
      render(t("The program list didn’t load. Try again in a moment."));
      matches.innerHTML = `<button class="btn" type="button" id="cmp-retry">${esc(t("Try again"))}</button>`;
      qs("#cmp-retry").onclick = () => activate(ids, warning);
      return;
    }
    loading = false;
  }
  if (ids) {
    const valid = [...new Set(ids)].map(id => lists[mode].get(id)).filter(Boolean).slice(0, limit);
    selected[mode] = valid;
    if (valid.length !== ids.length) warning = t("Unavailable, repeated or extra choices were left out.");
  }
  render(warning);
}

function showOptions() {
  browse.hidden = true;
  shown = pageSize;
  renderMatches();
}

// Put the label below the sticky header so short screens still show the next choice.
function focusPicker() {
  search.focus({ preventScroll: true });
  search.closest("label").scrollIntoView({ block: "start", behavior: "instant" });
}

function renderSelection() {
  render();
  if (selected[form.value].length < 2) {
    focusPicker();
    return;
  }
  results.focus({ preventScroll: true });
  qs(".cmp-toolbar").scrollIntoView({ block: "start", behavior: "instant" });
}

browse.onclick = () => { showOptions(); focusPicker(); };
search.addEventListener("input", showOptions);
saved.addEventListener("change", showOptions);
window.addEventListener("storage", event => {
  if (event.key === STORAGE_KEY || event.key === null) { readShortlist(); renderMatches(); }
});
form.addEventListener("change", () => activate());
matches.addEventListener("click", event => {
  if (event.target.closest("#cmp-more")) {
    const next = shown;
    shown += pageSize;
    renderMatches();
    qsa("[data-add]", matches)[next]?.focus();
    return;
  }
  const id = event.target.closest("[data-add]")?.dataset.add;
  const item = lists[form.value]?.get(id);
  const entries = selected[form.value];
  if (!item || entries.includes(item) || entries.length >= limit) return;
  entries.push(item);
  renderSelection();
});
results.addEventListener("click", event => {
  const button = event.target.closest("[data-remove]");
  if (!button) return;
  selected[form.value] = selected[form.value].filter(item => item.id !== button.dataset.remove);
  renderSelection();
});
qs("#cmp-clear").onclick = () => {
  selected[form.value] = [];
  renderSelection();
};
qs("#cmp-print").onclick = () => window.print();
qs("#cmp-share").onclick = async () => {
  syncLinks();
  const url = location.href;
  try {
    await navigator.clipboard.writeText(url);
    status.textContent = t("Comparison link copied.");
  } catch {
    if (url !== location.href) return;
    copy.hidden = false;
    const field = qs("input", copy);
    field.value = url;
    field.focus();
    field.select();
  }
};

const params = new URLSearchParams(location.search);
const keys = [...params.keys()].filter(key => Object.hasOwn(selected, key));
form.value = keys.length === 1 ? keys[0] : "institutions";
readShortlist();
qs("#cmp-app").hidden = false;
activate((params.get(form.value) && keys.length === 1) ? params.get(form.value).split(",") : [],
  keys.length > 1 ? t("Use one list of institutions or one list of approvals.") : "");
