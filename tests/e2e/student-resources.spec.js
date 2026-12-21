const { test, expect } = require("@playwright/test");
const inventory = require("../../site/post-secondary/student-resources.json");
const { institutions } = require("../../site/data/post-secondary.json");

const idsFor = topic => institutions.filter(i =>
  (topic === "fees" && i.fees?.intl_url) || inventory.some(r => r.id === i.id && r.kind === topic)
).map(i => i.id).sort();

for (const lang of ["", "/fr"]) {
  const hub = lang + "/postsecondary/";
  for (const directory of ["supports", "international"]) {
    test(`${directory} links, filters and column alignment ${lang || "en"}`, async ({ page }) => {
      await page.goto(hub);
      await page.locator(`main a[href="${hub}${directory}/"]`).first().click();
      const rows = page.locator(".student-row:visible");
      const topic = page.locator("#resource-topic");
      await expect(rows).toHaveCount(institutions.length);
      await expect(topic).toBeVisible();
      await page.evaluate(() => document.fonts.ready);
      for (const width of [320, 375, 720, 768, 1100, 1280, 1920, 2560]) {
        await page.setViewportSize({ width, height: 940 });
        expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
        if (directory === "international" && width >= 1000) {
          const edges = await rows.locator(".student-history strong").evaluateAll(
            els => els.map(el => el.getBoundingClientRect().right));
          expect(Math.max(...edges) - Math.min(...edges)).toBeLessThan(1);
        }
        const clipped = await page.locator(".student-filters select").evaluateAll(selects => {
          const ctx = document.createElement("canvas").getContext("2d");
          return selects.flatMap(select => {
            const style = getComputedStyle(select);
            ctx.font = style.fontSize + " " + style.fontFamily;
            const space = select.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight) - 18;
            return [...select.options].map(o => o.text).filter(text => ctx.measureText(text).width > space);
          });
        });
        expect(clipped, width + "px").toEqual([]);
        if (width === (lang ? 375 : 1280)) {
          await page.screenshot({ path: `evidence/${directory}-${width}.png` });
        }
      }
      for (const value of await topic.locator("option").evaluateAll(opts => opts.map(o => o.value).filter(Boolean))) {
        await topic.selectOption(value);
        expect(await rows.evaluateAll(els => els.map(el => el.id).sort())).toEqual(idsFor(value));
        await expect(rows.locator("[data-topic]:visible a")).toHaveCount(idsFor(value).length);
      }
      await page.locator("#resource-reset").click();
      await page.locator("#resource-search").fill("boreal");
      await expect(rows).toHaveCount(1);
      await expect(rows).toHaveAttribute("id", "college-boreal");
      const jump = page.locator('[href="#resource-results"]');
      await jump.click();
      await expect(rows.first()).toBeInViewport();
      await page.locator("#resource-sector").selectOption("university");
      await expect(jump).toBeHidden();
      await expect(rows).toHaveCount(0);
      await expect(page.locator("[data-matches]")).toContainText(lang ? "Aucun" : "No matches");
      await page.locator("#resource-reset").click();
      await expect(rows).toHaveCount(institutions.length);
      if (directory === "supports") {
        await expect(page.locator("#humber-college")).toContainText(lang ? "Aucun lien" : "No campus");
        await expect(page.locator("#humber-college .student-site")).toBeVisible();
      } else {
        await expect(page.locator("#nipissing-university strong")).toContainText(lang ? "au moins" : "at least");
        await expect(page.locator("#nosm-university strong")).toContainText(lang ? "moins de 10" : "fewer than 10");
        await expect(page.locator("#humber-college [data-topic=international] a")).toContainText(lang ? "générales" : "General");
        await expect(page.locator("#niagara-college .student-history a")).toHaveAttribute("href", lang + "/college/niagara-college/#students");
      }
      await page.locator("#niagara-college h3 a").click();
      const section = directory === "supports" ? "#student-support" : "#international";
      await expect(page).toHaveURL(lang + "/college/niagara-college/" + section);
      await expect(page.locator(section + " .student-link").first()).toBeVisible();
    });
  }

  test(`guidance, profiles and coverage without JavaScript ${lang || "en"}`, async ({ browser }) => {
    const page = await browser.newPage({ javaScriptEnabled: false });
    for (const path of ["supports", "international"]) {
      await page.goto(hub + path + "/");
      await expect(page.locator(".student-filters")).toBeHidden();
      await expect(page.locator(".student-row:visible")).toHaveCount(institutions.length);
      await page.locator(".student-tips summary").click();
      for (const key of path === "international" ? ["dli", "field", "permit"] : ["guide", "indigenous", "french"]) {
        const kind = key === "guide" ? key : key + (lang ? "-fr" : "-en");
        const url = inventory.find(r => r.id === "common" && r.kind === kind).url;
        await expect(page.locator(`.student-tips a[href="${url}"]`)).toBeVisible();
      }
    }
    await page.goto(hub + "coverage/");
    await expect(page.locator("[data-resource-coverage] tbody tr")).toHaveCount(11);
    await page.close();
  });
}
