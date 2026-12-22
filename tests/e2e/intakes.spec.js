const { test, expect } = require("@playwright/test");

const root = "/postsecondary/";
const field = root + "universities/fields/11/";
const niagara = "#niagara-0411-2027-09";
const waterloo = "#waterloo-wcs-2027-09";
const today = new Intl.DateTimeFormat("sv-SE", { timeZone: "America/Toronto" }).format(new Date());

for (const prefix of ["", "/fr"]) {
  test("verified intakes, university subject pairs and scoped reminders " + (prefix || "en"), async ({ page }) => {
    test.skip(today > "2027-01-15", "The build retires the first application milestone after this day.");
    await page.clock.setFixedTime(new Date("2026-12-17T17:00:00Z"));
    await page.goto(prefix + "/colleges-universities/programs/approval-003514/");
    await expect(page.locator(".ps-split .card h2")).toBeVisible();
    await expect(page.locator('a[href$="/intakes/' + niagara + '"]')).toBeVisible();
    await expect(page.locator('a[href*="?offering=niagara-0411"]')).toBeVisible();
    await page.goto(prefix + field);
    const pair = page.locator("#university-of-waterloo");
    await pair.locator("button[data-ps-save]").click();
    await pair.locator('a[href*="/intakes/"]').click();
    await expect(page.locator(waterloo)).toContainText("WCS");
    await expect(page.locator(niagara)).toContainText("0411");
    await expect(page.locator(niagara + " [data-current]")).toBeVisible();
    await expect(page.locator(waterloo + " [data-current]")).toContainText(prefix ? "confirmer" : "unconfirmed");
    for (const width of [375, 768, 1280, 1920, 2560]) {
      await page.setViewportSize({ width, height: 910 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1);
      if (width >= 1280) {
        for (const locator of [".ps-record", "h3:first-of-type", ".ps-save"]) {
          const y = await page.locator(".intake-list " + locator).evaluateAll((rows) =>
            rows.map((el) => el.getBoundingClientRect().top));
          expect(Math.abs(y[0] - y[1])).toBeLessThanOrEqual(1);
        }
      }
      if (width === (prefix ? 375 : 1280)) {
        await page.evaluate(() => window.scrollTo(0, 0));
        await page.locator(".intake-list").screenshot({ path: "evidence/intakes-" + width + ".png" });
      }
    }
    for (const card of [waterloo, niagara]) await page.locator(card + " [data-ps-save]").click();
    await page.locator(niagara + ' a[href*="/dates/"]').click();
    await expect(page.locator("[data-offering-note]")).toContainText("Computer Programming");
    await expect(page.locator("[data-event]")).toHaveCount(3);
    await expect(page.locator('[data-group="competitive"]')).toHaveCount(0);
    await page.locator("[data-dates-reset]").click();
    await expect(page.locator("[data-offering-note]")).toBeHidden();
    await page.goto(prefix + root + "shortlist/");
    await expect(page.locator("[data-choice-sector]")).toHaveCount(3);
    await expect(page.locator('[data-choice^="field:"]')).toContainText("Waterloo");
    const cs = page.locator('[data-choice^="intake:waterloo"]');
    await expect(cs.locator("time")).toHaveCount(6);
    await expect(cs.locator('time[datetime="2027-01-15"]')).toHaveCount(1);
    await expect(page.locator('[data-choice^="intake:niagara"] time')).toHaveCount(3);
    await page.emulateMedia({ media: "print" });
    const appendix = page.locator("[data-report-dates]");
    await expect(appendix.locator('time[datetime="2027-01-15"]')).toHaveCount(1);
    await expect(appendix.locator("time")).toHaveCount(9);
    await expect(appendix.locator(".plan-reminder").first()).toContainText("Computer Science");
    await expect(appendix.locator(".plan-reminder").first()).toBeVisible();
    await expect(appendix).toContainText("Computer Science");
    await page.emulateMedia({ media: "screen" });
    // months later the status still shows, always with the date it was checked
    await page.clock.setFixedTime(new Date("2027-08-31T17:00:00Z"));
    await page.goto(prefix + root + "intakes/");
    await expect(page.locator("[data-current]:visible")).toHaveCount(2);
    for (const status of await page.locator("[data-current]").allTextContents()) expect(status).toMatch(/20\d\d/);
    // it goes once the term starts
    await page.clock.setFixedTime(new Date("2027-09-01T05:00:00Z"));
    await page.goto(prefix + root + "intakes/");
    await expect(page.locator("[data-current]:visible")).toHaveCount(0);
    await expect(page.locator(".intake-list [data-ps-save]:enabled")).toHaveCount(0);
    await page.goto(prefix + root + "shortlist/");
    await expect(page.locator('[data-choice^="intake:"] [data-ps-remove]')).toHaveCount(2);
    await expect(page.locator('[data-choice^="intake:"] time')).toHaveCount(0);
  });

  test("date coverage drops expired sources " + (prefix || "en"), async ({ page }) => {
    await page.goto(prefix + root + "dates/?offering=withdrawn");
    await expect(page.locator("[data-plan-controls]")).toBeVisible();
    await expect(page.locator("[data-event]")).toHaveCount(0);
    await expect(page.locator("[data-ics]")).toBeHidden();
    await page.goto(prefix + root + "coverage/");
    for (const width of [375, 768, 1280, 1920, 2560]) {
      await page.setViewportSize({ width, height: 910 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1);
    }
    await page.clock.setFixedTime(new Date("2099-06-02T17:00:00Z"));
    await page.reload();
    await expect(page.locator("[data-coverage-dates]")).toBeHidden();
    await expect(page.locator("[data-expired]")).toBeVisible();
  });
}
