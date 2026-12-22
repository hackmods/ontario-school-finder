const { test, expect } = require("@playwright/test");

for (const [prefix, opens] of [["", "Opens January 5, 2027."], ["/fr", "Ouverture le 5 janvier 2027."]]) {
  test(`kindergarten guide: find a board, filter, no sideways scroll ${prefix || "/en"}`, async ({ page }) => {
    await page.goto(`${prefix}/guides/kindergarten-registration-by-board/`);
    const rows = page.locator(".kg-table tbody tr");
    expect(await rows.count()).toBeGreaterThan(24);
    await expect(rows.filter({ hasText: "Durham District School Board" })).toContainText(opens);
    for (const width of [375, 768, 1280, 1920, 2560]) {
      await page.setViewportSize({ width, height: 850 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), String(width)).toBe(true);
    }
    await page.locator("#kg-board").fill("Durham Catholic");
    await expect(page.locator(".kg-table tbody tr:visible")).toHaveCount(1);
    await page.locator("#kg-board").fill("");
    await page.locator('[data-filter-chips] [data-value="open"]').click();
    const shown = await page.locator(".kg-table tbody tr:visible").count();
    expect(shown).toBeGreaterThan(5);
    expect(shown).toBeLessThan(await rows.count());
  });

  test(`a school page gives the board's support office and dates ${prefix || "/en"}`, async ({ page }) => {
    await page.goto(`${prefix}/board/b66060/`);
    const office = page.locator(".support-office");
    await expect(office.locator('a[href="tel:+18338578408"]')).toHaveCount(1);
    await expect(office.locator('a[href="mailto:supportoffice@ddsb.ca"]')).toHaveCount(1);
    await expect(page.locator("#key-dates")).toContainText(opens);
  });
}
