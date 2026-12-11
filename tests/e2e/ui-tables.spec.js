// UI pass 2026-12-10: every data table uses one framed style, and on a desktop a table fits the card it sits in
// (the school's EQAO charts sit three across, college charts two). Before this pass, 6 of 11 tables on a school page
// and 6 of 10 on a college page were wider than their card at 1440 px and hid their last column.
const { test, expect } = require("@playwright/test");

const PAGES = ["/school/000078/", "/college/niagara-college/", "/university/mcmaster-university/", "/methodology/"];

async function tooWide(page) {
  return page.evaluate(() => {
    document.querySelectorAll("details").forEach((d) => (d.open = true));
    return [...document.querySelectorAll("main table:not(.mini)")]
      .filter((t) => t.offsetParent && t.scrollWidth > t.parentElement.clientWidth + 1)
      .map((t) => `${t.caption ? t.caption.textContent.trim().slice(0, 50) : t.className || "table"}: ${t.scrollWidth} > ${t.parentElement.clientWidth}`);
  });
}

for (const w of [1280, 1440, 1920]) {
  for (const lang of ["", "/fr"]) {
    test(`${w}px${lang}: tables fit their cards on school, college, university and methodology pages`, async ({ page }) => {
      await page.setViewportSize({ width: w, height: 900 });
      for (const p of PAGES) {
        await page.goto(lang + p);
        expect(await tooWide(page), lang + p).toEqual([]);
      }
    });
  }
}

test("tables are framed with a tinted heading row in sentence case, and rows are banded", async ({ page }) => {
  await page.goto("/college/niagara-college/");
  const wrap = page.locator("main .table-wrap").filter({ has: page.locator("table thead") }).first();
  const s = await wrap.evaluate((el) => {
    const th = el.querySelector("thead th");
    const rows = el.querySelectorAll("tbody tr");
    const cs = getComputedStyle(el);
    return {
      border: cs.borderTopStyle,
      thTransform: getComputedStyle(th).textTransform,
      thBg: getComputedStyle(th).backgroundColor,
      odd: rows[0] && getComputedStyle(rows[0].cells[0]).backgroundColor,
      even: rows[1] && getComputedStyle(rows[1].cells[0]).backgroundColor,
    };
  });
  expect(s.border).toBe("solid");
  expect(s.thTransform).toBe("none");
  expect(s.thBg).not.toBe("rgba(0, 0, 0, 0)");
  expect(s.even).not.toBe(s.odd);
});

test("search filter rows show what they filter, in both languages", async ({ page }) => {
  await page.goto("/search/?q=Toronto");
  const labels = page.locator(".filter-row > .filter-label");
  await expect(labels.first()).toHaveText("Level");
  await expect(labels).toContainText(["Level", "Language", "System", "Programs"]);
  // the chip group keeps its accessible name, and the visible label is not read a second time
  await expect(page.getByRole("group", { name: "Level" })).toBeVisible();
  await expect(labels.first()).toHaveAttribute("aria-hidden", "true");
  await page.goto("/fr/search/?q=Toronto");
  await expect(page.locator(".filter-row > .filter-label").first()).toHaveText("Niveau");
});
