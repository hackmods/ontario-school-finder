import { test, expect } from "@playwright/test";

// Results arrive after the page shows. The room for them is held ([data-wait] in app.css), so what's already on screen stays put.
// Every script and data file is slowed here, so a page that relied on a fast connection fails.
const PAGES = ["/search/", "/search/?q=nursing", "/search/?q=toronto", "/compare/", "/compare/?ids=011517,456110", "/shortlist/", "/colleges-universities/programs/",
  "/postsecondary/universities/programs/", "/postsecondary/intakes/", "/postsecondary/compare/", "/college/niagara-college/", "/school/011517/"];

for (const [width, height] of [[375, 812], [1280, 900]]) {
  for (const path of PAGES) {
    test(`${path} holds still while it loads at ${width}`, async ({ page }) => {
      await page.setViewportSize({ width, height });
      await page.addInitScript(() => {
        window.shift = 0;
        new PerformanceObserver((list) => { for (const e of list.getEntries()) if (!e.hadRecentInput) window.shift += e.value; }).observe({ type: "layout-shift", buffered: true });
      });
      const slow = async (route) => { await new Promise((r) => setTimeout(r, 150)); await route.continue().catch(() => {}); };
      await page.route(/\/static\/js\/(?!theme)|\/data\//, slow);
      await page.goto(path);
      await expect(page.locator("[data-wait]")).toHaveCount(0); // the results came, or a message did
      await page.waitForTimeout(400);
      expect(await page.evaluate(() => window.shift)).toBeLessThan(0.05);
    });
  }
}

test("a list that doesn't load says so and lets go of its room", async ({ page }) => {
  for (const [path, data] of [["/colleges-universities/programs/", "**/data/college-programs-index.json*"], ["/postsecondary/universities/programs/", "**/data/degree-programs-index.json*"], ["/postsecondary/intakes/", "**/data/college-intakes-index.json*"]]) {
    await page.route(data, (route) => route.abort());
    await page.goto(path);
    await expect(page.locator(".pg-count")).toContainText("didn’t load");
    await expect(page.locator("[data-wait]")).toHaveCount(0);
  }
});

test.describe("without JavaScript", () => {
  test.use({ javaScriptEnabled: false });
  test("no empty room is held", async ({ page }) => {
    await page.goto("/colleges-universities/programs/");
    expect(await page.locator("[data-wait]").evaluate((el) => getComputedStyle(el).minHeight)).toBe("0px");
    await expect(page.locator("form[data-pg-form]")).toBeHidden();
  });
});

test("a short page's footer reaches the bottom of a tall screen", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 1600 });
  for (const path of ["/search/", "/shortlist/", "/corrections/"]) {
    await page.goto(path);
    await expect(page.locator("[data-wait]")).toHaveCount(0);
    const gap = await page.evaluate(() => innerHeight + scrollY - document.querySelector(".site-footer").getBoundingClientRect().bottom - scrollY);
    expect(gap).toBeLessThan(2);
  }
});

test("a wide table still fades at its edge and can be reached by keyboard", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/school/011517/");
  // one inside a closed panel is measured when the panel opens
  const panel = page.locator("#results details").filter({ has: page.locator(".table-wrap") }).last();
  await panel.locator("summary").first().click();
  const wide = page.locator('.table-wrap[tabindex="0"]').first();
  await expect(wide).toHaveClass(/fade-r/);
  await expect(wide).toHaveAttribute("role", "region");
  await wide.evaluate((el) => { el.scrollLeft = el.scrollWidth; });
  await expect(wide).not.toHaveClass(/fade-r/);
});
