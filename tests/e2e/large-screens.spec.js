// Large-screen layout checks from the audit of 2026-12-10 (docs/plans/site-audit-2026-12.md, items I1-I5).
// Each runs at 1920x1080 and 2560x1440, where the audit found tabs hidden past an edge, emails broken
// mid-word, orphan tiles, 150-190 character lines and 1,200 px source boxes.
const fs = require("node:fs");
const path = require("node:path");
const { test, expect } = require("@playwright/test");

const SIZES = [[1920, 1080], [2560, 1440]];
const SCHOOL = "456110"; // Prince Philip PS, Niagara Falls: 14 section tabs, an email, 44 source files
const SUBNAV_PAGES = [`/school/${SCHOOL}/`, "/school/945064/", "/methodology/", "/college/niagara-college/", `/fr/school/${SCHOOL}/`];
const TEXT_PAGES = [`/school/${SCHOOL}/`, "/", "/board/B66150/", "/fsa/L2E/", "/city/niagara-falls/", "/college/niagara-college/", "/first-nation-schools/"];
const GRID_PAGES = ["/", "/guides/", "/data/"];

for (const [w, h] of SIZES) {
  test.describe(`${w}x${h}`, () => {
    test.use({ viewport: { width: w, height: h } });

    test("I1: every section tab is on screen, or the strip has wrapped", async ({ page }) => {
      for (const path of SUBNAV_PAGES) {
        await page.goto(path);
        const r = await page.evaluate(() => {
          const strip = document.querySelector(".subnav .wrap");
          const links = [...strip.querySelectorAll("a")];
          return { vw: innerWidth, overflow: strip.scrollWidth - strip.clientWidth, right: Math.max(...links.map((a) => a.getBoundingClientRect().right)) };
        });
        expect(r.overflow, `${path}: tabs scroll sideways`).toBeLessThanOrEqual(2);
        expect(r.right, `${path}: a tab ends past the window`).toBeLessThanOrEqual(r.vw);
      }
    });

    test("I2: no tile grid leaves its last row more than half empty", async ({ page }) => {
      for (const path of GRID_PAGES) {
        await page.goto(path);
        const bad = await page.evaluate(() => {
          const out = [];
          document.querySelectorAll(".stat-strip, .around, .grid-4, .tiles, .dl-list").forEach((g) => {
            const kids = [...g.children].filter((c) => c.offsetParent);
            if (kids.length < 2) return;
            const rows = new Map();
            kids.forEach((c) => { const t = Math.round(c.getBoundingClientRect().top); rows.set(t, (rows.get(t) || 0) + 1); });
            const counts = [...rows.values()];
            const full = Math.max(...counts), last = counts[counts.length - 1];
            if (counts.length > 1 && last * 2 < full) out.push(`${g.className}: ${counts.join("+")}`);
          });
          return out;
        });
        expect(bad, path).toEqual([]);
      }
    });

    test("I3: no paragraph in main runs past about 100 characters a line", async ({ page }) => {
      for (const path of TEXT_PAGES) {
        await page.goto(path);
        const long = await page.evaluate(() => {
          const out = [];
          document.querySelectorAll("main p, main li").forEach((el) => {
            if (el.closest(".visually-hidden, pre, table, .src-box") || !el.offsetParent) return;
            const r = document.createRange();
            r.selectNodeContents(el);
            const lines = new Set([...r.getClientRects()].map((x) => Math.round(x.top))).size;
            const len = el.textContent.replace(/\s+/g, " ").trim().length;
            if (lines > 1 && len / lines > 100) out.push(`${Math.round(len / lines)}: ${el.textContent.trim().slice(0, 50)}`);
          });
          return out;
        });
        expect(long, path).toEqual([]);
      }
    });

    test("I4: a year, a date in brackets, a distance or an email never splits across lines", async ({ page }) => {
      for (const path of [`/school/${SCHOOL}/`, "/board/B66150/"]) {
        await page.goto(path);
        await page.evaluate(() => document.querySelectorAll("details").forEach((d) => (d.open = true)));
        const split = await page.evaluate(() => {
          const RX = [/\d{4}[-‑]\d{2}/g, /\(\w+ \d{4}\)/g, /\d+(?:[.,]\d+)?[  ]km/g, /[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g];
          const out = [];
          const walk = document.createTreeWalker(document.querySelector("main"), NodeFilter.SHOW_TEXT);
          for (let n = walk.nextNode(); n; n = walk.nextNode()) {
            const el = n.parentElement;
            if (!el || el.closest(".visually-hidden, script, style") || !el.offsetParent) continue;
            for (const rx of RX) {
              for (const m of n.data.matchAll(rx)) {
                const r = document.createRange();
                r.setStart(n, m.index);
                r.setEnd(n, m.index + m[0].length);
                const tops = new Set([...r.getClientRects()].filter((x) => x.width > 1).map((x) => Math.round(x.top)));
                if (tops.size > 1) out.push(m[0]);
              }
            }
          }
          return out;
        });
        expect(split, path).toEqual([]);
      }
    });

    test("I5: the school Sources box is short when closed, and every source link opens it", async ({ page }) => {
      await page.goto(`/school/${SCHOOL}/`);
      const closed = await page.locator("#sources").evaluate((s) => s.getBoundingClientRect().height);
      expect(closed).toBeLessThan(600);
      expect(await page.locator("#sources details.src-box").getAttribute("open")).toBeNull();
      const ids = await page.evaluate(() => [...new Set([...document.querySelectorAll('a[href^="#src-"]')].map((a) => a.getAttribute("href")))]);
      expect(ids.length).toBeGreaterThan(5);
      for (const href of ids) expect(await page.locator(href).count(), `${href} has no row`).toBe(1);
      // clicking a source link opens the box and shows the row
      const first = page.locator(`main a[href="${ids[0]}"]`).first();
      await first.scrollIntoViewIfNeeded();
      await first.click();
      await expect(page.locator(ids[0])).toBeVisible();
      await expect(page.locator(ids[0])).toBeInViewport();
      // arriving with the address already pointing at a row works too
      await page.goto(`/school/${SCHOOL}/${ids[ids.length - 1]}`);
      await expect(page.locator(ids[ids.length - 1])).toBeVisible();
    });
  });
}

test("A1: on a phone the section tabs scroll, with an arrow to the rest", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`/school/${SCHOOL}/`);
  const nav = page.locator(".subnav");
  await expect(nav).toHaveClass(/is-overflowing/);
  const next = page.locator(".subnav-arrow.next");
  await expect(next).toBeVisible();
  await next.click();
  await expect(nav).toHaveClass(/can-prev/);
});

test("I5: every link to a source row has a row to land on", async ({ page }) => {
  for (const path of [`/school/${SCHOOL}/`, "/school/019186/", "/board/B66150/", "/fsa/L2E/", "/city/niagara-falls/", "/college/niagara-college/", "/university/brock-university/", `/fr/school/${SCHOOL}/`]) {
    await page.goto(path);
    const missing = await page.evaluate(() => [...new Set([...document.querySelectorAll('a[href^="#src-"]')].map((a) => a.getAttribute("href")))].filter((h) => !document.getElementById(h.slice(1))));
    expect(missing, path).toEqual([]);
  }
});

// Every page, its header and its footer share one column, so the logo and footer stay put from page to page.
// The map fills the window, but its header and footer use the column too. Playwright hides scrollbars, and a page too
// short to have one used to sit 7 px to the right, so this starts a browser that shows them.
const ONE_OF_EACH = [
  "/", "/about/", "/areas/", "/boards/", "/board/B66150/", "/cities/", "/city/niagara-falls/", "/college/algonquin-college/",
  "/colleges-universities/", "/colleges-universities/programs/", "/compare/", "/corrections/", "/data/", "/first-nation-schools/",
  "/for-first-nations/", "/for-school-boards/", "/fsa/K0A/", "/glossary/", "/guides/", "/guides/after-high-school/", "/map/",
  "/methodology/", "/postsecondary/", "/postsecondary/compare/", "/postsecondary/costs/", "/postsecondary/intakes/",
  "/postsecondary/shortlist/", "/private-schools/", "/school/456110/", "/search/", "/shortlist/", "/university/western-university/",
  "/whats-new/", "/404.html",
];
test("every page, header and footer share one column at every width", async ({ playwright, baseURL }) => {
  test.setTimeout(120_000);
  const browser = await playwright.chromium.launch({ ...(process.env.PW_CHROME && { executablePath: process.env.PW_CHROME }), ignoreDefaultArgs: ["--hide-scrollbars"] });
  try {
    const page = await (await browser.newContext({ baseURL, serviceWorkers: "block" })).newPage();
    await page.route("https://**", (r) => r.abort());
    const seen = {};
    for (const url of ONE_OF_EACH.flatMap((p) => [p, `/fr${p}`])) {
      expect((await page.goto(url)).status(), url).toBe(200);
      for (const [w, h] of [[390, 844], [1440, 900], [1920, 1080], [2560, 1440]]) {
        await page.setViewportSize({ width: w, height: h });
        const m = await page.evaluate(() => {
          const edges = (el) => {
            const r = el.getBoundingClientRect();
            const s = getComputedStyle(el);
            return [r.left + parseFloat(s.paddingLeft), r.right - parseFloat(s.paddingRight)].map((x) => Math.round(x * 2) / 2).join(" to ");
          };
          const columns = [...document.querySelectorAll("main .wrap")].filter((el) => el.getClientRects().length && !el.closest(".subnav") && !el.parentElement.closest(".wrap"));
          const de = document.documentElement;
          return {
            map: document.body.classList.contains("page-map"),
            columns: columns.length,
            edges: [...new Set([".site-header .wrap", ".site-footer .wrap"].map((q) => edges(document.querySelector(q))).concat(columns.map(edges)))],
            spill: de.scrollWidth > de.clientWidth,
          };
        });
        const where = `${url} at ${w} px`;
        if (!m.map) expect(m.columns, where).toBeGreaterThan(0);
        expect(m.edges, `${where}: header, page and footer line up`).toHaveLength(1);
        seen[w] ??= m.edges[0];
        expect(m.edges[0], `${where}: the same column as ${ONE_OF_EACH[0]}`).toBe(seen[w]);
        expect(m.spill, `${where}: no sideways scrolling`).toBe(false);
      }
    }
  } finally {
    await browser.close();
  }
});

test("the page width is set once for the whole site", () => {
  const dir = path.join(__dirname, "../../site/static/css");
  const set = fs.readdirSync(dir).filter((f) => f.endsWith(".css")).flatMap((f) => fs.readFileSync(path.join(dir, f), "utf8").match(/--wrap\s*:/g) || []);
  expect(set).toHaveLength(1);
});
