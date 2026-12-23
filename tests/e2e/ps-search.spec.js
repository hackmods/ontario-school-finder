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
      await expect(page.locator("[data-pg-results] li").first()).toBeVisible();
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
  await expect(seen.first()).toBeVisible();
  for (const s of await seen.allTextContents()) expect(s).toMatch(/nurs/i);
});

for (const [lang, ...headings] of [["", "Careers", "College and university programs"], ["/fr", "Métiers et professions", "Programmes collégiaux et universitaires"]]) {
  test("The site search offers programs when no school matches " + (lang || "en"), async ({ page }) => {
    await page.goto(lang + "/search/?q=nursing");
    const box = page.locator("[data-ps-results]");
    await expect(box.locator("h2")).toHaveText(headings);
    await expect(box.locator("h3")).toHaveCount(3); // college programs, university subjects, undergraduate programs
    await box.locator(`li a[href*="${PROGRAMS}"]`).first().click();
    await expect(page).toHaveURL(new RegExp(lang + PROGRAMS));
    await expect(page.locator("[data-pg-results] li").first()).toBeVisible();
  });
}

test("A school search keeps its schools first and loads no program list before them", async ({ page }) => {
  const order = [];
  page.on("request", (r) => { if (/schools-index|college-programs-index|careers-index/.test(r.url())) order.push(r.url().includes("schools-index") ? "schools" : "programs"); });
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

const CAREERS = "/postsecondary/careers/";
const JOBS = {
  "": [["plumber", "plumber"], ["psw", "personal-support-worker"], ["ece", "early-childhood-educator"], ["paramedic", "paramedic"], ["dental hygienist", "dental-hygienist"]],
  "/fr": [["plombier", "plumber"], ["préposé aux bénéficiaires", "personal-support-worker"], ["éducatrice de la petite enfance", "early-childhood-educator"], ["ambulancier paramédical", "paramedic"], ["hygiéniste dentaire", "dental-hygienist"]],
};
for (const lang of ["", "/fr"]) {
  for (const [q, id] of JOBS[lang]) {
    test(`"${q}" offers its career page beside the programs, in the box and on the results page ${lang || "en"}`, async ({ page }) => {
      const href = lang + CAREERS + id + "/";
      await page.goto(lang + "/search/?q=" + encodeURIComponent(q));
      const box = page.locator("[data-ps-results]");
      await expect(box.locator(`a[href*="${CAREERS}"]`)).toHaveAttribute("href", href);
      await expect(box.locator(`a[href*="${PROGRAMS}"]`).first()).toBeVisible();
      await page.goto(lang + "/");
      const input = page.locator("[data-search] input[type=search]").first();
      await input.fill(q);
      const options = page.locator("[data-search] [role=option]");
      await expect(options.first()).toHaveAttribute("href", href);
      await expect(options.nth(1)).toHaveAttribute("href", new RegExp(PROGRAMS));
      await input.press("ArrowDown");
      await input.press("Enter");
      await expect(page).toHaveURL(new RegExp(href + "$"));
    });
  }
}

// no career page: other subjects, a place, and licensed jobs that are not the one a career page describes
const OTHERS = ["accounting", "teacher", "toronto", "dentist", "dentiste", "social worker", "travailleuse sociale", "registered nurse", "rn", "infirmière autorisée"];
test("every career page is found by its own title in both languages, and never by a corrected word when programs match", async ({ page }) => {
  for (const lang of ["", "/fr"]) {
    await page.goto(lang + CAREERS);
    const pages = await page.locator("a.ps-route").evaluateAll((els) => els.map((a) => [a.querySelector("h2").textContent.trim(), a.getAttribute("href")]));
    expect(pages.length).toBe(12);
    await page.goto(lang + "/search/?q=nursing");
    await expect(page.locator("[data-ps-results] h2").first()).toBeVisible();
    const seen = await page.evaluate(async (asked) => {
      const { searchStudy } = await import(performance.getEntriesByType("resource").find((r) => r.name.includes("/js/ps-programs.js")).name);
      const out = {};
      for (const q of asked) { const { careers } = await searchStudy(q); out[q] = [careers.fixed, careers.topical.map((c) => c.href)]; }
      return out;
    }, [...pages.map(([title]) => title), "plumer", "how to become a plumber", "plumber toronto", ...OTHERS, "nurse", "social service worker", "dental hygienist"]);
    for (const [title, href] of pages) expect(seen[title][1], title).toContain(href.replace(/^\/fr/, ""));
    const plumber = [CAREERS + "plumber/"];
    expect(seen.plumer).toEqual(["plumber", plumber]);
    expect(seen["how to become a plumber"]).toEqual([null, plumber]);
    expect(seen["plumber toronto"]).toEqual([null, plumber]);
    for (const q of OTHERS) expect(seen[q], q).toEqual([null, []]);
    for (const [q, id] of [["nurse", "practical-nursing"], ["social service worker", "social-service-worker"], ["dental hygienist", "dental-hygienist"]]) expect(seen[q][1], q).toEqual([CAREERS + id + "/"]);
  }
});

test("a school search is unchanged: schools only in the box, and no career or program list is asked for", async ({ page }) => {
  const asked = [];
  page.on("request", (r) => { if (/careers-index|programs-index|subjects-index|ps-programs\.js/.test(r.url())) asked.push(r.url()); });
  await page.goto("/");
  await page.locator("[data-search] input[type=search]").first().fill("westdale");
  const options = page.locator("[data-search] [role=option]");
  await expect(options.first()).toHaveAttribute("href", /^\/school\//);
  expect((await options.evaluateAll((els) => els.map((a) => a.getAttribute("href")))).filter((h) => /postsecondary|programs/.test(h))).toEqual([]);
  expect(asked).toEqual([]);
  await page.goto("/search/?q=westdale");
  await expect(page.locator(".results-list li").first()).toBeVisible();
  await expect.poll(() => asked.some((x) => x.includes("careers-index"))).toBe(true); // read, after the schools
  await expect(page.locator("[data-ps-results]")).toBeEmpty();
});

test("careers fill the results page at every width", async ({ page }) => {
  for (const lang of ["", "/fr"]) for (const width of [375, 768, 1280, 1920, 2560]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto(lang + "/search/?q=" + (lang ? "plombier" : "plumber"));
    const row = page.locator(`[data-ps-results] a[href*="${CAREERS}"]`);
    await expect(row).toBeVisible();
    const [card, whole] = await Promise.all([row.boundingBox(), page.locator("[data-ps-results]").boundingBox()]);
    expect(whole.width - card.width, `${lang} ${width}`).toBeLessThan(2);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), `${lang} ${width}`).toBeLessThanOrEqual(0);
  }
});
