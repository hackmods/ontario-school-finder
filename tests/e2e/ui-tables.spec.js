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
  const wrap = page.locator("main .table-wrap").filter({ has: page.locator("table:not(.mini) thead") }).first();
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

// Owner review 2026-12-19: on city pages the figures sat left of their headings, because the rule that right-aligns them
// named a class that didn't exist. The same kind of slip was on walking-distance, coverage, tuition and sortable tables.
// Measures the text itself, not the cells: what a reader sees is where the words and figures start and end.
const FIGURE_PAGES = [
  "/city/arnprior/", "/city/thunder-bay/", "/school/456110/", "/board/B28070/", "/board/B66150/",
  "/college/algonquin-college/", "/university/algoma-university/", "/postsecondary/labour/", "/postsecondary/coverage/",
  "/guides/ap-ib-schools/", "/guides/french-immersion-by-board/",
];

async function offHeadings(page) {
  return page.evaluate(() => {
    document.querySelectorAll("details").forEach((d) => (d.open = true));
    const hidden = (el) => el.closest(".sr-only, .visually-hidden, [hidden]");
    const box = (cell) => {
      let left = Infinity, right = -Infinity;
      const walk = document.createTreeWalker(cell, NodeFilter.SHOW_TEXT);
      for (let n = walk.nextNode(); n; n = walk.nextNode()) {
        if (!n.data.trim() || hidden(n.parentElement)) continue;
        const r = document.createRange();
        r.selectNodeContents(n);
        for (const q of r.getClientRects()) if (q.width) { left = Math.min(left, q.left); right = Math.max(right, q.right); }
      }
      return right > left ? { left, right } : null;
    };
    const bad = [];
    for (const t of document.querySelectorAll("main table")) {
      if (!t.offsetParent || !t.tHead || t.tHead.rows.length !== 1 || t.querySelector("[colspan], [rowspan]")) continue;
      // stacked on a phone, with a label in each cell: no columns to line up
      if (getComputedStyle(t.tHead.rows[0]).display !== "table-row" || getComputedStyle(t.tHead).position === "absolute") continue;
      for (const [i, th] of [...t.tHead.rows[0].cells].entries()) {
        const h = box(th);
        if (!h) continue;
        for (const row of [...t.tBodies[0].rows].filter((r) => r.offsetParent).slice(0, 8)) {
          const cell = row.cells[i];
          const b = cell && cell.classList.contains("n") && box(cell);
          // a badge has its own padding inside the cell
          if (b && Math.abs(b.right - h.right) > (cell.querySelector(".code, .badge") ? 12 : 2)) {
            bad.push(`${t.className || "table"} "${th.innerText.trim()}" ${Math.round(h.right)} over "${cell.innerText.trim()}" ${Math.round(b.right)}`);
            break;
          }
        }
      }
    }
    return bad;
  });
}

for (const [w, h] of [[1440, 900], [390, 844]]) {
  for (const lang of ["", "/fr"]) {
    test(`${w}px${lang}: a column of figures ends where its heading ends`, async ({ page }) => {
      await page.setViewportSize({ width: w, height: h });
      for (const p of FIGURE_PAGES) {
        await page.goto(lang + p);
        expect(await offHeadings(page), lang + p).toEqual([]);
      }
    });
  }
}

test("city table: the counts are right-aligned under Elementary and Secondary, and row lines run the full width", async ({ page }) => {
  await page.goto("/city/arnprior/");
  const rows = await page.locator(".city-glance tbody tr").evaluateAll((trs) => trs.map((tr) => [...tr.cells].map((c) => {
    const s = getComputedStyle(c);
    return [s.borderBottomStyle, s.verticalAlign, c.cellIndex ? s.textAlign : "right"].join(" ");
  })));
  expect(rows.length).toBeGreaterThan(1);
  for (const r of rows) for (const c of r) expect(c).toBe("solid middle right");
});

test("sorting a board table keeps every heading on its figures, and the arrow beside the label", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/board/B66150/");
  await page.evaluate(() => document.querySelectorAll("details").forEach((d) => (d.open = true)));
  const head = page.locator(".board-table").first().locator("thead th.n").first();
  // the label's place inside its own heading cell, so scrolling doesn't count
  const place = () => head.evaluate((th) => {
    const a = th.getBoundingClientRect(), b = th.querySelector("button > span").getBoundingClientRect();
    return [a.right - b.right, a.bottom - b.bottom].map(Math.round);
  });
  const before = await place();
  await head.locator("button").click();
  await expect(head).toHaveAttribute("aria-sort", "descending");
  expect(await place()).toEqual(before);
  expect(await offHeadings(page)).toEqual([]);
});

test("phones: the three figures of a school's context row share a line, however their labels wrap", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const p of ["/school/456110/", "/fr/school/456110/"]) {
    await page.goto(p);
    const rows = await page.locator(".ctx-table tbody tr").evaluateAll((trs) => {
      document.querySelectorAll("details").forEach((d) => (d.open = true));
      // the figure's own text: the cells stretch to one height, so their edges match even when the figures don't
      return trs.map((tr) => [...tr.querySelectorAll("td")].map((c) => {
        const r = document.createRange();
        r.selectNodeContents(c);
        return Math.round(r.getBoundingClientRect().bottom);
      }));
    });
    expect(rows.length, p).toBeGreaterThan(0);
    for (const r of rows) expect(Math.max(...r) - Math.min(...r), p).toBeLessThanOrEqual(1);
  }
});

// a stacked row is one block: its name and every labelled line start at the same place, and only the row has a line under it
test("phones: the lines of a stacked row start at the same edge", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const p of ["/postsecondary/labour/", "/fr/postsecondary/labour/", "/college/algonquin-college/", "/guides/after-high-school/", "/postsecondary/research/cybersecurity/"]) {
    await page.goto(p);
    const { rows, bad } = await page.evaluate(() => {
      document.querySelectorAll("details").forEach((d) => (d.open = true));
      const bad = [];
      let rows = 0;
      for (const tr of document.querySelectorAll("main :is(.stack-table, .ps-campuses) tbody tr")) {
        if (!tr.offsetParent) continue;
        rows++;
        const edge = tr.getBoundingClientRect().left + parseFloat(getComputedStyle(tr).paddingLeft);
        for (const cell of tr.cells) {
          if (!cell.offsetParent || !cell.innerText.trim()) continue;
          const s = getComputedStyle(cell);
          const left = cell.getBoundingClientRect().left + parseFloat(s.paddingLeft);
          if (Math.abs(left - edge) > 1 || !["left", "start"].includes(s.textAlign) || s.borderBottomWidth !== "0px") bad.push(`"${cell.innerText.trim().slice(0, 40)}" ${Math.round(left - edge)}px ${s.textAlign} ${s.borderBottomWidth}`);
        }
      }
      return { rows, bad };
    });
    expect(rows, p).toBeGreaterThan(0);
    expect(bad, p).toEqual([]);
  }
});

test("phones: each line of a guide's list starts at the same edge", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const p of ["/guides/ap-ib-schools/", "/guides/french-immersion-by-board/", "/fr/guides/french-immersion-by-board/"]) {
    await page.goto(p);
    const lefts = await page.locator("table[data-sortable] tbody tr").first().evaluate((tr) =>
      [tr.cells[0], tr.cells[1]].map((c) => Math.round(c.getBoundingClientRect().left + parseFloat(getComputedStyle(c).paddingLeft))));
    expect(lefts[0], p).toBe(lefts[1]);
  }
});

test("opening a chart's numbers never blows the chart up or pushes a label out of its card", async ({ page }) => {
  for (const w of [1280, 1920]) {
    await page.setViewportSize({ width: w, height: 900 });
    for (const p of ["/college/algonquin-college/", "/fr/university/algoma-university/"]) {
      await page.goto(p);
      const bad = await page.evaluate(() => {
        document.querySelectorAll("details").forEach((d) => (d.open = true));
        const out = [];
        for (const svg of document.querySelectorAll("main .chart svg")) {
          if (!svg.getBoundingClientRect().width) continue;
          const card = (svg.closest(".card") || svg.closest(".chart")).getBoundingClientRect();
          for (const t of svg.querySelectorAll("text")) {
            const r = t.getBoundingClientRect();
            const size = parseFloat(getComputedStyle(t).fontSize) * svg.getScreenCTM().a;
            if (size > 18 || r.right > card.right + 1 || r.left < card.left - 1) out.push(`${t.textContent} ${Math.round(size)}px, ${Math.round(r.right - card.right)} past`);
          }
        }
        return out;
      });
      expect(bad, `${p} at ${w}`).toEqual([]);
    }
  }
});
