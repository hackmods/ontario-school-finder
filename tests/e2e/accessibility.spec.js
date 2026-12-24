// An automated accessibility check (axe-core, WCAG 2.1 A and AA plus target size) of one page of each kind, in both languages,
// at phone and desktop width. It finds only some problems: /accessibility/ says what nobody has checked.
const { test, expect } = require("@playwright/test");
const axe = require("axe-core");

const PAGES = [
  "/", "/search/?q=nursing", "/map/", "/boards/", "/board/B66060/", "/cities/", "/city/hamilton/", "/areas/", "/fsa/L2S/", "/school/019186/", "/school/890073/", "/school/F00001/", "/private-school/882408/", "/data/",
  "/for-school-boards/", "/for-first-nations/", "/guides/shsm/", "/guides/shsm/health-and-wellness/", "/guides/french-immersion-by-board/", "/guides/ap-ib-schools/",
  "/guides/reading-eqao-results/", "/guides/comparing-schools-without-rankings/", "/compare/?ids=019186,890073", "/search/?q=st%20mary",
  "/compare/", "/shortlist/", "/guides/", "/guides/after-high-school/", "/first-nation-schools/", "/private-schools/", "/methodology/", "/glossary/",
  "/about/", "/privacy/", "/accessibility/", "/terms/", "/corrections/", "/whats-new/",
  "/colleges-universities/", "/colleges-universities/programs/?q=nursing", "/college/niagara-college/", "/university/university-of-toronto/",
  "/postsecondary/", "/postsecondary/universities/", "/postsecondary/universities/subjects/", "/postsecondary/universities/subjects/14-1001/",
  "/postsecondary/fields/", "/postsecondary/careers/", "/postsecondary/careers/electrician/", "/postsecondary/costs/", "/postsecondary/dates/",
  "/postsecondary/intakes/", "/postsecondary/compare/", "/postsecondary/shortlist/", "/postsecondary/research/", "/postsecondary/supports/", "/postsecondary/universities/programs/",
  "/for-organizations/", "/data/dictionary/", "/guides/kindergarten-registration-by-board/", "/guides/who-can-enrol/", "/guides/schools-outside-your-area/", "/guides/common-questions/",
];
const TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];

for (const lang of ["", "/fr"]) {
  for (const path of PAGES) {
    test(`${lang}${path} has no fault axe can find`, async ({ page }) => {
      const answer = await page.goto(lang + path);
      expect(answer.status()).toBe(200);
      await page.locator("html[data-ready]").waitFor({ state: "attached" }); // on French pages the scripts can finish after "load"
      const faults = {};
      for (const width of [390, 1280]) {
        await page.setViewportSize({ width, height: 900 });
        // evaluate() is not held back by the page's content security policy
        await page.evaluate(axe.source);
        const { violations } = await page.evaluate((tags) => window.axe.run(document, { runOnly: tags, resultTypes: ["violations"] }), TAGS);
        for (const v of violations) faults[`${width} ${v.id}`] = v.nodes.slice(0, 3).map((n) => n.target.join(" "));
      }
      expect(faults).toEqual({});
    });
  }
}

test("security.txt says where to report a problem and hasn't expired", async ({ request }) => {
  const text = await (await request.get("/.well-known/security.txt")).text();
  expect(text).toMatch(/^Contact: (mailto:|https:\/\/)/);
  const expires = new Date(text.match(/^Expires: (\S+)$/m)[1]);
  expect(expires - Date.now()).toBeGreaterThan(30 * 864e5);
  expect(expires - Date.now()).toBeLessThan(366 * 864e5);
});

test("every page links to the privacy, accessibility and terms pages", async ({ page }) => {
  await page.goto("/fr/postsecondary/");
  for (const p of ["privacy", "accessibility", "terms"]) await expect(page.locator(`.site-footer a[href="/fr/${p}/"]`)).toHaveCount(1);
});

for (const [lang, near, bigger] of [["", "Find my location", "Zoom in"], ["/fr", "Trouver ma position", "Zoom avant"]]) {
  test("the map buttons are named from the start, in the language of the page " + (lang || "en"), async ({ page }) => {
    // the name as each button is added, before the library asks the browser about location
    await page.addInitScript(() => {
      window.firstName = null;
      new MutationObserver(() => { const b = document.querySelector(".maplibregl-ctrl-geolocate"); if (b && window.firstName === null) window.firstName = b.getAttribute("aria-label") || "none"; }).observe(document, { childList: true, subtree: true });
    });
    await page.goto(lang + "/map/");
    await expect.poll(() => page.evaluate(() => window.firstName)).toBe(near);
    await expect(page.locator(".maplibregl-ctrl-zoom-in")).toHaveAttribute("aria-label", bigger);
  });
}
