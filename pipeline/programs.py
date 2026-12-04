"""Advanced Placement and International Baccalaureate lists, matched to Ontario schools.

Neither list carries a Ministry school number, so each row is matched by its street address and postal code
first, then by name. A row is only matched when the evidence points at exactly one school; anything else is
reported (pipeline/report.md, "Programs") and settled by hand in pipeline/programs/overrides.json. Never guessed.

Candidates are public schools (by school number) and private schools (by their Ministry number, prefixed
"private:" in overrides and results so the two kinds never collide).
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from . import config, parse

OVERRIDES = config.PIPELINE / "programs" / "overrides.json"

# words that say what kind of school it is, not which one
GENERIC = {"school", "schools", "secondary", "high", "collegiate", "institute", "ci", "ss", "hs", "chs", "css", "public", "catholic",
           "college", "academy", "the", "of", "and", "de", "du", "des", "la", "le", "l", "d", "ecole", "secondaire", "catholique",
           "publique", "vocational", "cvi", "di", "district", "upper", "senior", "campus", "c", "s", "h", "i", "secondaires",
           # French-language boards abbreviate: École secondaire catholique / intermédiaire / publique
           "esc", "eic", "esp", "eip", "ese", "eec", "eep"}
ABBREV = {"mgr": "monseigneur", "msgr": "monseigneur"}
STREET_WORDS = {"st", "street", "rd", "road", "ave", "avenue", "dr", "drive", "blvd", "boulevard", "cres", "crescent", "crt", "court",
                "ct", "way", "pkwy", "parkway", "ln", "lane", "pl", "place", "e", "w", "n", "s", "east", "west", "north", "south",
                "rue", "chemin", "unit", "suite", "hwy", "highway", "gate", "line", "circle", "sideroad", "trail", "trails"}


def tokens(text: str | None) -> list[str]:
    t = unicodedata.normalize("NFD", text or "")
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn").lower().replace("’", "'")
    t = re.sub(r"'s\b", "s", t)  # "St. Jude's" and "St. Judes" are one name
    t = re.sub(r"\b(saint|sainte|ste|st)\b\.?(?=\s+[a-z])", "st", t)  # "Saint Joan", "St. Joan" -> "st joan"
    return [ABBREV.get(w, w) for w in re.findall(r"[a-z0-9]+", t)]


def name_key(name: str | None) -> frozenset:
    return frozenset(w for w in tokens(name) if w not in GENERIC)


def address_key(address: str | None) -> tuple | None:
    """(street number, start of the street name): '1455 Glen Abbey Gate' -> ('1455', 'glenabbe').
    A unit prefix ('204-3105 Dundas St W', 'Unit 10 Plaza 1 350 ...') is skipped: the last number before the
    street name is the civic number."""
    if not address:
        return None
    a = re.sub(r"\b(unit|suite|bldg|building)\s+\w+", " ", address, flags=re.I)
    a = re.sub(r"\b\d+\s*-\s*(?=\d)", "", a)  # 204-3105 -> 3105
    m = re.search(r"\b(\d+)\s+([A-Za-zÀ-ÿ'.]+(?:\s+[A-Za-zÀ-ÿ'.]+)*)", a)
    if not m:
        return None
    words = [w for w in tokens(m.group(2)) if w not in STREET_WORDS and not w.isdigit()] or tokens(m.group(2))[:1]
    # "Rd Banbury" / "Banbury Rd": street types are dropped wherever they sit; "Courtney Park" / "Courtneypark":
    # the name's letters are joined, and the first eight compared
    return (m.group(1), "".join(words)[:8])


def load_overrides(path: Path = OVERRIDES) -> dict:
    """{"<source>|<name>|<city>": "<school number>" | "private:<number>" | null}. null = checked, not an Ontario
    school we list (a board office, a school that closed): stays unmatched without a report line."""
    if not path.exists():
        return {}
    return {k: v for k, v in json.loads(path.read_text(encoding="utf-8")).items() if not k.startswith("_")}


def override_key(source: str, row: dict) -> str:
    return f"{source}|{row['name']}|{row.get('city') or ''}"


class Matcher:
    """Index of candidate schools: [{id, name, address, city, postal}]. id is the school number or 'private:<n>'."""

    def __init__(self, candidates: list[dict]):
        self.by_id = {c["id"]: c for c in candidates}
        self.by_addr: dict[tuple, set] = {}
        self.by_postal: dict[str, set] = {}
        self.by_name: dict[frozenset, set] = {}
        for c in candidates:
            k = address_key(c.get("address"))
            if k:
                self.by_addr.setdefault(k, set()).add(c["id"])
            p = parse.norm_postal(c.get("postal"))
            if p:
                self.by_postal.setdefault(p, set()).add(c["id"])
            n = name_key(c.get("name"))
            if n:
                self.by_name.setdefault(n, set()).add(c["id"])

    @staticmethod
    def _names_agree(a: frozenset, b: frozenset) -> bool:
        """The distinctive words of one name are all in the other ('Bishop Paul Francis Reding' vs
        'Bishop P.F. Reding' share 'bishop' and 'reding'; at least two words, or the only one)."""
        if not a or not b:
            return False
        small, big = (a, b) if len(a) <= len(b) else (b, a)
        shared = small & big
        return len(shared) >= min(2, len(small)) and len(shared) >= len(small) - 1

    def _tie_break(self, ids: list[str], nk: frozenset, level: str | None) -> list[str]:
        """Two schools in one building (an intermediate and a secondary school, an elementary and a secondary
        school of one name): the level the program is for first ("Kenner Collegiate ... and Intermediate School"
        offers the Diploma, a Grade 11-12 programme), then the exact same distinctive name."""
        pool = ids
        if level:
            fit = [i for i in ids if self.by_id[i].get("level") in (level, "both")]
            if len(fit) == 1:
                return fit
            pool = fit or ids
        exact = [i for i in pool if name_key(self.by_id[i]["name"]) == nk]
        return exact if len(exact) == 1 else ids

    def match(self, row: dict) -> tuple[str | None, str, list[str]]:
        """-> (id or None, how, other candidates). how: 'address', 'postal', 'name', or why it failed. row["level"]
        ('secondary' / 'elementary' / None) says which level the program is for, to split a shared building."""
        nk = name_key(row.get("name"))
        place = set()
        ak = address_key(row.get("address"))
        if ak and ak in self.by_addr:
            place |= self.by_addr[ak]
        p = parse.norm_postal(row.get("postal"))
        if p and p in self.by_postal:
            place |= self.by_postal[p]
        # same building: keep the candidates whose name agrees (a campus can share an address with another school)
        agree = sorted(i for i in place if self._names_agree(nk, name_key(self.by_id[i]["name"])))
        if len(agree) > 1:
            agree = self._tie_break(agree, nk, row.get("level"))
        if len(agree) == 1:
            return agree[0], ("address" if ak and agree[0] in self.by_addr.get(ak, ()) else "postal"), []
        if len(agree) > 1:
            return None, "several schools at this address", agree
        # no address evidence: an exact distinctive name, in the same city, held by one school only
        same = sorted(self.by_name.get(nk, ()))
        city = set(tokens(row.get("city")))
        in_city = [i for i in same if city and city <= set(tokens(self.by_id[i].get("city")))]
        if len(in_city) == 1:
            return in_city[0], "name", []
        if len(in_city) > 1 or (not city and len(same) > 1):
            return None, "several schools with this name", in_city or same
        return None, "no school found", sorted(place)


def match_rows(source: str, rows: list[dict], matcher: Matcher, overrides: dict) -> dict:
    """-> {"matched": {id: row}, "how": Counter-like dict, "unresolved": [...], "ignored": n}. Two rows that land
    on one school are both reported rather than merged (except identical programme lists)."""
    matched: dict[str, dict] = {}
    how: dict[str, int] = {}
    unresolved = []
    ignored = 0
    for r in rows:
        ok = override_key(source, r)
        if ok in overrides:
            target, why = overrides[ok], "override"
            if target is None:
                ignored += 1
                continue
            if target not in matcher.by_id:
                unresolved.append({"row": r, "why": f"override points at {target}, which is not a current school", "candidates": []})
                continue
            others = []
        else:
            target, why, others = matcher.match(r)
            # a Grade 11-12 program can't be at an elementary-only school: the list's address is another campus
            if target and r.get("level") == "secondary" and matcher.by_id[target].get("level") == "elementary":
                target, why, others = None, "matched an elementary-only school (another campus?)", [target]
        if not target:
            unresolved.append({"row": r, "why": why, "candidates": others})
            continue
        if target in matched:
            unresolved.append({"row": r, "why": f"same school as {matched[target]['name']!r}", "candidates": [target]})
            continue
        matched[target] = {**r, "match": why}
        how[why] = how.get(why, 0) + 1
    return {"matched": matched, "how": how, "unresolved": unresolved, "ignored": ignored}


def candidates(schools: list[dict], private: list[dict]) -> list[dict]:
    out = [{"id": s["bsid"], "name": s["name"], "address": s.get("address"), "city": s.get("city"), "postal": s.get("postal_code"),
            "level": s.get("level")} for s in schools]
    out += [{"id": f"private:{p['number']}", "name": p["name"], "address": p.get("address"), "city": p.get("city"), "postal": p.get("postal_code"),
             "level": p.get("level")} for p in private]
    return out


def load_private() -> list[dict]:
    p = config.ROOT / "site" / "private-schools.json"
    return json.loads(p.read_text(encoding="utf-8"))["schools"] if p.exists() else []
