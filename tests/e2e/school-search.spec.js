// The school search reads everyday words: the searches the December 2026 audit found failing (docs/plans/audit-5-school-side-2026-12-21.md).
const { test, expect } = require("@playwright/test");

const go = (page, q, lang = "") => page.goto(`${lang}/search/?q=${encodeURIComponent(q)}`);
const first = (page) => page.locator(".results-list .list a.row-link, .results-list .list a").first();

// [words, how many schools at least, at most, text on the page]
const FOUND = [
  ["toronto district school board", 500, 700, "Schools of Toronto DSB"], ["Ottawa-Carleton District School Board", 140, 180, "Schools of Ottawa-Carleton DSB"], ["Hamilton Wentworth District School Board", 80, 120, "Schools of Hamilton-Wentworth DSB"],
  ["conseil scolaire viamonde", 60, 90, "Schools of CS Viamonde"], ["TDSB", 500, 700, "Schools of Toronto DSB"], ["tdsb high schools", 90, 130, "Secondary"],
  ["french immersion hamilton", 10, 40, "French Immersion"], ["IB schools toronto", 5, 30, "International Baccalaureate"], ["kindergarten", 3000, 4200, "Junior kindergarten"], ["daycare hamilton", 50, 110, "Child care in the building"],
  ["catholic high school ottawa", 5, 25, "Catholic schools"], ["GTA", 1700, 2200, "Greater Toronto Area"], ["schools in hamilton", 90, 130, "Schools in Hamilton"],
];
for (const [q, low, high, says] of FOUND) test(`"${q}" finds the schools it describes`, async ({ page }) => {
  await go(page, q);
  const count = page.locator("[data-results] [data-count]");
  await expect(count).toBeVisible();
  const n = Number((await count.textContent()).replace(/[^\d]/g, ""));
  expect(n).toBeGreaterThanOrEqual(low);
  expect(n).toBeLessThanOrEqual(high);
  await expect(page.locator("[data-results]")).toContainText(says);
  await expect(page.locator("[data-results]")).not.toContainText("No schools match");
});

for (const [q, name] of [["AB Lucas", "A B Lucas"], ["Anna McCrae", "Anna McCrea"], ["anna mcrea", "Anna McCrea"], ["westdale collegiate", "Westdale Secondary"], ["westdale high school", "Westdale Secondary"], ["019186", "Anna McCrea"], ["19186", "Anna McCrea"], ["705-945-7106", "Anna McCrea"], ["(705) 945 7106", "Anna McCrea"], ["holy name catholic", "Holy Name"], ["Pierre Elliott Trudeau French Immersion", "Pierre Elliott Trudeau French Immersion"]])
  test(`"${q}" puts ${name} first`, async ({ page }) => {
    await go(page, q);
    await expect(first(page)).toContainText(name);
  });

test("a corrected spelling says so, and a trade keeps its own results", async ({ page }) => {
  await go(page, "missisauga french immersion");
  await expect(page.locator("[data-fixed]")).toContainText("mississauga");
  await go(page, "plumber"); // near "Plummer" in spelling, but it is a trade
  await expect(page.locator("[data-ps-results]")).toContainText("Careers");
  await expect(page.locator("[data-fixed]")).toHaveCount(0);
});

for (const [q, href] of [["kindergarten registration", "/guides/kindergarten-registration-by-board/"], ["register for school", "/boards/"], ["montessori", "/private-schools/?q=montessori"], ["private school toronto", "/private-schools/?q=toronto"], ["best schools", "/guides/comparing-schools-without-rankings/"], ["eqao", "/guides/reading-eqao-results/"], ["bus", "/boards/"], ["gifted", "/boards/"], ["first nation schools", "/first-nation-schools/"],
  // everyday questions the search answered with "No schools match", or with a building (December 2026)
  ["what school am i zoned for", "/boards/"], ["school calendar 2026-2027", "/boards/"], ["pa day", "/boards/"], ["snow day", "/boards/"], ["new to canada", "/guides/kindergarten-registration-by-board/"], ["bullying", "/boards/"], ["trustee", "/boards/"], ["school board", "/boards/"], ["french school requirements", "/guides/who-can-enrol/"], ["autism program", "/boards/"],
  ["what time does school start", "/boards/"], ["bell times", "/boards/"], ["french school board", "/boards/"], ["osap", "/postsecondary/costs/"], ["apply to university", "/postsecondary/dates/"], ["university application deadline", "/postsecondary/dates/"], ["nursing application deadline", "/postsecondary/dates/"],
  ["kindergarten application deadline", "/guides/kindergarten-registration-by-board/"], ["french immersion application", "/guides/french-immersion-by-board/"],
  ["private schools near L5B 3X1", "/private-schools/?q=L5B%203X1"], ["best schools near L5B 3X1", "/guides/comparing-schools-without-rankings/"]])
  test(`"${q}" offers the page that answers it`, async ({ page }) => {
    await go(page, q);
    await expect(page.locator(`[data-guides] a[href="${href}"]`)).toBeVisible();
    await expect(page.locator("[data-results]")).not.toContainText("No schools match");
  });

test("the private school link arrives with the place filled in", async ({ page }) => {
  await go(page, "private school kingston");
  await page.locator("[data-guides] a").first().click();
  await expect(page.locator("[data-filter-input]")).toHaveValue("kingston");
});

test("schools near me asks for a location, not a trade", async ({ page, context }) => {
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({ latitude: 43.2557, longitude: -79.8711 });
  await go(page, "schools near me");
  await expect(page.locator("[data-ps-results]")).toBeEmpty();
  await page.locator("[data-near-go]").click();
  await expect(page.locator("[data-results] h2").first()).toContainText("Schools nearest to you");
  await go(page, "catholic schools near me"); // the other words still count
  await page.locator("[data-near-go]").click();
  await expect(page.locator("[data-results] h2").first()).toContainText("Schools nearest to you");
  await expect(page.locator(".results-list .list li").first()).toContainText("Catholic");
});

test("the words can be searched as names instead, and a filter from the words can be changed", async ({ page }) => {
  await go(page, "catholic high school ottawa");
  await expect(page.locator('[data-f="level"][data-v="S"]')).toHaveAttribute("aria-pressed", "true");
  const n = Number((await page.locator("[data-count]").textContent()).replace(/[^\d]/g, ""));
  await page.locator('[data-f="level"][data-v="all"]').click();
  expect(Number((await page.locator("[data-count]").textContent()).replace(/[^\d]/g, ""))).toBeGreaterThan(n);
  await page.locator("[data-read-note] a").click();
  await expect(page).toHaveURL(/words=1/);
  await expect(page.locator("[data-read-note]")).toHaveCount(0);
});

test("nothing found points to the private schools", async ({ page }) => {
  await go(page, "zzyzx academy qqq");
  await expect(page.locator("[data-results]")).toContainText("No schools match");
  await expect(page.locator('[data-results] a[href^="/private-schools/?q="]')).toBeVisible();
  await go(page, "zzyzx academy qqq", "/fr");
  await expect(page.locator("[data-results]")).toContainText("Aucune école ne correspond");
});

test("suggestions: boards, guides, spelling and near me", async ({ page }) => {
  await page.goto("/search/");
  const box = page.locator("#sq"), list = page.locator("#sq-list");
  await box.fill("peel district school board");
  await expect(list.locator('a[href="/board/B66125/"]')).toBeVisible();
  await box.fill("montessori");
  await expect(list.locator('a[href="/private-schools/?q=montessori"]')).toBeVisible();
  await box.fill("anna mcrea");
  await expect(list).toContainText("Anna McCrea");
  await box.fill("705-945-7106");
  await expect(list).toContainText("Anna McCrea");
  await box.fill("near me");
  await expect(list.locator('a[href="/search/?near=me"]')).toBeVisible();
});

test("in French", async ({ page }) => {
  await go(page, "immersion française ottawa", "/fr");
  await expect(page.locator("[data-read-note]")).toContainText("D’après vos mots");
  await expect(page.locator('[data-f="prog"][data-v="fi"]')).toHaveAttribute("aria-pressed", "true");
  await go(page, "école secondaire catholique sudbury", "/fr");
  await expect(page.locator('[data-f="level"][data-v="S"]')).toHaveAttribute("aria-pressed", "true");
  await go(page, "meilleures écoles", "/fr");
  await expect(page.locator('[data-guides] a[href="/fr/guides/comparing-schools-without-rankings/"]')).toBeVisible();
});

test("a phone number says so when the numbers don't load", async ({ page }) => {
  await page.route("**/school-phones.json*", (r) => r.abort());
  await page.goto("/search/?q=905-522-1387");
  await expect(page.locator("main")).toContainText("Phone numbers can’t be looked up right now");
  await expect(page.locator("main")).not.toContainText("No schools match");
});

for (const [q, title] of [["éducation spécialisée", "Enfance en difficulté"], ["limites scolaires", "adresse"], ["inscription maternelle", "maternelle"], ["calendrier scolaire", "Calendriers scolaires"], ["doué", "douance"], ["comité d'admission", "qui peut s’inscrire"], ["intimidation", "préoccupation"], ["conseil scolaire", "Conseils scolaires"], ["nouvel arrivant", "Inscrire"], ["heures de cours", "début"], ["horaire d’autobus", "Autobus"], ["demande d’admission maternelle", "maternelle"], ["conseil scolaire d’Ottawa", "Conseils scolaires"]])
  test(`"${q}" offers the page that answers it, in French`, async ({ page }) => {
    await go(page, q, "/fr");
    await expect(page.locator("[data-results] a[href^='/fr/boards/'], [data-results] a[href^='/fr/guides/']").first()).toContainText(title, { ignoreCase: true });
  });

// The results page leads to a college or university by name, as the suggestions under the box do.
for (const [q, href, also] of [["mcmaster", "/university/mcmaster-university/"], ["McMaster engineering", "/university/mcmaster-university/"], ["queen's nursing", "/university/queens-university/"], ["University of Toronto", "/university/university-of-toronto/"], ["university of ottawa law", "/university/university-of-ottawa/"], ["humber college", "/college/humber-college/"],
  ["seneca", "/college/seneca-polytechnic/", "Seneca Hill"], ["la cité", "/college/la-cite-collegiale/"], ["uoft", "/university/university-of-toronto/"], ["U of T", "/university/university-of-toronto/"], ["tmu", "/university/toronto-metropolitan-university/"], ["Trinity College", "/university/university-of-toronto/#campuses"]])
  test(`"${q}" leads to that college or university`, async ({ page }) => {
    for (const lang of ["", "/fr"]) {
      await go(page, q, lang);
      await expect(page.locator("[data-ps-named] a").first()).toHaveAttribute("href", lang + href);
      await expect(page.locator("[data-results]")).not.toContainText(lang ? "Aucun résultat pour" : "Nothing matches");
      await expect(page.locator("[data-results]")).not.toContainText(lang ? "Aucune école ne correspond" : "No schools match");
      if (also) await expect(page.locator(".results-list")).toContainText(also); // schools of that name stay in the results
    }
  });

test("a town or a school's name brings up no college", async ({ page }) => {
  for (const q of ["Kingston", "ottawa", "westdale", "plumber", "nursing", "french immersion hamilton"]) {
    await go(page, q);
    await expect(page.locator("[data-results] h2").first()).toBeVisible();
    await expect(page.locator("[data-ps-named]"), q).toHaveCount(0);
  }
});

for (const lang of ["", "/fr"]) {
  test("a campus is found by its short name and shown by its full one " + (lang || "/en"), async ({ page }) => {
    for (const [short, name] of [["UTSC", "University of Toronto Scarborough (UTSC)"], ["utm", "University of Toronto Mississauga (UTM)"]]) {
      await go(page, short, lang);
      const hit = page.locator("[data-ps-named] a").first();
      await expect(hit).toContainText(name);
      await expect(hit).toContainText("Campus · University of Toronto");
      await expect(hit).toHaveAttribute("href", lang + "/university/university-of-toronto/#campuses");
    }
    await page.goto(lang + "/search/");
    await page.locator("#sq").fill("utsc");
    await expect(page.locator("#sq-list [role=option], #sq-list a").first()).toContainText("University of Toronto Scarborough (UTSC)");
    await expect(page.locator("#sq-list")).toContainText("Campus");
  });
}

test("a postal code among other words says where, and the words say which schools", async ({ page }) => {
  await go(page, "catholic high schools near L5B 3X1");
  await expect(page.locator("[data-results]")).toContainText("Schools nearest to L5B 3X1");
  await expect(page.locator('[data-f="level"][data-v="S"]')).toHaveAttribute("aria-pressed", "true");
  const systems = page.locator(".results-list .list li");
  expect(await systems.count()).toBeGreaterThan(5);
  await expect(systems.first()).toContainText("Catholic");
  await go(page, "schools around L5B 3X1");
  await expect(page.locator("[data-results]")).toContainText("Schools nearest to L5B 3X1");
  await go(page, "schools in L5B");
  await expect(page.locator("[data-results]")).toContainText("Schools in postal area L5B");
  await go(page, "hillcrest public school L5B 3X1"); // a name beside a code is still a name
  await expect(first(page)).toContainText("Hillcrest");
  await page.goto("/search/");
  await page.locator("#sq").fill("high school near L5B 3X1");
  await expect(page.locator("#sq-list")).toContainText("Search near L5B 3X1");
});

test("a postal code nobody can place still shows its area's schools", async ({ page }) => {
  await page.route("**/data/addresses/postal/L5B.json*", (r) => r.fulfill({ status: 200, contentType: "application/json", body: "{}" }));
  await page.route("https://www.geolocator.api.geo.ca/**", (r) => r.abort());
  await go(page, "schools near L5B 9Z9");
  await expect(page.locator("[data-results]")).toContainText("We couldn’t place L5B 9Z9");
  await expect(page.locator('[data-results] a[href="/fsa/L5B/"]').first()).toBeVisible();
  await expect(page.locator("[data-area-ask]")).toContainText("Peel DSB");
  await expect(first(page)).toBeVisible();
});

test("a town's school boards are all shown, not only the one with just its name", async ({ page }) => {
  await go(page, "ottawa school board");
  await expect(page.locator("[data-town-boards]")).toContainText("Ottawa-Carleton DSB");
  await expect(page.locator("[data-town-boards]")).toContainText("Ottawa CSB");
});

test("a French board is asked for in a town whose own name is an English board's", async ({ page }) => {
  await go(page, "french school board toronto");
  await expect(page.locator("[data-town-boards]")).toContainText("CS Viamonde");
  await expect(page.locator("[data-town-boards]")).not.toContainText("Toronto DSB");
  await expect(page.locator('[data-f="lang"][data-v="F"]')).toHaveAttribute("aria-pressed", "true");
  await go(page, "conseil scolaire de Toronto", "/fr");
  await expect(page.locator("[data-town-boards]")).toContainText("CS Viamonde");
  await expect(page.locator("[data-town-boards]")).toContainText("Toronto DSB");
  await go(page, "toronto school board"); // no one said French: the board with that name
  await expect(page.locator("[data-results]")).toContainText("Schools of Toronto DSB");
});

test("a French town keeps its name after d’, and a town that starts with l’ is found", async ({ page }) => {
  for (const q of ["écoles d'Ottawa", "écoles d’Ottawa"]) {
    await go(page, q, "/fr");
    await expect(page.locator("[data-town-boards]")).toContainText("Ottawa-Carleton DSB");
    await expect(first(page)).toBeVisible();
  }
  await go(page, "écoles à L'Orignal", "/fr");
  await expect(page.locator(".results-list .list li")).toHaveCount(1);
  await go(page, "écoles privées d'Ottawa", "/fr");
  await page.locator('[data-guides] a[href^="/fr/private-schools/"]').click();
  await expect(page.locator("[data-filter-input]")).toHaveValue("ottawa");
  await expect(page.locator("[data-filter-item]:visible").first()).toBeVisible();
});

test("an application for a school is not one for college", async ({ page }) => {
  await go(page, "catholic high school application"); // high school: no kindergarten guide
  await expect(page.locator('[data-guides] a[href="/boards/"]')).toBeVisible();
  await expect(page.locator('[data-guides] a[href*="kindergarten"]')).toHaveCount(0);
  for (const [q, lang] of [["kindergarten application", ""], ["french immersion application deadline", ""], ["demande d'admission école catholique", "/fr"]]) {
    await go(page, q, lang);
    await expect(page.locator(`[data-guides] a[href^="${lang}/"]`).first(), q).toBeVisible();
    await expect(page.locator('[data-guides] a[href$="/postsecondary/dates/"]'), q).toHaveCount(0);
  }
});

test("ordinary words are not respelled into something else", async ({ page }) => {
  for (const [q, wrong] of [["report card", "cardinal"], ["class size", "class site"]]) {
    await go(page, q);
    await expect(page.locator("[data-results]")).toContainText("No schools match");
    await expect(page.locator("[data-results]")).not.toContainText(wrong);
  }
});

test("IB program and nursing requirements are read like IB and nursing", async ({ page }) => {
  await go(page, "ib program");
  await expect(page.locator('[data-f="prog"][data-v="ib"]')).toHaveAttribute("aria-pressed", "true");
  await go(page, "nursing requirements");
  await expect(page.locator("[data-results]")).toContainText("Registered practical nurse");
  await expect(page.locator("[data-results]")).toContainText("College and university programs");
});
