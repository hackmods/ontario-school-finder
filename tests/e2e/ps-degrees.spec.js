// The undergraduate program search and the list on each university's page (docs/DECISIONS.md, December 21, 2026).
import { test, expect } from "@playwright/test";

const PAGE = "/postsecondary/universities/programs/";

for (const lang of ["", "/fr"]) {
  test("University program search finds, filters and shares " + (lang || "en"), async ({ page }) => {
    await page.goto(lang + PAGE);
    const rows = page.locator("[data-dg-results] li"), count = page.locator("[data-dg-count]");
    await expect(rows).toHaveCount(60);
    await page.locator("#dg-q").fill("nursing");
    await expect.poll(async () => (await rows.allInnerTexts()).every((s) => /nurs|infirm/i.test(s))).toBe(true);
    expect(await rows.count()).toBeGreaterThan(4);
    await page.locator("#dg-uni").selectOption("trent-university");
    await expect.poll(async () => (await rows.allInnerTexts()).every((s) => /Trent/.test(s))).toBe(true);
    await expect(count).not.toBeEmpty();
    await expect(page).toHaveURL(/\?q=nursing&university=trent-university$/);
    await page.reload();
    await expect(page.locator("#dg-uni")).toHaveValue("trent-university");
    await expect(rows.first()).toContainText("Trent");
    for (const href of await rows.locator("a").evaluateAll((a) => a.map((x) => x.href))) expect(new URL(href).hostname).toMatch(/trentu\.ca$/);
  });
}

test("A misspelled word is corrected in plain sight, and nothing is ranked", async ({ page }) => {
  await page.goto(PAGE + "?q=psycology");
  await expect(page.locator("[data-dg-note]")).toContainText("Showing results for “psychology”");
  const names = await page.locator("[data-dg-results] .t").allInnerTexts();
  const plain = names.map((n) => n.normalize("NFKD").toLowerCase().replace(/\p{M}/gu, "").replace(/[^a-z0-9]+/g, " ").trim());
  expect(plain).toEqual([...plain].sort());
  await expect(page.locator("main")).not.toContainText(/accepting applications|best|top \d/i);
});

test("Universities without a list are named with a link and a reason", async ({ page }) => {
  await page.goto(PAGE);
  const missing = page.locator("#not-listed ~ ul").first().locator("li");
  await expect(missing).toHaveCount(5);
  await expect(missing.filter({ hasText: "McMaster" }).locator("a")).toHaveAttribute("href", /mcmaster\.ca/);
});

test("A university's page lists its programs with the date checked", async ({ page }) => {
  await page.goto(PAGE);
  await page.locator("details.data-table summary").click();
  await page.locator("details.data-table a", { hasText: "Trent University" }).first().click();
  const section = page.locator("#programs");
  await expect(section).toContainText("Trent University listed on its website");
  await expect(section).toContainText("December 21, 2026");
  await expect(section.locator("a", { hasText: "Nursing" }).first()).toHaveAttribute("href", /trentu\.ca/);
});

const SHORTLIST = "/postsecondary/shortlist/", STORAGE = "osf-ps-saved-v1";
const seed = (page, items) => page.addInitScript(([key, value]) => localStorage.getItem(key) || localStorage.setItem(key, value), [STORAGE, JSON.stringify({ version: 1, items })]);
const stored = (page) => page.evaluate((key) => JSON.parse(localStorage.getItem(key)).items, STORAGE);

for (const lang of ["", "/fr"]) {
  test("A university program is saved, printed and removed " + (lang || "en"), async ({ page }) => {
    await page.goto(lang + PAGE + "?q=nursing&university=trent-university");
    const row = page.locator("[data-dg-results] li").first(), heart = row.locator("[data-ps-save]");
    const name = await row.locator(".t").innerText();
    await expect(heart).toHaveAttribute("aria-pressed", "false");
    await heart.press("Enter");
    await expect(heart).toHaveAttribute("aria-pressed", "true");
    await expect(heart).toBeFocused();
    await expect(page.locator("[data-ps-message]")).toContainText(name);
    // the list is drawn again as you type: the saved one stays marked, and pressing it again takes it off
    await page.locator("#dg-q").fill("");
    await page.locator("#dg-q").fill("nursing");
    await expect(heart).toHaveAttribute("aria-pressed", "true");
    await heart.click();
    expect(await stored(page)).toEqual([]);
    await heart.click();
    expect((await stored(page))[0].key).toMatch(/^degree:trent-university\/[a-z0-9-]+$/);

    await page.goto(lang + SHORTLIST);
    const item = page.locator("[data-choice]");
    await expect(item).toContainText(lang ? "Dans la liste de l’université lors de la vérification du 21 décembre 2026" : "Listed by the university when checked on December 21, 2026");
    await expect(item.locator("a").first()).toHaveAttribute("href", lang + "/university/trent-university/#programs");
    await expect(item.locator('a[href*="trentu.ca"]').first()).toBeVisible();
    await expect(item).toHaveAttribute("data-choice-school", "trent-university");
    await page.emulateMedia({ media: "print" });
    await expect(item).toBeVisible();
    await expect(item).toContainText(name);
    await expect(item.locator(".ps-choice-status")).toBeVisible();
    await expect(item.locator("[data-ps-remove]")).toBeHidden();
    await page.emulateMedia({ media: "screen" });
    await item.locator("[data-ps-remove]").click();
    await expect(item).toHaveCount(0);
    expect(await stored(page)).toEqual([]);
  });

  test("A program that left its list keeps its name and says so " + (lang || "en"), async ({ page }) => {
    await seed(page, [
      { key: "degree:trent-university/underwater-basketry", label: "Underwater Basketry · BA · Trent University" },
      { key: "degree:wilfrid-laurier-university/history", label: "History · Wilfrid Laurier University" },
      { key: "degree:nowhere/history", label: "History · Nowhere" },
    ]);
    await page.goto(lang + SHORTLIST);
    const items = page.locator("[data-choice]");
    await expect(items.nth(0)).toContainText("Underwater Basketry · BA · Trent University");
    await expect(items.nth(0)).toContainText(lang ? "N’est plus dans la liste de l’université sous ce nom lors de la vérification du 21 décembre 2026" : "No longer listed by the university under this name when checked on December 21, 2026");
    await expect(items.nth(0).locator('.ps-choice-status a[href*="trentu.ca"]')).toHaveText(lang ? "Liste de l’université" : "University’s list");
    await expect(items.nth(0).locator("time")).toHaveCount(0);
    await expect(items.nth(1)).toContainText(lang ? "La liste de l’université a changé" : "The university’s list changed");
    await expect(items.nth(2)).toContainText(lang ? "Fiche indisponible" : "Listing unavailable");
    await page.emulateMedia({ media: "print" });
    await expect(items.nth(0).locator(".ps-choice-status")).toBeVisible();
    await page.emulateMedia({ media: "screen" });
    await items.nth(0).locator("[data-ps-remove]").click();
    await expect(items).toHaveCount(2);
  });
}

test("A university set to link never has its saved programs called ended", async ({ page }) => {
  await page.route("**/data/ps-saved.json*", async (route) => {
    const index = await (await route.fetch()).json();
    for (const key of Object.keys(index)) if (key.startsWith("degree:trent-university/")) delete index[key];
    index["degree-list:trent-university"].checked = null;
    await route.fulfill({ json: index });
  });
  await seed(page, [{ key: "degree:trent-university/nursing", label: "Nursing · Trent University" }]);
  await page.goto(SHORTLIST);
  const item = page.locator("[data-choice]");
  await expect(item).toContainText("Nursing · Trent University");
  await expect(item).toContainText("This site now shows only a link to this university’s programs.");
  await expect(item).not.toContainText("No longer listed");
  await expect(item.locator('.ps-choice-status a[href*="trentu.ca"]')).toBeVisible();
});

test("The search explains the heart, and hides it when the browser blocks storage", async ({ page }) => {
  await page.goto(PAGE + "?q=nursing");
  const hearts = page.locator("[data-dg-results] [data-ps-save]"), hint = page.locator("[data-ps-save-hint]");
  await expect(hint).toBeVisible();
  await expect(hint.locator("a")).toHaveAttribute("href", SHORTLIST);
  await page.addInitScript(() => Object.defineProperty(window, "localStorage", { get() { throw new Error("blocked"); } }));
  await page.reload();
  await expect(page.locator("[data-ps-message]")).toContainText("unavailable");
  await expect(page.locator("[data-dg-results] a").first()).toBeVisible();
  await expect(hearts.first()).toBeHidden();
  await expect(hint).toBeHidden();
});

test("A university's page opens the search with that university chosen", async ({ page }) => {
  for (const lang of ["", "/fr"]) {
    await page.goto(lang + "/university/trent-university/#programs");
    await page.locator('#programs a[href*="?university="]').click();
    await expect(page.locator("#dg-uni")).toHaveValue("trent-university");
    await expect(page.locator("[data-dg-results] [data-ps-save]").first()).toBeVisible();
  }
});

test("Saving fits the search and the shortlist at every width", async ({ page }) => {
  for (const lang of ["", "/fr"]) {
    await page.goto(lang + PAGE);
    const heart = page.locator("[data-dg-results] [data-ps-save]").first();
    if (await heart.getAttribute("aria-pressed") !== "true") await heart.click(); // both languages share one list
    for (const path of [PAGE, SHORTLIST]) {
      await page.goto(lang + path);
      await expect(page.locator(path === PAGE ? "[data-dg-results] [data-ps-save]" : "[data-choice]").first()).toBeVisible();
      await page.evaluate(() => document.fonts.ready);
      for (const width of [375, 768, 1280, 1920, 2560]) {
        await page.setViewportSize({ width, height: 900 });
        const m = await page.evaluate(() => ({
          over: document.documentElement.scrollWidth - innerWidth,
          hearts: [...document.querySelectorAll("[data-dg-results] li")].every((li) => {
            const a = li.querySelector("a").getBoundingClientRect(), b = li.querySelector("button").getBoundingClientRect(), box = li.getBoundingClientRect();
            return b.width >= 44 && b.height >= 44 && b.left >= a.right && box.right - b.right <= 1;
          }),
        }));
        expect(m, `${lang}${path} at ${width}`).toEqual({ over: expect.any(Number), hearts: true });
        expect(m.over).toBeLessThanOrEqual(1);
      }
    }
  }
});
