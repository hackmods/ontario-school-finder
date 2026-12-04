"""Private schools, as a directory only: the Ministry's "Private school contact information" list.

    python -m pipeline.private            -> site/private-schools.json

The site lists private schools so a family can see what else is nearby; it never compares them with
publicly funded schools, because the Ministry publishes no results for them (see docs/DECISIONS.md).
Kept from the list: name, school number, address, level, whether the school offers or has applied to
offer credits toward the Ontario Secondary School Diploma, program type, special conditions, association
and website. Left out on purpose: principal's name, email and fax.

The list has no coordinates, so each address is placed with the same Natural Resources Canada geolocator
the main pipeline uses (one request a second, cached in pipeline/cache/geocode.json, so a re-run only
looks up new addresses). A school whose address can't be placed is still listed, without a map point.

The output is committed, like site/school-links.json, so the site builds without re-running this.
Refresh it when the Ministry publishes a new list: update PRIVATE_RESOURCE in pipeline/sources.py, run this, review
the printed counts, and re-run the website check (scripts/check-school-links.mjs <out> --private).

First Nation schools on the list (the Ministry marks them "First Nation") are not private schools: they are run by
a First Nation or its education authority and funded mainly by the federal government. Each one that has a record
in site/first-nation/schools.json is left out here and has a page as a First Nation school instead (the main
pipeline checks that every one is accounted for)."""
from __future__ import annotations

import json
import re
import sys
import time
from collections import Counter
from datetime import date
from pathlib import Path

import openpyxl

from . import config, fetch
from .sources import OGL_ON, PRIVATE_RESOURCE

FIRST_NATION_RECORDS = config.ROOT / "site" / "first-nation" / "schools.json"
OUT = config.ROOT / "site" / "private-schools.json" if hasattr(config, "ROOT") else Path(__file__).resolve().parents[1] / "site" / "private-schools.json"

COLUMNS = ["School Name", "School Number", "OSSD Credits Offered", "Suite", "PO Box", "Street Address", "City", "Province", "Postal Code",
           "Telephone Number", "School Website", "School Level", "School Special Conditions Type", "Program Type", "Association Membership"]
LEVELS = {"Elementary": "elementary", "Secondary": "secondary", "Elem/Sec": "both"}
ONTARIO = (41.6, 56.9, -95.2, -74.3)  # south, north, west, east: a geocoder hit outside this is not used
SMALL_WORDS = {"of", "the", "on", "and", "de", "du", "la", "le", "sur"}


def clean(v) -> str | None:
    s = re.sub(r"\s+", " ", str(v)).strip() if v is not None else ""
    return s or None


_WORD_OK = re.compile(r"^(Mc|Mac|O['’]|D['’]|St\.?$|Ste\.?$)?[A-ZÀ-Ý]?[a-zà-ÿ.'’]*$")


def tidy_city(c: str | None) -> str | None:
    """A few rows are in capitals or odd case (PICKERING, MIlton, Richmond hill): show them like the rest."""
    if not c:
        return None
    words = [w for w in re.split(r"[\s-]+", c) if w]
    odd = any(not (w[0].isupper() and _WORD_OK.match(w)) and w.lower() not in SMALL_WORDS for w in words)
    if odd:
        parts = re.split(r"([\s-])", c.lower())
        c = "".join(p if p in SMALL_WORDS and i else p.capitalize() for i, p in enumerate(parts))
    return c


def tidy_postal(p: str | None) -> str | None:
    p = re.sub(r"[^A-Za-z0-9]", "", p or "").upper()
    return f"{p[:3]} {p[3:]}" if re.fullmatch(r"[A-Z]\d[A-Z]\d[A-Z]\d", p) else None


def tidy_website(w: str | None) -> str | None:
    """Most rows give a bare domain ("www.school.ca"); a few are free text. Keep only what is a web address."""
    if not w or " " in w.strip():
        return None
    w = w.strip()
    if not re.match(r"^https?://", w, re.I):
        w = "https://" + w
    m = re.match(r"^(https?)://([^/\s]+)(/\S*)?$", w, re.I)
    if not m or "." not in m[2] or "@" in m[2]:
        return None
    return f"{m[1].lower()}://{m[2].lower()}{m[3] or '/'}"


def tidy_association(a: str | None) -> str | None:
    if not a or a.lower() in {"no", "no association membership", "other"}:
        return None
    a = a.replace("–", "-")
    return re.sub(r"^The (League of Canadian Reformed School Societies)$", r"\1", a)


def ossd(v: str | None) -> str | None:
    if not v:
        return None
    return "applied" if v.lower().startswith("applied") else "offers"


def load() -> tuple[list[dict], dict]:
    path = fetch.download(PRIVATE_RESOURCE["id"], PRIVATE_RESOURCE["url"], expect="xlsx")
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    rows = ws.iter_rows(values_only=True)
    header = [clean(h) for h in next(rows)]
    missing = [c for c in COLUMNS if c not in header]
    if missing:
        raise fetch.SchemaChanged(f"{PRIVATE_RESOURCE['id']}: columns missing from the private school list: {missing}")
    ix = {c: header.index(c) for c in COLUMNS}
    out = []
    for r in rows:
        g = lambda c: clean(r[ix[c]])  # noqa: E731
        num = re.sub(r"\D", "", g("School Number") or "")
        if not g("School Name") or len(num) != 6:
            continue
        level = LEVELS.get(g("School Level") or "")
        if level is None:
            raise fetch.SchemaChanged(f"{PRIVATE_RESOURCE['id']}: unknown School Level {g('School Level')!r}")
        postal = tidy_postal(g("Postal Code"))
        special = g("School Special Conditions Type")
        out.append({
            "number": num, "name": g("School Name"), "level": level, "ossd": ossd(g("OSSD Credits Offered")),
            "address": g("Street Address"), "suite": g("Suite"), "po_box": g("PO Box"), "city": tidy_city(g("City")), "postal_code": postal,
            "fsa": postal[:3] if postal else None, "phone": g("Telephone Number"), "website": tidy_website(g("School Website")),
            "program_type": g("Program Type"), "special": None if not special or special.lower() == "not applicable" else special,
            "association": tidy_association(g("Association Membership")), "lat": None, "lon": None, "geocode": None,
        })
    numbers = Counter(s["number"] for s in out)
    dupes = [n for n, c in numbers.items() if c > 1]
    if dupes:
        raise fetch.SchemaChanged(f"{PRIVATE_RESOURCE['id']}: school numbers repeat: {dupes[:5]}")
    entry = fetch.manifest_entry(PRIVATE_RESOURCE["id"]) or {}
    source = {"source_id": PRIVATE_RESOURCE["id"], "title": f"{PRIVATE_RESOURCE['title']} ({PRIVATE_RESOURCE['label']})", "publisher": PRIVATE_RESOURCE["publisher"],
              "url": PRIVATE_RESOURCE["url"], "landing": PRIVATE_RESOURCE["landing"], "licence": OGL_ON[0], "licence_url": OGL_ON[1],
              "retrieved": (entry.get("retrieved") or date.today().isoformat())[:10]}
    return sorted(out, key=lambda s: s["name"].lower()), source


def _fsa_box(fsa: str | None) -> tuple[float, float, float, float] | None:
    """South, north, west, east of a postal area's outline, from the main pipeline's output."""
    f = config.OUT / "fsa" / f"{fsa}.json"
    if not fsa or not f.exists():
        return None
    g = (json.loads(f.read_text(encoding="utf-8")).get("boundary") or {})
    pts = []

    def walk(c):
        if c and isinstance(c[0], (int, float)):
            pts.append(c)
        else:
            for x in c or []:
                walk(x)
    walk(g.get("coordinates"))
    if not pts:
        return None
    return (min(p[1] for p in pts), max(p[1] for p in pts), min(p[0] for p in pts), max(p[0] for p in pts))


GEOCODER = "https://www.geolocator.api.geo.ca/geolocation/en/locate"
_cache: dict | None = None


def lookup(address: str, city: str | None, postal: str | None):
    """One address from the Natural Resources Canada geolocator, sharing the main pipeline's cache file and keys.

    Unlike pipeline.build.geocode this asks once: the service answers some requests with HTTP 500 for a while,
    and three slow retries per address made a 30-minute job take hours. An error is not cached, so the next run
    asks again; a real "nothing found" is cached like any answer. Returns a hit, None, or "error"."""
    global _cache
    if _cache is None:
        _cache = json.loads(config.GEOCODE_CACHE.read_text(encoding="utf-8")) if config.GEOCODE_CACHE.exists() else {}
    key = f"{address}|{city}|{postal}"
    if key in _cache:
        return _cache[key]
    time.sleep(1.1)  # stay under the service's fair use (one request a second)
    try:
        r = fetch.session().get(GEOCODER, params={"q": ", ".join(x for x in [address, city, "Ontario"] if x)}, timeout=20)
        if r.status_code != 200:
            return "error"
        js = r.json()
    except Exception:  # noqa: BLE001 (a time-out or a bad answer is the same to us: ask again next run)
        return "error"
    hit = None
    for x in js if isinstance(js, list) else []:
        title = x.get("title", "")
        if "Ontario" not in title and not (postal and title.startswith(postal[:3])):
            continue
        lon, lat = x["geometry"]["coordinates"][:2]
        hit = {"lat": round(lat, 6), "lon": round(lon, 6), "match": title, "precision": x.get("qualifier", "")}
        break
    _cache[key] = hit
    if len(_cache) % 25 == 0:
        save_cache()
    return hit


def save_cache() -> None:
    if _cache is not None:
        config.GEOCODE_CACHE.parent.mkdir(parents=True, exist_ok=True)
        config.GEOCODE_CACHE.write_text(json.dumps(_cache, indent=1, sort_keys=True), encoding="utf-8")


ADDRESS_LEVEL = re.compile(r"POSITION|ADDRESS")  # the same rule as pipeline.build.address_level
PAD = 0.02  # about 2 km: postal areas are outlines of delivery routes, and a school can sit just over the line


def place(schools: list[dict], limit: int | None = None) -> Counter:
    """Coordinates from the street address, kept only when they fall in the school's own postal area.

    The geolocator answers a street it can't find with a place of the same name somewhere else (an address in
    "North York" came back as a hamlet 20 km away), so every answer is checked against the outline of the
    postal area in the school's postal code. Former municipalities are the usual cause, so a miss is tried
    again as Toronto (M postal codes) and then without the city. A school that still can't be placed is
    listed without a map point: never guessed."""
    tally = Counter()
    done = 0
    for s in schools:
        if not s["address"] or not s["city"]:
            tally["no address"] += 1
            continue
        if limit is not None and done >= limit:
            break
        done += 1
        if done % 100 == 0:
            print(f"  looked up {done}", file=sys.stderr, flush=True)
        box = _fsa_box(s["fsa"])
        tries = [s["city"]] + (["Toronto"] if (s["postal_code"] or "").startswith("M") and s["city"] != "Toronto" else []) + [None]
        for n, city in enumerate(tries):
            hit = lookup(s["address"], city, s["postal_code"])
            if hit == "error":
                tally["service errors (tried again next run)"] += 1
                continue
            if not hit:
                continue
            # Only an answer for the street address itself counts. The service also answers with the middle of
            # the street (INTERPOLATED_CENTROID) or a named place or intersection (LOCATION); inside the right
            # postal area those look plausible but can be a kilometre or two off, and the page says the point is
            # "placed from the street address".
            if not ADDRESS_LEVEL.search(hit.get("precision") or ""):
                continue
            if box:
                ok = box[0] - PAD <= hit["lat"] <= box[1] + PAD and box[2] - PAD <= hit["lon"] <= box[3] + PAD
            else:  # no outline to check against: inside Ontario is all that can be asked
                ok = ONTARIO[0] <= hit["lat"] <= ONTARIO[1] and ONTARIO[2] <= hit["lon"] <= ONTARIO[3]
            if ok:
                s["lat"], s["lon"], s["geocode"] = hit["lat"], hit["lon"], "address"
                tally["placed" if n == 0 else "placed on a second try"] += 1
                break
        else:
            tally["not placed"] += 1
    return tally


def first_nation_numbers() -> set[str]:
    """Ministry numbers of the First Nation schools kept out of this directory (see site/first-nation/schools.json):
    those with a First Nation school page, and those taken down at a community's request (never relisted as private)."""
    if not FIRST_NATION_RECORDS.exists():
        return set()
    recs = json.loads(FIRST_NATION_RECORDS.read_text(encoding="utf-8"))
    return {s["ministry_number"] for s in [*recs.get("schools", []), *recs.get("withdrawn", [])] if s.get("ministry_number")}


def main(argv: list[str]) -> int:
    limit = int(argv[argv.index("--limit") + 1]) if "--limit" in argv else None
    schools, source = load()
    fn = first_nation_numbers()
    moved = [s for s in schools if s["number"] in fn]
    schools = [s for s in schools if s["number"] not in fn]
    print(f"{len(moved)} First Nation schools left out (they have First Nation school pages)")
    print(f"{len(schools)} private schools in the list; levels {dict(Counter(s['level'] for s in schools))}; "
          f"offer or applied for diploma credits {sum(1 for s in schools if s['ossd'])}; with a website {sum(1 for s in schools if s['website'])}")
    tally = place(schools, limit)
    save_cache()
    print(f"placing addresses: {dict(tally)}")
    OUT.write_text(json.dumps({"_about": "Built by `python -m pipeline.private` from the Ministry's private school contact list. Do not edit by hand.",
                               "source": source, "built": date.today().isoformat(), "schools": schools}, ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8", newline="\n")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
