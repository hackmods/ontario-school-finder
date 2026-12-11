// Data fixes from the audit of 2026-12-10 (docs/plans/site-audit-2026-12.md, step 2: C1, C3-C6, C9; test I6).
const fs = require("fs");
const path = require("path");
const { test, expect } = require("@playwright/test");

const DIST = path.join(__dirname, "..", "..", "site", "dist");
const PROGRAM_SCHOOL = "456110"; // Prince Philip PS: French Immersion only, so a program school

test("I6: no postal-area page shows a density of — per km²", () => {
  const dir = path.join(DIST, "fsa");
  const bad = [];
  let withDensity = 0;
  for (const fsa of fs.readdirSync(dir)) {
    const f = path.join(dir, fsa, "index.html");
    if (!fs.existsSync(f)) continue;
    const html = fs.readFileSync(f, "utf8");
    if (/—\s*per\s*km²/.test(html)) bad.push(fsa);
    if (/per km², calculated by this site/.test(html)) withDensity++;
  }
  expect(bad, "postal areas showing a dash for density").toEqual([]);
  expect(withDensity, "postal areas with a calculated density").toBeGreaterThan(400);
});

test("C1: the density is labelled as calculated by this site", async ({ page }) => {
  await page.goto("/fsa/L2E/");
  await expect(page.locator("main")).toContainText(/[\d,.]+ per km², calculated by this site/);
});

test("C5: a program school is called one in Compare and in Schools like this one", async ({ page }) => {
  await page.goto(`/school/${PROGRAM_SCHOOL}/`);
  await expect(page.locator("#similar")).toContainText("Program schools are matched with other program schools");
  await page.goto(`/compare/?ids=${PROGRAM_SCHOOL},455989`);
  await expect(page.locator("main")).toContainText("Program school (French Immersion), most likely");
});

test("C6: the two board figures carry different, explained names", async ({ page }) => {
  await page.goto(`/school/${PROGRAM_SCHOOL}/`);
  const results = page.locator("#results");
  await expect(results.locator(".legend-inline")).toContainText("Median school in the board");
  await expect(results).not.toContainText("Board median");
  if (await results.getByText("All students in the board (official)").count()) {
    await expect(results.locator(".legend-note")).toContainText("counts every student in the board together");
  }
});

test("C9: the list's earliest date is not shown as an opening year", async ({ page }) => {
  await page.goto(`/school/${PROGRAM_SCHOOL}/`);
  await expect(page.locator("main")).not.toContainText("Open at this school number since");
  await expect(page.locator("main")).not.toContainText("1969 or earlier");
});

test("C4: names typed in capitals are shown in title case; places as they spell themselves", async ({ page }) => {
  await page.goto("/private-school/883040/");
  await expect(page.locator("h1")).toHaveText("Kent International School");
  await expect(page.locator("main")).toContainText("KENT INTERNATIONAL SCHOOL"); // the list's own spelling, said once
  await page.goto("/cities/");
  await expect(page.locator("main")).toContainText("Niagara-on-the-Lake");
  await expect(page.locator("main")).not.toContainText("Niagara On The Lake");
});
