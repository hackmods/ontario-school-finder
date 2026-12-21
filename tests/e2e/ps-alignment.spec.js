const { test, expect } = require("@playwright/test");

const widths = [375, 768, 1280, 1920, 2560];

// Rows can grow to fit translations. Compare the positions of siblings in each visual row.
async function checkRows(cards, selectors) {
  const errors = await cards.evaluateAll((items, selectors) => {
    const rows = new Map();
    const errors = [];
    for (const item of items) {
      const { top } = item.getBoundingClientRect();
      const positions = selectors.map((selector) => item.querySelector(selector).getBoundingClientRect().top);
      if (!rows.has(top)) rows.set(top, positions);
      positions.forEach((y, i) => {
        if (Math.abs(y - rows.get(top)[i]) > 1) errors.push([selectors[i], y, rows.get(top)[i]]);
      });
    }
    return errors;
  }, selectors);
  expect(errors).toEqual([]);
}

async function checkNumbers(page, selector) {
  const table = page.locator(selector).first();
  await table.locator("summary").click();
  await expect(table.locator("table")).toBeVisible();
  const errors = await table.locator(".table-wrap").evaluate((wrap) => {
    const right = (cell) => cell.getBoundingClientRect().right - parseFloat(getComputedStyle(cell).paddingRight);
    const headers = [...wrap.querySelectorAll("thead .n")].map(right);
    const errors = [];
    if (wrap.scrollWidth > wrap.clientWidth + 1) errors.push("horizontal overflow");
    for (const row of wrap.querySelectorAll("tbody tr")) {
      const cells = [...row.querySelectorAll("td.n")];
      if (cells.length !== headers.length || cells.some((cell, i) => Math.abs(right(cell) - headers[i]) > 1))
        errors.push(row.innerText);
    }
    return errors;
  });
  expect(errors).toEqual([]);
  await table.locator("summary").click();
}

for (const lang of ["", "/fr"]) {
  test("Postsecondary figures and actions stay aligned " + (lang || "en"), async ({ page }) => {
    await page.setViewportSize({ width: widths[0], height: 900 });
    await page.goto(lang + "/college/niagara-college/");
    await page.evaluate(() => document.fonts.ready);
    await expect(page.locator("#students .fold-btn")).toHaveCount(1); // phones fold the long sections: open them all
    await page.locator('.fold-btn[aria-expanded="false"]').evaluateAll((all) => all.forEach((b) => b.click()));
    await expect(page.locator('.fold-btn[aria-expanded="false"]')).toHaveCount(0);
    const mix = page.locator(".ps-fieldmix li");
    expect(await mix.count()).toBeGreaterThan(3);
    for (const width of widths) {
      await page.setViewportSize({ width, height: 900 });
      await checkRows(mix, [".n", ".ps-bar"]);
      await checkRows(page.locator('[data-outcome="kpi"]'), ["strong.tnum", ".legend-inline", ".chart", "summary"]);
      if (width === 375) await checkNumbers(page, "#students .data-table:visible");
      if (!lang && width === 1280) await page.locator(".ps-fields").screenshot({ path: "evidence/ps-fields-1280.png" });
    }

    await page.goto(lang + "/university/university-of-waterloo/");
    await page.evaluate(() => document.fonts.ready);
    await expect(page.locator(".ps-share:not(.ps-counts)")).toHaveCount(2);
    for (const width of widths) {
      await page.setViewportSize({ width, height: 900 });
      await checkRows(page.locator('[data-outcome="ougs"]'), ["strong.tnum", ".legend-inline", ".chart", "summary"]);
      for (const table of await page.locator(".ps-share:not(.ps-counts)").all()) {
        const errors = await table.evaluate((el) => {
          const textBox = (cell) => {
            const range = document.createRange();
            range.selectNodeContents(cell);
            return range.getBoundingClientRect();
          };
          const headers = [...el.querySelectorAll("thead .n")].map((cell) => textBox(cell).right);
          const errors = [];
          for (const row of el.querySelectorAll("tbody tr:has(.n)")) {
            const [local, province] = row.querySelectorAll(".n");
            const bar = row.querySelector(".ps-bar").getBoundingClientRect();
            if (Math.abs(textBox(local).right - headers[0]) > 1 || Math.abs(textBox(province).right - headers[1]) > 1 ||
                textBox(local).right + 8 > textBox(province).left ||
                bar.width < 50 || bar.right > local.getBoundingClientRect().left + 1) errors.push(row.innerText);
          }
          return errors;
        });
        expect(errors, "numeric columns at " + width).toEqual([]);
      }
      if (width === 375 || width === 1280) await checkNumbers(page, "#study .data-table:has(.table-wrap)");
      if (lang && width === 375) await page.locator(".ps-share:not(.ps-counts)").first().screenshot({ path: "evidence/ps-fields-fr-375.png" });
    }

    await page.goto(lang + "/postsecondary/universities/fields/14/");
    await page.evaluate(() => document.fonts.ready);
    for (const width of widths) {
      await page.setViewportSize({ width, height: 900 });
      await checkRows(page.locator("[data-university]:visible"), ["[data-level-count]:not([hidden])", ".chips"]);
    }
  });
}
