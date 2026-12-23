// S3: boards under provincial supervision get a badge and a note on the board page and a note on each school page,
// from site/board-supervision.json (two readers, the board's own page or Ontario's list). Boards not in the file show nothing.
const { test, expect } = require("@playwright/test");
const fs = require("fs");
const path = require("path");

const data = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "..", "site", "board-supervision.json"), "utf8"));
const shown = Object.entries(data.boards).filter(([, r]) => r.status === "under supervision" && r.checked_by && r.checked_by !== r.read_by);
const firstSchool = (board) => {
  const b = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "..", "site", "data", "boards", `${board.toLowerCase()}.json`), "utf8"));
  const s = (b.schools || [])[0];
  return typeof s === "string" ? s : s && (s.bsid || s.id);
};

test("at least one board is confirmed by two readers", () => {
  expect(shown.length).toBeGreaterThan(0);
});

for (const [board, r] of shown) {
  test(`${board}: board page badge and note, school page note`, async ({ page }) => {
    await page.goto(`/board/${board}/`);
    await expect(page.locator(".page-head [data-supervision]")).toHaveText("Under provincial supervision");
    const note = page.locator("[data-supervision-note]");
    await expect(note).toHaveCount(1);
    await expect(note).toContainText("Supervisor");
    await expect(note.locator(`a[href="${r.url}"]`)).toHaveCount(1);
    if (r.denominational) await expect(note).toContainText("denominational");
    // space between the note and the figures under it, and the same width as they are
    const nb = await note.boundingBox();
    const kb = await page.locator(".kpis").first().boundingBox();
    expect(kb.y - (nb.y + nb.height)).toBeGreaterThanOrEqual(12);
    expect(Math.abs(nb.width - kb.width)).toBeLessThan(2);
    const sid = firstSchool(board);
    await page.goto(`/school/${sid}/`);
    await expect(page.locator("[data-supervision-note]")).toContainText("before contacting a trustee");
  });
}

test("a board not under supervision shows nothing", async ({ page }) => {
  await page.goto("/board/B66150/"); // DSB Niagara
  await expect(page.locator("[data-supervision], [data-supervision-note]")).toHaveCount(0);
});

test("French board page", async ({ page }) => {
  const [board] = shown[0];
  await page.goto(`/fr/board/${board}/`);
  await expect(page.locator(".page-head [data-supervision]")).toHaveText("Sous supervision provinciale");
  await page.goto("/fr/board/B66052/"); // read from Ontario's list: the French page links to the French list
  await expect(page.locator("[data-supervision-note] a")).toHaveAttribute("href", data.boards.B66052.url_fr);
});

test("How it works and the page for school boards explain where the notice comes from", async ({ page }) => {
  await page.goto("/methodology/");
  await expect(page.locator("#board-info")).toContainText("Provincial supervision.");
  await expect(page.locator("#board-info")).toContainText("two readers");
  await page.goto("/for-school-boards/");
  await expect(page.locator("main")).toContainText("If it has ended, report a correction");
  await page.goto("/fr/for-school-boards/");
  await expect(page.locator("main")).toContainText("Supervision provinciale");
});
