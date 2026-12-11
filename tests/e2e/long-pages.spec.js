// Long pages from the audit of 2026-12-10 (docs/plans/site-audit-2026-12.md, step 11: B3, B4).
const { test, expect } = require("@playwright/test");

test.describe("1920x1080", () => {
  test.use({ viewport: { width: 1920, height: 1080 } });

  test("B3: How it works is under 9,000 px, and a link to a section opens it", async ({ page }) => {
    await page.goto("/methodology/");
    const h = await page.evaluate(() => document.documentElement.scrollHeight);
    expect(h).toBeLessThan(9000);
    await page.locator('.subnav a[href="#boundaries"]').click();
    await expect(page.locator("#boundaries")).toHaveAttribute("open", "");
    await expect(page.locator("#boundaries p").first()).toBeVisible();
  });

  test("B3: sources are grouped by licence, and the chips jump to each group", async ({ page }) => {
    await page.goto("/methodology/");
    const chips = page.locator(".lic-chips a");
    expect(await chips.count()).toBeGreaterThan(2);
    const groups = page.locator("details.lic-group");
    expect(await groups.count()).toBe(await chips.count());
    const last = chips.last();
    const target = (await last.getAttribute("href")).slice(1);
    await last.click();
    await expect(page.locator(`#${target}`)).toHaveAttribute("open", "");
  });

  test("B3: a link to one dataset opens its group", async ({ page }) => {
    await page.goto("/methodology/#dataset-osap_default");
    await expect(page.locator("#dataset-osap_default")).toBeVisible();
  });

  test("B4: the private and First Nation notes are three short labelled lines", async ({ page }) => {
    for (const [path, first] of [["/private-schools/", "What’s here."], ["/first-nation-schools/", "What these are."]]) {
      await page.goto(path);
      const note = page.locator(".note-lines").first();
      await expect(note.locator("p")).toHaveCount(3);
      await expect(note.locator("p").first()).toContainText(first);
      const box = await note.boundingBox();
      expect(box.height, `${path}: note height (the private note was 325 px)`).toBeLessThan(240);
    }
  });
});
