// Family-facing pages: honest interpretation (EQAO eras, gaps), getting in, supports, Compare and search filters.
// Representative cases: Prince Philip PS (Niagara Falls, 456110: Immersion-only, same-named school in its board),
// Bridgeview (DSBN lists it as Immersion, the Ministry list doesn't), A N Myer SS (secondary with SHSM),
// a French-language school, a school outside the boards collected so far, and an approved boundary decision.
const { test, expect } = require("@playwright/test");

const PP = "456110"; // Prince Philip Public School, Niagara Falls
const PP_STC = "455989"; // Prince Philip Public School, St Catharines (same name, same board)

function watch(page) {
  const errors = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(String(e)));
  return errors;
}

test.describe("school page for families", () => {
  test("Prince Philip: grades, Immersion entry, eras, class sizes, student experience", async ({ page }) => {
    const errors = watch(page);
    await page.goto(`/school/${PP}/`);
    const att = page.locator("#attendance");
    await expect(att).toContainText("Grade 1 to Grade 8");
    await expect(att).toContainText("No kindergarten at this school");
    await expect(att.locator(".grade-strip li.off").first()).toContainText("Junior kindergarten not offered");
    await expect(att).toContainText("French Immersion starts in Grade 1");
    await expect(att).toContainText("Published rule");
    await expect(att).toContainText("How to ask: decided case by case");
    // EQAO: the current trend only, no change measured across the 2021-22 break
    const results = page.locator("#results");
    await expect(results.locator(".chart-card .sum").first()).toContainText("different group of students");
    await expect(results.locator(".chart-card .sum")).not.toContainText(["since 2016-17"]);
    for (const t of await results.locator(".chart-card .sum").allInnerTexts()) expect(t).not.toMatch(/2016-17|2017-18|2018-19/);
    const paper = page.locator("#results-paper");
    await expect(paper).toContainText("not comparable");
    await paper.locator("summary").click();
    await expect(paper.locator("tbody")).toContainText("2016-17");
    // class sizes: the source has the school, but under a name shared with another DSBN school
    await expect(page.locator("#class-sizes")).toContainText("Not shown: two schools");
    await expect(page.locator("#class-sizes")).toContainText("St. Catharines"); // the list's fullest spelling (D6, 2026-12-14)
    // no nearest-school area for an Immersion school, and the page says why
    await expect(page.locator("#overview .note").first()).toContainText("No nearest-school area is drawn");
    // student experience: exact question wording, school vs whole board vs Ontario
    const exp = page.locator("#experience");
    await expect(exp).toContainText("not a measure of the school’s quality");
    // one line per question: a short label, the school's figure, and marks for school, board and Ontario
    const row = exp.locator("details.sq-q").first();
    await expect(row.locator("summary .sq-label")).toHaveText("Like to read");
    await expect(row.locator("summary .sq-own")).toContainText("%");
    await expect(row.locator("summary .sq-track .sq-m")).toHaveCount(3);
    // the exact wording, each year and every answer sit behind a tap, as real text
    await expect(row.locator(".sq-wording")).toBeHidden();
    await row.locator("summary").click();
    await expect(row.locator(".sq-wording")).toHaveText("“I like to read”");
    await expect(row.locator("thead")).toContainText("Whole board");
    await expect(row.locator(".sq-dist")).toContainText("Yes, I agree");
    await row.locator("summary").click();
    // historical-only nutrition listing, labelled as such
    await expect(page.locator("#programs")).toContainText("Current availability unverified");
    // the board's published capacity and projections for this school, with its enrolment, labelled as forecasts
    await expect(page.locator("#enrolment")).toContainText("on-the-ground capacity of 322");
    await expect(page.locator("#enrolment")).toContainText("forecast");
    await expect(page.locator("#questions li").first()).toBeVisible();
    expect(errors).toEqual([]);
  });

  test("Bridgeview: the board's Immersion list and the Ministry's disagree, and the page says so", async ({ page }) => {
    await page.goto("/school/628318/");
    await expect(page.locator(".head-meta")).toContainText("French Immersion");
    await expect(page.locator("#attendance")).toContainText("Sources differ");
  });

  test("secondary school: SHSM badge and the board's secondary Immersion note", async ({ page }) => {
    await page.goto("/school/890200/");
    await expect(page.locator(".head-meta")).toContainText("SHSM");
    await expect(page.locator("#attendance")).toContainText("continues in Grades 9 to 12");
    await expect(page.locator("#attendance")).toContainText("3.2 km");
  });

  test("AP: courses authorized this year, Capstone, last year's courses apart, never exam results", async ({ page }) => {
    const errors = watch(page);
    await page.goto("/school/689726/"); // Bishop Paul Francis Reding CSS, Milton (Halton CDSB)
    await expect(page.locator(".head-meta")).toContainText(/AP · \d+ courses?/);
    const ap = page.locator("#ap");
    await expect(ap.locator(".chip-static").first()).toBeVisible();
    await expect(ap).toContainText("AP Capstone");
    await expect(ap).toContainText("not yet listed for 2026-27");
    await expect(ap).toContainText("not AP exam results");
    await expect(ap.locator("a.ref")).toHaveAttribute("href", "#src-ap-ledger-2026-27");
    await expect(page.locator("#src-ap-ledger-2026-27")).toHaveCount(1);
    await expect(ap.locator('a[href="/guides/ap-ib-schools/"]')).toHaveCount(1);
    await expect(page.locator("#ib")).toHaveCount(0);
    expect(errors).toEqual([]);
  });

  test("AP: a high school with none says so, and points to the Ledger's year", async ({ page }) => {
    await page.goto("/school/890200/"); // A N Myer SS: not on the 2026-27 Ledger
    await expect(page.locator("#ap")).toContainText("No authorized AP courses are listed for this school");
    await expect(page.locator("#ap")).toContainText("The Ledger fills in through the school year");
    await expect(page.locator(".head-meta")).not.toContainText("AP ·");
  });

  test("IB: the Grades 7-8 record of a collège whose Middle Years starts in Grade 7 carries the tag too", async ({ page }) => {
    await page.goto("/school/215970/"); // Gisèle-Lalonde, Grades 7-8 (CEPEO); its Grades 9-12 record is 912662
    await expect(page.locator(".head-meta")).toContainText("IB");
    await expect(page.locator("#ib")).toContainText("lists this school for the International Baccalaureate");
    await expect(page.locator("#ib a").first()).toHaveAttribute("href", /^https:\/\/cepeo\.on\.ca\//);
    await expect(page.locator("#ap")).toHaveCount(0);
  });

  test("IB: an elementary Primary Years school gets the IB card and no AP card", async ({ page }) => {
    await page.goto("/school/697168/"); // Christ the King, Windsor (Windsor-Essex CDSB)
    await expect(page.locator(".head-meta")).toContainText("IB · Primary Years");
    await expect(page.locator("#ib .chip-static")).toHaveText(["Primary Years"]);
    await expect(page.locator("#ib")).toContainText("IB Schools of Ontario");
    await expect(page.locator('#ib a[href="/guides/ap-ib-schools/"]')).toHaveCount(1);
    await expect(page.locator("#ap")).toHaveCount(0);
  });

  test("French-language school is not described as French as a second language", async ({ page }) => {
    const idx = await (await page.request.get("/data/schools-index.json")).json();
    const fr = idx.find((r) => r.lang === "F" && r.l === "E");
    await page.goto(`/school/${fr.id}/`);
    await expect(page.locator(".head-meta")).toContainText("French-language school");
    await expect(page.locator("#programs")).toContainText("different from French Immersion");
  });

  test("special education classes the board lists in the building: kind, board's wording, source, IPRC", async ({ page }) => {
    await page.goto("/school/131377/"); // Winchester Street PS, Woodstock (Thames Valley DSB Special Education Plan 2026-27)
    const card = page.locator("#programs #in-building");
    await expect(card).toContainText("Board programs in this building");
    await expect(card.locator('[data-in-building="special-ed"] .chip-static').first()).toContainText("Autism");
    await expect(card).toContainText("Elementary Autism Spectrum Disorder class"); // the board's own wording
    await expect(card).toContainText("Identification, Placement and Review Committee (IPRC)");
    await expect(card).toContainText("checked 2026-12-");
    await expect(card.locator('a[href^="https://"]').first()).toHaveAttribute("href", /tvdsb/i);
    await expect(page.locator("#supports")).toContainText("special education classes in this building");
    await expect(page.locator(".head-meta .badge-prog")).not.toContainText(["Autism"]); // never a program badge
  });

  test("a before- and after-school program the board runs itself", async ({ page }) => {
    await page.goto("/school/690023/"); // St. Kateri Tekakwitha, Kitchener (Waterloo Catholic Extended Day Program)
    const card = page.locator("#in-building");
    await expect(card).toContainText("Before- and after-school program run by the board");
    await expect(card.locator('[data-in-building="before-after"]')).toContainText("Before school · After school");
    await expect(card).toContainText("may not be on the Ministry’s list of licensed child care");
    await expect(page.locator("#nearby")).toContainText("its own before- and after-school program");
  });

  test("a board-run program with no licensed site still counts as before/after care: page, search and Compare", async ({ page }) => {
    const ST_ELIZABETH = "789070"; // Ottawa Catholic Extended Day Program; no licensed before/after site at its address
    await page.goto(`/school/${ST_ELIZABETH}/`);
    await expect(page.locator(".kpi", { hasText: "Child care at this address" })).toContainText("Board-run before/after program here");
    await page.goto("/search/?q=St%20Elizabeth");
    await page.locator('[data-f="prog"][data-v="ba"]').click();
    await expect(page.locator(`a[href="/school/${ST_ELIZABETH}/"]`).first()).toBeVisible();
    await page.goto(`/compare/?ids=${ST_ELIZABETH},690023`);
    const row = page.locator("tr", { hasText: "Before- or after-school care at the school’s address" });
    await expect(row).toContainText("Yes: run by the board");
    await expect(row).toContainText("programs a board lists as its own");
  });

  test("French page: the class kind in French and the IPRC as CIPR", async ({ page }) => {
    await page.goto("/fr/school/156051/"); // Mauril-Bélanger, Vanier (CEPEO)
    const card = page.locator("#in-building");
    await expect(card).toContainText("Programmes du conseil dans cet édifice");
    await expect(card.locator('[data-in-building="special-ed"] .chip-static').first()).toContainText("Autisme");
    await expect(card).toContainText("comité d’identification, de placement et de révision (CIPR)");
  });

  test("the board page lists its schools by kind of class, linking each school", async ({ page }) => {
    await page.goto("/board/B66044/"); // Thames Valley DSB
    const card = page.locator("#families #in-building");
    await expect(card).toContainText("Board programs by school building");
    await expect(card.locator("summary").filter({ hasText: "Autism" })).toHaveCount(1);
    await expect(card.locator("details").filter({ hasText: "Autism" }).locator('a[href="/school/131377/#in-building"]')).toHaveCount(1);
    await expect(card).toContainText("not by choosing or registering at a school");
  });

  test("no board list naming the school: no in-building card, and no claim that there is none", async ({ page }) => {
    await page.goto(`/school/${PP}/`);
    await expect(page.locator("#in-building")).toHaveCount(0);
    await expect(page.locator("#supports")).not.toContainText("special education classes in this building");
  });

  test("a board we haven't collected yet says so instead of guessing", async ({ page }) => {
    // TDSB: its site refuses automated reading, so its records stay uncollected (docs/HANDOFF.md)
    await page.goto("/school/018929/");
    await expect(page.locator("#attendance")).toContainText("Not yet collected for this board");
    await expect(page.locator("#supports")).toContainText("Special education in Ontario");
  });

  test("an approved board decision reaches the schools it names", async ({ page }) => {
    await page.goto("/school/694304/");
    await expect(page.locator("#board-info")).toContainText("Approved by the board");
    await expect(page.locator("#board-info")).toContainText("June 16, 2026");
  });

  test("board page gathers the families information", async ({ page }) => {
    await page.goto("/board/B66150/");
    await expect(page.locator("#families")).toContainText("Register for School");
    await expect(page.locator("#families")).toContainText("Special Education");
    await expect(page.locator("#results-paper")).toContainText("not comparable");
    const nav = page.getByRole("navigation", { name: "On this page" });
    await expect(nav.getByRole("link", { name: "For families" })).toHaveAttribute("href", "#families");
    for (const href of await nav.locator("a").evaluateAll((as) => as.map((a) => a.getAttribute("href")))) {
      await expect(page.locator(href), href).toHaveCount(1);
    }
  });

  test("a hijacked school website is not linked, and the page says why", async ({ page }) => {
    // 912433: the Ministry's link now leads to an unrelated site (site/school-links.json), and no current one is confirmed
    await page.goto("/school/912433/");
    await expect(page.getByRole("link", { name: "School website" })).toHaveCount(0);
    await expect(page.locator("[data-website-note]")).toContainText("unrelated to the school");
    const data = await (await page.request.get("/data/schools/912433.json")).json();
    expect(data.website).toBeNull();
  });

  test("a hijacked address with a confirmed current site links to the current one", async ({ page }) => {
    // 428833: octc.ca leads to an unrelated site; the current one is in site/school-websites.json
    await page.goto("/school/428833/");
    await expect(page.getByRole("link", { name: "School website" })).toHaveAttribute("href", /cheo\.on\.ca/);
    await expect(page.locator('a[href*="octc.ca"]')).toHaveCount(0); // nor an email there: it could reach a stranger
    const data = await (await page.request.get("/data/schools/428833.json")).json();
    expect(data.email).toBeNull();
  });

  test("student figures say that 0% is rounded, not none", async ({ page }) => {
    await page.goto(`/school/${PP}/`);
    await expect(page.locator("#students")).toContainText("0% can still mean a few students");
  });

  test("nearby schools show their programs", async ({ page }) => {
    await page.goto(`/school/${PP}/`);
    const row = page.locator("#nearby li", { hasText: "Notre Dame Catholic Elementary School" });
    await expect(row.locator(".badge-prog")).toHaveText("French Immersion");
  });
});

test.describe("compare for families", () => {
  test("at a glance first, eras respected, differences-only keeps gaps visible", async ({ page }) => {
    const errors = watch(page);
    await page.goto(`/compare/?ids=${PP},${PP_STC}`);
    const glance = page.locator("#cmp-practical");
    await expect(glance).toContainText("Grade 1 to Grade 8");
    await expect(glance).toContainText("Junior kindergarten to Grade 8");
    await expect(glance.locator("tr", { hasText: "Class sizes" })).toContainText("Not shown: two schools");
    await expect(page.locator("#cmp-eqao")).toContainText("Change since 2021-22");
    await expect(page.locator("#cmp-eqao")).not.toContainText("Change over the period");
    await expect(page.locator("#cmp-experience")).toContainText("I like to read");
    // both have no class sizes shown, for the same reason: that row hides with "only rows that differ"; grades and
    // school type differ (Niagara Falls is a program school, St Catharines a regular one) and stay
    const sameRow = glance.locator("tr", { hasText: "Class sizes" });
    await expect(sameRow).toBeVisible();
    await page.locator('[data-opt="diff"]').check();
    await expect(sameRow).toBeHidden();
    await expect(glance.locator("tr", { hasText: "Grades offered" })).toBeVisible();
    await expect(glance.locator("tr", { hasText: "School type" })).toContainText("Program school (French Immersion)");
    // the toggle doesn't print, so a printed copy says rows are left out (and the screen doesn't need to)
    const note = page.locator(".cmp-diff-note");
    await expect(note).toBeHidden();
    await page.emulateMedia({ media: "print" });
    await expect(note).toBeVisible();
    await expect(page.locator(".cmp-options")).toBeHidden();
    await page.emulateMedia({ media: "screen" });
    expect(errors).toEqual([]);
  });
});

test.describe("map for families", () => {
  test("program chips filter the schools on the map", async ({ page }) => {
    const errors = watch(page);
    await page.goto("/map/");
    await page.locator(".maplibregl-canvas").waitFor({ state: "visible", timeout: 30_000 });
    await page.waitForFunction(() => document.querySelector('[data-map="explore"]')?._map?.getLayer("schools"));
    const filter = () => page.evaluate(() => JSON.stringify(document.querySelector('[data-map="explore"]')._map.getFilter("schools")));
    const note = page.locator("[data-prog-note]");
    await expect(note).toBeHidden();
    await page.getByRole("button", { name: "French Immersion" }).click();
    await expect(page.getByRole("button", { name: "French Immersion" })).toHaveAttribute("aria-pressed", "true");
    await expect(note).toBeVisible();
    // the board's own Immersion list (fb) counts as well as the Ministry's (fi), as in search
    expect(await filter()).toContain('["get","fb"]');
    // and so does the board's own Extended French list (eb)
    await page.getByRole("button", { name: "Extended French" }).click();
    expect(await filter()).toContain('["get","eb"]');
    await page.getByRole("button", { name: "SHSM" }).click();
    expect(await filter()).toContain('["get","sh"]');
    expect(await filter()).not.toContain('["get","fi"]');
    // AP counts the Ledger (ap) or the board's own list (apb); IB the IB Schools of Ontario list (ib) or the board's (ibb)
    await page.getByRole("button", { name: "AP", exact: true }).click();
    expect(await filter()).toContain('["get","ap"]');
    expect(await filter()).toContain('["get","apb"]');
    await page.getByRole("button", { name: "IB", exact: true }).click();
    expect(await filter()).toContain('["get","ib"]');
    expect(await filter()).toContain('["get","ibb"]');
    expect(await filter()).not.toContain('["get","apb"]');
    await page.getByRole("button", { name: "Any program" }).click();
    expect(await filter()).not.toContain('["get","sh"]');
    await expect(note).toBeHidden();
    expect(errors).toEqual([]);
  });
});

test.describe("search for families", () => {
  test("grade filter respects grade ranges, badges show programs, A to Z ordering", async ({ page }) => {
    await page.goto("/search/?q=Niagara%20Falls&grade=JK");
    await expect(page.locator("[data-results] .list")).toBeVisible();
    await expect(page.locator(`a[href="/school/${PP}/"]`)).toHaveCount(0); // starts in Grade 1
    await page.selectOption("[data-grade]", "1");
    await expect(page).toHaveURL(/grade=1/);
    let shown = 0;
    while (!(await page.locator(`a[href="/school/${PP}/"]`).count()) && shown++ < 10) await page.locator("[data-more]").click();
    const row = page.locator(`a[href="/school/${PP}/"]`);
    await expect(row).toContainText("French Immersion");
    await page.selectOption("[data-sort]", "az");
    const names = await page.locator("[data-results] .list .t").allInnerTexts();
    const sorted = [...names].sort((a, b) => a.localeCompare(b, "en-CA", { sensitivity: "base" }));
    expect(names).toEqual(sorted);
  });
});

test.describe("methodology for families", () => {
  test("licence summary is computed, and missing-information states are explained", async ({ page }) => {
    await page.goto("/methodology/");
    const glance = page.locator(".glance-card");
    await expect(glance).toContainText("Open licence");
    await expect(glance).toContainText("no licence stated");
    await expect(glance).not.toContainText("all on open licences");
    await expect(page.locator("#coverage ul").first()).toContainText("Not shown: two schools");
    await expect(page.locator("#eqao ul").first()).toContainText("new trend lines");
    await expect(page.locator(".prose")).not.toContainText("not used yet");
  });
});

test.describe("phone (390px) for families", () => {
  for (const url of [`/school/${PP}/`, `/compare/?ids=${PP},${PP_STC},890200`, "/search/?q=Niagara%20Falls&grade=1", "/board/B67156/"]) {
    test(`no horizontal scroll on ${url}`, async ({ browser }) => {
      const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
      await page.goto(url);
      await page.waitForLoadState("networkidle");
      const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      expect(over).toBeLessThanOrEqual(1);
      await page.close();
    });
  }
});

// Card groups flow in up to two columns: each card sits right under the one above it in its column (no hole
// beside a long card), and a group with one card fills the row.
test.describe("school page layout", () => {
  for (const width of [1280, 820, 390]) {
    test(`cards stack without holes at ${width}px (school, board and postal-area pages)`, async ({ browser }) => {
      const page = await browser.newPage({ viewport: { width, height: 900 } });
      for (const url of [`/school/${PP}/`, "/school/890200/", "/school/724777/", "/board/B66150/", "/fsa/L2J/"]) {
        await page.goto(url);
        const holes = await page.$$eval("main .cards", (groups) => groups.flatMap((g) => {
          const cards = [...g.children].map((c) => ({ c, r: c.getBoundingClientRect() }));
          return cards.flatMap(({ c, r }) => {
            const above = cards.filter((o) => Math.abs(o.r.left - r.left) < 2 && o.r.bottom <= r.top + 1);
            const gap = above.length ? r.top - Math.max(...above.map((o) => o.r.bottom)) : 0;
            const id = c.querySelector("h2,h3")?.textContent.trim().slice(0, 40);
            return gap > 24 ? [`${g.closest("section")?.id}: "${id}" sits ${Math.round(gap)}px below the card above`] : [];
          });
        }));
        expect(holes, url).toEqual([]);
        // charts are drawn near the size they are shown, so their labels match the text around them
        const scales = await page.$$eval("main #results .chart svg, main #enrolment .chart svg", (svgs) => svgs.filter((v) => v.getBoundingClientRect().width > 0).map((v) => +(v.getBoundingClientRect().width / v.viewBox.baseVal.width).toFixed(2)));
        expect(scales.filter((x) => x < 0.75 || x > 1.35), url).toEqual([]);
        if (width >= 760 && url.startsWith("/school/")) {
          // two columns, never three narrow ones
          const lefts = await page.$$eval("main #attendance .cards > *", (cs) => [...new Set(cs.map((c) => Math.round(c.getBoundingClientRect().left)))]);
          expect(lefts.length).toBeLessThanOrEqual(2);
        }
      }
      await page.close();
    });
  }

  test("this school's capacity sits with its enrolment, and the plans card points to it", async ({ page }) => {
    await page.goto(`/school/${PP}/`);
    const space = page.locator("#enrolment .card", { hasText: "Space in the building" });
    await expect(space).toContainText("on-the-ground capacity of 322");
    await expect(page.locator("#board-info")).not.toContainText("on-the-ground capacity of 322");
    await page.locator("#board-info > summary").click(); // the section opens on demand (audit A11)
    await expect(page.locator("#board-info a[href='#enrolment']")).toBeVisible();
  });
});

test.describe("student experience stays compact", () => {
  // Two grades, 13 questions. The old layout was 1,518 px tall at 1280 px and 4,012 px on a phone.
  for (const [width, max] of [[1280, 900], [390, 1500]]) {
    test(`at ${width}px the section is at most ${max}px tall and nothing spills sideways`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto("/school/000078/");
      const exp = page.locator("#experience");
      await expect(exp.locator("details.sq-q")).toHaveCount(13);
      if (width < 800) await exp.locator(".fold-btn").click(); // closed to start on a phone; the height below is the open section
      await expect(exp.locator("details.sq-q").first()).toBeVisible();
      expect((await exp.boundingBox()).height).toBeLessThanOrEqual(max);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
      // board and Ontario figures show beside the school's on a wide card, and inside the row on a phone
      await expect(exp.locator("summary .sq-ref").first())[width > 800 ? "toBeVisible" : "toBeHidden"]();
      await exp.locator("details.sq-q summary").first().click();
      await expect(exp.locator("details.sq-q .sq-years").first()).toContainText("Ontario");
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
    });
  }

  test("a board page uses the same lines, board beside Ontario", async ({ page }) => {
    await page.goto("/board/B66133/");
    const row = page.locator("#experience details.sq-q").first();
    await expect(row.locator("summary .sq-track .sq-m")).toHaveCount(2);
    await row.locator("summary").click();
    await expect(row.locator("thead")).toContainText("Whole board");
  });
});

test.describe("phones", () => {
  test.use({ viewport: { width: 390, height: 664 }, hasTouch: true, isMobile: true });

  test("map: filters sit above the map and say what a tap did", async ({ page }) => {
    const errors = watch(page);
    await page.goto("/map/");
    const count = page.locator("[data-map-count]");
    await expect(count).toContainText(/Showing [\d,]+ schools/);
    const filters = await page.locator(".map-filters").boundingBox();
    const map = await page.locator('[data-map="explore"]').boundingBox();
    expect(filters.y + filters.height).toBeLessThanOrEqual(map.y + 1);
    await page.locator('[data-prog="ap"]').tap();
    await expect(count).toContainText("with Advanced Placement (AP) courses");
    await expect(page.locator('[data-about="ap"]')).toBeVisible();
    await expect(page.locator('[data-about="sh"]')).toBeHidden();
    // AP is a high school program: Elementary alone matches nothing, and the count says why
    await page.locator('[data-level="E"]').tap();
    await expect(count).toContainText("high school program");
    await page.locator('[data-level="all"]').tap();
    await page.locator('[data-prog="sh"]').tap();
    await expect(count).toContainText("Specialist High Skills Major");
    // the map still starts on screen with a program chosen
    expect((await page.locator('[data-map="explore"]').boundingBox()).y).toBeLessThan(664);
    expect(errors).toEqual([]);
  });

  test("menu drops over the page, scrolls on its own and closes every way", async ({ page }) => {
    // a school in the compare list: its tray must not float over the open menu
    await page.addInitScript(() => localStorage.setItem("osf-compare", JSON.stringify([{ id: "456110", name: "Prince Philip Public School" }])));
    await page.goto("/map/");
    await expect(page.locator("[data-compare-tray]")).toBeVisible();
    const menu = page.locator("#mobile-menu");
    const toggle = page.locator("[data-menu-toggle]");
    await toggle.tap();
    await expect(menu).toBeVisible();
    await expect(page.locator("#mobile-menu a[aria-current='page']")).toHaveText("Map");
    expect(await page.evaluate(() => document.documentElement.classList.contains("menu-open"))).toBe(true);
    await expect(page.locator("[data-compare-tray]")).toBeHidden();
    // a tap on the dimmed page closes it
    const below = await menu.evaluate((m) => m.getBoundingClientRect().bottom);
    expect(below).toBeLessThan(660);
    await page.touchscreen.tap(200, Math.round((below + 664) / 2));
    await expect(menu).toBeHidden();
    expect(await page.evaluate(() => document.documentElement.classList.contains("menu-open"))).toBe(false);
    await toggle.tap();
    await page.keyboard.press("Escape");
    await expect(menu).toBeHidden();
    // landscape: taller than the screen, so it scrolls and its last link can be reached
    await page.setViewportSize({ width: 740, height: 340 });
    await toggle.tap();
    const fits = await menu.evaluate((m) => { m.scrollTop = m.scrollHeight; return m.scrollHeight > m.clientHeight && m.querySelector("nav a:last-child").getBoundingClientRect().bottom <= innerHeight; });
    expect(fits).toBe(true);
    await Promise.all([page.waitForURL("**/about/"), menu.locator("nav a:last-child").tap()]);
  });
});
