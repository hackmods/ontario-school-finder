"""University subjects (6-digit CIP codes): the A to Z directory, one page per subject, and the subject parts of the field
pages. The counts come from site/data/university-subjects.json (pipeline/ps_subjects.py). They say who studied something
in a past year, never that a program is open."""
from functools import lru_cache
import json
import re
from pathlib import Path
import unicodedata

import i18n
from i18n import _
from pipeline.ps_discovery import discoverable

UNIVERSITIES = "/postsecondary/universities/"
ROOT = UNIVERSITIES + "subjects/"
LEVELS = (("undergraduate", "Undergraduate"), ("graduate", "Graduate"))
KEYS = ("undergraduate", "graduate", "residents")


@lru_cache(maxsize=1)
def load() -> dict:
    return json.loads((Path(__file__).resolve().parent / "data" / "university-subjects.json").read_text(encoding="utf-8"))


def az(text: str) -> str:
    """Accent-free sort key: "Économie" sorts with the E subjects."""
    folded = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    return folded.casefold().replace("œ", "oe")


def published(row: dict) -> bool:
    return any((row.get(k) or {}).get("n") for k in KEYS)


def subject_href(code: str, uid: str | None = None) -> str:
    """The subject's page. A subject with a published count at only one university has none: the link goes to that
    university's profile, or to the profile of uid when the link stands under another university's name."""
    s = load()["subjects"][code]
    if s["n_universities"] > 1:
        return f"{ROOT}{code.replace('.', '-')}/"
    return f"/university/{uid or next(r['id'] for r in s['rows'] if published(r))}/#study"


def campus_names(inst: dict) -> list[str]:
    """Open affiliated and federated colleges ("Huron University College"), as search names for their university."""
    own = [inst["name"], inst.get("name_fr"), inst.get("legal_name"), *(inst.get("aliases") or []),
           *(c.get("city") for c in inst["campuses"])]
    known = {az(x) for x in own if x}
    return [c["name"] for c in inst["campuses"]
            if c.get("affiliated") and discoverable(c) and az(c["name"]) not in known]


def campus_short_names(inst: dict) -> list[list[str]]:
    """[[what everyone calls it, the campus's name]] for the university's own open campuses ("UTSC"), so search finds one by its short name
    and shows the full one. A former name in brackets is left out."""
    return [[c["short_name"], re.sub(r"\s*\(formerly [^)]*\)", "", c["name"])] for c in inst["campuses"] if c.get("short_name") and discoverable(c)]


def _universities(site) -> dict[str, dict]:
    return {i["id"]: dict(inst=i, name=site.ps_name(i), path=site.ps_href(i))
            for i in site.ps.values() if i["type"] == "university"}


def _listing(universities: dict, fields: dict) -> list[dict]:
    """Every subject, A to Z in the page's language, as the lists show it."""
    lang = i18n.CURRENT.lang

    def names(rows):
        return sorted((universities[r["id"]]["name"] for r in rows), key=az)

    out = []
    for code, s in load()["subjects"].items():
        field = fields[s["series"]]
        out.append(dict(code=code, title=s[lang], series=s["series"], field=field["title"], href=subject_href(code),
                        terms=" ".join([s["en"], s["fr"], code, *field["terms"]]), n=len(s["rows"]),
                        only=names(r for r in s["rows"] if published(r))[0] if s["n_universities"] == 1 else None,
                        hidden=names(r for r in s["rows"] if not published(r))))
    return sorted(out, key=lambda s: (az(s["title"]), s["code"]))


def search_index() -> list[list]:
    """Each subject for the site search: names in both languages, code, address and number of universities, A to Z in English."""
    return sorted(([s["en"], s["fr"], code, subject_href(code), len(s["rows"])] for code, s in load()["subjects"].items()),
                  key=lambda s: (az(s[0]), s[2]))


def extend_fields(site, groups: list[dict]) -> None:
    """Adds the levels, the subjects and (series 60 and 61) the residency specialties to explorer.py's field groups."""
    data, lang = load(), i18n.CURRENT.lang
    universities = _universities(site)
    listing = _listing(universities, {g["code"]: g for g in groups})
    for g in groups:
        # series 53 (college preparation) has a field page but no subjects: its cards keep one total
        rows = {r["id"]: r for r in data["fields"].get(g["code"], [])}
        g["residency"] = any("residents" in r for r in rows.values())
        for m in g["members"]:
            row = rows.get(m["inst"]["id"], {})
            m["levels"] = [dict(key=k, label=_(label), count=row[k]) for k, label in LEVELS if row.get(k)]
        used = {level["key"] for m in g["members"] for level in m["levels"]}
        g["levels"] = [dict(key=k, label=_(label)) for k, label in LEVELS if k in used]
        g["start"] = "undergraduate" if "undergraduate" in used else ""
        g["subjects"] = [s for s in listing if s["series"] == g["code"]]
        g["specialties"] = [
            dict(code=code, title=s[lang], members=sorted((dict(universities[r["id"]], count=r["residents"]) for r in s["rows"]),
                                                         key=lambda u: az(u["name"])))
            for code, s in data["residencies"].items() if s["series"] == g["code"]]
        g["specialties"].sort(key=lambda s: (az(s["title"]), s["code"]))


def render(site, hub: tuple, parent: tuple, paths: list, groups: list[dict]) -> None:
    """hub and parent: the (label, path) crumbs above these pages; groups: explorer.py's fields, after extend_fields."""
    data = load()
    universities = _universities(site)
    fields = {g["code"]: g for g in groups}
    listing = _listing(universities, fields)
    by_code = {s["code"]: s for s in listing}
    heading = _("University subjects")

    def page(path, title, kind, crumbs, description, **ctx):
        paths.append(path)
        site.render(path[1:] + "index.html", "ps-subjects.html", page_kind=kind, title=title, description=description,
                    crumbs=crumbs, trail=crumbs, year=data["year"], source=site.sources[data["source_id"]], **ctx)

    page(ROOT, heading, "ps-subjects", [hub, parent, (heading, None)],
         _("Search university subjects by name or code to see which Ontario universities reported students in them."),
         heading=heading, subjects=listing, residencies=[g for g in groups if g["residency"]])

    for code, s in data["subjects"].items():
        if s["n_universities"] < 2:
            continue
        me, field = by_code[code], fields[s["series"]]
        here = {r["id"] for r in s["rows"]}
        sections = [dict(key=k, label=_(label), rows=sorted((dict(universities[r["id"]], count=r[k]) for r in s["rows"] if r[k]),
                                                            key=lambda u: az(u["name"]))) for k, label in LEVELS]
        others = [o for o in listing if o["series"] == s["series"] and o["code"] != code]
        elsewhere = []
        for r in data["fields"][s["series"]]:
            if r["id"] not in here:
                theirs = [dict(title=o["title"], href=subject_href(o["code"], r["id"])) for o in others
                          if any(x["id"] == r["id"] for x in data["subjects"][o["code"]]["rows"])]
                elsewhere.append(dict(universities[r["id"]], subjects=theirs, counted=published(r)))
        # the code is in the title because two subjects can share a name (forensic science has two)
        page(subject_href(code), f"{me['title']} ({code}) · {heading}", "ps-subject",
             [hub, parent, (heading, ROOT), (me["title"], None)],
             _("Ontario universities that reported students in {subject} in {year}.", subject=me["title"], year=data["year"]),
             heading=me["title"], code=code, field=field, sections=[x for x in sections if x["rows"]],
             elsewhere=sorted(elsewhere, key=lambda u: az(u["name"])), others=others)
