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
    return `<p class="note">${esc(t("Colleges and universities are counted and surveyed differently. Choose institutions in one sector to compare figures and outcomes."))}</p>`;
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
    ? `<p>${esc(t("Some outcomes are left out because the survey, period or Ontario figure isn’t the same for every choice, or because only one choice has the result."))}</p>` : "";
  if (!rows.length) return omitted;
  return `<section data-outcomes><h2>${esc(heading)}</h2>
    <p>${esc(note)} ${esc(t("Select a figure for its definition and source. These results cover the institution as a whole."))}</p>
    ${table(entries, heading, rows)}${omitted}
    ${notes.length ? `<details><summary>${esc(t("How to read these measures"))}</summary><ul>${notes.join("")}</ul></details>` : ""}</section>`;
}

// The same rule as compatible() for the figure rows: every institution that has a record must share the source, period,
// population and Ontario figure. Not every figure has an Ontario value, so having none is a match too.
const BASIS = ["source", "period", "population", "ontario", "ontario_at_least"];
function sameBasis(figures) {
  const supplied = figures.filter(Boolean);
  const first = supplied[0];
  if (supplied.length < 2 || !first.source || !first.period || !first.population) return null;
  return supplied.every(f => BASIS.every(key => f[key] === first[key])) ? first : null;
}

const signed = (n, text) => (n > 0 ? "+" : n < 0 ? "\u2212" : "") + text;
const FORMAT = {
  count: f => num(f.value),
  ratio: f => num(f.value, { minimumFractionDigits: 1, maximumFractionDigits: 1 }),
  percent: f => percent(f.value),
  change: f => signed(f.value, num(Math.abs(f.value))),
};
const noted = (note, text) => note === "at_least" ? `<span class="cmp-min">${esc(t("at least"))}</span> ${text}`
  : note === "about" ? `<span class="cmp-min">${esc(t("about"))}</span> ${text}` : text;

function figures(entries, definitions) {
  const sector = entries[0].sector;
  if (entries.some(item => item.sector !== sector)) return "";
  const rows = { main: [], osap: [] };
  const province = sector === "college" ? t("All Ontario colleges") : t("All Ontario universities");
  for (const { key, label, kind, hash, osap } of definitions[sector]) {
    const ref = sameBasis(entries.map(item => item.figures[key]));
    if (!ref) continue;
    const ontario = ref.ontario === undefined ? ""
      : `<span>${esc(province)} · ${noted(ref.ontario_at_least && "at_least", FORMAT[kind]({ value: ref.ontario }))}</span>`;
    const header = `${esc(label)}<span>${esc([ref.population, ref.period.replace(/(\d{4})-(\d)/g, "$1\u2011$2"), ref.by].join(" · "))}</span>${ontario}`;
    rows[osap ? "osap" : "main"].push(row(entries, header, item => {
      const f = item.figures[key];
      if (f && kind === "fields" && f.value.length) {
        return `<ul class="cmp-fields">${f.value.map(x => `<li>${x.path ? link(x.path, x.label) : esc(x.label)}</li>`).join("")}</ul>`;
      }
      if (!f || !Number.isFinite(f.value)) return esc(t("Not published"));
      const share = kind === "change" && Number.isFinite(f.pct)
        ? `<small>${noted(f.note, signed(f.pct, percent(Math.abs(f.pct))))}</small>` : "";
      return noted(f.note, `<a href="${esc(u(item.path))}#${esc(hash)}">${FORMAT[kind](f)}</a>`) + share;
    }, true));
  }
  if (!rows.main.length && !rows.osap.length) return "";
  const college = sector === "college";
  const heading = college ? t("College students") : t("Students and studies");
  const approximate = entries.filter(item => Object.values(item.figures).some(f => f.note === "about" && Number.isFinite(f.value))).map(title);
  const notes = [
    college ? t("This site calculated the international share and the change in headcount from the Ministry’s counts.")
      : t("This site calculated the shares, the change in headcount and the enrolments for each teacher from published counts. “At least” means counts under 10 are hidden."),
    approximate.length && t("{names}: the total leaves out a hidden count, so a share marked “about” could be a little higher or lower.", { names: approximate.join(", ") }),
    entries.some(item => item.residents) && t("The Ministry’s file counts nearly all residents and fellows as undergraduates, so the undergraduate shares include them, for Ontario too."),
    rows.main.length + rows.osap.length < definitions[sector].length
      && t("Some figures are left out because the source, period, population or Ontario figure isn’t the same for every choice, or because only one choice has the figure."),
  ].filter(Boolean);
  const loans = t("Student loans (OSAP)");
  return `<section data-figures><h2>${esc(heading)}</h2>
    <p>${esc(t("Select a figure to see its definition and source in the institution’s profile."))}</p>
    ${rows.main.length ? table(entries, heading, rows.main) : ""}
    ${notes.map(note => `<p class="small muted">${esc(note)}</p>`).join("")}
    ${rows.osap.length ? `<h3>${esc(loans)}</h3>${table(entries, loans, rows.osap)}
      <p class="small muted" data-osap-credit>${esc(definitions.credit)}</p>` : ""}</section>`;
}

export function comparison(entries, approvals, definitions) {
  if (!entries.length) return "";
  return facts(entries, approvals)
    + (!approvals && entries.length > 1 ? figures(entries, definitions.figures) + outcomes(entries, definitions) : "");
}
