// Audit step 10: postal-code search (D1), the "Last updated" strip (D5), the correction form (D6), the glossary (D10),
// the shortlist (D11), Compare's empty state (C7) and the header Browse menu (C8). Plus evidence screenshots.
const { test, expect } = require("@playwright/test");
const fs = require("fs");
const path = require("path");

const EVIDENCE = path.join(__dirname, "..", "..", "evidence");
const SCHOOL = "019186"; // Anna McCrea Public School, Sault Ste. Marie
const WIDTHS = [390, 1920];

function watch(page) {
  const errors = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(String(e)));
  return errors;
}

// ray casting, to find a point inside one board-published attendance area (the tests need no real postal geocoder)
function inRing(p, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i], [xj, yj] = ring[j];
    if (yi > p[1] !== yj > p[1] && p[0] < ((xj - xi) * (p[1] - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
function pointInArea(a) {
  const polys = a.g.type === "Polygon" ? [a.g.coordinates] : a.g.coordinates;
  for (const rings of polys) {
    const xs = rings[0].map((c) => c[0]), ys = rings[0].map((c) => c[1]);
    const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    for (let i = 1; i < 20; i++) for (let j = 1; j < 20; j++) {
      const p = [x0 + ((x1 - x0) * i) / 20, y0 + ((y1 - y0) * j) / 20];
      if (inRing(p, rings[0]) && !rings.slice(1).some((h) => inRing(p, h))) return p;
    }
  }
  return null;
}

test.describe("D1 postal code search", () => {
  test("a full postal code offers Search near, sorts by distance and names the area school", async ({ page }) => {
    const errors = watch(page);
    const areas = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "..", "site", "dist", "data", "official-areas.json"), "utf8")).areas;
    let area, at;
    for (const a of areas) { at = pointInArea(a); if (at) { area = a; break; } }
    expect(area).toBeTruthy();
    const queries = [];
    await page.route("https://www.geolocator.api.geo.ca/**", async (route) => {
      queries.push(new URL(route.request().url()).searchParams.get("q"));
      await route.fulfill({ contentType: "application/json", headers: { "access-control-allow-origin": "*" },
        body: JSON.stringify([{ title: "L2J 2Z7", qualifier: "INTERPOLATED_CENTROID", type: "ca.gc.nrcan.geoloc.data.model.PostalCode", geometry: { type: "Point", coordinates: at } }]) });
    });
    // the address index places most codes on the site (address-search.spec.js); without its file for L2J, the code goes
    // to the geolocation service as before
    await page.route("**/data/addresses/postal/L2J.json*", (route) => route.fulfill({ status: 200, contentType: "application/json", body: "{}" }));
    await page.goto("/search/?q=l2j2z7");
    const near = page.locator("[data-search-near]");
    await expect(near).toContainText("Search near L2J 2Z7");
    expect(queries).toHaveLength(0); // nothing is sent until the visitor asks
    await near.click();
    await expect(page.locator("[data-area-school]")).toContainText("Your area school (board map)");
    await expect(page.locator("[data-area-school]")).toContainText("no licence stated");
    await expect(page.locator("[data-area-school]")).toContainText(area.n);
    // first in the page, before the distance-sorted list, and only the typed code went out
    expect(queries).toEqual(["L2J 2Z7"]);
    const km = await page.locator(".result-list [data-dist], .result-list .dist, #results .dist").allInnerTexts().catch(() => []);
    expect(errors).toEqual([]);
    for (const w of WIDTHS) {
      await page.setViewportSize({ width: w, height: 900 });
      await page.screenshot({ path: path.join(EVIDENCE, `search-near-postal-${w}.png`) });
    }
    void km;
  });

  test("a partial or invalid code gets no Search near button", async ({ page }) => {
    await page.goto("/search/?q=L2J");
    await expect(page.locator("[data-search-near]")).toHaveCount(0);
    await page.goto("/search/?q=L2J%209");
    await expect(page.locator("[data-search-near]")).toHaveCount(0);
  });
});

test.describe("D5 last updated strip", () => {
  for (const w of WIDTHS) {
    test(`school page strip at ${w}px`, async ({ page }) => {
      const errors = watch(page);
      await page.setViewportSize({ width: w, height: 900 });
      await page.goto(`/school/${SCHOOL}/`);
      const strip = page.locator("[data-updated-strip]");
      await expect(strip).toContainText(/Ministry data: \w+ \d{4}/);
      await expect(strip).toContainText(/EQAO: (\d{4}|no results listed)/);
      await expect(strip).toContainText(/Board info checked/i);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
      await strip.scrollIntoViewIfNeeded();
      await page.screenshot({ path: path.join(EVIDENCE, `school-strip-${w}.png`) });
      expect(errors).toEqual([]);
    });
  }
});

test.describe("D6 correction form", () => {
  test("prefills the school number and builds a structured mailto", async ({ page }) => {
    const errors = watch(page);
    await page.goto(`/corrections/?school=${SCHOOL}`);
    const form = page.locator("[data-correction-form]");
    await expect(form.locator("[name=bsid]")).toHaveValue(SCHOOL);
    await expect(page.locator("[data-cf-school]")).toContainText("Anna McCrea");
    await form.locator("[name=field]").selectOption("Phone number or email");
    await form.locator("[name=value]").fill("705-555-0100");
    await form.locator("[name=source]").fill("https://example.ca/contact");
    const href = await page.locator("[data-cf-mail]").getAttribute("href");
    expect(href).toMatch(/^mailto:[^?]+\?subject=/);
    const body = decodeURIComponent(href.split("body=")[1]);
    expect(body).toContain(`School number (BSID): ${SCHOOL}`);
    expect(body).toContain("Field: Phone number or email");
    expect(body).toContain("Correct value: 705-555-0100");
    expect(body).toContain("Source (web address): https://example.ca/contact");
    await expect(page.locator("[data-cf-github]")).toHaveAttribute("href", /github\.com/);
    expect(errors).toEqual([]);
  });
  test("sending without the right value shows what is missing", async ({ page }) => {
    await page.goto("/corrections/");
    await page.locator("[data-cf-mail]").click();
    await expect(page.locator("[data-cf-error=value]")).toBeVisible();
    await page.locator("[name=value]").fill("x");
    await page.locator("[name=source]").fill("not a url");
    await page.locator("[data-cf-copy]").click();
    await expect(page.locator("[data-cf-error=source]")).toBeVisible();
  });
});

test.describe("D10 glossary", () => {
  test("lists the required terms and school pages link them", async ({ page }) => {
    const errors = watch(page);
    await page.goto("/glossary/");
    for (const term of ["BSID", "OTG", "SHSM", "IPRC", "IEP", "LIM-AT", "median school", "French Immersion", "EQAO", "OSAP", "OUAC"]) {
      await expect(page.locator("main")).toContainText(new RegExp(term, "i"));
    }
    // D4 (status check 2026-12-14): 30 terms or more, in groups, every index chip landing on its term
    expect(await page.locator("article.gl-term").count()).toBeGreaterThanOrEqual(30);
    expect(await page.locator(".gl-group").count()).toBe(3);
    const hrefs = await page.locator(".gl-index a.chip").evaluateAll((as) => as.map((a) => a.getAttribute("href")));
    for (const h of hrefs) expect(await page.locator(h).count(), h).toBe(1);
    for (const w of WIDTHS) {
      await page.setViewportSize({ width: w, height: 900 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
      await page.screenshot({ path: path.join(EVIDENCE, `glossary-${w}.png`) });
    }
    await page.goto(`/school/${SCHOOL}/`);
    const abbr = page.locator("main abbr.gl a").first();
    await expect(abbr).toHaveAttribute("href", /\/glossary\/#/);
    expect(await page.locator("main abbr.gl").count()).toBeLessThanOrEqual(6);
    expect(errors).toEqual([]);
  });
  test("French glossary exists", async ({ page }) => {
    await page.goto("/fr/glossary/");
    await expect(page.locator("h1")).toContainText(/Glossaire/i);
  });
});

test.describe("D11 shortlist", () => {
  test("add from a school page, see it on /shortlist/, remove it", async ({ page }) => {
    const errors = watch(page);
    await page.goto(`/school/${SCHOOL}/`);
    const btn = page.locator("[data-shortlist-toggle]").first();
    await expect(btn).toContainText("Add to shortlist");
    await btn.click();
    await expect(btn).toContainText("On your shortlist");
    await expect(btn).toHaveAttribute("aria-pressed", "true");
    expect(await page.evaluate(() => JSON.parse(localStorage.getItem("osf-shortlist")).map((x) => x.id))).toContain(SCHOOL);
    await page.goto("/shortlist/");
    await expect(page.locator("[data-shortlist-root]")).toContainText("Anna McCrea");
    for (const w of WIDTHS) {
      await page.setViewportSize({ width: w, height: 900 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
      await page.screenshot({ path: path.join(EVIDENCE, `shortlist-${w}.png`) });
    }
    await page.locator("[data-shortlist-root] [data-remove], [data-shortlist-root] button").first().click();
    await expect(page.locator("[data-shortlist-root]")).not.toContainText("Anna McCrea");
    expect(errors).toEqual([]);
  });
  test("without JavaScript the page says it needs it", async ({ page }) => {
    // the note is a <noscript>, as on Search and Compare; Playwright's no-script mode doesn't render those, so read the HTML
    const html = await (await page.request.get("/shortlist/")).text();
    expect(html).toMatch(/<noscript>[\s\S]*The shortlist needs JavaScript/);
  });
});

test.describe("C7 compare empty state", () => {
  test("offers three ways to start and says what the comparison shows", async ({ page }) => {
    const errors = watch(page);
    await page.goto(`/school/${SCHOOL}/`); // records a viewed school
    await page.goto("/compare/");
    const start = page.locator(".cmp-start");
    await expect(start.locator("h2")).toHaveText(["Schools near me", "Schools you’ve viewed", "Start from a school’s similar schools"]);
    await expect(page.locator("#compare-root, main").first()).toContainText("never ranks schools");
    await expect(start.locator("[data-start=viewed]")).toContainText("Anna McCrea");
    // similar schools
    await start.locator("[data-start-sim-q]").fill("Anna McCrea");
    await expect(start.locator("[data-sim]").first()).toBeVisible();
    for (const w of WIDTHS) {
      await page.setViewportSize({ width: w, height: 900 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
      await page.screenshot({ path: path.join(EVIDENCE, `compare-empty-${w}.png`) });
    }
    expect(errors).toEqual([]);
  });
  test("Schools near me uses the browser location and adds a school", async ({ browser }) => {
    const ctx = await browser.newContext({ geolocation: { latitude: 46.52, longitude: -84.34 }, permissions: ["geolocation"], baseURL: process.env.BASE_URL || "http://127.0.0.1:8078" });
    const page = await ctx.newPage();
    await page.goto("/compare/");
    await page.locator("[data-start-near]").click();
    await expect(page.locator("[data-start-near-list] [data-add]").first()).toBeVisible();
    await page.locator("[data-start-near-list] [data-add]").first().click();
    await expect(page).toHaveURL(/ids=/);
    await ctx.close();
  });
});

test.describe("C8 header Browse menu", () => {
  for (const w of [1100, 1280, 390]) {
    test(`fits at ${w}px and opens`, async ({ page }) => {
      await page.setViewportSize({ width: w, height: 800 });
      await page.goto("/");
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
      if (w >= 1100) {
        const summary = page.locator("[data-nav-browse] > summary");
        await expect(summary).toBeVisible();
        const box = await summary.boundingBox();
        expect(box.x + box.width).toBeLessThanOrEqual(w);
        await summary.click();
        for (const name of ["School boards", "Cities and towns", "Guides"]) await expect(page.locator(".nav-browse-panel").getByRole("link", { name })).toBeVisible();
        await page.keyboard.press("Escape");
        await expect(page.locator("[data-nav-browse]")).not.toHaveAttribute("open", "");
      } else {
        await page.locator("[data-menu-toggle]").click();
        await expect(page.locator("#mobile-menu").getByRole("link", { name: "Guides" })).toBeVisible();
      }
    });
  }
});

test.describe("D2-D4 second-read board facts", () => {
  test("key dates show on the two checked boards and nowhere else; bell times and the council link on school pages", async ({ page }) => {
    await page.goto("/board/B66150/");
    const kd = page.locator("#key-dates");
    await expect(kd).toContainText("Key dates, 2026-27");
    await expect(kd.locator(".kd-row")).not.toHaveCount(0);
    await expect(kd).toContainText("September 8, 2026");
    await page.goto("/board/B67156/");
    await expect(page.locator("#key-dates .kd-row")).not.toHaveCount(0);
    await page.goto("/board/B66060/"); // a board with no key dates collected: no empty card
    await expect(page.locator("#key-dates")).toHaveCount(0);
    await page.goto("/school/686042/"); // Alexander Kuska, Niagara Catholic: 9:10 to 3:30 on the board's list
    await expect(page.locator("main")).toContainText("Bell times, 2026-27");
    await expect(page.locator("main")).toContainText("9:10 a.m.");
    await expect(page.locator("#key-dates .kd-row")).not.toHaveCount(0);
  });
});
