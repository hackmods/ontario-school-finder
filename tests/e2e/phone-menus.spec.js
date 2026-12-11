// Phone menus, after the audit merge (2026-12-10). Three faults a person found on a phone:
// - the menu opened after scrolling down showed only a grey screen: body { overflow: hidden } made <body> the sticky
//   header's scroll container, so header and menu went back to the top of the page, far above the screen;
// - the board and city pages' "On this page" bar sat 76 px low, over the first cards (position: relative kept the
//   sticky top);
// - on How it works, a link that opens a closed section centred the whole (tall) section, so its heading landed
//   hundreds of pixels above the screen.
const { test, expect } = require("@playwright/test");

test.use({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });

const settle = async (page) => {
  let last = -1;
  for (let i = 0; i < 40; i++) {
    const y = await page.evaluate(() => scrollY);
    if (y === last) return y;
    last = y;
    await page.waitForTimeout(100);
  }
  return last;
};

// Tap where a finger would, by screen position. locator.tap()/click() first scroll the target "into view", and for the
// sticky header that jumps the page about 450 px, which is the test moving the page, not the site.
const fingerTap = async (page, selector) => {
  const box = await page.locator(selector).boundingBox();
  await page.touchscreen.tap(box.x + box.width / 2, box.y + box.height / 2);
};

for (const path of ["/school/000078/", "/board/B66150/", "/college/niagara-college/", "/methodology/", "/fr/city/acton/"]) {
  test(`the menu opened after scrolling sits under the header on ${path}`, async ({ page }) => {
    await page.goto(path);
    await page.evaluate(() => window.scrollTo({ top: 1500, behavior: "instant" }));
    const before = await settle(page);
    await fingerTap(page, "[data-menu-toggle]");
    await expect(page.locator("[data-menu-toggle]")).toHaveAttribute("aria-expanded", "true");
    const m = await page.evaluate(() => {
      const h = document.querySelector(".site-header").getBoundingClientRect();
      const menu = document.querySelector("#mobile-menu");
      const r = menu.getBoundingClientRect();
      menu.scrollTop = 1e6;
      const links = menu.querySelectorAll("a");
      return { headerTop: h.top, headerBottom: h.bottom, menuTop: r.top, lastBottom: links[links.length - 1].getBoundingClientRect().bottom, vh: innerHeight };
    });
    expect(Math.round(m.headerTop)).toBe(0);
    expect(Math.abs(m.menuTop - m.headerBottom)).toBeLessThanOrEqual(2);
    expect(m.lastBottom).toBeLessThanOrEqual(m.vh + 1); // every link can be reached, even on a short screen
    await page.touchscreen.tap(200, 820); // the dimmed page below the menu
    await expect(page.locator("[data-menu-toggle]")).toHaveAttribute("aria-expanded", "false");
    expect(Math.abs((await settle(page)) - before)).toBeLessThanOrEqual(2); // closing keeps your place
  });
}

test("the menu fits a short phone: every link can be reached", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 600 });
  await page.goto("/board/B66150/");
  await fingerTap(page, "[data-menu-toggle]");
  const ok = await page.evaluate(() => {
    const menu = document.querySelector("#mobile-menu");
    menu.scrollTop = 1e6;
    const links = menu.querySelectorAll("a");
    return links[links.length - 1].getBoundingClientRect().bottom <= innerHeight + 1;
  });
  expect(ok).toBe(true);
});

for (const path of ["/board/B66150/", "/city/acton/", "/school/000078/", "/fr/board/B66150/"]) {
  test(`the "On this page" bar never covers the content on ${path}`, async ({ page }) => {
    await page.goto(path);
    const r = await page.evaluate(() => {
      const n = document.querySelector("nav.subnav");
      const next = n.nextElementSibling;
      return { overlap: n.getBoundingClientRect().bottom - next.getBoundingClientRect().top, top: getComputedStyle(n).top, pos: getComputedStyle(n).position };
    });
    expect(r.overlap, `${r.pos} top ${r.top}`).toBeLessThanOrEqual(1);
  });
}

test("How it works: a link to a closed section lands on its heading, below the header and the bar", async ({ page }) => {
  await page.goto("/methodology/");
  for (const id of ["eqao", "experience", "coverage"]) {
    await page.evaluate(() => window.scrollTo({ top: 0, behavior: "instant" }));
    await settle(page);
    const link = page.locator(`nav.subnav a[href="#${id}"]`);
    await link.evaluate((a) => a.scrollIntoView({ block: "nearest", inline: "center" }));
    await link.tap();
    await settle(page);
    const r = await page.evaluate((id) => {
      const head = document.getElementById(id).querySelector("summary, h2").getBoundingClientRect().top;
      const bar = document.querySelector("nav.subnav").getBoundingClientRect().bottom;
      return { head, bar, open: document.getElementById(id).open };
    }, id);
    expect(r.open, id).toBe(true);
    expect(r.head, id).toBeGreaterThanOrEqual(r.bar - 2);
    expect(r.head, id).toBeLessThan(r.bar + 120);
  }
});
