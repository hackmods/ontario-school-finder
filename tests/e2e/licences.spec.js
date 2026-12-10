// Licence system from the audit of 2026-12-10 (docs/plans/site-audit-2026-12.md, step 3: E2, E4, E5; docs/permissions.md).
// The data side of I7 (no non-commercial source in a download) is pipeline/tests/test_output.py.
const { test, expect } = require("@playwright/test");

test("E2: OSAP rates carry the Crown credit line for non-commercial use", async ({ page }) => {
  await page.goto("/college/niagara-college/");
  const osap = page.locator("#osap");
  await expect(osap.locator(".credit-line")).toContainText("© King’s Printer for Ontario. Reproduced for non-commercial use");
  await expect(osap).not.toContainText("no licence is stated");
});

test("E4: About says the site is non-commercial", async ({ page }) => {
  await page.goto("/about/");
  await expect(page.locator("#non-commercial")).toContainText("This site is non-commercial: no ads, no sales, no paid tier.");
});

test("E5: every download says what it is made from, and none is non-commercial", async ({ page }) => {
  await page.goto("/data/");
  const rows = page.locator(".dl-list li");
  const n = await rows.count();
  expect(n).toBeGreaterThan(5);
  for (let i = 0; i < n; i++) {
    const text = await rows.nth(i).innerText();
    if (/Sources/.test(text.split("\n")[0])) continue; // the list of sources itself
    expect(text, "a download without a licence line").toMatch(/Open licences|Facts read from public pages/);
    expect(text).not.toMatch(/non-commercial/i);
  }
  await expect(page.locator("#non-commercial")).toContainText("Not in any download");
});

test("E2: the methodology table names the new statuses", async ({ page }) => {
  await page.goto("/methodology/");
  await expect(page.locator("main")).toContainText("© King’s Printer for Ontario: reproduced for non-commercial use, as published");
  await expect(page.locator("main")).toContainText("Ontario law: reproduced accurately");
});
