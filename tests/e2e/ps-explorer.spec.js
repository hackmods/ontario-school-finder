const { test, expect } = require("@playwright/test");
const data = require("../../site/data/college-programs.json");

const hub = "/postsecondary/";
const search = "/colleges-universities/programs/";
const saved = hub + "shortlist/";
const niagara = "/college/niagara-college/";
const nursing = data.colleges["niagara-college"].filter((p) => ["01123", "01197"].includes(p.aps));
const detail = (row) => search + row.approval_id + "/";
const storage = "osf-ps-saved-v1";

for (const lang of ["", "/fr"]) {
  test("Browse both Nursing approvals without scripts " + (lang || "EN"), async ({ browser }) => {
    // reduced motion: with scripts off, a click made while the page is still gliding to a section never finishes
    const context = await browser.newContext({ javaScriptEnabled: false, reducedMotion: "reduce" });
    const page = await context.newPage();
    await page.goto(lang + "/");
    await page.locator("main .ps-home").click();
    await expect(page).toHaveURL(new RegExp(lang + hub + "$"));
    await page.locator('.ps-menu a[href$="#colleges"]').click();
    await page.locator('#colleges a[href="' + lang + niagara + '"]').click();
    expect(nursing).toHaveLength(2);
    expect(new Set(nursing.map(detail)).size).toBe(2);
    for (const p of nursing) {
      const link = page.locator('#programs a[href="' + lang + detail(p) + '"]');
      const group = link.locator("xpath=ancestor::details");
      if (!(await link.isVisible())) await group.locator("summary").click();
      await link.click();
      await expect(page.locator("h1")).toHaveText(p.aps_title);
      for (const code of [p.aps, p.mtcu, p.cip]) await expect(page.locator(".ps-record")).toContainText(code);
      await expect(page.locator(".ps-split h2")).toHaveText(lang ? "Approuvé par le ministère" : "Approved by the Ministry");
      await expect(page.locator(".ps-split")).toContainText(lang ? "Demandez au collège s’il accepte des étudiants cette année." : "Ask the college whether it’s taking students this year.");
      await expect(page.locator('.ps-split a[href$="#costs"]')).toHaveAttribute("href", lang + niagara + "#costs");
      await expect(page.locator(".ps-save [data-ps-save]")).toBeHidden();
      await page.goBack();
    }
    await context.close();
  });

  test("Responsive postsecondary routes " + (lang || "EN"), async ({ page }) => {
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    for (const url of [hub, search, hub + "credentials/", hub + "fields/", hub + "fields/2021/51/", detail(nursing[0]), saved, hub + "coverage/"]) {
      await page.goto(lang + url);
      if (url === search) await expect(page.locator("[data-pg-results] a").first()).toBeVisible();
      for (const width of [375, 768, 1280, 1920, 2560]) {
        await page.setViewportSize({ width, height: 900 });
        expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), url + " at " + width).toBe(true);
      }
    }
    expect(errors).toEqual([]);
  });
}

test("Exact codes, combined filters and navigation retain the selected approval", async ({ page }) => {
  await page.goto(search);
  await page.selectOption("#pg-college", "niagara-college");
  await page.selectOption("#pg-field", "51");
  const hits = page.locator("[data-pg-results] a");
  for (const p of nursing) {
    for (const query of [p.aps, p.mtcu]) {
      await page.fill("#pg-q", query);
      // Ministry codes can cover several approvals (41407 also identifies Nursing Assistant).
      const matches = data.colleges["niagara-college"].filter((r) =>
        !r.non_credit && r.cip.startsWith("51") && [r.aps, r.mtcu].includes(query));
      await expect(hits).toHaveCount(matches.length);
      expect(await hits.evaluateAll((links) => links.map((link) => link.getAttribute("href")).sort()))
        .toEqual(matches.map(detail).sort());
    }
  }
  await page.fill("#pg-q", "51.3901");
  await expect(hits).toHaveCount(2);
  await page.selectOption("#pg-cred", { label: "Diploma" });
  await expect(hits).toHaveCount(1);
  await hits.click();
  await page.goBack();
  await expect(page.locator("#pg-q")).toHaveValue("51.3901");
  await expect(hits).toHaveCount(1);
  await page.locator(".lang-toggle-header a[lang=fr]").click();
  await expect(page.locator("#pg-field")).toHaveValue("51");
  await expect(hits).toHaveAttribute("href", "/fr" + detail(nursing.find((p) => p.aps === "01197")));
});

test("Local choices are isolated, printable, and survive language changes", async ({ page }) => {
  await page.goto("/");
  await page.evaluate(() => localStorage.setItem("osf-shortlist", JSON.stringify([{ id: "000078" }])));
  const requests = [];
  page.on("request", (r) => { if (r.url().includes("ps-saved.json")) requests.push(r.url()); });
  for (const url of [niagara, ...nursing.map(detail)]) {
    await page.goto(url);
    const button = page.locator("[data-ps-save]");
    await button.press("Enter");
    await expect(button).toHaveAttribute("aria-pressed", "true");
  }
  expect(requests).toHaveLength(0);
  await page.goto("/fr" + saved);
  await expect(page.locator("[data-ps-list] li")).toHaveCount(3);
  await expect(page.locator('[data-ps-list] a[href^="/fr/"]')).toHaveCount(3);
  expect(requests[0]).toMatch(/ps-saved\.json\?v=/);
  await page.evaluate(() => { window.print = () => document.documentElement.dataset.printed = "yes"; });
  await page.locator("[data-ps-print]").click();
  await expect(page.locator("html")).toHaveAttribute("data-printed", "yes");
  await page.emulateMedia({ media: "print" });
  await expect(page.locator("[data-ps-remove]").first()).toBeHidden();
  await page.emulateMedia({ media: "screen" });
  await page.locator("[data-ps-remove]").first().click();
  await expect(page.locator("[data-ps-list] li")).toHaveCount(2);
  await page.locator("[data-ps-clear]").click();
  await expect(page.locator("[data-ps-list] li")).toHaveCount(0);
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("osf-shortlist")))).toEqual([{ id: "000078" }]);
});

test("Stale entries remain removable and denied storage is announced", async ({ page }) => {
  await page.goto(hub);
  await page.evaluate((key) => localStorage.setItem(key, JSON.stringify({ version: 1, items: [{ key: "approval:expired", label: "Old approval" }] })), storage);
  await page.goto(saved);
  await expect(page.locator("[data-ps-list]")).toContainText("Listing unavailable");
  await page.locator("[data-ps-remove]").click();
  await page.addInitScript(() => Object.defineProperty(window, "localStorage", { get() { throw new Error("blocked"); } }));
  await page.goto(detail(nursing[0]));
  await expect(page.locator("[data-ps-message]")).toContainText("unavailable");
  await page.locator("[data-ps-save]").click();
  await expect(page.locator("[data-ps-save]")).toHaveAttribute("aria-pressed", "false");
});

test("Open campuses and verified institution facts drive discovery", async ({ page, request }) => {
  await page.goto("/university/university-of-ottawa/");
  await expect(page.locator("#overview")).toContainText("English and French");
  await page.goto("/college/algonquin-college/");
  await expect(page.locator("#campus-history")).toContainText("CDI - North York");
  const pins = await (await request.get("/data/geo/post-secondary.geojson")).json();
  expect(pins.features.some(({ properties: p }) => p.i === "algonquin-college" && p.c.includes("CDI"))).toBe(false);
  const inst = await (await request.get("/data/post-secondary-index.json")).json();
  expect(inst.find((i) => i.id === "algonquin-college").p).not.toContain("North York");
});

test("A missing Ministry code stays discoverable, including from the hub", async ({ page }) => {
  const [college, rows] = Object.entries(data.colleges).find(([, programs]) =>
    programs.some((p) => !p.non_credit && !p.mtcu)) || [];
  test.skip(!college, "Every credit approval in this snapshot has a Ministry code.");
  const entry = rows.find((p) => !p.non_credit && !p.mtcu);
  await page.goto(hub);
  await page.locator("#hub-q").fill(entry.aps);
  await page.locator("#hub-q").press("Enter");
  await expect(page.locator("#pg-q")).toHaveValue(entry.aps);
  await page.selectOption("#pg-college", college);
  await page.locator(`[data-pg-results] a[href="${detail(entry)}"]`).click();
  await expect(page.locator(".ps-record")).toContainText("Not published");
});

test("Network failures leave static browse links and saved labels usable", async ({ page }) => {
  await page.route("**/college-programs-index.json*", (route) => route.abort());
  await page.goto(search);
  await expect(page.locator("[data-pg-count]")).toContainText("didn’t load");
  await page.locator('main a[href="/postsecondary/fields/"]').click();
  await expect(page.locator("main .pg-results a").first()).toBeVisible();
  await page.goto(detail(nursing[0]));
  await page.locator("[data-ps-save]").click();
  await page.route("**/ps-saved.json*", (route) => route.abort());
  await page.goto(saved);
  await expect(page.locator("[data-ps-message]")).toContainText("could not be loaded");
  await expect(page.locator("[data-ps-list]")).toContainText("Practical Nursing");
  await page.locator("[data-ps-remove]").click();
  await expect(page.locator("[data-ps-list] li")).toHaveCount(0);
});

test("The school journey loads no program indexes, even with both school lists populated", async ({ page }) => {
  const requests = [];
  page.on("request", (r) => {
    if (/\/(?:ps-saved|college-programs-index)\.json/.test(r.url())) requests.push(r.url());
  });
  await page.addInitScript(() => {
    for (const key of ["osf-shortlist", "osf-compare"]) {
      localStorage.setItem(key, JSON.stringify([{ id: "456110", name: "Prince Philip Public School" }]));
    }
  });
  for (const prefix of ["", "/fr"]) {
    await page.goto(prefix + "/school/456110/");
    await expect(page.locator(".nav [data-shortlist-link]")).toBeVisible();
    await page.evaluate(() => document.fonts.ready);
    for (const width of [821, 1024, 1060, 1100, 1159, 1160, 1200, 1280, 1440]) {
      await page.setViewportSize({ width, height: 900 });
      const fits = await page.locator(".site-header .wrap").first().evaluate((el) =>
        Array.from(el.children).every((c) => c.getBoundingClientRect().right <= innerWidth + 1));
      expect(fits, prefix + " header at " + width).toBe(true);
    }
  }
  expect(requests).toEqual([]);
});

test("Bilingual postsecondary screenshots", async ({ page }) => {
  for (const [url, file, width] of [[hub, "hub", 1280], ["/fr" + detail(nursing[1]), "approval-fr", 390]]) {
    await page.setViewportSize({ width, height: 850 });
    await page.goto(url);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: `evidence/ps-${file}-${width}.png`, fullPage: true });
  }
});
