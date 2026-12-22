const { test, expect } = require("@playwright/test");
const file = require("../../site/data/university-subjects.json");
const { institutions } = require("../../site/data/post-secondary.json");

const root = "/postsecondary/universities/subjects/";
const fieldPage = (code) => `/postsecondary/universities/fields/${code}/`;
const codes = Object.keys(file.subjects);
const counted = (row) => ["undergraduate", "graduate"].some((level) => row[level]?.n > 0);
const shared = codes.filter((code) => file.subjects[code].rows.filter(counted).length > 1);
const single = codes.filter((code) => !shared.includes(code));
const page1 = (code) => root + code.replace(".", "-") + "/";
const ids = (cards, name) => cards.evaluateAll((els, name) => els.map((el) => el.getAttribute(name)).sort(), name);
const digits = (text) => text.replace(/[\s,]/g, "");

for (const lang of ["", "/fr"]) {
  const name = lang || "en";
  const key = lang ? "fr" : "en";

  test("Subject directory finds a subject by either language, code and field " + name, async ({ page }) => {
    await page.goto(lang + root);
    const rows = page.locator("[data-subject]");
    await expect(rows).toHaveCount(codes.length);
    await expect(page.locator("main .lede")).toContainText(file.year);
    const electrical = page.locator('[data-subject="14.1001"]');
    for (const query of [file.subjects["14.1001"].en, "genie electrique et electronique", "14.1001"]) {
      await page.locator("#subject-q").fill(query);
      await expect(electrical).toBeVisible();
      await expect(page.locator('[data-subject="52.0301"]')).toBeHidden();
    }
    // a field's name finds every subject in it
    const field = institutions.find((i) => i.detail).detail.fields.find((f) => f.code === "14");
    await page.locator("#subject-q").fill(field[key]);
    await expect(page.locator('[data-subject^="14."]:visible')).toHaveCount(codes.filter((c) => c.startsWith("14.")).length);
    await page.locator("#subject-q").fill("14.1001");
    await expect(page.locator("[data-subject]:visible")).toHaveCount(1);
    await electrical.locator("a").click();
    await expect(page).toHaveURL(new RegExp(lang + page1("14.1001") + "$"));
    await expect(page.locator("h1")).toHaveText(file.subjects["14.1001"][key]);
  });

  test("Directory rows link to a page or to the one university, A to Z " + name, async ({ page }) => {
    await page.goto(lang + root);
    const rows = await page.locator("[data-subject]").evaluateAll((els) => els.map((el) => ({
      code: el.dataset.subject, href: el.querySelector("a").getAttribute("href"), title: el.querySelector(".t").textContent.trim(),
    })));
    const hrefs = Object.fromEntries(rows.map((r) => [r.code, r.href]));
    for (const code of shared) expect(hrefs[code]).toBe(lang + page1(code));
    for (const code of single) {
      const uni = file.subjects[code].rows.find(counted).id;
      expect(hrefs[code]).toBe(`${lang}/university/${uni}/#study`);
    }
    const plain = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/œ/g, "oe");
    const titles = rows.map((r) => plain(r.title));
    expect(titles).toEqual([...titles].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0)));
  });

  test("A subject page lists its universities by level, and those elsewhere in the field " + name, async ({ page }) => {
    await page.goto(lang + page1("14.1001"));
    const { rows } = file.subjects["14.1001"];
    for (const level of ["undergraduate", "graduate"]) {
      const cards = page.locator(`#${level} [data-subject-university]`);
      expect(await ids(cards, "data-subject-university")).toEqual(rows.filter((r) => r[level]).map((r) => r.id).sort());
      for (const row of rows.filter((r) => r[level])) {
        const text = digits(await page.locator(`#${level} [data-subject-university="${row.id}"] .tnum`).innerText());
        expect(text).toContain(file.year);
        if (row[level].n === null) expect(text).toMatch(/^(Fewerthan10|Moinsde10)/);
        else expect(text.startsWith(String(row[level].n))).toBe(true);
      }
    }
    expect(await page.locator("[data-level]").evaluateAll((els) => els.map((el) => el.dataset.level))).toEqual(["undergraduate", "graduate"]);
    // the University of Toronto reports 14.4701, so it must appear here as teaching elsewhere in the field
    const missing = file.fields["14"].map((r) => r.id).filter((id) => !rows.some((r) => r.id === id)).sort();
    expect(missing).toContain("university-of-toronto");
    expect(await ids(page.locator("[data-elsewhere]"), "data-elsewhere")).toEqual(missing);
    await expect(page.locator('[data-elsewhere="university-of-toronto"]')).toContainText(file.subjects["14.4701"][key]);
    await expect(page.locator(`main a[href="${lang}${fieldPage("14")}"]`).first()).toBeVisible();
  });

  test("Field levels filter the cards and their counts " + name, async ({ page }) => {
    // a slow dictionary once let the starting chip be pressed before filter.js listened
    await page.route("**/i18n-fr.js*", async (route) => { await new Promise((done) => setTimeout(done, 400)); await route.continue(); });
    await page.goto(lang + fieldPage("14"));
    const published = institutions.filter((i) => i.type === "university" && i.detail?.fields.some((f) => f.code === "14" && f.n > 0)).map((i) => i.id);
    const rows = file.fields["14"].filter((r) => published.includes(r.id));
    const chip = (value) => page.locator(`[data-level-chips] button[data-value="${value}"]`);
    for (const level of ["undergraduate", "graduate"]) {
      if (level === "graduate") await chip(level).click(); // the page starts on undergraduate
      await expect(chip(level)).toHaveAttribute("aria-pressed", "true");
      const with_ = rows.filter((r) => r[level]);
      await expect(page.locator("[data-university]:visible")).toHaveCount(with_.length);
      for (const row of with_) {
        const shown = page.locator(`[data-university="${row.id}"] [data-level-count]:visible`);
        await expect(shown).toHaveCount(1);
        if (row[level].n) expect(digits(await shown.innerText())).toContain(String(row[level].n));
      }
    }
    await chip("").click();
    await expect(page.locator("[data-university]:visible")).toHaveCount(published.length);
    await expect(page.locator('[data-university] [data-level-count=""]:visible')).toHaveCount(published.length);
    expect(await ids(page.locator("#field-subjects [data-subject]"), "data-subject")).toEqual(codes.filter((c) => c.startsWith("14.")).sort());
  });

  test("Medical residencies have one count and no study level " + name, async ({ page }) => {
    for (const code of ["60", "61"]) {
      await page.goto(lang + fieldPage(code));
      await expect(page.locator("[data-university]").first()).toBeVisible();
      await expect(page.locator("[data-level-chips]")).toHaveCount(0);
      const main = await page.locator("main").innerText();
      expect(main).not.toMatch(lang ? /premier cycle/i : /undergraduate/i);
      for (const row of file.fields[code].filter((r) => r.residents.n)) {
        const text = await page.locator(`[data-university="${row.id}"] .tnum`).innerText();
        expect(digits(text)).toContain(String(row.residents.n));
        expect(text).toMatch(lang ? /résidents/ : /residents and fellows/);
      }
      const specialties = Object.keys(file.residencies).filter((c) => c.startsWith(code + "."));
      await expect(page.locator("[data-specialty]")).toHaveCount(specialties.length);
    }
    await page.goto(lang + root);
    await expect(page.locator('[data-subject^="60."], [data-subject^="61."]')).toHaveCount(0);
  });

  test("Site search opens an affiliated college in its university's campuses " + name, async ({ page }) => {
    await page.goto(lang + "/");
    const western = institutions.find((i) => i.id === "western-university");
    const box = page.locator("main [data-search] input[type=search]").first();
    const hit = page.locator(`main [role=option][href="${lang}/university/western-university/#campuses"]`);
    for (const query of ["Huron", "Huron University College", "King's University College"]) {
      await box.fill(query);
      await expect(hit).toHaveCount(1);
      await expect(hit).toContainText(query);
      await expect(hit).toContainText((lang && western.name_fr) || western.name);
    }
    await box.fill("Brescia University");
    await expect(page.locator("main .suggest [role=option], main .suggest .empty").first()).toBeVisible();
    await expect(hit).toHaveCount(0);
    await box.fill("Huron University College");
    await hit.click();
    await expect(page.locator("#campuses")).toContainText("Huron University College");
  });

  test("Subject pages read without scripts " + name, async ({ browser, baseURL }) => {
    const page = await browser.newPage({ javaScriptEnabled: false, baseURL });
    await page.goto(lang + "/postsecondary/");
    await page.locator(`main a[href="${lang}${root}"]`).click();
    await expect(page.locator("[data-subject]:visible")).toHaveCount(codes.length);
    await expect(page.locator("#subject-q")).toBeHidden();
    await page.locator('[data-subject="14.1001"] a').click();
    await expect(page.locator("#graduate [data-subject-university]").first()).toBeVisible();
    await page.goto(lang + fieldPage("14"));
    await expect(page.locator("[data-level-chips]")).toBeHidden();
    const row = file.fields["14"].find((r) => r.undergraduate?.n && r.graduate?.n);
    for (const level of ["undergraduate", "graduate"]) {
      const count = page.locator(`[data-university="${row.id}"] [data-level-count="${level}"]`);
      await expect(count).toBeVisible();
      expect(digits(await count.innerText())).toContain(String(row[level].n));
    }
    await page.close();
  });

  test("Subject pages fit every width " + name, async ({ page }) => {
    const largest = shared.reduce((a, b) => (file.subjects[b].rows.length > file.subjects[a].rows.length ? b : a));
    for (const path of [root, page1(largest), page1("14.1001"), fieldPage("51"), fieldPage("61")]) {
      await page.goto(lang + path);
      await page.evaluate(() => document.fonts.ready);
      for (const colorScheme of ["light", "dark"]) {
        await page.emulateMedia({ colorScheme });
        for (const width of [320, 375, 768, 1280, 1920]) {
          await page.setViewportSize({ width, height: 830 });
          const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
          expect(overflow, `${path} at ${width} ${colorScheme}`).toBeLessThanOrEqual(1);
        }
      }
    }
  });
}

test("A phone shows the first subjects until the list is opened", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 830 });
  await page.goto(root);
  const visible = page.locator("[data-subject]:visible");
  await expect.poll(() => visible.count()).toBeLessThan(codes.length / 2); // the list is cut once filter.js has loaded
  await page.locator("[data-filter-more]").click();
  await expect(visible).toHaveCount(codes.length);
});

test("A shortlist link shows its university even when it has no undergraduates", async ({ page }) => {
  const [field, row] = Object.entries(file.fields).flatMap(([code, rows]) =>
    rows.some((r) => r.undergraduate?.n) ? rows.filter((r) => !r.undergraduate && r.graduate?.n).map((r) => [code, r]) : [])[0];
  const saved = await (await page.request.get("/data/ps-saved.json")).json();
  const { path } = saved[`field:university-${field}@${row.id}`];
  expect(path).toBe(`${fieldPage(field)}#${row.id}`);
  await page.goto(path);
  await expect(page.locator("#" + row.id)).toBeInViewport();
});

test("A field left out of the subjects file keeps its page and one total", async ({ page }) => {
  // college preparation (53) is not a university subject, but the enrolment file still counts students in it
  expect(file.fields["53"]).toBeUndefined();
  const inField = institutions.filter((i) => i.type === "university" && i.detail?.fields.some((f) => f.code === "53" && f.n > 0));
  expect(inField.length).toBeGreaterThan(0);
  await page.goto(fieldPage("53"));
  await expect(page.locator("[data-university]:visible")).toHaveCount(inField.length);
  for (const uni of inField) {
    const { n } = uni.detail.fields.find((f) => f.code === "53");
    expect(digits(await page.locator(`[data-university="${uni.id}"] .tnum`).innerText())).toContain(String(n));
  }
  await expect(page.locator("[data-level-chips], #field-subjects")).toHaveCount(0);
});

test("A field with no undergraduates starts on all students", async ({ page }) => {
  const code = Object.keys(file.fields).find((c) => file.fields[c].some((r) => r.graduate?.n) && !file.fields[c].some((r) => r.undergraduate));
  await page.goto(fieldPage(code));
  await expect(page.locator('[data-level-chips] button[aria-pressed="true"]')).toHaveAttribute("data-value", "");
  await expect(page.locator("[data-university]:visible")).not.toHaveCount(0);
});

test("several hidden counts together read as not published, never as fewer than 10", async ({ page }) => {
  // only a university with a published count at its other level has a card in the field
  const cells = Object.entries(file.fields).flatMap(([code, rows]) => rows.filter(counted)
    .flatMap((r) => ["undergraduate", "graduate"].filter((k) => r[k]?.note === "unpublished").map(() => [code, r.id])));
  expect(cells.length).toBeGreaterThan(0);
  for (const [pre, yes, no] of [["", /Count not published for 2024/, /Fewer than 10/], ["/fr", /Effectif non publié pour 2024/, /Moins de 10/]]) {
    for (const [code, id] of cells) {
      await page.goto(pre + fieldPage(code));
      const card = page.locator(`[data-university="${id}"]`);
      await expect(card, `${code} ${id}`).toContainText(yes);
      await expect(card, `${code} ${id}`).not.toContainText(no);
    }
  }
});
