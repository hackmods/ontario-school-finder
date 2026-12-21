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
