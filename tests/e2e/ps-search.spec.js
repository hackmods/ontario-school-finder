// The college and university search: everyday words, credentials, campus cities and small spelling mistakes (audit 4).
const { test, expect } = require("@playwright/test");

const PROGRAMS = "/colleges-universities/programs/";
const titles = (page) => page.locator("[data-pg-results] .t").allTextContents();

test.describe("Program search", () => {
  // each search failed in the December 21, 2026 audit; every result must be about what was asked
  for (const [q, about] of [
    ["psw", /personal support/i], ["hvac", /refrigerat|air condition|heating/i], ["software developer", /software|program|develop/i],
    ["police foundations", /polic|law enforcement|investigat/i], ["hairdresser", /hair|coiffure|salon/i], ["accountant", /account|comptab/i],
    ["photographer", /photo/i], ["truck driver", /truck|vehicle|heavy equipment/i], ["part time", /part-time/i],
    ["diploma nursing", /nurs/i], ["degree nursing", /nurs|infirm/i], ["ai", /artificial|a\.i\.|\bai\b/i], ["ece", /early child|petite enfance/i],
  ]) {
    test(`"${q}" finds programs about it`, async ({ page }) => {
      await page.goto(PROGRAMS + "?q=" + encodeURIComponent(q));
      await expect(page.locator("[data-pg-results] li").first()).toBeVisible();
      for (const row of await page.locator("[data-pg-results] li").allInnerTexts()) expect(row).toMatch(about);
      await expect(page.locator("[data-pg-note]")).toBeHidden();
    });
  }

  test("a credential word keeps that credential", async ({ page }) => {
    await page.goto(PROGRAMS + "?q=diploma+nursing");
    await expect(page.locator("[data-pg-results] li").first()).toBeVisible();
    for (const s of await page.locator("[data-pg-results] .s:not(.pg-intake)").allTextContents()) expect(s).toMatch(/ · (Advanced )?Diploma · /);
  });

  for (const [q, fixed, about] of [["nursng", "nursing", /nurs/i], ["buisness", "business", /business|affaires/i], ["electical", "electrical", /electric|électri/i], ["niagra nursing", "niagara nursing", /niagara/i]]) {
    test(`"${q}" says it is showing ${fixed}`, async ({ page }) => {
      await page.goto(PROGRAMS + "?q=" + encodeURIComponent(q));
      await expect(page.locator("[data-pg-note]")).toHaveText(`Nothing matches “${q}”. Showing results for “${fixed}”.`);
      for (const row of await page.locator("[data-pg-results] li").allInnerTexts()) expect(row).toMatch(about);
    });
  }

  test("a city keeps the colleges with a campus there, and says the program may be taught elsewhere", async ({ page }) => {
    const index = await (await page.request.get("/data/college-programs-index.json")).json();
    const there = new Set(index.colleges.filter((c) => c.c.includes("Toronto")).map((c) => c.id));
    await page.goto(PROGRAMS + "?q=toronto+nursing");
    await expect(page.locator("[data-pg-note]")).toHaveText("Colleges with a campus in Toronto. Ask the college which campus teaches the program.");
    const colleges = await page.locator("[data-pg-results] a").evaluateAll((els) => els.map((el) => el.dataset.college));
    expect(colleges.length).toBeGreaterThan(3);
    for (const id of colleges) expect(there.has(id)).toBe(true);
  });

  test("words that match nothing still say so, and generic words hide nothing", async ({ page }) => {
    await page.goto(PROGRAMS + "?q=zzzzqq");
    await expect(page.locator("[data-pg-count]")).toHaveText("No approved program matches that.");
    await page.goto(PROGRAMS);
    const all = await page.locator("[data-pg-count]").textContent();
    await page.fill("[data-pg-q]", "college programs");
    await expect(page.locator("[data-pg-count]")).toHaveText(all);
  });

  test("every title finds itself", async ({ page }) => {
    await page.goto(PROGRAMS);
    const lost = await page.evaluate(async () => {
      const { loadPrograms } = await import(performance.getEntriesByType("resource").find((r) => r.name.includes("/js/ps-programs.js")).name);
      const { rows, search } = await loadPrograms();
      return rows.filter((r, i) => i % 7 === 0 && !search(r.title).hits.includes(r)).map((r) => r.title);
    });
    expect(lost).toEqual([]);
  });

  test("French words find French and English titles", async ({ page }) => {
    await page.goto("/fr" + PROGRAMS + "?q=plombier");
    await expect(page.locator("[data-pg-results] li").first()).toBeVisible();
    for (const row of await page.locator("[data-pg-results] li").allInnerTexts()) expect(row).toMatch(/plumb|plomb/i);
    await page.fill("[data-pg-q]", "nursng");
    await expect(page.locator("[data-pg-note]")).toContainText("Voici les résultats pour « nursing »");
  });
});

test("University subjects understand everyday words and spelling", async ({ page }) => {
  await page.goto("/postsecondary/universities/subjects/");
  const seen = page.locator("[data-subject]:visible"); // the row names its field too, which can be why it matched
  for (const [q, about] of [["lawyer", /\blaw\b|legal/i], ["premed", /bio|health|medic/i], ["psycology", /psycho/i]]) {
    await page.locator("#subject-q").fill(q);
    await expect(seen.first()).toBeVisible();
    await expect.poll(async () => (await seen.allInnerTexts()).every((s) => about.test(s))).toBe(true);
  }
  await expect(page.locator("[data-filter-status]").first()).toContainText("Showing results for “psychology”");
  await page.goto("/postsecondary/universities/subjects/?q=nursing");
  await expect(page.locator("#subject-q")).toHaveValue("nursing");
  for (const s of await seen.allTextContents()) expect(s).toMatch(/nurs/i);
});

for (const [lang, heading] of [["", "College and university programs"], ["/fr", "Programmes collégiaux et universitaires"]]) {
  test("The site search offers programs when no school matches " + (lang || "en"), async ({ page }) => {
    await page.goto(lang + "/search/?q=nursing");
    const box = page.locator("[data-ps-results]");
    await expect(box.locator("h2")).toHaveText(heading);
    await expect(box.locator("h3")).toHaveCount(3); // college programs, university subjects, undergraduate programs
    await box.locator("li a").first().click();
    await expect(page).toHaveURL(new RegExp(lang + PROGRAMS));
    await expect(page.locator("[data-pg-results] li").first()).toBeVisible();
  });
}

test("A school search keeps its schools first and loads no program list before them", async ({ page }) => {
  const order = [];
  page.on("request", (r) => { if (/schools-index|college-programs-index/.test(r.url())) order.push(r.url().includes("college") ? "programs" : "schools"); });
  await page.goto("/search/?q=arts");
  await expect(page.locator("[data-ps-results]")).toContainText("approved college programs");
  await expect(page.locator("[data-ps-results] h2")).toHaveCount(0);
  if (order.includes("schools")) expect(order[0]).toBe("schools");
  await page.goto("/search/?q=toronto"); // a place alone is not a program
  await expect(page.locator("[data-count]")).toBeVisible();
  await expect(page.locator("[data-ps-results]")).toBeEmpty();
});

test("The search box suggests programs only when nothing else matches", async ({ page }) => {
  await page.goto("/search/");
  await page.locator("#sq").pressSequentially("hvac");
  const option = page.locator("#sq-list [role=option]").first();
  await expect(option).toContainText("approved college programs");
  await option.click();
  await expect(page).toHaveURL(/programs\/\?q=hvac/);
});
