const { readFile } = require("node:fs/promises");
const { test, expect } = require("@playwright/test");
const ledger = require("../../site/post-secondary/application-dates.json");

const DATES = "/postsecondary/dates/";
const FIXED_TIME = new Date("2026-12-18T12:00:00Z");
const START = "2026-12-18";
const OUAC_DEADLINE = "ouac-group-a-application-2027-09";
const FIRST_REVIEWED_DEADLINE = "2027-01-15";
const CYCLE = ledger.cycles.find(({ year }) => year === 2027);
const upcoming = (CYCLE?.events ?? []).filter(({ date }) => date >= START);
const officialSources = [
  /^https:\/\/(?:www\.)?ouac\.on\.ca\//,
  /^https:\/\/(?:help\.ocas\.ca|www\.ocas\.ca|www\.ontariocolleges\.ca)\//,
];

const events = (page) => page.locator("[data-event]:visible");
const event = (page, id) => page.locator(`[data-event="${id}"]:visible`);
const field = (page, name) => page.locator(`select[data-${name}]`);

async function expectEvents(page, expected) {
  await expect(events(page)).toHaveCount(expected.length);
  const ids = await events(page).evaluateAll((cards) => cards.map((card) => card.dataset.event));
  expect(ids.sort()).toEqual(expected.map(({ id }) => id).sort());
}

async function expectOfficialLinks(locator) {
  const hrefs = await locator.locator("a:visible").evaluateAll((links) => links.map((link) => link.href));
  for (const source of officialSources) expect(hrefs.some((href) => source.test(href))).toBe(true);
}

test.describe("reviewed 2027 application dates", () => {
  test.beforeEach(async ({ page }) => {
    const todayInToronto = new Intl.DateTimeFormat("sv-SE", { timeZone: "America/Toronto" }).format(new Date());
    test.skip(!CYCLE || todayInToronto > FIRST_REVIEWED_DEADLINE,
      "The generated page retires the fixed 2027 fixtures once the Toronto deadline has passed.");
    await page.clock.setFixedTime(FIXED_TIME);
  });

  test("combines sector, institution, intake and audience while keeping central deadlines", async ({ page }) => {
    await page.goto(DATES);
    await expectEvents(page, upcoming);
    await expect(event(page, "ocas-fall-application-opening-2027-09")).toHaveCount(0);

    await field(page, "sector").selectOption("university");
    await field(page, "institution").selectOption("brock-university");
    await expect(page.locator("[data-central-only]")).toBeVisible();
    await field(page, "institution").selectOption("university-of-waterloo");
    await expect(page.locator("[data-central-only]")).toBeHidden();
    await field(page, "intake").selectOption("2027-09");
    const waterlooAndOuac = upcoming.filter(({ source }) => {
      const { sector, institution } = CYCLE.sources[source];
      return sector === "university" && (!institution || institution === "university-of-waterloo");
    });
    await expectEvents(page, waterlooAndOuac);

    await field(page, "audience").selectOption("group-a");
    await expectEvents(page, waterlooAndOuac.filter(({ group }) => group === "group-a"));
    await field(page, "audience").selectOption("group-b");
    await expectEvents(page, []);
    await expect(page.locator("[data-central-only]")).toBeHidden();
    await expect(page.locator("#dates-empty")).toBeVisible();
    await expectOfficialLinks(page.locator("#dates-empty"));

    await field(page, "institution").selectOption("ocad-university");
    await expectEvents(page, upcoming.filter(({ source, group, intake }) =>
      source === "ocad" && group === "group-b" && intake === "2027-09"));
    await field(page, "intake").selectOption("2028-01");
    await expectEvents(page, upcoming.filter(({ source, group, intake }) =>
      source === "ocad" && group === "group-b" && intake === "2028-01"));

    await field(page, "audience").selectOption("");
    await field(page, "institution").selectOption("");
    await field(page, "sector").selectOption("college");
    await field(page, "institution").selectOption("niagara-college");
    for (const intake of ["2028-01", "2028-05"]) {
      await field(page, "intake").selectOption(intake);
      await expectEvents(page, upcoming.filter((item) => item.intake === intake && item.source === "niagara"));
    }
  });

  test("uses the Toronto date across midnight independently of the browser timezone", async ({ browser, baseURL }) => {
    const page = await browser.newPage({ baseURL, timezoneId: "Asia/Tokyo" });
    try {
      await page.clock.setFixedTime(new Date("2027-01-16T04:59:00Z"));
      await page.goto(DATES);
      await expect(event(page, OUAC_DEADLINE)).toBeVisible();

      await page.clock.setFixedTime(new Date("2027-01-16T05:00:00Z"));
      await page.reload();
      await expect(event(page, OUAC_DEADLINE)).toHaveCount(0);
      await expect(event(page, "ocas-fall-equal-consideration-2027-09")).toBeVisible();
    } finally {
      await page.close();
    }
  });

  test("downloads precisely the filtered all-day events and offers printing", async ({ page }) => {
    await page.addInitScript(() => {
      window.print = () => document.documentElement.setAttribute("data-test-printed", "");
    });
    await page.goto(DATES);
    await field(page, "audience").selectOption("group-a");
    const selected = upcoming.filter(({ group }) => group === "group-a");
    await expectEvents(page, selected);

    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.locator("[data-ics]").click(),
    ]);
    expect(download.suggestedFilename()).toMatch(/\.ics$/i);
    const calendar = (await readFile(await download.path(), "utf8")).replace(/\r?\n[ \t]/g, "");
    expect(calendar).toMatch(/^BEGIN:VCALENDAR\r?$/m);
    expect(calendar.match(/^BEGIN:VEVENT\r?$/gm)).toHaveLength(selected.length);
    const dates = [...calendar.matchAll(/^DTSTART;VALUE=DATE:(\d{8})\r?$/gm)].map((match) => match[1]);
    expect(dates.sort()).toEqual(selected.map(({ date }) => date.replaceAll("-", "")).sort());

    await page.locator("[data-dates-print]").click();
    await expect(page.locator("html")).toHaveAttribute("data-test-printed", "");
  });

  for (const [prefix, lang, month] of [["", "en-CA", /January|Jan\./i], ["/fr", "fr-CA", /janvier|janv\./i]]) {
    test(`localizes reviewed dates and fits 375 px in ${lang}`, async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 812 });
      await page.goto(prefix + DATES);
      await expect(page.locator("html")).toHaveAttribute("lang", lang);
      await page.locator("[data-dates-list] .limit-more").click(); // phones start with ten
      await expectEvents(page, upcoming);
      await expect(event(page, OUAC_DEADLINE)).toContainText(month);
      await expect(event(page, "mcmaster-engineering-supplementary-2027-09").locator(".plan-note"))
        .toContainText(lang === "fr-CA" ? /23:59, heure de l’Est/ : /23:59 Eastern time/);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    });
  }
});

for (const prefix of ["", "/fr"]) {
  test(`institution link describes its actual destination (${prefix || "en"})`, async ({ page }) => {
    const institutions = require("../../site/data/post-secondary.json").institutions;
    await page.goto(prefix + DATES);
    const link = page.locator("[data-dates-admissions]");
    for (const entry of institutions.filter((i) => !i.admissions_url || i.id === "university-of-waterloo")) {
      await field(page, "institution").selectOption(entry.id);
      await expect(link).toHaveAttribute("href", entry.admissions_url || entry.website);
      await expect(link).toContainText(entry.admissions_url ? /Admissions/ : /website|Site Web/);
    }
    await page.locator("[data-dates-reset]").click();
    await expect(link).toBeHidden();
  });

  test.describe(`official dates fallback with scripts disabled (${prefix || "/en"})`, () => {
    test.use({ javaScriptEnabled: false });

    test("keeps OUAC and OCAS links visible in the main content", async ({ page }) => {
      await page.goto(prefix + DATES);
      await expectOfficialLinks(page.locator("main"));
      await expect(events(page)).toHaveCount(0);
    });
  });
}
