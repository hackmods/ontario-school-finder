// Address search from the address index (/data/addresses/, scripts/address-index.mjs, site/static/js/address.js):
// the formats people type, suggestions in the search box, results placed without asking anyone, the "which one?"
// choice, postal codes, and the geolocation service only for what the index can't place.
const { test, expect } = require("@playwright/test");
const fs = require("fs");
const path = require("path");
const { pathToFileURL } = require("url");

const DIST = path.join(__dirname, "..", "..", "site", "dist");
const INDEX = path.join(DIST, "data", "addresses");
const GEO = "https://www.geolocator.api.geo.ca/**";

// the matcher against the built index, read from disk the way the browser reads it over the network
async function matcher() {
  const mod = await import(pathToFileURL(path.join(DIST, "static", "js", "address.js")).href);
  const cache = new Map();
  const load = (rel) => {
    if (!cache.has(rel)) cache.set(rel, fs.existsSync(path.join(INDEX, rel)) ? JSON.parse(fs.readFileSync(path.join(INDEX, rel), "utf8")) : null);
    return cache.get(rel);
  };
  const io = { towns: new Set(load("towns.json")), loadShard: async (k) => load(`streets/${k}.json`), loadBucket: async (id) => load(`n/${id}.json`) };
  return { mod, io };
}

// every request to the geolocation service is answered here (and counted): the tests never reach the real one
async function mockGeocoder(page, answer = []) {
  const asked = [];
  await page.route(GEO, async (route) => {
    asked.push(new URL(route.request().url()).searchParams.get("q"));
    await route.fulfill({ contentType: "application/json", headers: { "access-control-allow-origin": "*" }, body: JSON.stringify(answer) });
  });
  return asked;
}

// ray casting, as area-lookup.js does in the browser
function inRing(p, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i], [xj, yj] = ring[j];
    if (yi > p[1] !== yj > p[1] && p[0] < ((xj - xi) * (p[1] - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
// each area's bounding box, so a point far from it skips the ring test (thousands of codes x every area otherwise)
function bbox(g) {
  if (!g.bb) {
    const polys = g.type === "Polygon" ? [g.coordinates] : g.type === "MultiPolygon" ? g.coordinates : [];
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const rings of polys) for (const [x, y] of rings[0]) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
    g.bb = [x0, y0, x1, y1];
  }
  return g.bb;
}
function inGeometry(p, g) {
  const [x0, y0, x1, y1] = bbox(g);
  if (p[0] < x0 || p[0] > x1 || p[1] < y0 || p[1] > y1) return false;
  const polys = g.type === "Polygon" ? [g.coordinates] : g.type === "MultiPolygon" ? g.coordinates : [];
  return polys.some((rings) => inRing(p, rings[0]) && !rings.slice(1).some((h) => inRing(p, h)));
}

function watch(page) {
  const errors = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(String(e)));
  return errors;
}

test.describe("address matcher", () => {
  test.skip(!fs.existsSync(path.join(INDEX, "meta.json")), "no address index in site/dist (node scripts/address-index.mjs)");

  test("the formats people type find the same building", async () => {
    const { mod, io } = await matcher();
    const kingston = [];
    for (const q of ["216 Ontario St, Kingston", "216 Ontario Street Kingston ON K7L 2Z3", "4-216 Ontario St, Kingston", "Unit 4, 216 Ontario St, Kingston",
      "Apt 302 216 Ontario St Kingston", "216 Ontario St #4, Kingston", "216 ontario st kingston", "216 Ontario St, Kingston, Ontario"]) {
      const r = await mod.locate(q, io);
      expect(r.status, q).toBe("exact");
      expect(r.label, q).toBe("216 Ontario St, Kingston");
      kingston.push(`${r.lat},${r.lon}`);
    }
    expect(new Set(kingston).size).toBe(1);
    for (const [q, label] of [
      ["300 Saint Clair Avenue West Toronto", "300 St. Clair Ave W, Toronto"],
      ["550 Northern Ave, Sault Ste Marie P6B 4J4", "550 Northern Ave E, Sault Ste. Marie"],
      ["1000 rue Notre-Dame, Embrun", "1000 Notre Dame St, Russell (Embrun)"],
      ["5000 Yonge St, North York", "5000 Yonge St, Toronto (North York)"],
    ]) {
      const r = await mod.locate(q, io);
      expect(r.status, q).toBe("exact");
      expect(r.label, q).toBe(label);
    }
  });

  test("a suggestion's label finds its own street again", async () => {
    const { mod, io } = await matcher();
    for (const q of ["71 Main St W Ham", "216 Ontario St", "Unit 4, 216 Ontario St, King", "4-216 Ontario", "1000 rue Notre", "14608 Highway 38", "100 Queen St W, Tor"]) {
      const list = await mod.suggest(q, io);
      expect(list.length, q).toBeGreaterThan(0);
      for (const s of list) {
        const r = await mod.locate(s.label, io);
        expect(["exact", "between", "approx"], `${q} -> ${s.label}`).toContain(r.status);
        expect(r.label, s.label).toBe(s.label);
      }
    }
  });

  test("no town and many streets: a choice, not a guess", async () => {
    const { mod, io } = await matcher();
    const r = await mod.locate("5 Main St", io);
    expect(r.status).toBe("choices");
    expect(r.choices.length).toBeGreaterThan(2);
    expect((await mod.locate("King St W and James St N, Hamilton", io)).status).toBe("not-an-address");
    expect(mod.looksLikeCorner("King St W and James St N, Hamilton")).toBe(true);
    expect(mod.looksLikeAddress("4-71 Main St")).toBe(true);
    expect(mod.looksLikeAddress("Unit 4, 71 Main St")).toBe(true);
    expect(mod.looksLikeAddress("5 km")).toBe(false);
    expect(mod.looksLikeAddress("Kingston")).toBe(false);
  });

  test("the build checked itself against every school's own address", async () => {
    const meta = JSON.parse(fs.readFileSync(path.join(INDEX, "meta.json"), "utf8"));
    expect(meta.check.schools).toBeGreaterThan(4500);
    expect((meta.check.exact + meta.check.between + meta.check.approx) / meta.check.schools).toBeGreaterThan(0.85);
    expect(meta.check.exactWithin500m / meta.check.exact).toBeGreaterThan(0.9);
  });
});

test.describe("address search on the site", () => {
  test.skip(!fs.existsSync(path.join(INDEX, "meta.json")), "no address index in site/dist (node scripts/address-index.mjs)");

  test("the search box suggests whole addresses first", async ({ page }) => {
    const errors = watch(page);
    const asked = await mockGeocoder(page);
    await page.goto("/");
    const box = page.locator("[data-search-home] input").first();
    await box.fill("216 Ontario St King");
    const first = page.locator("[data-search-home] [role=option]").first();
    await expect(first).toContainText("216 Ontario St, Kingston");
    await expect(first).toContainText("Schools nearest this address");
    await first.click();
    await expect(page).toHaveURL(/\/search\/\?q=216%20Ontario%20St%2C%20Kingston&address=1/);
    await expect(page.locator("[data-results] h2", { hasText: "Schools nearest to" })).toContainText("Schools nearest to 216 Ontario St, Kingston");
    await expect(page.locator("[data-results] .note").first()).toContainText("National Address Register");
    await expect(page.locator("[data-results] .list li").first()).toBeVisible();
    expect(asked).toEqual([]);
    expect(errors).toEqual([]);
  });

  test("an address typed and searched goes straight to its results, unit number and all", async ({ page }) => {
    const asked = await mockGeocoder(page);
    await page.goto(`/search/?q=${encodeURIComponent("4-216 Ontario St Kingston ON")}`);
    await expect(page.locator("[data-results] h2", { hasText: "Schools nearest to" })).toContainText("Schools nearest to 216 Ontario St, Kingston");
    expect(asked).toEqual([]);
  });

  test("several streets fit: the page asks which one", async ({ page }) => {
    const asked = await mockGeocoder(page);
    await page.goto(`/search/?q=${encodeURIComponent("5 Main St")}&address=1`);
    const choices = page.locator("[data-address-choices]");
    await expect(choices).toContainText("Which address?");
    expect(await choices.locator("li a").count()).toBeGreaterThan(2);
    await choices.locator("li a").first().click();
    await expect(page.locator("[data-results] h2", { hasText: "Schools nearest to" })).toContainText(/Schools nearest to 5 Main St/);
    expect(asked).toEqual([]);
  });

  test("a street corner still goes to the geolocation service", async ({ page }) => {
    const at = [-79.8691, 43.2567];
    const asked = await mockGeocoder(page, [{ title: "James Street North & King Street West, City Of Hamilton, Ontario", qualifier: "LOCATION", type: "ca.gc.nrcan.geoloc.data.model.Intersection", geometry: { type: "Point", coordinates: at } }]);
    await page.goto(`/search/?q=${encodeURIComponent("King St W and James St N, Hamilton")}&address=1`);
    await expect(page.locator("[data-results] h2", { hasText: "Schools nearest to" })).toContainText("Schools nearest to James Street North & King Street West");
    expect(asked).toEqual(["King St W and James St N, Hamilton, Ontario"]);
  });

  test("a postal code is placed on this site and names the area school", async ({ page }) => {
    // a postal code whose point falls inside one of the attendance areas boards publish
    const areas = JSON.parse(fs.readFileSync(path.join(DIST, "data", "official-areas.json"), "utf8")).areas;
    let code = null, area = null;
    for (const f of fs.readdirSync(path.join(INDEX, "postal")).filter((x) => /^[A-Z]\d[A-Z]\.json$/.test(x) && x[1] !== "0")) {
      const codes = JSON.parse(fs.readFileSync(path.join(INDEX, "postal", f), "utf8"));
      for (const [rest, p] of Object.entries(codes)) {
        const a = areas.find((x) => inGeometry([p[1], p[0]], x.g));
        if (a) { code = `${f.slice(0, 3)} ${rest}`; area = a; break; }
      }
      if (code) break;
    }
    expect(code).toBeTruthy();
    const asked = await mockGeocoder(page);
    await page.goto(`/search/?q=${encodeURIComponent(code)}&near=1`);
    await expect(page.locator("[data-results] h2", { hasText: "Schools nearest to" })).toContainText(`Schools nearest to ${code}`);
    await expect(page.locator("[data-area-school]")).toContainText(area.n);
    await expect(page.locator("[data-results] .note").first()).toContainText("the code was not sent anywhere");
    expect(asked).toEqual([]);
  });

  test("French pages say the same in French", async ({ page }) => {
    await mockGeocoder(page);
    await page.goto(`/fr/search/?q=${encodeURIComponent("216 Ontario St, Kingston")}&address=1`);
    await expect(page.locator("[data-results] .note").first()).toContainText("Registre national des adresses");
  });
});
