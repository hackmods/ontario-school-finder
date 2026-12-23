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
  test("A to Z by kind, the same facts on every card, and says what isn't listed", async ({ page }) => {
    const errors = watch(page);
    await page.goto("/colleges-universities/");
    await expect(page.locator("h1")).toHaveText("Colleges and universities in Ontario");
    for (const [id, n] of [["#colleges", 24], ["#universities", 23], ["#institutes", 9]]) {
      const names = await page.locator(`${id} li .t`).allTextContents();
      expect(names).toHaveLength(n);
      await expect(page.locator(`${id} h2`)).toContainText(`(${n})`);
      const sorted = [...names].sort((a, b) => a.localeCompare(b, "en", { sensitivity: "base" }));
      expect(names).toEqual(sorted);
      const labels = await page.locator(`${id} li[data-filter-item]`).evaluateAll((all) => all.map((li) => [...li.querySelectorAll("dt")].map((d) => d.textContent.trim()).join("|")));
      const facts = { "#colleges": /^City\|Approved programs\|Fall headcount, \d{4}.\d{2}$/, "#universities": /^City\|Fall headcount, \d{4}.\d{2}\|Largest subjects$/, "#institutes": /^$/ }[id];
      for (const s of labels) expect(s).toMatch(facts);
    }
    await expect(page.locator("main")).toContainText("never ranked");
    await expect(page.locator(".lede")).toContainText("24 public colleges and 23 public universities");
    await page.fill("[data-filter-input]", "mohawk");
    await expect(page.locator('[data-filter-item]:visible a[href="/college/mohawk-college/"]')).toHaveCount(1);
    expect(errors).toEqual([]);
  });

  for (const lang of ["", "/fr"]) {
    test(`Indigenous Institutes are a group of their own, linked to a checked site or to their entry here ${lang || "/en"}`, async ({ page, context }) => {
      const list = lang + "/postsecondary/other-pathways/indigenous-institutes/";
      const evidence = require("../../site/post-secondary/sector-sources.json");
      const ids = evidence.filter((r) => r.kind === "institute").map((r) => r.id);
      const age = (r) => (Date.now() - Date.parse(r.checked_on)) / 86_400_000;
      await context.grantPermissions(["geolocation"]);
      await context.setGeolocation({ latitude: 43.2557, longitude: -79.8711 });
      await page.goto(lang + "/colleges-universities/");
      const rows = page.locator("#institutes li");
      const hrefs = await rows.locator("a").evaluateAll((all) => all.map((a) => a.getAttribute("href")));
      for (const id of ids) {
        const home = evidence.find((r) => r.id === id && r.kind === "homepage");
        if (home && Math.abs(age(home) - 180) < 2) continue; // either answer is right on the day the reading lapses
        expect(hrefs).toContain(home && age(home) < 180 ? home.url : `${list}#${id}`);
      }
      await expect(page.locator(`#institutes p a[href="${list}"]`)).toBeVisible();
      await expect(page.locator("#institutes [data-pins]")).toHaveCount(0);
      // the type filter shows one group; the language filter, which needs a sourced language, shows none of them
      await page.locator('[data-value="institute"]').click();
      await expect(rows.locator("visible=true")).toHaveCount(9);
      await expect(page.locator("#colleges")).toBeHidden();
      await expect(page.locator("#universities")).toBeHidden();
      await page.locator('[data-value="french"]').click();
      await expect(page.locator("#institutes")).toBeHidden();
      await expect(page.locator("[data-filter-status]")).toHaveText(lang ? "Aucun établissement de la liste ne correspond à cette recherche." : "No institution in the list matches that.");
      await page.locator("[data-ps-controls] [data-value='']").first().click();
      await page.locator("[data-ps-controls] [data-value='']").nth(1).click();
      await page.fill("[data-filter-input]", "kenjgewin");
      await expect(page.locator("[data-filter-item]:visible")).toHaveCount(1);
      await page.fill("[data-filter-input]", "");
      // Near me: no pins, so no distance and no new order
      await page.locator('[data-sort="near"]').click();
      await expect(page.locator("#colleges .ps-dist").first()).toBeVisible();
      await expect(page.locator("#institutes .ps-dist")).toHaveCount(0);
      expect(await rows.locator("a").evaluateAll((all) => all.map((a) => a.getAttribute("href")))).toEqual(hrefs);
      await expect(page.locator("[data-ps-status]")).toContainText(lang ? "restent donc de A à Z" : "so they stay A to Z");
      // every link to an entry here lands on it
      await page.goto(list);
      for (const h of hrefs.filter((x) => x.startsWith("/"))) await expect(page.locator(h.slice(h.indexOf("#")))).toHaveCount(1);
    });

    test(`no page says the institutes are unlisted ${lang || "/en"}`, async ({ request }) => {
      const list = `${lang}/postsecondary/other-pathways/indigenous-institutes/`;
      for (const path of ["/map/", "/methodology/", "/glossary/", "/colleges-universities/", "/guides/after-high-school/"]) {
        const html = await (await request.get(lang + path)).text();
        expect(html, path).toContain(`href="${list}`);
        expect(html, path).not.toMatch(/Not listed on this site yet|Not listed yet|are not listed yet|doesn’t list (?:them|these) yet|[Pp]as encore répertoriés|ne les répertorie pas encore/);
      }
    });

    test(`a campus that teaches in another language is named in the header ${lang || "/en"}`, async ({ page }) => {
      const { institutions } = require("../../site/data/post-secondary.json");
      const differs = (i) => i.campuses.filter((c) => c.status === "open" && c.language_source && c.language && c.language !== i.language);
      const some = institutions.filter((i) => differs(i).length);
      expect(some.map((i) => i.id)).toContain("york-university");
      for (const i of some) {
        await page.goto(`${lang}/${i.type}/${i.id}/`);
        for (const c of differs(i)) await expect(page.locator("[data-languages]")).toContainText(c.name);
      }
      await page.goto(lang + "/university/york-university/");
      await expect(page.locator("[data-languages]")).toHaveText(lang ? "Enseigne en anglais · Glendon College est bilingue" : "Teaches in English · Glendon College is bilingual");
      await page.goto(lang + UNIVERSITY);
      await expect(page.locator("[data-languages]")).toHaveText(lang ? "Enseigne en anglais" : "Teaches in English");
      await expect(page.locator("#outcomes")).toContainText(lang ? "s’arrête à 2018-2019" : "stops at 2018-19");
    });
  }
});

test.describe("An institution page", () => {
  test("a college: campuses, students, outcomes and OSAP each beside Ontario, charts with tables, sources linked", async ({ page }) => {
    const errors = watch(page);
    await page.goto(COLLEGE);
    await expect(page.locator("h1")).toContainText("Mohawk College");
    await expect(page.locator("#campuses table tbody tr").first()).toBeVisible();
    await expect(page.locator("#students table")).toHaveCount(3); // Mohawk has partner campuses: all, domestic and international panels (ps-trends.spec.js)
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

  test("Ministry headcounts and PSIS program enrolments retain their published totals", async ({ page }) => {
    for (const [slug, ministry, psis] of [
      ["niagara-college", "15,298", "15,537"],
      ["seneca-polytechnic", "27,323", "31,911"],
    ]) {
      await page.goto('/college/' + slug + '/');
      const counts = page.locator("#institutional-data");
      await expect(counts.locator('[data-enrolment="ministry"]')).toContainText(ministry + " full-time students");
      await expect(counts.locator('[data-enrolment="psis"]')).toContainText(psis + " program enrolments");
      await expect(counts).not.toContainText("within 1%");
    }
  });

  test("a closed campus is listed in history without a map pin", async ({ page }) => {
    await page.goto("/college/niagara-college/");
    const history = page.locator("#campus-history");
    await expect(history).toContainText("Toronto School of Management");
    await expect(history).toContainText("5,142");
    await expect(page.locator('#campuses table').first()).not.toContainText("Toronto School of Management");
    await expect(page.locator("#map-data")).not.toContainText("Toronto School of Management");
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
    await expect(card.locator('a[href^="/college/"]')).toHaveCount(2); // the college, and "See programs at …" (its #programs)
    await expect(card.locator('a[href^="/college/"][href$="#programs"]')).toContainText("See programs at");
    await expect(card.locator('a[href="/colleges-universities/programs/"]')).toContainText("Search all college programs");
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

  test("the Map leaves campuses off until ticked, with a box each for colleges and universities", async ({ page }) => {
    await page.goto("/map/");
    const colleges = page.locator('[data-campuses="c"]');
    const universities = page.locator('[data-campuses="u"]');
    await expect(colleges).not.toBeChecked();
    await expect(universities).not.toBeChecked();
    await expect(page.locator('[data-campus-count="c"]')).toHaveText(/^\d+$/);
    await expect(page.locator('[data-campus-count="u"]')).toHaveText(/^\d+$/);
    await mapReady(page, '[data-map="explore"]');
    const map = () => page.evaluate(() => {
      const m = document.querySelector('[data-map="explore"]')._map;
      return m.getSource("campuses") ? JSON.stringify(m.getFilter("campuses")) : null;
    });
    await expect.poll(map).toBe(null);
    await colleges.check(); // only colleges: the layer's filter keeps t = "c"
    await expect.poll(map, { timeout: 15_000 }).toContain('"c"');
    expect(await map()).not.toContain('"u"');
    await universities.check();
    await expect.poll(map).toContain('"u"');
    await colleges.uncheck();
    await universities.uncheck();
    await expect.poll(map).toBe(null);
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
    expect(await row.locator("td.n").evaluate((el) => getComputedStyle(el, "::before").content)).toContain("Ministry full-time fall headcount");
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

test.describe("College programs", () => {
  test("a college page lists the Ministry's approved programs by credential, with the required wording and no ontariocolleges.ca link", async ({ page }) => {
    const errors = watch(page);
    await page.goto(COLLEGE);
    await expect(page.locator('.subnav a[href="#programs"]')).toHaveText("Programs");
    const sec = page.locator("#programs");
    await expect(sec).toContainText("Programs the Ministry has approved for this college (list of November 2026). Check the college’s own site for current intakes, campus, delivery and admission requirements.");
    await expect(sec.locator('a[href^="http"]:not([href*="ontariocolleges.ca"])').first()).toBeVisible(); // the college's own site
    await expect(sec.locator('a[href*="ontariocolleges.ca"]')).toHaveCount(0);
    const heads = await sec.locator(".ps-cred > summary").allTextContents();
    expect(heads.map((h) => h.split(" · ")[0].trim())).toEqual(expect.arrayContaining(["Certificate", "Diploma", "Advanced Diploma"]));
    expect(heads.every((h) => /· (1 program|[\d,]+ programs)$/.test(h.trim()))).toBe(true);
    // A to Z within a group
    const titles = await sec.locator(".ps-cred").first().locator("li .t").allTextContents();
    const key = (x) => x.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
    expect(titles.length).toBeGreaterThan(5);
    expect(titles).toEqual([...titles].sort((a, b) => (key(a) < key(b) ? -1 : key(a) > key(b) ? 1 : 0)));
    // field mix: a share of approved programs, never of students, never ranked
    const mix = sec.locator("#program-fields");
    await expect(mix).toContainText("Share of approved programs");
    await expect(mix).not.toContainText(/share of students|top /i);
    expect(await mix.locator(".ps-fieldmix li").count()).toBeGreaterThan(3);
    // every #src- link on the page has its row
    const missing = await page.evaluate(() => [...document.querySelectorAll('a[href^="#src-"]')].map((a) => a.getAttribute("href").slice(1)).filter((id) => !document.getElementById(id)));
    expect(missing).toEqual([]);
    await expect(page.locator("#src-college-programs")).toHaveCount(1);
    expect(errors).toEqual([]);
  });

  test("a university lists its own degrees, not the Ministry's college approvals", async ({ page }) => {
    await page.goto(UNIVERSITY);
    await expect(page.locator("#programs h2")).toContainText("Undergraduate programs");
    await expect(page.locator("#src-college-programs")).toHaveCount(0);
  });

  test("the French college page uses the French columns and still shows the Ministry's English titles", async ({ page }) => {
    await page.goto(`/fr${COLLEGE}`);
    const sec = page.locator("#programs");
    await expect(sec).toContainText("Programmes que le ministère a approuvés pour ce collège");
    await expect(sec.locator("#program-fields")).toContainText("Part des programmes approuvés");
    await expect(sec.locator(".ps-cred > summary").first()).toContainText("programmes");
    await expect(sec.locator('a[href*="ontariocolleges.ca"]')).toHaveCount(0);
  });

  test("the search finds Practical Nursing at several colleges, and offers only A to Z and nearest", async ({ page }) => {
    const errors = watch(page);
    const unversioned = [];
    page.on("request", (r) => /\/data\/college-programs-index\.json/.test(r.url()) && !/[?&]v=/.test(r.url()) && unversioned.push(r.url()));
    await page.goto("/colleges-universities/programs/");
    await expect(page.locator("h1")).toHaveText("Search college programs");
    // I9: no sort but A to Z and nearest
    expect(await page.locator("[data-pg-sort] option").allTextContents()).toEqual(["A to Z", "Nearest"]);
    await expect(page.locator("select option")).not.toContainText(["EQAO", "rank", "best", "highest", "salary", "earnings"]);
    await page.fill("#pg-q", "Practical Nursing");
    const results = page.locator("[data-pg-results] li");
    await expect(results.first()).toBeVisible();
    await expect(page.locator("[data-pg-count]")).toContainText("approved programs");
    const colleges = new Set();
    for (const a of await results.locator("a").all()) colleges.add(await a.getAttribute("data-college"));
    expect(colleges.size).toBeGreaterThan(4);
    expect(await results.first().locator("a").getAttribute("href")).toMatch(/^\/colleges-universities\/programs\/approval-\d+\/$/);
    for (const t of (await results.allTextContents()).slice(0, 30)) expect(t).toMatch(/practical.*nursing|nursing.*practical/i);
    const exact = new Set();
    for (const li of await results.all()) if ((await li.locator(".t").textContent()).trim() === "Practical Nursing") exact.add(await li.locator("a").getAttribute("data-college"));
    expect(exact.size).toBeGreaterThan(4); // the program itself, at several colleges
    // accent- and case-insensitive; the credential and college filters narrow it
    await page.fill("#pg-q", "PRACTICAL   nursing");
    await expect(page.locator("[data-pg-count]")).toContainText("approved programs");
    await page.selectOption("[data-pg-college]", "mohawk-college");
    await expect(results.first()).toBeVisible();
    for (const a of await results.locator("a").all()) expect(await a.getAttribute("data-college")).toBe("mohawk-college");
    await page.fill("#pg-q", "zzzzqq");
    await expect(page.locator("[data-pg-count]")).toHaveText("No approved program matches that.");
    expect(unversioned).toEqual([]);
    expect(errors).toEqual([]);
  });

  test("Nearest sorts by distance from the browser's location, in this tab only", async ({ browser }) => {
    const ctx = await browser.newContext({ geolocation: { latitude: 43.2557, longitude: -79.8711 }, permissions: ["geolocation"] }); // Hamilton
    const page = await ctx.newPage();
    await page.goto("/colleges-universities/programs/");
    await page.fill("#pg-q", "Practical Nursing");
    await page.selectOption("[data-pg-sort]", "near");
    const first = page.locator("[data-pg-results] li").first();
    await expect(first.locator(".side")).toBeVisible();
    await expect(first.locator("a")).toHaveAttribute("data-college", "mohawk-college");
    const km = (await page.locator("[data-pg-results] .side").allTextContents()).map((t) => parseFloat(t));
    expect(km).toEqual([...km].sort((a, b) => a - b));
    await ctx.close();
  });

  test("a refused location falls back to A to Z and says so", async ({ browser }) => {
    const ctx = await browser.newContext(); // no geolocation permission
    const page = await ctx.newPage();
    await page.goto("/colleges-universities/programs/");
    await page.selectOption("[data-pg-sort]", "near");
    await expect(page.locator("[data-pg-status]")).toContainText("Showing A to Z.");
    await expect(page.locator("[data-pg-sort]")).toHaveValue("az");
    await ctx.close();
  });

  test("the French search page is in French and is in the sitemap; the list links to it", async ({ page, request }) => {
    await page.goto("/fr/colleges-universities/programs/");
    await expect(page.locator("h1")).toHaveText("Rechercher des programmes collégiaux");
    expect(await page.locator("[data-pg-sort] option").allTextContents()).toEqual(["De A à Z", "Le plus proche"]);
    await page.fill("#pg-q", "soins infirmiers auxiliaires");
    await expect(page.locator("[data-pg-results] li").first()).toBeVisible();
    await expect(page.locator("[data-pg-count]")).toContainText("programmes approuvés");
    const sm = await (await request.get("/sitemaps/post-secondary-en.xml")).text();
    expect(sm).toContain("/colleges-universities/programs/");
    await page.goto("/colleges-universities/");
    await expect(page.locator('a[href="/colleges-universities/programs/"]').first()).toBeVisible();
  });

  test("no sideways scroll on a phone, and the page uses the width at 1920", async ({ page }) => {
    for (const [w, h] of [[390, 844], [1280, 900], [1920, 1080]]) {
      await page.setViewportSize({ width: w, height: h });
      for (const url of [`${COLLEGE}#programs`, "/colleges-universities/programs/", "/fr/colleges-universities/programs/"]) {
        await page.goto(url);
        expect(await noSpill(page), `${url} at ${w}`).toBe(true);
      }
    }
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
    await shot(phone, "/colleges-universities/programs/", "ps-programs-search-390.png");
    await shot({ viewport: { width: 1280, height: 900 } }, "/colleges-universities/programs/", "ps-programs-search-1280.png");
    for (const [w, h] of [[390, 844], [1280, 900], [1920, 1080]]) {
      const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: w < 500 ? 2 : 1 });
      const pg = await ctx.newPage();
      await pg.goto(COLLEGE);
      await pg.locator("#programs").screenshot({ path: path.join(EVIDENCE, `ps-programs-${w}.png`) });
      await ctx.close();
    }
    await shot(phone, GUIDE, "guide-after-high-school-390.png");
    await shot({ viewport: { width: 1280, height: 900 } }, GUIDE, "guide-after-high-school-1280.png");
    // audit step 6: the earnings block and the period badges
    await shot(phone, COLLEGE + "#outcomes", "ps-earnings-college-390.png");
    for (const [w, h] of [[390, 844], [1280, 900]]) {
      for (const [url, name] of [[COLLEGE, "college"], [UNIVERSITY, "university"]]) {
        const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: w < 500 ? 2 : 1 });
        const pg = await ctx.newPage();
        await pg.goto(url);
        await pg.locator("#outcomes").screenshot({ path: path.join(EVIDENCE, `ps-outcomes-${name}-${w}.png`) });
        await ctx.close();
      }
    }
  });
});

// I8 (audit): every outcome figure on a college or university page says which graduates it describes and when it was published.
test.describe("Outcome figures carry a period badge", () => {
  const SAMPLE = ["/college/mohawk-college/", "/college/algonquin-college/", "/college/niagara-college/", "/university/mcmaster-university/", "/university/algoma-university/", "/university/york-university/"];
  for (const url of SAMPLE) {
    test(`${url}: every figure has a badge, and earnings say whose they are`, async ({ page }) => {
      const errors = watch(page);
      await page.goto(url);
      const figures = page.locator("main [data-outcome]");
      const n = await figures.count();
      expect(n, "expected outcome figures on the page").toBeGreaterThanOrEqual(3);
      for (let i = 0; i < n; i++) {
        const f = figures.nth(i);
        const kind = await f.getAttribute("data-outcome");
        const badge = f.locator(".period").first();
        await expect(badge, `a ${kind} figure with no period badge`).toHaveCount(1);
        const text = (await badge.textContent()).trim();
        expect(text, `${kind} badge says nothing about the period`).toMatch(/graduates of|graduating class|students who started|students whose last year/);
        if (kind !== "osap" && kind !== "grad-rate") expect(text, `${kind} badge has no publication date`).toMatch(/published (January|February|March|April|May|June|July|August|September|October|November|December) \d{4}/);
      }
      // no number in the Graduates section sits outside a block that carries a badge
      const bare = await page.evaluate(() => {
        const sec = document.querySelector("#outcomes");
        return [...sec.querySelectorAll(".card strong.tnum, .ps-earn strong.tnum")].filter((el) => !el.closest("[data-outcome]")).length;
      });
      expect(bare).toBe(0);
      // the earnings lines are labelled as all Ontario graduates and link to a source row that exists
      expect(await page.locator("#earnings").count()).toBe(1);
      await expect(page.locator("#earnings + p .badge")).toContainText("All Ontario graduates in this field, not this institution");
      for (const href of await page.locator("#outcomes .ps-earn a.ref").evaluateAll((as) => as.map((a) => a.getAttribute("href")))) {
        expect(await page.locator(href).count(), `${href} resolves`).toBe(1);
      }
      // the OUGS note says so when the graduates left school in the pandemic
      if (url.startsWith("/university/")) await expect(page.locator("#outcomes")).toContainText(/during the COVID-19 pandemic/);
      expect(errors).toEqual([]);
    });
  }

  test("the After high school guide has the credential ladder with its sources", async ({ page }) => {
    await page.goto(GUIDE);
    await expect(page.locator("#earnings")).toContainText("What graduates earn, by credential");
    expect(await page.locator(".ps-ladder tbody tr").count()).toBeGreaterThanOrEqual(6);
    expect(await page.locator(".ps-ladder").innerText()).toMatch(/\$\d{2},\d00/);
    for (const href of await page.locator("#earnings ~ p a.ref").evaluateAll((as) => as.map((a) => a.getAttribute("href")))) {
      expect(await page.locator(href).count(), `${href} resolves`).toBe(1);
    }
  });

  test("a graduation rate shows only with a second reader, and says where it was read", async ({ page }) => {
    const ps = JSON.parse(require("fs").readFileSync(path.join(__dirname, "..", "..", "site", "data", "post-secondary.json"), "utf8"));
    for (const i of ps.institutions) if (i.kpi_page) expect(i.kpi_page.url).toMatch(/^https:/);
    await page.goto(UNIVERSITY);
    expect(await page.locator("#grad-rate").count()).toBe(ps.institutions.some((i) => i.id === "mcmaster-university" && i.kpi_page) ? 1 : 0);
  });
});
