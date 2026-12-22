// Working website addresses for schools whose entry in the Ministry's list is dead or empty (site/school-links.json).
//   node scripts/find-school-websites.mjs            look, and list what would be added
//   node scripts/find-school-websites.mjs --write    also add it to site/school-websites.json
//   ... B66141 B66060                                only these boards
// It looks for the school's name among the links on its board's own school directory pages, opens what it finds, and
// keeps an address only when that page names the school. Two schools of a board with the same name are left alone.
import fs from "node:fs";
import { read, links, plainText } from "./polite.mjs";

const FILE = "site/school-websites.json", store = JSON.parse(fs.readFileSync(FILE, "utf8"));
const norm = (s) => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[’'`.]/g, "").replace(/[^a-z0-9]+/g, " ").replace(/\b(saint|sainte|ste)\b/g, "st").trim();
const GENERIC = /\b(public|school|elementary|secondary|catholic|separate|high|the|ecole|elementaire|secondaire|publique|catholique|junior|senior|ps|ss|ces|css|es|eec|esc|eep|esp|collegiate|institute|vocational|and|of|de|du|des|la|le|les|l|d)\b/g;
const core = (s) => norm(s).replace(GENERIC, " ").replace(/\s+/g, " ").trim();
const named = (u) => { const { host, pathname } = new URL(u); return pathname === "/" ? host.split(".")[0] : ""; }; // ancastermeadow.hwdsb.on.ca
const site = (u) => new URL(u).host.split(".").slice(-2).join(".");
const DIRECTORY = /\b(our schools|schools|find a school|all schools|school (directory|list|listing|profiles)|(elementary|secondary) schools|(nos|liste des|trouver une) ecoles?|ecoles|repertoire)\b/;

const schools = fs.readdirSync("site/data/schools").map((f) => JSON.parse(fs.readFileSync(`site/data/schools/${f}`, "utf8"))).filter((s) => s.board_number);
const dead = JSON.parse(fs.readFileSync("site/school-links.json", "utf8")).schools;
const need = Map.groupBy(schools.filter((s) => (!s.website || dead[s.bsid]) && !store.schools[s.bsid]), (s) => s.board_number);
const found = {}, report = [];

async function board(list) {
  const { board_website: home, board_name: name, board_number: number } = list[0];
  const front = home ? await read(home) : { refused: "no address" };
  if (front.refused || front.status !== 200) { report.push([name, list.length, 0, front.refused ? `refused: ${front.refused}` : `failed: ${front.status}`]); return; }
  let pool = links(front.text, front.url);
  const directories = [...new Set(pool.filter(([u, t]) => DIRECTORY.test(norm(t)) && site(u) === site(front.url)).map(([u]) => u))].slice(0, 9);
  for (const d of directories) { const p = await read(d); if (p.status === 200) pool = pool.concat(links(p.text, p.url)); }
  let n = 0;
  for (const s of list) {
    const k = core(s.name);
    if (!k || schools.filter((x) => x.board_number === number && core(x.name) === k).length > 1) continue;
    const options = [...new Set(pool.filter(([u, t]) => (core(t) === k || named(u) === k.replace(/ /g, "")) && !/\.(pdf|docx?)$|google\.|facebook|twitter|instagram/i.test(u)).map(([u]) => u))].slice(0, 3);
    for (const u of options) {
      const p = await read(u);
      const title = plainText(p.text?.match(/<title[^>]*>([^<]*)/i)?.[1] || "") + " " + plainText(p.text?.match(/<h1[^>]*>([\s\S]*?)<\/h1>/i)?.[1] || "");
      if (p.status === 200 && ` ${core(title)} `.includes(` ${k} `)) { found[s.bsid] = p.url; n++; break; }
    }
  }
  report.push([name, list.length, n, `${directories.length} directory pages`]);
}

const only = process.argv.slice(2).filter((a) => /^B\d{5}$/.test(a));
const queue = [...need].filter(([b]) => !only.length || only.includes(b)).map(([, list]) => list), asked = queue.flat().length;
await Promise.all(Array.from({ length: 12 }, async () => { while (queue.length) await board(queue.shift()); }));
const uses = Map.groupBy(Object.entries(found), ([, u]) => u);
for (const same of uses.values()) if (same.length > 1) for (const [id] of same) delete found[id]; // one page for two schools proves neither
for (const r of report.sort((a, b) => b[1] - a[1])) console.log(r.join(" | "));
console.log(`${Object.keys(found).length} addresses found for ${asked} schools`);
if (process.argv.includes("--write")) {
  store.schools = Object.fromEntries(Object.entries({ ...store.schools, ...found }).sort(([a], [b]) => a.localeCompare(b)));
  store.checked = new Date().toLocaleDateString("en-CA", { timeZone: "America/Toronto" });
  fs.writeFileSync(FILE, JSON.stringify(store, null, 1) + "\n");
}
