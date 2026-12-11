// Colleges and universities: a list of their own, apart from schools. A to Z, never ranked, each figure beside
// Ontario's, and never part of a school's figures. Every high school page names the nearest campuses.
const path = require("path");
const { test, expect } = require("@playwright/test");

const EVIDENCE = path.join(__dirname, "..", "..", "evidence");
const COLLEGE = "/college/mohawk-college/";
const UNIVERSITY = "/university/mcmaster-university/";
const SECONDARY = "898848"; // Bernie Custis Secondary School, Hamilton
const ELEMENTARY = "000078"; // A A Wright Public School, Wallaceburg
const GUIDE = "/guides/after-high-school/";
const TRANSITIONS = JSON.parse(require("fs").readFileSync(path.join(__dirname, "..", "..", "site", "data", "transitions.json"), "utf8"));
const UNPINNED_TOWN = "810916"; // St Joseph's High School, St. Thomas: Fanshawe's St. Thomas campus has no pin, so it's measured to its postal area
const FN_TOWN = "663921"; // Dennis Franklin Cromarty High School, Thunder Bay: no agreed pin, measured from its postal area

function watch(page) {
  const errors = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(String(e)));
  return errors;
}
const noSpill = (page) => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth);
async function mapReady(page, sel) {
  await page.locator(sel).scrollIntoViewIfNeeded();
  await page.waitForFunction((s) => {
    const m = document.querySelector(s)?._map;
    return m && m.loaded();
  }, sel, { timeout: 30_000 });
}

test.describe("Colleges and universities list", () => {
  test("A to Z by kind, no figures in the list, and says what isn't listed yet", async ({ page }) => {
    const errors = watch(page);
    await page.goto("/colleges-universities/");
    await expect(page.locator("h1")).toHaveText("Colleges and universities in Ontario");
    for (const id of ["#colleges", "#universities"]) {
      const names = await page.locator(`${id} li .t`).allTextContents();
      expect(names.length).toBeGreaterThan(15);
      const sorted = [...names].sort((a, b) => a.localeCompare(b, "en", { sensitivity: "base" }));
      expect(names).toEqual(sorted);
      // a list, not a table of numbers: no figure in any row
      for (const s of await page.locator(`${id} li`).allTextContents()) expect(s).not.toMatch(/\d/);
    }
    await expect(page.locator("main")).toContainText("never ranked");
    await expect(page.locator("main")).toContainText("Indigenous Institutes");
    await page.fill("[data-filter-input]", "mohawk");
    await expect(page.locator('[data-filter-item]:visible a[href="/college/mohawk-college/"]')).toHaveCount(1);
    expect(errors).toEqual([]);
  });
});

test.describe("An institution page", () => {
  test("a college: campuses, students, outcomes and OSAP each beside Ontario, charts with tables, sources linked", async ({ page }) => {
    const errors = watch(page);
    await page.goto(COLLEGE);
    await expect(page.locator("h1")).toContainText("Mohawk College");
    await expect(page.locator("#campuses table tbody tr").first()).toBeVisible();
    await expect(page.locator("#students table")).toHaveCount(1);
    await expect(page.locator("#outcomes")).toContainText("All Ontario colleges");
    await expect(page.locator("#osap")).toContainText("© King’s Printer for Ontario. Reproduced for non-commercial use");
    await expect(page.locator("#not-published")).toContainText("Tuition");
    await expect(page.locator('a[href*="ontariocolleges.ca"]').first()).toBeVisible();
    const links = page.locator("#sources a[href^='http']");
    expect(await links.count()).toBeGreaterThan(3);
    const ld = await page.evaluate(() => [...document.querySelectorAll('script[type="application/ld+json"]')].map((s) => JSON.parse(s.textContent)));
    expect(ld.some((x) => x["@type"] === "CollegeOrUniversity")).toBe(true);
    expect(errors).toEqual([]);
  });

  test("a university shows the graduate survey, not college measures", async ({ page }) => {
    await page.goto(UNIVERSITY);
    await expect(page.locator("#outcomes")).toContainText("Ontario University Graduate Survey");
    await expect(page.locator("#outcomes")).not.toContainText("Key Performance Indicators");
    await expect(page.locator('a[href*="ouac.on.ca"]').first()).toBeVisible();
  });

  test("the French page exists and is in French", async ({ page }) => {
    await page.goto(`/fr${COLLEGE}`);
    await expect(page.locator("html")).toHaveAttribute("lang", /^fr/);
    await expect(page.locator(".crumbs a").first()).toHaveText("Accueil");
  });
});

test.describe("Campuses beside schools", () => {
  test("a city page lists the campuses there, apart from its schools", async ({ page }) => {
    await page.goto("/city/hamilton/");
    const sec = page.locator("#post-secondary");
    await expect(sec).toBeVisible();
    await expect(sec.locator(`a[href="${COLLEGE}"]`).first()).toBeVisible();
    await expect(sec.locator(`a[href="${UNIVERSITY}"]`).first()).toBeVisible();
    await expect(sec).toContainText("not part of any school figure");
  });

  test("a high school names the nearest college and university campus, as the crow flies", async ({ page }) => {
    await page.goto(`/school/${SECONDARY}/`);
    const card = page.locator("#after-high-school");
    await expect(card).toContainText("Nearest college campus");
    await expect(card).toContainText("Nearest university campus");
    await expect(card).toContainText("km");
    await expect(card).toContainText("Straight-line distance");
    await expect(card.locator('a[href^="/college/"]')).toHaveCount(1);
    await expect(card.locator('a[href^="/university/"]')).toHaveCount(1);
    await expect(card.locator('a[href="/guides/after-high-school/"]')).toHaveCount(1);
  });

  test("a campus with no pin still counts, measured to its postal area and marked about", async ({ page }) => {
    await page.goto(`/school/${UNPINNED_TOWN}/`);
    const card = page.locator("#after-high-school");
    const col = card.locator("li", { hasText: "Nearest college campus" });
    await expect(col.locator('a[href="/college/fanshawe-college/"]')).toHaveCount(1);
    await expect(col).toContainText(/about [\d.]+[  ]km/); // a no-break space keeps the distance with its unit
    await expect(card).toContainText("“About”: that campus has no pin yet");
  });

  test("an elementary school has no nearest-campus card", async ({ page }) => {
    await page.goto(`/school/${ELEMENTARY}/`);
    await expect(page.locator("#after-high-school")).toHaveCount(0);
  });

  test("a First Nation high school with no pin says where the distance is measured from", async ({ page }) => {
    await page.goto(`/school/${FN_TOWN}/`);
    const card = page.locator("#after-high-school");
    await expect(card).toContainText("Nearest college campus");
    await expect(card).toContainText("from a point inside postal area");
  });

  test("the Map leaves campuses off until ticked, then draws them as their own layer", async ({ page }) => {
    await page.goto("/map/");
    const box = page.locator("[data-campuses]");
    await expect(box).not.toBeChecked();
    await mapReady(page, '[data-map="explore"]');
    const has = () => page.evaluate(() => !!document.querySelector('[data-map="explore"]')._map.getSource("campuses"));
    await expect.poll(has).toBe(false);
    await box.check();
    await expect.poll(has, { timeout: 15_000 }).toBe(true);
    await box.uncheck();
    await expect.poll(has).toBe(false);
  });

  test("search suggests a college in its own group, never among schools", async ({ page }) => {
    await page.goto("/");
    await page.fill("#q", "Mohawk College");
    const opt = page.locator("#q-list [role=option]", { hasText: "Mohawk College" }).first();
    await expect(opt).toBeVisible({ timeout: 10_000 });
    await expect(opt).toHaveAttribute("href", COLLEGE);
    await expect(page.locator('#q-list .grp[data-g="Colleges and universities"]')).toHaveCount(1);
    await page.fill("#q", "college");
    await expect(page.locator("#q-list [role=option]", { hasText: "All colleges and universities" })).toBeVisible();
  });

  test("a former name finds the university first; a town in a legal name does not", async ({ page }) => {
    await page.goto("/");
    await page.fill("#q", "UOIT");  // Ontario Tech's former name, from its aliases
    const first = page.locator("#q-list [role=option]").first();
    await expect(first).toHaveAttribute("href", "/university/ontario-tech-university/", { timeout: 10_000 });
    // "Queen's University at Kingston" is a legal name: Kingston still lists its schools before the universities
    await page.fill("#q", "Kingston");
    await expect(page.locator("#q-list [role=option]").nth(1)).toHaveAttribute("href", /^\/school\//);
  });
});

test.describe("After high school guide", () => {
  test("the latest Grade 9 class's figures match the Ministry's file, with the regions and the source", async ({ page }) => {
    const errors = watch(page);
    await page.goto(GUIDE);
    await expect(page.locator("h1")).toHaveText("After high school");
    const last = TRANSITIONS.cohorts[TRANSITIONS.cohorts.length - 1];
    await expect(page.locator("#how-many + p")).toContainText(last.cohort);
    const total = page.locator(".doc-main table").first().locator("tr", { hasText: "Any postsecondary" });
    await expect(total).toContainText(`${last.measures.total.pct}%`);
    await expect(total).toContainText(last.measures.total.n.toLocaleString("en-CA"));
    // one row per cohort under the chart, and five regions
    await expect(page.locator(".doc-main details.data-table tbody tr")).toHaveCount(TRANSITIONS.cohorts.length);
    await expect(page.locator(".doc-main .chart svg")).not.toHaveCount(0);
    for (const r of ["Central Region", "East Region", "North Region", "Toronto Region", "West Region"]) {
      await expect(page.locator(".doc-main th[scope=row]", { hasText: r })).toHaveCount(1);
    }
    await expect(page.locator(".guide-sources a").first()).toHaveAttribute("href", "https://data.ontario.ca/dataset/transitions-to-postsecondary-education");
    await expect(page.locator(".doc-main")).toContainText("never shows them for a school or a board");
    // the guide points to the directory and the programs that lead there
    await expect(page.locator('.doc-main a[href="/colleges-universities/#colleges"]')).toHaveCount(1);
    await expect(page.locator('.doc-main a[href="/colleges-universities/#universities"]')).toHaveCount(1);
    await expect(page.locator('.doc-main a[href="/guides/ap-ib-schools/"]')).toHaveCount(1);
    expect(errors).toEqual([]);
  });

  test("the guides index lists it, and the French guide is in French", async ({ page }) => {
    await page.goto("/guides/");
    await expect(page.locator(`a.guide-card[href="${GUIDE}"]`)).toHaveCount(1);
    await page.goto("/colleges-universities/");
    await expect(page.locator(`main a[href="${GUIDE}"]`)).toHaveCount(1);
    await page.goto(`/fr${GUIDE}`);
    await expect(page.locator("h1")).toHaveText("Après l’école secondaire");
    await expect(page.locator(".doc-main")).toContainText("Région du Nord");
    await expect(page.locator(".doc-main")).toContainText("RAFEO");
  });
});

test.describe("Campus pins and layout", () => {
  test("Niagara College: both campuses are on its map, Welland placed with OpenStreetMap", async ({ page }) => {
    await page.goto("/college/niagara-college/");
    const pins = await page.evaluate(() => JSON.parse(document.getElementById("map-data").textContent).schools.map((s) => s.n));
    expect(pins.sort()).toEqual(["Daniel J. Patterson", "Welland Campus"]);
    await expect(page.locator("#campuses tr", { hasText: "Welland Campus" })).toContainText("placed with OpenStreetMap");
    await expect(page.locator(".ps-unpinned")).toHaveCount(0);
    await mapReady(page, '[data-map="fsa"]');
  });

  test("a campus with no pin is named under the map", async ({ page }) => {
    await page.goto("/college/fanshawe-college/");
    await expect(page.locator(".ps-unpinned")).toContainText("St. Thomas/Elgin Campus");
  });

  test("phone: each campus is one card with its address and students in view", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto("/college/niagara-college/");
    const row = page.locator("#campuses tbody tr").first();
    for (const cell of await row.locator("th, td").all()) {
      const box = await cell.boundingBox();
      expect(box.x + box.width).toBeLessThanOrEqual(375);
    }
    await expect(row.locator("td.n")).toBeVisible();
    expect(await row.locator("td.n").evaluate((el) => getComputedStyle(el, "::before").content)).toContain("Students, fall");
  });

  test("the list has a campus map, and places pack into columns", async ({ page }) => {
    const errors = watch(page);
    await page.goto("/colleges-universities/");
    await mapReady(page, '[data-map="ps-index"]');
    await expect.poll(() => page.evaluate(() => !!document.querySelector('[data-map="ps-index"]')._map.getSource("campuses"))).toBe(true);
    await expect(page.locator("#places .ps-place")).not.toHaveCount(0);
    await expect(page.locator("#ps-belleville")).not.toContainText("Main Campus · Main campus");
    // the search box sits under the chips, beside the map, and still filters the lists below
    await page.fill("[data-filter-input]", "niagara");
    await expect(page.locator('[data-filter-item]:visible a[href="/college/niagara-college/"]')).toHaveCount(1);
    await expect(page.locator("#places")).toBeHidden();
    expect(errors).toEqual([]);
    // city pages say a campus's kind once, as the list does
    await page.goto("/city/belleville/");
    await expect(page.locator("#post-secondary")).toContainText("Main campus");
    await expect(page.locator("#post-secondary")).not.toContainText("Main Campus · Main campus");
  });
});

test.describe("Phones and evidence", () => {
  test("phone: the new pages don't spill sideways", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    for (const url of ["/colleges-universities/", COLLEGE, UNIVERSITY, `/fr${COLLEGE}`, `/school/${SECONDARY}/`, GUIDE, `/fr${GUIDE}`]) {
      await page.goto(url);
      expect(await noSpill(page), url).toBe(true);
    }
  });

  test("screenshots for the record", async ({ browser }) => {
    const shot = async (opts, url, file, map) => {
      const ctx = await browser.newContext(opts);
      const page = await ctx.newPage();
      await page.goto(url);
      if (map) await mapReady(page, map);
      await page.waitForTimeout(1500);
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.screenshot({ path: path.join(EVIDENCE, file), fullPage: true });
      await ctx.close();
    };
    const phone = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true };
    await shot(phone, COLLEGE, "ps-college-390.png");
    await shot({ viewport: { width: 1280, height: 900 } }, COLLEGE, "ps-college-1280.png");
    await shot({ viewport: { width: 1280, height: 900 } }, "/colleges-universities/", "ps-list-1280.png");
    await shot(phone, GUIDE, "guide-after-high-school-390.png");
    await shot({ viewport: { width: 1280, height: 900 } }, GUIDE, "guide-after-high-school-1280.png");
  });
});
