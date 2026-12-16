"""check.sh step 3: generated page counts must equal the pipeline's school, board and FSA counts."""
import json
import sys
from pathlib import Path

from check_program_pages import check as check_program_pages

root = Path(__file__).resolve().parent.parent
meta = json.loads((root / "site" / "data" / "meta.json").read_text(encoding="utf-8"))["counts"]
dist = root / "site" / "dist"
pages = {
    "schools": len(list((dist / "school").glob("*/index.html"))),
    "boards": len(list((dist / "board").glob("*/index.html"))),
    "fsas": len(list((dist / "fsa").glob("*/index.html"))),
}
data = {
    "schools": len(list((root / "site" / "data" / "schools").glob("*.json"))),
    "boards": len(list((root / "site" / "data" / "boards").glob("*.json"))),
    "fsas": len(list((root / "site" / "data" / "fsa").glob("*.json"))),
}
ok = True
# First Nation schools are a system of their own: the two totals must add up to every school page
if meta.get("provincial", meta["schools"]) + meta.get("first_nation", 0) != meta["schools"]:
    ok = False
    print(f"MISMATCH provincial {meta.get('provincial')} + First Nation {meta.get('first_nation')} != schools {meta['schools']}")
for k in pages:
    status = "ok" if pages[k] == meta[k] == data[k] else "MISMATCH"
    ok &= status == "ok"
    print(f"{k:8s} pages {pages[k]:5d}  data files {data[k]:5d}  pipeline {meta[k]:5d}  {status}")
# city and town pages: one per place in the school list (site/cities.py), in both languages, all in the sitemap
sys.path.insert(0, str(root / "site"))
import cities  # noqa: E402

places = cities.build({p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (root / "site" / "data" / "schools").glob("*.json")})
# /sitemap.xml is an index of one sitemap per kind of page and language (sitemaps/<kind>-<lang>.xml)
sitemap = "".join(p.read_text(encoding="utf-8") for p in sorted((dist / "sitemaps").glob("*.xml"))) if (dist / "sitemaps").exists() else ""
for label, n in [("cities", len(list((dist / "city").glob("*/index.html")))), ("cities fr", len(list((dist / "fr" / "city").glob("*/index.html")))),
                 ("in sitemap", sitemap.count("<loc>https://ontarioschoolfinder.ca/city/") if "ontarioschoolfinder.ca" in sitemap else len(places))]:
    status = "ok" if n == len(places) else "MISMATCH"
    ok &= status == "ok"
    print(f"{label:10s} pages {n:5d}  places {len(places):5d}  {status}")
# share pictures: every card a page points to must have been drawn (node scripts/share-cards.mjs)
og = dist / "static" / "og"
cards = json.loads((og / "manifest.json").read_text(encoding="utf-8"))["cards"] if (og / "manifest.json").exists() else {}
drawn = sum(1 for f in cards if (og / f"{f}.png").exists())
status = "ok" if cards and drawn == len(cards) else "MISMATCH (run: node scripts/share-cards.mjs)"
ok &= status == "ok"
print(f"{'share pics':10s} drawn {drawn:5d}  needed {len(cards):5d}  {status}")
# private school directory: one page per school in site/private-schools.json, in both languages
priv = json.loads((root / "site" / "private-schools.json").read_text(encoding="utf-8"))["schools"] if (root / "site" / "private-schools.json").exists() else []
for label, n in [("private", len(list((dist / "private-school").glob("*/index.html")))), ("private fr", len(list((dist / "fr" / "private-school").glob("*/index.html"))))]:
    status = "ok" if n == len(priv) else "MISMATCH"
    ok &= status == "ok"
    print(f"{label:10s} pages {n:5d}  listed {len(priv):5d}  {status}")
# colleges and universities: one page per institution in site/data/post-secondary.json, in both languages
psj = root / "site" / "data" / "post-secondary.json"
ps_n = len(json.loads(psj.read_text(encoding="utf-8"))["institutions"]) if psj.exists() else 0
for label, sub in [("college+uni", ""), ("col+uni fr", "fr/")]:
    n = sum(len(list((dist / f"{sub}{t}").glob("*/index.html"))) for t in ("college", "university"))
    status = "ok" if n == ps_n else "MISMATCH"
    ok &= status == "ok"
    print(f"{label:10s} pages {n:5d}  listed {ps_n:5d}  {status}")
for must in ["index.html", "cities/index.html", "private-schools/index.html", "colleges-universities/index.html", "fr/colleges-universities/index.html", "first-nation-schools/index.html", "for-first-nations/index.html", "redirects.map", "guides/index.html", "for-school-boards/index.html", "whats-new/index.html", "search/index.html", "map/index.html", "compare/index.html", "about/index.html", "methodology/index.html", "data/index.html", "404.html", "sitemap.xml"]:
    if not (dist / must).exists():
        print(f"missing {must}")
        ok = False
ok = check_program_pages(root) and ok
sys.exit(0 if ok else 1)
