// The "On this page" bar on phones (2026-12-15): it stays at the top of the screen on every page that has one,
// the board's A to Z strip stacks under it, a tapped tab stays lit, and a link lands below the bar.
const { test, expect } = require("@playwright/test");

const BOARD = "B66150"; // District School Board of Niagara
const STICKY = [`/board/${BOARD}/`, "/city/acton/", "/guides/ap-ib-schools/", "/guides/french-immersion-by-board/", "/first-nation-schools/", "/school/456110/", "/college/algonquin-college/"];

const noSmooth = (page) => page.evaluate(() => (document.documentElement.style.scrollBehavior = "auto"));

test.describe("phone, 375 px", () => {
  test.use({ viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true });

  for (const lang of ["", "/fr"]) {
    for (const path of STICKY) {
      test(`the bar stays under the header after scrolling: ${lang}${path}`, async ({ page }) => {
        await page.goto(lang + path);
        await noSmooth(page);
        const r = await page.evaluate(async () => {
          scrollTo(0, document.documentElement.scrollHeight * 0.5);
          await new Promise((res) => setTimeout(res, 200));
          const bar = document.querySelector("nav.subnav").getBoundingClientRect();
          const head = document.querySelector(".site-header").getBoundingClientRect();
          return { top: bar.top, headBottom: head.bottom, spill: document.documentElement.scrollWidth - document.documentElement.clientWidth };
        });
        expect(Math.abs(r.top - r.headBottom)).toBeLessThanOrEqual(1);
        expect(r.spill).toBeLessThanOrEqual(0);
      });
    }
  }

  test("board: the A to Z strip sits under the bar, and a letter lands below both", async ({ page }) => {
    await page.goto(`/board/${BOARD}/`);
    await noSmooth(page);
    await page.locator("[data-az-nav] a", { hasText: /^M$/ }).click();
    await page.waitForTimeout(300);
    const r = await page.evaluate(() => ({
      bar: document.querySelector("nav.subnav").getBoundingClientRect().bottom,
      strip: document.querySelector("[data-az-nav]").getBoundingClientRect(),
      group: document.getElementById("az-M").getBoundingClientRect().top,
    }));
    expect(Math.abs(r.strip.top - r.bar)).toBeLessThanOrEqual(1);
    expect(r.group).toBeGreaterThanOrEqual(r.strip.bottom);
  });
});

test.describe("phone on its side, 812 x 375", () => {
  test.use({ viewport: { width: 812, height: 375 }, isMobile: true, hasTouch: true });
  test("board: the tabs stay and the A to Z strip scrolls with the list", async ({ page }) => {
    await page.goto(`/board/${BOARD}/`);
    await noSmooth(page);
    await page.locator("[data-az-nav] a", { hasText: /^M$/ }).click();
    await page.waitForTimeout(300);
    const r = await page.evaluate(() => ({
      bar: document.querySelector("nav.subnav").getBoundingClientRect().bottom,
      strip: document.querySelector("[data-az-nav]").getBoundingClientRect().bottom,
      group: document.getElementById("az-M").getBoundingClientRect().top,
    }));
    expect(r.strip, "strip scrolled away").toBeLessThan(0);
    expect(r.group).toBeGreaterThanOrEqual(r.bar);
  });
});

test.describe("computer, 1280 px", () => {
  test.use({ viewport: { width: 1280, height: 800 } });

  test("city: tapping a short section near the foot of the page lights that tab", async ({ page }) => {
    await page.goto("/city/acton/");
    await noSmooth(page);
    for (const id of ["boards", "postal-areas"]) {
      await page.evaluate(() => scrollTo(0, 0));
      await page.locator(`nav.subnav a[href="#${id}"]`).click();
      await page.waitForTimeout(400);
      await expect(page.locator("nav.subnav a.active")).toHaveAttribute("href", `#${id}`);
    }
  });

  test("French school page: the tabs take two lines and a link still lands below them", async ({ page }) => {
    await page.goto("/fr/school/456110/");
    await noSmooth(page);
    for (const id of ["programs", "results", "sources"]) {
      await page.evaluate(() => scrollTo(0, 0));
      await page.locator(`nav.subnav a[href="#${id}"]`).click();
      await page.waitForTimeout(400);
      const r = await page.evaluate((id) => ({
        head: document.getElementById(id).querySelector("summary, h2").getBoundingClientRect().top,
        bar: document.querySelector("nav.subnav").getBoundingClientRect().bottom,
      }), id);
      expect(r.head, id).toBeGreaterThanOrEqual(r.bar);
    }
  });
});
