// Owner request 2026-12-19, after the map (map-early.spec.js): buttons on board, guide, home and search pages also show before the
// scripts that run them have loaded, and a press in that gap was lost. These tests hold those scripts back on purpose.
const { test, expect } = require("@playwright/test");

// opens the page with the named scripts waiting; call the returned function to let them through
async function openEarly(page, path, scripts) {
  let release;
  const held = new Promise((r) => (release = r));
  await page.route(new RegExp(`/static/js/(${scripts})\\.js`), async (route) => {
    await held;
    await route.continue();
  });
  await page.goto(path, { waitUntil: "commit" });
  await expect(page.locator(".site-footer")).toBeAttached(); // the whole page is there, only its scripts aren't
  return release;
}

// a column's sort values from top to bottom, without the empty ones (no figure: those rows always come last)
const column = (table, n) => table.locator("tbody tr").evaluateAll((rows, i) => rows.map((r) => r.cells[i].dataset.v ?? "").filter(Boolean), n);
const falling = (values) => values.map(Number).every((v, i, all) => !i || all[i - 1] >= v);

for (const pre of ["", "/fr"]) {
  const lang = pre || "/en";

  test(`${lang}: a board's level button and column heading pressed early still count`, async ({ page }) => {
    const release = await openEarly(page, `${pre}/board/B66150/`, "board|sort");
    const secondary = page.locator('[data-filter="secondary"]');
    const table = page.locator("table[data-sortable]").first();
    const heading = table.locator('thead th[data-sort="num"]').first();
    await page.locator("#table > summary").click(); // the table is folded away until opened, which needs no script
    await heading.locator("button").click();
    await page.locator('[data-filter="elementary"]').click();
    await secondary.focus();
    await page.keyboard.press("Enter");
    await expect(page.locator('[data-filter="all"]')).toHaveAttribute("aria-pressed", "true"); // nothing has run yet
    await expect(heading).not.toHaveAttribute("aria-sort", /./);
    release();
    await expect(secondary).toHaveAttribute("aria-pressed", "true");
    await expect(secondary).toBeFocused();
    await expect(page.locator('[data-filter][aria-pressed="true"]')).toHaveCount(1);
    await expect(page.locator('[data-filter-list] li[data-level="elementary"]:visible')).toHaveCount(0);
    expect(await page.locator('[data-filter-list] li[data-level="secondary"]:visible').count()).toBeGreaterThan(0);
    await expect(heading).toHaveAttribute("aria-sort", "descending"); // one press, as if the script had been there
    const figures = await column(table, await heading.evaluate((th) => th.cellIndex));
    expect(figures.length).toBeGreaterThan(3);
    expect(falling(figures)).toBe(true);
    await expect(page.locator("[data-pressed], [data-early]")).toHaveCount(0);
  });

  test(`${lang}: the AP and IB guide's program button and column heading pressed early still count`, async ({ page }) => {
    const release = await openEarly(page, `${pre}/guides/ap-ib-schools/`, "sort|filter");
    const ib = page.locator('[data-filter-chips] [data-value="ib"]');
    const table = page.locator('table[data-apib="public"]');
    const heading = table.locator('thead th[data-sort="num"]');
    await ib.click();
    await heading.locator("button").click();
    await expect(ib).toHaveAttribute("aria-pressed", "false");
    release();
    await expect(ib).toHaveAttribute("aria-pressed", "true");
    await expect(page.locator("[data-filter-status]")).not.toBeEmpty();
    const shown = await page.locator("[data-filter-item]:visible").evaluateAll((rows) => rows.map((r) => r.dataset.filterTags.split(" ").includes("ib")));
    expect(shown.length).toBeGreaterThan(0);
    expect(shown.every(Boolean)).toBe(true);
    await expect(heading).toHaveAttribute("aria-sort", "descending");
    expect(falling(await column(table, await heading.evaluate((th) => th.cellIndex)))).toBe(true);
    // the other table's headings weren't pressed, so it keeps its order
    await expect(page.locator('table[data-apib="private"] thead th').first()).toHaveAttribute("aria-sort", "ascending");
  });

  test(`${lang}: the French Immersion guide's column heading pressed early still counts`, async ({ page }) => {
    const release = await openEarly(page, `${pre}/guides/french-immersion-by-board/`, "sort|filter");
    const heading = page.locator('.fi-table thead th[data-sort="num"]');
    await heading.locator("button").click();
    release();
    await expect(heading).toHaveAttribute("aria-sort", "descending");
    expect(falling(await column(page.locator(".fi-table"), 1))).toBe(true);
  });

  test(`${lang}: an example search pressed early on the home page fills the box and shows suggestions`, async ({ page }) => {
    const release = await openEarly(page, `${pre}/`, "home");
    await page.locator('[data-try="Toronto"]').click();
    await expect(page.locator("#q")).toHaveValue("");
    release();
    await expect(page.locator("#q")).toHaveValue("Toronto");
    await expect(page.locator("#q-list")).toBeVisible();
  });
}

test("text typed early in a board's school filter counts, together with an early level", async ({ page }) => {
  const release = await openEarly(page, "/board/B66150/", "board|sort");
  const row = page.locator('[data-filter-list] li[data-level="elementary"]').first();
  const name = (await row.locator(".t").textContent()).trim();
  await page.locator("[data-filter-text]").fill(name);
  await page.locator('[data-filter="elementary"]').click();
  release();
  await expect(page.locator('[data-filter="elementary"]')).toHaveAttribute("aria-pressed", "true");
  const left = await page.locator("[data-filter-list] li[data-level]:visible .t").allTextContents();
  expect(left.length).toBeGreaterThan(0);
  expect(left.every((n) => n.toLowerCase().includes(name.toLowerCase()))).toBe(true);
});

test("on the home page an early example never replaces what was typed after it", async ({ page }) => {
  const release = await openEarly(page, "/", "home");
  await page.locator('[data-try="Toronto"]').click();
  await page.locator("#q").fill("Kingston");
  release();
  await expect(page.locator(".search-actions")).not.toHaveAttribute("data-early", /.*/); // the script has taken over
  await expect(page.locator("#q")).toHaveValue("Kingston");
});

test("'Use my location' pressed early lists the nearest schools", async ({ page, context }) => {
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({ latitude: 43.6532, longitude: -79.3832 });
  const release = await openEarly(page, "/", "home");
  await page.locator("[data-near-me]").click();
  await expect(page.locator("[data-near-results]")).toBeHidden();
  release();
  await expect(page.locator("[data-near-results]")).toBeVisible();
  await expect(page.locator("[data-near-list] > *")).toHaveCount(12);
});

for (const [pre, nearest] of [["", "Schools nearest to you"], ["/fr", null]]) {
  test(`${pre || "/en"}: 'Use my location' pressed early on the search page lists the nearest schools`, async ({ page, context }) => {
    await context.grantPermissions(["geolocation"]);
    await context.setGeolocation({ latitude: 45.4215, longitude: -75.6972 }); // Ottawa
    const release = await openEarly(page, `${pre}/search/`, "search-page");
    await page.locator("[data-near-me]").click();
    await expect(page.locator(".results-list")).toHaveCount(0);
    release();
    await expect(page.locator(".results-list .list li").first()).toBeVisible();
    if (nearest) await expect(page.locator("[data-results] h2").first()).toHaveText(nearest);
    await expect(page.locator("[data-early], [data-pressed]")).toHaveCount(0);
  });
}

test("on a search already under way, an early 'Use my location' comes after it, so the search never replaces it", async ({ page, context }) => {
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({ latitude: 45.4215, longitude: -75.6972 }); // Ottawa
  // the page's own search needs the list of boards and the location doesn't: a slow list would let the search finish last
  let boards = 0;
  await page.route(/\/data\/boards-index\.json/, async (route) => {
    await new Promise((r) => setTimeout(r, 1500));
    await route.continue();
    boards++;
  });
  const release = await openEarly(page, "/search/?q=Toronto", "search-page");
  await page.locator("[data-near-me]").click();
  release();
  const heading = page.locator("[data-results] .toolbar h2");
  await expect.poll(() => boards).toBeGreaterThan(0);
  await expect(heading).toHaveText("Schools nearest to you");
  await page.waitForTimeout(1000); // and it stays: nothing arrives later to replace it
  await expect(heading).toHaveText("Schools nearest to you");
  await expect(page).toHaveURL(/\/search\/$/);
  await expect(page.locator("#sq")).toHaveValue("");
});

// The release check of #106 lost a tap on the French city page: scripts there wait for the French wording, which can
// arrive after the browser's load event.
test.describe("phone menu", () => {
  test.use({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  for (const [path, script] of [["/city/acton/", "app"], ["/fr/city/acton/", "app"], ["/fr/city/acton/", "i18n-fr"]]) {
    test(`${path}: a tap on the menu button before ${script}.js arrives opens the menu, and it stays open`, async ({ page }) => {
      const release = await openEarly(page, path, script);
      const toggle = page.locator("[data-menu-toggle]");
      const box = await toggle.boundingBox();
      await page.touchscreen.tap(box.x + box.width / 2, box.y + box.height / 2);
      await expect(toggle).toHaveAttribute("aria-expanded", "false");
      release();
      await expect(toggle).toHaveAttribute("aria-expanded", "true");
      await page.waitForLoadState("load");
      await page.waitForTimeout(500); // the page finishing its load must not close it again
      await expect(toggle).toHaveAttribute("aria-expanded", "true");
      await page.touchscreen.tap(box.x + box.width / 2, box.y + box.height / 2);
      await expect(toggle).toHaveAttribute("aria-expanded", "false");
    });
  }
});

for (const lang of ["", "/fr"]) {
  test(`Compare and Add to shortlist pressed before the script loads both count ${lang || "/en"}`, async ({ page }) => {
    const release = await openEarly(page, `${lang}/school/011517/`, "app");
    await page.locator("[data-compare-toggle]").first().click();
    await page.locator("[data-shortlist-toggle]").first().click();
    release();
    for (const b of ["compare", "shortlist"]) await expect(page.locator(`[data-${b}-toggle]`).first()).toHaveAttribute("aria-pressed", "true");
    expect(await page.evaluate(() => ["osf-compare", "osf-shortlist"].map((k) => JSON.parse(localStorage.getItem(k)).map((x) => x.id)))).toEqual([["011517"], ["011517"]]);
    // one press, one change: a second press takes it off again
    await page.locator("[data-shortlist-toggle]").first().click();
    await expect(page.locator("[data-shortlist-toggle]").first()).toHaveAttribute("aria-pressed", "false");
  });
}
