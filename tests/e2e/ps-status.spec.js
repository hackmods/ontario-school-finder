// Intake statuses from colleges' own sites: the reader, the program search, an approval's page, a college's list and the shortlist.
import { test, expect } from "@playwright/test";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const PROGRAMS = "/colleges-universities/programs/";
const files = fs.readdirSync("site/post-secondary/college-status").map((f) => JSON.parse(fs.readFileSync("site/post-secondary/college-status/" + f, "utf8")));

/** Run the reader on made-up pages: no request leaves the machine. */
function read(pages) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "status-"));
  for (const [id, html] of Object.entries(pages)) fs.writeFileSync(path.join(dir, id + ".html"), html);
  try {
    const out = execFileSync(process.execPath, ["scripts/read-college-status.mjs", ...Object.keys(pages), "--samples", dir], { encoding: "utf8" });
    return Object.fromEntries(out.trim().split("\n").map((l) => [l.slice(0, l.indexOf(" ")), JSON.parse(l.slice(l.indexOf(" ")))]));
  } finally {
    fs.rmSync(dir, { recursive: true });
  }
}
const niagara = (status) => `<div id="program-list"><div class="single-program"><h4><a href="https://www.niagaracollege.ca/0001">Welding</a></h4><span class="campus">Welland Campus</span>
  <ul class="program-details"><li><span>Credential Awarded:</span> Ontario College Certificate</li><li><span>Code:</span> 0001</li></ul>
  <div class="single-term"><div class="term-info">Sep 2027</div><div class="status">${status}</div></div></div></div>`;

test("The reader copies a college's own words, one status for each start date", () => {
  const got = read({
    "niagara-college": niagara("Waitlisted"),
    "algonquin-college": `<table class="detailTable"><tr><th>x</th></tr>
      <tr><td><a href=http://www.algonquincollege.com/welding/#courses>0001X01F</a></td><td><font>WO</font></td><td><font>Welding - 1&nbsp;Year(s)</font><br></td><td>11-Jan-2027</td><td>Suspended</td></tr>
      <tr><td><a href=https://admissions.carleton.ca/x>0002X01F</a></td><td>WO</td><td><font>Joint Degree - 4&nbsp;Year(s)</font></td><td>07-Sep-2027</td><td>Open</td></tr>
      <tr><td>0003X01P</td><td>AO</td><td><font>Welding - 1&nbsp;Year(s)</font><br><i>(Part-time Online)</i></td><td>11-Jan-2027</td><td>Open</td></tr></table>`,
    "fleming-college": `<h1 class="visually-hidden">Menu</h1><h1>Welding</h1><div class="ProgramIntakes"><div class="tab-pane"><h5>April 05, 2027</h5>
      <p class="title-text">Domestic Availability</p><p>Coming Soon</p><p class="title-text">International Availability</p><p>Closed</p><p class="title-text">Credential</p><p>Ontario College Certificate</p><p class="title-text">Location</p><p>Frost Campus</p></div>
      <div class="tab-pane"><h5>July 05, 2027</h5><p class="title-text">Domestic Availability</p><p>Not Available</p></div></div>`,
    "sheridan-college": `<h1>Welding</h1><div class="program-availability--desktop"><div class="program-availability__container"><h3>Ontario College Certificate</h3><table><tbody><tr><td>Jan 2028</td>
      <td><div class="program-status"><div><span class="sr-only">Domestic</span> Closed</div><div><span class="sr-only">International</span> Available</div></div></td></tr></tbody></table></div></div>`,
  });
  expect(got["niagara-college"]).toEqual([{ name: "Welding", credential: "Ontario College Certificate", campus: "Welland", code: "0001", term: "2027-09", status: "waitlisted", url: "https://www.niagaracollege.ca/0001" }]);
  expect(got["algonquin-college"].map((r) => [r.name, r.campus, r.term, r.status, r.url])).toEqual([
    ["Welding", "Ottawa", "2027-01", "suspended", "https://www.algonquincollege.com/welding/"],
    ["Joint Degree", "Ottawa", "2027-09", "open", "https://www.algonquincollege.com/ro/admissions/programs/"]]);
  expect(got["fleming-college"].map((r) => [r.name, r.campus, r.term, r.status])).toEqual([["Welding", "Frost", "2027-04", "soon"]]);
  expect(got["sheridan-college"].map((r) => [r.term, r.status])).toEqual([["2028-01", "closed"]]);
});

test("Part-time offerings are not read as the full-time program", () => {
  const row = (when, status) => `<div class="views-row"><div class="views-field-field-catalog-id">${when}</div><div class="offering-location">Fully Online</div><div class="views-field-field-program-intake-status">${status}</div></div>`;
  const got = read({ "fanshawe-college": `<h1>Office Administration</h1><div class="program-availability-wrapper"><div class="views-element-container"><h4>Full Time Offerings</h4>${row("2027 January", "Closed")}<h4>Part Time Offerings</h4>${row("2027 January", "Open")}</div></div>` });
  expect(got["fanshawe-college"].map((r) => [r.term, r.status])).toEqual([["2027-01", "closed"]]);
  const box = (kind, status) => `<div class="program-availability__container"><h3>Ontario College Diploma</h3><p>${kind}</p><table><tbody><tr><td>Jan 2027</td><td><div class="program-status"><div><span class="sr-only">Domestic</span> ${status}</div></div></td></tr></tbody></table></div>`;
  const other = read({ "sheridan-college": `<h1>Educational Support</h1><div class="program-availability--desktop">${box("Full-time 1 year", "Available")}${box("Part-time", "Closed")}</div>` });
  expect(other["sheridan-college"].map((r) => [r.term, r.status])).toEqual([["2027-01", "open"]]);
});

test("The reader stops at a word it doesn't know", () => {
  let failure;
  try { read({ "niagara-college": niagara("Nearly full") }); } catch (e) { failure = e; }
  expect(failure.status).toBe(1);
  expect(failure.stdout).toContain('STOPPED. a status we don\'t know: "Nearly full"');
});

for (const [lang, word, asOf] of [["", "Waitlisted", "as of December"], ["/fr", "Liste d’attente", "en date du"]]) {
  test("The program search filters by status and says when it was read " + (lang || "en"), async ({ page }) => {
    await page.goto(lang + PROGRAMS + "?status=1");
    const rows = page.locator("[data-pg-results] li");
    await expect(rows.first()).toContainText(word);
    for (const text of await rows.locator(".pg-intake").allInnerTexts()) { expect(text).toContain(word); expect(text).toContain(asOf); }
    await expect(page.locator("[data-pg-note]")).toBeVisible();
    await rows.first().locator("a").click();
    const box = page.locator("[data-college-status]");
    await expect(box).toContainText(word);
    await expect(box.locator("a[rel=noopener]")).toHaveAttribute("href", /^https:\/\//);
  });
}

test("Statuses never lapse with age, and go when their month begins", async ({ page }) => {
  await page.clock.setFixedTime(new Date("2027-08-15T12:00:00Z"));
  await page.goto(PROGRAMS + "?status=0&college=niagara-college");
  await expect(page.locator("[data-pg-results] li").first()).toContainText("September 2027: Open");
  await expect(page.locator("[data-pg-results]")).not.toContainText("May 2027");
  const href = await page.locator("[data-pg-results] a").first().getAttribute("href");
  await page.goto(href);
  await expect(page.locator("[data-college-status] tr[data-starts='2027-09']").first()).toBeVisible();
  await page.clock.setFixedTime(new Date("2029-01-15T12:00:00Z"));
  await page.reload();
  await expect(page.locator("[data-status-over]")).toBeVisible();
});

test("A college's page has its full list, and a college with none says nothing about status", async ({ page }) => {
  await page.goto("/college/niagara-college/");
  const list = page.locator("#program-status");
  await list.locator("summary").click();
  await expect(list).toContainText("A program that isn’t here can still be open");
  expect(await list.locator("tbody tr").count()).toBe(new Set(files.find((f) => f.id === "niagara-college").rows.map((r) => r.name + r.credential)).size);
  await page.goto("/college/seneca-polytechnic/");
  await expect(page.locator("#program-status")).toHaveCount(0);
});

test("The shortlist shows a saved program's status", async ({ page }) => {
  await page.goto(PROGRAMS + "?status=0&college=niagara-college");
  await page.locator("[data-pg-results] a").first().click();
  await page.locator("[data-ps-save]").first().click();
  await page.goto("/postsecondary/shortlist/");
  await expect(page.locator(".ps-choice-status")).toContainText(/Open.*as of/);
});

for (const [lang, none, any] of [["", /no program statuses for Seneca Polytechnic/, "Any status"], ["/fr", /n’a pas d’états de programmes pour Seneca Polytechnic/, "Tous les états"]]) {
  test("A status filter never says a college with no statuses has no programs " + (lang || "en"), async ({ page }) => {
    await page.goto(lang + PROGRAMS + "?status=0&college=seneca-polytechnic");
    const count = page.locator("[data-pg-count]");
    await expect(count).toHaveText(none);
    await expect(count).toContainText(any);
    await expect(page.locator("[data-pg-note]")).toBeHidden();
    await page.locator("[data-pg-intake]").selectOption("");
    await expect(page.locator("[data-pg-results] li").first()).toContainText("Seneca Polytechnic");
  });
}
