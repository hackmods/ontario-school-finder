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
          pos: getComputedStyle(document.querySelector(".subnav")).position,
          minLeft: Math.min(...links.map((r) => r.left)),
          maxRight: Math.max(...links.map((r) => r.right)),
          contentLeft: content.left,
          contentWidth: content.width,
          spill: document.documentElement.scrollWidth > document.documentElement.clientWidth,
        };
      });
      expect(m.pos, path).toBe("fixed");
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
