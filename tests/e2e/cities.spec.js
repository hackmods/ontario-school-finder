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
    await expect(page.locator("#schools .card").first()).toContainText("English public");
    await expect(page.locator("#schools")).toContainText("White Oaks");
    await expect(page.locator("#programs #french-immersion a.row-link").first()).toBeVisible();
    await expect(page.locator("#boards")).toContainText("Halton DSB");
    await expect(page.locator("#postal-areas a").first()).toHaveAttribute("href", /^\/fsa\/L6[A-Z]\/$/);
    await expect(page.locator("#nearby-places")).toContainText("Burlington");
    await expect(page.locator(".map canvas")).toBeVisible();
    // an address is not a boundary, and the page says so
    await expect(page.locator(".note").first()).toContainText("not an attendance boundary");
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
    await expect(page.locator("h1")).toContainText("St. Catharines");
    const r = await page.request.get("/city/st--catharines/");
    expect(r.status()).toBe(404);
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
    const sm = await (await page.request.get("/sitemap.xml")).text();
    expect(sm).toContain("/city/wallaceburg/</loc>");
    expect(sm).toContain("/fr/city/wallaceburg/</loc>");
    expect(sm).toContain("/cities/</loc>");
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
