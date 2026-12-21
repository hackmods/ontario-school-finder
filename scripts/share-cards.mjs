// Share pictures: the image a chat app or social site shows when someone shares a school, board or city page.
//
//   node scripts/share-cards.mjs            render what site/dist needs (after `python site/generate.py`)
//   node scripts/share-cards.mjs --sample   also print the size of the largest and the total
//
// site/generate.py decides what each card says and writes site/dist/static/og/manifest.json; every page's
// og:image already points at its file. This script draws each card once with the same browser the tests use and
// keeps it in pipeline/cache/og/ under a hash of its text and of the design below, so a rebuild only draws cards
// whose text changed. Cards carry a name and where the school is: never a result, which would read as a score
// and go stale. scripts/check_counts.py fails the build if a card a page points to is missing.
import { chromium } from "@playwright/test";
import { copyFileSync, existsSync, mkdirSync, readFileSync, renameSync, statSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const dist = join(root, "site", "dist", "static", "og");
const cache = join(root, "pipeline", "cache", "og");
const manifestPath = join(dist, "manifest.json");
if (!existsSync(manifestPath)) {
  console.error("site/dist/static/og/manifest.json is missing: run `python site/generate.py` first");
  process.exit(2);
}
const manifest = JSON.parse(readFileSync(manifestPath, "utf8"));
const font = readFileSync(join(root, "node_modules/@fontsource-variable/inter/files/inter-latin-ext-wght-normal.woff2")).toString("base64");
const fontLatin = readFileSync(join(root, "node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2")).toString("base64");
const logo = readFileSync(join(root, "site/static/img/brand-logo.svg"), "utf8").replace("<svg ", '<svg width="330" height="99" ');

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const titleSize = (t) => (t.length <= 24 ? 88 : t.length <= 40 ? 76 : t.length <= 60 ? 64 : t.length <= 85 ? 54 : 46);

const SHELL = `<!doctype html><html><head><meta charset="utf-8"><style>
  @font-face{font-family:Inter;src:url(data:font/woff2;base64,${fontLatin}) format("woff2");font-weight:100 900;unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+2074,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}
  @font-face{font-family:Inter;src:url(data:font/woff2;base64,${font}) format("woff2");font-weight:100 900}
  *{box-sizing:border-box}html,body{margin:0;width:1200px;height:630px;overflow:hidden;font-family:Inter,sans-serif;background:#f6f5f1;color:#15171b}
  svg{display:block}
  .card{position:relative;width:1200px;height:630px;padding:54px 72px 50px 88px;display:flex;flex-direction:column}
  .bar{position:absolute;left:0;top:0;bottom:0;width:22px}
  .mid{flex:1;display:flex;flex-direction:column;justify-content:center;min-height:0;padding:10px 0}
  .t{font-weight:750;letter-spacing:-.03em;line-height:1.08;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden;overflow-wrap:anywhere}
  .s{margin-top:22px;font-size:34px;line-height:1.3;color:#454a52;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}
  .foot{display:flex;justify-content:space-between;align-items:center;font-size:26px;font-weight:600;color:#454a52}
  .pill{display:inline-flex;align-items:center;gap:12px;padding:10px 22px;border-radius:999px;background:#fff;border:2px solid #d3d0c6;color:#15171b}
  .dot{width:18px;height:18px;border-radius:50%}
</style></head><body><div class="card"><div class="bar" id="bar"></div><div>${logo}</div>
<div class="mid"><div class="t" id="t"></div><div class="s" id="s"></div></div>
<div class="foot"><span id="m"></span><span>ontarioschoolfinder.ca</span></div></div></body></html>`;
// the cache key covers the design too: change SHELL or the sizes and every card is drawn again
const design = createHash("sha256").update(SHELL + titleSize.toString() + "32 colours").digest("hex").slice(0, 8);
const keyOf = (c) => createHash("sha256").update(design + JSON.stringify([c.t, c.s, c.m, c.c])).digest("hex").slice(0, 20);

mkdirSync(cache, { recursive: true });
const jobs = Object.entries(manifest.cards).map(([file, c]) => ({ file, c, src: join(cache, `${keyOf(c)}.png`) }));
const todo = jobs.filter((j) => !existsSync(j.src));
console.log(`${jobs.length} share pictures, ${todo.length} to draw`);

if (todo.length) {
  const browser = await chromium.launch(process.env.PW_CHROME ? { executablePath: process.env.PW_CHROME } : {}); // as in playwright.config.js
  let next = 0;
  let done = 0;
  await Promise.all(Array.from({ length: 6 }, async () => {
    const page = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
    await page.setContent(SHELL);
    await page.evaluate(() => document.fonts.ready);
    while (next < todo.length) {
      const j = todo[next++];
      await page.evaluate(({ c, size, m }) => {
        document.getElementById("bar").style.background = c.c;
        const t = document.getElementById("t");
        t.textContent = c.t;
        t.style.fontSize = size + "px";
        document.getElementById("s").textContent = c.s || "";
        document.getElementById("m").innerHTML = m;
      }, { c: j.c, size: titleSize(j.c.t), m: j.c.m ? `<span class="pill"><span class="dot" style="background:${esc(j.c.c)}"></span>${esc(j.c.m)}</span>` : "" });
      await page.screenshot({ path: j.src + ".raw", type: "png" });
      if (++done % 1000 === 0) console.log(`  drawn ${done}`);
    }
    await page.close();
  }));
  await browser.close();
  // a browser screenshot is a full-colour PNG of about 55 KB; scripts/shrink_cards.py makes it a 32-colour one
  const python = [process.env.PY, join(root, ".venv/Scripts/python.exe"), join(root, ".venv/bin/python")].find((p) => p && existsSync(p)) || "python";
  const list = join(cache, "to-shrink.txt");
  writeFileSync(list, todo.map((j) => j.src + ".raw").join("\n"));
  const r = spawnSync(python, [join(root, "scripts/shrink_cards.py"), list], { stdio: "inherit" });
  if (r.status !== 0) {
    console.error("could not shrink the pictures (is Pillow installed? pip install -r requirements.txt)");
    process.exit(1);
  }
  for (const j of todo) renameSync(j.src + ".raw", j.src); // only a shrunk picture ever gets a cache name
}
let total = 0;
let largest = 0;
for (const j of jobs) {
  const out = join(dist, `${j.file}.png`);
  mkdirSync(dirname(out), { recursive: true });
  copyFileSync(j.src, out);
  const n = statSync(out).size;
  total += n;
  largest = Math.max(largest, n);
}
console.log(`wrote ${jobs.length} pictures to site/dist/static/og (${(total / 1e6).toFixed(1)} MB, largest ${(largest / 1024).toFixed(0)} KB)`);
