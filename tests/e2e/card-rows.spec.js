// A short row of cards or figures reaches the right edge at every width: no card sits alone beside a gap.
const { test, expect } = require("@playwright/test");

const ROWS = [["/school/011517/", ".kpis"], ["/school/011517/", ".charts"], ["/school/602108/", ".charts"], ["/board/B66150/", ".kpis"], ["/fsa/L2S/", ".kpis"], ["/compare/", ".cmp-start"], ["/postsecondary/careers/", ".ps-grid"], ["/postsecondary/universities/non-degree/", ".ps-grid"],
  ["/postsecondary/labour/", ".labour-cards"], ["/postsecondary/partner-pathways/", ".partner-grid"], ["/guides/ap-ib-schools/", ".apib-actions"], ["/guides/ap-ib-schools/", ".apib-explain"], ["/guides/", ".around-3"], ["/guides/common-questions/", ".explain"], ["/guides/common-questions/", ".guide-more .around"]];
for (const [path, row] of ROWS)
  test(`${path} ${row} leaves no card beside a gap`, async ({ page }) => {
    await page.goto(path);
    await expect(page.locator("main " + row).filter({ visible: true }).first()).toBeVisible(); // the compare page draws its cards once its data is in
    let seen = 0;
    for (const width of [400, 600, 700, 768, 900, 1024, 1060, 1180, 1280, 1920]) {
      await page.setViewportSize({ width, height: 900 });
      const gaps = await page.evaluate((s) => [...document.querySelectorAll("main " + s)].filter((g) => g.offsetParent).map((g) => {
        const cards = [...g.children].filter((c) => c.offsetParent).map((c) => c.getBoundingClientRect());
        const low = Math.max(...cards.map((c) => c.top)), last = cards.filter((c) => c.top > low - 2);
        // eight charts make 3 + 3 + 2; only a card alone beside a gap counts
        return cards.length > 2 && last.length === 1 ? Math.round(g.getBoundingClientRect().right - parseFloat(getComputedStyle(g).paddingRight) - last[0].right) : 0;
      }), row);
      seen = Math.max(seen, gaps.length);
      expect(gaps.filter((gap) => gap > 2), `at ${width} px`).toEqual([]);
    }
    expect(seen).toBeGreaterThan(0);
  });
