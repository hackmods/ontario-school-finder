// The structured correction: what the form collects, and how it becomes an email or a GitHub report. Pure functions
// (no network, no page): the text is built in the browser and only leaves it when the visitor sends the email
// themselves. The field names stay in English in the message whatever the page language, so one inbox reads them alike.
const clean = (v) => String(v ?? "").replace(/\r\n?/g, "\n").trim();

/** The message, one labelled line per answer; blank answers are left out except the three that identify the fix. */
export function correctionBody(f, pageUrl = "") {
  const lines = ["Correction for Ontario School Finder", ""];
  const add = (label, v, always = false) => {
    const x = clean(v);
    if (x || always) lines.push(`${label}: ${x || "(not given)"}`);
  };
  add("School number (BSID)", f.bsid, true);
  add("School", f.school);
  add("Page", pageUrl);
  add("Field", f.field, true);
  add("What the site shows now", f.current);
  add("Correct value", f.value, true);
  add("Source (web address)", f.source);
  add("Notes", f.notes);
  return lines.join("\n");
}

export const correctionSubject = (f) => `Correction: ${clean(f.school) || "school"} (${clean(f.bsid) || "no number"})`;

export function correctionMailto(email, f, pageUrl = "") {
  return `mailto:${email}?subject=${encodeURIComponent(correctionSubject(f))}&body=${encodeURIComponent(correctionBody(f, pageUrl))}`;
}

/** Problems with the answers, as keys the page turns into words: a school number, a correct value, and a web address if one is given. */
export function problems(f) {
  const out = [];
  if (!clean(f.bsid)) out.push("bsid");
  if (!clean(f.value)) out.push("value");
  const s = clean(f.source);
  if (s && !/^https?:\/\/\S+\.\S+/i.test(s)) out.push("source");
  return out;
}
