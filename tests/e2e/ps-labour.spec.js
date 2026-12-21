const { test, expect } = require("@playwright/test");

for (const lang of ["", "/fr"]) {
  test("Labour pilot separates wages, regional outlooks and projections " + (lang || "en"), async ({ page }) => {
    await page.goto(lang + "/postsecondary/labour/");
    await expect(page.locator("[data-wage-region]")).toHaveCount(156);
    await expect(page.locator("[data-outlook-region]")).toHaveCount(144);
    await expect(page.locator("[data-labour-summary] tbody tr")).toHaveCount(12);
    await page.locator("details.labour-detail").evaluateAll((all) => all.forEach((d) => { d.open = true; }));
    const electricians = page.locator("#noc-72200");
    const london = electricians.locator('[data-wage-region="ER3560"]');
    await expect(london).toContainText("—");
    await expect(london).toContainText(lang ? "Données non publiées" : "Not published due to data limitations");
    await expect(electricians.locator('[data-outlook-region="ER3560"]')).toContainText(lang ? "Modérées" : "Moderate");
    await expect(electricians).toContainText(lang ? "59 000" : "59,000");
    await expect(page.locator("#labour-sources a[href*=open][href*=dataset]")).toHaveCount(6);
    for (const width of [320, 375, 768, 1280, 1920, 2560]) {
      await page.setViewportSize({ width, height: 900 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), width + "px").toBeTruthy();
    }
  });

  test("Ontario trade group history is accessible without scripts " + (lang || "en"), async ({ browser }) => {
    const context = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 375, height: 800 } });
    const page = await context.newPage();
    try {
      await page.goto(lang + "/postsecondary/trades/");
      await expect(page.locator("main #trade-309a")).toContainText("309A");
      await expect(page.locator("details.labour-detail")).toHaveCount(26);
      const group = page.locator("#trade-group-6");
      await expect(group.locator("tbody tr")).toHaveCount(6);
      await expect(group.locator("tbody tr").last()).toContainText(lang ? "23 883" : "23,883");
      await expect(group.locator("tbody tr").last()).toContainText(lang ? "1 839" : "1,839");
      await expect(page.locator("#trade-309a a[href*='skilledtradesontario.ca/trade-information']")).toBeVisible();
      await expect(page.locator("#school-pathways a[href*='apprenticeship-program'], #school-pathways a[href*='apprentissage-pour-les-jeunes']")).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
    } finally {
      await context.close();
    }
  });
}
