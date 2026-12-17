// The post-secondary shortlist lives in this browser's local storage.
import { dataUrl, LANG, qs, qsa, t, u } from "./lib.js";

const STORAGE_KEY = "osf-ps-saved-v1";
const VERSION = 1;
const KEY_PATTERN = /^(approval|institution|field|intake):.+$/;
const list = qs("[data-ps-list]");
const message = qs("[data-ps-message]");
const clear = qs("[data-ps-clear]");
const print = qs("[data-ps-print]");
const buttons = qsa("[data-ps-save]").filter((button) => (
  ["approval", "institution", "field", "intake"].includes(button.dataset.kind) && button.dataset.id && button.dataset.label
));
let saved = [];
let storageWarning = "";
let index = null;
let indexFailed = false;

function readSaved() {
  const raw = localStorage.getItem(STORAGE_KEY);
  if (raw === null) return [];
  const value = JSON.parse(raw);
  if (value?.version !== VERSION || !Array.isArray(value.items)) throw new Error("Invalid shortlist");
  const unique = new Map();
  for (const item of value.items) {
    if (item && typeof item.label === "string" && item.label && typeof item.key === "string" && KEY_PATTERN.test(item.key)) {
      unique.set(item.key, { key: item.key, label: item.label });
    }
  }
  return [...unique.values()];
}

function refreshSaved() {
  try {
    saved = readSaved();
    storageWarning = "";
  } catch {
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

  if (entry?.retired || (index && !path)) {
    const status = document.createElement("span");
    status.className = "small muted";
    status.textContent = " · " + (entry?.retired ? t("Retired listing") : t("Listing unavailable"));
    description.append(status);
  }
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

function render(feedback = "") {
  const keys = new Set(saved.map((item) => item.key));
  for (const button of buttons) {
    const selected = keys.has(saveKey(button));
    button.setAttribute("aria-pressed", String(selected));
    const label = qs("[data-ps-save-label]", button) || button;
    label.textContent = selected ? t("Saved to shortlist") : t("Save to shortlist");
    button.hidden = false;
  }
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

for (const button of buttons) {
  button.addEventListener("click", () => {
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
}

clear?.addEventListener("click", () => {
  if (writeSaved(() => [])) {
    render(t("Shortlist cleared."));
    message?.focus();
  } else {
    announce();
  }
});
print?.addEventListener("click", () => window.print());

if (list || buttons.length) {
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
