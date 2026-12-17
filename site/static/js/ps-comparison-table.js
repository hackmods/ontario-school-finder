import { esc, LANG, num, t, u } from "./lib.js";

const link = (path, label) => `<a href="${esc(u(path))}">${esc(label)}</a>`;
const sector = entry => entry.sector === "college" ? t("College") : t("University");
const title = entry => entry.college
  ? `${entry.title} · ${entry.college.title} · APS ${entry.aps}`
  : entry.title;

function row(entries, label, render, numeric = false) {
  const cells = entries.map(item =>
    `<td${numeric ? ' class="n"' : ""} data-label="${esc(title(item))}"><span>${render(item)}</span></td>`);
  return `<tr><th scope="row">${label}</th>${cells.join("")}</tr>`;
}

function table(entries, caption, rows, selectable = false) {
  const headings = entries.map(entry => {
    const remove = selectable
      ? `<button type="button" class="btn btn-sm" data-remove="${esc(entry.id)}"
          aria-label="${esc(t("Remove {name}", { name: title(entry) }))}">${esc(t("Remove"))}</button>` : "";
    return `<th scope="col">${link(entry.path, title(entry))}${remove}</th>`;
  });
  return `<div class="table-wrap"><table class="pscmp-table">
    <caption class="visually-hidden">${esc(caption)}</caption>
    <thead><tr><th scope="col">${esc(caption)}</th>${headings.join("")}</tr></thead>
    <tbody>${rows.join("")}</tbody></table></div>`;
}

function facts(entries, approvals) {
  const field = (name, get) => row(entries, esc(name), item => esc(get(item) || t("Not published")));
  const profile = (name, hash, label) => row(entries, esc(name), item => link((item.college || item).path + hash, label));
  const rows = approvals ? [
    row(entries, esc(t("College")), item => link(item.college.path, item.college.title)),
    field(t("Credential"), item => item.credential),
    field(t("Field of study"), item => item.field),
    field(t("CIP 2021 code"), item => item.cip),
    field(t("College code (APS)"), item => item.aps),
    field(t("Ministry code"), item => item.ministry),
  ] : [
    field(t("Institution type"), sector),
    field(t("Main campus city"), item => item.main),
    field(t("Open main and branch campus cities"), item => item.cities.join(", ")),
  ];
  if (!approvals && entries.some(item => item.language)) {
    rows.push(field(t("Teaching language at institution level"), item => item.language || t("Check with the institution")));
  }
  rows.push(
    profile(t("Admissions"), "#admissions", t("Check admissions")),
    row(entries, esc(t("Fees and financial aid")), item => {
      const school = item.college || item;
      const calculator = school.calculator ? "<br>" + link(school.calculator, t("Tuition and fees calculator")) : "";
      return link(school.path + "#costs", t("Check fees")) + calculator;
    }),
    row(entries, esc(t("Student support")), item => {
      const school = item.college || item;
      return [link(school.path + "#student-support", t("Campus services")),
        school.accessibility && link(school.accessibility, t("Accessibility office")),
        school.housing && link(school.housing, t("Housing and residence"))].filter(Boolean).join("<br>");
    }),
    profile(t("International students"), "#international", t("International admissions and fees")),
  );
  return table(entries, approvals ? t("College program approvals") : t("Colleges and universities"), rows, true);
}

// Each column must come from the same measure, population, source and period.
// A missing observation remains missing. A conflicting series drops the row.
function compatible(measures, college) {
  const supplied = measures.filter(Boolean);
  const first = supplied[0];
  if (supplied.length < 2 || !first.source || !first.year || !Number.isFinite(first.ontario) ||
      !(college ? first.grads : first.survey)) return null;
  return supplied.every(m => m.source === first.source && m.year === first.year && m.grads === first.grads
    && m.survey === first.survey && m.ontario === first.ontario) ? first : null;
}

const percent = n => num(n, { maximumFractionDigits: 1 }) + (LANG === "fr" ? "\u00a0%" : "%");

function outcomes(entries, definitions) {
  const sector = entries[0].sector;
  if (entries.some(item => item.sector !== sector)) {
    return `<p class="note">${esc(t("Colleges and universities use different surveys. Choose institutions in one sector to compare outcomes."))}</p>`;
  }
  const college = sector === "college";
  const rows = [], notes = [];
  for (const { key, label, definition } of definitions[sector]) {
    const ref = compatible(entries.map(item => item.outcomes[key]), college);
    if (!ref) continue;
    const period = college
      ? t("{year} report · {grads} graduates", ref)
      : t("{year} graduates · {survey} survey", { year: ref.year, survey: ref.survey.replace(/ survey$/, "") });
    const province = college ? t("All Ontario colleges") : t("All Ontario universities");
    const header = `${esc(label)}<span>${esc(period)}</span><span>${esc(province)} · ${percent(ref.ontario)}</span>`;
    if (definition) notes.push(`<li><strong>${esc(label)}</strong> · ${esc(definition)}</li>`);
    rows.push(row(entries, header, item => {
      const m = item.outcomes[key];
      if (!m) return esc(t("No matching survey"));
      const value = Number.isFinite(m.value) ? percent(m.value)
        : m.why === "suppressed" ? t("Not published") : t("Unavailable");
      return link(item.path + (college ? "#kpi-" : "#ougs-") + key, value);
    }, true));
  }
  const heading = t("Graduate outcomes");
  const note = college ? t("College results use Ontario’s Key Performance Indicators.")
    : t("The Ontario University Graduate Survey measures employment among graduates in the labour force.");
  const omitted = rows.length < definitions[sector].length
    ? `<p>${esc(t("Some outcomes are omitted because the survey, period or Ontario reference does not match for at least two choices."))}</p>` : "";
  if (!rows.length) return omitted;
  return `<section data-outcomes><h2>${esc(heading)}</h2>
    <p>${esc(note)} ${esc(t("Select a figure for its definition and source. These results cover the institution as a whole."))}</p>
    ${table(entries, heading, rows)}${omitted}
    ${notes.length ? `<details><summary>${esc(t("How to read these measures"))}</summary><ul>${notes.join("")}</ul></details>` : ""}</section>`;
}

export function comparison(entries, approvals, definitions) {
  if (!entries.length) return "";
  return facts(entries, approvals) + (!approvals && entries.length > 1 ? outcomes(entries, definitions) : "");
}
