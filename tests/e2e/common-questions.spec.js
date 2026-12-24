// /guides/common-questions/ and the searches that lead to it.
const { test, expect } = require("@playwright/test");
const GUIDE = "/guides/common-questions/";

for (const [prefix, lang, own] of [["", "en", "In French"], ["/fr", "fr", "En anglais"]])
  test(`the guide has every subject, and official links that say their language ${lang}`, async ({ page }) => {
    await page.goto(prefix + GUIDE);
    for (const id of ["homeschooling", "tutoring", "summer", "adults", "meals", "vaccines"]) {
      await expect(page.locator(`h2#${id}`)).toBeVisible();
      await expect(page.locator(`.subnav a[href="#${id}"]`)).toHaveCount(1);
      expect(await page.locator(`section:has(> .wrap > h2#${id}) .card`).count(), id).toBe(3);
      expect(await page.locator(`section:has(> .wrap > h2#${id}) .card:has(a[href^="https://"])`).count(), id).toBe(3); // each card has its page
    }
    const other = page.locator(`main .mini-links a[hreflang="${lang === "en" ? "fr" : "en"}"]`);
    expect(await other.count()).toBeGreaterThan(2);
    for (const a of await other.all()) await expect(a).toContainText(own);
    // a link inside a sentence says so too
    if (lang === "en") await expect(page.locator('p:has(> a[href*="carrefour"])')).toContainText("(in French)");
    const vaccines = page.locator('section:has(h2#vaccines) a[href*="ontario.ca"]');
    await expect(vaccines).toHaveAttribute("href", lang === "en" ? /ontario\.ca\/page\// : /ontario\.ca\/fr\/page\//);
    for (const width of [375, 768, 1280, 1920, 2560]) {
      await page.setViewportSize({ width, height: 850 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), String(width)).toBe(true);
    }
  });

const ASKED = [
  ["homeschooling", "homeschooling"], ["how do i homeschool my child", "homeschooling"], ["home school", "homeschooling"], ["tutoring", "tutoring"], ["homework help", "tutoring"],
  ["summer school", "summer"], ["night school", "summer"], ["ged", "adults"], ["high school diploma", "adults"], ["lunch program", "meals"], ["school uniforms", "meals"], ["dress code", "meals"],
  ["vaccines", "vaccines"], ["immunization records", "vaccines"], ["free homework help", "tutoring"], ["nutrition program", "meals"], ["continuing education", "summer"], ["tutering", "tutoring"], ["vacines", "vaccines"]];
const DEMANDES = [["école à la maison", "homeschooling"], ["faire l’école à la maison", "homeschooling"], ["DESO", "adults"], ["l’uniforme scolaire", "meals"], ["l’école d’été", "summer"], ["finir mon secondaire", "adults"], ["école secondaire en ligne", "adults"], ["aide aux devoirs gratuite", "tutoring"], ["cours de soir", "summer"], ["programme d’alimentation saine", "meals"], ["dossier d’immunisation", "vaccines"], ["aide aux devoirs", "tutoring"], ["cours d'été", "summer"], ["cours du soir", "summer"], ["petit déjeuner", "meals"], ["code vestimentaire", "meals"], ["vaccins", "vaccines"], ["uniforme", "meals"]];
for (const [prefix, list] of [["", ASKED], ["/fr", DEMANDES]])
  test(`everyday questions reach the right part of the guide ${prefix || "/en"}`, async ({ page }) => {
    for (const [q, at] of list) {
      await page.goto(`${prefix}/search/?q=${encodeURIComponent(q)}`);
      await expect(page.locator(`[data-guides] a[href="${prefix}${GUIDE}#${at}"]`).first(), q).toBeVisible();
      await expect(page.locator("[data-results]"), q).not.toContainText(prefix ? "Aucune école ne correspond" : "No schools match");
    }
  });

test("schools named with these words are still found by name", async ({ page }) => {
  await page.goto("/search/?q=" + encodeURIComponent("adult high school"));
  await expect(page.locator('[data-results] a[href^="/school/"]').first()).toContainText("Adult");
  await expect(page.locator(`[data-guides] a[href="${GUIDE}#adults"]`)).toBeVisible();
  await page.goto("/search/?q=summerside");
  await expect(page.locator('[data-results] a[href^="/school/"]').first()).toContainText("Summerside");
  await expect(page.locator("[data-guides]")).toHaveCount(0);
  await page.goto("/search/?q=" + encodeURIComponent("home school area")); // the school an address is given, not homeschooling
  await expect(page.locator('[data-guides] a[href="/boards/"]').first()).toBeVisible();
  await expect(page.locator(`[data-guides] a[href^="${GUIDE}"]`)).toHaveCount(0);
});

test("a subject colleges teach too keeps its programs, and a private school's uniform its list", async ({ page }) => {
  await page.goto("/search/?q=" + encodeURIComponent("nutrition program"));
  await expect(page.locator(`[data-guides] a[href="${GUIDE}#meals"]`)).toBeVisible();
  await expect(page.locator('[data-results] a[href*="/colleges-universities/programs/"]').first()).toBeVisible();
  await page.goto("/search/?q=" + encodeURIComponent("private school uniforms"));
  await expect(page.locator('[data-guides] a[href="/private-schools/"]')).toBeVisible(); // the whole list, not one searched for "uniforms"
  await page.goto("/search/?q=" + encodeURIComponent("montessori toronto"));
  await expect(page.locator('[data-guides] a[href^="/private-schools/"]')).toHaveAttribute("href", "/private-schools/?q=montessori%20toronto");
});

test("the suggestions and the home page lead to it too", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator(`main a[href="${GUIDE}"]`)).toBeAttached();
  const box = page.locator("main input[type=search]").first();
  await box.fill("homeschooling");
  await expect(page.locator(`[role=option][href="${GUIDE}#homeschooling"]`)).toBeVisible();
});

test("beside a subject, ordinary words are left as they were typed", async ({ page }) => {
  for (const [q, at] of [["how many vaccines are mandatory", "vaccines"], ["what do i need to homeschool in ontario", "homeschooling"], ["school uniform store", "meals"], ["how much is tutering", "tutoring"], ["summer school misisauga", "summer"]]) {
    await page.goto("/search/?q=" + encodeURIComponent(q));
    await expect(page.locator(`[data-guides] a[href="${GUIDE}#${at}"]`), q).toBeVisible();
    // only the two misspelled ones are put right
    const fixed = { "how much is tutering": "how much is tutoring", "summer school misisauga": "summer school mississauga" }[q];
    if (fixed) await expect(page.locator("[data-fixed]"), q).toContainText(`“${fixed}”`);
    else await expect(page.locator("[data-fixed]"), q).toHaveCount(0);
  }
  for (const q of ["play therapy", "mackenzie lynch", "shows for kids"]) { // one letter from "PLAR", "lunch" and "shots"
    await page.goto("/search/?q=" + encodeURIComponent(q));
    await expect(page.locator("[data-results]"), q).toContainText("No schools match"); // the search has run
    await expect(page.locator(`[data-guides] a[href^="${GUIDE}"]`), q).toHaveCount(0);
  }
});

test("a First Nation school named after a subject is still offered while typing", async ({ page }) => {
  await page.goto("/");
  const box = page.locator("main input[type=search]").first();
  await box.fill("Wahsa Distance Education Centre");
  await expect(page.locator(`[role=option][href="${GUIDE}#adults"]`)).toBeVisible();
  await expect(page.locator("[role=option]", { hasText: "First Nation" })).toBeVisible();
  await box.fill("schools in ohsweken"); // the little words are in no school's name
  await expect(page.locator('[role=option][href*="ohsweken"][href*="fn=1"]')).toContainText("5 First Nation schools match");
  await box.fill("catholic school moose factory"); // the page would show none of them
  await expect(page.locator(".suggest").first()).toContainText("No matches for “catholic school moose factory”");
  await box.fill("Dennis Franklin Cromarty High School");
  await expect(page.locator('[role=option][href*="Dennis"][href*="fn=1"]')).toBeVisible();
});

test("the suggestions and the results page put the same words right", async ({ page }) => {
  for (const [q, fixed, at] of [["tutering torono", "tutoring toronto", "tutoring"], ["vacines hamiltn", "vaccines hamilton", "vaccines"], ["nigth school", "night school", "summer"], ["lunh program", "lunch program", "meals"], ["breakfast porgram", "breakfast program", "meals"]]) {
    await page.goto("/");
    await page.locator("main input[type=search]").first().fill(q);
    await expect(page.locator(".suggest").first(), q).toContainText(`“${fixed}”`);
    await expect(page.locator(`[role=option][href="${GUIDE}#${at}"]`), q).toBeVisible();
    await page.goto("/search/?q=" + encodeURIComponent(q));
    await expect(page.locator("[data-fixed]"), q).toContainText(`“${fixed}”`);
    await expect(page.locator(`[data-guides] a[href="${GUIDE}#${at}"]`), q).toBeVisible();
  }
  for (const [q, at] of [["how many vaccines in hamilton", "vaccines"], ["vaccines for students", "vaccines"], ["tutoring price ottawa", "tutoring"], ["lunch supervisor", "meals"]]) {
    await page.goto("/search/?q=" + encodeURIComponent(q));
    await expect(page.locator(`[data-guides] a[href="${GUIDE}#${at}"]`), q).toBeVisible();
    await expect(page.locator("[data-fixed]"), q).toHaveCount(0);
  }
  await page.goto("/search/?q=" + encodeURIComponent("school uniforms brebuf")); // a long name is no ordinary word
  await expect(page.locator("[data-fixed]")).toContainText("“school uniforms brebeuf”");
  await page.goto("/fr/search/?q=" + encodeURIComponent("école d'été Hamiltn")); // what was right stays as it was typed
  await expect(page.locator("[data-fixed]")).toContainText("école d'été Hamilton");
  await page.goto("/search/?q=" + encodeURIComponent("bell times lisgr")); // beside this guide a school's name makes sense
  await expect(page.locator("[data-fixed]")).toContainText("“bell times lisgar”");
  await expect(page.locator('[data-results] a[href^="/school/"]').first()).toContainText("Lisgar");
});
