// Tell search engines that take IndexNow (Bing, Yandex, Seznam, Naver) which pages are new or changed.
//
//   node scripts/indexnow.mjs --before <file>   pages in the live sitemap that are not in <file>
//                                               (<file> = the sitemap saved before the deploy: new pages only)
//   node scripts/indexnow.mjs --all             every page in the live sitemap (after a data refresh)
//   add --dry-run to print what would be sent and send nothing
//
// The key is public by design: the site serves it at /<key>.txt (site/generate.py writes it), and this script
// checks that file is live before sending anything. scripts/publish.sh runs this after a deploy is confirmed.
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const SITE = (process.env.SITE_URL || "https://ontarioschoolfinder.ca").replace(/\/$/, "");
const args = process.argv.slice(2);
const dry = args.includes("--dry-run");
const all = args.includes("--all");
const before = args.includes("--before") ? args[args.indexOf("--before") + 1] : null;
if (!all && !before) {
  console.error("usage: node scripts/indexnow.mjs --before <saved sitemap> | --all  [--dry-run]");
  process.exit(2);
}

const locs = (xml) => [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);

async function main() {
  // the key file the build wrote: 32 hex characters, named after its own content
  const dist = join(root, "site", "dist");
  const key = readdirSync(dist).map((f) => /^([0-9a-f]{32})\.txt$/.exec(f)?.[1]).find((k) => k && readFileSync(join(dist, `${k}.txt`), "utf8").trim() === k);
  if (!key) {
    console.error("no IndexNow key file in site/dist (INDEXNOW_KEY=off?): nothing sent");
    return 0;
  }
  const live = await fetch(`${SITE}/${key}.txt`).then((r) => (r.ok ? r.text() : ""), () => "");
  if (live.trim() !== key) {
    console.error(`${SITE}/${key}.txt is not live yet: nothing sent`);
    return 1;
  }
  const now = locs(await fetch(`${SITE}/sitemap.xml`).then((r) => r.text()));
  let urls = now;
  if (before) {
    const old = new Set(locs(readFileSync(before, "utf8")));
    urls = now.filter((u) => !old.has(u));
  }
  console.log(`${now.length} pages in the live sitemap, ${urls.length} to send`);
  if (dry || !urls.length) {
    for (const u of urls.slice(0, 10)) console.log("  " + u);
    return 0;
  }
  const host = new URL(SITE).host;
  for (let i = 0; i < urls.length; i += 10000) {
    const batch = urls.slice(i, i + 10000);
    // Right after a deploy the old and new containers both answer for a minute or two, so IndexNow's own check
    // of the key file can hit the old one and refuse with 403 (seen 2026-11-28). Wait and try again.
    let r;
    for (let attempt = 1; attempt <= 4; attempt++) {
      r = await fetch("https://api.indexnow.org/indexnow", {
        method: "POST",
        headers: { "content-type": "application/json; charset=utf-8" },
        body: JSON.stringify({ host, key, keyLocation: `${SITE}/${key}.txt`, urlList: batch }),
      });
      console.log(`sent ${batch.length}: HTTP ${r.status}`);
      if (r.status !== 403 || attempt === 4) break;
      console.log("refused (key file not seen yet): trying again in 60 seconds");
      await new Promise((done) => setTimeout(done, 60000));
    }
    if (r.status >= 400) return 1;
  }
  return 0;
}
process.exitCode = await main();
