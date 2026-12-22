// Corrections page: name the school the visitor came from, pre-fill the request, and build the structured correction.
import { loadIndex, esc, levelName, t, u } from "./lib.js";
import { correctionBody, correctionMailto, correctionSubject, problems } from "./correction-form.js";

const id = new URLSearchParams(location.search).get("school");
const box = document.querySelector("[data-correction-school]");
let rows = null; // the school index, once it has loaded
if (id && box) {
  loadIndex().then((all) => {
    rows = all;
    const r = all.find((x) => x.id === id);
    if (!r) return;
    box.hidden = false;
    // a First Nation school has no board: name who runs it (or say what it is), and point to where its corrections go
    const fn = r.sys === "first-nation";
    const who = fn ? r.bn || t("First Nation school") : r.bn;
    box.innerHTML = `<p class="eyebrow" style="margin:0">${t("Reporting about")}</p><h2 style="margin:.2em 0">${esc(r.n)}</h2><p class="muted" style="margin:0">${esc(levelName(r.l))} · ${esc(who)} · ${t("school number {id}", { id: esc(r.id) })}</p>`
      + (fn ? `<p style="margin:10px 0 0">${t("A First Nation school: its page is corrected by us, not by a school board.")} <a href="${u("/for-first-nations/")}#correct">${t("For First Nations and education authorities")}</a></p>` : "");
    const mail = document.querySelector("[data-correction-mail]");
    if (mail) mail.href = `${mail.href.split("?")[0]}?subject=${encodeURIComponent(`Correction: ${r.n} (${r.id})`)}`;
    // GitHub issue forms take the title and any field by its id ("page" in data-correction.yml)
    const link = document.querySelector("[data-correction-link]");
    if (link && link.hostname === "github.com") {
      const url = new URL(link.href);
      url.searchParams.set("title", `Correction: ${r.n} (${r.id})`);
      url.searchParams.set("page", `${location.origin}${u(`/school/${r.id}/`)}`);
      link.href = url.toString();
    }
    fill();
  }).catch(() => {}); // the form works without the school's name
}

// ---- the structured form: prefilled school number, the field, the correct value and where to check it ----
const card = document.querySelector("[data-correction-form-card]");
const form = card?.querySelector("form");
if (card && form) {
  card.hidden = false;
  const $ = (s) => form.querySelector(s);
  const preview = $("[data-cf-preview]");
  const schoolNote = $("[data-cf-school]");
  const mail = $("[data-cf-mail]");
  const gh = $("[data-cf-github]");
  const ghBase = gh?.href;
  if (id) form.elements.bsid.value = id;

  const values = () => {
    const bsid = form.elements.bsid.value.trim();
    const r = rows?.find((x) => x.id === bsid);
    return { bsid, school: r ? r.n : "", field: form.elements.field.value, current: form.elements.current.value, value: form.elements.value.value, source: form.elements.source.value, notes: form.elements.notes.value };
  };
  const pageUrl = (f) => (f.school ? `${location.origin}${u(`/school/${encodeURIComponent(f.bsid)}/`)}` : "");

  function fill() {
    const f = values();
    const bad = problems(f);
    preview.value = correctionBody(f, pageUrl(f));
    if (schoolNote) schoolNote.textContent = f.school ? f.school : f.bsid && rows ? t("No school has this number in our list. Check the number on the school page.") : bad.includes("bsid") && form.dataset.tried === "1" ? t("Enter the school number. It is on every school page, under the name.") : t("It is on every school page, under the name.");
    form.elements.bsid.setAttribute("aria-invalid", String(bad.includes("bsid") && form.dataset.tried === "1"));
    for (const key of ["value", "source"]) {
      const el = $(`[data-cf-error="${key}"]`);
      const show = bad.includes(key) && form.dataset.tried === "1";
      el.hidden = !show;
      el.textContent = show ? (key === "value" ? t("Say what the right value is.") : t("A web address starts with https://")) : "";
      form.elements[key].setAttribute("aria-invalid", String(show));
    }
    if (mail) mail.href = correctionMailto(mail.dataset.email || mail.getAttribute("href").replace(/^mailto:/, "").split("?")[0], f, pageUrl(f));
    if (gh && ghBase) {
      const url = new URL(ghBase);
      if (url.hostname === "github.com") {
        url.searchParams.set("title", correctionSubject(f));
        if (f.school) url.searchParams.set("page", pageUrl(f));
        gh.href = url.toString();
      }
    }
  }
  if (mail) mail.dataset.email = mail.getAttribute("href").replace(/^mailto:/, "").split("?")[0];
  form.addEventListener("input", fill);
  form.addEventListener("change", fill);
  // sending with a problem: show it, and keep the visitor on the form
  for (const el of [mail, gh].filter(Boolean)) {
    el.addEventListener("click", (e) => {
      form.dataset.tried = "1";
      fill();
      const bad = problems(values());
      if (bad.length) {
        e.preventDefault();
        form.elements[bad[0]].focus();
      }
    });
  }
  $("[data-cf-copy]").addEventListener("click", async (e) => {
    const span = e.currentTarget.querySelector("span");
    form.dataset.tried = "1";
    fill();
    try {
      await navigator.clipboard.writeText(preview.value);
      span.textContent = t("Copied");
    } catch {
      preview.select();
      span.textContent = t("Select the message and copy it");
    }
    setTimeout(() => (span.textContent = t("Copy the message")), 2500);
  });
  form.addEventListener("submit", (e) => e.preventDefault());
  fill();
  // the school index may load after the form is shown: name the school as soon as it is known
  if (!rows) loadIndex().then((all) => { rows = all; fill(); }).catch(() => {});
}

function fill() {
  form?.dispatchEvent(new Event("input"));
}
