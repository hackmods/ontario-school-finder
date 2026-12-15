"""City and town pages: schools grouped by the place in their mailing address (the Ministry contact list's
"city"), which is the name families search by: Scarborough and Wallaceburg, not only Toronto and Chatham-Kent.

Spellings that differ only in punctuation (St. Catharines / St Catharines, Sault Ste. Marie / Sault-Ste-Marie)
are one place; the most common spelling is shown."""
from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter, defaultdict

SMALL = 5  # a place with fewer schools than this also lists the closest schools outside it
NEARBY_PLACES = 8


def slug(name: str | None) -> str:
    t = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    t = t.replace(".", "").replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def tidy_municipality(m: str | None) -> str | None:
    """The Ministry writes "Chatham-Kent, Municipality of"; show "Municipality of Chatham-Kent"."""
    if not m:
        return None
    if ", " in m:
        name, kind = m.rsplit(", ", 1)
        if kind.lower().endswith(" of"):
            return f"{kind} {name}"
    return m


def _km(a: tuple[float, float], b: tuple[float, float]) -> float:
    (y1, x1), (y2, x2) = a, b
    p = math.pi / 180
    h = math.sin((y2 - y1) * p / 2) ** 2 + math.cos(y1 * p) * math.cos(y2 * p) * math.sin((x2 - x1) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def build(schools: dict[str, dict]) -> dict[str, dict]:
    by = defaultdict(list)
    for s in schools.values():
        k = slug(s.get("city"))
        if k:
            by[k].append(s)
    places = {}
    for k, ss in by.items():
        spellings = Counter(s["city"].strip() for s in ss)
        top = max(spellings.values())
        name = sorted((n for n, c in spellings.items() if c == top), key=lambda n: (-len(n), n))[0]
        pts = [(s["lat"], s["lon"]) for s in ss if s.get("lat") is not None and s.get("lon") is not None]
        muni = Counter(m for m in (s.get("municipality") for s in ss) if m).most_common(1)
        places[k] = {
            "slug": k, "name": name, "ids": [s["bsid"] for s in sorted(ss, key=lambda s: s["name"])],
            "lat": sum(p[0] for p in pts) / len(pts) if pts else None, "lon": sum(p[1] for p in pts) / len(pts) if pts else None,
            "municipality_raw": muni[0][0] if muni else None, "municipality": tidy_municipality(muni[0][0]) if muni else None,
            "fsas": sorted({s["fsa"] for s in ss if s.get("fsa")}),
        }
    located = [p for p in places.values() if p["lat"] is not None]
    groups = municipality_groups(places, by)
    for p in places.values():
        near = []
        if p["lat"] is not None:
            here = (p["lat"], p["lon"])
            near = sorted(((_km(here, (q["lat"], q["lon"])), q) for q in located if q is not p), key=lambda t: t[0])[:NEARBY_PLACES]
        p["near_places"] = [{"slug": q["slug"], "name": q["name"], "count": len(q["ids"]), "km": round(d)} for d, q in near]
        g = groups.get(p["slug"])
        p["same_municipality"] = [q for q in g["places"] if q["slug"] != p["slug"]][:24] if g else []
        if g:
            p["municipality"] = g["name"]
            # the box at the top of the page (D5): only where one municipality spreads over several big address places
            p["muni_group"] = g if g["box"] else None
        else:
            p["muni_group"] = None
    return places


def _stem(m: str | None) -> str | None:
    """'Toronto, City of' -> 'Toronto'. The Ministry's list writes the municipality's kind after a comma."""
    return m.rsplit(", ", 1)[0].strip() if m else None


def municipality_groups(places: dict[str, dict], by: dict[str, list[dict]]) -> dict[str, dict]:
    """Address places that the Ministry's list puts in the same municipality: Toronto, North York, Scarborough,
    Etobicoke, York and East York are all "Toronto, City of" (D5, status check 2026-12-14). Used for the box at the top
    of a city page and the "Also in" chips. Nothing is inferred from names; two guards keep the list's slips out:

    - by name, not kind: the list writes Hamilton's schools as "Hamilton, Township of" and "Hamilton, City of", so a
      place joins by the municipality's name, and the group is called by its kind only when every row agrees;
    - by distance: a place whose schools sit more than MUNI_KM from the group's largest place is left out (the list
      files schools in Gores Landing, near Cobourg, under Hamilton, and Gogama under Greater Sudbury).

    Returns {place slug: group}; group = {name, short, main, places [{slug, name, count, main}], total, box}."""
    members = defaultdict(list)
    for p in places.values():
        st = _stem(p["municipality_raw"])
        if st:
            members[st].append(p)
    out = {}
    for st, ps in members.items():
        if len(ps) < 2:
            continue
        main = max(ps, key=lambda p: (len(p["ids"]), p["name"]))
        if main["lat"] is not None:
            far = [p for p in ps if p is not main and (p["lat"] is None or _km((main["lat"], main["lon"]), (p["lat"], p["lon"])) > MUNI_KM)]
            for p in far:
                p["municipality"] = None  # the list's municipality for it is doubtful: no badge rather than a wrong one
            ps = [p for p in ps if id(p) not in {id(q) for q in far}]
        if len(ps) < 2:
            continue
        rows = Counter(s.get("municipality") for p in ps for s in by[p["slug"]] if _stem(s.get("municipality")) == st)
        name = tidy_municipality(next(iter(rows))) if len(rows) == 1 else st
        total = sum(len(p["ids"]) for p in ps)
        listed = [{"slug": p["slug"], "name": p["name"], "count": len(p["ids"]), "main": p is main}
                  for p in sorted(ps, key=lambda p: (p is not main, -len(p["ids"]), p["name"]))]
        # a box only where the municipality's other address places hold many of its schools (not two hamlets of a township)
        box = total >= MUNI_BOX_MIN and len(main["ids"]) <= total * MUNI_BOX_SHARE
        # "short" is the bare name ("Toronto" for "Toronto, City of"): it reads naturally in a sentence in both languages
        g = {"name": name, "short": st, "main": {"slug": main["slug"], "name": main["name"], "count": len(main["ids"])}, "places": listed,
             "total": total, "box": box}
        for p in ps:
            out[p["slug"]] = g
    return out


MUNI_KM = 60          # far enough for Ottawa's rural wards (Fitzroy Harbour is about 45 km from downtown)
MUNI_BOX_MIN = 20     # schools in the whole municipality
MUNI_BOX_SHARE = 0.85  # the largest place holds at most this share; above it the other places are footnotes
