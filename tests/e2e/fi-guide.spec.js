const { test, expect } = require("@playwright/test");

for (const prefix of ["", "/fr"]) {
  const url = prefix + "/guides/french-immersion-by-board/";
  const lang = prefix ? "fr" : "en";

  test(`Immersion board lookup, grade filtering and narrow layouts (${lang})`, async ({ page }) => {
    await page.goto(url);
    const input = page.locator("#fi-board");
    const rows = page.locator(".fi-table tbody tr");
    await expect(input).toBeVisible();
    const grades = await rows.evaluateAll((items) => items.map((el) => el.dataset.filterTags.split(" ")));
    const counts = (await page.locator("main .stat-strip b").allInnerTexts()).map(Number);
    expect(counts[0]).toBe(grades.length);
    expect(counts[1]).toBe(grades.filter((g) => g.length > 1).length);
    for (const width of [375, 390, 640, 760, 768, 1280, 1920, 2560]) {
      await page.setViewportSize({ width, height: 850 });
      expect(await page.evaluate(() => {
        const box = document.querySelector(".fi-wrap");
        return document.documentElement.scrollWidth <= innerWidth && box.scrollWidth <= box.clientWidth + 1;
      }), String(width)).toBe(true);
      if (width === 390 || width === 1280) {
        await page.evaluate(() => document.fonts.ready);
        await page.screenshot({ path: `evidence/fi-guide-${lang}-${width}.png` });
      }
    }
    await page.setViewportSize({ width: 390, height: 850 });
    const bluewater = rows.filter({ hasText: "Bluewater" });
    await input.fill("Bluewater");
    await expect(page.locator(".fi-table tbody tr:visible")).toHaveCount(1);
    for (const code of (await bluewater.getAttribute("data-filter-tags")).split(" ")) {
      await page.locator(`button[data-value="${code}"]`).click();
      await expect(bluewater).toBeVisible();
    }
    await input.press("Escape");
    await page.locator('button[data-value="2"]').click();
    await expect(page.locator(".fi-table tbody tr:visible")).toHaveCount(grades.filter((g) => g.includes("2")).length);
    await input.fill("Halton DSB");
    await expect(page.locator(".fi-table tbody tr:visible")).toHaveCount(1);
    await expect(page.locator(".fi-table tbody tr:visible td a")).toHaveAttribute("href", /^https:\/\/www\.hdsb\.ca\//);
    await page.locator('button[data-value=""]').click();
    await input.fill("Toronto DSB");
    await expect(page.locator("#not-read")).toBeVisible();
    await input.fill("zzzzzzzzzz");
    await expect(page.locator("[data-filter-status]")).toHaveText(lang === "fr" ? /Aucun conseil/ : /No board/);
    await input.press("Escape");
    await expect(page.locator(".fi-table tbody tr:visible")).toHaveCount(grades.length);
    await page.locator('.fi-table [data-sort="num"] button').click();
    const sorted = await rows.evaluateAll((items) => items.map((row) => Number(row.cells[1].dataset.v)));
    expect(sorted).toEqual([...sorted].sort((a, b) => b - a));
  });

  test(`Immersion records and original section links work without JavaScript (${lang})`, async ({ browser, baseURL }) => {
    const page = await browser.newPage({ javaScriptEnabled: false, baseURL, viewport: { width: 375, height: 800 } });
    await page.goto(url);
    await expect(page.locator("#fi-board")).toBeHidden();
    for (const id of ["table", "what", "school", "no-grade", "not-read", "sources"]) {
      await expect(page.locator("#" + id)).toBeVisible();
    }
    await expect(page.locator(".fi-table tbody tr").last().locator("th a")).toBeVisible();
    await page.close();
  });
}
