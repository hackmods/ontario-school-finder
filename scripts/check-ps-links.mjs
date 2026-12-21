// Opens every outside link kept in site/post-secondary/*.json once and sorts the answers. No packages, no build needed,
// so the weekly GitHub job (.github/workflows/links.yml) can run it as is:
//   node scripts/check-ps-links.mjs [report.md]
// gone:     404, 410 or no such site, twice in a row. Someone should replace or remove these.
// refused:  401, 403, 429 and other bot checks. The page may be fine: a person opens it. Never a reason to remove a link,
//           and never retried with another user agent.
// trouble:  time-outs and server errors, which usually clear by the next run.
// Exits 0 whatever it finds (the report is the result), 1 only when it could not check at all.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const DIR = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "site", "post-secondary");
const AGENT = "ontario-school-finder-linkcheck/1.0";
const HOSTS = 24, WAIT = 1500, TIMEOUT = 20_000;

const links = new Map(); // address -> the first place it is used
const walk = (value, where) => {
  if (typeof value === "string") {
    if (/^https?:\/\/[^\s{}]+$/.test(value) && !links.has(value)) links.set(value, where);
  } else if (Array.isArray(value)) value.forEach((v) => walk(v, where));
  else if (value) for (const [k, v] of Object.entries(value)) walk(v, `${where.split(" ")[0]} ${value.id || value.name || where.split(" ").slice(1).join(" ") || k}`);
};
for (const f of fs.readdirSync(DIR).filter((f) => f.endsWith(".json") && f !== "identity-ledger.json")) {
  walk(JSON.parse(fs.readFileSync(path.join(DIR, f), "utf8")), f.replace(".json", ""));
}

const pause = (ms) => new Promise((done) => setTimeout(done, ms));
async function open(url) {
  try {
    const r = await fetch(url, { redirect: "follow", signal: AbortSignal.timeout(TIMEOUT), headers: { "User-Agent": AGENT } });
    await r.body?.cancel();
    return r.status;
  } catch (error) {
    return error.cause?.code || error.name;
  }
}
const kind = (answer) => (answer >= 200 && answer < 400 ? "ok" : [404, 410, "ENOTFOUND"].includes(answer) ? "gone"
  : answer >= 400 && answer < 500 ? "refused" : "trouble");

const found = { ok: [], gone: [], refused: [], trouble: [] };
const hosts = [...Map.groupBy(links.keys(), (url) => new URL(url).host).values()].sort((a, b) => b.length - a.length);
async function worker() {
  for (let urls; (urls = hosts.shift());) {
    for (const url of urls) { // one at a time on one site
      let answer = await open(url);
      if (kind(answer) === "gone" || kind(answer) === "trouble") {
        await pause(WAIT * 2);
        answer = await open(url);
      }
      found[kind(answer)].push({ url, answer, where: links.get(url) });
      await pause(WAIT);
    }
  }
}
await Promise.all(Array.from({ length: HOSTS }, worker));

const list = (rows) => rows.sort((a, b) => a.where.localeCompare(b.where)).map((r) => `- \`${r.answer}\` ${r.url} (${r.where})`).join("\n");
const report = [`Checked ${links.size} links on ${new Date().toISOString().slice(0, 10)}: ${found.ok.length} fine, ${found.gone.length} gone, ${found.refused.length} refused an automated check, ${found.trouble.length} had trouble.`,
  found.gone.length ? `## Gone: replace or remove\n${list(found.gone)}` : "",
  found.refused.length ? `## Refused an automated check: a person should open these\nThese pages may be fine.\n${list(found.refused)}` : "",
  found.trouble.length ? `## Trouble: usually clears by itself\n${list(found.trouble)}` : ""].filter(Boolean).join("\n\n") + "\n";
if (process.argv[2]) fs.writeFileSync(process.argv[2], report);
if (process.env.GITHUB_OUTPUT) fs.appendFileSync(process.env.GITHUB_OUTPUT, `gone=${found.gone.length}\n`);
console.log(report);
if (!links.size || found.trouble.length === links.size) {
  console.error("Nothing could be checked.");
  process.exit(1);
}
