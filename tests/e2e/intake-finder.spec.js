// The intake finder: college programs by start date and status, and what the site has for every school (docs/DECISIONS.md, December 22, 2026).
import { test, expect } from "@playwright/test";

const PAGE = "/postsecondary/intakes/";

for (const lang of ["", "/fr"]) {
  test("Intakes are found by start date, status, college and words " + (lang || "en"), async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-22T17:00:00Z"));
    await page.goto(lang + PAGE);
    const rows = page.locator("[data-if-results] li"), count = page.locator("[data-if-count]");
    await expect(rows).toHaveCount(24);
    expect(Number((await count.innerText()).replace(/\D/g, ""))).toBeGreaterThan(1000);
    for (const text of await rows.allInnerTexts()) expect(text).toMatch(/2026/); // every status says the day it was read

    await page.locator("#if-start").selectOption("2027-09");
    await page.locator("#if-status").selectOption("4");
    await page.locator("#if-college").selectOption("algonquin-college");
    await expect(page).toHaveURL(/college=algonquin-college&start=2027-09|start=2027-09&status=4/);
    for (const text of await rows.allInnerTexts()) {
      expect(text).toContain("Algonquin");
      expect(text).toMatch(lang ? /septembre 2027 : .*Suspendu/ : /September 2027: .*Suspended/);
      expect(text).not.toMatch(/2028/); // only the lines asked for
    }

    await page.goto(lang + PAGE + "?q=welder&status=0");
    await expect(page.locator("#if-q")).toHaveValue("welder");
    await expect(rows.first()).toContainText(/weld/i);
    await page.locator("#if-q").fill("zzzzzz");
    await expect(rows).toHaveCount(0);
    await expect(count).toContainText(lang ? "Aucun programme" : "No listed program");
  });

  test("Every college and university is on the page, with a reason where there are no statuses " + (lang || "en"), async ({ page }) => {
    await page.goto(lang + PAGE);
    await expect(page.locator("#intake-humber-college")).toContainText(lang ? "lecture automatis" : "automated reading");
    await expect(page.locator("#intake-niagara-college a[href*='#program-status']")).toHaveCount(1);
    await expect(page.locator("#colleges ~ .table-wrap").first().locator("tbody tr")).toHaveCount(24);
    const institutions = await page.locator(".if-table tbody tr").count();
    expect(institutions).toBe(47);
    await page.locator("#intake-trent-university a[href*='?university=']").click();
    await expect(page.locator("#dg-uni")).toHaveValue("trent-university");
  });
}

test("A start month leaves the finder when it begins, and a college's page opens it on that college", async ({ page }) => {
  await page.clock.setFixedTime(new Date("2027-09-02T16:00:00Z"));
  await page.goto(PAGE);
  await expect(page.locator("[data-if-results] li").first()).toBeVisible();
  const starts = await page.locator("#if-start option").evaluateAll((all) => all.map((o) => o.value).filter(Boolean));
  expect(starts.length).toBeGreaterThan(0);
  for (const s of starts) expect(s > "2027-09").toBe(true);
  await page.goto("/college/niagara-college/#program-status");
  await page.locator("#program-status a[href*='/intakes/?college=']").click();
  await expect(page.locator("#if-college")).toHaveValue("niagara-college");
});

test("A matched program can be saved, and a failed load or no JavaScript still leads somewhere", async ({ page, browser }) => {
  await page.goto(PAGE + "?q=practical+nursing");
  const heart = page.locator("[data-if-results] [data-ps-save]").first();
  await heart.click();
  await expect(heart).toHaveAttribute("aria-pressed", "true");
  await page.goto("/postsecondary/shortlist/");
  await expect(page.locator('[data-choice^="approval:"]')).toHaveCount(1);
  await page.route("**/college-intakes-index.json*", (r) => r.abort());
  await page.goto(PAGE);
  await expect(page.locator("[data-if-count]")).toContainText("didn’t load");
  await expect(page.locator("#intake-niagara-college")).toBeVisible();
  const plain = await browser.newContext({ javaScriptEnabled: false, baseURL: test.info().project.use.baseURL });
  const still = await plain.newPage();
  await still.goto(PAGE);
  await expect(still.locator("main noscript, main .note-box").first()).toBeAttached();
  await expect(still.locator("#intake-humber-college")).toBeVisible();
  await plain.close();
});

for (const width of [375, 768, 1280, 1920, 2560]) {
  test("The intake finder fits at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    for (const lang of ["", "/fr"]) {
      await page.goto(lang + PAGE);
      await expect(page.locator("[data-if-results] li").first()).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1);
      if (width === 375) expect(await page.evaluate(() => document.documentElement.scrollHeight)).toBeLessThan(10000);
    }
  });
}

// The lists hold English program names, so a French subject name must reach them (docs/DECISIONS.md, December 22, 2026).
test("French subject names find programs in the finder and the university search", async ({ page }) => {
  const wanted = {
    [PAGE]: ["#if-q", "[data-if-results] li", { "soins infirmiers": /nurs/i, soudage: /weld/i, comptabilité: /account/i, affaires: /business/i, cuisine: /culin|cook|chef/i, mécanique: /mechanic|automotive|motive/i }],
    "/postsecondary/universities/programs/": ["#dg-q", "[data-dg-results] li", { "soins infirmiers": /nurs/i, comptabilité: /account/i, droit: /law|legal|juris|droit/i, génie: /engineering|génie/i, histoire: /histor|histoire/i }],
  };
  for (const [path, [box, results, words]] of Object.entries(wanted)) {
    await page.goto("/fr" + path);
    await expect(page.locator(results).first()).toBeVisible();
    for (const [word, names] of Object.entries(words)) {
      await page.locator(box).fill(word);
      await expect(page.locator(results).first(), word).toContainText(names);
    }
  }
});
