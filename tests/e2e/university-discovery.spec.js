const { test, expect } = require("@playwright/test");
const data = require("../../site/data/post-secondary.json");
const universities = data.institutions.filter((i) => i.type === "university");
const root = "/postsecondary/universities/";
const records = universities.flatMap((u) => u.non_degree);
const code = "14";
const matches = universities.filter((u) => u.detail?.fields.some((f) => f.code === code && f.n > 0));
const school = matches.find((u) => u.id === "university-of-waterloo");

for (const lang of ["", "/fr"]) {
  const index = lang + root;
  const field = index + "fields/" + code + "/";
  const classified = index + "non-degree/";
  test("Browse university fields and check official links " + (lang || "en"), async ({ page }) => {
    await page.goto(index);
    await expect(page.locator("[data-university]")).toHaveCount(universities.length);
    await expect(page.locator('a[href$="/fields/89/"]')).toHaveCount(0);
    // a university in the non-degree list links to its records; the others say nothing about it
    await expect(page.locator('[data-university] a[href*="' + classified + '#"]')).toHaveCount(universities.filter((u) => u.non_degree.length).length);
    await expect(page.locator("main")).not.toContainText(lang ? "Absente de la liste" : "Outside the non-degree list");
    await page.locator("#field-q").fill("genie");
    await expect(page.locator('main a[href="' + field + '"]')).toBeVisible();
    await expect(page.locator('.pg-results li[hidden]').first()).toBeAttached();
    await page.locator('main a[href="' + field + '"]').click();
    await expect(page.locator("[data-university]")).toHaveCount(matches.length);
    for (const uni of matches) {
      const row = uni.detail.fields.find((f) => f.code === code);
      const value = page.locator('[data-university="' + uni.id + '"] [data-level-count=""] .tnum');
      const text = (await value.innerText()).replace(/[\s,]/g, "");
      expect(text).toContain(String(row.n) + (lang ? "étudiantsen" : "studentsin") + uni.detail.year);
      expect(/^(Aumoins|Atleast)/.test(text)).toBe(row.note === "at_least");
      await expect(value).toHaveAttribute("href", /^https?:\/\//);
    }
    await page.locator("#university-q").fill("unmatched-student-query");
    await expect(page.locator("[data-university]:visible")).toHaveCount(0);
    await expect(page.locator("#institutions [data-filter-status]")).not.toBeEmpty();
    await page.locator("#university-q").fill("waterloo");
    const card = page.locator("[data-university]:visible");
    await expect(card).toHaveCount(1);
    await expect(card).toContainText(school.detail.year);
    for (const url of [school.academic_resource.url, school.admissions_url]) {
      await expect(card.locator('a[href="' + url + '"]')).toBeVisible();
    }
    await card.locator("h3 a").click();
    await expect(page.locator('#admissions a[href="' + school.academic_resource.url + '"]')).toBeVisible();
    await expect(page.locator('#study a[href="' + field + '"]')).toHaveCount(1);
  });

  test("University classifications stay separate from enrolment " + (lang || "en"), async ({ page }) => {
    await page.goto(index);
    await page.locator('.page-head a[href="' + classified + '"]').click();
    await expect(page.locator("[data-record]")).toHaveCount(records.length);
    await page.locator("#program-q").fill("03.0103");
    const card = page.locator("[data-record]:visible");
    await expect(card).toHaveCount(1);
    await expect(card).toHaveAttribute("data-record", "nipissing-university/NU-01");
    await expect(card).toContainText(lang ? "Études de l'environnement" : "Environmental studies");
    await expect(card.locator("a")).toContainText("2025");
    await expect(page.locator("[data-filter-group]:visible")).toHaveCount(1);
    await page.locator("#program-q").press("Escape");
    await expect(page.locator("[data-record]:visible")).toHaveCount(records.length);
  });

  test("University pages fit all supported widths " + (lang || "en"), async ({ page }) => {
    for (const path of [index, field, classified]) {
      await page.goto(path);
      await page.evaluate(() => document.fonts.ready);
      for (const width of [375, 768, 1280, 1920, 2560]) {
        await page.setViewportSize({ width, height: 830 });
        const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
        expect(overflow, path + " at " + width).toBeLessThanOrEqual(1);
        if (width === (lang ? 375 : 1280) && path === index) {
          await page.screenshot({ path: "evidence/university-discovery-" + width + ".png" });
        }
      }
    }
  });

  test("University discovery without scripts " + (lang || "en"), async ({ browser, baseURL }) => {
    const page = await browser.newPage({ javaScriptEnabled: false, baseURL });
    await page.goto(lang + "/postsecondary/");
    await page.locator('main a[href="' + index + '"]').first().click();
    await expect(page.locator("#field-q")).toBeHidden();
    await page.locator('main a[href="' + field + '"]').click();
    await expect(page.locator("[data-university]")).toHaveCount(matches.length);
    await page.goto(index);
    await page.locator('[data-university="nipissing-university"] a[href$="#nipissing-university"]').click();
    await expect(page.locator("#nipissing-university [data-record]")).toHaveCount(1);
    await expect(page.locator("#program-q")).toBeHidden();
    await page.close();
  });
}
