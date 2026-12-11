// Step 9: the After high school guide (apprenticeships, earnings ladder, costs, transfer link) and the ONTransfer link on
// every college and university page. check.sh serves site/dist first.
const { test, expect } = require("@playwright/test");

const GUIDE = "/guides/after-high-school/";
const COLLEGE = "/college/mohawk-college/";
const UNIVERSITY = "/university/mcmaster-university/";
const ONTRANSFER = 'a[href="https://www.ontransfer.ca/"]';
const noSpill = (page) => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth);

test("the guide shows Ontario's apprenticeships with the year, the sources and the Skilled Trades Ontario trade list", async ({ page }) => {
  await page.goto(GUIDE);
  const h = page.locator("#apprenticeships");
  await expect(h).toHaveText(/^Apprenticeships in Ontario, 20\d\d$/);
  const sec = page.locator("main");
  await expect(sec.locator("table.ps-appr").first()).toContainText("All trades, Ontario");
  const total = await sec.locator("table.ps-appr").first().locator("tbody td").allTextContents();
  expect(total).toHaveLength(2);
  for (const v of total) expect(v).toMatch(/^\d{1,3}(,\d{3})*$/);
  await expect(sec).toContainText("count records, not people");
  await expect(sec).toContainText("don’t separate Red Seal trades");
  await expect(sec.locator('a.ref[href^="#src-statcan-37100219"]')).toHaveCount(1);
  await expect(sec.locator('a.ref[href^="#src-statcan-37100220"]')).toHaveCount(1);
  await expect(page.locator("#src-statcan-37100219 a")).toHaveAttribute("href", /pid=3710021901/);
  await expect(page.locator("#src-statcan-37100220 a")).toHaveAttribute("href", /pid=3710022001/);
  await expect(sec.locator('a[href="https://www.skilledtradesontario.ca/about-trades/trades-information/"]')).toHaveCount(1);
  await page.locator("details.ps-field-details summary", { hasText: "Apprenticeships by trade group" }).click();
  expect(await page.locator("details", { has: page.locator("caption", { hasText: "by major trade group" }) }).locator("tbody tr").count()).toBeGreaterThan(20);
  await expect(sec).toContainText("Electricians");
});

test("the guide keeps the earnings ladder and the cost box, and links to ONTransfer", async ({ page }) => {
  await page.goto(GUIDE);
  await expect(page.locator("#earnings")).toHaveText("What graduates earn, by credential");
  await expect(page.locator("#costs")).toHaveText("What tuition averages");
  await expect(page.locator("#transfer")).toHaveText("Can I transfer later?");
  await expect(page.locator("main " + ONTRANSFER)).toHaveCount(1);
  for (const id of ["how-many", "earnings", "apprenticeships", "costs", "transfer"]) await expect(page.locator(`.guide-jump a[href="#${id}"]`)).toHaveCount(1);
  // the ids of the sections come in reading order
  const ids = await page.locator("main h2[id]").evaluateAll((els) => els.map((e) => e.id));
  expect(ids.indexOf("earnings")).toBeLessThan(ids.indexOf("apprenticeships"));
  expect(ids.indexOf("apprenticeships")).toBeLessThan(ids.indexOf("costs"));
  expect(ids.indexOf("costs")).toBeLessThan(ids.indexOf("transfer"));
});

for (const [kind, url] of [["college", COLLEGE], ["university", UNIVERSITY]]) {
  test(`${kind} page links to ONTransfer`, async ({ page }) => {
    await page.goto(url);
    const link = page.locator("main " + ONTRANSFER);
    await expect(link).toHaveCount(1);
    await expect(link).toContainText("Can I transfer later?");
  });
}

for (const w of [375, 768, 1280, 1920]) {
  test(`the guide fits ${w} px wide, in English and in French`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: 900 });
    for (const url of [GUIDE, "/fr" + GUIDE]) {
      await page.goto(url);
      expect(await noSpill(page)).toBe(true);
      await page.locator("details.ps-field-details summary").first().click();
      expect(await noSpill(page)).toBe(true);
    }
  });
}

test("the guide is in French", async ({ page }) => {
  await page.goto("/fr" + GUIDE);
  await expect(page.locator("#apprenticeships")).not.toHaveText(/^Apprenticeships/);
  await expect(page.locator("#transfer")).not.toHaveText("Can I transfer later?");
  await expect(page.locator("main " + ONTRANSFER)).toHaveCount(1);
});

// A table wider than its box scrolls inside .table-wrap, so the page-level spill check above misses it. The audit's
// tables (earnings ladder, apprenticeships, tuition) must fit; the older many-column tables scroll by design.
for (const lang of ["", "/fr"]) {
  test(`375px${lang || " (en)"}: the audit's tables on the guide fit their column, with the folds open`, async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 800 });
    await page.goto(lang + GUIDE);
    const wide = await page.evaluate(() => {
      document.querySelectorAll("details").forEach((d) => (d.open = true));
      return [...document.querySelectorAll("main .ps-ladder, main .ps-appr, main .ps-tuition, main .ps-tuition-fields")]
        .filter((t) => t.scrollWidth > t.parentElement.clientWidth + 1)
        .map((t) => `${t.className}: ${t.scrollWidth} > ${t.parentElement.clientWidth}`);
    });
    expect(wide).toEqual([]);
  });
}
