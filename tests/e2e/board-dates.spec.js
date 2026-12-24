const { test, expect } = require("@playwright/test");

for (const [prefix, opens] of [["", "Opens January 5, 2027."], ["/fr", "Ouverture le 5 janvier 2027."]]) {
  test(`kindergarten guide: find a board, filter, no sideways scroll ${prefix || "/en"}`, async ({ page }) => {
    await page.goto(`${prefix}/guides/kindergarten-registration-by-board/`);
    const rows = page.locator(".kg-table tbody tr");
    expect(await rows.count()).toBeGreaterThan(24);
    await expect(rows.filter({ hasText: "Durham DSB" })).toContainText(opens);
    for (const width of [375, 768, 1280, 1920, 2560]) {
      await page.setViewportSize({ width, height: 850 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), String(width)).toBe(true);
    }
    await page.locator("#kg-board").fill("Durham Catholic");
    await expect(page.locator(".kg-table tbody tr:visible")).toHaveCount(1);
    for (const words of ["Durham District School Board", "ddsb"]) { // the full name and its letters find the short name
      await page.locator("#kg-board").fill(words);
      await expect(rows.filter({ hasText: "Durham DSB" })).toBeVisible();
      await expect(rows.filter({ hasText: "Niagara" }).first()).toBeHidden();
    }
    await page.locator("#kg-board").fill("");
    await page.locator('[data-filter-chips] [data-value="open"]').click();
    const shown = await page.locator(".kg-table tbody tr:visible").count();
    expect(shown).toBeGreaterThan(5);
    expect(shown).toBeLessThan(await rows.count());
  });

  test(`a school page gives the board's support office and dates ${prefix || "/en"}`, async ({ page }) => {
    await page.goto(`${prefix}/board/B66060/`);
    const office = page.locator(".support-office");
    await expect(office.locator('a[href="tel:+18338578408"]')).toHaveCount(1);
    await expect(office.locator('a[href="mailto:supportoffice@ddsb.ca"]')).toHaveCount(1);
    await expect(page.locator("#key-dates")).toContainText(opens);
  });
}
