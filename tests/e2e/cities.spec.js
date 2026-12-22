// City and town pages, the links to them, and the structured data search engines read.
const { test, expect } = require("@playwright/test");

function watch(page) {
  const errors = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(String(e)));
  return errors;
}

async function structured(page) {
  // every block must be valid JSON; return them by type
  const blocks = await page.locator('script[type="application/ld+json"]').allTextContents();
  const out = {};
  for (const b of blocks) {
    const j = JSON.parse(b);
    out[j["@type"]] = j;
  }
  return out;
}

test.describe("city and town pages", () => {
  test("Oakville: schools by system and level, programs, boards, postal areas, nearby places, a map", async ({ page }) => {
    const errors = watch(page);
    await page.goto("/city/oakville/");
    await expect(page).toHaveTitle(/^Schools in Oakville, Ontario/);
    await expect(page.locator("h1")).toHaveText("Schools in Oakville");
    await expect(page.locator("[data-city-summary]")).toContainText(/\d+ publicly funded schools have an address in Oakville: \d+ elementary and \d+ secondary, from \d+ school boards\./);
    await expect(page.locator("#schools .city-group").first()).toContainText("English public");
    // at a glance: every number is that group's count and jumps to its list
    const cell = page.locator("#glance tbody tr").first().locator("td a").first();
    await expect(cell).toHaveAttribute("href", "#g-english-public-elementary");
    expect(Number(await cell.textContent())).toBe(await page.locator("#g-english-public-elementary .tiles > li").count());
    await expect(page.locator("#schools")).toContainText("White Oaks");
    await expect(page.locator("#programs #french-immersion a.row-link").first()).toBeVisible();
    await expect(page.locator("#programs #ap a.row-link").first()).toBeVisible(); // Oakville has AP schools
    await expect(page.locator('#programs .block-intro a[href="/guides/ap-ib-schools/"]')).toHaveCount(1);
    await expect(page.locator("#boards")).toContainText("Halton DSB");
    await expect(page.locator("#postal-areas a").first()).toHaveAttribute("href", /^\/fsa\/L6[A-Z]\/$/);
    await expect(page.locator("#nearby-places")).toContainText("Burlington");
    await expect(page.locator(".map canvas")).toBeVisible();
    // an address is not a boundary, and the page says so
    await expect(page.locator("#glance")).toContainText("not an attendance boundary");
    const ld = await structured(page);
    expect(ld.BreadcrumbList.itemListElement.map((x) => x.name)).toEqual(["Home", "Cities and towns", "Oakville"]);
    expect(ld.BreadcrumbList.itemListElement[1].item).toMatch(/\/cities\/$/);
    expect(errors).toEqual([]);
  });

  test("a place with one school also lists the closest schools outside it, labelled", async ({ page }) => {
    await page.goto("/city/kintore/");
    await expect(page.locator("[data-city-summary]")).toContainText("1 publicly funded school has an address in Kintore.");
    await expect(page.locator("[data-city-summary]")).toContainText("closest schools outside Kintore");
    await expect(page.locator("#schools")).toContainText("nearby, in");
    await expect(page.locator("#schools h3").first()).toContainText("(1)"); // the count is this place's schools only
  });

  test("spellings that differ only in punctuation are one place", async ({ page }) => {
    await page.goto("/city/st-catharines/");
    await expect(page.locator("h1")).toHaveText(/^Schools in St\.? Catharines$/);
    expect(await page.locator("#schools .tiles > li").count()).toBeGreaterThan(40); // both spellings' schools
  });

  test("the index lists every place, and French pages pair with English ones", async ({ page }) => {
    await page.goto("/cities/");
    await expect(page.locator("h1")).toHaveText("Schools by city or town");
    expect(await page.locator('a[href^="/city/"]').count()).toBeGreaterThan(600);
    await page.goto("/fr/city/oakville/");
    await expect(page.locator("h1")).toHaveText("Écoles à Oakville");
    await expect(page.locator('link[hreflang="en-CA"]')).toHaveAttribute("href", /\/city\/oakville\/$/);
    await expect(page.locator("#schools a.row-link").first()).toHaveAttribute("href", /^\/fr\/school\//);
    const ld = await structured(page);
    expect(ld.BreadcrumbList.itemListElement[2].item).toMatch(/\/fr\/city\/oakville\/$/);
  });

  test("school, postal-area and board pages link to their cities; the sitemap lists them", async ({ page }) => {
    await page.goto("/school/000078/");
    await expect(page.locator('.facts a[href="/city/wallaceburg/"]')).toHaveText("Schools in Wallaceburg");
    await page.goto("/fsa/N8A/");
    await expect(page.locator('[data-fsa-places] a[href="/city/wallaceburg/"]')).toBeVisible();
    await page.goto("/board/B66036/");
    await expect(page.locator('#places a[href="/city/wallaceburg/"]')).toBeVisible();
    const sm = async (name) => (await page.request.get(`/sitemaps/${name}.xml`)).text();
    expect(await sm("cities-en")).toContain("/city/wallaceburg/</loc>");
    expect(await sm("cities-fr")).toContain("/fr/city/wallaceburg/</loc>");
    expect(await sm("pages-en")).toContain("/cities/</loc>");
  });
});

test.describe("city pages use the room they have", () => {
  const columns = (loc) => loc.evaluate((ul) => new Set([...ul.children].map((li) => Math.round(li.getBoundingClientRect().left))).size);

  test("wide: summary beside the map, school lists in several columns, extras side by side", async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.goto("/city/oakville/");
    const glance = await page.locator("#glance").boundingBox();
    const map = await page.locator(".city-top .map").boundingBox();
    expect(map.x).toBeGreaterThan(glance.x + glance.width - 1);
    expect(Math.abs(map.y - glance.y)).toBeLessThan(4);
    expect(await columns(page.locator("#g-english-public-elementary .tiles"))).toBeGreaterThanOrEqual(4);
    const boards = await page.locator("#boards").boundingBox();
    const near = await page.locator("#nearby-places").boundingBox();
    expect(Math.abs(boards.y - near.y)).toBeLessThan(4);
    // no row is stretched across the page
    expect((await page.locator("#schools .tiles > li").first().boundingBox()).width).toBeLessThan(420);
  });

  test("phone: one column, nothing spills sideways, tap targets are 44px", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    for (const url of ["/city/oakville/", "/fr/city/ottawa/", "/city/kintore/"]) {
      await page.goto(url);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
      // open what a phone folds away, so the whole page is measured
      if (await page.locator("#schools [data-phone-limit]").count()) await page.waitForLoadState("networkidle");
      await page.evaluate(() => document.querySelectorAll(".limit-more, .fold-btn[aria-expanded=false]").forEach((b) => b.click()));
      expect(await columns(page.locator(".tiles").first())).toBe(1);
      const small = await page.evaluate(() => [...document.querySelectorAll("#glance a, .chip-link, .mini-links a, .tiles a")].filter((a) => a.getBoundingClientRect().height < 44).length);
      expect(small).toBe(0);
    }
  });

  test("filter by school name narrows the lists and hides empty groups", async ({ page }) => {
    await page.goto("/city/oakville/");
    const all = await page.locator("#schools [data-filter-item]").count();
    await page.fill("[data-filter-input]", "white oaks");
    await expect(page.locator("#schools [data-filter-item]:visible")).toHaveCount(1);
    await expect(page.locator("#schools [data-filter-status]")).toHaveText(`Showing 1 of ${all}`);
    await expect(page.locator("#g-english-public-elementary")).toBeHidden();
    await page.fill("[data-filter-input]", "zzzz");
    await expect(page.locator("#schools [data-filter-status]")).toHaveText("No school here matches that name.");
    await page.fill("[data-filter-input]", "");
    await expect(page.locator("#schools [data-filter-item]:visible")).toHaveCount(all);
    // a small place has no filter box
    await page.goto("/city/kintore/");
    await expect(page.locator("[data-filter-input]")).toHaveCount(0);
  });

  test("the places index filters as you type and uses many columns on a wide screen", async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.goto("/cities/");
    expect(await page.locator("#letter-B + .cols").evaluate((el) => new Set([...el.children].map((a) => Math.round(a.getBoundingClientRect().left))).size)).toBeGreaterThanOrEqual(5);
    await page.fill("[data-filter-input]", "st cath");
    await expect(page.locator("[data-filter-item]:visible")).toHaveCount(1);
    await expect(page.locator("[data-filter-item]:visible")).toHaveText(/St\.? Catharines/);
    await expect(page.locator("#letter-A")).toBeHidden();
  });
});

test.describe("structured data", () => {
  test("home describes the site and its search; the Data page describes the downloads", async ({ page }) => {
    await page.goto("/");
    const home = await structured(page);
    expect(home.WebSite.potentialAction.target.urlTemplate).toMatch(/\/search\/\?q=\{search_term_string\}$/);
    await page.goto("/data/");
    const data = await structured(page);
    expect(data.Dataset.distribution.length).toBeGreaterThanOrEqual(6);
    expect(data.Dataset.distribution[0].contentUrl).toMatch(/\/data\/downloads\/schools\.csv$/);
  });

  test("school, board and postal-area pages carry their breadcrumb", async ({ page }) => {
    for (const [url, last] of [["/school/000078/", "A A Wright Public School"], ["/board/B66036/", "Lambton Kent DSB"], ["/fsa/N8A/", "N8A"]]) {
      await page.goto(url);
      const ld = await structured(page);
      const items = ld.BreadcrumbList.itemListElement;
      expect(items[0].name).toBe("Home");
      expect(items[items.length - 1].name).toBe(last);
      expect(items[items.length - 1].item).toContain(url);
    }
    await page.goto("/school/000078/");
    expect((await structured(page)).ElementarySchool.address.addressLocality).toBe("Wallaceburg");
  });

  test("the IndexNow key file is served at the site root", async ({ page }) => {
    const sm = await page.request.get("/5e0cb0c1d7aa87b1fa3d9d307cb74fc3.txt");
    expect(sm.status()).toBe(200);
    expect((await sm.text()).trim()).toBe("5e0cb0c1d7aa87b1fa3d9d307cb74fc3");
  });
});
