const { test, expect } = require("@playwright/test");
const { colleges } = require("../../site/data/college-programs.json");
const { institutions } = require("../../site/data/post-secondary.json");

const route = "/postsecondary/compare/";
const collegeIds = ["niagara-college", "algonquin-college", "durham-college"];
const universityIds = ["university-of-waterloo", "carleton-university"];
// The two Practical Nursing approvals share their college, title and field.
const programs = ["01197", "01076", "01123"].map(aps =>
  colleges["niagara-college"].find(row => row.aps === aps && !row.non_credit));
const approvalIds = programs.map(row => row.approval_id);

async function selected(page, expected) {
  await expect.poll(() => page.locator("[data-remove]").evaluateAll(buttons =>
    buttons.map(button => button.dataset.remove))).toEqual(expected);
}

for (const lang of ["", "/fr"]) {
  test("public institution selections and compatible outcomes " + (lang || "en"), async ({ page }) => {
    for (const ids of [collegeIds, universityIds, [collegeIds[0], universityIds[1]]]) {
      await page.goto(lang + route + "?institutions=" + ids.join(","));
      await selected(page, ids);
      await expect(page.locator("#cmp-kind")).toHaveValue("institutions");
      const results = page.locator("#cmp-results");
      await expect(results.locator("table").first()).toBeVisible();
      const outcomes = page.locator("[data-outcomes]");
      if (ids === collegeIds || ids === universityIds) {
        await expect(outcomes).toBeVisible();
        for (const id of ids) {
          const inst = institutions.find(row => row.id === id);
          const value = (inst.kpi?.employment ?? inst.ougs.six_months).value;
          await expect(outcomes).toContainText(value.toLocaleString(lang ? "fr-CA" : "en-CA"));
        }
      } else {
        await expect(outcomes).toBeHidden();
      }
      for (const width of [375, 768, 1280, 1920, 2560]) {
        await page.setViewportSize({ width, height: 900 });
        expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), width + "px").toBe(true);
        if (width >= 768 && ids === collegeIds) {
          const offsets = await outcomes.evaluate(section => {
            const right = cell => {
              const range = document.createRange();
              range.selectNodeContents(cell.querySelector("a"));
              return range.getBoundingClientRect().right;
            };
            const headers = [...section.querySelectorAll("thead th:not(:first-child)")].map(right);
            return [...section.querySelectorAll("tbody tr")].flatMap(row =>
              [...row.querySelectorAll("td")].map((cell, i) => Math.abs(right(cell) - headers[i])));
          });
          expect(Math.max(...offsets)).toBeLessThanOrEqual(1);
        }
        if (ids === collegeIds && width === (lang ? 375 : 1280)) {
          // A tall element capture can paint the sticky header over the French introduction.
          await page.emulateMedia({ reducedMotion: "reduce" });
          await outcomes.evaluate(el => el.scrollIntoView({ block: "start" }));
          if (lang) await page.screenshot({ path: `evidence/ps-comparison-${width}.png` });
          else await outcomes.screenshot({ path: `evidence/ps-comparison-${width}.png` });
        }
      }
    }
  });

  test("mobile choices stay readable and the comparison comes into view " + (lang || "en"), async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 568 });
    await page.goto(lang + route);
    const choices = page.locator("[data-add]");
    await expect(choices).toHaveCount(6);
    await expect(page.locator("#cmp-more")).toBeVisible();
    await page.locator("#cmp-more").click();
    await expect(choices).toHaveCount(12);
    await expect(choices.nth(6)).toBeFocused();
    expect(await page.locator("#cmp-matches").evaluate(el => el.scrollHeight <= el.clientHeight)).toBe(true);
    await choices.first().click();
    await expect(page.locator("#cmp-status")).toContainText("Algoma");
    await expect(choices.first()).toBeInViewport({ ratio: 1 });
    await choices.first().click();
    await expect(page.locator("#cmp-results")).toBeFocused();
    await expect(page.locator(".cmp-toolbar")).toBeInViewport({ ratio: 1 });
    await expect(page.locator("#cmp-results thead").first()).toBeInViewport({ ratio: 1 });
    await expect(page.locator("#cmp-results tbody tr").first()).toBeInViewport();

    const search = page.locator("#cmp-search");
    await page.locator("#cmp-browse").click();
    await expect(search).toBeFocused();
    await expect(choices.first()).toBeInViewport({ ratio: 1 });
    await choices.first().press("Enter");
    await page.locator("[data-remove]").first().click();
    await expect(page.locator("#cmp-results")).toBeFocused();
    await expect(page.locator("#cmp-results thead").first()).toBeInViewport({ ratio: 1 });
    await page.locator("[data-remove]").first().click();
    await expect(search).toBeFocused();
    await expect(choices.first()).toBeInViewport({ ratio: 1 });
    await page.locator("#cmp-clear").click();
    await expect(choices.first()).toBeInViewport({ ratio: 1 });

    await page.locator("#cmp-kind").selectOption("approvals");
    await choices.first().click();
    const label = lang ? "Programme, collège ou code" : "Program, college or code";
    await expect(search).toHaveAccessibleName(label);
    await expect(page.getByText(label, { exact: true })).toBeInViewport({ ratio: 1 });
    await expect(choices.first()).toBeInViewport({ ratio: 1 });
  });

  test("approval IDs distinguish programs without institutional outcomes " + (lang || "en"), async ({ page }) => {
    await page.goto(lang + route + "?approvals=" + approvalIds.join(","));
    await selected(page, approvalIds);
    await expect(page.locator("#cmp-kind")).toHaveValue("approvals");
    const results = page.locator("#cmp-results");
    for (const p of programs) {
      for (const code of [p.aps, p.mtcu, p.cip]) await expect(results).toContainText(code);
    }
    await expect(page.locator("[data-outcomes]")).toBeHidden();
    await page.setViewportSize({ width: 375, height: 900 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    await page.locator('[data-remove="' + approvalIds[1] + '"]').click();
    await selected(page, [approvalIds[0], approvalIds[2]]);
    await expect(results).not.toContainText(programs[1].aps);
  });
}

test("choose three in order, copy only public IDs and keep school choices isolated", async ({ page }) => {
  await page.goto("/");
  const school = JSON.stringify([{ id: "000078" }]);
  await page.evaluate(value => localStorage.setItem("osf-shortlist", value), school);
  await page.goto(route + "?budget=4523&notes=private&lat=43.64");
  await page.evaluate(() => {
    Object.defineProperty(navigator, "clipboard", { value: {
      writeText: async text => { window.shared = text; },
    } });
    window.print = () => { window.printed = true; };
  });
  const search = page.locator("#cmp-search");
  for (const id of collegeIds) {
    await search.fill(id.split("-")[0]);
    await page.locator('[data-add="' + id + '"]').press("Enter");
  }
  await selected(page, collegeIds);
  if (await search.isEnabled()) {
    await search.fill("Sheridan");
    const fourth = page.locator('[data-add="sheridan-college"]');
    if (await fourth.isVisible() && await fourth.isEnabled()) await fourth.click();
  }
  await selected(page, collegeIds);
  await page.locator("#cmp-share").click();
  await expect.poll(() => page.evaluate(() => window.shared)).toBeTruthy();
  const shared = new URL(await page.evaluate(() => window.shared));
  expect(shared.pathname).toBe(route);
  expect([...shared.searchParams]).toEqual([["institutions", collegeIds.join(",")]]);
  expect(shared.hash).toBe("");
  await page.locator("#cmp-print").click();
  expect(await page.evaluate(() => window.printed)).toBe(true);
  await page.emulateMedia({ media: "print" });
  await expect(page.locator("#cmp-results table").first()).toBeVisible();
  await expect(search).toBeHidden();
  await page.emulateMedia({ media: "screen" });
  await page.locator("#cmp-clear").click();
  await selected(page, []);
  expect(await page.evaluate(() => localStorage.getItem("osf-shortlist"))).toBe(school);
});

test("school profiles, branch search, saved choices and language switching", async ({ page }) => {
  const requests = [];
  page.on("request", r => { if (r.url().includes("college-programs-index")) requests.push(r.url()); });
  await page.goto("/college/niagara-college/");
  await page.locator("[data-ps-save]").first().click();
  await page.locator('a[href*="/postsecondary/compare/?institutions="]').click();
  await selected(page, [collegeIds[0]]);
  await page.locator("#cmp-clear").click();
  await page.locator("#cmp-saved").check();
  await expect(page.locator("[data-add]")).toHaveCount(1);
  await page.locator("#cmp-search").fill("niagara-on-the-lake");
  await page.locator('[data-add="niagara-college"]').click();
  await page.locator("#cmp-saved").uncheck();
  await page.locator("#cmp-search").fill("Perth");
  await page.locator('[data-add="algonquin-college"]').click();
  await expect(page.locator("#cmp-results")).toContainText("Pembroke");
  await expect(page.locator("#cmp-results")).not.toContainText("Mississauga");
  await page.locator('.lang-toggle-header a[lang="fr"]').click();
  await selected(page, collegeIds.slice(0, 2));
  await expect(page.locator("[data-outcomes]")).toContainText("Ensemble des collèges");
  expect(requests).toHaveLength(0);
});

test("bad IDs and incompatible survey results never produce spurious values", async ({ page }) => {
  await page.goto(route + "?institutions=niagara-college,unknown,niagara-college,lambton-college");
  await selected(page, ["niagara-college", "lambton-college"]);
  await expect(page.locator("#cmp-status")).toContainText("left out");
  await expect(page.locator("[data-outcomes]")).toContainText("Unavailable");
  await page.goto(route + "?institutions=nosm-university,carleton-university");
  await expect(page.locator("#cmp-results")).toContainText("omitted");
  await expect(page.locator("[data-outcomes]")).toHaveCount(0);
  await page.goto(route + "?institutions=niagara-college&approvals=approval-003514");
  await expect(page.locator("#cmp-status")).toContainText("Use one list");
  await selected(page, []);
  await page.goto(route + "?institutions=" + [...collegeIds, "sheridan-college"].join(","));
  await selected(page, collegeIds);
});

test("storage blocked, missing program index, retry and manual copy", async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, "localStorage", { get: () => { throw Error("blocked"); } });
    Object.defineProperty(navigator, "clipboard", { value: undefined });
  });
  await page.route("**/data/college-programs-index.json*", r => r.abort(), { times: 1 });
  await page.goto(route + "?approvals=" + approvalIds.join(",") + "&notes=test#private");
  await expect(page.locator("#cmp-storage")).toBeVisible();
  await page.locator("#cmp-retry").click();
  await selected(page, approvalIds);
  await page.locator("#cmp-share").click();
  await expect(page.locator("#cmp-copy input")).toHaveValue(new URL(route + "?approvals=" + approvalIds.join(","), page.url()).href);
  await page.locator("#cmp-kind").selectOption("institutions");
  await selected(page, []);
  await page.locator("#cmp-kind").selectOption("approvals");
  await selected(page, approvalIds);
});

test("no-script comparison fallback", async ({ browser }) => {
  const page = await browser.newPage({ javaScriptEnabled: false });
  await page.goto(route);
  await expect(page.locator("#cmp-app")).toBeHidden();
  await expect(page.locator('main a[href="/colleges-universities/"]')).toBeVisible();
  await expect(page.locator('main a[href="/colleges-universities/programs/"]')).toBeVisible();
  await page.close();
});

test("an incompatible source omits only the affected row and preserves an explicit zero", async ({ page }) => {
  await page.route("**/postsecondary/compare/**", async route => {
    if (!route.request().isNavigationRequest()) return route.continue();
    const response = await route.fetch();
    const body = (await response.text()).replace(/(<template id="cmp-data">)(.*?)(<\/template>)/s, (_, start, json, end) => {
      const data = JSON.parse(json);
      const metrics = data.schools.find(s => s.id === "niagara-college").outcomes;
      metrics.graduation.source = "other-series";
      metrics.employment.value = 0;
      return start + JSON.stringify(data) + end;
    });
    await route.fulfill({ response, body });
  });
  await page.goto(route + "?institutions=" + collegeIds.join(","));
  await expect(page.locator("[data-outcomes] tbody tr")).toHaveCount(3);
  await expect(page.locator('[data-outcomes] a[href$="#kpi-graduation"]')).toHaveCount(0);
  await expect(page.locator('[data-outcomes] a[href*="niagara-college/#kpi-employment"]')).toHaveText("0%");
});

test("approval mode uses saved IDs, ignores stored labels and distinguishes the same title", async ({ page }) => {
  await page.goto("/");
  await page.evaluate(ids => localStorage.setItem("osf-ps-saved-v1", JSON.stringify({
    version: 1, items: ids.map(id => ({ key: "approval:" + id, label: "obsolete" })),
  })), approvalIds);
  await page.goto(route + "?approvals=");
  await page.locator("#cmp-saved").check();
  await expect(page.locator("[data-add]")).toHaveCount(3);
  await expect(page.locator("#cmp-matches")).not.toContainText("obsolete");
  await page.locator("#cmp-search").fill(programs[0].aps);
  await page.locator(`[data-add="${approvalIds[0]}"]`).click();
  await page.locator(`[data-add="${approvalIds[2]}"]`).click();
  await selected(page, [approvalIds[0], approvalIds[2]]);
  await expect(page.locator("#cmp-approval-note")).toContainText("Approval does not confirm delivery");
});

for (const lang of ["", "/fr"]) {
  test("the school compare tray stays off postsecondary pages and comes back on a school page " + (lang || "en"), async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto(lang + "/school/456110/");
    await page.evaluate(() => localStorage.setItem("osf-compare", JSON.stringify([{ id: "456110", name: "Prince Philip Public School" }])));
    const tray = page.locator("[data-compare-tray]");
    for (const path of [route, "/college/niagara-college/", "/university/york-university/", "/colleges-universities/programs/" + approvalIds[0] + "/", "/colleges-universities/", "/colleges-universities/programs/", "/postsecondary/"]) {
      await page.goto(lang + path);
      await expect(page.locator("[data-compare-count]").first()).toHaveText("1"); // app.js has run and the school is still saved
      await expect(tray).toBeHidden();
      await expect(page.locator("body")).not.toHaveClass(/has-tray/);
      // no fixed element lies over a button, wherever the page is scrolled to bring that button to the bottom edge
      const covered = await page.evaluate(() => {
        const fixed = [...document.querySelectorAll("body *")].filter((el) => getComputedStyle(el).position === "fixed" && el.checkVisibility({ visibilityProperty: true }));
        return [...document.querySelectorAll("main button, main .btn")].filter((b) => b.checkVisibility({ visibilityProperty: true })).filter((b) => {
          b.scrollIntoView({ block: "end", behavior: "instant" });
          const r = b.getBoundingClientRect();
          return fixed.some((el) => {
            const q = el.getBoundingClientRect();
            return !el.contains(b) && q.left < r.right && q.right > r.left && q.top < r.bottom && q.bottom > r.top;
          });
        }).map((b) => b.outerHTML.slice(0, 120));
      });
      expect(covered, path).toEqual([]);
    }
    await page.goto(lang + "/school/456110/");
    await expect(tray).toBeVisible();
    await expect(page.locator("body")).toHaveClass(/has-tray/);
  });
}

test("every postsecondary page has a page kind the tray rule knows", async ({ request }) => {
  const xml = await (await request.get("/sitemaps/program-browse-en.xml")).text();
  const paths = [...xml.matchAll(/<loc>https?:\/\/[^/]+(\/[^<]*)<\/loc>/g)].map((m) => m[1]);
  // one page per route family (/postsecondary/<family>/<page>): the hundreds of field pages share one template
  const families = [...new Map(paths.map((p) => [p.split("/").slice(0, 3).join("/") + (p.split("/").length > 4), p])).values()];
  expect(families.length).toBeGreaterThan(15);
  for (const path of [...families, "/postsecondary/shortlist/", "/colleges-universities/", "/colleges-universities/programs/"]) {
    expect(await (await request.get(path)).text(), path).toMatch(/<body class="page-(ps-|post-secondary)/);
  }
});
