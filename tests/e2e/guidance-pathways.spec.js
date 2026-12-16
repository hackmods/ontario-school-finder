const { test, expect } = require("@playwright/test");

const SCHOOL = "/school/689726/";
const COMBINED = "/school/663048/";
const ELEMENTARY = "/school/000078/";
const GUIDE = "/guides/after-high-school/";

const resources = {
  en: ["specialist-high-skills-major", "ontario-youth-apprenticeship-program",
    "dual-credit-programs", "adult-learning-ontario-high-school-diploma"],
  fr: ["majeure-haute-specialisation", "programme-dapprentissage-pour-les-jeunes-de-lontario",
    "programmes-double-reconnaissance-de-credit", "apprentissage-des-adultes-diplome-detudes-secondaires-de-lontario"],
};

for (const lang of ["en", "fr"]) {
  const prefix = lang === "fr" ? "/fr" : "";
  test(`pathway resources are localized on secondary schools and the guide (${lang})`, async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    for (const path of [SCHOOL, GUIDE]) {
      await page.goto(prefix + path);
      const guidance = page.locator("#guidance-pathways");
      await expect(guidance).toBeVisible();
      for (const slug of resources[lang]) {
        await expect(guidance.locator(`a[href="https://www.ontario.ca${prefix}/page/${slug}"]`)).toBeVisible();
      }
      for (const route of ["dates", "shortlist"]) {
        await expect(guidance.locator(`a[href="${prefix}/postsecondary/${route}/"]`)).toBeVisible();
      }
      await expect(page.locator('main a[href="https://www.ontransfer.ca/"]')).toHaveCount(1);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    }
  });
}

test("a school identifies guidance resources separately from confirmed SHSM sectors", async ({ page }) => {
  await page.goto(SCHOOL);
  await expect(page.locator("#programs .shsm-list li").first()).toBeVisible();
  await expect(page.locator("#guidance-pathways")).toContainText("which options are available to you");
  await expect(page.locator("#guidance-pathways .shsm-list")).toHaveCount(0);
  await page.goto(COMBINED);
  await expect(page.locator("#guidance-pathways")).toBeVisible();
  await page.goto(ELEMENTARY);
  await expect(page.locator("#guidance-pathways")).toHaveCount(0);
});
