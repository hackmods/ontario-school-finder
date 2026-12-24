// School, board, city and list pages stay a readable length on phones, and nothing is lost (audit 5, step 4).
const { test, expect } = require("@playwright/test");

const height = (page) => page.evaluate(() => document.documentElement.scrollHeight);
const TARGET = 10_000;

test.describe("phones", () => {
  test.use({ viewport: { width: 390, height: 844 } });
  for (const lang of ["", "/fr"]) {
    for (const path of ["/city/toronto/", "/city/ottawa/", "/city/hamilton/", "/board/b66052/", "/board/b66060/", "/board/b66150/", "/whats-new/", "/private-schools/", "/cities/", "/methodology/", "/first-nation-schools/",
      "/guides/kindergarten-registration-by-board/", "/guides/who-can-enrol/", "/guides/schools-outside-your-area/", "/guides/ap-ib-schools/", "/guides/common-questions/", "/for-organizations/", "/data/dictionary/"]) {
      test(`${lang}${path} is under ${TARGET} px`, async ({ page }) => {
        await page.goto(lang + path);
        await expect.poll(() => height(page)).toBeLessThan(TARGET);
      });
    }
    test(`${lang || "/en"} a full school page is under 11,000 px`, async ({ page }) => {
      await page.goto(`${lang}/school/456110/`); // results, programs, dates and board information all present
      await expect.poll(() => height(page)).toBeLessThan(11_000);
    });
  }

  test("a board's schools start with eight, and its filters still reach every one", async ({ page }) => {
    await page.goto("/board/b66052/");
    const rows = page.locator("[data-filter-list] li[data-level]:visible");
    await expect(rows).toHaveCount(8);
    await expect(page.locator("#schools .az-group:visible")).not.toHaveCount(0);
    for (const g of await page.locator("#schools .az-group:visible").all()) await expect(g.locator("li:visible")).not.toHaveCount(0); // no letter without schools
    await page.locator("#schools .limit-more").click();
    expect(await rows.count()).toBeGreaterThan(500);
    await page.reload();
    await expect(rows).toHaveCount(8);
    await page.locator("#schools input[type=search]").fill("york mills");
    await expect(rows.first()).toContainText("York Mills");
    await page.goto("/board/b66052/");
    await page.locator("#schools button[data-filter=secondary]").click();
    expect(await rows.count()).toBeGreaterThan(80);
  });

  test("a letter in the A to Z bar opens the list there", async ({ page }) => {
    await page.goto("/board/b66052/");
    await page.locator('#schools .az a[href="#az-W"]').click();
    await expect(page.locator("#az-W li").first()).toBeInViewport();
  });

  test("a city's folded part opens from its heading and from a link", async ({ page }) => {
    await page.goto("/city/toronto/");
    const list = page.locator("#private .tiles");
    await expect(list).toBeHidden();
    await page.locator("#private h2 button").click();
    await expect(list).toBeVisible();
    await page.goto("/city/toronto/#french-immersion");
    await page.reload();
    await expect(page.locator("#french-immersion h3")).toBeInViewport();
  });

  test("filtering a city's schools searches all of them", async ({ page }) => {
    await page.goto("/city/toronto/");
    await page.locator("#schools [data-filter-input]").fill("york mills");
    await expect(page.locator("#schools li[data-filter-item]:visible").first()).toContainText("York Mills");
  });

  // the script that shortens lists used to hide the matches when it loaded after the words were typed: "Showing 1 of 423", and none shown
  test("a filter used before the page finished loading still shows its matches", async ({ page }) => {
    await page.route("**/phone-fold.js*", async (route) => { await new Promise((done) => setTimeout(done, 1500)); await route.continue(); });
    for (const [path, box, words, row, name] of [
      ["/city/toronto/", "#schools [data-filter-input]", "york mills", "#schools li[data-filter-item]", "York Mills"],
      ["/board/b66052/", "[data-filter-text]", "york mills", "#schools li[data-level]", "York Mills"],
      ["/postsecondary/supports/", "#resource-search", "windsor", ".student-row", "Windsor"],
    ]) {
      const loaded = page.waitForResponse("**/phone-fold.js*");
      await page.goto(path, { waitUntil: "commit" });
      await page.locator(box).fill(words);
      await loaded;
      await page.waitForTimeout(300);
      await expect(page.locator(`${row}:visible`).first(), path).toContainText(name);
    }
  });

  test("words in the address filter the whole list", async ({ page }) => {
    await page.goto("/city/toronto/?q=york+mills");
    await expect(page.locator("#schools li[data-filter-item]:visible").first()).toContainText("York Mills");
    await page.reload();
    await expect(page.locator("#schools li[data-filter-item]:visible").first()).toContainText("York Mills");
  });

  test("a link to a source opens the folded sources", async ({ page }) => {
    await page.goto("/school/456110/");
    await expect(page.locator("#sources h2 button")).toHaveAttribute("aria-expanded", "false");
    await page.locator('#programs a[href^="#src-"], #overview a[href^="#src-"]').first().click();
    await expect(page.locator("#sources h2 button")).toHaveAttribute("aria-expanded", "true");
  });
});

test("wider screens show everything", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto("/city/toronto/");
  await expect(page.locator("#private .tiles li").last()).toBeVisible();
  await expect(page.locator(".fold-btn, .limit-more")).toHaveCount(0);
});

test.describe("without JavaScript", () => {
  test.use({ viewport: { width: 390, height: 844 }, javaScriptEnabled: false });
  test("nothing is folded away", async ({ page }) => {
    await page.goto("/board/b66052/");
    expect(await page.locator("#schools li[data-level]:visible").count()).toBeGreaterThan(500);
    await page.goto("/school/456110/");
    await expect(page.locator("#questions li").first()).toBeVisible();
  });
});

// The browser's own smooth scroll used to add its last step after ours: thousands of pixels on a slow phone.
test("a slow phone: a link straight to a letter lands on it", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  await page.goto("/board/b66052/#az-W");
  const top = () => page.evaluate(() => Math.round(document.getElementById("az-W").getBoundingClientRect().top));
  await expect.poll(top, { timeout: 20_000 }).toBeLessThan(250);
  await page.waitForTimeout(2500); // past any smooth scroll
  expect(await top()).toBeGreaterThan(-5);
  expect(await top()).toBeLessThan(250);
});

// Long lists above the place get shorter while the browser is still scrolling to it.
for (const to of ["/school/011517/#in-building", "/colleges-universities/#universities", "/postsecondary/intakes/#universities"]) {
  test("phones: a link to " + to + " lands there, and a reload keeps the reader's place", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 900 });
    await page.goto(to);
    const top = () => page.evaluate(() => Math.round(document.getElementById(location.hash.slice(1)).getBoundingClientRect().top));
    await expect(page.locator(".limit-more").first()).toBeAttached(); // the lists are short now
    await page.waitForTimeout(1200); // past any smooth scroll
    expect(await top()).toBeGreaterThan(-5);
    expect(await top()).toBeLessThan(250);
    await page.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
    await page.waitForTimeout(300);
    await page.reload();
    await page.waitForTimeout(1200);
    expect(await page.evaluate(() => scrollY)).toBeLessThan(200);
  });
}
