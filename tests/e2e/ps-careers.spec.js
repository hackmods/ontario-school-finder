// The ten careers added December 21, 2026: requirements with a source each, pay, and college programs in the field.
import { test, expect } from "@playwright/test";
import fs from "node:fs";

const { careers } = JSON.parse(fs.readFileSync("site/post-secondary/careers.json", "utf8"));
const HUB = "/postsecondary/careers/";

for (const lang of ["", "/fr"]) {
  test("the careers index lists all twelve, A to Z " + (lang || "en"), async ({ page }) => {
    await page.goto(lang + HUB);
    const names = await page.locator("a.ps-route h2").allInnerTexts();
    expect(names.length).toBe(12);
    expect(names.map((n) => n.trim())).toEqual([...names].map((n) => n.trim()).sort((a, b) => a.localeCompare(b, lang ? "fr" : "en")));
  });

  test("each career shows sourced requirements, pay and programs " + (lang || "en"), async ({ page }) => {
    for (const c of careers) {
      await page.goto(lang + HUB + c.id + "/");
      await expect(page.locator("[data-requirements] li"), c.id).toHaveCount(c.facts.length);
      expect(await page.locator("[data-requirements] li a").evaluateAll((a) => a.map((x) => x.href)), c.id).toEqual(c.facts.map((f) => f.url));
      await expect(page.locator("[data-career-pay] dd").first(), c.id).toContainText(/\d/);
      expect(await page.locator("[data-career-colleges] li a").count(), c.id).toBeGreaterThan(3);
    }
  });
}

test("a career's program links back to the career, and pay opens its own section", async ({ page }) => {
  await page.goto(HUB + "personal-support-worker/");
  await page.locator("[data-career-colleges] li a").first().click();
  await page.locator('main a[href="' + HUB + 'personal-support-worker/"]').click();
  await page.locator('a[href$="#noc-33102"]').first().click();
  await expect(page.locator("#noc-33102 h2")).toBeInViewport();
});
