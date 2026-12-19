// The SHSM guide and its sector pages: the whole list without scripts, filters by board and language, and nearest first.
// Expected numbers come from site/data, not from the pages.
const { test, expect } = require("@playwright/test");
const fs = require("node:fs");
const path = require("node:path");

const DATA = path.join(__dirname, "..", "..", "site", "data");
const read = (f) => JSON.parse(fs.readFileSync(path.join(DATA, f), "utf8"));
const listed = read("shsm.json");
const all = []; // { id, name, sector, board, lang, x, y }
for (const r of read("schools-index.json")) {
  if (!r.sh) continue;
  const s = read(`schools/${r.id}.json`);
  for (const p of s.programs.shsm.sectors) all.push({ id: r.id, name: s.name, sector: p.sector, board: s.board_number, lang: p.language, x: s.lon, y: s.lat });
}
for (const s of listed.unmatched) for (const p of s.sectors) all.push({ id: s.number, name: s.name, sector: p.sector, board: s.board_number, lang: p.language });
const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, "-");
const sectors = [...new Set(all.map((r) => r.sector))];
const of = (sector) => all.filter((r) => r.sector === sector);
const bySize = [...sectors].sort((a, b) => of(a).length - of(b).length);
const LARGEST = bySize.at(-1), SMALLEST = bySize[0];
const url = (sector, pre = "") => `${pre}/guides/shsm/${sector ? `${slug(sector)}/` : ""}`;
const km = (a, b) => {
  const r = Math.PI / 180, h = Math.sin(((b.y - a.y) * r) / 2) ** 2 + Math.cos(a.y * r) * Math.cos(b.y * r) * Math.sin(((b.x - a.x) * r) / 2) ** 2;
  return 12742 * Math.asin(Math.sqrt(h));
};
const shown = (page) => page.locator("[data-school]:visible").evaluateAll((els) => els.map((e) => e.dataset.school));
const nearestIds = (rows, at) => rows.filter((r) => r.x != null).sort((a, b) => km(at, a) - km(at, b)).map((r) => r.id);

// the map's tiles are not what is tested here
test.beforeEach(async ({ context }) => { await context.route("https://tiles.openfreemap.org/**", (r) => r.abort()); });

for (const pre of ["", "/fr"]) {
  test(`${pre || "/en"}: no page scrolls sideways, and a long list fits`, async ({ page }) => {
    for (const width of [320, 375, 768, 1280, 1920]) {
      await page.setViewportSize({ width, height: 900 });
      for (const u of [url(null, pre), url(LARGEST, pre), url(SMALLEST, pre), url("Justice, Community Safety and Emergency Services", pre)]) {
        await page.goto(u);
        await expect(page.locator("[data-shsm-controls]")).toBeVisible();
        const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
        expect(over, `${u} at ${width}`).toBeLessThanOrEqual(0);
      }
    }
  });
}

test("the guide has a card, counts each sector and searches by name", async ({ page }) => {
  await page.goto("/guides/");
  await page.locator('a.guide-card[href="/guides/shsm/"]').click();
  const cards = page.locator("[data-sector]:visible");
  await expect(cards).toHaveCount(sectors.length);
  for (const s of sectors) {
    const boards = new Set(of(s).map((r) => r.board)).size;
    await expect(page.locator(`[data-sector="${s}"] p`)).toHaveText(`${of(s).length} schools · ${boards} boards`);
  }
  await page.locator("[data-shsm-q]").fill("health");
  await expect(cards).toHaveCount(1);
  await expect(page.locator("[data-shsm-count]")).toHaveText(`Showing 1 of ${sectors.length} sectors`);
  await page.locator("[data-shsm-reset]").click();
  await expect(cards).toHaveCount(sectors.length);
});

test("?board= filters the guide and follows the visitor to a sector", async ({ page }) => {
  const board = of(LARGEST)[0].board;
  const here = all.filter((r) => r.board === board);
  await page.goto(`${url(null)}?board=${board}`);
  await expect(page.locator("[data-sector]:visible")).toHaveCount(new Set(here.map((r) => r.sector)).size);
  const n = here.filter((r) => r.sector === LARGEST).length;
  await expect(page.locator(`[data-sector="${LARGEST}"] p`)).toContainText(n === 1 ? "1 school" : `${n} schools`);
  await page.locator(`[data-sector="${LARGEST}"]`).click();
  await expect(page).toHaveURL(`${url(LARGEST)}?board=${board}`);
  await expect(page.locator("[data-shsm-count]")).toHaveText(`Showing ${n} of ${of(LARGEST).length} schools`);
  expect((await shown(page)).sort()).toEqual(here.filter((r) => r.sector === LARGEST).map((r) => r.id).sort());
  await page.locator("[data-shsm-reset]").click();
  await expect(page).toHaveURL(url(LARGEST));
  expect((await shown(page)).length).toBe(of(LARGEST).length);
  // a board that isn't on the page is said, not shown as an empty list
  const absent = all.map((r) => r.board).find((b) => !of(SMALLEST).some((r) => r.board === b));
  await page.goto(`${url(SMALLEST)}?board=${absent}`);
  await expect(page.locator("[data-shsm-note]")).toContainText("no school listed in this sector");
  expect((await shown(page)).length).toBe(of(SMALLEST).length);
});

test("nearest first from a postal code or address works together with the filters", async ({ page }) => {
  const sent = [];
  page.on("request", (r) => sent.push(r.url()));
  await page.goto(url(LARGEST));
  const rows = of(LARGEST);
  await expect(page.locator("[data-sort]")).toHaveText(["A to Z", "Nearest first"]);
  const first = await shown(page);
  await page.locator("[data-near-input]").fill("K7L 2Z3");
  await page.locator("[data-near-input]").press("Enter");
  await expect(page.locator("[data-shsm-note]")).toContainText("Nearest first from K7L 2Z3");
  const kingston = { x: -76.49, y: 44.23 };
  const got = await shown(page);
  expect(got.length).toBe(rows.length);
  expect(nearestIds(rows, kingston).slice(0, 4).sort()).toContain(got[0]);
  const d = await page.locator("[data-school]:visible .side").allTextContents();
  expect(d.length).toBe(rows.filter((r) => r.x != null).length);
  const metres = d.map((x) => parseFloat(x) * (x.includes("km") ? 1000 : 1));
  expect(metres).toEqual([...metres].sort((a, b) => a - b));
  // a school with no pin comes last, with no distance
  const unpinned = rows.filter((r) => r.x == null).map((r) => r.id);
  expect(unpinned.length).toBeGreaterThan(0);
  expect(got.slice(-unpinned.length).sort()).toEqual(unpinned.sort());

  await page.getByRole("button", { name: "French", exact: true }).click();
  const french = rows.filter((r) => r.lang === "French");
  await expect(page.locator("[data-shsm-count]")).toContainText(`Showing ${french.length} of ${rows.length} schools`);
  const order = (await shown(page)).filter((id) => !unpinned.includes(id));
  expect(order).toEqual(got.filter((id) => order.includes(id)));
  expect(order.length).toBe(french.filter((r) => r.x != null).length);
  const board = french.find((r) => r.x != null).board;
  await page.locator("[data-shsm-board]").selectOption(board);
  await expect(page.locator("[data-shsm-count]")).toContainText(`Showing ${french.filter((r) => r.board === board).length} of`);

  await page.locator("[data-shsm-reset]").click();
  expect(await shown(page)).toEqual(first); // A to Z by board again, exactly as it was
  await page.locator("[data-near-input]").fill("not a place");
  await page.locator("[data-near-input]").press("Enter");
  await expect(page.locator("[data-shsm-note]")).toContainText("We couldn’t place that");
  expect(await shown(page)).toEqual(first);
  await page.locator("[data-near-input]").fill("71 Main St W, Hamilton");
  await page.locator("[data-near-input]").press("Enter");
  await expect(page.locator("[data-shsm-note]")).toContainText(/Nearest first from 71 Main St W/i);
  const hamilton = { x: -79.873, y: 43.2557 };
  expect(nearestIds(rows, hamilton).slice(0, 4)).toContain((await shown(page))[0]);
  expect(sent.filter((x) => /geolocator|K7L%202Z3|K7L2Z3|71%20Main|71\+Main/i.test(x))).toEqual([]);
  expect(page.url()).not.toMatch(/K7L|Main/);
});

test("nearest first from the browser's location, and a refusal says why", async ({ browser, baseURL }) => {
  const ok = await browser.newContext({ baseURL, permissions: ["geolocation"], geolocation: { latitude: 46.49, longitude: -81.01 } });
  const page = await ok.newPage();
  await page.goto(url("Mining"));
  await page.locator("[data-shsm-locate]").click();
  await expect(page.locator('[data-sort="near"]')).toHaveAttribute("aria-pressed", "true");
  expect((await shown(page))[0]).toBe(nearestIds(of("Mining"), { x: -81.01, y: 46.49 })[0]);
  await page.locator('[data-sort="az"]').click();
  await expect(page.locator("[data-shsm-flat]")).toBeHidden();
  await page.locator('[data-sort="near"]').click();
  await expect(page.locator("[data-shsm-note]")).toHaveText("Nearest first from your location, in a straight line.");
  // the note names the place the distances are measured from, even after the box is cleared
  await page.locator("[data-near-input]").fill("K7L 2Z3");
  await page.locator("[data-near-input]").press("Enter");
  await expect(page.locator("[data-shsm-note]")).toContainText("Nearest first from K7L 2Z3");
  const kingston = await shown(page);
  await page.locator("[data-near-input]").fill("");
  await page.locator('[data-sort="near"]').click();
  await expect(page.locator("[data-shsm-note]")).toContainText("Nearest first from K7L 2Z3");
  expect(await shown(page)).toEqual(kingston);
  await ok.close();
  const no = await browser.newContext({ baseURL, permissions: [] });
  const p2 = await no.newPage();
  await p2.goto(url("Mining"));
  await p2.locator("[data-shsm-locate]").click();
  await expect(p2.locator("[data-shsm-note]")).toContainText("didn’t share a location");
  await p2.locator("[data-postal-fallback]").click();
  await expect(p2.locator("[data-near-input]")).toBeFocused();
  await no.close();
});

test("without scripts the list is whole, the controls stay hidden and an unmatched school has no link", async ({ browser, baseURL }) => {
  const ctx = await browser.newContext({ baseURL, javaScriptEnabled: false });
  const page = await ctx.newPage();
  for (const pre of ["", "/fr"]) {
    await page.goto(url(LARGEST, pre));
    await expect(page.locator("[data-school]:visible")).toHaveCount(of(LARGEST).length);
    await expect(page.locator("[data-shsm-controls]")).toBeHidden();
    for (const s of listed.unmatched) {
      const sector = s.sectors[0].sector;
      await page.goto(url(sector, pre));
      const row = page.locator(`[data-school="${s.number}"]`);
      await expect(row).toContainText(s.name);
      await expect(row).toContainText(s.city);
      await expect(row.locator("a")).toHaveCount(0);
      await expect(row).toContainText(pre ? "ne figure pas dans la liste" : "isn’t in the Ministry’s school list");
    }
  }
  await ctx.close();
});

test("the map draws the schools shown", async ({ page, context }) => {
  await context.unroute("https://tiles.openfreemap.org/**");
  // an empty style, so the test doesn't depend on the tile server
  await context.route("https://tiles.openfreemap.org/**", (r) => r.fulfill({ json: { version: 8, glyphs: "https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf", sources: {}, layers: [] } }));
  await page.goto(url("Mining"));
  const map = page.locator('[data-map="shsm"]');
  await map.scrollIntoViewIfNeeded();
  const filter = () => map.evaluate((el) => (el._map?.getLayer("schools") ? el._map.getFilter("schools")[2][1].length : -1));
  await expect.poll(filter).toBe(of("Mining").filter((r) => r.x != null).length);
  const board = of("Mining")[0].board;
  await page.locator("[data-shsm-board]").selectOption(board);
  await expect.poll(filter).toBe(of("Mining").filter((r) => r.board === board && r.x != null).length);
});

test("outside Ontario the note says so, and a location that arrives late changes nothing", async ({ browser, baseURL }) => {
  const away = await browser.newContext({ baseURL, permissions: ["geolocation"], geolocation: { latitude: 45.5, longitude: -73.57 } });
  const page = await away.newPage();
  await page.goto(url("Mining"));
  await page.locator("[data-shsm-locate]").click();
  await expect(page.locator("[data-shsm-note]")).toHaveText("You seem to be outside Ontario, so these are the closest Ontario schools. Nearest first from your location, in a straight line.");
  await away.close();
  const slow = await browser.newContext({ baseURL });
  await slow.addInitScript(() => {
    window.arrive = null;
    navigator.geolocation.getCurrentPosition = (ok, no) => { window.arrive = { ok: () => ok({ coords: { longitude: -81.01, latitude: 46.49 } }), no: () => no({ code: 3 }) }; };
  });
  const p2 = await slow.newPage();
  for (const end of ["ok", "no"]) {
    await p2.goto(url("Mining"));
    await p2.locator("[data-shsm-locate]").click();
    await expect(p2.locator("[data-shsm-note]")).toContainText("Asking your browser");
    await p2.locator("[data-near-input]").fill("K7L 2Z3");
    await p2.locator("[data-near-input]").press("Enter");
    await expect(p2.locator("[data-shsm-note]")).toContainText("Nearest first from K7L 2Z3");
    const before = await shown(p2);
    await p2.evaluate((k) => window.arrive[k](), end);
    await p2.evaluate(() => new Promise((r) => setTimeout(r, 50)));
    await expect(p2.locator("[data-shsm-note]")).toContainText("Nearest first from K7L 2Z3");
    expect(await shown(p2)).toEqual(before);
  }
  await slow.close();
});
