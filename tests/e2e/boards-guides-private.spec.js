// Board tools, schools like this one, print, guides, the board-facing pages and the private school directory.
const { test, expect } = require("@playwright/test");

function watch(page) {
  const errors = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(String(e)));
  return errors;
}
const noSpill = (page) => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth);

test.describe("board page: schools in a table", () => {
  test("opens A to Z, sorts by a column with missing figures last, and offers the same rows as a CSV", async ({ page }) => {
    const errors = watch(page);
    await page.goto("/board/B66036/#table"); // the table sits behind "Show the table" (audit A11); its link opens it
    const table = page.locator("#table table").first();
    const names = () => table.locator("tbody th").allTextContents();
    const first = await names();
    expect(first).toEqual([...first].sort((a, b) => a.localeCompare(b, "en", { sensitivity: "base", numeric: true })));
    // sort by students: a number column starts with the largest
    await table.locator("thead th", { hasText: "Students" }).locator("button").click();
    await expect(table.locator("thead th", { hasText: "Students" })).toHaveAttribute("aria-sort", "descending");
    const students = await table.locator("tbody tr").evaluateAll((rows) => rows.map((r) => r.cells[3].dataset.v));
    const filled = students.filter((v) => v !== "").map(Number);
    expect(filled).toEqual([...filled].sort((a, b) => b - a));
    expect(students.slice(filled.length).every((v) => v === "")).toBe(true); // no figure: always last
    // every school is still there after sorting
    expect((await names()).length).toBe(first.length);
    // the CSV has one row per school plus the header, and the same first school
    const href = await page.locator("[data-board-csv]").getAttribute("href");
    expect(href).toMatch(/^\/data\/downloads\/boards\/B66036\.csv\?v=/);
    const csv = (await (await page.request.get(href)).text()).replace(/^﻿/, "").trim().split("\n");
    expect(csv[0]).toContain("school_number,school,board,level");
    const rows = await page.locator("#table tbody tr").count();
    expect(csv.length).toBe(rows + 1);
    expect(errors).toEqual([]);
  });

  test("space in the board's buildings says how many schools the figure covers", async ({ page }) => {
    await page.goto("/board/B66036/");
    await expect(page.locator("#space")).toContainText(/For the \d+ of \d+ schools/);
    await expect(page.locator("#space")).toContainText("not the number of open seats");
    // a board with no capacities shows no roll-up and no capacity columns
    await page.goto("/board/B66133/");
    if (!(await page.locator("#space").count())) await expect(page.locator("#table thead")).not.toContainText("Capacity");
  });

  test("the table scrolls inside its own box on a phone", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/board/B66036/");
    expect(await noSpill(page)).toBe(true);
  });
});

test.describe("schools like this one", () => {
  test("a short A to Z list of similar schools, with a one-tap Compare, and the method is explained", async ({ page }) => {
    await page.goto("/school/000078/");
    const sec = page.locator("#similar");
    await expect(sec).toContainText("not a ranking");
    const names = await sec.locator(".tiles .t").allTextContents();
    expect(names.length).toBeGreaterThanOrEqual(3);
    expect(names.length).toBeLessThanOrEqual(5);
    expect(names).toEqual([...names].sort((a, b) => a.localeCompare(b, "en", { sensitivity: "base" })));
    const href = await sec.locator("[data-compare-similar]").getAttribute("href");
    expect(href).toMatch(/^\/compare\/\?ids=000078(,\d{6}){3,5}$/);
    await page.goto("/methodology/");
    await expect(page.locator("#similar")).toBeVisible();
    await expect(page.locator(".doc-main")).toContainText("Results are never used to pick them");
  });
});

test.describe("printing a school page", () => {
  test("prints as a short summary (it was 31 pages) with a line saying where it came from", async ({ page, browserName }) => {
    test.skip(browserName !== "chromium", "PDF output is Chromium only");
    await page.goto("/school/000078/");
    const pdf = await page.pdf({ format: "Letter" });
    const pages = (pdf.toString("latin1").match(/\/Type\s*\/Page[^s]/g) || []).length;
    expect(pages).toBeLessThanOrEqual(4);
    await page.emulateMedia({ media: "print" });
    await expect(page.locator(".print-foot")).toContainText("ontarioschoolfinder.ca/school/000078/");
    await expect(page.locator("#questions")).toBeHidden();
    await expect(page.locator("#experience .sq-ref").first()).toBeVisible(); // board and Ontario figures print as numbers
  });
});

test.describe("guides", () => {
  test("the index lists nine guides and each has its sources", async ({ page }) => {
    const errors = watch(page);
    await page.goto("/guides/");
    await expect(page.locator("a.guide-card")).toHaveCount(10);
    await page.goto("/guides/reading-eqao-results/");
    await expect(page.locator("h1")).toHaveText("How to read EQAO results");
    await expect(page.locator(".guide-sources a").first()).toHaveAttribute("href", /^https:\/\/www\.eqao\.com\//);
    await page.goto("/guides/comparing-schools-without-rankings/");
    await expect(page.locator(".doc-main")).toContainText("does not rank schools");
    expect(errors).toEqual([]);
  });

  test("French Immersion by board: a row per board with its entry grade and the board's own page", async ({ page }) => {
    await page.goto("/guides/french-immersion-by-board/");
    const rows = page.locator("#table ~ .table-wrap tbody tr, .table-wrap tbody tr");
    expect(await rows.count()).toBeGreaterThan(20);
    const halton = page.locator("tbody tr", { hasText: "Halton DSB" });
    await expect(halton.locator("td").first()).toContainText("Grade 2");
    await expect(halton.locator("td a")).toHaveAttribute("href", /^https:\/\/www\.hdsb\.ca\//);
    await expect(page.locator("#not-read ~ .cols").last()).toContainText("Toronto DSB");
  });

  test("AP and IB schools: by board, private schools apart, offering not results, both sources linked", async ({ page }) => {
    const errors = watch(page);
    await page.goto("/guides/ap-ib-schools/");
    await expect(page.locator("h1")).toHaveText("Advanced Placement and IB schools");
    await expect(page.locator("section:has(#what)")).toContainText("not a results measure");
    await expect(page.locator(".stat-strip b").first()).toHaveText(/^\d+$/);
    const pubTable = page.locator('table[data-apib="public"]');
    const pub = pubTable.locator("tbody tr");
    expect(await pub.count()).toBeGreaterThan(80);
    const reding = pub.filter({ hasText: "Bishop Paul Francis Reding" });
    await expect(reding).toContainText("Halton CDSB");
    await expect(reding).toContainText("Capstone");
    await expect(reding.locator("th a")).toHaveAttribute("href", "/school/689726/");
    await expect(pub.filter({ hasText: "Christ the King Separate School" })).toContainText("Primary Years");
    const priv = page.locator('table[data-apib="private"] tbody tr');
    // two rows mention MacLachlan College (the college and its lower school): take the one linked to 665698
    const maclachlan = priv.filter({ has: page.locator('a[href="/private-school/665698/"]') });
    await expect(maclachlan.locator(".badge")).toHaveText(["Primary Years", "Middle Years"]);
    await expect(page.locator(".guide-sources a").first()).toHaveAttribute("href", "https://apcourseaudit.inflexion.org/ledger/");
    await expect(page.locator(".guide-sources a").nth(1)).toHaveAttribute("href", "https://www.ibschoolsofontario.ca/schools/");
    // dates read the way the rest of the site writes them, not as ISO
    await expect(page.locator(".guide-sources li").first()).toContainText(/read on [A-Z][a-z]+ \d{1,2}, \d{4}\./);
    await expect(page.locator(".apib-lists").first()).toContainText(/read on [A-Z][a-z]+ \d{1,2}, \d{4}/);
    // sorting by AP courses puts the most first
    await pubTable.getByRole("button", { name: /AP courses/ }).click();
    const first = Number((await pub.first().locator("td").nth(2).innerText()).match(/^\d+/)?.[0]);
    expect(first).toBeGreaterThan(15);
    // one box filters both tables by name, board or town; the chips narrow to AP or IB
    const total = await pub.count();
    await page.fill("[data-filter-input]", "Reding");
    await expect(pub.filter({ visible: true })).toHaveCount(1);
    await expect(page.locator("#private")).toBeHidden(); // no private school matches: its table steps aside
    await expect(page.locator("[data-filter-status]")).toContainText("Showing 1 of");
    await page.fill("[data-filter-input]", "");
    await page.locator("[data-filter-chips] button", { hasText: /^IB$/ }).click();
    const ib = await pub.filter({ visible: true }).count();
    expect(ib).toBeGreaterThan(20);
    expect(ib).toBeLessThan(total);
    await expect(pub.filter({ visible: true }).filter({ hasText: "Christ the King Separate School" })).toHaveCount(1);
    // the end of the page: the map opens on one program, and the other guides follow
    await expect(page.locator('a[href="/map/?prog=ap"]')).toBeVisible();
    await expect(page.locator(".guide-more a.guide-card")).toHaveCount(9);  // the other nine guides, "After high school" included
    expect(await noSpill(page)).toBe(true);
    // phones: each school is a short card, the first 12 shown with a button for the rest; filtering searches them all
    await page.setViewportSize({ width: 390, height: 844 });
    await page.reload();
    await expect(pub.filter({ visible: true })).toHaveCount(12);
    expect(await noSpill(page)).toBe(true);
    await page.fill("[data-filter-input]", "Reding");
    await expect(pub.filter({ visible: true })).toHaveCount(1);
    await page.fill("[data-filter-input]", "");
    await page.locator("[data-filter-more]").first().click();
    await expect(pub.filter({ visible: true })).toHaveCount(total);
    await expect(pub.nth(12).locator("th a")).toBeFocused(); // the keyboard lands on the first row it revealed
    await page.setViewportSize({ width: 1280, height: 720 });
    await page.goto("/map/?prog=ap");
    await expect(page.locator('[data-prog="ap"]')).toHaveAttribute("aria-pressed", "true");
    await expect(page.locator("[data-map-count]")).toContainText("Advanced Placement");
    await page.goto("/fr/guides/ap-ib-schools/");
    await expect(page.locator("html")).toHaveAttribute("lang", /^fr/);
    await expect(page.locator("h1")).not.toHaveText("Advanced Placement and IB schools");
    expect(await (await page.request.get("/sitemaps/pages-en.xml")).text()).toContain("/guides/ap-ib-schools/</loc>");
    expect(errors).toEqual([]);
  });
});

test.describe("for school boards, what's new", () => {
  test("both pages exist, are linked from the footer, and a board page points to the board-facing page", async ({ page }) => {
    await page.goto("/for-school-boards/");
    await expect(page.locator("h1")).toHaveText("For school boards");
    for (const id of ["sources", "correct", "boundaries", "send", "cite", "remove"]) await expect(page.locator(`#${id}`)).toBeVisible();
    await expect(page.locator(".cite-box")).toContainText("Ontario School Finder");
    await page.goto("/whats-new/");
    expect(await page.locator(".news-item").count()).toBeGreaterThanOrEqual(8);
    const dates = await page.locator(".news-item time").evaluateAll((els) => els.map((e) => e.getAttribute("datetime")));
    expect(dates).toEqual([...dates].sort().reverse()); // newest first
    await page.goto("/");
    await expect(page.locator('.site-footer a[href="/for-school-boards/"]')).toBeVisible();
    await expect(page.locator('.site-footer a[href="/whats-new/"]')).toBeVisible();
    await page.goto("/board/B66036/#table");
    await expect(page.locator('#table a[href="/for-school-boards/"]')).toBeVisible();
  });
});

test.describe("private schools: a directory, kept apart", () => {
  test("a private school page says what it is, shows no results and links to the public schools nearby", async ({ page }) => {
    const errors = watch(page);
    await page.goto("/private-school/882408/");
    await expect(page.locator(".head-meta")).toContainText("Private school");
    await expect(page.locator(".note").first()).toContainText("directory listing, not a profile");
    await expect(page.locator(".note").first()).toContainText("never compares them");
    const main = page.locator("main");
    await expect(main).not.toContainText("EQAO results");
    await expect(main).not.toContainText("Ontario median");
    await expect(page.locator("[data-compare-add], [data-compare]")).toHaveCount(0); // never offered to Compare
    await expect(page.locator('#nearby a[href="/city/mississauga/"]')).toBeVisible();
    await expect(page.locator("#sources")).toContainText("Open Government Licence");
    expect(errors).toEqual([]);
  });

  test("city and postal-area pages list them in their own labelled section, after the public schools", async ({ page }) => {
    await page.goto("/city/oakville/");
    const priv = page.locator("#private");
    await expect(priv).toContainText("not part of any figure or comparison");
    expect(await priv.locator(".tiles a").count()).toBeGreaterThan(5);
    await expect(priv.locator(".tiles a").first()).toHaveAttribute("href", /^\/private-school\/\d{6}\/$/);
    // the public counts at the top don't include them
    const total = Number((await page.locator("[data-city-summary]").textContent()).match(/(\d+) publicly funded/)[1]);
    expect(await page.locator("#schools [data-filter-item]").count()).toBe(total);
    expect(await page.locator("#schools a[href^='/private-school/']").count()).toBe(0);
    await page.goto("/fsa/L6H/");
    if (await page.locator("#private").count()) await expect(page.locator("#private")).toContainText("Private schools");
  });

  test("a private school with AP or IB lists them, with the list each came from", async ({ page }) => {
    await page.goto("/private-school/665698/"); // MacLachlan College Lower School, Oakville
    await expect(page.locator(".facts")).toContainText("Primary Years, Middle Years");
    await expect(page.locator('.facts a[href="https://www.ibschoolsofontario.ca/schools/"]')).toHaveCount(1);
    await expect(page.locator("#sources h2")).toHaveText("Sources");
    await expect(page.locator("#sources")).toContainText(/IB Schools of Ontario member list, read on \d{4}-\d\d-\d\d/);
    await page.goto("/private-school/665266/");
    await expect(page.locator("main")).toContainText(/\d+ authorized courses in 2026-27/);
    await expect(page.locator('.facts a[href="https://apcourseaudit.inflexion.org/ledger/"]')).toHaveCount(1);
    await expect(page.locator("#sources")).toContainText(/AP Course Ledger, College Board: authorized AP courses for 2026-27, read on/);
    await page.goto("/private-school/882408/"); // no AP or IB: one source
    await expect(page.locator("#sources h2")).toHaveText("Source");
  });

  test("the directory lists places first and finds a school by name; search and Compare never include private schools", async ({ page }) => {
    await page.goto("/private-schools/");
    await expect(page.locator(".note").first()).toContainText("Test results, enrolment, class sizes");
    await expect(page.locator('.note a[href="/guides/ap-ib-schools/#private"]')).toHaveCount(1);
    await expect(page.locator("[data-filter-reveal]")).toBeHidden();
    await page.fill("[data-filter-input]", "3sixty");
    await expect(page.locator("[data-filter-item]:visible")).toHaveCount(1);
    await expect(page.locator("[data-filter-item]:visible a")).toHaveAttribute("href", "/private-school/882408/");
    const index = await (await page.request.get("/data/schools-index.json")).json();
    expect(index.some((r) => r.id === "882408")).toBe(false);
    expect(await (await page.request.get("/sitemaps/private-schools-en.xml")).text()).toContain("/private-school/882408/</loc>");
    expect(await (await page.request.get("/sitemaps/pages-en.xml")).text()).toContain("/guides/reading-eqao-results/</loc>");
  });

  test("phone: private, guide and board-facing pages don't spill sideways", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    for (const url of ["/private-school/882408/", "/private-schools/", "/guides/", "/guides/french-immersion-by-board/", "/guides/ap-ib-schools/", "/for-school-boards/", "/whats-new/", "/fr/private-school/882408/", "/fr/for-school-boards/"]) {
      await page.goto(url);
      expect(await noSpill(page), url).toBe(true);
    }
  });
});

test.describe("the new pages can be found", () => {
  test("home, About, Corrections, Data, Compare and school pages link to them; How it works names the private school source", async ({ page }) => {
    await page.goto("/");
    for (const href of ["/cities/", "/guides/", "/private-schools/", "/for-school-boards/"]) await expect(page.locator(`main .more-ways a[href="${href}"]`)).toBeVisible();
    await expect(page.locator('main a[href="/guides/reading-eqao-results/"]')).toBeVisible();
    await page.goto("/about/");
    await expect(page.locator('main a[href="/for-school-boards/"]')).toBeVisible();
    await page.goto("/corrections/");
    await expect(page.locator('main a[href="/for-school-boards/"]')).toBeVisible();
    await expect(page.locator("#programs")).toContainText("renews them with the College Board");
    await page.goto("/data/");
    await expect(page.locator("main")).toContainText("its own CSV download");
    await page.goto("/compare/");
    await expect(page.locator('main a[href="/guides/comparing-schools-without-rankings/"]')).toBeVisible();
    await page.goto("/school/000078/");
    await expect(page.locator('#results a[href="/guides/reading-eqao-results/"]')).toBeVisible();
    await expect(page.locator('#programs a[href="/guides/french-immersion-by-board/"]')).toBeVisible();
    await page.goto("/methodology/");
    await expect(page.locator("#private")).toBeVisible();
    await expect(page.locator(".doc-main")).toContainText("Private school contact information");
    await page.goto("/whats-new/");
    await expect(page.locator(".news")).toContainText("Private school directory");
  });

  test("a private school with no address still points somewhere useful", async ({ page }) => {
    await page.goto("/private-school/883027/");
    await expect(page.locator("main")).toContainText("No map");
    await expect(page.locator('#nearby a[href="/cities/"]')).toBeVisible();
  });
});
