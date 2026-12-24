// The boxes that filter a list on a page put a misspelled word right, as the site search does, and say so.
const { test, expect } = require("@playwright/test");

const shown = (page) => page.locator("[data-filter-item]:visible");

for (const [path, box, typed, right, found] of [
  ["/cities/", "#pf", "tornto", "toronto", "Toronto"], ["/fr/cities/", "#pf", "missisauga", "mississauga", "Mississauga"],
  ["/private-schools/", "#prf", "montesori", "montessori", "Montessori"], ["/guides/who-can-enrol/", "#adm-board", "niagra catholic", "niagara catholic", "Niagara CDSB"],
  ["/guides/schools-outside-your-area/", "#move-board", "hamliton", "hamilton", "Hamilton"], ["/guides/ap-ib-schools/", "#apf", "otawa", "ottawa", "Ottawa"],
  ["/first-nation-schools/", "#fnf", "atawapiskat", "attawapiskat", "Attawapiskat"], ["/colleges-universities/", "#psf", "mcmastr", "mcmaster", "McMaster"]])
  test(`${path} finds "${typed}"`, async ({ page }) => {
    await page.goto(path);
    await page.locator(box).fill(typed);
    await expect(page.locator("[data-filter-status]").first()).toContainText(right);
    await expect(shown(page).first()).toContainText(found);
    await page.locator(box).fill("zzzz qqqq"); // nothing is close to this
    await expect(shown(page)).toHaveCount(0);
    await page.locator(box).fill("");
    await expect(page.locator("[data-filter-status]").first()).toBeEmpty();
  });

test("private schools are found by postal code, or by its first three characters", async ({ page }) => {
  await page.goto("/private-schools/");
  await page.locator("#prf").fill("L5B");
  await expect(shown(page).first()).toContainText("Northbridge Collegiate"); // the list follows the typing a moment later
  const area = await shown(page).count();
  expect(area).toBeGreaterThan(2);
  for (const code of ["L5B 9Z9", "l5b9z9"]) { // no school has this code: the area's are shown, and the page says so
    await page.locator("#prf").fill(code);
    await expect(shown(page)).toHaveCount(area);
    await expect(page.locator("[data-filter-status]")).toContainText("Showing results for “L5B”");
  }
  for (const near of ["L5B 3X1", "L5B"]) { // the code goes with the link, so the list opens on that area
    await page.goto("/search/?q=" + encodeURIComponent("private schools near " + near));
    await page.locator('[data-guides] a[href^="/private-schools/"]').click();
    await expect(page.locator("#prf")).toHaveValue(near);
    await expect(shown(page)).toHaveCount(area);
  }
  await page.goto("/private-schools/");
  await page.locator("#prf").fill("L5B 3X"); // still being typed
  await expect(shown(page)).toHaveCount(area);
  await page.locator("#prf").fill("montesori L5B 9Z9"); // a slip beside a code
  await expect(page.locator("[data-filter-status]")).toContainText("montessori L5");
  await expect(shown(page).first()).toContainText(/montessori/i);
  await page.goto("/private-schools/?q=" + encodeURIComponent("K4A 1A1")); // no private school there: the areas beside it
  await expect(page.locator("[data-filter-status]")).toContainText("Showing results for “K4”");
  await expect(shown(page).first()).toBeVisible();
  await page.goto("/search/?q=" + encodeURIComponent("montessori near L5B 3X1"));
  await expect(page.locator('[data-guides] a[href^="/private-schools/"]')).toHaveAttribute("href", "/private-schools/?q=montessori%20L5B%203X1");
  await page.goto("/private-schools/?q=" + encodeURIComponent("montessori P6A 3M7")); // none in that area: everywhere
  await expect(page.locator("[data-filter-status]")).toContainText("Showing results for “");
  await expect(shown(page).first()).toContainText(/montessori/i);
  await page.goto("/search/?q=" + encodeURIComponent("best private schools in Toronto"));
  await page.locator('[data-guides] a[href^="/private-schools/"]').click();
  await expect(page.locator("#prf")).toHaveValue("toronto");
  expect(await shown(page).count()).toBeGreaterThan(50);
});

for (const [lang, words] of [["", [["cooking", "Hospitality"], ["computers", "Information"], ["cars", "Transportation"], ["trades", "Construction"], ["nursing", "Health"], ["truck driver", "Transportation"], ["health care", "Health"], ["culinary arts", "Hospitality"], ["helth care", "Health"], ["IT", "Information"], ["nonprofit", "Non-Profit"], ["trucking", "Transportation"], ["environmental science", "Environment"]]],
  ["/fr", [["cuisine", "Hôtellerie"], ["informatique", "Technologie"], ["pompier", "Justice"], ["TI", "Technologie"], ["menuisier", "Construction"], ["ingénierie", "Fabrication"]]]])
  test("a sector is found by everyday words " + (lang || "/en"), async ({ page }) => {
    await page.goto(lang + "/guides/shsm/");
    const cards = page.locator("[data-sector]:visible");
    for (const [typed, name] of words) {
      await page.locator("#shsm-q").fill(typed);
      await expect(cards.filter({ hasText: name }).first(), typed).toBeVisible();
      await expect.poll(() => cards.count(), typed).toBeLessThan(6); // the list follows the typing a moment later
    }
    await page.locator("#shsm-q").fill("zzzz");
    await expect(cards).toHaveCount(0);
  });

test("a misspelled college or university is still recognized", async ({ page }) => {
  await page.goto("/search/?q=mcmastr");
  await expect(page.locator("[data-ps-named] a").first()).toHaveAttribute("href", "/university/mcmaster-university/");
  await expect(page.locator("[data-results]")).toContainText("Showing results for “mcmaster”");
  await page.goto("/postsecondary/universities/programs/");
  await page.locator("#dg-q").fill("nipising nursing"); // a university whose list we don't have
  await expect(page.locator("main")).toContainText("This site has no program list for Nipissing University");
  await page.locator("#dg-q").fill("carlton engineering");
  await expect(page.locator("[data-dg-results] li").first()).toContainText("Carleton");
  await page.locator("#dg-q").fill("master"); // a word of its own, not a misspelled McMaster
  await expect(page.locator("[data-dg-note]")).not.toContainText("mcmaster");
});

test("one correction at a time, and none beside an empty list", async ({ page }) => {
  await page.goto("/search/?q=" + encodeURIComponent("brook university"));
  await expect(page.locator("[data-ps-named] a").first()).toHaveAttribute("href", "/university/brock-university/");
  await page.waitForLoadState("networkidle"); // the programs come after the college
  await expect(page.locator("[data-results]")).not.toContainText("book university");
  await page.goto("/");
  await page.locator("main input[type=search]").first().fill("brook university");
  await expect(page.locator('[role=option][href="/university/brock-university/"]')).toBeVisible();
  await page.goto("/search/?q=" + encodeURIComponent("carlton engineering")); // the same correction for the university and its programs: both show
  await expect(page.locator("[data-ps-named] a").first()).toHaveAttribute("href", "/university/carleton-university/");
  await expect(page.locator('[data-results] a[href*="/postsecondary/universities/programs/"]').first()).toBeVisible();
  await page.goto("/postsecondary/universities/programs/?q=" + encodeURIComponent("carlton university dentistry"));
  await expect(page.locator("main")).toContainText("No listed program matches that.");
  await expect(page.locator("main")).not.toContainText("Showing results for");
});
