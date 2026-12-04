// Slow, network-dependent: every source link on a school page answers HTTP 200, and every link in the First
// Nation records still exists.
// Run with: SLOW=1 npx playwright test tests/e2e/links.slow.spec.js
const fs = require("fs");
const path = require("path");
const { test, expect } = require("@playwright/test");

test.skip(!process.env.SLOW, "set SLOW=1 to check external source links");

// The Ministry's School Information Finder pages sit behind a bot wall, so they are not fetched here.
const SKIP = [/app\.edu\.gov\.on\.ca/];

test("source links on a school page return 200", async ({ page, request }) => {
  test.setTimeout(240_000);
  await page.goto("/school/019186/");
  const hrefs = await page.locator("#sources a[href^='https://']").evaluateAll((as) => [...new Set(as.map((a) => a.href))]);
  expect(hrefs.length).toBeGreaterThan(3);
  const bad = [];
  for (const href of hrefs) {
    if (SKIP.some((re) => re.test(href))) continue;
    const r = await request.get(href, { timeout: 60_000, maxRedirects: 5, headers: { "User-Agent": "ontario-school-finder-linkcheck/1.0" } });
    if (r.status() !== 200) bad.push(`${r.status()} ${href}`);
  }
  expect(bad).toEqual([]);
});

// Every link in the First Nation records (school sites, operators, sources, pin readers) still exists.
// Research agents cite pages they only saw in search results, and community sites move, so run this after any
// research pass. Only "gone" fails (404, 410, no answer at all): several of these sites put scripts behind a
// bot check (403, 202, 429), and those are listed as notes on the test instead.
const CHECKER = "Mozilla/5.0 (compatible; ontario-school-finder-linkcheck/1.0)";
const BROWSER = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36";
test("every link in the First Nation records still exists", async ({ request }) => {
  test.setTimeout(600_000);
  const records = JSON.parse(fs.readFileSync(path.join(__dirname, "../../site/first-nation/schools.json"), "utf8"));
  const where = new Map();
  (function walk(v, at) {
    if (typeof v === "string") {
      if (/^https?:\/\//.test(v)) where.set(v, [...(where.get(v) || []), at]);
    } else if (Array.isArray(v)) v.forEach((x, i) => walk(x, `${at}[${i}]`));
    else if (v && typeof v === "object") for (const [k, x] of Object.entries(v)) walk(x, at ? `${at}.${k}` : k);
  })(records, "");
  const urls = [...where.keys()];
  expect(urls.length).toBeGreaterThan(100);
  const gone = [];
  const walled = [];
  let next = 0;
  await Promise.all(Array.from({ length: 8 }, async () => {
    while (next < urls.length) {
      const url = urls[next++];
      const label = `${url} (${where.get(url)[0]})`;
      // Ask as a link checker first. Some community sites drop the connection for anything but a browser, so
      // a dropped connection is asked again as a browser before it counts as gone.
      let status = null;
      let error = null;
      for (const agent of [CHECKER, BROWSER]) {
        try {
          status = (await request.get(url, { timeout: 60_000, maxRedirects: 5, headers: { "User-Agent": agent } })).status();
          if (agent === BROWSER) walled.push(`answers browsers only ${label}`);
          break;
        } catch (e) {
          error = String(e.message).split("\n")[0];
        }
      }
      if (status === null) gone.push(`no answer (${error}) ${label}`);
      else if ([404, 410].includes(status)) gone.push(`${status} ${label}`);
      else if (status !== 200) walled.push(`${status} ${label}`);
    }
  }));
  for (const w of walled.sort()) test.info().annotations.push({ type: "not 200, check by hand", description: w });
  expect(gone.sort()).toEqual([]);
});
