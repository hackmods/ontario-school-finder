// Step 11 part 2 of the audit of 2026-12-10 (docs/plans/site-audit-2026-12.md): the contents rail on very wide screens
// (A1 step 4), wider data pages (A10), folded school sections and the board table box (A11, D8).
const { test, expect } = require("@playwright/test");

const SCHOOL = "456110"; // Prince Philip Public School, Niagara Falls
const BOARD = "B66150"; // District School Board of Niagara

for (const [w, h] of [[1760, 1000], [1920, 1080], [2560, 1440]]) {
  test(`A1/A10 at ${w}px: the tab strip is a contents rail beside the content, nothing clipped or overlapping`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: h });
    for (const path of [`/school/${SCHOOL}/`, `/board/${BOARD}/`, "/methodology/"]) {
      await page.goto(path);
      const m = await page.evaluate(() => {
        const links = [...document.querySelectorAll(".subnav a")].map((a) => a.getBoundingClientRect());
        const content = document.querySelector("main .wrap, .page-head .wrap").getBoundingClientRect();
        return {
          pos: getComputedStyle(document.querySelector(".subnav .wrap")).position,
          minLeft: Math.min(...links.map((r) => r.left)),
          maxRight: Math.max(...links.map((r) => r.right)),
          contentLeft: content.left,
          contentWidth: content.width,
          spill: document.documentElement.scrollWidth > document.documentElement.clientWidth,
        };
      });
      expect(m.pos, path).toBe("sticky");
      expect(m.minLeft, path).toBeGreaterThanOrEqual(0);
      expect(m.maxRight, `${path}: rail stays left of the content`).toBeLessThanOrEqual(m.contentLeft + 1);
      expect(m.spill, path).toBe(false);
      if (w >= 1920 && path !== "/methodology/") expect(m.contentWidth, `${path}: wider wrap`).toBeGreaterThan(1400);
    }
  });
}

test("A11/D8: About the students, Learning supports and Plans are closed, with a summary, and links open them", async ({ page }) => {
  await page.goto(`/school/${SCHOOL}/`);
  for (const id of ["students", "supports", "board-info"]) {
    const box = page.locator(`details#${id}`);
    await expect(box).not.toHaveAttribute("open", "");
    await expect(box.locator("> summary .sec-sum")).toBeVisible();
  }
  await expect(page.locator("#students > summary")).toContainText("not a measure of quality");
  await page.locator('.subnav a[href="#students"]').click();
  await expect(page.locator("details#students")).toHaveAttribute("open", "");
  await expect(page.locator("#students table")).toBeVisible();
  await page.goto(`/school/${SCHOOL}/#supports`);
  await expect(page.locator("details#supports")).toHaveAttribute("open", "");
});

test("A11: a board lists its schools once; the table opens from its link", async ({ page }) => {
  await page.setViewportSize({ width: 1920, height: 1080 });
  await page.goto(`/board/${BOARD}/`);
  await expect(page.locator("details#table")).not.toHaveAttribute("open", "");
  await expect(page.locator("details#table table").first()).toBeHidden();
  await expect(page.locator("#schools .school-list")).toBeVisible();
  await page.locator('.subnav a[href="#table"]').click();
  await expect(page.locator("details#table")).toHaveAttribute("open", "");
  await expect(page.locator("details#table table").first()).toBeVisible();
});

// UI review: the header never pushes the EN/FR switch off screen, in either language, with or without a saved school.
for (const lang of ["", "/fr"]) {
  for (const saved of [false, true]) {
    test(`header fits from 821 to 2560 px (${lang || "en"}${saved ? ", shortlist shown" : ""})`, async ({ page }) => {
      if (saved) await page.addInitScript((id) => localStorage.setItem("osf-shortlist", JSON.stringify([{ id, name: "Prince Philip Public School" }])), SCHOOL);
      for (const w of [821, 860, 900, 960, 1000, 1100, 1200, 1280, 1440, 2560]) {
        await page.setViewportSize({ width: w, height: 800 });
        await page.goto(`${lang}/school/${SCHOOL}/`);
        const m = await page.evaluate(() => {
          const h = document.querySelector(".site-header");
          const els = [...h.querySelectorAll("a, summary, button, input")].filter((e) => e.offsetParent && !e.closest(".nav-browse-panel"));
          return {
            right: Math.max(...els.map((e) => e.getBoundingClientRect().right)),
            vw: document.documentElement.clientWidth,
            tall: [...h.querySelectorAll(".nav a, .nav-browse > summary")].filter((e) => e.offsetParent && e.getBoundingClientRect().height > 46).length,
            shortlist: !!h.querySelector(".nav [data-shortlist-link]")?.offsetParent,
          };
        });
        expect(m.right, `${w}px`).toBeLessThanOrEqual(m.vw);
        expect(m.tall, `${w}px: a nav label wrapped`).toBe(0);
        if (!saved) expect(m.shortlist, `${w}px: empty shortlist link shown`).toBe(false);
      }
    });
  }
}

test("the header Shortlist link appears with a count once a school is saved", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(`/school/${SCHOOL}/`);
  const link = page.locator(".nav [data-shortlist-link]");
  await expect(link).toBeHidden();
  await page.locator(`[data-shortlist-toggle="${SCHOOL}"]`).first().click();
  await expect(link).toBeVisible();
  await expect(link.locator("[data-shortlist-count]")).toHaveText("1");
});

test("the section tabs sit on one line at 1280 px", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto(`/school/${SCHOOL}/`);
  const tops = await page.evaluate(() => [...new Set([...document.querySelectorAll(".subnav a")].map((a) => Math.round(a.getBoundingClientRect().top)))]);
  expect(tops.length).toBe(1);
});

// The rail used to be fixed to the window, so at the end of a page it lay over the footer.
for (const pre of ["", "/fr"]) {
  test(`the contents rail follows the page, then stops above the footer ${pre || "/en"}`, async ({ page }) => {
    for (const [w, h] of [[1760, 1000], [1920, 1080], [2560, 1440], [1920, 620]]) {
      await page.setViewportSize({ width: w, height: h });
      for (const path of [`/school/${SCHOOL}/`, `/board/${BOARD}/`, "/city/niagara-falls/", "/methodology/", "/university/western-university/", "/college/algonquin-college/", "/for-first-nations/"]) {
        const where = `${pre}${path} at ${w}x${h}`;
        await page.goto(pre + path);
        await page.evaluate(() => document.fonts.ready);
        const at = (y) => page.evaluate(async (to) => {
          scrollTo({ top: to === "end" ? document.documentElement.scrollHeight : to, behavior: "instant" });
          await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
          const links = [...document.querySelectorAll(".subnav a")].map((a) => a.getBoundingClientRect());
          const list = document.querySelector(".subnav .wrap").getBoundingClientRect();
          return { first: links[0].top, end: Math.min(links.at(-1).bottom, list.bottom), header: document.querySelector(".site-header").getBoundingClientRect().bottom, footer: document.querySelector(".site-footer").getBoundingClientRect().top, view: innerHeight, long: document.querySelector("main").offsetHeight > 2.5 * innerHeight };
        }, y);
        const start = await at(0);
        expect(start.first, where).toBeGreaterThanOrEqual(start.header);
        const middle = await at(h);
        if (middle.long) {
          expect(Math.abs(middle.first - middle.header - 24), where + ", part way down").toBeLessThanOrEqual(2);
          expect(middle.end, where + ", part way down").toBeLessThanOrEqual(middle.view);
        }
        const end = await at("end");
        expect(end.end, where + ", at the end").toBeLessThanOrEqual(end.footer);
      }
    }
  });
}
