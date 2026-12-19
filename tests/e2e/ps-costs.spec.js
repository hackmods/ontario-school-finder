// Step 7: "What it costs" on college and university pages, and the colleges and universities index (program search box,
// filter chips, Near me). check.sh serves site/dist first.
const { test, expect } = require("@playwright/test");

const COLLEGE = "/college/mohawk-college/";
const UNIVERSITY = "/university/mcmaster-university/";
const noSpill = (page) => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth);

for (const [kind, url] of [["college", COLLEGE], ["university", UNIVERSITY]]) {
  test(`${kind} page: What it costs gives the Ontario average, its source, the OSAP estimator, and its own fee page once a second reader has checked it`, async ({ page }) => {
    await page.goto(url);
    const costs = page.locator("#costs");
    await expect(costs.locator("h2")).toHaveText("Fees and financial aid");
    const tuition = costs.locator("#tuition");
    if (kind === "college") {
      await expect(tuition).not.toHaveAttribute("open");
      await tuition.locator("summary").click();
    }
    await expect(page.locator('.subnav a[href="#costs"]')).toHaveCount(1);
    await expect(costs.locator("#tuition .period").first()).toHaveText(/^Ontario average, degree programs, 20\d\d-\d\d$/);
    for (const s of ["Canadian students", "International students", "Undergraduate", "Graduate"]) await expect(costs.locator("#tuition table")).toContainText(s);
    expect(await costs.locator("#tuition table strong").allTextContents()).toHaveLength(4);
    for (const v of await costs.locator("#tuition table strong").allTextContents()) expect(v).toMatch(/^\$\d{1,3},\d{3}$/);
    await expect(costs.locator('#tuition a.ref[href="#src-statcan-37100045"]')).toHaveCount(1);
    await expect(page.locator("#src-statcan-37100045")).toHaveCount(1);
    await expect(costs.locator('a[href="https://osap.gov.on.ca/AidEstimator2627Web/"]')).toHaveCount(1);
    // both have a fee page read by one reader and checked by a second (institutions.json), so the link shows with its dates
    await expect(costs.locator("#aid a", { hasText: "Fees at " })).toHaveCount(1);
    await expect(costs.locator("#aid a", { hasText: "Fees at " })).toHaveAttribute("href", /^https:\/\//);
    await expect(costs).toContainText("checked by a second reader on");
    await expect(tuition.locator("summary")).toHaveText(kind === "college" ? "Ontario average for degree programs" : "Average tuition in Ontario degree programs");
    if (kind === "college") await expect(tuition).toContainText("This average doesn’t apply to diplomas or certificates.");
    else await expect(tuition).not.toContainText("diplomas or certificates");
    expect(await noSpill(page)).toBe(true);
  });
}

test("Niagara’s fee page and calculator are visible before the collapsed Ontario averages", async ({ page }) => {
  await page.goto("/college/niagara-college/");
  const costs = page.locator("#costs");
  await expect(costs.locator('#aid a[href="https://www.niagaracollege.ca/enrolmentservices/fees/"]')).toBeVisible();
  await expect(costs.locator('#aid a[href="https://www.niagaracollege.ca/enrolmentservices/fees/calculator/"]')).toBeVisible();
  await expect(costs.locator("#tuition")).not.toHaveAttribute("open");
});

test("the costs block fits a phone and is in French", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto(COLLEGE);
  expect(await noSpill(page)).toBe(true);
  await page.goto("/fr" + COLLEGE);
  await expect(page.locator("#costs h2")).toHaveText("Frais et aide financière");
  await expect(page.locator("#costs #tuition summary")).toHaveText("Moyenne ontarienne pour les programmes menant à un grade");
  await page.locator("#costs #tuition summary").click();
  await expect(page.locator("#costs #tuition .period").first()).toContainText("Moyenne ontarienne");
  expect(await noSpill(page)).toBe(true);
});

test("the After high school guide shows the same averages by level and by field", async ({ page }) => {
  await page.goto("/guides/after-high-school/");
  await expect(page.locator("#costs")).toHaveText("What tuition averages");
  await expect(page.locator("main")).toContainText("Ontario average, degree programs");
  await page.locator("details.ps-field-details summary", { hasText: "Undergraduate tuition by field of study" }).click();
  expect(await page.locator(".ps-tuition-fields tbody tr").count()).toBeGreaterThan(15);
});

test.describe("Colleges and universities index", () => {
  test("a program search box sends the words to the program search, which applies them", async ({ page }) => {
    await page.goto("/colleges-universities/");
    await page.fill("#ps-q", "nursing");
    await page.getByRole("button", { name: "Search programs" }).click();
    await expect(page).toHaveURL(/\/colleges-universities\/programs\/\?q=nursing/);
    await expect(page.locator("[data-pg-q]")).toHaveValue("nursing");
    await expect(page.locator("[data-pg-results] li").first()).toContainText(/nursing/i);
  });

  test("the chips show colleges, universities, or French and bilingual institutions, from the sourced language only", async ({ page }) => {
    await page.goto("/colleges-universities/");
    const colleges = page.locator("#colleges");
    const universities = page.locator("#universities");
    await expect(page.locator("[data-ps-controls]")).toBeVisible();
    await page.getByRole("button", { name: "Colleges", exact: true }).click();
    await expect(colleges).toBeVisible();
    await expect(universities).toBeHidden();
    await page.getByRole("button", { name: "Universities", exact: true }).click();
    await expect(colleges).toBeHidden();
    await expect(universities).toBeVisible();
    await page.getByRole("button", { name: "All", exact: true }).click();
    await page.getByRole("button", { name: "In French or bilingual" }).click();
    const shown = page.locator("[data-filter-item]:visible");
    const n = await shown.count();
    expect(n).toBeGreaterThan(0);
    expect(n).toBeLessThan(10);
    for (const s of await shown.locator(".s").allTextContents()) expect(s).toMatch(/in French|English and French/i);
    await expect(page.locator("[data-filter-status]")).toContainText("Showing");
  });

  test("Near me sorts by distance as the crow flies and A to Z puts the list back", async ({ page, context }) => {
    await context.grantPermissions(["geolocation"]);
    await context.setGeolocation({ latitude: 43.2557, longitude: -79.8711 }); // Hamilton
    await page.goto("/colleges-universities/");
    const names = (sel) => page.locator(`${sel} li .t`).allTextContents();
    const az = await names("#colleges");
    await page.getByRole("button", { name: "Near me" }).click();
    await expect(page.locator("#colleges .ps-dist").first()).toBeVisible();
    await expect(page.locator("[data-ps-status]")).toContainText("as the crow flies");
    const meters = (await page.locator("#colleges .ps-dist").allTextContents()).map((s) => (/km/.test(s) ? 1000 : 1) * parseFloat(s.replace(/[^\d.,]/g, "").replace(",", ".")));
    expect(meters.length).toBeGreaterThan(10);
    expect([...meters].sort((a, b) => a - b)).toEqual(meters);
    expect((await names("#colleges"))[0]).toMatch(/Mohawk/);
    expect(await names("#colleges")).not.toEqual(az);
    await page.getByRole("button", { name: "A to Z" }).click();
    expect(await names("#colleges")).toEqual(az);
    await expect(page.locator(".ps-dist")).toHaveCount(0);
  });

  test("Near me without a location says so and keeps A to Z", async ({ page }) => {
    await page.goto("/colleges-universities/");
    const az = await page.locator("#colleges li .t").allTextContents();
    await page.getByRole("button", { name: "Near me" }).click();
    await expect(page.locator("[data-ps-status]")).toContainText("Showing A to Z");
    expect(await page.locator("#colleges li .t").allTextContents()).toEqual(az);
  });

  for (const w of [375, 768, 1280, 1920]) {
    test(`the index fits at ${w}px`, async ({ page }) => {
      await page.setViewportSize({ width: w, height: 900 });
      for (const base of ["", "/fr"]) {
        await page.goto(`${base}/colleges-universities/`);
        expect(await noSpill(page)).toBe(true);
      }
    });
  }
});

test("an institution whose fee page no one could read shows no fee link and no empty card", async ({ page }) => {
  await page.goto("/college/canadore-college/");
  const costs = page.locator("#costs");
  await expect(costs.locator('a[href="https://osap.gov.on.ca/AidEstimator2627Web/"]')).toHaveCount(1);
  await expect(costs).not.toContainText("Fees at ");
  await expect(costs).not.toContainText("checked by a second reader");
});
