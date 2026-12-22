// The post-secondary shortlist lives in this browser's local storage.
import { dataUrl, LANG, qs, qsa, t, u } from "./lib.js";

import { statusLine } from "./ps-programs.js";
import { STORAGE_KEY, VERSION, readSaved } from "./ps-storage.js";

const list = qs("[data-ps-list]");
const message = qs("[data-ps-message]");
const clear = qs("[data-ps-clear]");
const print = qs("[data-ps-print]");
// The university search draws its buttons as you type, so look them up each time.
const saveButtons = () => qsa("[data-ps-save]").filter((button) => (
  ["approval", "institution", "field", "intake", "degree"].includes(button.dataset.kind) && button.dataset.id && button.dataset.label
));
let saved = [];
let storageWarning = "";
let blocked = false; // the browser refuses local storage, so nothing can be saved
let index = null;
let indexFailed = false;

function refreshSaved() {
  try {
    saved = readSaved();
    storageWarning = "";
    blocked = false;
  } catch {
    blocked = true;
    storageWarning = t("The shortlist is unavailable in this browser.");
  }
}

function writeSaved(update) {
  try {
    const items = update(readSaved());
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ version: VERSION, items }));
    saved = items;
    storageWarning = "";
    return true;
  } catch {
    storageWarning = t("This browser could not update your shortlist.");
    return false;
  }
}

function saveKey(button) {
  return button.dataset.kind + ":" + button.dataset.id;
}

function localLink(path) {
  if (typeof path !== "string" || !/^\/(?!\/)/.test(path) || /[\\\u0000-\u001f]/.test(path)) return null;
  return u(path);
}

function sourceLink(source) {
  if (typeof source !== "string") return null;
  try {
    const url = new URL(source);
    if (["https:", "http:"].includes(url.protocol) && !url.username && !url.password) return url.href;
  } catch {
    // An invalid source URL leaves the item text usable.
  }
  return null;
}

const longDate = (day) => new Intl.DateTimeFormat(LANG === "fr" ? "fr-CA" : "en-CA", { dateStyle: "long", timeZone: "UTC" }).format(new Date(day + "T00:00:00Z"));

/** What to say about a saved university program, from its key "degree:<university>/<name>" or "…/<name>~<which one>". */
function programNote(item, entry) {
  const [, university, name] = /^degree:([^/]+)\/([^~]+)/.exec(item.key) || [];
  const owner = university && index && Object.hasOwn(index, "degree-list:" + university) ? index["degree-list:" + university] : null;
  if (!owner) return null;
  const date = owner.checked && longDate(owner.checked);
  if (entry) return { text: t("Listed by the university when checked on {date}.", { date }) };
  const gone = { gone: true, href: sourceLink(owner.source) };
  if (!date) return { text: t("This site now shows only a link to this university’s programs."), ...gone };
  // Its name is still there, but two programs now share it or used to: the visitor has to say which one.
  const base = "degree:" + university + "/" + name;
  if (Object.keys(index).some((key) => key === base || key.startsWith(base + "~"))) {
    return { text: t("The university’s list changed. More than one program has had this name, so check which one you saved."), ...gone };
  }
  return { text: t("No longer listed by the university under this name when checked on {date}.", { date }), ...gone };
}

function renderItem(item) {
  const entry = index && Object.hasOwn(index, item.key) ? index[item.key] : null;
  const name = entry?.[LANG] || entry?.en || item.label;
  const expired = entry?.term && entry.term <= new Intl.DateTimeFormat("sv-SE", { timeZone: "America/Toronto" }).format(new Date()).slice(0, 7);
  const path = expired ? null : localLink(entry?.path);
  const source = sourceLink(entry?.source);
  const li = document.createElement("li");
  const description = document.createElement("div");
  const title = document.createElement(path ? "a" : "span");
  title.textContent = name;
  if (path) title.href = path;
  description.append(title);

  const program = programNote(item, entry);
  if (!program?.gone && (entry?.retired || (index && !path))) {
    const status = document.createElement("span");
    status.className = "small muted";
    status.textContent = " · " + (entry?.retired ? t("Retired listing") : t("Listing unavailable"));
    description.append(status);
  }
  const intake = !entry?.retired && entry?.statuses ? statusLine(entry.statuses, entry.checked) : "";
  if (source) {
    const official = document.createElement("a");
    official.className = "small";
    official.href = source;
    official.textContent = t("Official source");
    official.setAttribute("aria-label", t("Official source for {name}", { name }));
    description.append(" · ", official);
  }

  const remove = document.createElement("button");
  remove.type = "button";
  remove.className = "btn btn-sm";
  remove.dataset.psRemove = item.key;
  remove.textContent = t("Remove");
  remove.setAttribute("aria-label", t("Remove {name} from your shortlist", { name }));
  remove.addEventListener("click", () => {
    const position = saved.findIndex((savedItem) => savedItem.key === item.key);
    if (!writeSaved((items) => items.filter((savedItem) => savedItem.key !== item.key))) {
      announce();
      return;
    }
    render(t("Removed {name} from your shortlist.", { name }));
    const remaining = qsa("[data-ps-remove]", list);
    (remaining[Math.min(position, remaining.length - 1)] || message)?.focus();
  });
  li.className = "row-wrap";
  li.dataset.choice = item.key;
  li.dataset.choiceLabel = name;
  if (path && entry?.sector && !entry.retired) {
    li.dataset.choiceSector = entry.sector;
    li.dataset.choiceSchool = entry.institution || "";
    if (entry.term) {
      li.dataset.term = entry.term;
      li.dataset.groups = entry.groups.join(" ");
    }
    const owner = index["institution:" + entry.institution];
    const admissions = sourceLink(owner?.admissions);
    if (admissions) {
      const link = document.createElement("a");
      link.href = admissions;
      link.className = "small";
      link.textContent = t("Admissions");
      description.append(" · ", link);
    }
  }
  if (intake || program) {
    const line = document.createElement("span");
    line.className = "small ps-choice-status";
    line.textContent = intake || program.text;
    if (program?.href) {
      const link = document.createElement("a");
      link.href = program.href;
      link.textContent = t("University’s list");
      line.append(" ", link);
    }
    description.append(line);
  }
  description.className = "main";
  li.append(description, remove);
  return li;
}

function announce(feedback = "") {
  if (!message) return;
  const notices = [storageWarning, feedback];
  if (list && !saved.length && !storageWarning) notices.push(t("Your post-secondary shortlist is empty."));
  if (list && saved.length && indexFailed) notices.push(t("Listing details could not be loaded. Your saved items are still here."));
  message.textContent = notices.filter(Boolean).join(" ");
}

function markButtons() {
  const keys = new Set(saved.map((item) => item.key));
  const buttons = saveButtons();
  for (const button of buttons) {
    const selected = keys.has(saveKey(button));
    const text = selected ? t("Saved to shortlist") : t("Save to shortlist");
    button.setAttribute("aria-pressed", String(selected));
    if (button.classList.contains("icon-btn")) button.title = text;
    else (qs("[data-ps-save-label]", button) || button).textContent = text;
    // a heart far down the search can't show the warning at the top of the page
    button.hidden = blocked && button.classList.contains("icon-btn");
  }
  for (const hint of qsa("[data-ps-save-hint]")) hint.hidden = blocked || !buttons.length;
}

function render(feedback = "") {
  markButtons();
  if (list) {
    const focusedKey = document.activeElement?.dataset.psRemove;
    list.replaceChildren(...saved.map(renderItem));
    if (focusedKey) qsa("[data-ps-remove]", list).find((button) => button.dataset.psRemove === focusedKey)?.focus();
  }
  if (clear) {
    clear.hidden = !saved.length;
    clear.disabled = !saved.length;
  }
  if (print) {
    print.hidden = !saved.length;
    print.disabled = !saved.length;
  }
  announce(feedback);
  list?.dispatchEvent(new Event("choices-updated"));
}

if (message) {
  if (!message.hasAttribute("role")) message.setAttribute("role", "status");
  if (!message.hasAttribute("tabindex")) message.tabIndex = -1;
}

document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-ps-save]");
  if (!button || !saveButtons().includes(button)) return;
  const key = saveKey(button);
  const label = button.dataset.label;
  let removed;
  if (writeSaved((items) => {
    removed = items.some((item) => item.key === key);
    return removed ? items.filter((item) => item.key !== key) : [...items, { key, label }];
  })) {
    render(removed ? t("Removed {name} from your shortlist.", { name: label }) : t("Saved {name} to your shortlist.", { name: label }));
  } else {
    announce();
  }
});
document.addEventListener("ps-save-buttons", markButtons);

clear?.addEventListener("click", () => {
  if (writeSaved(() => [])) {
    render(t("Shortlist cleared."));
    message?.focus();
  } else {
    announce();
  }
});
print?.addEventListener("click", () => window.print());

if (list || message || saveButtons().length) {
  const sync = () => {
    refreshSaved();
    render();
  };
  addEventListener("storage", (event) => {
    if (event.key === STORAGE_KEY || event.key === null) sync();
  });
  addEventListener("pageshow", (event) => { if (event.persisted) sync(); });
  sync();
}

if (list) {
  fetch(dataUrl("/data/ps-saved.json"))
    .then((response) => {
      if (!response.ok) throw new Error("Shortlist index " + response.status);
      return response.json();
    })
    .then((data) => {
      if (!data || typeof data !== "object" || Array.isArray(data)) throw new Error("Invalid shortlist index");
      index = data;
      render();
    })
    .catch(() => {
      indexFailed = true;
      announce();
    });
}
