// Share pictures: the image shown when a school, board or city page is shared (scripts/share-cards.mjs).
const { test, expect } = require("@playwright/test");

async function card(page, url) {
  await page.goto(url);
  const og = await page.locator('meta[property="og:image"]').getAttribute("content");
  const path = new URL(og).pathname + new URL(og).search;
  const r = await page.request.get(path);
  const body = await r.body();
  return { og, path, status: r.status(), type: r.headers()["content-type"], bytes: body.length, width: body.readUInt32BE(16), height: body.readUInt32BE(20),
    palette: body[25] === 3, twitter: await page.locator('meta[name="twitter:image"]').getAttribute("content") };
}

test.describe("share pictures", () => {
  test("a school has its own picture: 1200 by 630, small, versioned, and the same one in French", async ({ page }) => {
    const en = await card(page, "/school/000078/");
    expect(en.path).toMatch(/^\/static\/og\/s\/000078\.png\?v=[0-9a-f]+$/);
    expect(en.status).toBe(200);
    expect(en.type).toContain("image/png");
    expect([en.width, en.height]).toEqual([1200, 630]);
    expect(en.palette).toBe(true);          // a palette PNG: about 15 KB, not 55
    expect(en.bytes).toBeLessThan(30000);
    expect(en.twitter).toBe(en.og);
    await expect(page.locator('meta[property="og:image:alt"]')).toHaveAttribute("content", "A A Wright Public School");
    const fr = await card(page, "/fr/school/000078/");
    expect(fr.path).toBe(en.path);
  });

  test("boards and cities have one per language; other pages keep the site picture", async ({ page }) => {
    const b = await card(page, "/board/B66036/");
    expect(b.path).toMatch(/^\/static\/og\/b\/B66036\.png\?v=/);
    expect(b.status).toBe(200);
    const bf = await card(page, "/fr/board/B66036/");
    expect(bf.path).toMatch(/^\/static\/og\/b\/B66036-fr\.png\?v=/);
    expect(bf.status).toBe(200);
    const c = await card(page, "/city/oakville/");
    expect(c.path).toMatch(/^\/static\/og\/c\/oakville\.png\?v=/);
    expect([c.status, c.width, c.height]).toEqual([200, 1200, 630]);
    for (const url of ["/", "/guides/", "/private-school/882408/", "/fsa/N8A/"]) {
      await page.goto(url);
      await expect(page.locator('meta[property="og:image"]')).toHaveAttribute("content", /\/static\/img\/og\.png\?v=/);
    }
  });

  test("every picture a page points to exists", async ({ page }) => {
    const m = await (await page.request.get("/static/og/manifest.json")).json();
    const files = Object.keys(m.cards);
    expect(files.length).toBeGreaterThan(6000);
    // spot-check a spread rather than fetch thousands
    for (const f of [files[0], files[Math.floor(files.length / 3)], files[Math.floor(files.length / 2)], files[files.length - 1]]) {
      expect((await page.request.get(`/static/og/${f}.png`)).status(), f).toBe(200);
    }
    // a card says who and where, never a result
    for (const c of Object.values(m.cards).slice(0, 500)) expect(`${c.t} ${c.s} ${c.m}`).not.toMatch(/%/);
  });
});
