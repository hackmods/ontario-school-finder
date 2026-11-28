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
    by_muni = defaultdict(list)
    for p in places.values():
        if p["municipality_raw"]:
            by_muni[p["municipality_raw"]].append(p)
    for p in places.values():
        near = []
        if p["lat"] is not None:
            here = (p["lat"], p["lon"])
            near = sorted(((_km(here, (q["lat"], q["lon"])), q) for q in located if q is not p), key=lambda t: t[0])[:NEARBY_PLACES]
        p["near_places"] = [{"slug": q["slug"], "name": q["name"], "count": len(q["ids"]), "km": round(d)} for d, q in near]
        sib = [q for q in by_muni.get(p["municipality_raw"], []) if q is not p]
        p["same_municipality"] = [{"slug": q["slug"], "name": q["name"], "count": len(q["ids"])}
                                  for q in sorted(sib, key=lambda q: (-len(q["ids"]), q["name"]))[:24]]
    return places
