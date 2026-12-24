// Searches with a slip or an everyday turn of phrase, on the results page and in the suggestion box: both must read them the same way.
const { test, expect } = require("@playwright/test");

const go = (page, q, lang = "") => page.goto(`${lang}/search/?q=${encodeURIComponent(q)}`);
const results = (page) => page.locator("[data-results]");
const count = async (page) => Number((await page.locator("[data-results] [data-count]").textContent()).replace(/[^\d]/g, ""));
async function type(page, q) {
  await page.locator("#sq").fill("");
  await expect(page.locator("#sq-list")).toBeHidden();
  await page.locator("#sq").fill(q);
  await expect(page.locator("#sq-list")).toBeVisible();
}
const KG = "/guides/kindergarten-registration-by-board/", ASKED = "/guides/common-questions/#";

// [language, words, the guide, a corrected word or null, words that must not show]
const GUIDES = [
  ["", "kindergarten registration date", KG, null, "Notre-Dame"], ["", "special education services", "/boards/", null, "service”"], ["", "eqao date", "/guides/reading-eqao-results/", null, "dame"],
  ["", "nigth scool", ASKED + "summer", "night school"], ["", "lunh progam", ASKED + "meals", "lunch program"], ["", "online clases", ASKED + "adults", "online classes"], ["", "march braek", "/boards/", "march break"],
  ["", "uniform shorts", ASKED + "meals", null, "Shores"], ["", "march break camps", "/boards/", null, "campus"], ["", "buying uniforms", ASKED + "meals", null, "busing"],
  ["", "privat schools ottawa", "/private-schools/?q=ottawa", "private schools"],
  ["/fr", "l'horraire", "/fr/boards/", "l'horaire"], ["/fr", "cour d'été", "/fr" + ASKED + "summer", "cours d'été"], ["/fr", "école virtuel", "/fr" + ASKED + "adults", null, "Niagara"],
  ["/fr", "diplôme d'études secondaire", "/fr" + ASKED + "adults", null], ["/fr", "grève autobus", "/fr/boards/", null, "Grove"],
];
for (const [lang, q, href, fixed, not] of GUIDES) test(`${lang || "/en"}: "${q}" reaches its guide`, async ({ page }) => {
  await go(page, q, lang);
  await expect(page.locator(`[data-guides] a[href="${href}"]`)).toBeVisible();
  await expect(page.locator("[data-fixed]")).toHaveCount(fixed ? 1 : 0);
  if (fixed) await expect(page.locator("[data-fixed]")).toContainText(fixed);
  if (not) await expect(results(page)).not.toContainText(not);
  await type(page, q);
  await expect(page.locator(`#sq-list a[href="${href}"]`)).toBeVisible();
  if (fixed) await expect(page.locator("#sq-list .empty")).toContainText(fixed);
  if (not) await expect(page.locator("#sq-list")).not.toContainText(not);
});

// [words, a school that must show, one that must not]
for (const [q, name, not] of [["eqao markvile", "Markville Secondary", "Markdale"], ["bus st veronca", "St Veronica"], ["uniforms loretto abby", "Loretto Abbey"], ["summer school victora", "Victoria Public School"], ["st schol", "St. Scholastica"], ["bus kingswod", "Kingswood", "Kingston"]])
  test(`"${q}" finds the school, not a town spelled like it`, async ({ page }) => {
    await go(page, q);
    const list = page.locator(".results-list");
    await expect(list).toContainText(name);
    if (not) await expect(list).not.toContainText(not);
    await type(page, q);
    await expect(page.locator("#sq-list a", { hasText: name }).first()).toBeVisible();
  });

test("slips that begin a school's name are read as what was meant", async ({ page }) => {
  for (const [q, low] of [["high schol", 500], ["frech school", 300]]) { // not only St. Scholastica, or Louis-Honoré Frechette
    await go(page, q);
    await expect(page.locator("[data-results] [data-count]")).toBeVisible();
    expect(await count(page), q).toBeGreaterThan(low);
  }
  await go(page, "school bord");
  await expect(page.locator('[data-guides] a[href="/boards/"]')).toBeVisible();
});

test("a misspelled board is that board, not one with only the town's name", async ({ page }) => {
  for (const [q, board] of [["ottawa carlton district school board", "Ottawa-Carleton DSB"], ["york catholc district school board", "York CDSB"], ["halton catholc district school board", "Halton CDSB"]]) {
    await go(page, q);
    await expect(results(page), q).toContainText(`Schools of ${board}`);
    await type(page, q);
    await expect(page.locator("#sq-list a[href^='/board/']"), q).toHaveCount(1);
  }
});

test("a school's name beside its board's is still that school", async ({ page }) => {
  // the words outside the board's name were respelled into board words: "perry" became "parry", "brookview" "bloorview"
  for (const [q, name] of [["port perry durham dsb", "Port Perry High School"], ["toronto district school board brookview", "Brookview Middle School"], ["st joan of arc york cdsb", "St Joan of Arc"], ["erin mills middle school peel district school board", "Erin Mills"]]) {
    await go(page, q);
    await expect(page.locator(".results-list"), q).toContainText(name);
    await type(page, q);
    await expect(page.locator("#sq-list a", { hasText: name }).first(), q).toBeVisible();
  }
  await go(page, "school boards in the province"); // not CSC Providence
  await expect(page.locator('[data-guides] a[href="/boards/"]')).toBeVisible();
  await expect(results(page)).not.toContainText("Providence");
});

test("a region beside a town, French or another region", async ({ page }) => {
  for (const [lang, q, low, high, says] of [["", "bowmanville durham region", 10, 30, "Bowmanville"], ["", "thunder bay region schools", 30, 60, "Thunder Bay"], ["", "north york region schools", 100, 150, "North York"], ["", "york region french schools", 10, 25, "Richmond Hill"],
    ["", "schools in peel region and york region", 600, 900, "Mississauga"], ["/fr", "région du Grand Toronto", 1700, 2200, "Toronto"], ["/fr", "conseil scolaire de la région de Durham", 120, 150, "Durham DSB"], ["/fr", "école secondaire française Toronto", 4, 12, "Toronto Ouest"]]) {
    await go(page, q, lang);
    await expect(page.locator("[data-results] [data-count]"), q).toBeVisible();
    const n = await count(page);
    expect(n, q).toBeGreaterThanOrEqual(low);
    expect(n, q).toBeLessThanOrEqual(high);
    await expect(results(page), q).toContainText(says);
  }
  await go(page, "durham region nursing"); // nothing about schools: the college there
  await expect(page.locator('[data-ps-named] a[href="/college/durham-college/"]')).toBeVisible();
});

test("an ordinary word is still a slip when that makes a town or a school's name", async ({ page }) => {
  for (const [q, fixed] of [["barre", "barrie"], ["high schools in barre", "barrie"], ["note dame", "notre dame"], ["jeanne save", "jeanne sauve"], ["st puis x", "pius"], ["st ocar romero", "oscar"], ["blly green", "billy"], ["uniform st jamea", "james"], ["sudburu school board", "sudbury"]]) {
    await go(page, q);
    await expect(page.locator("[data-fixed]"), q).toContainText(fixed);
    await expect(page.locator(".results-list a").first(), q).toBeVisible();
  }
});

test("a region is its public and Catholic boards", async ({ page }) => {
  for (const [lang, q, boards] of [["", "peel region schools", ["B66125", "B67083"]], ["", "Durham Region", ["B66060", "B67105"]], ["", "simcoe county schools", ["B66109", "B67091"]], ["/fr", "écoles région de Waterloo", ["B66176", "B67148"]]]) {
    await go(page, q, lang);
    await expect(page.locator("[data-results] [data-count]")).toBeVisible();
    for (const b of boards) await expect(results(page).locator(`a[href="${lang}/board/${b}/"]`).first(), q).toBeVisible();
    await type(page, q);
    for (const b of boards) await expect(page.locator(`#sq-list a[href="${lang}/board/${b}/"]`), q).toBeVisible();
  }
  await go(page, "york region district school board"); // a board's own name is that board
  await expect(results(page)).toContainText("Schools of York Region DSB");
  await go(page, "Renfrew County Adult Day School"); // a school's own name is that school
  await expect(page.locator(".results-list a").first()).toContainText("Renfrew County Adult Day School");
  // the public board has another name, so the Catholic one alone isn't the answer; the towns of Wellington and Perth are in other counties
  for (const q of ["wellington county schools", "perth county schools"]) {
    await go(page, q);
    await expect(results(page), q).toContainText("No schools match");
  }
});

// [language, words, the colleges and universities, a corrected word]
const COLLEGES = [
  ["", "sheriden college", ["/college/sheridan-college/"], "sheridan"], ["", "niagra college", ["/college/niagara-college/"], "niagara"], ["", "mcmaster nursing", ["/university/mcmaster-university/"]], ["", "guelph humber", ["/college/humber-college/"]],
  ["", "univeristy of toronto", ["/university/university-of-toronto/"], "university"], ["", "hamilton university", ["/university/mcmaster-university/"]], ["", "colleges in toronto", ["/college/george-brown-college/", "/college/seneca-polytechnic/"]],
  ["", "colleges in hamiltn", ["/college/mohawk-college/", "/colleges-universities/"], "hamilton"], ["", "colleges in cambrige", ["/college/conestoga-college/"], "cambridge"], ["", "colleges in vaughan", ["/colleges-universities/"]], ["", "windsor college", ["/college/st-clair-college/", "/university/university-of-windsor/"]],
  ["", "best colleges in ontario", ["/colleges-universities/"]], ["", "nursing colleges", ["/colleges-universities/"]], ["", "universities", ["/colleges-universities/"]], ["", "colleges in ontario", ["/colleges-universities/"]], ["/fr", "univercité d'Ottawa", ["/fr/university/university-of-ottawa/"], "universite"], ["/fr", "collèges à Sudbury", ["/fr/college/cambrian-college/", "/fr/college/college-boreal/"]],
];
for (const [lang, q, hrefs, fixed] of COLLEGES) test(`${lang || "/en"}: "${q}" shows the colleges or universities it means`, async ({ page }) => {
  await go(page, q, lang);
  const named = page.locator("[data-ps-named]");
  for (const href of hrefs) await expect(named.locator(`a[href="${href}"]`)).toBeVisible();
  await expect(results(page)).not.toContainText(lang ? "Aucune école ne correspond" : "No schools match");
  if (q.startsWith("colleges in t")) await expect(named.locator('a[href^="/university/"]')).toHaveCount(0);
  await expect(page.locator("[data-fixed]")).toHaveCount(fixed ? 1 : 0);
  await type(page, q);
  await expect(page.locator(`#sq-list a[href="${q.startsWith("colleges in t") ? "/colleges-universities/" : hrefs[0]}"]`)).toBeVisible();
  if (fixed) await expect(page.locator("#sq-list .empty")).toContainText(fixed);
});

test("a question about colleges keeps its guide, and a trade beside them its programs", async ({ page }) => {
  await go(page, "apply to colleges");
  await expect(page.locator('[data-guides] a[href="/postsecondary/dates/"]')).toBeVisible();
  await expect(page.locator('[data-ps-named] a[href="/colleges-universities/"]')).toBeVisible();
  await go(page, "nursing colleges");
  await expect(page.locator("[data-ps-results]")).toContainText("Registered practical nurse");
  await type(page, "nursing colleges");
  await expect(page.locator("#sq-list")).toContainText("Registered practical nurse");
});

test("a college spelled right keeps its programs when the program is misspelled", async ({ page }) => {
  await go(page, "seneca nurssing");
  await expect(page.locator('[data-ps-named] a[href="/college/seneca-polytechnic/"]')).toBeVisible();
  await expect(page.locator("[data-ps-results]")).toContainText("Showing results for “seneca nursing”");
  await type(page, "seneca nurssing");
  await expect(page.locator('#sq-list a[href="/college/seneca-polytechnic/"]')).toBeVisible();
  await expect(page.locator('#sq-list a[href^="/colleges-universities/programs/"]')).toBeVisible();
});

test("a misspelled town beside a postal code still shows the schools near the code", async ({ page }) => {
  await go(page, "Missisauga, ON L5B 3X1");
  await expect(page.locator("[data-fixed]")).toContainText("Mississauga, ON L5B 3X1");
  await expect(page.locator(".results-list a").first()).toBeVisible();
  await expect(results(page)).not.toContainText("No schools match");
});

test("the suggestions count what the results page shows for a postal area", async ({ page }) => {
  await go(page, "high school P0V");
  await expect(page.locator("[data-results] [data-count]")).toBeVisible();
  const n = await count(page), offered = (await results(page).textContent()).match(/(\d+) First Nation schools?/)[1];
  await type(page, "high school P0V");
  await expect(page.locator("#sq-list a[href^='/school/']")).toHaveCount(n);
  await expect(page.locator("#sq-list a[href*='fn=1']")).toContainText(`${offered} First Nation school`);
  await go(page, "private christian school L5B");
  await expect(page.locator('[data-guides] a[href="/private-schools/?q=christian%20L5B"]')).toBeVisible();
  await go(page, "école privée islamique K1N", "/fr"); // the list has these names in English
  await expect(page.locator('[data-guides] a[href="/fr/private-schools/?q=islamic%20K1N"]')).toBeVisible();
});

test("a French town keeps every one of its schools when it is misspelled after d’", async ({ page }) => {
  for (const [wrong, right] of [["écoles d'Otawa", "écoles d'Ottawa"], ["écoles d'Oshwa", "écoles d'Oshawa"]]) {
    await go(page, right, "/fr");
    await expect(page.locator("[data-results] [data-count]")).toBeVisible();
    const n = await count(page);
    expect(n).toBeGreaterThan(20);
    await go(page, wrong, "/fr");
    await expect(page.locator("[data-fixed]")).toContainText(right);
    expect(await count(page), wrong).toBe(n);
  }
});
