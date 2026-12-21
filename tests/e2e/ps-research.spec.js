const { test, expect } = require("@playwright/test");
const data = require("../../site/data/post-secondary.json");
const approvals = require("../../site/data/college-programs.json");
const ROOT = "/postsecondary/research/";

for (const lang of ["", "/fr"]) {
  test("research coverage and complete sector aggregation " + (lang || "en"), async ({ page }) => {
    await page.goto(lang + ROOT);
    const insts = data.institutions.filter(i => i.type === "college");
    const expected = insts.reduce((sum, inst) => sum + inst.latest.total.n, 0);
    const total = page.locator('[data-research-measure="ministry-total"]').first();
    await expect(total.locator('tr[data-period="2024-25"]')).toHaveAttribute("data-value", String(expected));
    await expect(page.locator('.research-institution-grid a')).toHaveCount(data.institutions.length);
    await page.locator("#research-sector").selectOption("college");
    expect(await page.locator(".research-measure:visible").evaluateAll(cards =>
      cards.every(card => card.dataset.sector === "college"))).toBeTruthy();
    await page.locator("#research-sector").selectOption("");
    await page.locator("#research-q").fill("noSuchMeasure");
    await expect(page.locator(".research-measure:visible")).toHaveCount(0);
    await page.locator("#research-reset").click();
    await expect(page.locator("#research-q")).toBeFocused();
    await expect(page.locator("#research-q")).toHaveValue("");
    await expect(page.locator(".research-measure:visible")).toHaveCount(await page.locator(".research-measure").count());
    for (const width of [375, 768, 1280, 1920, 2560]) {
      await page.setViewportSize({ width, height: 850 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
      expect(await page.locator(".research-measure").evaluateAll(cards =>
        cards.every(card => card.scrollWidth <= card.clientWidth + 1))).toBeTruthy();
    }
    await page.locator(".research-institution-picker summary").click();
    await page.locator('a[href="' + lang + ROOT + 'institutions/niagara-college/"]').click();
    const first = data.institutions.find(i => i.id === "niagara-college");
    const enrol = page.locator('[data-research-measure="ministry-total"]');
    await expect(enrol.locator('tr[data-period="2024-25"]')).toHaveAttribute("data-value", String(first.latest.total.n));
    const csv = await enrol.locator('a[download]').getAttribute("href");
    expect(csv).toMatch(/^\/data\/downloads\/postsecondary-research\//);
    const csvResponse = await page.request.get(csv);
    expect(csvResponse.ok()).toBe(true);
    const text = await csvResponse.text();
    expect(text).toContain("ontario_reference");
    expect(text).toContain("college-enrol-2024-25");
    expect(text).toContain(String(first.latest.total.n));
    expect(text).toContain(String(expected));
    const credit = page.locator('[data-research-measure="osap-rate"] .credit-line');
    await expect(credit).toContainText(lang ? "Imprimeur du Roi" : "King’s Printer");
    const osap = page.locator('[data-research-measure="osap-rate"] a[download]');
    const osapCsv = await (await page.request.get(await osap.getAttribute("href"))).text();
    expect(osapCsv).toContain("osap-default-2021-colleges");
    expect(osapCsv).not.toContain("osap-default-2023-colleges");
  });

  test("landscape and cybersecurity reconcile to current credit approvals " + (lang || "en"), async ({ page }) => {
    const records = Object.values(approvals.colleges).flat().filter(r => !r.non_credit);
    await page.goto(lang + ROOT + "landscape/");
    const counts = page.locator('[data-research-measure="approval-credential"] tbody tr');
    expect(await counts.evaluateAll(rows => rows.reduce((sum, row) => sum + Number(row.dataset.value), 0))).toBe(records.length);
    await expect(page.locator('[data-research-measure="main-campus-city"]')).toHaveCount(2);
    expect(await page.locator('[data-research-measure="main-campus-city"] tbody tr').evaluateAll(rows =>
      rows.reduce((sum,row) => sum+Number(row.dataset.value),0))).toBe(data.institutions.length);
    expect(await page.locator('[data-research-measure="main-campus-region"] tbody tr').evaluateAll(rows =>
      rows.reduce((sum,row) => sum+Number(row.dataset.value),0))).toBe(data.institutions.length);
    await page.goto(lang + ROOT + "cybersecurity/");
    await expect(page.locator(".research-table tbody tr")).toHaveCount(records.filter(r => r.cip === "11.1003").length);
    await page.goto(lang + ROOT + "earnings/");
    const income = require("../../site/data/earnings.json").tables.two.cells["3"]["11"];
    const field = page.locator('[data-research-measure="income-field-2-3"] tr[data-dimension="11"]');
    await expect(field).toHaveAttribute("data-value", String(income.median));
    const download = page.locator('[data-research-measure="income-field-2-3"] a[download]');
    const csv = await (await page.request.get(await download.getAttribute("href"))).text();
    expect(csv).toContain("sample_count");
    expect(csv).toContain(String(income.median));
    await page.goto(lang + ROOT + "dictionary/");
    await expect(page.locator("dt").first()).toContainText("schema_version");
  });
}

test("research remains available without scripts, with downloadable source data", async ({ browser }) => {
  const page = await browser.newPage({ javaScriptEnabled: false, acceptDownloads: true });
  await page.goto(ROOT);
  await expect(page.locator("[data-research-controls]")).toBeHidden();
  const anchor = page.locator('[data-research-measure="ministry-total"] a[download]').first();
  const [download] = await Promise.all([page.waitForEvent("download"), anchor.click()]);
  expect(download.suggestedFilename()).toBe("ministry-total-college.csv");
  await page.close();
});

test("research numbers stay on one line and align under their headings", async ({ page }) => {
  for (const path of ["institutions/niagara-college/", "earnings/"]) {
    await page.goto("/fr" + ROOT + path);
    await page.evaluate(() => document.fonts.ready);
    for (const width of [320, 768, 841, 1280, 1920]) {
      await page.setViewportSize({ width, height: 850 });
      const problems = await page.locator(".research-measure").evaluateAll(cards => {
        const issues = [];
        for (const card of cards) {
          const table = card.querySelector("table");
          const columns = table.tHead.rows[0].cells;
          if (table.scrollWidth > table.parentElement.clientWidth + 1 ||
              card.scrollWidth > card.clientWidth + 1) issues.push("overflow " + card.id);
          if (getComputedStyle(table.tHead).display === "none") continue;
          for (const cell of table.querySelectorAll("tbody td.n, tbody td:nth-child(2)")) {
            if (cell.querySelector(".cell-note")) continue;
            const range = document.createRange();
            range.selectNodeContents(cell);
            const lines = range.getClientRects();
            if (lines.length !== 1) issues.push("wrapped " + cell.textContent.trim());
            if (cell.matches(".n")) {
              const heading = columns[cell.cellIndex];
              const edge = heading.getBoundingClientRect().right - parseFloat(getComputedStyle(heading).paddingRight);
              if (getComputedStyle(heading).textAlign !== "right" ||
                  Math.abs(range.getBoundingClientRect().right - edge) > 1) issues.push("alignment " + card.id);
            }
          }
        }
        return issues.slice(0, 4);
      });
      expect(problems, path + " at " + width).toEqual([]);
    }
  }
});

for (const prefix of ["", "/fr"]) {
  test("profile, guide and download routes " + (prefix || "en"), async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 740 });
    const root = prefix + "/postsecondary/";
    const link = path => page.locator('main a[href="' + root + path + '"]').first();
    for (const [sector, id] of [["college", "niagara-college"], ["university", "university-of-waterloo"]]) {
      const profile = prefix + "/" + sector + "/" + id + "/";
      await page.goto(profile);
      await page.locator("[data-fold]", { has: page.locator('a[href="' + root + "research/institutions/" + id + '/"]') }).locator("h2 button").click(); // folded on phones
      await link("research/institutions/" + id + "/").click();
      await expect(page.locator(".research-measure").first()).toBeVisible();
      await page.locator('main a[href="' + profile + '"]').first().click();
      await expect(page).toHaveURL(profile);
    }
    await page.goto(prefix + "/guides/after-high-school/");
    for (const path of ["careers/", "research/earnings/", "trades/#trade-history", "labour/", "partner-pathways/#transfers"]) {
      await expect(link(path)).toBeVisible();
    }
    await link("trades/#trade-history").click();
    await expect(page.locator("#trade-history")).toBeVisible();
    await page.goto(root + "intakes/");
    await link("partner-pathways/#programs").click();
    await expect(page.locator("#programs")).toBeVisible();
    await page.goto(prefix + "/data/");
    await expect(page.locator("#non-commercial")).toContainText(prefix ? "pages de recherche" : "research pages");
    await link("research/dictionary/").click();
    await expect(page.locator(".research-dictionary")).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  });
}
