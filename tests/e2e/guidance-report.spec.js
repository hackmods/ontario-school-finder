const { test, expect } = require("@playwright/test");
const { readFile } = require("node:fs/promises");
const programs = require("../../site/data/college-programs.json");
const nursing = programs.colleges["niagara-college"].find((x) => x.aps === "01123");
const hub = "/postsecondary/";
const choices = [
  "/college/niagara-college/",
  "/colleges-universities/programs/" + nursing.approval_id + "/",
  hub + "fields/2021/14/",
  hub + "universities/fields/14/",
];

test("a bilingual report prints only selected items and exports shared dates once", async ({ page }) => {
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  for (const path of choices) {
    await page.goto(path);
    const save = page.locator(".ps-save [data-ps-save]");
    await save.click();
    await expect(save).toHaveAttribute("aria-pressed", "true");
  }
  await page.goto("/fr" + hub + "shortlist/");
  const rows = page.locator("[data-choice]");
  await expect(rows).toHaveCount(4);
  await expect(rows.nth(1)).toContainText("dépenses totales");
  await expect(rows.nth(2)).toContainText("Domaine collégial");
  await expect(rows.nth(3)).toContainText("Domaine universitaire");
  await expect(page.locator("[data-choice-sector]")).toHaveCount(4);
  for (const width of [375, 768, 1280, 1920, 2560]) {
    await page.setViewportSize({ width, height: 830 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1);
  }
  await page.setViewportSize({ width: 1280, height: 850 });
  await rows.nth(3).getByRole("checkbox").uncheck();
  if (await page.locator('[data-intake] option[value="2027-09"]').count()) {
    await page.locator("[data-intake]").selectOption("2027-09");
    const dates = rows.first().locator("time");
    await expect(dates.first()).toBeVisible();
    await expect(rows.nth(1).locator("time")).toHaveCount(await dates.count());
    await expect(rows.nth(2).locator('a[href*="niagaracollege"]')).toHaveCount(0);
    await expect(rows.first().locator(".plan-details")).toContainText("vérifié");
    const [file] = await Promise.all([page.waitForEvent("download"), page.locator("[data-ics]").click()]);
    const raw = await readFile(await file.path(), "utf8");
    expect(raw.split("\r\n").every((line) => Buffer.byteLength(line) <= 75)).toBeTruthy();
    expect(raw.match(/BEGIN:VEVENT/g)).toHaveLength(await dates.count());
    expect(raw).not.toContain("ouac.on.ca");
    expect(raw).toContain("URL:https://");
    expect(raw).not.toContain("�");
  }
  await page.emulateMedia({ media: "print" });
  await expect(page.locator("[data-choice]:visible")).toHaveCount(3);
  await expect(page.locator(".plan-check").first()).toBeHidden();
  await expect(page.locator("[data-generated]")).toBeVisible();
  await expect(page.locator("[data-choice] .plan-reminder:visible")).toHaveCount(0);
  const shared = page.locator("[data-report-dates] .plan-reminder:visible");
  if (await shared.count()) {
    const unique = new Set(await shared.evaluateAll((rows) => rows.map((r) =>
      r.querySelector("time").dateTime + r.querySelector("a").href + r.querySelector("a").textContent)));
    expect(unique.size).toBe(await shared.count());
    await expect(shared.first()).toContainText("Niagara");
    await expect(shared.first()).toContainText("Pour ");
  }
  await expect(page.locator("[data-dates-reset]")).toBeHidden();
  expect((await page.pdf({ format: "Letter" })).length).toBeGreaterThan(3000);
  await page.emulateMedia({ media: "screen" });
  await expect(page.locator("[data-choice]:visible")).toHaveCount(4);
  expect(errors).toEqual([]);
});

test("calendar retires all rows on a stale build and retains official services", async ({ page }) => {
  await page.clock.setFixedTime(new Date("2099-09-01T15:00:00Z"));
  await page.goto(hub + "dates/?institution=niagara-college");
  await expect(page.locator("[data-institution]")).toHaveValue("niagara-college");
  await expect(page.locator("[data-event]")).toHaveCount(0);
  await expect(page.locator("[data-ics]")).toBeHidden();
  await expect(page.locator("#dates-empty")).toBeVisible();
  await expect(page.locator("[data-dates-admissions]")).toHaveAttribute("href", /niagaracollege/);
});

test("retired and unrecognized items never acquire active dates", async ({ page }) => {
  await page.goto(hub);
  await page.evaluate(() => localStorage.setItem("osf-ps-saved-v1", JSON.stringify({
    version: 1, items: [{ key: "approval:retired", label: "Former" }, { key: "field:missing", label: "Old" }],
  })));
  await page.route("**/data/ps-saved.json*", (route) => route.fulfill({ json: {
    "approval:retired": { retired: true, path: "/retired/", sector: "college", institution: "niagara-college", en: "Former" },
  } }));
  await page.goto(hub + "shortlist/");
  await expect(page.locator("[data-ps-list]")).toContainText("Retired listing");
  await expect(page.locator("[data-ps-list]")).toContainText("Listing unavailable");
  await expect(page.locator(".plan-details time")).toHaveCount(0);
  await expect(page.locator("[data-ics]")).toBeHidden();
});

test("planning pages remain readable in English and French at the supported widths", async ({ page }) => {
  for (const prefix of ["", "/fr"]) {
    for (const path of ["/college/niagara-college/", hub + "universities/fields/14/"]) {
      await page.goto(prefix + path);
      const save = page.locator(".ps-save [data-ps-save]");
      await expect(save).toBeVisible();
      if (await save.getAttribute("aria-pressed") !== "true") await save.click();
    }
    for (const route of ["dates", "shortlist"]) {
      await page.goto(prefix + hub + route + "/");
      if (route === "shortlist") await expect(page.locator("[data-choice-sector]")).toHaveCount(2);
      await page.evaluate(() => document.fonts.ready);
      for (const width of [375, 768, 1280, 1920, 2560]) {
        await page.setViewportSize({ width, height: 960 });
        expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1);
        if (width >= 700) {
          const rows = page.locator(route === "dates" ? ".plan-event" : ".plan-reminder:visible");
          const offsets = await rows.evaluateAll((items) => items.map((row) => {
            const top = (el) => {
              const range = document.createRange();
              range.selectNodeContents(el);
              return range.getClientRects()[0].top;
            };
            return Math.abs(top(row.querySelector("time")) - top(row.querySelector("h3, a")));
          }));
          expect(Math.max(0, ...offsets)).toBeLessThanOrEqual(1);
        }
        if (width === (prefix ? 375 : 1280)) {
          await page.screenshot({ path: "evidence/planning-" + route + "-" + width + ".png" });
        }
      }
    }
  }
});
