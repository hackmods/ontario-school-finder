// First Nation schools: a school system of their own, on the same footing as the four publicly funded systems.
// Never "private", never a borrowed or estimated figure, a pin only where two sources agree.
const path = require("path");
const { test, expect } = require("@playwright/test");

const EVIDENCE = path.join(__dirname, "..", "..", "evidence");

const COMMUNITY = "663492"; // Eenchokay Birchstick School, Pikangikum: Ministry-listed, shown by its community boundary
const PINNED = "663670"; // Batchewana Learning Centre, Sault Ste. Marie: pin agreed by two readers
const TOWN = "663921"; // Dennis Franklin Cromarty High School, Thunder Bay: shown by its postal area until a pin is agreed
const PROVINCIAL = "000078";

function watch(page) {
  const errors = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(String(e)));
  return errors;
}
const noSpill = (page) => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth);
const mapData = (page) => page.evaluate(() => JSON.parse(document.getElementById("map-data").textContent));
async function mapReady(page, sel) {
  const holder = page.locator(sel);
  await holder.scrollIntoViewIfNeeded();
  await page.waitForFunction((s) => {
    const m = document.querySelector(s)?._map;
    return m && m.loaded();
  }, sel, { timeout: 30_000 });
}

test.describe("First Nation school page", () => {
  test("says what it is, who runs it and how it is funded; never private; results belong to the community", async ({ page }) => {
    const errors = watch(page);
    await page.goto(`/school/${COMMUNITY}/`);
    const main = page.locator("main");
    await expect(page.locator(".head-meta .badge-sys")).toHaveText("First Nation");
    await expect(page.locator("[data-fn-funding]")).toContainText("funded mainly by the federal government");
    // everything but the source list, which rightly cites the Ministry's file by its title, "Private school contact information"
    const prose = await page.evaluate(() => {
      const m = document.querySelector("main").cloneNode(true);
      m.querySelector("#sources")?.remove();
      return m.textContent;
    });
    expect(prose).not.toMatch(/private school|not publicly funded/i);
    await expect(page.locator("#results")).toContainText("Results belong to the community.");
    await expect(page.locator('#results a[href="/for-first-nations/#send-results"]')).toBeVisible();
    // nothing borrowed: no EQAO, enrolment, class sizes or similar schools sections, and no zero standing in for a gap
    for (const id of ["#experience", "#enrolment", "#class-sizes", "#students", "#similar", "#board-info"]) await expect(page.locator(id)).toHaveCount(0);
    await expect(main).not.toContainText("Ontario median");
    await expect(page.locator("#sources")).toContainText("Check it yourself");
    await expect(page.locator('#sources a[href="/for-first-nations/"]')).toBeVisible();
    await expect(page.locator(".crumbs a[href='/first-nation-schools/']")).toBeVisible();
    expect(errors).toEqual([]);
  });

  test("no pin until two sources agree: the community boundary stands in, and distances say where they're measured from", async ({ page }) => {
    await page.goto(`/school/${COMMUNITY}/`);
    const d = await mapData(page);
    expect(d.school.pk).toBe("c");
    expect(d.area_kind).toBe("community");
    expect(d.area).toBeTruthy();
    await expect(page.locator("#overview .note")).toContainText("two separate sources");
    await expect(page.locator("#overview")).toContainText("from the community");
    await mapReady(page, '[data-map="school"]');
    const drawn = await page.evaluate(() => {
      const m = document.querySelector('[data-map="school"]')._map;
      return { community: !!m.getSource("community"), markers: document.querySelectorAll('[data-map="school"] .maplibregl-marker').length };
    });
    expect(drawn).toEqual({ community: true, markers: 0 });
  });

  test("a school two sources agree on has a pin and says where its pin comes from", async ({ page }) => {
    await page.goto(`/school/${PINNED}/`);
    const d = await mapData(page);
    expect(d.school.pk).toBeUndefined();
    await expect(page.locator("#sources")).toContainText("Map pin");
    await expect(page.locator("#sources")).toContainText("OpenStreetMap");
    await expect(page.locator("#sources")).toContainText("Natural Resources Canada geolocator");
  });

  test("a school in a town with no agreed pin yet is shown by its postal area", async ({ page }) => {
    await page.goto(`/school/${TOWN}/`);
    const d = await mapData(page);
    expect(d.school.pk).toBe("c");
    expect(d.area_kind).toBe("postal");
    await expect(page.locator("#overview .note")).toContainText("postal area");
  });

  test("in French too", async ({ page }) => {
    const errors = watch(page);
    await page.goto(`/fr/school/${COMMUNITY}/`);
    await expect(page.locator(".head-meta .badge-sys")).toHaveText("Première Nation");
    const prose = await page.evaluate(() => {
      const m = document.querySelector("main").cloneNode(true);
      m.querySelector("#sources")?.remove(); // cites the Ministry's private school file by its title
      return m.textContent;
    });
    expect(prose).not.toMatch(/écoles? privées?|non financée par les fonds publics/i);
    await expect(page.locator("#results")).toContainText("communauté");
    expect(errors).toEqual([]);
  });
});

test.describe("everywhere a school can be found", () => {
  test("search leaves First Nation schools out until asked, then finds them by name, community and other names", async ({ page }) => {
    // off by default, like private schools: the results say how many match and offer them
    await page.goto("/search/?q=Eenchokay");
    await expect(page.locator(`.results-list a[href="/school/${COMMUNITY}/"]`)).toHaveCount(0);
    await expect(page.locator("[data-results]")).toContainText("First Nation school also matches");
    await expect(page.locator(".results-list .note")).toContainText("No schools match with these filters");
    await page.locator("[data-fn]").click();
    await expect(page.locator(`.results-list a[href="/school/${COMMUNITY}/"]`).first()).toBeVisible();
    await expect(page).toHaveURL(/fn=1/);
    for (const [q, id] of [["Eenchokay", COMMUNITY], ["Pikangikum", COMMUNITY], ["Batchewana", PINNED]]) {
      await page.goto(`/search/?q=${encodeURIComponent(q)}&fn=1`);
      await expect(page.locator(`.results-list a[href="/school/${id}/"]`).first(), q).toBeVisible();
    }
    // the suggestions under the header box offer them as one row
    await page.goto("/about/");
    await page.locator("#hq").fill("Pikangikum");
    await expect(page.locator("#hq-list")).toContainText("First Nation school");
    await expect(page.locator(`#hq-list a[href="/school/${COMMUNITY}/"]`)).toHaveCount(0);
    // Keewaytinook Internet High School teaches in Poplar Hill, among other communities
    await page.goto("/search/?q=Poplar%20Hill&fn=1");
    await expect(page.locator(".results-list .list li").first()).toContainText(/Keewaytinook|Poplar/);
  });

  test("Compare sets one beside a provincial school and says what the community holds", async ({ page }) => {
    const errors = watch(page);
    await page.goto(`/compare/?ids=${COMMUNITY},${PROVINCIAL}`);
    const root = page.locator("main");
    await expect(root).toContainText("Held by the community");
    await expect(root).toContainText("First Nation school");
    await expect(root).toContainText("Not part of a school board");
    expect(errors).toEqual([]);
  });

  test("Compare of First Nation schools only: one note about census figures, not a table of gaps", async ({ page }) => {
    const errors = watch(page);
    await page.goto(`/compare/?ids=${COMMUNITY},${TOWN}`);
    await expect(page.locator("#cmp-area .note")).toContainText("the community’s to share");
    await expect(page.locator("#cmp-area")).not.toContainText("Not shown for First Nation schools");
    expect(errors).toEqual([]);
  });

  test("a school that publishes no address shows none (no lone province)", async ({ page }) => {
    await page.goto("/school/F00016/"); // Morris Thomas Memorial Christian School, Lac Seul: no street, town or postal code published
    await expect(page.locator(".page-head h1 + p")).toHaveCount(0);
    const ld = await page.evaluate(() => [...document.querySelectorAll('script[type="application/ld+json"]')].map((s) => s.textContent).join(""));
    expect(ld).not.toContain("null");
  });

  test("the Map page shows First Nation schools and their communities by default, like every system", async ({ page }) => {
    await page.goto("/map/");
    const box = page.locator('[data-system="first-nation"]');
    await expect(box).toBeChecked(); // M4 (status check 2026-12-14): on from the start, never a second-class layer
    // no board or nearest-school areas exist for First Nation schools, so the area layers don't offer them
    await expect(page.locator('[data-area-system] option[value="first-nation"]')).toHaveCount(0);
    await mapReady(page, '[data-map="explore"]');
    const has = () => page.evaluate(() => !!document.querySelector('[data-map="explore"]')._map.getSource("communities"));
    await expect.poll(has, { timeout: 15_000 }).toBe(true);
    await expect(page.locator("[data-map-count]")).not.toHaveText("");
    await box.uncheck();
    await expect.poll(has).toBe(false);
    await box.check();
    await expect.poll(has, { timeout: 15_000 }).toBe(true);
  });

  test("city pages count First Nation schools apart from publicly funded ones", async ({ page }) => {
    await page.goto("/city/thunder-bay/");
    const summary = page.locator("[data-city-summary]");
    await expect(summary).toContainText("publicly funded");
    await expect(summary).toContainText(/First Nation school/);
    await expect(page.locator(`#schools a[href="/school/${TOWN}/"]`)).toBeVisible();
  });
});

test.describe("their own pages", () => {
  test("/first-nation-schools/ lists every one and filters by community", async ({ page }) => {
    const errors = watch(page);
    const meta = await (await page.request.get("/data/meta.json")).json();
    await page.goto("/first-nation-schools/");
    await expect(page.locator("[data-filter-item]")).toHaveCount(meta.counts.first_nation);
    await page.fill("[data-filter-input]", "Pikangikum");
    await expect(page.locator(`[data-filter-item]:visible a[href="/school/${COMMUNITY}/"]`)).toBeVisible();
    await mapReady(page, '[data-map="first-nation"]');
    await expect.poll(() => page.evaluate(() => !!document.querySelector('[data-map="first-nation"]')._map.getSource("communities"))).toBe(true);
    expect(errors).toEqual([]);
  });

  test("/for-first-nations/ covers correcting, removing, adding, sharing results and citing", async ({ page }) => {
    await page.goto("/for-first-nations/");
    for (const id of ["what", "why", "sources", "correct", "remove", "add", "send-results", "cite"]) await expect(page.locator(`#${id}`)).toBeVisible();
    await expect(page.locator("#remove + p")).toContainText("same day");
    await expect(page.locator('#remove + p + p a[href="/corrections/"]')).toBeVisible(); // and says how to ask
    await expect(page.locator('.subnav a[href="#send-results"]')).toBeVisible();
    // on a phone the card with the contact buttons comes before the long text, not after it
    await page.setViewportSize({ width: 390, height: 844 });
    const [aside, what] = await Promise.all([page.locator(".doc-aside").boundingBox(), page.locator("#what").boundingBox()]);
    expect(aside.y).toBeLessThan(what.y);
    await page.setViewportSize({ width: 1280, height: 720 });
    // the correction form knows a First Nation school has no board, and sends authorities to their page
    await page.goto("/corrections/?school=F00002"); // operator not confirmed yet
    const box = page.locator("[data-correction-school]");
    await expect(box).toContainText("First Nation school");
    await expect(box).not.toContainText("null");
    await expect(box.locator('a[href="/for-first-nations/#correct"]')).toBeVisible();
    await expect(page.locator('main a[href="/for-first-nations/"]')).toBeVisible();
    // the private directory says where First Nation schools went
    await page.goto("/private-schools/");
    await expect(page.locator('.note a[href="/first-nation-schools/"]')).toBeVisible();
    await page.goto("/");
    await expect(page.locator('footer a[href="/for-first-nations/"]')).toBeVisible();
    await expect(page.locator('main .more-ways a[href="/first-nation-schools/"]')).toBeVisible();
  });

  test("the old private-school address moves permanently to the school page, in both languages", async ({ page }) => {
    for (const [from, to] of [[`/private-school/${COMMUNITY}/`, `/school/${COMMUNITY}/`], [`/fr/private-school/${COMMUNITY}/`, `/fr/school/${COMMUNITY}/`]]) {
      const r = await page.request.get(from, { maxRedirects: 0 });
      expect(r.status(), from).toBe(301);
      expect(r.headers().location, from).toBe(to);
    }
    // and the directory no longer lists it
    const priv = await (await page.request.get("/private-schools/")).text();
    expect(priv).not.toContain(`/private-school/${COMMUNITY}/`);
  });

  test("evidence: a First Nation school page at 390 and 1280 px, and the list page", async ({ browser }) => {
    const shot = async (ctxOpts, url, file, map) => {
      const ctx = await browser.newContext(ctxOpts);
      const page = await ctx.newPage();
      await page.goto(url);
      if (map) await mapReady(page, map);
      await page.waitForTimeout(1500); // let tiles paint
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.screenshot({ path: path.join(EVIDENCE, file), fullPage: true });
      await ctx.close();
    };
    const phone = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true };
    await shot(phone, `/school/${COMMUNITY}/`, "fn-school-390.png", '[data-map="school"]');
    await shot({ viewport: { width: 1280, height: 900 } }, `/school/${COMMUNITY}/`, "fn-school-1280.png", '[data-map="school"]');
    await shot({ viewport: { width: 1280, height: 900 } }, "/first-nation-schools/", "fn-list-1280.png", '[data-map="first-nation"]');
  });

  test("phone: First Nation pages don't spill sideways", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    for (const url of [`/school/${COMMUNITY}/`, `/school/${TOWN}/`, "/first-nation-schools/", "/for-first-nations/", `/fr/school/${COMMUNITY}/`, "/fr/for-first-nations/"]) {
      await page.goto(url);
      expect(await noSpill(page), url).toBe(true);
    }
  });
});
