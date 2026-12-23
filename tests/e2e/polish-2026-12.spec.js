// Status check 2026-12-14: layout (R1-R6, D2, D3, D7, D9, D10), data presentation (D5, D6, P9), Compare's empty
// shortlist (D8), the map's campus and First Nation layers (M1, M3, M4) and college program notes (P1, D11).
const { test, expect } = require("@playwright/test");

const PP = "456110"; // Prince Philip Public School, Niagara Falls: six EQAO charts, five similar schools
const CMP = ["456110", "344834", "419320"];

function watch(page) {
  const errors = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(String(e)));
  return errors;
}

// rows of a grid or wrapping list, as the number of visible children whose tops line up
const rowCounts = (loc) => loc.evaluate((el) => {
  const rows = new Map();
  for (const k of el.children) {
    if (!k.offsetParent) continue;
    const t = Math.round(k.getBoundingClientRect().top);
    rows.set(t, (rows.get(t) || 0) + 1);
  }
  return [...rows.values()];
});

test.describe("R1-R3: short grids never leave one card alone on a wide screen", () => {
  for (const width of [1280, 1920, 2560]) {
    test(`school page at ${width}px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 1000 });
      await page.goto(`/school/${PP}/`);
      for (const sel of ["#results .charts", "#similar ul.tiles"]) {
        const rows = await rowCounts(page.locator(sel).first());
        if (rows.length > 1) expect(rows[rows.length - 1], `${sel} at ${width}: ${rows.join("+")}`).toBeGreaterThan(rows[0] / 2);
      }
      // the facts list: at most four columns, so six facts with one wide one never make 5 + 1
      const cols = await page.locator("dl.facts").evaluate((el) => getComputedStyle(el).gridTemplateColumns.split(" ").length);
      expect(cols).toBeLessThanOrEqual(4);
    });
  }
});

test("R4: board key dates read at a comfortable line length", async ({ page }) => {
  await page.setViewportSize({ width: 1920, height: 1000 });
  await page.goto("/board/B66150/");
  const dd = page.locator(".kd-row dd").first();
  if (await dd.count()) {
    const w = await dd.evaluate((el) => el.getBoundingClientRect().width / parseFloat(getComputedStyle(el).fontSize));
    expect(w).toBeLessThan(50); // 72ch is about 36-40em
  }
});

test("R6: a city's At a glance table gets about two fifths of the row beside its map", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/city/niagara-falls/");
  const [glance, row] = await page.locator(".city-top").evaluate((el) => [el.children[0].getBoundingClientRect().width, el.getBoundingClientRect().width]);
  expect(glance / row).toBeGreaterThan(0.36);
});

test.describe("D2 and D3: Compare", () => {
  test("school columns are equal, earlier EQAO years fold away, the options are remembered", async ({ page }) => {
    const errors = watch(page);
    await page.setViewportSize({ width: 1920, height: 1080 });
    await page.goto(`/compare/?ids=${CMP.join(",")}`);
    const first = page.locator("#cmp-practical .cmp-table table");
    await expect(first).toBeVisible();
    const widths = await first.locator("thead th").evaluateAll((ths) => ths.slice(1).map((th) => th.getBoundingClientRect().width));
    expect(Math.max(...widths) - Math.min(...widths)).toBeLessThan(3);
    // EQAO: charts two to a row, each table showing its latest year with a button for the rest
    const charts = page.locator(".cmp-charts > .cmp-chart");
    expect(await charts.count()).toBeGreaterThan(1);
    const tops = await charts.evaluateAll((cs) => cs.slice(0, 2).map((c) => Math.round(c.getBoundingClientRect().top)));
    expect(tops[0]).toBe(tops[1]);
    const btn = page.locator("[data-all-years]").first();
    await expect(btn).toBeVisible();
    const table = page.locator(".cmp-charts .cmp-table").first();
    const shown = () => table.locator("tbody tr").evaluateAll((trs) => trs.filter((tr) => tr.offsetParent).length);
    const before = await shown();
    await btn.click();
    await expect(btn).toHaveAttribute("aria-expanded", "true");
    expect(await shown()).toBeGreaterThan(before);
    // the status check measured 16,196 px; about 12,500 now (10,800 with "Only rows that differ")
    expect(await page.evaluate(() => document.documentElement.scrollHeight)).toBeLessThan(13500);
    // "Only rows that differ" says how many rows it hides, and is still on after a reload
    await page.locator('[data-opt="diff"]').check();
    await expect(page.locator("[data-cmp-hidden]")).toBeVisible();
    await expect(page.locator("[data-cmp-hidden]")).toContainText(/row/);
    await page.reload();
    await expect(page.locator('[data-opt="diff"]')).toBeChecked();
    await expect(page.locator("[data-compare-root]")).toHaveClass(/diff-only/);
    await page.locator('[data-opt="diff"]').uncheck();
    expect(errors).toEqual([]);
  });

  test("D8: with nothing saved, Compare's actions stay hidden", async ({ page }) => {
    await page.goto("/compare/");
    await expect(page.locator("[data-cmp-actions]")).toBeHidden();
    await expect(page.locator("[data-cmp-options]")).toBeHidden();
  });
});

test.describe("D9: postal-area pages", () => {
  test("a still sketch fills the map box at once, and the list sits beside the map on a wide screen", async ({ browser }) => {
    const ctx = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 1600, height: 1000 } });
    const page = await ctx.newPage();
    await page.goto("/fsa/L2E/");
    const sketch = page.locator(".map-fallback .map-static");
    await expect(sketch).toBeVisible();
    expect(await sketch.locator("circle").count()).toBeGreaterThan(3);
    await expect(sketch.locator("path.ms-area")).toHaveCount(1);
    const [map, list] = await Promise.all([page.locator(".fsa-map").boundingBox(), page.locator("#schools").boundingBox()]);
    expect(Math.abs(map.y - list.y)).toBeLessThan(40); // side by side
    expect(list.x).toBeLessThan(map.x);
    await ctx.close();
  });
  test("on a phone the map comes first and is short", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/fsa/L2E/");
    const h = await page.locator('[data-map="fsa"]').evaluate((el) => el.getBoundingClientRect().height);
    expect(h).toBeLessThanOrEqual(520);
  });
});

test.describe("D5 and D6: places", () => {
  test("Scarborough's page says it is part of the City of Toronto and links the other places", async ({ page }) => {
    await page.goto("/city/scarborough/");
    const note = page.locator("#same-municipality");
    await expect(note).toContainText("Toronto");
    await expect(note.locator('a[href="/city/toronto/"]')).toHaveCount(1);
    await expect(note.locator('a[href="/city/north-york/"]')).toHaveCount(1);
  });
  test("Toronto's page points to its former cities", async ({ page }) => {
    await page.goto("/city/toronto/");
    const note = page.locator("#same-municipality");
    for (const slug of ["scarborough", "north-york", "etobicoke"]) await expect(note.locator(`a[href="/city/${slug}/"]`)).toHaveCount(1);
  });
  test("a place keeps the fullest spelling the Ministry's list uses", async ({ page }) => {
    await page.goto("/city/st-catharines/");
    await expect(page.locator("h1")).toContainText("St. Catharines");
    await page.goto("/city/sault-ste-marie/");
    await expect(page.locator("h1")).toContainText("Sault Ste. Marie");
    // official names for places the list spells only without a period (site/place-overrides.json)
    await page.goto("/city/st-jacobs/");
    await expect(page.locator("h1")).toContainText("St. Jacobs");
  });
  test("D7: the cities index fills each letter's columns evenly on a wide screen", async ({ page }) => {
    await page.setViewportSize({ width: 1920, height: 1000 });
    await page.goto("/cities/");
    const counts = await page.locator(".cols-split").first().evaluate((el) => [...el.querySelectorAll(":scope > .col")].map((c) => c.children.length || c.querySelectorAll("li").length));
    expect(Math.max(...counts) - Math.min(...counts)).toBeLessThanOrEqual(1);
  });
});

test.describe("M1, M3, M4: the Map page", () => {
  test("every school system starts ticked, and colleges and universities have their own boxes", async ({ page }) => {
    await page.goto("/map/");
    await expect(page.locator("input[data-sys], input[data-system]")).not.toHaveCount(0);
    for (const box of await page.locator("input[data-sys], input[data-system]").all()) await expect(box).toBeChecked();
    await expect(page.locator('input[data-campuses="c"]')).toHaveCount(1);
    await expect(page.locator('input[data-campuses="u"]')).toHaveCount(1);
  });
});

test.describe("P1, D11, P9: college pages", () => {
  test("the program list says it is the Ministry's, and says where students apply", async ({ page }) => {
    await page.goto("/college/niagara-college/");
    await expect(page.locator("main")).toContainText("apply to colleges through ontariocolleges.ca");
    await expect(page.locator("main")).not.toContainText("this site copies no program lists");
  });
  test("the French page says program names are in the college's own language", async ({ page }) => {
    await page.goto("/fr/college/niagara-college/");
    await expect(page.locator(".ps-prog-lang")).toBeVisible();
  });
});

test.describe("D10: search map", () => {
  test("a search for niagara opens on the peninsula and offers the far name matches", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/search/?q=niagara");
    await expect(page.locator("[data-ps-named] a")).toHaveText([/Niagara College/]); // the college comes above the schools
    // the first school is Niagara Street Junior PS in Toronto: kept first, but not in the opening view
    await expect(page.locator(".results-list .row-link").first()).toContainText("Toronto");
    await page.locator('[data-map="results"]').scrollIntoViewIfNeeded();
    await page.locator('[data-map="results"] .maplibregl-canvas').waitFor({ state: "visible", timeout: 30_000 });
    const more = page.locator("[data-map-all]");
    await expect(more).toBeVisible();
    await expect(more).toContainText("outside this view");
    // clear of the compare tray at the bottom of the screen
    const box = await more.boundingBox();
    const map = await page.locator('[data-map="results"]').boundingBox();
    expect(box.y - map.y).toBeLessThan(40);
    const before = await page.evaluate(() => document.querySelector('[data-map="results"]')._map.getZoom());
    await more.click();
    await expect(more).toBeHidden();
    await expect.poll(() => page.evaluate(() => document.querySelector('[data-map="results"]')._map.getZoom())).toBeLessThan(before);
  });
});

test.describe("R7: university panels", () => {
  test("OSAP on the left, teaching staff and 'not published' stacked on the right", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/university/brock-university/");
    const box = async (id) => page.locator(`.ps-pair > #${id}`).boundingBox();
    const [osap, staff, notPub] = [await box("osap"), await box("staff"), await box("not-published")];
    expect(Math.abs(staff.x - notPub.x)).toBeLessThan(2); // same column
    expect(notPub.x).toBeGreaterThan(osap.x + osap.width - 2); // right of OSAP
    expect(notPub.y).toBeLessThan(osap.y + osap.height); // beside it, not below it
    expect(notPub.y - (staff.y + staff.height)).toBeLessThan(20); // the stack sits together
  });
  test("with no OSAP figures, the 'not published' list spans on the right and the short two stack together", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/university/universite-de-hearst/");
    await expect(page.locator(".ps-pair [data-outcome=osap]")).toHaveCount(0);
    const box = async (id) => page.locator(`.ps-pair > #${id}`).boundingBox();
    const [osap, staff, notPub] = [await box("osap"), await box("staff"), await box("not-published")];
    expect(Math.abs(osap.x - staff.x)).toBeLessThan(2); // OSAP and staff in one column
    expect(staff.y - (osap.y + osap.height)).toBeLessThan(20); // together, not pushed apart
    expect(notPub.x).toBeGreaterThan(osap.x + osap.width - 2); // the list on the right
    expect(Math.abs(notPub.y - osap.y)).toBeLessThan(2); // from the top
  });
  test("a college keeps its pair", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/college/niagara-college/");
    const kids = page.locator(".ps-pair > *");
    await expect(kids).toHaveCount(2);
    const [a, b] = [await kids.nth(0).boundingBox(), await kids.nth(1).boundingBox()];
    expect(Math.abs(a.y - b.y)).toBeLessThan(2);
  });
});
