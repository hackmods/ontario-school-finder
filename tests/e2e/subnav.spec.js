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
          // long tables fold after loading, so wait for the page's height to settle before finding its middle
          for (let last = 0, same = 0; same < 3; last = document.documentElement.scrollHeight) {
            await new Promise((res) => setTimeout(res, 100));
            same = document.documentElement.scrollHeight === last ? same + 1 : 0;
          }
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

// Where a link lands (2026-12-16): scroll-padding-top already holds the header and the tabs, so targets must not
// add the header again. Folded sections used to land about 150 px below the tabs on a phone, and city, AP and IB
// and glossary groups 95 to 160 px low; on very wide screens (tabs in the left margin) links landed 7 px under
// the header. Each target should now sit 10 to 30 px below whatever sticks at the top.
const gapBelowStuck = (page, id) => page.evaluate((id) => {
  const el = document.getElementById(id);
  const top = (el.matches("details") ? el.querySelector("summary") : el).getBoundingClientRect().top;
  const stuck = [".site-header", "nav.subnav", ".az"].map((s) => document.querySelector(s))
    .filter((e) => e && ["sticky", "fixed"].includes(getComputedStyle(e).position))
    .map((e) => e.getBoundingClientRect()).filter((r) => r.top >= -1 && r.top < 300 && r.left < innerWidth / 2 && r.right > innerWidth / 2);
  return Math.round(top - Math.max(...stuck.map((r) => r.bottom)));
}, id);
const LANDINGS = [["/school/456110/", "students"], [`/board/${BOARD}/`, "table"], [`/board/${BOARD}/`, "az-A"], ["/city/acton/", "boards"], ["/guides/ap-ib-schools/", "private"], ["/glossary/", "group-schools"]];

for (const [w, h, mobile] of [[375, 812, true], [1280, 800, false], [1920, 1080, false]]) {
  test.describe(`links land just below what sticks, ${w} px`, () => {
    test.use({ viewport: { width: w, height: h }, isMobile: mobile, hasTouch: mobile, reducedMotion: "reduce" });
    for (const lang of ["", "/fr"]) {
      test(`${lang || "/en"}: opened from the address`, async ({ page }) => {
        for (const [path, id] of LANDINGS) {
          await page.goto("about:blank");
          await page.goto(`${lang}${path}#${id}`);
          // the page settles after its fonts, lazy maps and the closed box opening
          await expect.poll(() => gapBelowStuck(page, id), { message: `${path}#${id}`, timeout: 8000 }).toBeGreaterThanOrEqual(10);
          await expect.poll(() => gapBelowStuck(page, id), { message: `${path}#${id}`, timeout: 8000 }).toBeLessThanOrEqual(30);
        }
      });
    }
  });
}
