// Approval pages: what graduates in the field earn (Statistics Canada), and the link into the college's own program search.
const { test, expect } = require("@playwright/test");
const programs = require("../../site/data/college-programs.json");
const earnings = require("../../site/data/earnings.json").tables.two;
const searches = require("../../site/post-secondary/program-search.json");

const rows = Object.entries(programs.colleges).flatMap(([college, list]) => list.filter((p) => !p.non_credit).map((p) => ({ ...p, college })));
const url = (p) => `/colleges-universities/programs/${p.approval_id}/`;
const category = { Certificate: "3", Diploma: "4", "Advanced Diploma": "4", "Graduate Certificate": "5", "Bachelor's degree (Baccalaureate)": "7" };
const cell = (p) => earnings.cells[category[p.credential]]?.[p.cip.slice(0, 2)];
const first = (credential) => rows.find((p) => p.credential === credential && cell(p)?.median);
const digits = (text) => Number(text.replace(/\D/g, ""));
const badge = { "": "All Ontario graduates in this field, not this program", "/fr": "Tous les diplômés de l’Ontario dans ce domaine, pas ceux de ce programme" };
const notes = {
  Diploma: { "": "two-year diplomas and three-year advanced diplomas together", "/fr": "diplômes de deux ans et les diplômes de niveau avancé de trois ans" },
  "Graduate Certificate": { "": "other programs taken after a certificate or diploma", "/fr": "certificats d’études supérieures" },
  "Bachelor's degree (Baccalaureate)": { "": "from colleges and universities together", "/fr": "des collèges et des universités" },
};

for (const lang of ["", "/fr"]) {
  for (const [credential, note] of Object.entries(notes)) {
    test(`${credential}: the figure has its badge, note and source ${lang || "EN"}`, async ({ page }) => {
      const p = first(credential);
      await page.goto(lang + url(p));
      const block = page.locator('[data-outcome="earnings"]');
      await expect(block.locator(".badge")).toHaveText(badge[lang]);
      await expect(block).toContainText(note[lang]);
      expect(digits(await block.locator("strong.big").textContent())).toBe(cell(p).median);
      await expect(block.locator(".period")).toContainText(earnings.cohort);
      await expect(block.locator("a.ref")).toHaveAttribute("href", /^https:\/\/www150\.statcan\.gc\.ca\//);
    });
  }

  test(`An unpublished figure is a sentence, and a field the table lacks has no section ${lang || "EN"}`, async ({ page }) => {
    const hidden = rows.find((p) => cell(p)?.why === "suppressed");
    await page.goto(lang + url(hidden));
    await expect(page.locator('[data-outcome="earnings"]')).toContainText(lang ? "Statistique Canada ne publie pas ce chiffre" : "Statistics Canada does not publish this figure");
    await expect(page.locator('[data-outcome="earnings"] .big')).toHaveCount(0);
    const carried = new Set(Object.values(earnings.cells).flatMap(Object.keys));
    await page.goto(lang + url(rows.find((p) => !carried.has(p.cip.slice(0, 2)))));
    await expect(page.locator('[data-outcome="earnings"]')).toHaveCount(0);
  });

  test(`Only a checked college has a search link, with the whole title in it ${lang || "EN"}`, async ({ browser }) => {
    const context = await browser.newContext({ javaScriptEnabled: false });
    const page = await context.newPage();
    const open = async (id, find = () => true) => {
      await page.goto(lang + url(rows.find((p) => p.college === id && find(p))));
      return page.locator("[data-program-search]");
    };
    const label = { program: lang ? "Trouver ce programme sur le site du collège" : "Find this program on the college’s site", site: lang ? "Chercher sur le site du collège" : "Search the college’s site" };
    for (const id of ["sheridan-college", "fleming-college"]) {
      const link = await open(id, (p) => /^[A-Z][a-z]+ [A-Z][a-z]+$/.test(p.aps_title));
      const row = searches.find((s) => s.id === id);
      await expect(link).toHaveText(label[row.kind]);
      await expect(link).toHaveAttribute("rel", "noopener");
      const title = (await page.locator("h1").textContent()).trim();
      await expect(link).toHaveAttribute("href", row.template.replace("{q}", encodeURIComponent(title)));
      await expect(page.locator(".ps-split")).toContainText(lang ? "Le nom utilisé par le collège peut être légèrement différent." : "The college may use a slightly different name.");
    }
    const french = await open("la-cite-collegiale", (p) => p.aps_title === "Hygiène dentaire");
    await expect(french).toHaveAttribute("href", "https://www.collegelacite.ca/programmes?search=Hygi%C3%A8ne%20dentaire");
    for (const id of Object.keys(programs.colleges).filter((id) => !searches.some((s) => s.id === id))) {
      await expect(await open(id)).toHaveCount(0);
      await expect(page.locator(".ps-split .btn-primary")).toHaveCount(1);
    }
    await context.close();
  });

  test(`Approval pages fit every width ${lang || "EN"}`, async ({ page }) => {
    for (const p of [first("Diploma"), first("Bachelor's degree (Baccalaureate)"), rows.find((r) => r.college === "niagara-college")]) {
      await page.goto(lang + url(p));
      for (const width of [320, 375, 768, 1280, 1920]) {
        await page.setViewportSize({ width, height: 900 });
        expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), url(p) + " at " + width).toBe(true);
        // the page clips what sticks out, so measure the cards themselves
        const out = await page.evaluate(() => [...document.querySelectorAll(".ps-split *, [data-outcome] *")]
          .filter((el) => el.getBoundingClientRect().right > document.documentElement.clientWidth + 1).map((el) => el.outerHTML.slice(0, 80)));
        expect(out, url(p) + " sticks out at " + width).toEqual([]);
      }
    }
  });
}

test("College profiles carry the same notes, and say how the credential is chosen", async ({ page }) => {
  await page.goto("/college/cambrian-college/");
  const line = page.locator(".ps-earn li", { hasText: "in Health professions" });
  expect(digits(await line.locator(".big").textContent())).toBe(earnings.cells["4"]["51"].median);
  await expect(line).toContainText("This covers two-year diplomas and three-year advanced diplomas together.");
  await expect(page.locator("#outcomes")).toContainText("diplomas and advanced diplomas are counted together");
});
