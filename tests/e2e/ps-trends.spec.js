// Step 8: students each year split into own and partner campuses on college pages (G6), and the partner-campus KPI line (G5, absent until a
// second reader has checked a record: the display itself is tested from a fixture in pipeline/tests/test_postsecondary.py).
// check.sh serves site/dist first.
const { test, expect } = require("@playwright/test");

const NIAGARA = "/college/niagara-college/"; // partner campuses are over a quarter of its latest year
const MOHAWK = "/college/mohawk-college/"; // has partner campuses, under a quarter
const DURHAM = "/college/durham-college/"; // none
const UNIVERSITY = "/university/mcmaster-university/";
const noSpill = (page) => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth);

test("a college with partner campuses: the split table, the share sentence and the Statistics Canada context line", async ({ page }) => {
  await page.goto(NIAGARA);
  const s = page.locator("#students");
  await expect(s.locator('.ps-trend-panel[data-view="all"] table thead th')).toHaveText(["Year", "Own campuses", "Partner campuses", "Other sites", "Students"]);
  // the latest year, from the Ministry's file: 6,149 + 4,007 own, 5,142 partner, 15,298 students
  const latest = s.locator('.ps-trend-panel[data-view="all"] tbody tr').first();
  await expect(latest.locator("th")).toHaveText("2024-25");
  await expect(latest.locator("td").nth(0)).toHaveText("10,156");
  await expect(latest.locator("td").nth(1)).toHaveText("5,142");
  await expect(latest.locator("td").last()).toHaveText("15,298");
  await expect(s.locator("[data-ps-partner-share]")).toContainText("In 2024-25, 34% of Niagara College’s students were at partner campuses run with private colleges.");
  await expect(s.locator("[data-ps-partner-share]")).toContainText("Calculated by this site from the Ministry’s enrolment file");
  await expect(s).toContainText("Statistics Canada reported on 1 October 2026");
  await expect(s.locator('a[href="https://www150.statcan.gc.ca/n1/daily-quotidien/261001/dq261001a-eng.htm"]')).toHaveCount(1);
  // no figure is split by origin and campus together
  await expect(s.locator('.ps-trend-panel[data-view="domestic"]')).toContainText("does not split campuses by whether students are domestic or international");
  // Niagara's KPI page gives college-wide figures only, so its partner campus has no KPI line
  await expect(page.locator("[data-ps-campus-kpi]")).toHaveCount(0);
});

test("a partner campus shows its own published KPIs once a second reader has checked them (G5)", async ({ page }) => {
  await page.goto("/college/sault-college/");
  const kpi = page.locator("#campuses [data-ps-campus-kpi]");
  await expect(kpi).toHaveCount(2); // Brampton and Toronto
  await expect(kpi.first()).toContainText("Graduate employment");
  await expect(kpi.first()).toContainText("graduation rate");
  await expect(kpi.first()).toContainText("own KPI page, read");
  await expect(kpi.first().locator('a[href^="https://www.saultcollege.ca/"]')).toHaveCount(1);
  // a rate the college prints as N/A reads "not published", never 0
  await page.goto("/college/st-clair-college/");
  await expect(page.locator("#campuses [data-ps-campus-kpi]", { hasText: "not published" })).toHaveCount(1);
});

test("the toggle swaps the chart and table, and every panel is a plain table without JavaScript", async ({ page, browser }) => {
  await page.goto(NIAGARA);
  const panels = page.locator("#students .ps-trend-panel");
  await expect(panels).toHaveCount(3);
  const btn = (v) => page.locator(`#students [data-ps-trend-toggle] button[data-view="${v}"]`);
  await expect(btn("all")).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator('#students .ps-trend-panel[data-view="all"]')).toBeVisible();
  await expect(page.locator('#students .ps-trend-panel[data-view="international"]')).toBeHidden();
  await btn("international").click();
  await expect(btn("international")).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator('#students .ps-trend-panel[data-view="international"]')).toBeVisible();
  await expect(page.locator('#students .ps-trend-panel[data-view="all"]')).toBeHidden();
  await page.locator('#students .ps-trend-panel[data-view="international"] summary').click();
  await expect(page.locator('#students .ps-trend-panel[data-view="international"] tbody tr').first()).toContainText("9,532");
  await btn("domestic").click();
  await page.locator('#students .ps-trend-panel[data-view="domestic"] summary').click();
  await expect(page.locator('#students .ps-trend-panel[data-view="domestic"] tbody tr').first()).toContainText("5,766");
  const plain = await browser.newContext({ javaScriptEnabled: false });
  const p2 = await plain.newPage();
  await p2.goto((process.env.BASE_URL || "http://127.0.0.1:8078") + NIAGARA);
  await expect(p2.locator("#students .ps-trend-panel")).toHaveCount(3);
  for (const v of ["all", "domestic", "international"]) await expect(p2.locator(`#students .ps-trend-panel[data-view="${v}"] table`)).toHaveCount(1);
  await expect(p2.locator("#students [data-ps-trend-toggle]")).toBeHidden();
  await plain.close();
});

test("the share sentence appears only when partner campuses are more than a quarter", async ({ page }) => {
  await page.goto(MOHAWK);
  await expect(page.locator('#students .ps-trend-panel[data-view="all"] table')).toHaveCount(1);
  await expect(page.locator("[data-ps-partner-share]")).toHaveCount(0);
});

test("a college without partner campuses shows no split, and a university is unchanged", async ({ page }) => {
  await page.goto(DURHAM);
  await expect(page.locator("#students .ps-trend")).toHaveCount(0);
  await expect(page.locator("#students table")).toHaveCount(1);
  await expect(page.locator("#students table thead")).not.toContainText("Partner");
  await expect(page.locator("[data-ps-partner-share]")).toHaveCount(0);
  await page.goto(UNIVERSITY);
  await expect(page.locator("#students .ps-trend")).toHaveCount(0);
  await expect(page.locator("#students")).not.toContainText("Statistics Canada reported on 1 October 2026");
});

for (const [lang, prefix] of [["en", ""], ["fr", "/fr"]]) {
  test(`phone: no horizontal spill on the split and the campus table (${lang})`, async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 800 });
    for (const url of [NIAGARA, MOHAWK, DURHAM]) {
      await page.goto(prefix + url);
      await page.locator("#students h2 button").click(); // folded on phones
      for (const d of await page.locator("#students details.data-table:visible").all()) await d.locator("summary").click();
      expect(await noSpill(page), `${prefix}${url}`).toBe(true);
    }
  });
}

for (const w of [768, 1280, 1920]) {
  test(`${w}px: the split fits the page`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: 900 });
    await page.goto(NIAGARA);
    expect(await noSpill(page)).toBe(true);
    const box = await page.locator("#students .ps-trend .chart svg:visible").first().boundingBox();
    expect(box.width).toBeGreaterThan(300);
  });
}
