// A public page as plain text with its links, for the two readers of board and college pages (docs/PLAYBOOK.md §3).
//   node scripts/read-page.mjs <address> [words to look for, as a pattern]
// Follows robots.txt and says REFUSED when the site does not want to be read: leave that page to a person.
import { read, links, plainText } from "./polite.mjs";

const [url, find] = process.argv.slice(2);
if (!url) { console.error("node scripts/read-page.mjs <address> [pattern]"); process.exit(2); }
const page = await read(url);
if (page.refused) { console.log(`REFUSED (${page.refused}): leave this page to a person`); process.exitCode = 3; }
else if (page.status !== 200) { console.log(`FAILED ${page.status || page.error} ${page.url}`); process.exitCode = 1; }
else show();

function show() {
  const body = page.text.replace(/<(script|style|noscript|svg)[\s\S]*?<\/\1>/gi, " ");
  const lines = body.split(/<(?:br|\/p|\/li|\/h\d|\/div|\/tr|\/td)[^>]*>/i).map(plainText).filter(Boolean);
  const re = find && new RegExp(find, "i");
  console.log(page.url);
  console.log((re ? lines.filter((l) => re.test(l)) : lines).join("\n").slice(0, 9000));
  console.log("--- links");
  for (const l of new Set(links(body, page.url).map(([u, t]) => `${t} -> ${u}`))) if (!re || re.test(l)) console.log(l.slice(0, 240));
}
