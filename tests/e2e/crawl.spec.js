// What search engines are told to crawl: robots.txt, the sitemap index and its sitemaps, and the links on school
// pages that only repeat another page (Search Console listed them as "Alternate page with proper canonical tag").
const { test, expect } = require("@playwright/test");

const SITE = "https://ontarioschoolfinder.ca";

test.describe("crawling", () => {
  test("robots.txt keeps query-string copies of Compare, Corrections and Search out of the crawl", async ({ page }) => {
    const robots = await (await page.request.get("/robots.txt")).text();
    for (const p of ["/compare/?", "/corrections/?", "/search/?", "/fr/compare/?", "/fr/corrections/?", "/fr/search/?"]) {
      expect(robots).toContain(`Disallow: ${p}\n`);
    }
    // the pages themselves, and everything a page needs to render, stay crawlable
    expect(robots).not.toMatch(/Disallow: \/(fr\/)?(compare|corrections|search)\/\n/);
    expect(robots).not.toMatch(/Disallow: \/(static|data)/);
    expect(robots).toContain(`Sitemap: ${SITE}/sitemap.xml`);
  });

  test("the sitemap is an index of one sitemap per kind of page and language, with matching hreflang", async ({ page }) => {
    const index = await (await page.request.get("/sitemap.xml")).text();
    expect(index).toContain("<sitemapindex");
    const files = [...index.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
    const kinds = ["pages", "schools", "boards", "areas", "cities", "private-schools", "post-secondary", "college-programs", "program-browse"];
    expect(files.sort()).toEqual(kinds.flatMap((k) => [`${SITE}/sitemaps/${k}-en.xml`, `${SITE}/sitemaps/${k}-fr.xml`]).sort());
    const en = await (await page.request.get("/sitemaps/schools-en.xml")).text();
    const fr = await (await page.request.get("/sitemaps/schools-fr.xml")).text();
    const count = (xml) => (xml.match(/<url>/g) || []).length;
    expect(count(en)).toBeGreaterThan(4000);
    expect(count(fr)).toBe(count(en));
    expect(en).toContain(`<loc>${SITE}/school/000078/</loc>`);
    expect(en).not.toContain(`<loc>${SITE}/fr/`);
    expect(fr).toContain(`<loc>${SITE}/fr/school/000078/</loc>`);
    // the same codes as the page head: en-CA, fr-CA and x-default (English)
    expect(en).toContain(`hreflang="en-CA" href="${SITE}/school/000078/"`);
    expect(en).toContain(`hreflang="fr-CA" href="${SITE}/fr/school/000078/"`);
    expect(en).toContain(`hreflang="x-default" href="${SITE}/school/000078/"`);
    expect(en).not.toMatch(/hreflang="(en|fr)"/);
    // every guide that was built is in the pages sitemap, not a hand-kept list
    const pages = await (await page.request.get("/sitemaps/pages-en.xml")).text();
    const guides = await (await page.request.get("/guides/")).text();
    const slugs = [...guides.matchAll(/guide-card" href="\/guides\/([a-z-]+)\/"/g)].map((m) => m[1]);
    expect(slugs.length).toBeGreaterThan(4);
    for (const slug of slugs) expect(pages).toContain(`<loc>${SITE}/guides/${slug}/</loc>`);
    expect(pages).toContain(`<loc>${SITE}/guides/after-high-school/</loc>`);
  });

  test("school pages don't ask crawlers to follow the correction form or Compare links", async ({ page }) => {
    for (const url of ["/school/000078/", "/fr/school/000078/"]) {
      await page.goto(url);
      const links = page.locator('a[href*="/corrections/?"], a[href*="/compare/?"]');
      expect(await links.count()).toBeGreaterThan(0);
      for (const rel of await links.evaluateAll((as) => as.map((a) => a.rel))) expect(rel).toBe("nofollow");
      // the canonical is the page itself
      await expect(page.locator('link[rel="canonical"]')).toHaveAttribute("href", SITE + url);
    }
  });
});
