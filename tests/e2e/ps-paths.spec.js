const { test, expect } = require("@playwright/test");
const data = require("../../site/post-secondary/sector-history.json");

for (const lang of ["", "/fr"]) {
  const base = lang + "/postsecondary/";
  const career = base + "careers/";
  const other = base + "other-pathways/";
  const widths = [320, 375, 768, 1280, 1920, 2560];
  async function fits(page) {
    await page.evaluate(() => document.fonts.ready);
    for (const width of widths) {
      await page.setViewportSize({ width, height: 900 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), width + "px").toBe(true);
    }
  }
  test("pathway evidence and reverse links " + (lang || "en"), async ({ page }) => {
    await page.goto(base);
    await page.locator('main a[href="' + career + '"]').click();
    await fits(page);
    await page.locator('main a[href="' + career + 'practical-nursing/"]').click();
    const rows = page.locator("[data-example]");
    await expect(rows).toHaveCount(3);
    await expect(page.locator("[data-observation]")).toContainText(lang ? "61,1" : "61.1");
    await expect(page.locator("main a[href*='cno.org']")).toHaveCount(4);
    await fits(page);
    await page.locator("[data-example='approval-003574'] h3 a").click();
    await expect(page.locator('main a[href="' + career + 'practical-nursing/"]')).toBeVisible();
    await page.goto(lang + "/colleges-universities/programs/approval-003525/");
    await expect(page.locator('main a[href="' + career + 'practical-nursing/"]')).toHaveCount(0);
    await page.goto(career + "electrician/");
    await expect(rows).toHaveCount(3);
    await expect(page.locator("[data-observation]")).toContainText(lang ? "49,8" : "49.8");
    await expect(page.locator("[data-observation] dd").last()).not.toContainText("%");
    await fits(page);
    await page.locator('a[href$="#noc-72200"]').click();
    await expect(page.locator("#noc-72200")).toBeVisible();
  });

  test("separate sectors and historical campus lookup " + (lang || "en"), async ({ page }) => {
    await page.goto(other);
    await fits(page);
    await page.locator('a[href="' + other + 'indigenous-institutes/"]').click();
    await expect(page.locator("[data-institutes] article")).toHaveCount(9);
    await expect(page.locator("[data-institutes] li")).toHaveCount(data.programs.length);
    await page.locator("[data-institutes] details").evaluateAll(list => list.forEach(el => el.open = true));
    await fits(page);
    await page.goto(other + "career-colleges/");
    await expect(page.locator("[data-sector-rates] dd")).toHaveCount(6);
    await expect(page.locator("[data-sector-rates] dd").first()).toContainText("76");
    const input = page.locator("#archive-query");
    await input.fill("101148");
    await expect(page.locator("#archive-list li:visible")).toHaveCount(1);
    await expect(page.locator("#archive-list li:visible")).toContainText("HANNON");
    await fits(page);
    await input.fill("not-a-campus-zz");
    await expect(page.locator("#archive-count")).toHaveText("0");
    await page.locator("#archive-clear").click();
    await expect(input).toBeFocused();
    await expect(page.locator("#archive-count")).toHaveText(String(data.campuses.length));
    await expect(page.locator("#archive-list [open]")).toHaveCount(0);
  });

  test("pathways without scripts " + (lang || "en"), async ({ browser }) => {
    const page = await browser.newPage({ javaScriptEnabled: false });
    await page.goto(other + "career-colleges/");
    await expect(page.locator(".archive-controls")).toBeHidden();
    await expect(page.locator("#archive-list li")).toHaveCount(data.campuses.length);
    await page.locator("#archive-list summary").first().click();
    await expect(page.locator("#archive-list li").first()).toBeVisible();
    await page.goto(career + "practical-nursing/");
    await expect(page.locator("[data-example]").first()).toBeVisible();
    await page.close();
  });
}
