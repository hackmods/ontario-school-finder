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

// Flush after the audit merge: on a phone, opening every box (Sources included) never widens the page, and a school
// year in a table cell, a heading or a source label stays on one line. The Sources box on college and university pages
// pushed the page 16 px wide, and year cells in three tables broke at the hyphen.
test("phones: opened boxes keep the page width, and years in tables never split", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const lang of ["", "/fr"]) {
    for (const p of ["/college/niagara-college/", "/university/algoma-university/", "/board/B66150/", "/school/000078/"]) {
      await page.goto(lang + p);
      const res = await page.evaluate(() => {
        document.querySelectorAll("details").forEach((d) => (d.open = true));
        const split = [];
        document.querySelectorAll("main th, main td, main .src-row .p").forEach((el) => {
          if (!el.offsetParent) return;
          const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
          for (let n = walk.nextNode(); n; n = walk.nextNode()) {
            for (const m of n.data.matchAll(/(?:19|20)\d{2}[-‑]\d{2}/g)) {
              const r = document.createRange();
              r.setStart(n, m.index);
              r.setEnd(n, m.index + m[0].length);
              if (new Set([...r.getClientRects()].filter((x) => x.width > 1).map((x) => Math.round(x.top))).size > 1) split.push(m[0]);
            }
          }
        });
        return { spill: document.documentElement.scrollWidth - document.documentElement.clientWidth, split };
      });
      expect(res.spill, lang + p).toBeLessThanOrEqual(1);
      expect(res.split, lang + p).toEqual([]);
    }
  }
});

test("Search pills have a single border and keyboard focus stays visible", async ({ page }) => {
  for (const prefix of ["", "/fr"]) {
    for (const width of [390, 1280, 1440]) {
      await page.setViewportSize({ width, height: 850 });
      await page.goto(prefix + "/guides/ap-ib-schools/");
      const filter = page.locator("#apf");
      await expect(filter).toBeVisible();
      if (width === 1440) await expect(page.locator("#hq")).toBeVisible();
      for (const input of await page.locator(".search-box input:visible").all()) {
        await expect(input).toHaveCSS("border-top-width", "0px");
        await expect(input).toHaveCSS("background-color", "rgba(0, 0, 0, 0)");
        const wrapper = input.locator("..");
        await expect(wrapper).not.toHaveCSS("border-top-width", "0px");
        await input.focus();
        await expect(wrapper).not.toHaveCSS("box-shadow", "none");
        expect(await input.evaluate((el) => {
          const box = el.parentElement.getBoundingClientRect();
          const rect = el.getBoundingClientRect();
          return rect.left > box.left && rect.right < box.right && rect.height >= 44;
        })).toBe(true);
      }
      await filter.fill("Toronto");
      await expect(filter).toHaveValue("Toronto");
    }
  }
});

test("Shared search styling leaves standalone controls framed", async ({ page }) => {
  for (const path of ["/", "/search/", "/postsecondary/", "/colleges-universities/"]) {
    await page.goto(path);
    const inputs = page.locator("main .search-box input:visible");
    await expect(inputs.first()).toBeVisible();
    for (const input of await inputs.all()) await expect(input).toHaveCSS("border-top-width", "0px");
  }
  await page.goto("/colleges-universities/programs/");
  await expect(page.locator("#pg-q")).toBeVisible();
  await expect(page.locator("#pg-q")).not.toHaveCSS("border-top-width", "0px");
});
