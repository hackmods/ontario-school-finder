const { test, expect } = require("@playwright/test");
const WIDTHS = [375, 768, 1280, 1920, 2560];
const fits = async (page) => {
  for (const width of WIDTHS) {
    await page.setViewportSize({ width, height: 850 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), String(width)).toBe(true);
  }
};

for (const [prefix, open, same] of [["", "Open to any faith", "The same rule."], ["/fr", "Ouvert à toutes les confessions", "La même règle."]]) {
  test(`who can enrol: every board, filters, no sideways scroll ${prefix || "/en"}`, async ({ page }) => {
    await page.goto(`${prefix}/guides/who-can-enrol/`);
    const rows = page.locator(".adm-table tbody tr");
    await expect(rows).toHaveCount(33);
    await expect(rows.filter({ hasText: "Lakehead" }).or(rows.filter({ hasText: "Thunder Bay" })).first()).toContainText(open);
    await expect(rows.filter({ hasText: "Viamonde" })).toContainText(same);
    await fits(page);
    await page.setViewportSize({ width: 1280, height: 850 });
    await page.locator('[data-filter-chips] [data-value="open-e"]').click();
    await expect(page.locator(".adm-table tbody tr:visible")).toHaveCount(5);
    await page.locator('[data-filter-chips] [data-value="french"]').click();
    await expect(page.locator(".adm-table tbody tr:visible")).toHaveCount(9);
    await page.locator('[data-filter-chips] [data-value=""]').click();
    await page.locator("#adm-board").fill("Niagara Catholic");
    await expect(page.locator(".adm-table tbody tr:visible")).toHaveCount(1);
  });

  test(`schools outside your area: find a board, no sideways scroll ${prefix || "/en"}`, async ({ page }) => {
    await page.goto(`${prefix}/guides/schools-outside-your-area/`);
    const rows = page.locator(".move-table tbody tr");
    expect(await rows.count()).toBeGreaterThan(40);
    for (const link of await rows.locator("td:last-child a").all()) expect(await link.getAttribute("href")).toMatch(/^https?:/);
    await fits(page);
    await page.locator("#move-board").fill("Niagara");
    await expect.poll(() => page.locator(".move-table tbody tr:visible").count()).toBeLessThan(5);
    expect(await page.locator(".move-table tbody tr:visible").count()).toBeGreaterThan(0);
  });
}

test("a Catholic school and its board show who can enrol without opening anything", async ({ page }) => {
  await page.goto("/board/B67172/");
  await expect(page.locator("#who-can-enrol")).toBeVisible();
  const school = await page.locator('a[href^="/school/"]').first().getAttribute("href");
  await page.goto(school);
  await expect(page.locator("#who-can-enrol")).toBeVisible();
  await expect(page.locator('#who-can-enrol a[href="/guides/who-can-enrol/"]')).toBeVisible();
  await page.goto("/school/011517/"); // an English public board has no such rule
  await expect(page.locator("#who-can-enrol")).toHaveCount(0);
});

test("the kindergarten guide answers for a child who is already 4, and links boards with no date to their sites", async ({ page }) => {
  await page.goto("/guides/kindergarten-registration-by-board/");
  await expect(page.locator("#this-year")).toContainText("Did your child turn 4 in 2026?");
  expect(await page.locator('.board-links a[href^="http"]').count()).toBeGreaterThan(5);
});

for (const [q, href] of [
  ["how do i know which school my child goes to", "/boards/"],
  ["which school is my child zoned for", "/boards/"],
  ["non catholic student", "/guides/who-can-enrol/"],
  ["baptism certificate", "/guides/who-can-enrol/"],
  ["out of boundary", "/guides/schools-outside-your-area/"],
  ["transfer schools", "/guides/schools-outside-your-area/"],
  ["where do i register my child", "/guides/kindergarten-registration-by-board/"],
]) {
  test(`search answers "${q}"`, async ({ page }) => {
    await page.goto(`/search/?q=${encodeURIComponent(q)}`);
    await expect(page.locator(`[data-guides] a[href="${href}"]`)).toBeVisible();
  });
}

test("a town's search names the boards that run schools there", async ({ page }) => {
  for (const q of ["London", "special education London"]) {
    await page.goto(`/search/?q=${encodeURIComponent(q)}`);
    const town = page.locator("[data-town-boards]");
    await expect(town).toContainText("School boards in London");
    await expect(town.locator("a").first()).toHaveText("Thames Valley DSB");
    expect(await town.locator("a").count()).toBeGreaterThan(2);
  }
});

test("a misspelled \"near me\" offers the location button, not schools with those words", async ({ page }) => {
  await page.goto("/search/?q=wat%20school%20is%20near%20me");
  await expect(page.locator("[data-near-card]")).toBeVisible();
  await expect(page.locator(".result")).toHaveCount(0);
});

test("a postal code names the boards whose maps we don't have", async ({ page }) => {
  await page.goto("/search/?q=L5B%203X1&near=1"); // a code the site knows, so the test needs no outside service
  const card = page.locator("[data-area-school]");
  await expect(card).toBeVisible();
  await expect(card.locator("[data-area-ask]")).toContainText("Peel DSB");
});

test("French result cards name the school system in French", async ({ page }) => {
  await page.goto("/fr/search/?q=London");
  await expect(page.locator("main")).not.toContainText("English public");
});

test("the shortlist shows addresses, and its link opens the same list elsewhere", async ({ page, context }) => {
  await page.goto("/shortlist/#schools=011517,000000zz");
  await expect(page.locator("[data-sl-lost]")).toContainText("1 school in this link isn’t on this site");
  await expect(page.locator("[data-sl-shared]")).toContainText("1 school.");
  await expect(page.locator("[data-sl-list] li")).toHaveCount(1); // the number no school has is not a row leading nowhere
  await expect(page.locator("[data-sl-list]")).toContainText("Thunder Bay P7B 4T1");
  await expect(page.locator("[data-sl-remove]")).toHaveCount(0); // someone else's list: nothing of yours to remove
  expect(await page.evaluate(() => localStorage.getItem("osf-shortlist"))).toBeNull();
  await page.goto("/shortlist/#schools=011517");
  await page.locator("[data-sl-keep]").click();
  await expect(page.locator("[data-sl-shared]")).toHaveCount(0);
  await expect(page.locator("[data-sl-list] li")).toHaveCount(1);
  await expect(page.locator("[data-sl-print]")).toBeVisible();
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.locator("[data-sl-share]").click();
  await expect(page.locator("[data-sl-share]")).toContainText("Link copied");
  expect(await page.evaluate(() => navigator.clipboard.readText())).toMatch(/\/shortlist\/#schools=011517$/);
});

test("each program search points to the other for the same words", async ({ page }) => {
  await page.goto("/colleges-universities/programs/?q=nursing");
  const uni = page.locator("[data-pg-also] a");
  await expect(uni).toHaveAttribute("href", "/postsecondary/universities/programs/?q=nursing");
  await uni.click();
  await expect(page.locator("[data-dg-also] a")).toHaveAttribute("href", "/colleges-universities/programs/?q=nursing");
});

// ---- lists when something is wrong: a bad link, a browser that won't save, no connection
const noStorage = () => Object.defineProperty(window, "localStorage", { get() { throw new Error("blocked"); } });

test("a shortlist link with no school of this site says so", async ({ page }) => {
  await page.goto("/shortlist/#schools=abc,999999");
  await expect(page.locator("[data-sl-lost]")).toContainText("No school in this link is on this site");
  await expect(page.locator("[data-sl-list]")).toHaveCount(0);
  await page.goto("/fr/shortlist/#schools=abc,999999");
  await expect(page.locator("[data-sl-lost]")).toContainText("Aucune école de ce lien");
});

test("when the browser won't save, a shared list stays on the page and the buttons say why", async ({ page }) => {
  await page.addInitScript(noStorage);
  await page.goto("/shortlist/#schools=011517");
  await page.locator("[data-sl-keep]").click();
  await expect(page.locator("[data-sl-blocked]")).toContainText("nothing was added");
  await expect(page.locator("[data-sl-list] li")).toHaveCount(1);
  expect(page.url()).toContain("#schools=011517");
  await page.goto("/school/011517/");
  for (const kind of ["shortlist", "compare"]) {
    const button = page.locator(`button[data-${kind}-toggle="011517"]`).first();
    await button.click();
    await expect(button).toHaveAttribute("title", "This browser won’t save lists");
    await expect(button).toHaveAttribute("aria-pressed", "false");
  }
});

test("a shared list whose details don't load never says it is saved", async ({ page }) => {
  await page.route(/schools-index/, (r) => r.abort());
  await page.goto("/shortlist/#schools=011517");
  await expect(page.locator("[data-shortlist-root] .note-warn")).toContainText("didn’t load");
  await expect(page.locator("[data-shortlist-root]")).not.toContainText("still saved");
  await expect(page.locator("[data-sl-lost]")).toHaveCount(0);
});

test("a board nobody could read is found by name, without the other boards' heading", async ({ page }) => {
  await page.goto("/guides/schools-outside-your-area/");
  await page.locator("#move-board").fill("tdsb");
  const left = page.locator("[data-filter-item]:visible");
  await expect(left).toHaveCount(1);
  await expect(left).toHaveText("Toronto DSB");
  await expect(page.locator("#unread")).toBeVisible();
  await expect(page.locator("#unknown")).toBeHidden();
});

test("board and school pages lead to the guide on asking for another school", async ({ page }) => {
  for (const at of ["/school/011517/", "/board/B28010/"]) {
    await page.goto(at);
    await expect(page.locator('main a[href="/guides/schools-outside-your-area/"]').first(), at).toBeAttached();
  }
});
