// Audit 5 (2026-12-21): the school side of the site. Corrections found by looking at failure states and at every built page.
const { test, expect } = require("@playwright/test");
const fs = require("fs");
const path = require("path");

const DIST = path.join(__dirname, "..", "..", "site", "dist");

test("no page prints None for a First Nation school whose operator isn't confirmed", () => {
  const bad = [];
  for (const root of ["city", "fsa", "school", "fr/city", "fr/fsa"]) {
    for (const d of fs.readdirSync(path.join(DIST, root))) {
      const f = path.join(DIST, root, d, "index.html");
      if (fs.existsSync(f) && />\s*None\s+·|·\s+None\s*</.test(fs.readFileSync(f, "utf8"))) bad.push(`${root}/${d}`);
    }
  }
  expect(bad).toEqual([]);
});

test("a First Nation school without a confirmed operator is still described", async ({ page }) => {
  await page.goto("/city/atikokan/");
  await expect(page.locator('a[href="/school/F00012/"], .tiles .s').filter({ hasText: "First Nation school" }).first()).toBeVisible();
});

for (const [lang, map, list] of [["", "didn’t load, so the map shows none", "Your list is still saved"], ["/fr", "ne s’est pas chargée", "Votre liste est toujours enregistrée"]]) {
  test(`the map says so when the school list doesn't load ${lang || "en"}`, async ({ page }) => {
    await page.route("**/data/schools-index.json*", (r) => r.abort());
    await page.goto(lang + "/map/");
    await expect(page.locator("[data-map-count]")).toContainText(map);
  });
  test(`the shortlist keeps its schools and says so when the school list doesn't load ${lang || "en"}`, async ({ page }) => {
    await page.goto(lang + "/school/019186/");
    await page.locator("[data-shortlist-toggle]").first().click();
    await page.route("**/data/schools-index.json*", (r) => r.abort());
    await page.goto(lang + "/shortlist/");
    await expect(page.locator("[data-shortlist-root]")).toContainText(list);
    await expect(page.locator("[data-sl-list] a").first()).toContainText("Anna McCrea");
  });
}

test("a school whose Ministry link is dead shows the address its board uses, and says so", async ({ page }) => {
  await page.goto("/school/890073/");
  await expect(page.getByRole("link", { name: "School website" })).toHaveAttribute("href", "https://www.tvdsb.ca/lucas");
  await expect(page.locator("[data-website-found]")).toContainText("Thames Valley DSB");
  await expect(page.locator("[data-website-note]")).toHaveCount(0);
});

test("private schools that share a name have different page titles", async ({ page }) => {
  const titles = [];
  for (const n of ["668541", "884856", "883700", "884526"]) { await page.goto(`/private-school/${n}/`); titles.push(await page.title()); }
  expect(new Set(titles).size).toBe(4);
});
