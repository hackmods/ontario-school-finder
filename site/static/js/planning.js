// Calendar data is rendered into an inert template. A cached page also retires dates at Toronto midnight.
import { qs, qsa, t } from "./lib.js";

const cards = [...qs("#plan-events").content.querySelectorAll("[data-event]")];
const calendar = qs("[data-dates-list]");
const choices = qs("[data-ps-list]");
const form = qs("[data-plan-controls]");
const school = qs("[data-institution]", form);
const sector = qs("[data-sector]", form);
const intake = qs("[data-intake]", form);
const cycle = qs("[data-cycle]", form);
const audience = qs("[data-audience]", form);
const download = qs("[data-ics]");
const printDates = qs("[data-dates-print]");
const report = qs("[data-report-controls]");
const excluded = new Set();
const toronto = new Intl.DateTimeFormat("sv-SE", { timeZone: "America/Toronto" });
const today = () => toronto.format(new Date());
let lastDay;
let selected = [];
let offering;

function applies(card, term, groups) {
  return !term || (card.dataset.start === term && term > lastDay.slice(0, 7) &&
    groups.split(" ").includes(card.dataset.group));
}

function matches(card, type, id) {
  const r = card.dataset;
  return r.day >= lastDay && (!type || r.type === type) && (!id || !r.school || r.school === id) &&
    (!intake.value || intake.value === r.start) && (!cycle.value || cycle.value === r.year) &&
    (!audience.value || audience.value === r.group);
}

function addCheckbox(li) {
  const box = document.createElement("input");
  box.type = "checkbox";
  box.checked = !excluded.has(li.dataset.choice);
  box.setAttribute("aria-label", t("Include {name} in report", { name: li.dataset.choiceLabel }));
  box.addEventListener("change", () => {
    if (box.checked) excluded.delete(li.dataset.choice);
    else excluded.add(li.dataset.choice);
    refresh();
  });
  const label = document.createElement("label");
  label.className = "plan-check";
  label.append(box);
  li.prepend(label);
}

function fillReport() {
  const items = qsa("[data-choice]", choices);
  const used = new Map();
  const generated = qs("[data-generated]");
  generated.hidden = !items.length;
  generated.textContent = t("Report prepared {date} (Toronto)", { date: lastDay });
  const keys = new Set(items.map((li) => li.dataset.choice));
  for (const key of excluded) if (!keys.has(key)) excluded.delete(key);
  for (const li of items) {
    if (!qs(".plan-check", li)) addCheckbox(li);
    const omit = excluded.has(li.dataset.choice);
    li.toggleAttribute("data-excluded", omit);
    qs(".plan-details", li)?.remove();
    if (omit) continue;
    const details = document.createElement("div");
    details.className = "plan-details";
    const { choiceSector: type, choiceSchool: id, choice } = li.dataset;
    // A historical subject, even paired with a university, cannot identify a program deadline.
    const generalOnly = choice.startsWith("field:") || !id;
    const matching = type ? cards.filter((card) => matches(card, type, id) && (!generalOnly || !card.dataset.school) &&
      applies(card, li.dataset.term, li.dataset.groups)) : [];
    for (const card of matching) {
      const p = document.createElement("p");
      const link = qs("a", card).cloneNode();
      link.textContent = qs("h3", card).textContent;
      p.className = "plan-reminder";
      const info = document.createElement("span");
      const context = document.createElement("small");
      context.append(qs(".plan-scope", card).textContent, " · ", qs("[data-checked]", card).textContent);
      info.append(link, context);
      const note = qs(".plan-note", card).textContent.trim();
      if (note) info.append(note);
      p.append(qs("time", card).cloneNode(true), info);
      for (const extra of qsa("a", card).slice(1)) context.append(" · ", extra.cloneNode(true));
      details.append(p);
      if (!used.has(card)) used.set(card, { reminder: p, names: [] });
      used.get(card).names.push(li.dataset.choiceLabel);
    }
    if (!matching.length) {
      const p = document.createElement("p");
      p.textContent = t("No verified upcoming dates for this selection. Check with the institution.");
      details.append(p);
    }
    const questions = document.createElement("p");
    questions.textContent = !type ? t("Is this listing still current? Ask the institution for a new source.") :
      choice.startsWith("field:") && id ? t("Which programs in this field are open here? Which courses do I need?") :
      choice.startsWith("field:") ? t("Which institutions offer this field now? Which courses do I need?") :
      t("Is my program open at this campus? What are my deadlines, prerequisites and total costs?");
    details.append(questions);
    qs(".main", li).append(details);
  }
  report.hidden = !items.length;
  qs("[data-report-help]").hidden = !items.length;
  qs("[data-ps-print]").disabled = items.length === excluded.size;
  // Print a common milestone once. Distinct events on the same day keep their own conditions.
  const ordered = cards.filter((card) => used.has(card));
  const appendix = qs("[data-report-dates]");
  appendix.hidden = !ordered.length;
  qs(".plan-details", appendix).replaceChildren(...ordered.map((card) => {
    const { reminder, names } = used.get(card);
    const copy = reminder.cloneNode(true);
    const scope = document.createElement("small");
    scope.textContent = t("For {choices}", { choices: names.join(" / ") });
    qs("span", copy).append(scope);
    return copy;
  }));
  return ordered;
}

// Phones start with the ten nearest dates; the rest wait behind a button (and always print).
let showAll = false;
function shorten() {
  const rest = [...calendar.children].slice(10);
  if (showAll || rest.length < 3 || !matchMedia("(max-width: 640px)").matches) return;
  for (const card of rest) card.classList.add("over-limit");
  const more = document.createElement("button");
  more.type = "button";
  more.className = "btn btn-sm limit-more";
  more.textContent = t("Show all {n}", { n: selected.length });
  more.addEventListener("click", () => {
    showAll = true;
    for (const card of rest) card.classList.remove("over-limit");
    more.remove();
    qs("a", rest[0])?.focus();
  });
  calendar.append(more);
}

function refresh() {
  lastDay = today();
  if (calendar) {
    const option = school.selectedOptions[0];
    const type = option.dataset.kind || sector.value;
    const admission = qs("[data-dates-admissions]");
    admission.hidden = !option.dataset.admissions;
    if (!admission.hidden) {
      admission.href = option.dataset.admissions;
      admission.textContent = option.dataset.linkLabel;
    }
    const notice = qs("[data-offering-note]");
    notice.hidden = !offering;
    if (offering) notice.textContent = offering.textContent;
    selected = offering === null ? [] : cards.filter((card) => matches(card, type, school.value) &&
      (!offering || applies(card, offering.dataset.term, offering.dataset.groups)));
    calendar.replaceChildren(...selected.map((card) => card.cloneNode(true)));
    shorten();
    qs("#dates-empty").hidden = selected.length > 0;
    qs("[data-central-only]").hidden = !school.value || !selected.length || selected.some((card) => card.dataset.school);
    printDates.hidden = !selected.length;
  } else {
    selected = fillReport();
  }
  const labels = qsa("select", form).filter((el) => el.value).map((el) => el.selectedOptions[0].textContent);
  qs("[data-filter-summary]").textContent = [t("Upcoming dates · {n}", { n: selected.length }), ...labels].join(" · ");
  download.hidden = !selected.length;
}

// RFC 5545 all-day events preserve the published date without inventing a cut-off hour.
function escapeText(text) {
  return text.replaceAll("\\", "\\\\").replace(/\r\n?|\n/g, "\\n").replace(/[,;]/g, "\\$&");
}
function fold(line) {
  const encoder = new TextEncoder();
  let out = "", width = 0;
  for (const char of line) {
    const size = encoder.encode(char).length;
    if (width + size > 75) {
      out += "\r\n ";
      width = 1;
    }
    out += char;
    width += size;
  }
  return out;
}
function ical(events) {
  const lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Ontario School Finder//Application dates//EN", "CALSCALE:GREGORIAN"];
  const stamp = new Date().toISOString().replace(/[-:]/g, "").slice(0, 15) + "Z";
  for (const card of events) {
    const { event, day } = card.dataset;
    const scope = qs(".plan-scope", card).textContent;
    const source = qs("a", card).href;
    const notes = [qs(".plan-note", card).textContent.trim(), qs("[data-checked]", card).textContent, ...qsa("a", card).map((a) => a.href)].join("\n");
    lines.push("BEGIN:VEVENT", "UID:" + event + "@ontarioschoolfinder.ca", "DTSTAMP:" + stamp,
      "DTSTART;VALUE=DATE:" + day.replaceAll("-", ""), "TRANSP:TRANSPARENT",
      "SUMMARY:" + escapeText(qs("h3", card).textContent + " · " + scope),
      "DESCRIPTION:" + escapeText(notes), "URL:" + source, "END:VEVENT");
  }
  return [...lines, "END:VCALENDAR"].map(fold).join("\r\n") + "\r\n";
}

download.addEventListener("click", () => {
  refresh();
  if (!selected.length) return;
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([ical(selected)], { type: "text/calendar;charset=utf-8" }));
  a.download = "ontario-" + lastDay + ".ics";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 60000);
});
if (school) {
  const params = new URLSearchParams(location.search);
  // A withdrawn offering must not fall back to unrelated dates. Reset restores the full calendar.
  if (params.has("offering")) {
    offering = [...qs("#offerings").content.children].find((el) => el.dataset.id === params.get("offering")) ?? null;
  }
  if (offering && [...intake.options].some((o) => o.value === offering.dataset.term)) intake.value = offering.dataset.term;
  const id = offering?.dataset.owner || params.get("institution");
  if ([...school.options].some((opt) => opt.value === id)) school.value = id;
  printDates.addEventListener("click", () => window.print());
}
form.hidden = false;
form.addEventListener("change", (e) => {
  if ([school, sector, intake].includes(e.target)) offering = undefined;
  if (e.target === sector && sector.value && school.selectedOptions[0].dataset.kind !== sector.value) school.value = "";
  if (e.target === school && school.value) sector.value = school.selectedOptions[0].dataset.kind;
  refresh();
});
qs("[data-dates-reset]").addEventListener("click", () => {
  offering = undefined;
  for (const field of qsa("select", form)) field.value = "";
  refresh();
});
choices?.addEventListener("choices-updated", refresh);
addEventListener("pageshow", refresh);
addEventListener("beforeprint", refresh);
document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh(); });
setInterval(() => { if (today() !== lastDay) refresh(); }, 30000);
refresh();
