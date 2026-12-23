// The intake finder: college programs by start date and status, and what the site has for every school (docs/DECISIONS.md, December 22, 2026).
import { test, expect } from "@playwright/test";

const PAGE = "/postsecondary/intakes/";

for (const lang of ["", "/fr"]) {
  test("Intakes are found by start date, status, college and words " + (lang || "en"), async ({ page }) => {
    await page.clock.setFixedTime(new Date("2026-12-22T17:00:00Z"));
    await page.goto(lang + PAGE);
    const rows = page.locator("[data-if-results] li"), count = page.locator("[data-if-count]");
    await expect(rows).toHaveCount(24);
    expect(Number((await count.innerText()).replace(/\D/g, ""))).toBeGreaterThan(1000);
    for (const text of await rows.allInnerTexts()) expect(text).toMatch(lang ? /en date du .*20\d\d/ : /as of .*20\d\d/); // every status says the day it was read

    await page.locator("#if-start").selectOption("2027-09");
    await page.locator("#if-status").selectOption("4");
    await page.locator("#if-college").selectOption("algonquin-college");
    for (const pair of ["start=2027-09", "status=4", "college=algonquin-college"]) await expect(page).toHaveURL(new RegExp(pair));
    const suspended = await rows.allInnerTexts();
    expect(suspended.length).toBeGreaterThan(0);
    for (const text of suspended) {
      expect(text).toContain("Algonquin");
      expect(text).toMatch(lang ? /septembre 2027\s: .*Suspendu/ : /September 2027: .*Suspended/);
      expect(text).not.toMatch(/2028/); // only the lines asked for
    }
    const other = page.locator(`.lang-toggle a[href*="${lang ? "//" : "/fr/"}"][href*="start=2027-09"]`).first();
    await expect(other).toHaveAttribute("href", /college=algonquin-college/); // the other language keeps the search

    await page.goto(lang + PAGE + "?q=welder&status=0");
    await expect(page.locator("#if-q")).toHaveValue("welder");
    await expect(rows.first()).toContainText(/weld/i);
    await page.locator("#if-q").fill("zzzzzz");
    await expect(rows).toHaveCount(0);
    await expect(count).toContainText(lang ? "Aucun programme" : "No listed program");
  });

  test("Every college and university is on the page, with a reason where there are no statuses " + (lang || "en"), async ({ page }) => {
    await page.goto(lang + PAGE);
    await expect(page.locator("#intake-humber-college")).toContainText(lang ? "lecture automatis" : "automated reading");
    await expect(page.locator("#intake-niagara-college a[href*='#program-status']")).toHaveCount(1);
    await expect(page.locator("#colleges ~ .table-wrap").first().locator("tbody tr")).toHaveCount(24);
    const institutions = await page.locator(".if-table tbody tr").count();
    expect(institutions).toBe(47);
    await page.locator("#intake-trent-university a[href*='?university=']").click();
    await expect(page.locator("#dg-uni")).toHaveValue("trent-university");
  });
}

test("A start month leaves the finder when it begins, and a college's page opens it on that college", async ({ page }) => {
  await page.clock.setFixedTime(new Date("2027-09-02T16:00:00Z"));
  await page.goto(PAGE);
  await expect(page.locator("[data-if-results] li").first()).toBeVisible();
  const starts = await page.locator("#if-start option").evaluateAll((all) => all.map((o) => o.value).filter(Boolean));
  expect(starts.length).toBeGreaterThan(0);
  for (const s of starts) expect(s > "2027-09").toBe(true);
  await page.goto("/college/niagara-college/#program-status");
  await page.locator("#program-status a[href*='/intakes/?college=']").click();
  await expect(page.locator("#if-college")).toHaveValue("niagara-college");
});

test("A matched program can be saved, and a failed load or no JavaScript still leads somewhere", async ({ page, browser }) => {
  await page.goto(PAGE + "?q=practical+nursing");
  const heart = page.locator("[data-if-results] [data-ps-save]").first();
  await expect(page.locator("[data-ps-save-hint]")).toBeVisible();
  await heart.click();
  await expect(page.locator("[data-ps-message]")).toBeInViewport(); // beside the results, not at the top of the page
  await expect(page.locator("[data-ps-message]")).not.toBeEmpty();
  await expect(heart).toHaveAttribute("aria-pressed", "true");
  await page.goto("/postsecondary/shortlist/");
  await expect(page.locator('[data-choice^="approval:"]')).toHaveCount(1);
  await page.route("**/college-intakes-index.json*", (r) => r.abort());
  await page.goto(PAGE);
  await expect(page.locator("[data-if-count]")).toContainText("didn’t load");
  await expect(page.locator("#intake-niagara-college")).toBeVisible();
  const plain = await browser.newContext({ javaScriptEnabled: false, baseURL: test.info().project.use.baseURL });
  const still = await plain.newPage();
  await still.goto(PAGE);
  await expect(still.locator("main noscript .note-box")).toBeVisible(); // says where to look without it
  await expect(still.locator("#intake-humber-college")).toBeVisible();
  await plain.close();
});

for (const width of [375, 768, 1280, 1920, 2560]) {
  test("The intake finder fits at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    for (const lang of ["", "/fr"]) {
      await page.goto(lang + PAGE);
      await expect(page.locator("[data-if-results] li").first()).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1);
      if (width === 375) expect(await page.evaluate(() => document.documentElement.scrollHeight)).toBeLessThan(10000);
    }
  });
}

test("A college that names no credential is found through its approvals, and the rest are never called missing", async ({ page }) => {
  await page.goto(PAGE);
  const rows = page.locator("[data-if-results] li"), count = page.locator("[data-if-count]"), note = page.locator("[data-if-note]");
  await expect(rows.first()).toBeVisible();
  for (const college of ["algonquin-college", "st-clair-college"]) { // most of their programs carry no credential
    await page.locator("#if-college").selectOption(college);
    await page.locator("#if-cred").selectOption({ label: "Diploma" });
    await expect(rows.first()).toContainText("Diploma");
    await expect(note).toContainText(/more fits?, but/);
    const left = Number((await note.innerText()).match(/(\d+) more/)[1]);
    await page.locator("#if-cred").selectOption({ label: "Other or not named" });
    await expect(count).toHaveText(new RegExp(`^${left} programs?$`));
    await page.locator("#if-cred").selectOption("");
  }
});

test("A status with no start date says so, and never claims to fit every start", async ({ page }) => {
  await page.goto(PAGE + "?college=mohawk-college");
  await expect(page.locator("[data-if-results] li").first()).toContainText("Start date not given");
  const start = await page.locator("#if-start option").nth(1).getAttribute("value");
  await page.locator("#if-start").selectOption(start);
  await expect(page.locator("[data-if-note]")).toContainText(/of these give no start date/);
  await expect(page.locator("main")).not.toContainText("Any start date");
});

test("A program with separate pages links each of them and counts once", async ({ page, request }) => {
  const index = await (await request.get("/data/college-intakes-index.json")).json();
  const by = new Map();
  for (const [ci, name, , , url] of index.rows) by.set(ci + name, [...(by.get(ci + name) || []), { ci, name, url }]);
  const twice = [...by.values()].find((list) => list.length === 2);
  expect(twice).toBeTruthy();
  await page.goto(PAGE + "?college=" + index.colleges[twice[0].ci].id + "&q=" + encodeURIComponent(twice[0].name));
  for (const { url } of twice) await expect(page.locator(`[data-if-results] a[href="${url}"]`)).toHaveCount(1);
  const items = await page.locator("[data-if-results] li").count(), said = Number((await page.locator("[data-if-count]").innerText()).replace(/\D/g, ""));
  expect(said).toBeLessThan(items);
});

// Other pages link to one program or school further down, and the results arrive after the browser has jumped there.
for (const width of [375, 1280]) {
  test("A link to a place below the results lands on it at " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto(PAGE);
    const detailed = await page.locator(".intake-list > [id]").first().getAttribute("id");
    for (const id of [detailed, "colleges", "universities", "intake-humber-college", "intake-york-university"]) {
      await page.goto("about:blank");
      await page.goto(PAGE + "#" + id);
      await expect(page.locator("[data-if-results] li").first()).toBeAttached();
      await expect.poll(() => page.evaluate((i) => { const top = document.getElementById(i).getBoundingClientRect().top; return top > -5 && top < innerHeight / 2; }, id), id).toBe(true);
    }
  });
}

// Most programs carry English names only, so a French subject must find what its English word finds (docs/DECISIONS.md, December 22, 2026).
// Not here: "beaux-arts", because "fine arts" also finds every Bachelor of Fine Arts by its degree.
const SUBJECTS = "administration=administration|administration des affaires=business administration|agriculture=agriculture|agroalimentaire=food|anglais=english|animation=animation|anthropologie=anthropology|aménagement paysager=landscape|archéologie=archaeology|architecture=architecture|arts visuels=visual arts|assurance=insurance|astronomie=astronomy|aviation=aviation|aérospatiale=aerospace|biochimie=biochemistry|biologie=biology|biotechnologie=biotechnology|boulangerie=baking|chimie=chemistry|cinéma=film|coiffure=hair|communication=communication|comptabilité=accounting|construction=construction|criminologie=criminology|cuisine=culinary|cybersécurité=cybersecurity|danse=dance|design graphique=graphic design|design d'intérieur=interior design|dessin=drawing|développement communautaire=community development|développement web=web development|droit=law|économie=economics|écologie=ecology|édition=publishing|éducation=education|éducation physique=physical education|électricité=electrical|électronique=electronics|énergie=energy|énergie renouvelable=renewable energy|enseignement=teaching|entrepreneuriat=entrepreneurship|environnement=environment|esthétique=esthetics|événementiel=event|finance=finance|finances=finance|foresterie=forestry|français=french|génie=engineering|génie civil=civil engineering|génie électrique=electrical engineering|génie informatique=computer engineering|génie logiciel=software engineering|génie mécanique=mechanical engineering|géographie=geography|géologie=geology|gérontologie=gerontology|gestion=management|gestion de projet=project management|gestion hôtelière=hotel management|histoire=history|histoire de l'art=art history|horticulture=horticulture|hôtellerie=hospitality|hygiène dentaire=dental hygiene|immobilier=real estate|informatique=computer|intelligence artificielle=artificial intelligence|jeux vidéo=game|jeunesse=youth|journalisme=journalism|justice=justice|kinésiologie=kinesiology|langues=languages|linguistique=linguistics|littérature=literature|logistique=logistics|loisirs=recreation|maçonnerie=masonry|marketing=marketing|massothérapie=massage therapy|mathématiques=mathematics|mécanique=mechanical|mécanique automobile=automotive|médecine=medicine|menuiserie=carpentry|mode=fashion|musique=music|neurosciences=neuroscience|nutrition=nutrition|optique=optical|parajuridique=paralegal|paramédical=paramedic|pâtisserie=baking|petite enfance=early childhood|pharmacie=pharmacy|philosophie=philosophy|photographie=photography|physiothérapie=physiotherapy|physique=physics|plomberie=plumbing|police=police|psychologie=psychology|publicité=advertising|radio=radio|réfrigération=refrigeration|relations internationales=international relations|relations publiques=public relations|religion=religion|réseaux=network|ressources humaines=human resources|robotique=robotics|santé=health|santé mentale=mental health|santé publique=public health|sciences de la santé=health sciences|sciences infirmières=nursing|sciences politiques=political science|sécurité=security|service social=social work|sociologie=sociology|soins infirmiers=nursing|soins infirmiers auxiliaires=practical nursing|soudage=welding|sport=sport|statistiques=statistics|technologie de l'information=information technology|théâtre=theatre|tourisme=tourism|traduction=translation|transport=transportation|travail social=social work|urbanisme=urban planning|usinage=machining|vente=sales|vétérinaire=veterinary|zoologie=zoology";
for (const [path, box, count] of [[PAGE, "#if-q", "[data-if-count]"], ["/postsecondary/universities/programs/", "#dg-q", "[data-dg-count]"], ["/colleges-universities/programs/", ".pg-form input[type=search]", ".pg-count"]]) {
  test("French subject names find programs on " + path, async ({ page }) => {
    await page.goto("/fr" + path);
    await expect(page.locator(".pg-results li").first()).toBeVisible();
    const pairs = SUBJECTS.split("|").map((p) => p.split("="));
    const found = await page.evaluate(([words, box, count]) => {
      const input = document.querySelector(box), said = document.querySelector(count), out = {};
      for (const word of words) {
        input.value = word;
        input.dispatchEvent(new Event("input", { bubbles: true }));
        const respelled = [...document.querySelectorAll('main [role="status"]')].some((el) => !el.hidden && /Voici les résultats pour/.test(el.textContent)); // "baking" → "banking"
        out[word] = respelled ? 0 : Number(/^\d+/.exec(said.textContent.replace(/\s/g, ""))?.[0] || 0);
      }
      return out;
    }, [[...new Set(pairs.flat())], box, count]);
    // at least half of what the English word finds; French names in a list can only add to it
    expect(pairs.filter(([french, english]) => found[french] < found[english] / 2).map(([french, english]) => `${french} ${found[french]}, ${english} ${found[english]}`)).toEqual([]);
  });
}

// A school the site has no list for: say so and link to it, never "nothing matches" or another school's programs.
const NOT_HERE = [
  [PAGE, "#if-q", "[data-if-count]", "[data-if-note] a", [["seneca nursing", "Seneca"], ["Humber", "Humber"], ["la cité", "La Cité"], ["northern college", "Northern"], ["boréal", "Boréal"]]],
  ["/postsecondary/universities/programs/", "#dg-q", "[data-dg-count]", "[data-dg-note] a", [["mcmaster engineering", "McMaster"], ["brock", "Brock"], ["University of Ottawa", "Ottawa"], ["université d'ottawa", "Ottawa"], ["uottawa", "Ottawa"], ["laurentienne", "Laurentian"]]],
  ["/colleges-universities/programs/", "#pg-q", "[data-pg-count]", "", []], // the Ministry's list has every college
];
for (const lang of ["", "/fr"]) for (const [path, box, count, link, names] of NOT_HERE) {
  test("A search for a school finds that school, or says it has no list here, on " + lang + path, async ({ page }) => {
    await page.goto(lang + path);
    await expect(page.locator(".pg-results li").first()).toBeVisible();
    for (const [q, name] of names) {
      await page.fill(box, q);
      await expect(page.locator(count), q).toContainText(lang ? "Ce site n’a aucun" : "This site has no program");
      await expect(page.locator(count), q).toContainText(name);
      await expect(page.locator(link), q).toHaveAttribute("href", /^https:/);
      await expect(page.locator(".pg-results li"), q).toHaveCount(0);
    }
    // every school with a list still finds its own programs, by its own name
    const select = page.locator({ "#if-q": "#if-college", "#dg-q": "#dg-uni", "#pg-q": "[data-pg-college]" }[box]);
    const listed = (await select.locator("option").allInnerTexts()).slice(1);
    expect(listed.length).toBeGreaterThan(8);
    for (const name of listed) {
      await page.fill(box, name);
      await expect(page.locator(".pg-results li").first(), name).toContainText(name);
      const others = (await page.locator(".pg-results li").allInnerTexts()).filter((text) => !text.includes(name));
      expect(others, name).toEqual([]);
    }
  });
}

test("Programs our grouping has no area for are counted, and can be listed", async ({ page }) => {
  await page.goto("/postsecondary/universities/programs/?area=sciences");
  await expect(page.locator("[data-dg-results] li").first()).toBeVisible();
  const left = Number((await page.locator("[data-dg-note]").innerText()).match(/(\d+) more fit/)[1]);
  await page.locator("#dg-area").selectOption({ label: "Not in an area" });
  await expect(page.locator("[data-dg-count]")).toHaveText(left + " listed programs");
});
