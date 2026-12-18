const { test, expect } = require("@playwright/test");

for (const lang of ["", "/fr"]) {
  test(`Partner pathways guide and official links ${lang || "en"}`, async ({ page }) => {
    const hub = lang + "/postsecondary/";
    await page.goto(hub);
    await page.locator(`main a[href="${hub}partner-pathways/"]`).first().click();
    await expect(page).toHaveURL(hub + "partner-pathways/");
    for (const host of ["www.ontransfer.ca", "www.ontariocolleges.ca", "microlearnontario.ca", "learnonline.ecampusontario.ca"]) {
      await expect(page.locator(`main a[href="https://${host}/"]`)).toBeVisible();
    }
    await expect(page.locator(`main a[href="https://ouinfo.ca/${lang ? "fr/" : ""}"]`)).toBeVisible();
    await expect(page.locator("main")).not.toContainText("fixture");
    await expect(page.locator("main")).not.toContainText(".invalid");
    for (const width of [320, 375, 768, 1280, 1920, 2560]) {
      await page.setViewportSize({ width, height: 900 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    }
    const empty = page.locator("[data-partner-empty]");
    if (await empty.count()) {
      await expect(empty).toBeVisible();
      await expect(page.locator("[data-partner-available]")).toHaveCount(0);
    }
  });
}
test("partner pathway catalogues are accessible without JavaScript", async ({ browser }) => {
  const page = await browser.newPage({ javaScriptEnabled: false });
  try {
    for (const lang of ["", "/fr"]) {
      await page.goto(lang + "/postsecondary/partner-pathways/");
      await expect(page.locator('main a[href="https://www.ontransfer.ca/"]')).toBeVisible();
      await expect(page.locator('main a[href="https://microlearnontario.ca/"]')).toBeVisible();
      await expect(page.locator("main noscript .note")).toBeVisible();
    }
  } finally { await page.close(); }
});
test("partner availability filter drops stale rows and closed application windows", async ({ page }) => {
  await page.clock.install({ time: new Date("2026-12-19T04:59:45Z") });
  await page.route("**/postsecondary/partner-pathways/", async route => {
    const response = await route.fetch();
    let body = await response.text();
    const demo = `<div data-partner-group="offerings">
      <label hidden data-partner-filter><input type="checkbox" data-partner-available="offerings"> Open</label>
      <article data-partner-row hidden data-checked="2020-01-01" data-current="yes" data-valid="2026-12-18" data-agreement="2026-12-19" data-archive="yes" data-open-from="2020-01-01" data-open-to="2026-12-18" id="future"><span data-partner-current hidden>Current</span><span data-partner-recheck>Check again</span><span data-partner-open hidden>Open</span></article>
      <article data-partner-row hidden data-checked="2020-01-01" data-current="yes" data-valid="2020-01-01" data-agreement="2100-01-01" data-archive="yes" id="stale"><span data-partner-current hidden>Current</span><span data-partner-recheck>Check again</span></article>
      <article data-partner-row hidden data-checked="2020-01-01" data-current="yes" data-valid="2100-01-01" data-agreement="2100-01-01" data-archive="no" data-open-from="2000-01-01" data-open-to="2020-01-01" id="closed"><span data-partner-current hidden>Current</span><span data-partner-recheck>Check again</span><span data-partner-open hidden>Open</span></article>
      <article data-partner-row hidden data-checked="2020-01-01" data-current="yes" data-valid="2100-01-01" data-agreement="2020-01-01" data-archive="yes" id="revoked"><span data-partner-current hidden>Current</span><span data-partner-recheck>Check again</span></article>
      <p data-partner-none hidden>No matches</p>
    </div>`;
    // This browser-only DOM fixture is intercepted in the test and never generated publicly.
    body = body.replace("</main>", demo + "</main>");
    await route.fulfill({ response, body });
  });
  await page.goto("/postsecondary/partner-pathways/");
  await expect(page.locator("#future [data-partner-open]")).toBeVisible();
  await expect(page.locator("#stale [data-partner-current]")).toBeHidden();
  await expect(page.locator("#stale [data-partner-recheck]")).toBeVisible();
  await expect(page.locator("#closed [data-partner-open]")).toBeHidden();
  await expect(page.locator("#revoked")).toBeHidden();
  await page.locator("[data-partner-available='offerings']").last().check();
  await expect(page.locator("#future")).toBeVisible();
  await expect(page.locator("#stale")).toBeHidden();
  await expect(page.locator("#closed")).toBeHidden();
  // Ontario midnight passes without reloading. The stale link can remain only with archive rights.
  await page.clock.fastForward(31000);
  await expect(page.locator("#future")).toBeHidden();
  await expect(page.locator("[data-partner-none]").last()).toBeVisible();
  await page.locator("[data-partner-available='offerings']").last().uncheck();
  await expect(page.locator("#future")).toBeVisible();
  await expect(page.locator("#future [data-partner-open]")).toBeHidden();
  await expect(page.locator("#future [data-partner-current]")).toBeHidden();
  await expect(page.locator("#future [data-partner-recheck]")).toBeVisible();
  await page.clock.setFixedTime(new Date("2026-12-20T05:00:01Z"));
  await page.evaluate(() => window.dispatchEvent(new Event("pageshow")));
  await expect(page.locator("#future")).toBeHidden();
});
