// Live check 2026-12-19: the map's filter buttons show before the script that runs them has loaded, and a press in that
// gap was lost (it failed the SHSM link test once on the live French map). These tests hold the script back on purpose.
const { test, expect } = require("@playwright/test");

// opens the page with /static/js/explore.js waiting; call the returned function to let it through
async function openEarly(page, path) {
  let release;
  const held = new Promise((r) => (release = r));
  await page.route(/\/static\/js\/explore\.js/, async (route) => {
    await held;
    await route.continue();
  });
  await page.goto(path, { waitUntil: "commit" });
  await expect(page.locator(".site-footer")).toBeAttached(); // the whole page is there, only its script isn't
  return release;
}

for (const pre of ["", "/fr"]) {
  test(`${pre || "/en"}: map filters pressed before the map's script loads still count, the last press in each group`, async ({ page }) => {
    const release = await openEarly(page, `${pre}/map/`);
    const prog = (k) => page.locator(`[data-prog="${k}"]`);
    await page.locator('[data-level="S"]').click();
    await prog("ap").click();
    await prog("sh").focus();
    await page.keyboard.press("Enter");
    await expect(prog("all")).toHaveAttribute("aria-pressed", "true"); // nothing has run yet
    release();
    await expect(prog("sh")).toHaveAttribute("aria-pressed", "true");
    await expect(prog("sh")).toBeFocused();
    await expect(page.locator('[data-level="S"]')).toHaveAttribute("aria-pressed", "true");
    await expect(page.locator('[data-prog-filter] [aria-pressed="true"]')).toHaveCount(1);
    await expect(page.locator('[data-level-filter] [aria-pressed="true"]')).toHaveCount(1);
    await expect(page.locator(`[data-about="sh"] a[href="${pre}/guides/shsm/"]`)).toBeVisible();
    await expect(page.locator("[data-map-count]")).toContainText(pre ? "MHS" : "SHSM");
    // and the buttons work as usual afterwards
    await prog("ib").click();
    await expect(prog("ib")).toHaveAttribute("aria-pressed", "true");
    await expect(page.locator("[data-pressed]")).toHaveCount(0);
  });
}

test("an early press wins over the program in the link, and the link still works without one", async ({ page }) => {
  const release = await openEarly(page, "/map/?prog=ap");
  await page.locator('[data-prog="sh"]').click();
  release();
  await expect(page.locator('[data-prog="sh"]')).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator('[data-prog="ap"]')).toHaveAttribute("aria-pressed", "false");
  await page.goto("/map/?prog=ap");
  await expect(page.locator('[data-prog="ap"]')).toHaveAttribute("aria-pressed", "true");
});

test("an area chosen before the map's script loads is drawn when the map is ready", async ({ page }) => {
  const release = await openEarly(page, "/map/");
  await page.locator('input[name="area"][value="nearest"]').check();
  const drawn = page.waitForResponse((r) => r.url().includes("/data/geo/nearest-"), { timeout: 30_000 });
  release();
  expect((await drawn).status()).toBe(200);
  await expect(page.locator("#area-system")).toBeVisible();
});
