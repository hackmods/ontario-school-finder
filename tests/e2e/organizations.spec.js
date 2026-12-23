// For organizations, the data dictionary and the change feed: the pages a library, agency, researcher or web reviewer reads
const { test, expect } = require("@playwright/test");

for (const lang of ["", "/fr"]) {
  test(`every download has its columns explained ${lang || "/en"}`, async ({ page, request }) => {
    await page.goto(`${lang}/data/`);
    await page.locator(".lede a").click();
    await expect(page).toHaveURL(new RegExp(`${lang}/data/dictionary/$`));
    const pack = await (await request.get("/data/datapackage.json")).json();
    expect(pack.resources.length).toBeGreaterThan(8);
    await expect(page.locator(".dict-file")).toHaveCount(pack.resources.length);
    for (const r of pack.resources) {
      const file = page.locator(`.dict-file#${r.name}`);
      await expect(file.locator("tbody tr")).toHaveCount(r.schema.fields.length);
      const head = (await (await request.get(`/data/${r.path}`)).text()).split(/\r?\n/, 1)[0].replace(/^\uFEFF/, "");
      expect(head).toBe(r.schema.fields.map((f) => f.name).join(","));
    }
    await page.locator("#schools > summary").click();
    await expect(page.locator("#schools code", { hasText: /^bsid$/ })).toBeVisible();
    await expect(page.locator("#json ~ .table-wrap code", { hasText: /^eqao$/ })).toBeVisible();
  });

  test(`the search box code on the organizations page searches this site ${lang || "/en"}`, async ({ page, baseURL }) => {
    await page.goto(`${lang}/for-organizations/`);
    const code = await page.locator("#search-code").textContent();
    expect(code).toContain(`${lang}/search/"`);
    expect(code).not.toMatch(/<script|onclick|<img/);
    // paste it into an empty page, as an organization would, and use it
    await page.setContent(code.replace(/action="https?:\/\/[^/]+/, `action="${baseURL}`));
    await page.getByRole("searchbox").fill("Ottawa");
    await page.getByRole("button").click();
    await expect(page).toHaveURL(new RegExp(`${lang}/search/\\?q=Ottawa$`));
    await expect(page.locator(".results-list a").first()).toBeVisible();
  });

  test(`every link pattern on the organizations page opens ${lang || "/en"}`, async ({ page, request }) => {
    await page.goto(`${lang}/for-organizations/`);
    const hrefs = await page.locator("main a[href^='/']").evaluateAll((a) => [...new Set(a.map((x) => x.getAttribute("href")))]);
    expect(hrefs.length).toBeGreaterThan(15);
    for (const h of hrefs) expect((await request.get(h)).status(), h).toBe(200);
    if (lang) for (const h of hrefs) expect(h.startsWith("/fr/") || /^\/(data\/.+\.json|build\.json|\.well-known)/.test(h), h).toBe(true);
  });

  test(`the change feed is a valid list of what is new ${lang || "/en"}`, async ({ page, request }) => {
    await page.goto(`${lang}/whats-new/`);
    const href = await page.locator('link[type="application/atom+xml"]').getAttribute("href");
    expect(href).toBe(`${lang}/whats-new/feed.xml`);
    const xml = await (await request.get(href)).text();
    const feed = await page.evaluate((x) => {
      const d = new DOMParser().parseFromString(x, "application/xml");
      return { bad: !!d.querySelector("parsererror"), lang: d.documentElement.getAttribute("xml:lang"), ids: [...d.querySelectorAll("entry > id")].map((e) => e.textContent), titles: [...d.querySelectorAll("entry > title")].map((e) => e.textContent) };
    }, xml);
    expect(feed.bad).toBe(false);
    expect(feed.lang).toBe(lang ? "fr" : "en");
    expect(feed.ids.length).toBeGreaterThan(20);
    expect(new Set(feed.ids).size).toBe(feed.ids.length);
    expect(feed.titles).toContain((await page.locator(".news-item h2").first().textContent()).trim());
  });
}

test("the French Data page is reached from French pages, and the language button keeps it", async ({ page }) => {
  await page.goto("/fr/about/");
  await page.locator(".site-footer a[href$='/data/']").click();
  await expect(page).toHaveURL(/\/fr\/data\/$/);
  await expect(page.locator("html")).toHaveAttribute("lang", "fr-CA");
  await page.goto("/data/");
  await page.locator(".site-header a[hreflang='fr']:visible").first().click();
  await expect(page).toHaveURL(/\/fr\/data\/$/);
});

test("a printed page carries its address and the date of the data", async ({ page }) => {
  await page.goto("/fr/guides/");
  await expect(page.locator(".print-foot")).toBeHidden();
  await page.emulateMedia({ media: "print" });
  await expect(page.locator(".print-foot")).toBeVisible();
  await expect(page.locator(".print-foot")).toContainText("/fr/guides/");
  await page.goto("/school/011517/");
  await expect(page.locator(".print-foot")).toHaveCount(1); // school pages keep their own longer line
});

test("the copy button keeps its own words, and is not offered without its script", async ({ page, browser, baseURL }) => {
  await page.goto("/for-organizations/");
  const button = page.locator("[data-copy]").first();
  await button.click();
  await expect(button).toHaveText(/Copied|Selected: press copy/);
  await expect(button).toHaveText("Copy the code", { timeout: 6000 });
  const plain = await browser.newContext({ javaScriptEnabled: false, baseURL });
  const still = await plain.newPage();
  await still.goto("/for-organizations/");
  await expect(still.locator("[data-copy]").first()).toBeHidden();
  await expect(still.locator("#search-code")).toBeVisible();
  await plain.close();
});

test("the data and about pages lead to the page for organizations", async ({ page }) => {
  for (const at of ["/data/", "/about/", "/fr/data/"]) {
    await page.goto(at);
    await expect(page.locator('main a[href$="/for-organizations/"]'), at).toHaveCount(1);
  }
});

// two or more to a row: the last card may not sit beside an empty place
for (const width of [600, 640, 768, 900, 950, 1000, 1060, 1280, 1920]) test(`no card is left alone beside a gap at ${width}px`, async ({ page }) => {
  await page.setViewportSize({ width, height: 900 });
  for (const at of ["/", "/guides/", "/guides/who-can-enrol/", "/guides/schools-outside-your-area/", "/guides/kindergarten-registration-by-board/", "/data/dictionary/", "/for-organizations/"]) {
    await page.goto(at);
    const gaps = await page.evaluate(() => [...document.querySelectorAll("main .explain, main .around, main .grid-3, main .org-cards")].flatMap((grid) => {
      const boxes = [...grid.children].map((el) => el.getBoundingClientRect()).filter((b) => b.width);
      const last = boxes.at(-1), perRow = (y) => boxes.filter((b) => Math.abs(b.top - y) < 4).length;
      const most = Math.max(...boxes.map((b) => perRow(b.top)));
      return boxes.length > 2 && most > 1 && grid.getBoundingClientRect().right - last.right > last.width * 0.6 ? [`${grid.className}: ${boxes.length} cards, ${most} a row`] : [];
    }));
    expect(gaps, at).toEqual([]);
  }
});
