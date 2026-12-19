// SHSM links from school and board pages, and the sector choice on the search page. Expected numbers come from site/data.
const { test, expect } = require("@playwright/test");
const fs = require("node:fs");
const path = require("node:path");

const DATA = path.join(__dirname, "..", "..", "site", "data");
const read = (f) => JSON.parse(fs.readFileSync(path.join(DATA, f), "utf8"));
const index = read("schools-index.json");
const sectorsOf = (id) => read(`schools/${id}.json`).programs.shsm.sectors.map((p) => p.sector);
const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, "-");
const CITY = "Ottawa";
// one city's schools, as a text search for it finds them: in the city, or with its name in theirs
const local = index.filter((r) => r.sys !== "first-nation" && `${r.n} ${r.c}`.toLowerCase().split(/[^a-z]+/).some((w) => w.startsWith(CITY.toLowerCase())));
const shsm = local.filter((r) => r.sh).map((r) => ({ id: r.id, sectors: sectorsOf(r.id) }));
const present = [...new Set(shsm.flatMap((r) => r.sectors))];
const SECTOR = "Health and Wellness";
const expected = shsm.filter((r) => r.sectors.includes(SECTOR)).length;
const ABSENT = [...new Set(index.filter((r) => r.sh).flatMap((r) => sectorsOf(r.id)))].find((s) => !present.includes(s));
const TEXT = {
  "": { any: "Any sector", sector: SECTOR, ask: "Ask the school whether the program is running and has room." },
  "/fr": { any: "Tous les secteurs", sector: "Santé et bien-être", ask: "Demandez à l’école si le programme est offert actuellement et s’il reste des places." },
};
const count = async (page) => Number((await page.locator("[data-count]").innerText()).replace(/\D/g, ""));
const fits = (page) => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth);
const program = (page, key) => page.locator(`[data-f="prog"][data-v="${key}"]`);

// the map's tiles are not what is tested here
test.beforeEach(async ({ context }) => { await context.route("https://tiles.openfreemap.org/**", (r) => r.abort()); });

for (const pre of ["", "/fr"]) {
  const words = TEXT[pre], at = `${pre}/search/?q=${CITY}`, select = "[data-sector]";

  test(`${pre || "/en"}: a sector narrows the search, stays in the address and goes with the program`, async ({ page }) => {
    expect(expected).toBeGreaterThan(0);
    expect(expected).toBeLessThan(shsm.length);
    await page.goto(at);
    await expect(page.locator("[data-count]")).toBeVisible();
    await expect(page.locator(select)).toHaveCount(0);
    const everything = await count(page);
    await program(page, "sh").click();
    expect(await count(page)).toBe(shsm.length);
    const names = await page.locator(`${select} option`).allInnerTexts();
    expect(names[0]).toBe(words.any);
    expect(names.slice(1)).toHaveLength(present.length);
    expect(names.slice(1)).toEqual([...names.slice(1)].sort((a, b) => a.localeCompare(b, pre ? "fr" : "en")));

    await page.selectOption(select, { label: words.sector });
    await expect(page).toHaveURL(new RegExp(`[?&]sector=${slug(SECTOR)}(&|$)`));
    expect(await count(page)).toBe(expected);
    await expect(page.locator(select)).toBeFocused();
    await expect(page.locator("[data-sector-note]")).toHaveCount(1);
    await expect(page.locator("[data-sector-note]")).toContainText(words.ask);
    await expect(page.locator("[data-sector-note] a")).toHaveAttribute("href", `${pre}/guides/shsm/${slug(SECTOR)}/`);

    await page.reload();
    await expect(page.locator(`${select} option:checked`)).toHaveText(words.sector);
    await expect(program(page, "sh")).toHaveAttribute("aria-pressed", "true");
    expect(await count(page)).toBe(expected);

    await program(page, "ib").click();
    await expect(page.locator(select)).toHaveCount(0);
    await expect(page.locator("[data-sector-note]")).toHaveCount(0);
    await expect(page).not.toHaveURL(/sector=/);
    await program(page, "all").click();
    expect(await count(page)).toBe(everything);
    await program(page, "sh").click();  // the earlier sector doesn't come back
    expect(await count(page)).toBe(shsm.length);
  });

  test(`${pre || "/en"}: "Any sector" and an unknown sector leave the results whole`, async ({ page }) => {
    await page.goto(`${at}&sector=${slug(SECTOR)}&grade=10`);
    await expect(page.locator(select)).toBeVisible();
    await page.selectOption(select, "all");
    await expect(page).not.toHaveURL(/sector=/);
    await expect(page).toHaveURL(/grade=10/);
    await expect(page.locator(select)).toBeFocused();
    await page.goto(at);
    await expect(page.locator("[data-count]")).toBeVisible();
    const everything = await count(page);
    for (const bad of ["space-mining", "hw", ""]) {
      await page.goto(`${at}&sector=${bad}`);
      await expect(page.locator("[data-count]")).toBeVisible();
      expect(await count(page)).toBe(everything);
      await expect(page.locator(select)).toHaveCount(0);
    }
  });

  test(`${pre || "/en"}: the sector choice, school chips and board link fit a phone`, async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto(`${at}&sector=${slug("Justice, Community Safety and Emergency Services")}`);
    await expect(page.locator(select)).toBeVisible();
    for (const width of [320, 375, 768, 1280, 1920]) {
      await page.setViewportSize({ width, height: 812 });
      expect(await fits(page), `${width} px`).toBe(true);
    }
    await page.setViewportSize({ width: 375, height: 812 });
    // the school with the most sectors
    const most = shsm.reduce((a, b) => (b.sectors.length > a.sectors.length ? b : a));
    await page.goto(`${pre}/school/${most.id}/`);
    const chips = page.locator("#programs .shsm-list a");
    expect((await chips.evaluateAll((els) => els.map((e) => e.getAttribute("href")))).sort()).toEqual(most.sectors.map((s) => `${pre}/guides/shsm/${slug(s)}/`).sort());
    for (const box of await chips.evaluateAll((els) => els.map((e) => e.getBoundingClientRect().height))) expect(box).toBeGreaterThanOrEqual(44);
    expect(await fits(page)).toBe(true);
    await chips.first().click();
    await expect(page.locator(`[data-school="${most.id}"]`)).toHaveCount(1);
  });
}

test("a sector none of the results has says so, and can be undone", async ({ page }) => {
  test.skip(!ABSENT, "every sector is in this city");
  await page.goto(`/search/?q=${CITY}&sector=${slug(ABSENT)}`);
  await expect(page.locator("[data-count]")).toBeVisible();
  expect(await count(page)).toBe(0);
  await expect(page.locator("[data-sector] option:checked")).toHaveText(ABSENT);
  await page.selectOption("[data-sector]", "all");
  expect(await count(page)).toBe(shsm.length);
});

test("a board page leads to the guide for that board, and a board with none has no link", async ({ page }) => {
  const at = new Map();
  for (const r of index.filter((x) => x.sh)) at.set(r.b, (at.get(r.b) || new Set()).add(r.id));
  for (const s of read("shsm.json").unmatched) at.get(s.board_number).add(s.number);
  const has = (b) => page.locator(`a[href="/guides/shsm/?board=${b}"]`);
  for (const b of ["B66052", read("shsm.json").unmatched[0].board_number]) {
    await page.goto(`/board/${b}/`);
    await expect(has(b)).toContainText(new RegExp(`^${at.get(b).size} schools? `));
  }
  await has(read("shsm.json").unmatched[0].board_number).click();
  await expect(page.locator("[data-shsm-board]")).toHaveValue(read("shsm.json").unmatched[0].board_number);
  const none = read("boards-index.json").find((b) => !at.has(b.n));
  await page.goto(`/board/${none.n}/`);
  await expect(page.locator('a[href^="/guides/shsm/"]')).toHaveCount(0);
});

test("near a place, a sector is found among every school, not only the 60 nearest of all kinds", async ({ browser, baseURL }) => {
  const at = { latitude: 43.645, longitude: -79.395 }; // central Toronto
  const rad = Math.PI / 180;
  const km = (r) => 12742 * Math.asin(Math.sqrt(Math.sin(((r.y - at.latitude) * rad) / 2) ** 2 + Math.cos(r.y * rad) * Math.cos(at.latitude * rad) * Math.sin(((r.x - at.longitude) * rad) / 2) ** 2));
  const near = (rows) => rows.filter((r) => r.x != null).sort((a, b) => km(a) - km(b));
  const order = near(index.filter((r) => r.sh && r.sys !== "first-nation")).map((r) => ({ ...r, sectors: sectorsOf(r.id) }));
  const nearest60 = new Set(near([...index]).slice(0, 60).map((r) => r.id));
  // the closest sector that none of the 60 nearest schools has: the case that used to show nothing
  const seen = new Set(order.filter((r) => nearest60.has(r.id)).flatMap((r) => r.sectors));
  const hidden = order.flatMap((r) => r.sectors).find((s) => !seen.has(s));
  expect(hidden).toBeTruthy();
  const withSector = order.filter((r) => r.sectors.includes(hidden));
  const ctx = await browser.newContext({ baseURL, permissions: ["geolocation"], geolocation: at });
  await ctx.route("https://tiles.openfreemap.org/**", (r) => r.abort());
  const page = await ctx.newPage();
  await page.goto("/search/");
  await page.locator("[data-near-me]").click();
  await program(page, "sh").click();
  const few = await count(page);
  const menu = page.locator("[data-sector]");
  expect(await menu.locator("option").count()).toBe(1 + new Set(index.filter((r) => r.sh).flatMap((r) => sectorsOf(r.id))).size);
  await menu.selectOption({ label: hidden });
  const first = page.locator(".results-list .list li").first();
  await expect(first.locator(`a[href$="/school/${withSector[0].id}/"]`)).toHaveCount(1);
  expect(await count(page)).toBe(Math.min(60, withSector.length));
  await menu.selectOption({ index: 0 }); // any sector: the nearest 60 of every kind again
  expect(await count(page)).toBe(few);
  // every sector on the menu has a school under the other filters, and a filter in use keeps its button
  for (const [group, value, keepsTo] of [["sys", "french-public", (r) => r.sys === "french-public"], ["lang", "F", (r) => r.lang === "F"]]) {
    await menu.selectOption({ label: hidden });
    const chip = page.locator(`[data-f="${group}"][data-v="${value}"]`);
    if (!(await chip.count())) await menu.selectOption({ label: "Business" });
    await chip.click();
    const rows = order.filter(keepsTo);
    expect(await menu.locator("option").allTextContents()).toEqual(expect.arrayContaining(["Business"]));
    for (const s of (await menu.locator("option").allTextContents()).slice(1)) {
      const want = rows.filter((r) => r.sectors.includes(s));
      await menu.selectOption({ label: s });
      await expect(chip, s).toHaveAttribute("aria-pressed", "true");
      expect(await count(page), s).toBe(Math.min(60, want.length));
      if (want.length) await expect(page.locator(".results-list .list li").first().locator(`a[href$="/school/${want[0].id}/"]`), s).toHaveCount(1);
    }
    await page.locator(`[data-f="${group}"][data-v="all"]`).click();
  }
  // the location isn't in the address, but the sector is, and it stays there when the location is used again
  await menu.selectOption({ label: hidden });
  await page.locator("[data-near-me]").click();
  await expect(page).toHaveURL(new RegExp("/search/\\?sector=" + slug(hidden) + "$"));
  await ctx.close();
});

test("a filter button keeps keyboard focus when the results redraw", async ({ page }) => {
  await page.goto(`/search/?q=${CITY}`);
  for (const [f, v] of [["level", "S"], ["prog", "sh"]]) {
    const chip = page.locator(`[data-f="${f}"][data-v="${v}"]`);
    await chip.focus();
    await page.keyboard.press("Enter");
    await expect(chip).toHaveAttribute("aria-pressed", "true");
    await expect(chip).toBeFocused();
  }
});

test("the map's note, the glossary and the guidance list lead to the SHSM guide, in both languages", async ({ page }) => {
  for (const pre of ["", "/fr"]) {
    const link = `a[href="${pre}/guides/shsm/"]`;
    await page.goto(`${pre}/map/`);
    await page.locator('[data-prog="sh"]').click();
    await expect(page.locator(`[data-about="sh"] ${link}`)).toBeVisible();
    await page.goto(`${pre}/glossary/`);
    await expect(page.locator(`article.gl-term ${link}`)).toHaveCount(1);
    await expect(page.locator(`article.gl-term a[href="${pre}/postsecondary/universities/subjects/"]`)).toHaveCount(1);
    await page.goto(`${pre}/guides/after-high-school/`);
    await expect(page.locator(`li:has(a[href*="ontario.ca"]) ${link}`)).toHaveCount(1);
  }
});
