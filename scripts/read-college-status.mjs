// Reads the intake statuses that colleges publish on their own sites, once a month (docs/PLAYBOOK.md, "Monthly program statuses").
//   node scripts/read-college-status.mjs [college-id ...] [--out <folder>] [--samples <folder>]
// One file per college: site/post-secondary/college-status/<id>.json. A college whose page changed shape, shows a word we don't
// know, or refuses automated reading keeps its last file, and the run ends with exit code 1 and the reason.
// Rules: the college's own site only, robots.txt first, 2 seconds between requests to one site (5 where it asks), no other user
// agent, no retry after a refusal. A program that isn't listed is left out: it is never called closed or suspended.
// Only the status for Canadian applicants is kept where a college shows two. --samples parses saved pages, for the tests.
import fs from "node:fs";
import path from "node:path";
import { chromium } from "@playwright/test";

const AGENT = "ontario-school-finder-linkcheck/1.0", DIR = new URL("../site/post-secondary/college-status/", import.meta.url);
const args = process.argv.slice(2), opt = (n) => (args.includes(n) ? args.splice(args.indexOf(n), 2)[1] : null);
const samples = opt("--samples"), out = opt("--out"), only = args;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// The colleges' words, in this site's five. A word that isn't here stops that college's reading.
const WORDS = { open: "open", available: "open", "accepting applications": "open", waitlisted: "waitlisted", waitlist: "waitlisted",
  closed: "closed", suspended: "suspended", "coming soon": "soon", "opening soon": "soon" };
const MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split(" ");
/** "Sep 2027", "2027 September", "11-Jan-2027", "April 05, 2027" and "Fall 2027" (St. Clair) as "2027-09". */
export function term(s) {
  const year = /\b(20\d\d)\b/.exec(s)?.[1], word = (/[a-z]{3,}/i.exec(s)?.[0] || "").toLowerCase();
  const m = MONTHS.indexOf(word.slice(0, 3)) + 1 || { fall: 9, winter: 1, spring: 5 }[word];
  if (!year || !m) throw Error(`a start date we can't read: "${s}"`);
  return `${year}-${String(m).padStart(2, "0")}`;
}
export function status(s) {
  const v = WORDS[s.trim().toLowerCase()];
  if (!v) throw Error(`a status we don't know: "${s.trim()}"`);
  return v;
}

// Each `rows` runs in a blank browser page on the parsed HTML (scripts never run, nothing else loads) and returns raw text.
const txt = `const t = (e) => (e?.textContent || "").replace(/\\s+/g, " ").trim(), all = (q, r = d) => [...r.querySelectorAll(q)];`;
const COLLEGES = {
  "algonquin-college": {
    source: "https://www.algonquincollege.com/ro/admissions/programs/", least: 80,
    // the college's own list, one page per term, shown inside its admissions pages
    pages: (y) => [[y, "W"], [y, "S"], [y, "F"], [y + 1, "W"], [y + 1, "S"]].map(([a, b]) => `https://acsis.algonquincollege.com/misc/admissions_new.aspx?term=${a}${b}`),
    rows: `return all("table.detailTable tr").slice(1).map((r) => { const c = all("td", r); const cred = t(c[2]?.querySelector("i")); return { name: t(c[2]?.querySelector("font")).replace(/ - [\\d.]+ (Year|Week|Month)\\(s\\)$/, ""), credential: /(Ontario College [^()]*?|Bachelor[^()]*|Honours[^()]*)( Program)?\\)/.exec(cred)?.[1] || null, parttime: /part-time/i.test(cred), campus: t(c[1]), code: t(c[0]), url: c[0]?.querySelector("a")?.getAttribute("href"), term: t(c[3]), status: t(c[4]) }; }).filter((r) => !r.parttime)`, // it names the credential only for graduate certificates
    campus: { AO: "Online", WO: "Ottawa", PM: "Pembroke", PE: "Perth" },
  },
  "niagara-college": {
    source: "https://www.niagaracollege.ca/enrolmentservices/admissions/availability/", least: 80,
    rows: `return all("#program-list .single-program").flatMap((r) => { const li = all(".program-details li", r).map(t), f = (k) => li.find((x) => x.startsWith(k))?.slice(k.length).trim(); const a = r.querySelector("h4 a"); return all(".single-term", r).map((s) => ({ name: t(a), credential: f("Credential Awarded:"), campus: t(r.querySelector(".campus")).replace(/ Campus$/, ""), code: f("Code:"), url: a.getAttribute("href"), term: t(s.querySelector(".term-info")), status: t(s.querySelector(".status")) })); })`,
  },
  "mohawk-college": {
    source: "https://www.mohawkcollege.ca/programs/search", least: 100, applicants: "all", // one status for everyone, and no start date
    rows: `return all(".jsfilter-row").map((r) => { const a = r.querySelector('a[href^="/programs/"]'); return { name: t(a), credential: (r.getAttribute("data-field-accreditation") || "").replace(/-/g, " "), campus: null, code: null, url: a?.getAttribute("href"), term: null, status: r.getAttribute("data-field-program-status") }; })`,
  },
  "st-clair-college": {
    source: "https://www.stclaircollege.ca/programs", least: 90, applicants: "all",
    rows: `const term = t(all("p span").find((s) => /^(Fall|Winter|Spring) 20\\d\\d$/.test(t(s)))); return all('[class*="program-status--"]').filter((r) => r.querySelector('a[href^="/programs/"]')).map((r) => { const a = r.querySelector("a"), small = a.querySelector("small"), code = t(small).replace(/^- */, ""); small?.remove(); return { name: t(a), credential: null, campus: null, code, url: a.getAttribute("href"), term, status: /program-status--(\\w+)/.exec(r.className)[1] }; })`,
  },
  "conestoga-college": {
    source: "https://www.conestogac.on.ca/fulltime", least: 90,
    list: `return all('a[href*="/fulltime/"]').map((a) => a.getAttribute("href").split(/[?#]/)[0]).filter((h) => /\\/fulltime\\/[a-z0-9-]+$/.test(h) && !/open-programs|\\/(search|areas|apply)/.test(h))`,
    rows: `const cred = all("strong").find((s) => /^Credential:?$/.test(t(s)))?.parentElement; return all(".fa-canadian-maple-leaf").map((i) => { const s = i.nextElementSibling; if (!s?.matches("span.small")) return null; let box = i, head; while (box && !head) { box = box.parentElement; head = all("span.text-uppercase", box || d).map(t).find((x) => /20\\d\\d/.test(x)); } if (!head) return null; const [when, campus] = head.split("|"); return { name: t(d.querySelector("h1")), credential: t(cred).replace(/^Credential: */, ""), campus: (campus || "").trim(), code: null, url: "", term: when.replace(/ - AD.*/, "").trim(), status: t(s) }; }).filter(Boolean)`,
  },
  "durham-college": {
    source: "https://durhamcollege.ca/programs-and-courses", least: 80,
    list: `return all("table tbody.list a.ocas").map((a) => a.getAttribute("href"))`,
    rows: `const f = (k) => t(all("dt").find((x) => t(x) === k)?.nextElementSibling); return all("table.dcIntakeTable tbody tr").map((r) => { const c = all("td", r); return { name: t(d.querySelector("h1")), credential: f("Credential"), campus: f("Campus") || f("Location") || null, code: f("OCAS Code") || null, url: "", term: t(c[0]), status: t(c[1]) }; })`,
  },
  "fanshawe-college": {
    source: "https://www.fanshawec.ca/programs-and-courses", least: 90,
    maps: ["https://www.fanshawec.ca/sitemap.xml?page=1", "https://www.fanshawec.ca/sitemap.xml?page=2"], program: /^https:\/\/www\.fanshawec\.ca\/programs\/[a-z0-9-]+$/, suffix: "/next",
    rows: `const box = d.querySelector(".program-availability-wrapper .views-element-container"), f = (k) => t(d.querySelector(".field--name-field-" + k + " .field__item")); const part = box && all("*", box).find((e) => !e.children.length && /^Part[ -]Time Offerings$/i.test(t(e))); return box ? all(".views-row", box).filter((r) => !part || part.compareDocumentPosition(r) & 2).map((r) => ({ name: t(d.querySelector("h1")), credential: f("program-type"), campus: t(r.querySelector(".offering-location")), code: f("program-code"), url: "", term: t(r.querySelector(".views-field-field-catalog-id")), status: t(r.querySelector(".views-field-field-program-intake-status")) })) : []`,
  },
  "fleming-college": {
    source: "https://flemingcollege.ca/programs/a-z", least: 40, delay: 5000,
    list: `return all("div[data-filterable][data-guid]").map((e) => e.getAttribute("data-guid"))`,
    rows: `return all(".ProgramIntakes .tab-pane").map((r) => { const f = (k) => t(all("p.title-text", r).find((x) => t(x) === k)?.nextElementSibling); return { name: t(d.querySelector("h1:not(.visually-hidden)")), credential: f("Credential"), campus: f("Location").replace(/ Campus$/, ""), code: f("Program Code"), url: "", term: t(r.querySelector("h5")), status: f("Domestic Availability") }; })`,
    skip: /^(not available$|start an apprenticeship|internal application)/i, // never explained; another route; for Fleming's own students only
  },
  "sheridan-college": { skip: /^not available$/i, // not explained by the college
    source: "https://www.sheridancollege.ca/programs", least: 80,
    maps: ["https://www.sheridancollege.ca/sitemap.xml"], program: /^https:\/\/www\.sheridancollege\.ca\/programs\/[a-z0-9-]+$/,
    rows: `return all(".program-availability--desktop .program-availability__container").filter((b) => !/part-time/i.test(t(b)) || /full-time/i.test(t(b))).flatMap((b) => all("tbody tr", b).map((r) => { const s = all(".program-status > div", r).find((x) => t(x.querySelector(".sr-only")) === "Domestic"); return { name: t(d.querySelector("h1")), credential: t(b.querySelector("h3")), campus: t(r.querySelector(".program-availability__campus")).replace(/ Campus \\(.*/, ""), code: t(b.querySelector(".field-code")), url: "", term: t(r.querySelector("td")), status: s ? t(s).replace(/^Domestic */, "") : "" }; }))`,
  },
};

/** May this address be read? robots.txt rules for every reader, and for AI readers by name. */
export function allowed(robots, address) {
  const groups = []; let open = null;
  for (const line of robots.split(/\r?\n/)) {
    const m = /^\s*(user-agent|allow|disallow)\s*:\s*([^#]*)/i.exec(line); if (!m) continue;
    const key = m[1].toLowerCase(), v = m[2].trim();
    if (key === "user-agent") { if (!open || open.rules.length) groups.push(open = { agents: [], rules: [] }); open.agents.push(v.toLowerCase()); } else open?.rules.push([key, v]);
  }
  const u = new URL(address), where = u.pathname + u.search;
  const ok = (rules) => { const hit = rules.filter(([, v]) => v && new RegExp("^" + v.replace(/[.+?^{}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*").replace(/\\?\$$/, "$")).test(where)).sort((a, b) => b[1].length - a[1].length || (a[0] === "allow" ? -1 : 1))[0]; return !hit || hit[0] === "allow"; };
  return groups.filter((g) => g.agents.some((a) => a === "*" || /claude|anthropic/.test(a))).every((g) => ok(g.rules));
}

async function reader(delay) {
  const robots = new Map(); let last = 0;
  const get = async (url) => { await sleep(Math.max(0, last + delay - Date.now())); try { return await fetch(url, { headers: { "User-Agent": AGENT }, signal: AbortSignal.timeout(45000) }); } finally { last = Date.now(); } };
  return async (url) => {
    const host = new URL(url).origin;
    if (!robots.has(host)) { const r = await get(host + "/robots.txt"); if (r.status !== 404 && !r.ok) throw Error(`robots.txt answered ${r.status}`); robots.set(host, r.ok ? await r.text() : ""); }
    if (!allowed(robots.get(host), url)) throw Error("robots.txt doesn't allow " + url);
    const r = await get(url);
    if ([401, 403, 429].includes(r.status)) throw Error(`refused (${r.status}): a person has to read ${url}`);
    return { ok: r.ok, status: r.status, url: r.url, html: await r.text() };
  };
}

const parse = (page, code, html) => page.evaluate(([c, h]) => new Function("d", c)(new DOMParser().parseFromString(h, "text/html")), [txt + code, html]);

/** "www.conestogac.on.ca" -> "conestogac.on.ca", "acsis.algonquincollege.com" -> "algonquincollege.com" */
const site = (u) => new URL(u).hostname.split(".").slice(/\.on\.ca$/.test(new URL(u).hostname) ? -3 : -2).join(".");

export function tidy(college, rows, base) {
  const seen = new Set(), kept = [];
  for (const r of rows) {
    if (college.skip?.test(r.status || "")) continue;
    if (!r.name || !r.status) throw Error("a row without a name or a status: " + JSON.stringify(r).slice(0, 160));
    let url = new URL(r.url || base, base); url.protocol = "https:"; url.hash = "";
    if (site(url) !== site(college.source)) url = new URL(college.source); // a joint program kept on a partner's site
    const row = { name: r.name, credential: r.credential || null, campus: college.campus?.[r.campus] || r.campus || null, code: r.code || null, term: r.term ? term(r.term) : null, status: status(r.status), url: url.href };
    const key = JSON.stringify(row);
    if (!seen.has(key)) { seen.add(key); kept.push(row); }
  }
  return kept;
}

async function read(id, page, today) {
  const c = COLLEGES[id], go = await reader(c.delay || 2000); let pages, rows = [], silent = 0; const unknown = new Set();
  if (c.maps) { pages = []; for (const m of c.maps) { const r = await go(m); if (!r.ok) throw Error(`${m} answered ${r.status}`); pages.push(...[...r.html.matchAll(/<loc>\s*([^<\s]+)/g)].map((x) => x[1]).filter((u) => c.program.test(u))); } pages = pages.map((u) => u + (c.suffix || "")); }
  else if (c.list) { const r = await go(c.source); pages = (await parse(page, c.list, r.html)).map((h) => new URL(h, r.url).href); }
  else pages = c.pages ? c.pages(+today.slice(0, 4) + (today.slice(5) > "10-31" ? 1 : 0)) : [c.source];
  pages = [...new Set(pages)];
  const single = !c.maps && !c.list;
  if (!single && pages.length < c.least) throw Error(`only ${pages.length} program pages found: has the list changed?`);
  for (const url of pages) {
    const r = await go(url);
    if (!r.ok) { if (single || r.status >= 500) throw Error(`${url} answered ${r.status}`); silent++; continue; }
    let found = [];
    try { found = tidy(c, await parse(page, c.rows, r.html), single ? r.url : url.replace(new RegExp((c.suffix || "$^") + "$"), "")); }
    catch (e) { if (!/a status we don't know/.test(e.message)) throw e; unknown.add(e.message); }
    if (!found.length) silent++;
    rows.push(...found);
  }
  if (unknown.size) throw Error([...unknown].join("; "));
  const programs = new Set(rows.map((r) => r.name + "|" + r.credential)).size;
  if (programs < c.least) throw Error(`only ${programs} programs with a status (expected ${c.least} or more): has the page changed?`);
  return { id, source: c.source, read: today, applicants: c.applicants || "domestic", pages: pages.length, pages_without_status: silent, rows: rows.sort((a, b) => a.name.localeCompare(b.name) || (a.term || "").localeCompare(b.term || "") || a.url.localeCompare(b.url)) };
}

const browser = await chromium.launch({ executablePath: process.env.PW_CHROME || undefined });
const today = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Toronto" }).format(new Date());
let failed = 0;
await Promise.all((only.length ? only : Object.keys(COLLEGES)).map(async (id) => {
  const page = await browser.newPage();
  try {
    if (!COLLEGES[id]) throw Error("no reader for this college");
    if (samples) { const c = COLLEGES[id]; const rows = tidy(c, await parse(page, c.rows, fs.readFileSync(path.join(samples, id + ".html"), "utf8")), c.source); console.log(id, JSON.stringify(rows)); return; }
    const data = await read(id, page, today), folder = out ? path.resolve(out) : DIR;
    fs.mkdirSync(folder, { recursive: true });
    const { rows, ...head } = data;
    fs.writeFileSync(out ? path.join(folder, id + ".json") : new URL(id + ".json", DIR), JSON.stringify(head).slice(0, -1) + ',"rows":[\n' + rows.map((r) => " " + JSON.stringify(r)).join(",\n") + "\n]}\n");
    console.log(`${id}: ${rows.length} statuses, ${new Set(rows.map((r) => r.name)).size} programs, ${data.pages} pages read, ${data.pages_without_status} without a status`);
  } catch (e) { failed++; console.log(`${id}: STOPPED. ${e.message}`); }
}));
await browser.close();
process.exitCode = failed ? 1 : 0;
