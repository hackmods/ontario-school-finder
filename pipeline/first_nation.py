"""First Nation schools: a fifth system beside the four provincial ones.

First Nation schools are run by a First Nation, its education authority or the federal government for a First
Nation, and are funded mainly by the federal government. Ontario's school data has none of them: they are not in
the Ministry's school file, EQAO's files or the class lists. Three public lists name them:

- the Ministry's private school contact list, where a school that grants Ontario diploma credits is registered
  ("School Special Conditions Type" = "First Nation");
- Table 1 of Ontario Regulation 261/19 (Reciprocal Education Approach), the First Nation schools a student can
  attend with provincial funding following them (hand transcription in site/first-nation/reg-261-19.json);
- Natural Resources Canada's boundaries of reserves, for each community's outline.

The facts on each page (name as the community writes it, who runs it, grades, website) are researched records
in site/first-nation/schools.json, each with its sources and the date they were checked; nothing is copied from
directories, and nothing is shown that the community has not published itself (no results from anywhere else).

A map pin is shown only where two independent readers agreed on the building within 150 m. Every school also has
a reference point used for distances: its pin, or else a point inside its community's boundary, so distances are
labelled "from the community". These schools never enter a provincial median, a similar-schools list, a
nearest-school area or a board area. The build stops with expected-vs-found whenever a list and the records
disagree (a new First Nation school on the Ministry list, a regulation item nobody matched, a reserve that no
longer exists).
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from datetime import date
from urllib.parse import quote, urlparse

import geopandas as gpd
import shapely
from shapely.geometry import mapping, shape

from . import config, fetch, geo, private, sources

RECORDS = config.ROOT / "site" / "first-nation" / "schools.json"
REGULATION = config.ROOT / "site" / "first-nation" / "reg-261-19.json"
SYSTEM = "first-nation"
LEVELS = {"elementary", "secondary", "both"}
# a record whose level no source confirms keeps level null; the built record says "unconfirmed" (never a guess),
# and the school is listed with schools of either level
UNCONFIRMED = "unconfirmed"
LABELS = {None, "adult", "online", "education-body", "preschool", "alternative"}
OPERATOR_KINDS = {"first-nation", "education-authority", "federal", "other"}
PIN_AGREE_M = 150
# Directories and job boards are leads only: a fact on a page must stand on another source.
LEAD_HOSTS = ("211north.ca", "211ontario.ca", "211central.ca", "211.ca", "teachforcanada.ca", "canpages.ca", "indeed.",
              "glassdoor.", "yellowpages.ca", "workopolis.", "charityintelligence.ca", "canadacompanyregistry")


class RecordsInvalid(fetch.SchemaChanged):
    """The First Nation records and the public lists disagree; the message says what was expected and found."""


# ---------------------------------------------------------------------------------------------------------------
# loading
# ---------------------------------------------------------------------------------------------------------------
def _reserves_url() -> str:
    res = sources.RESERVES_RESOURCE
    where = quote(res["where"], safe="")
    return f"{res['url']}/query?where={where}&outFields=adminAreaId,adminAreaNameEng,adminAreaNameFra&outSR=4326&f=geojson"


def load_reserves() -> dict[str, dict]:
    """adminAreaId -> {name, name_fr, geometry} for every Ontario reserve (one request: the layer returns at most
    500 features, Ontario has about 200; stop if the answer reaches the limit, since then some are missing)."""
    res = sources.RESERVES_RESOURCE
    path = fetch.download(res["id"], _reserves_url(), expect="json")
    gj = json.loads(path.read_text(encoding="utf-8"))
    feats = gj.get("features")
    if feats is None:
        raise fetch.SourceUnavailable(f"{res['id']}: the boundary query returned no features ({str(gj)[:200]}).")
    if gj.get("exceededTransferLimit") or gj.get("properties", {}).get("exceededTransferLimit") or len(feats) >= res["max_records"]:
        raise fetch.SchemaChanged(f"{res['id']}: expected fewer than {res['max_records']} Ontario reserves in one answer, found {len(feats)} "
                                  "(the layer's record limit was reached, so some are missing; page through the query).")
    if len(feats) < res["min_records"]:
        raise fetch.SchemaChanged(f"{res['id']}: expected at least {res['min_records']} Ontario reserves, found {len(feats)}.")
    out = {}
    for f in feats:
        p = f.get("properties") or {}
        for k in ("adminAreaId", "adminAreaNameEng"):
            if k not in p:
                raise fetch.SchemaChanged(f"{res['id']}: field '{k}' is missing (found {sorted(p)[:12]}).")
        if not f.get("geometry"):
            continue
        out[str(p["adminAreaId"])] = {"name": p["adminAreaNameEng"], "name_fr": p.get("adminAreaNameFra") or p["adminAreaNameEng"],
                                      "geometry": shapely.make_valid(shape(f["geometry"]))}
    return out


def load_records() -> dict:
    return json.loads(RECORDS.read_text(encoding="utf-8"))


def load_regulation() -> dict:
    return json.loads(REGULATION.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------------------------------------------
# validation: every list accounted for, every record well formed
# ---------------------------------------------------------------------------------------------------------------
def _is_lead(url: str | None) -> bool:
    host = (urlparse(url or "").netloc or "").lower()
    return any(h in host for h in LEAD_HOSTS)


def _url_ok(u) -> bool:
    return isinstance(u, str) and re.match(r"^https?://[^\s/]+\.[^\s]+$", u) is not None


def _date_ok(d, today: str) -> bool:
    return isinstance(d, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) is not None and d <= today


def metres_between(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Great-circle distance between two (lat, lon) points, in metres."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


def validate(records: dict, ministry: list[dict], regulation: dict, reserves: dict, today: str | None = None) -> list[str]:
    """Every problem, each as "expected ..., found ..."; an empty list means the records can be built."""
    today = today or date.today().isoformat()
    problems: list[str] = []
    schools = records.get("schools") or []
    ids = Counter(s.get("id") for s in schools)
    for i, n in ids.items():
        if n > 1:
            problems.append(f"expected each school id once, found {i!r} {n} times")
    flagged = {r["number"]: r for r in ministry if (r.get("special") or "").lower() == "first nation"}
    in_records = {s.get("ministry_number") for s in schools if s.get("ministry_number")}
    staying = {x.get("ministry_number") for x in records.get("stays_private") or []}
    # taken down at a community's request: accounted for, never listed here or in the private directory
    withdrawn = {x.get("ministry_number") for x in records.get("withdrawn") or [] if x.get("ministry_number")}
    for num, r in sorted(flagged.items()):
        if num not in in_records and num not in staying and num not in withdrawn:
            problems.append(f"expected the Ministry's First Nation school {num} ({r['name']}) in schools, stays_private or withdrawn, found it in none")
    for num in sorted(withdrawn & (in_records | staying)):
        problems.append(f"expected withdrawn school {num} to be gone from schools and stays_private, found it still listed")
    known_numbers = {r["number"] for r in ministry}
    for num in sorted((in_records | staying) - known_numbers):
        problems.append(f"expected Ministry school number {num} on the Ministry's private school list, found it missing (closed or renumbered?)")
    items = {it["item"]: it for it in regulation.get("items") or [] if not it.get("revoked")}
    matched = {i for s in schools for i in s.get("regulation_items") or []}
    unmatched = {x.get("item") for x in records.get("regulation_unmatched") or []}
    for item in sorted(set(items) - matched - unmatched, key=lambda x: float(x)):
        problems.append(f"expected regulation item {item} ({items[item]['school']}) matched to a school or listed in regulation_unmatched, found neither")
    for item in sorted((matched | unmatched) - set(items)):
        problems.append(f"expected regulation item {item} in Table 1, found it missing or revoked")
    for s in schools:
        sid = s.get("id") or "?"
        num = s.get("ministry_number")
        if num:
            if sid != num:
                problems.append(f"{sid}: expected the id to be the Ministry number {num}, found {sid!r}")
        elif not re.fullmatch(r"F\d{5}", str(sid)):
            problems.append(f"{sid}: expected an id of F and five digits for a school with no Ministry number, found {sid!r}")
        if not s.get("name"):
            problems.append(f"{sid}: expected a name, found none")
        if s.get("level") not in LEVELS and s.get("level") is not None:
            problems.append(f"{sid}: expected level in {sorted(LEVELS)} or null (not confirmed), found {s.get('level')!r}")
        if s.get("label") not in LABELS:
            problems.append(f"{sid}: expected label in {sorted(x for x in LABELS if x)} or null, found {s.get('label')!r}")
        op = s.get("operator")
        if op is not None:
            if op.get("kind") not in OPERATOR_KINDS or not op.get("name"):
                problems.append(f"{sid}: expected operator with a name and kind in {sorted(OPERATOR_KINDS)}, found {op!r}")
            if op.get("url") and not _url_ok(op["url"]):
                problems.append(f"{sid}: expected operator url to be a web address, found {op['url']!r}")
        for rid in s.get("reserve_ids") or []:
            if rid not in reserves:
                problems.append(f"{sid}: expected reserve {rid} in Natural Resources Canada's Ontario reserves, found it missing")
        if s.get("website") and not _url_ok(s["website"]):
            problems.append(f"{sid}: expected website to be a web address, found {s['website']!r}")
        pin = s.get("pin")
        if pin is not None:
            readers = pin.get("readers") or []
            if len(readers) < 2:
                problems.append(f"{sid}: expected a pin agreed by 2 readers, found {len(readers)}")
            for r in readers:
                if not _url_ok(r.get("source")) or not isinstance(r.get("lat"), (int, float)) or not isinstance(r.get("lon"), (int, float)):
                    problems.append(f"{sid}: expected each pin reader to give lat, lon and a source URL, found {r!r}")
            pts = [(r["lat"], r["lon"]) for r in readers if isinstance(r.get("lat"), (int, float)) and isinstance(r.get("lon"), (int, float))]
            if len(pts) >= 2:
                worst = max(metres_between(a, b) for a in pts for b in pts)
                if worst > PIN_AGREE_M:
                    problems.append(f"{sid}: expected pin readers within {PIN_AGREE_M} m of each other, found {round(worst)} m apart")
            if not (41.5 < (pin.get("lat") or 0) < 57.5 and -95.5 < (pin.get("lon") or 0) < -74.0):
                problems.append(f"{sid}: expected the pin inside Ontario, found {pin.get('lat')}, {pin.get('lon')}")
            if not _date_ok(pin.get("checked"), today):
                problems.append(f"{sid}: expected the pin's checked date (YYYY-MM-DD, not after {today}), found {pin.get('checked')!r}")
        if not pin and not s.get("reserve_ids") and not fsa_of(s.get("postal_code")):
            problems.append(f"{sid}: expected an agreed pin, a reserve or a postal code to place the school, found none")
        srcs = s.get("sources") or []
        if not srcs and not num:  # a school on the Ministry's list has that list as its source
            problems.append(f"{sid}: expected at least one source, found none")
        for x in srcs:
            if not _url_ok(x.get("url")) or not x.get("what") or not _date_ok(x.get("verified"), today):
                problems.append(f"{sid}: expected each source to have a url, what it supports and a verified date, found {x!r}")
            elif _is_lead(x["url"]):
                problems.append(f"{sid}: expected no directory or job-board source (leads only), found {x['url']}")
        for rep in s.get("reports") or []:
            if not _url_ok(rep.get("url")) or not rep.get("title"):
                problems.append(f"{sid}: expected each report to have a title and url, found {rep!r}")
    for x in records.get("stays_private") or []:
        if not x.get("reason") or not _date_ok(x.get("verified"), today):
            problems.append(f"stays_private {x.get('ministry_number')}: expected a reason and a verified date, found {x!r}")
    for x in records.get("withdrawn") or []:
        if not (x.get("ministry_number") or x.get("id")) or not _date_ok(x.get("date"), today):
            problems.append(f"withdrawn: expected a ministry_number or id and the date it came down, found {x!r}")
    return problems


# ---------------------------------------------------------------------------------------------------------------
# building
# ---------------------------------------------------------------------------------------------------------------
def _simplified(g, *, fine: bool):
    """Simplify a community outline in metres (8 m or about 1/400 of its width for a page, coarser for the map)."""
    p = gpd.GeoSeries([g], crs=config.GEO_CRS).to_crs(config.PROJECTED_CRS)
    width = float(p.area.iloc[0]) ** 0.5
    tol = max(8.0, width / 400) if fine else max(25.0, width / 150)
    out = gpd.GeoSeries([p.iloc[0].simplify(tol)], crs=config.PROJECTED_CRS).to_crs(config.GEO_CRS).iloc[0]
    return geo.round_coords(geo.polygonal(shapely.make_valid(out)))


def fsa_of(postal: str | None) -> str | None:
    p = re.sub(r"\s", "", postal or "").upper()
    return p[:3] if re.fullmatch(r"[A-Z]\d[A-Z]\d[A-Z]\d", p) else None


def _aliases(s: dict, ministry_row: dict | None, regulation_items: list[dict]) -> list[str]:
    names = list(s.get("aliases") or [])
    if ministry_row:
        names.append(ministry_row["name"])
    names += [it["school"] for it in regulation_items]
    seen, out = {s["name"].casefold()}, []
    for n in names:
        if n and n.casefold() not in seen:
            seen.add(n.casefold())
            out.append(n)
    return out


def build(fsa_gdf, geo_dir, log=print) -> dict:
    """Load and check every list, then return the First Nation school records (fields the provincial records have,
    left empty where Ontario publishes nothing for these schools) and a report."""
    records = load_records()
    regulation = load_regulation()
    ministry, _src = private.load()
    reserves = load_reserves()
    problems = validate(records, ministry, regulation, reserves)
    if problems:
        raise RecordsInvalid("First Nation school records don't match the public lists:\n  " + "\n  ".join(problems[:40])
                             + (f"\n  ... and {len(problems) - 40} more" if len(problems) > 40 else ""))
    by_number = {r["number"]: r for r in ministry}
    items = {it["item"]: it for it in regulation["items"] if not it.get("revoked")}
    fsa_codes = set(fsa_gdf["fsa"])
    fsa_geom = dict(zip(fsa_gdf["fsa"], fsa_gdf.geometry))
    out, differences, linked = [], [], defaultdict(list)
    for s in records["schools"]:
        m = by_number.get(s.get("ministry_number") or "")
        reg = [items[i] for i in s.get("regulation_items") or []]
        rids = list(s.get("reserve_ids") or [])
        area = shapely.union_all([reserves[r]["geometry"] for r in rids]) if rids else None
        postal_area = None
        if s.get("pin"):
            lat, lon, kind = s["pin"]["lat"], s["pin"]["lon"], "school"
        elif area is not None:
            p = area.representative_point()
            lat, lon, kind = round(p.y, 6), round(p.x, 6), "community"
        else:  # a school in a town with no agreed pin yet: its postal area stands in, and no pin is drawn
            code = fsa_of(s.get("postal_code"))
            if code not in fsa_codes:
                raise RecordsInvalid(f"{s['id']}: expected postal code {s.get('postal_code')!r} in an Ontario postal area, found {code!r}")
            shape_ = fsa_geom[code]
            p = shape_.representative_point()
            lat, lon, kind = round(p.y, 6), round(p.x, 6), "postal"
            postal_area = {"fsa": code, "geometry": mapping(_simplified(shape_, fine=True)), "source_id": sources.FSA_RESOURCE["id"]}
        for r in rids:
            linked[r].append(s["id"])
        if m:  # the Ministry's own values, so a maintainer sees when the Ministry's list changes
            for k in ("address", "postal_code", "phone"):
                mv, rv = (m.get(k) or "").strip(), (s.get(k) or "").strip()
                if mv and rv and re.sub(r"\W", "", mv).lower() != re.sub(r"\W", "", rv).lower():
                    differences.append({"id": s["id"], "name": s["name"], "field": k, "ministry": mv, "record": rv})
        fsa = fsa_of(s.get("postal_code"))
        out.append({
            "bsid": s["id"],
            "name": s["name"],
            "aliases": _aliases(s, m, reg),
            "board_number": None,
            "board_name": (s.get("operator") or {}).get("name"),
            "board_type": None,
            "system": SYSTEM,
            "language": None,
            "level": s["level"] or UNCONFIRMED,
            "grades": s.get("grades"),
            "special": None,
            "address": s.get("address"),
            "suite": None,
            "po_box": None,
            "city": s.get("city"),
            "municipality": None,
            "postal_code": s.get("postal_code"),
            "fsa": fsa if fsa in fsa_codes else None,
            "lat": lat,
            "lon": lon,
            "point_kind": kind,
            "coord_source": {"school": "first-nation-pins", "community": sources.RESERVES_RESOURCE["id"], "postal": sources.FSA_RESOURCE["id"]}[kind],
            "geocoded": False,
            "geocode_precision": None,
            "phone": s.get("phone"),
            "email": None,
            "website": s.get("website"),
            "board_website": (s.get("operator") or {}).get("url"),
            "region": None,
            "date_open": None,
            "status": "open",
            "contact_source": private.PRIVATE_RESOURCE["id"] if m else None,
            "regular": s.get("label") is None,
            "first_nation": {
                "community": s.get("community"),
                "operator": s.get("operator"),
                "ministry_number": s.get("ministry_number"),
                "ministry_name": m["name"] if m else None,
                "ossd": m.get("ossd") if m else None,
                "program_type": m.get("program_type") if m else None,
                "regulation": [{"item": it["item"], "school": it["school"], "community": it["community"]} for it in reg],
                "label": s.get("label"),
                "sites": s.get("sites") or [],
                "on_reserve": bool(rids),
                "reports": s.get("reports") or [],
                "pin": s.get("pin"),
                "verified": max([x["verified"] for x in s.get("sources") or []] + [records.get("verified") or ""]),
            },
            "community_area": {
                "geometry": mapping(_simplified(area, fine=True)),
                "reserves": [{"id": r, "name": reserves[r]["name"], "name_fr": reserves[r]["name_fr"]} for r in rids],
                "source_id": sources.RESERVES_RESOURCE["id"],
            } if area is not None else None,
            "postal_area": postal_area,
            "record_sources": s.get("sources") or [],
            # nothing below is published for First Nation schools by Ontario; the community holds it
            "eqao": [], "enrolment": [], "grade_enrolment": [], "context": None, "class_size": [],
            "class_size_status": {"status": "held_by_community"},
            "programs": {"fsl": None, "shsm": None, "nutrition": None, "ap": None, "ib": None},
            "student_experience": [], "official_area": None, "nearest_area": None,
            "immersion_only": False, "proximity_area": "first_nation",
        })
    # FSA from the point where the postal code gives none Ontario has an outline for
    missing = [s for s in out if not s["fsa"]]
    if missing:
        hits = geo.fsa_containing(geo.points_gdf(missing), fsa_gdf)
        for s in missing:
            s["fsa"] = hits.get(s["bsid"])
            s["fsa_from"] = "polygon"
    for s in out:
        s.setdefault("fsa_from", "postal_code")
    pts = geo.points_gdf(out)
    poly = geo.fsa_containing(pts, fsa_gdf)
    outside = []
    for s in out:
        s["fsa_polygon"] = poly.get(s["bsid"])
        if s["point_kind"] == "school" and s["fsa_polygon"] and s["fsa_polygon"] != s["fsa"]:
            outside.append({"bsid": s["bsid"], "name": s["name"], "postal_fsa": s["fsa"], "polygon_fsa": s["fsa_polygon"]})
    no_fsa = [s["bsid"] for s in out if not s["fsa"]]
    if no_fsa:
        raise RecordsInvalid(f"First Nation schools: expected every school in an Ontario postal area, found none for {no_fsa}")
    # one map layer: the communities that have a school on this site
    feats = []
    for rid, ids in sorted(linked.items()):
        feats.append(geo.feature(_simplified(reserves[rid]["geometry"], fine=False),
                                 {"id": rid, "n": reserves[rid]["name"], "nf": reserves[rid]["name_fr"], "s": sorted(ids)}))
    geo.write_geojson(geo_dir / "first-nation-communities.geojson", feats)
    log(f"  First Nation schools: {len(out)} ({sum(1 for s in out if s['point_kind'] == 'school')} with an agreed pin), "
        f"{len(feats)} communities on the map")
    report = {
        "schools": len(out),
        "with_ministry_number": sum(1 for s in out if s["first_nation"]["ministry_number"]),
        "in_regulation": sum(1 for s in out if s["first_nation"]["regulation"]),
        "pins": sum(1 for s in out if s["point_kind"] == "school"),
        "community_point": sorted(({"bsid": s["bsid"], "name": s["name"]} for s in out if s["point_kind"] == "community"), key=lambda x: x["name"]),
        "postal_point": sorted(({"bsid": s["bsid"], "name": s["name"], "fsa": s["postal_area"]["fsa"]} for s in out if s["point_kind"] == "postal"), key=lambda x: x["name"]),
        "communities": len(feats),
        "stays_private": records.get("stays_private") or [],
        "regulation_unmatched": records.get("regulation_unmatched") or [],
        "withdrawn": len(records.get("withdrawn") or []),  # a count only: the report doesn't name them
        "ministry_differences": differences,
        "pin_outside_postal_area": outside,
        "by_operator_kind": dict(Counter((s["first_nation"]["operator"] or {}).get("kind", "not confirmed") for s in out)),
        "records_verified": records.get("verified"),
    }
    return {"schools": out, "report": report}


# ---------------------------------------------------------------------------------------------------------------
# joining with the provincial schools (lists may gain First Nation schools; provincial figures never change)
# ---------------------------------------------------------------------------------------------------------------
def _fits(a: str, b: str) -> bool:
    return a == b or bool({"both", UNCONFIRMED} & {a, b})


def nearby(provincial: list[dict], fn: list[dict], prov_proj, nearby_prov: dict, k: int) -> dict[str, list[dict]]:
    """Add First Nation schools to provincial schools' nearest lists where they are closer than the last school
    listed (same level, or a school with both), and give each First Nation school its own k nearest schools of
    any system. Provincial lists are untouched where no First Nation school is closer."""
    if not fn:
        return nearby_prov
    pos = {b: (x, y) for b, x, y in zip(prov_proj["bsid"], prov_proj["x"], prov_proj["y"])}
    fproj = geo.to_projected(geo.points_gdf(fn))
    fpos = {b: (g.x, g.y) for b, g in zip(fproj["bsid"], fproj.geometry)}
    lvl = {s["bsid"]: s["level"] for s in provincial} | {s["bsid"]: s["level"] for s in fn}
    out = dict(nearby_prov)

    def km(a, b):
        return round(math.hypot(a[0] - b[0], a[1] - b[1]) / 1000, 1)

    for s in provincial:
        b = s["bsid"]
        lst = out.get(b, [])
        limit = lst[-1]["km"] if len(lst) >= k else math.inf
        add = [{"bsid": f["bsid"], "km": d} for f in fn if _fits(s["level"], f["level"]) and (d := km(pos[b], fpos[f["bsid"]])) < limit]
        if add:
            out[b] = sorted(lst + add, key=lambda n: n["km"])[:k]  # stable: provincial order kept on ties
    every = {**pos, **fpos}
    for f in fn:
        me = fpos[f["bsid"]]
        cand = sorted(({"bsid": o, "km": km(me, p)} for o, p in every.items() if o != f["bsid"] and _fits(f["level"], lvl[o])),
                      key=lambda n: n["km"])
        out[f["bsid"]] = cand[:k]
    return out


def add_to_fsas(fsas: dict, fn: list[dict], fsa_proj, metres: float) -> None:
    """List First Nation schools on postal-area pages: inside the area, or within ``metres`` of its edge."""
    if not fn:
        return
    fproj = geo.to_projected(geo.points_gdf(fn))
    near = geo.schools_near_fsa(fsa_proj, fproj, metres)
    for s in fn:
        rec = fsas.get(s["fsa"])
        if rec is not None and s["bsid"] not in rec["in"]:
            rec["in"].append(s["bsid"])
    for f, hit in near.items():
        rec = fsas.get(f)
        if rec is None:
            continue
        for b in hit["in"]:
            if b not in rec["in"]:
                rec["in"].append(b)
        for b in hit["near"]:
            if b not in rec["in"] and b not in rec["near"]:
                rec["near"].append(b)


def childcare(fn: list[dict], rows: list[dict], snapshot: str, eo_by_fsa: dict, cc_by_fsa: dict) -> None:
    """Licensed child care with the same postal code (most First Nation communities have their own)."""
    by_postal = defaultdict(list)
    for cc in rows:
        if cc["postal_code"]:
            by_postal[cc["postal_code"]].append(cc)
    for s in fn:
        pc = (s["postal_code"] or "").replace(" ", "")
        same = by_postal.get(pc, []) if pc else []
        s["childcare"] = {
            "at_address": [],
            "same_postal": [{k: cc[k] for k in ("name", "type", "options", "language", "address", "city", "postal_code", "licence")} for cc in same],
            "in_fsa_count": len(cc_by_fsa.get(s["fsa"], [])),
            "source_id": sources.CHILDCARE_RESOURCE["id"],
            "snapshot": snapshot,
        }
        s["earlyon_in_fsa"] = len(eo_by_fsa.get(s["fsa"], []))
        s["earlyon_at_address"] = []  # same shape as other schools; community buildings aren't matched


def finish(fn: list[dict], src_table: dict, nearby_all: dict, by_id_all: dict) -> None:
    """Nearby schools, links and the sources table for each First Nation school page."""
    for s in fn:
        s["nearby"] = [nearby_entry(n, by_id_all) for n in nearby_all.get(s["bsid"], [])]
        fnd = s["first_nation"]
        s["links"] = {
            "regulation": REGULATION_URL if fnd["regulation"] else None,
            "reciprocal_education": REA_URL if fnd["regulation"] else None,
            "for_first_nations": "/for-first-nations/",
        }
        used = {s["childcare"]["source_id"]}
        if s["contact_source"]:
            used.add(s["contact_source"])
        if s["community_area"]:
            used.add(s["community_area"]["source_id"])
        if s["postal_area"]:
            used.add(s["postal_area"]["source_id"])
        if fnd["regulation"]:
            used.add(sources.REGULATION_RESOURCE["id"])
        if s["earlyon_in_fsa"]:
            used.add(sources.EARLYON_RESOURCE["id"])
        s["sources"] = [src_table[i] for i in sorted(used) if i in src_table]


def nearby_entry(n: dict, by_id_all: dict) -> dict:
    o = by_id_all[n["bsid"]]
    e = {"bsid": n["bsid"], "km": n["km"], "name": o["name"], "level": o["level"], "language": o["language"],
         "board_name": o["board_name"], "system": o["system"]}
    if o.get("point_kind") in ("community", "postal"):
        e["pk"] = "c"
    return e


REGULATION_URL = "https://www.ontario.ca/laws/regulation/190261"
REA_URL = "https://www.ontario.ca/page/reciprocal-education-approach"
