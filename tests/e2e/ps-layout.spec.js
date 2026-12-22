// One postsecondary home, the search first, and phone pages that don't go on for ever (audit 4, step 4).
const { test, expect } = require("@playwright/test");

for (const lang of ["", "/fr"]) {
  test("the postsecondary home has four starting points and every tool once " + (lang || "en"), async ({ page }) => {
    await page.goto(lang + "/postsecondary/");
    await expect(page.locator(".ps-starts h3")).toHaveCount(4);
    await expect(page.locator(".ps-topics h2")).toHaveCount(4);
    const tools = await page.locator(".ps-topics a").evaluateAll((els) => els.map((a) => a.getAttribute("href")));
    expect(new Set(tools).size).toBe(tools.length);
    for (const href of new Set([...tools, ...(await page.locator(".ps-starts a").evaluateAll((els) => els.map((a) => a.getAttribute("href"))))])) {
      expect((await page.request.get(href)).status(), href).toBe(200);
    }
  });
  test("college, university and program pages sit under it " + (lang || "en"), async ({ page }) => {
    for (const path of ["/colleges-universities/", "/colleges-universities/programs/", "/college/niagara-college/", "/university/trent-university/", "/postsecondary/dates/"]) {
      await page.goto(lang + path);
      await expect(page.locator(".crumbs a").nth(1), path).toHaveAttribute("href", lang + "/postsecondary/");
      await expect(page.locator(`.nav a[href="${lang}/postsecondary/"]`).first(), path).toHaveAttribute("aria-current", "true");
    }
  });
}

test("the program search opens on the search box, part-time programs sort by name", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/colleges-universities/programs/");
  await expect(page.locator("[data-pg-results] li").first()).toBeVisible();
  const box = await page.locator("[data-pg-q]").boundingBox();
  expect(box.y + box.height).toBeLessThan(844);
  const names = await page.locator("[data-pg-results] .t").allTextContents();
  expect(names.length).toBeGreaterThan(20);
  expect(names.filter((n) => /\((P-T|T-P)\)/i.test(n))).toEqual([]);
  expect(names[0]).not.toMatch(/Part-time/);
  await page.fill("[data-pg-q]", "part time");
  await expect(page.locator("[data-pg-results] .badge").first()).toHaveText("Part-time");
});

test("the college search filters fill every row they start", async ({ page }) => {
  await page.goto("/colleges-universities/programs/");
  await expect(page.locator(".pg-form .pg-field")).toHaveCount(6);
  for (const width of [375, 700, 1024, 1280, 1920, 2560]) {
    await page.setViewportSize({ width, height: 900 });
    const empty = await page.locator(".pg-form").evaluate((form) => {
      const rows = new Map();
      for (const f of form.querySelectorAll(".pg-field")) { const r = f.getBoundingClientRect(); rows.set(Math.round(r.top), Math.max(rows.get(Math.round(r.top)) || 0, r.right)); }
      return Math.max(...[...rows.values()].map((right) => form.getBoundingClientRect().right - right));
    });
    expect(empty, width + " px").toBeLessThan(2);
  }
});

test("no icon is drawn larger than the text around it needs", async ({ page }) => {
  for (const path of ["/", "/postsecondary/", "/postsecondary/careers/", "/postsecondary/careers/dental-hygienist/", "/postsecondary/other-pathways/", "/postsecondary/other-pathways/indigenous-institutes/", "/college/niagara-college/", "/school/000078/"]) {
    await page.goto(path);
    const big = await page.locator('svg[viewBox="0 0 24 24"]').evaluateAll((all) => all.filter((s) => s.getBoundingClientRect().width > 48).length);
    expect(big, path).toBe(0);
  }
});

test.describe("phones", () => {
  test.use({ viewport: { width: 390, height: 844 } });
  for (const path of ["/postsecondary/research/", "/colleges-universities/", "/postsecondary/supports/", "/postsecondary/international/", "/university/university-of-toronto/", "/college/niagara-college/"]) {
    test(path + " is under 10,000 px", async ({ page }) => {
      await page.goto(path);
      await expect.poll(() => page.evaluate(() => document.documentElement.scrollHeight)).toBeLessThan(10_000);
    });
  }
  test("the dates page starts with ten dates, and a filter or the button reaches the rest", async ({ page }) => {
    await page.goto("/postsecondary/dates/");
    const dates = page.locator("[data-dates-list] [data-event]:visible");
    await expect(dates).toHaveCount(10);
    expect(await page.evaluate(() => document.documentElement.scrollHeight)).toBeLessThan(10_000);
    const all = Number((await page.locator(".limit-more").textContent()).match(/\d+/)[0]);
    await page.locator(".limit-more").click();
    await expect(dates).toHaveCount(all);
  });
  for (const lang of ["", "/fr"]) {
    test("every college and university profile is under 10,000 px " + (lang || "en"), async ({ page }) => {
      test.setTimeout(150_000);
      await page.goto(lang + "/colleges-universities/");
      const paths = await page.locator("main a").evaluateAll((all) => [...new Set(all.map((x) => x.getAttribute("href")).filter((h) => /^(\/fr)?\/(college|university)\/[^/]+\/$/.test(h || "")))]);
      expect(paths.length).toBeGreaterThanOrEqual(47);
      const tall = [];
      for (const path of paths) {
        await page.goto(path);
        await expect(page.locator(".fold-btn").first()).toBeVisible();
        const h = await page.evaluate(() => document.documentElement.scrollHeight);
        if (h >= 10_000) tall.push(path + " " + h);
      }
      expect(tall).toEqual([]);
    });
  }
  test("a long campus table shows the rest when asked", async ({ page }) => {
    await page.goto("/college/conestoga-college/");
    const rows = page.locator("#campuses .ps-campuses").first().locator("tbody tr");
    await expect(rows.nth(5)).toBeHidden();
    const n = await rows.count();
    await page.locator("#campuses .limit-more").first().click();
    await expect(rows.nth(n - 1)).toBeVisible();
  });
  test("a folded section opens from its heading and from a link to it", async ({ page }) => {
    await page.goto("/college/niagara-college/");
    const head = page.locator("#outcomes h2 button");
    await expect(head).toHaveAttribute("aria-expanded", "false");
    await head.click();
    await expect(head).toHaveAttribute("aria-expanded", "true");
    await page.goto("/college/niagara-college/#osap");
    await page.reload();
    await expect(page.locator("#osap h2 button")).toHaveAttribute("aria-expanded", "true");
    await expect(page.locator("#osap .card")).toBeVisible();
  });
  test("a short list shows the rest when asked, and searching uses all of it", async ({ page }) => {
    await page.goto("/postsecondary/supports/");
    const rows = page.locator(".student-row:visible");
    await expect(rows).toHaveCount(12);
    await page.locator(".limit-more").click();
    await expect(rows).toHaveCount(47);
    await page.goto("/postsecondary/supports/");
    await page.fill("#resource-search", "York");
    await expect(page.locator("#york-university")).toBeVisible();
    await page.goto("/postsecondary/supports/#york-university");
    await page.reload();
    await expect(page.locator("#york-university")).toBeVisible();
  });
});

test.describe("without JavaScript", () => {
  test.use({ viewport: { width: 390, height: 844 }, javaScriptEnabled: false });
  test("nothing is folded away", async ({ page }) => {
    await page.goto("/college/niagara-college/");
    await expect(page.locator("#outcomes .card").first()).toBeVisible();
    await page.goto("/postsecondary/supports/");
    await expect(page.locator(".student-row:visible")).toHaveCount(47);
    await page.goto("/postsecondary/research/");
    await expect(page.locator(".research-table").first()).toBeVisible();
  });
});
