// University profiles: subjects, program names, programs with a college, who studies there, the Ontario survey line and
// the nested page menu. Expected numbers come from the data files.
const { test, expect } = require("@playwright/test");
const fs = require("node:fs");
const path = require("node:path");

const read = (f) => JSON.parse(fs.readFileSync(path.join(__dirname, "../../site/data", f), "utf8"));
const DATA = read("university-subjects.json");
const PS = read("post-secondary.json");
const UNIS = Object.keys(DATA.universities);
const SAMPLE = ["/university/university-of-toronto/", "/university/universite-de-hearst/", "/university/university-of-ottawa/", "/university/nosm-university/", "/university/mcmaster-university/", "/college/conestoga-college/"];

test("every university lists exactly the subjects and counts in the data, residencies apart", async ({ page }) => {
  test.setTimeout(180_000);
  expect(UNIS.length).toBe(23);
  for (const id of UNIS) {
    await page.goto(`/university/${id}/`, { waitUntil: "domcontentloaded" });
    const shown = await page.evaluate(() => Object.fromEntries([...document.querySelectorAll("#subjects [data-subjects]")].map((c) => [c.dataset.subjects,
      Object.fromEntries([...c.querySelectorAll("tbody tr")].map((r) => [r.dataset.code, [r.cells[1].textContent.trim(), r.querySelector("a")?.getAttribute("href") ?? null]]))])));
    const want = {};
    const add = (key, code, n, link) => ((want[key] ??= {})[code] = [n === null ? "Fewer than 10" : n.toLocaleString("en-CA"), link]);
    for (const [code, s] of Object.entries(DATA.subjects)) {
      const r = s.rows.find((x) => x.id === id);
      const link = s.n_universities >= 2 ? `/postsecondary/universities/subjects/${code.replace(".", "-")}/` : null;
      for (const key of ["undergraduate", "graduate"]) if (r?.[key]) add(key, code, r[key].n, link);
    }
    for (const [code, s] of Object.entries(DATA.residencies)) {
      const r = s.rows.find((x) => x.id === id);
      if (r) add("residents", code, r.residents.n, null);
    }
    expect(shown, id).toEqual(want);
  }
});

test("residents include pharmacy and dentistry, so the card never calls them medical", async ({ page }) => {
  for (const [lang, title, note] of [["", "Residencies and fellowships", "Residents and fellows are health professionals in specialty training."], ["/fr", "Résidences et stages de perfectionnement", "Les résidents et les boursiers cliniques sont des professionnels de la santé en formation spécialisée."]]) {
    await page.goto(`${lang}/university/university-of-toronto/`);
    const card = page.locator('[data-subjects="residents"]');
    await expect(card.locator("h4")).toHaveText(title);
    await expect(card).toContainText(note);
    for (const code of ["60.0801", "60.0199"]) await expect(card.locator(`tr[data-code="${code}"]`)).toHaveCount(1);
  }
});

test("universities with residents say the undergraduate shares include them, and the others say nothing", async ({ page }) => {
  const held = new Set(Object.values(DATA.residencies).flatMap(x => x.rows.map(r => r.id)));
  expect(held.size).toBe(6);
  for (const id of [...held, "york-university", "algoma-university"]) for (const lang of ["", "/fr"]) {
    await page.goto(`${lang}/university/${id}/`);
    await expect(page.locator("#who-studies [data-residents]"), id).toHaveCount(held.has(id) ? 1 : 0);
    const names = page.locator("#program-names .block-intro"), word = lang ? "résidences" : "residencies";
    if (held.has(id)) await expect(names, id).toContainText(word);
    else await expect(names, id).not.toContainText(word);
  }
});

test("a study level that is hidden leaves the other one without a share", async ({ page }) => {
  for (const [lang, gap] of [["", "Not published"], ["/fr", "Non publié"]]) {
    await page.goto(`${lang}/university/nosm-university/`);
    const rows = page.locator("#who-studies tbody tr");
    for (const i of [1, 2]) await expect(rows.nth(i).locator("td").first()).toHaveText(gap);
    await page.goto(`${lang}/university/york-university/`);
    await expect(page.locator("#who-studies tbody tr").nth(1).locator("td").first()).toHaveText(/^89[.,]8/);
  }
});

test("program names: every name once, and the hidden ones in a closed fold", async ({ page }) => {
  for (const id of ["university-of-ottawa", "universite-de-hearst", "nosm-university"]) {
    await page.goto(`/university/${id}/`);
    const u = DATA.universities[id];
    const box = page.locator("#program-names");
    await expect(box.locator("h3")).toBeVisible();
    await expect(box.locator("details[open]")).toHaveCount(0);
    const names = (await box.locator('[data-names="published"] li .t').allTextContents()).sort();
    expect(names).toEqual(u.programs.map((p) => p.name).sort());
    await expect(box.locator('[data-names="hidden"] li')).toHaveCount(u.programs_suppressed.length);
    await expect(box.locator('[data-names="hidden"]')).toHaveCount(u.programs_suppressed.length ? 1 : 0);
  }
  await page.goto("/university/university-of-ottawa/");
  await expect(page.locator("#program-names")).toContainText(`${DATA.universities["university-of-ottawa"].programs_suppressed.length} more program names have fewer than 10 students each.`);
  await expect(page.locator("#program-names [lang]")).toHaveCount(0); // a bilingual university: no name's language is known
  await page.goto("/university/universite-de-hearst/");
  await expect(page.locator('#program-names li .t[lang="fr"]')).toHaveCount(DATA.universities["universite-de-hearst"].programs.length);
});

test("a list of ten or fewer has no fold", async ({ page }) => {
  await page.goto("/university/universite-de-hearst/");
  await expect(page.locator("#subjects table").first()).toBeVisible();
  await expect(page.locator("#subjects details")).toHaveCount(0);
});

test("programs with a college are on both profiles and nowhere else", async ({ page }) => {
  test.setTimeout(180_000);
  let rows = 0;
  for (const inst of PS.institutions) {
    const uni = inst.type === "university";
    const want = DATA.partnerships.filter((p) => p[inst.type] === inst.id);
    await page.goto(`/${inst.type}/${inst.id}/`, { waitUntil: "domcontentloaded" });
    await expect(page.locator("#partnerships"), inst.id).toHaveCount(want.length ? 1 : 0);
    const shown = await page.locator("#partnerships tbody tr").evaluateAll((trs) => trs.map((r) => [r.cells[0].textContent, r.querySelector("a").getAttribute("href"), r.cells[2].textContent.trim()].join(" | ")));
    expect(shown.sort(), inst.id).toEqual(want.map((p) => [p.program, uni ? `/college/${p.college}/` : `/university/${p.university}/`, String(p.n)].join(" | ")).sort());
    rows += shown.length;
  }
  expect(rows).toBe(2 * DATA.partnerships.length);
});

test("year 1, age and credentials sit beside Ontario, with at least or about where a count is hidden", async ({ page }) => {
  for (const id of UNIS) {
    await page.goto(`/university/${id}/`, { waitUntil: "domcontentloaded" });
    const u = DATA.universities[id];
    const cells = async (label) => (await page.locator("#who-studies tr", { has: page.getByText(label, { exact: true }) }).locator("td").allTextContents()).map((s) => s.trim().replace(/\s+/g, " "));
    const pct = (n) => `${n}%`;
    // a share of a total that leaves out a hidden count can be too high or too low
    const inst = PS.institutions.find((i) => i.id === id);
    const lead = (note, whole) => (whole === "at_least" ? "about " : note === "at_least" ? "at least " : "");
    const undergrads = inst.detail.levels.Undergraduate.note;
    const hides = (rows) => Object.values(rows).some((x) => x.note);
    await expect(page.getByText("Hidden counts are left out, so these shares are approximate."), id).toHaveCount(hides(inst.detail.fields) ? 1 : 0);
    await expect(page.getByText("Some counts by gender or mother tongue are hidden"), id).toHaveCount(hides(inst.detail.gender) || hides(inst.detail.tongue) ? 1 : 0);
    expect(await cells("Undergraduates in year 1 of study"), id).toEqual([lead(u.first_year.note, undergrads) + pct(u.first_year.pct), pct(u.first_year.ontario_pct)]);
    const low = lead(u.age_25_plus.note, undergrads);
    expect(await cells("Undergraduates aged 25 and older"), id).toEqual([low + pct(u.age_25_plus.pct), "at least " + pct(u.age_25_plus.ontario_pct)]);
    const degree = u.credentials.find((c) => c.key === "degree");
    expect((await cells("Degree"))[0], id).toBe(lead(degree.note, inst.latest.total.note) + pct(degree.pct));
  }
  await page.goto("/university/nosm-university/");
  await expect(page.locator("#who-studies")).toContainText("its shares are approximate");
  await expect(page.locator("#who-studies")).not.toContainText(/at least\s+78/);
  await page.goto("/fr/university/nipissing-university/");
  for (const i of [1, 2]) await expect(page.locator("#who-studies tbody tr").nth(i).locator("td").first()).toHaveText(/^environ\s+\d/);
});

test("the survey line is Ontario's, dated, on universities only", async ({ page }) => {
  const s = PS.ougs_ontario;
  for (const id of ["nosm-university", "brock-university"]) {
    await page.goto(`/university/${id}/`);
    const line = page.locator("#further-study");
    for (const text of ["All Ontario universities, not this one", s.graduates, s.survey, `${s.further_study.pct}%`, `${s.related.pct}%`]) await expect(line).toContainText(text);
    await expect(page.locator(`#src-${s.source_id}`)).toHaveCount(1);
  }
  await page.goto("/college/conestoga-college/");
  await expect(page.locator("#further-study")).toHaveCount(0);
});

test("on every profile, each menu link has a visible heading and each source link has its row", async ({ page }) => {
  test.setTimeout(180_000);
  for (const inst of PS.institutions) {
    await page.goto(`/${inst.type}/${inst.id}/`, { waitUntil: "domcontentloaded" });
    const bad = await page.evaluate(() => [...document.querySelectorAll(".subnav a")].map((a) => a.getAttribute("href").slice(1)).filter((id) => {
      const el = document.getElementById(id);
      const head = el?.matches("h2, h3") ? el : el?.querySelector("h2, h3, summary");
      return !head || head.closest("details:not([open]) > :not(summary)") || !head.offsetHeight || head.classList.contains("visually-hidden");
    }));
    expect(bad, inst.id).toEqual([]);
    const unsourced = await page.evaluate(() => [...document.querySelectorAll('a[href^="#src-"]')].map((a) => a.getAttribute("href").slice(1)).filter((id) => !document.getElementById(id)));
    expect(unsourced, inst.id).toEqual([]);
  }
});

for (const [w, h] of [[375, 812], [1280, 800], [1920, 1080]]) {
  test(`${w} px: each menu link lands below the bar and lights its own tab`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: h });
    await page.emulateMedia({ reducedMotion: "reduce" });
    for (const lang of ["", "/fr"]) {
      await page.goto(`${lang}/university/mcmaster-university/`);
      for (const [parent, id] of [["institutional-data", "subjects"], ["institutional-data", "program-names"], ["institutional-data", "partnerships"], ["outcomes", "further-study"]]) {
        await page.evaluate(() => scrollTo(0, 0));
        await page.locator(`.subnav a[href="#${parent}"]`).click();
        await expect(page.locator(`.subnav a[href="#${parent}"]`)).toHaveClass(/active|parent/); // its headings are open
        await page.locator(`.subnav a[href="#${id}"]`).click();
        await expect(page.locator(".subnav a.active")).toHaveAttribute("href", `#${id}`);
        await expect(page.locator(".subnav a.parent")).toHaveAttribute("href", `#${parent}`);
        const gap = () => page.evaluate((id) => {
          const bar = document.querySelector(".subnav");
          const under = getComputedStyle(bar).position === "sticky" ? bar : document.querySelector(".site-header");
          return document.getElementById(id).querySelector("h3").getBoundingClientRect().top - under.getBoundingClientRect().bottom;
        }, id);
        await expect.poll(gap, { message: id }).toBeGreaterThanOrEqual(0);
        await expect.poll(gap, { message: id }).toBeLessThan(60);
      }
    }
  });
}

test("the active tab follows the page down and back up, and the bar stays one line high", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/university/mcmaster-university/");
  const to = (id) => page.evaluate((id) => scrollTo({ top: document.getElementById(id).getBoundingClientRect().top + scrollY - innerHeight * 0.42, behavior: "instant" }), id);
  for (const id of ["students", "study"]) await page.locator(`#${id} h2 button`).click(); // folded on phones
  const height = await page.locator(".subnav").evaluate((n) => n.offsetHeight);
  for (const id of ["students", "study", "subjects", "program-names", "subjects", "study", "students"]) {
    await to(id);
    await expect(page.locator(".subnav a.active")).toHaveAttribute("href", `#${id}`);
    await expect(page.locator(".subnav a.active")).toBeInViewport();
    expect(await page.locator(".subnav").evaluate((n) => n.offsetHeight)).toBe(height);
  }
});

test("without JavaScript the subjects, the names and every menu link are in the page", async ({ browser }) => {
  const ctx = await browser.newContext({ javaScriptEnabled: false, viewport: { width: 375, height: 812 } });
  const page = await ctx.newPage();
  await page.goto("/university/mcmaster-university/");
  await expect(page.locator("#subjects table").first()).toBeVisible();
  await expect(page.locator('.subnav a[href="#program-names"]')).toBeVisible();
  await ctx.close();
});

for (const w of [320, 375, 768, 1280, 1920]) {
  test(`${w} px: nothing spills sideways or is cut off, with every fold open`, async ({ page }) => {
    test.setTimeout(120_000);
    await page.setViewportSize({ width: w, height: 900 });
    for (const scheme of ["light", "dark"]) {
      await page.emulateMedia({ colorScheme: scheme });
      for (const lang of ["", "/fr"]) {
        for (const p of SAMPLE) {
          await page.goto(lang + p);
          const r = await page.evaluate(() => {
            document.querySelectorAll("#study details, #partnerships details").forEach((d) => (d.open = true));
            const cut = [...document.querySelectorAll("#subjects :is(th, td), #who-studies :is(th, td), #program-names li, #partnerships :is(th, td)")]
              .filter((c) => c.offsetWidth && !c.closest(".visually-hidden") && c.scrollWidth > c.clientWidth + 1).map((c) => c.textContent.trim().slice(0, 40));
            return { spill: document.documentElement.scrollWidth - document.documentElement.clientWidth, cut };
          });
          expect(r.spill, lang + p).toBeLessThanOrEqual(0);
          expect(r.cut, lang + p).toEqual([]);
        }
      }
    }
  });
}
