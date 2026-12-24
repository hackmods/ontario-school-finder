// The names people use for a school board, a college or a university work in every search box, as they do in the site search.
const { test, expect } = require("@playwright/test");

test("a board's initials and short name filter every list of boards", async ({ page }) => {
  for (const [path, box] of [["/guides/schools-outside-your-area/", "#move-board"], ["/guides/kindergarten-registration-by-board/", "#kg-board"], ["/guides/french-immersion-by-board/", "#fi-board"]]) {
    await page.goto(path);
    for (const [typed, name] of [["hwdsb", "Hamilton-Wentworth DSB"], ["DSBN", "DSB Niagara"], ["tdsb", "Toronto DSB"]]) {
      await page.locator(box).fill(typed);
      const shown = page.locator("[data-filter-item]:visible");
      await expect(shown, `${path} ${typed}`).toHaveCount(1);
      await expect(shown).toContainText(name);
    }
  }
  await page.goto("/guides/ap-ib-schools/");
  await page.locator("#apf").fill("tdsb");
  await expect(page.locator("[data-filter-item]:visible").first()).toContainText("Toronto DSB");
});

for (const lang of ["", "/fr"])
  test("the college and university list knows former and short names " + (lang || "/en"), async ({ page }) => {
    await page.goto(lang + "/colleges-universities/");
    for (const [typed, id] of [["tmu", "toronto-metropolitan-university"], ["ryerson", "toronto-metropolitan-university"], ["UofT", "university-of-toronto"], ["uoit", "ontario-tech-university"], ["uOttawa", "university-of-ottawa"]]) {
      await page.locator("#psf").fill(typed);
      const shown = page.locator("[data-filter-item]:visible");
      await expect(shown, typed).toHaveCount(1);
      await expect(shown.locator("a").first()).toHaveAttribute("href", `${lang}/university/${id}/`);
    }
  });

test("the university program search and the comparison know them too", async ({ page }) => {
  await page.goto("/postsecondary/universities/programs/");
  for (const typed of ["uoft", "tmu", "ryerson", "uoit", "uottawa"]) {
    await page.locator("#dg-q").fill(typed);
    await expect(page.locator("main"), typed).not.toContainText("No listed program matches that.");
    await expect(page.locator("main"), typed).toContainText(/\d+ listed programs?|This site has no program list for/);
  }
  await page.goto("/postsecondary/compare/");
  await page.locator("#cmp-search").fill("uoft");
  await expect(page.locator("#cmp-matches [data-add]")).toHaveCount(1);
  await expect(page.locator("#cmp-matches [data-add]")).toContainText("University of Toronto");
});
