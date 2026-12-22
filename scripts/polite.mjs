// Reading other people's websites politely, for the scripts that need more than one page of a site: robots.txt with
// wildcards and Allow lines, one request at a time per site with a pause, and a stop at the first refusal.
export const UA = "Mozilla/5.0 (compatible; link-check)";
const PAUSE = 1200;
const last = new Map(), robots = new Map(), refused = new Set();
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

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

async function request(url) {
  const host = new URL(url).host, w = (last.get(host) || 0) + PAUSE - Date.now();
  last.set(host, Math.max(Date.now(), (last.get(host) || 0) + PAUSE));
  if (w > 0) await wait(w);
  try {
    const r = await fetch(url, { headers: { "User-Agent": UA }, signal: AbortSignal.timeout(20000) });
    return { status: r.status, url: r.url, text: /html|text|xml/.test(r.headers.get("content-type") || "") ? await r.text() : "" };
  } catch (e) { return { status: 0, url, text: "", error: e.cause?.code || e.name }; }
}

/** {status, url, text}, or {refused: why} when the site says no. A site that refuses once isn't asked again. */
export async function read(url, hop = 0) {
  const at = new URL(url);
  if (refused.has(at.host)) return { refused: "already refused" };
  if (!robots.has(at.host)) robots.set(at.host, request(new URL("/robots.txt", url).href).then((r) => (r.status === 200 && !/<html/i.test(r.text) ? r.text : "")));
  if (!allowed(await robots.get(at.host), url)) return { refused: "robots.txt" };
  const page = await request(url);
  if ([401, 403, 429].includes(page.status) || /just a moment|client challenge|attention required/i.test(page.text.slice(0, 3000))) { refused.add(at.host); return { refused: String(page.status) }; }
  if (new URL(page.url).host !== at.host && hop < 2) return read(page.url, hop + 1);
  return page;
}

const NAMED = { amp: "&", nbsp: " ", rsquo: "’", lsquo: "‘", eacute: "é", egrave: "è", agrave: "à", ccedil: "ç", ndash: "–", quot: '"' };
export const plainText = (html) => html.replace(/<[^>]+>/g, " ").replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16)))
  .replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(Number(d))).replace(/&([a-z]+);/gi, (m, n) => NAMED[n.toLowerCase()] ?? " ").replace(/\s+/g, " ").trim();
/** Every link on the page: [address, words]. */
export const links = (html, base) => [...html.matchAll(/<a\b[^>]*href="([^"#]+)"[^>]*>([\s\S]*?)<\/a>/gi)].flatMap(([, h, t]) => {
  try { const u = new URL(h.replace(/&amp;/g, "&"), base).href; return /^https?:/.test(u) ? [[u, plainText(t)]] : []; } catch { return []; }
});
