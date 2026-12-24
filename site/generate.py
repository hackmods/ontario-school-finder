"""Static site generator: site/data (pipeline output) + templates -> site/dist.

    python site/generate.py

Environment (all optional):
    SITE_URL         canonical origin, default https://ontarioschoolfinder.ca
    CONTACT_EMAIL    contact address shown on /about/, /corrections/ and in the footer (set it in your environment)
    CORRECTIONS_URL  a public form or issue tracker for corrections, default the repo's "Data correction" issue form
    REPO_URL         the public source repository, linked in the footer
    OPERATOR         who runs the site, for /about/ "Who runs it"
    SUPPORT_URL      optional tip jar, linked from the footer and /about/#support; default Buy Me a Coffee, "off" hides it
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import csv
import io
import shutil
import statistics
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse
from xml.sax.saxutils import escape as xml_escape

from jinja2 import Environment, FileSystemLoader, Undefined, select_autoescape
from markupsafe import Markup, escape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import charts  # noqa: E402
import display  # noqa: E402
import board_admission  # noqa: E402
import common_questions  # noqa: E402
import board_dates  # noqa: E402
import cities  # noqa: E402
import similar  # noqa: E402
import staticmap  # noqa: E402
import family  # noqa: E402
import i18n  # noqa: E402
sys.path.insert(0, str(HERE.parent))
import data_dictionary  # noqa: E402  (reads pipeline.sources, so it comes after the line above)
import explorer  # noqa: E402
import ps_earnings_view  # noqa: E402
import ps_methodology  # noqa: E402
from ps_names import also  # noqa: E402
import ps_paths  # noqa: E402
import ps_facts  # noqa: E402
import ps_status  # noqa: E402
import ps_intakes  # noqa: E402
import ps_profile  # noqa: E402
import ps_subjects_pages  # noqa: E402
import shsm  # noqa: E402
from pipeline.student_resources import SUPPORT, reviewed as reviewed_resources, resources_for  # noqa: E402
from pipeline.intakes import reviewed as reviewed_intakes  # noqa: E402
from pipeline.application_dates import upcoming  # noqa: E402
from pipeline import college_status, degree_programs  # noqa: E402
from pipeline.ps_discovery import PIN_KINDS, discoverable, mapped  # noqa: E402
from i18n import _  # noqa: E402


def _h(s: str, **kw):
    """_ for a sentence that holds HTML, as in the templates."""
    return i18n.CURRENT.html(s, **kw)




SERIES_RE = re.compile(r"^(.*?)\s*\(([^()]*)\)$")


KM_RE = re.compile(r"(\d) km\b")
SCHOOL_YEAR_RE = re.compile(r"^\d{4}-\d{2}$")
GRID_LABEL_RE = re.compile(r"^(.+?), (\d{4}-\d{2})$")  # "Grade 3 questionnaire, 2022-23"
# Licence labels too long for a group heading: the heading gets the short label, the rest goes in a small line under it
LICENCE_SHORT = {
    "No licence stated: facts read from each institution's own pages": (
        "Facts from each institution’s own pages",
        "No licence stated: only facts are taken (campus addresses, language of instruction, a campus that closed), each with the page and the date read."),
}


def short_year(label: str) -> str:
    """"2011-12" -> "11–12" for the compact year links; anything else unchanged."""
    return f"{label[2:4]}–{label[5:7]}" if SCHOOL_YEAR_RE.match(label) else label


def source_series(sources: list[dict]) -> list[dict]:
    """Sources grouped by publisher, then by dataset. A dataset published once a year (enrolment
    2011-12 ... 2024-25) becomes one row with a link per year instead of fourteen near-identical rows;
    a dataset split by grade and year (EQAO's questionnaires) becomes a small grade-by-year grid."""
    pubs: dict[str, dict] = {}
    for src in sources:
        m = SERIES_RE.match(src["title"])
        stem, label = (m.group(1), m.group(2)) if m else (src["title"], "")
        p = pubs.setdefault(src["publisher"], {"publisher": src["publisher"], "sets": {}, "licences": {}})
        p["licences"][src["licence"]] = src.get("licence_url")
        p["sets"].setdefault(stem, []).append({**src, "label": label, "short": short_year(label)})
    out = []
    for p in sorted(pubs.values(), key=lambda p: p["publisher"]):
        sets = []
        for stem, items in p["sets"].items():
            items = sorted(items, key=lambda x: x["label"])
            retrieved = {x.get("retrieved") for x in items}
            labels = [x["label"] for x in items]
            period, grid = (labels[0] if len(items) == 1 else ""), None
            if len(items) > 1 and all(SCHOOL_YEAR_RE.match(lb) for lb in labels):
                period = f"{labels[0]} → {labels[-1]}"
            elif len(items) > 1 and all(GRID_LABEL_RE.match(lb) for lb in labels):
                cells = {GRID_LABEL_RE.match(x["label"]).groups(): x for x in items}
                rows = sorted({r for r, _y in cells}, key=lambda r: [int(n) if n.isdigit() else n for n in re.split(r"(\d+)", r)])
                years = sorted({y for _r, y in cells})
                if len(rows) > 1:
                    grid = {"years": years, "rows": [{"label": r, "cells": [cells.get((r, y)) for y in years]} for r in rows]}
                period = years[0] if len(years) == 1 else f"{years[0]} → {years[-1]}"
            sets.append({"stem": stem, "items": items, "period": period, "grid": grid,
                         "retrieved": retrieved.pop() if len(retrieved) == 1 else None})
        sets.sort(key=lambda s: (len(s["items"]) > 1, s["stem"]))  # single files first, then yearly series
        lic = list(p["licences"].items())
        licence, note = (lic[0] if len(lic) == 1 else None), ""
        for long, (short, why) in LICENCE_SHORT.items():
            if licence and licence[0].startswith(long):
                licence, note = (short, licence[1]), why
        dates = {x.get("retrieved") for s in sets for x in s["items"]}
        out.append({"publisher": p["publisher"], "licence": licence, "licence_note": note, "sets": sets,
                    "retrieved": dates.pop() if len(dates) == 1 else None, "files": sum(len(s["items"]) for s in sets)})
    return out


def source_summary(groups: list[dict]) -> dict:
    """The one line on the closed Sources box: how many files, from how many publishers, downloaded when."""
    dates = sorted({x.get("retrieved") for g in groups for s in g["sets"] for x in s["items"] if x.get("retrieved")})
    return {"files": sum(g["files"] for g in groups), "publishers": len(groups),
            "first": dates[0] if dates else None, "last": dates[-1] if dates else None,
            "has_sif": any(x["source_id"].startswith("sif-") for g in groups for s in g["sets"] for x in s["items"])}


def plain(text: str) -> str:
    """Accent-free, case-free sort key: "École Sainte-Anne" sorts with the E schools."""
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).casefold()


# what the short board names stand for (the site search has the same list in school-query.js)
BOARD_SHORT = {"dsb": "district school board", "cdsb": "catholic district school board", "csb": "catholic school board", "cs": "conseil scolaire", "csdc": "conseil scolaire de district catholique",
               "cep": "conseil des écoles publiques", "ssb": "secondary school board", "dsab": "district school area board"}


def board_aliases() -> dict[str, list[str]]:
    """{board number: the names in use that its initials don't give ("DSBN")}, from the site search's own list."""
    block = re.search(r"const ALIAS = \{(.*?)\n\};", (STATIC / "js" / "school-query.js").read_text(encoding="utf-8"), re.S).group(1)
    out = defaultdict(list)
    for word, number in re.findall(r'(\w+): "(B\d{5})"', block):
        out[number].append(word)
    return out


def board_words(name: str, also=()) -> str:
    """The words a list of boards is filtered by: "Peel DSB" is also found as "Peel District School Board" and "PDSB"."""
    words = name.split()
    full = " ".join(BOARD_SHORT.get(plain(w), w) for w in words)
    last = plain(words[-1])
    short = "".join(w[0] for w in re.split(r"[\s-]+", " ".join(words[:-1])) if w not in ("of", "and", "&")) + last if last in BOARD_SHORT else ""
    return " ".join(dict.fromkeys(x for x in (name, full, short, *also) if x))


DATA = HERE / "data"
DIST = HERE / "dist"
STATIC = HERE / "static"
SITE_URL = os.environ.get("SITE_URL", "https://ontarioschoolfinder.ca").rstrip("/")
CONTACT_EMAIL = os.environ.get("CONTACT_EMAIL", "").strip()  # set by the site owner; never stored in the repo
REPO_URL = (os.environ.get("REPO_URL", "").strip() or "https://github.com/hackmods/ontario-school-finder").rstrip("/")
POLICY_DATE = "2026-12-21"  # when the privacy, accessibility or terms page last changed
# GitHub issue form; corrections.js adds the school's page and a title when the visitor came from a school
CORRECTIONS_URL = os.environ.get("CORRECTIONS_URL", "").strip() or f"{REPO_URL}/issues/new?template=data-correction.yml"
# An optional tip jar: a plain link (no widget, no third-party script), so the privacy promise holds
_support = os.environ.get("SUPPORT_URL", "").strip()
SUPPORT_URL = "" if _support.lower() == "off" else (_support or "https://buymeacoffee.com/ryanmorris")
# IndexNow (Bing and others): a public key that proves the site sent a change ping. "off" disables the key file.
_indexnow = os.environ.get("INDEXNOW_KEY", "5e0cb0c1d7aa87b1fa3d9d307cb74fc3").strip()
INDEXNOW_KEY = "" if _indexnow.lower() == "off" else _indexnow
OPERATOR = os.environ.get("OPERATOR", "").strip() or "Ontario School Finder is built and run by Ryan Morris, independently, for Ontario families."

ASSESSMENT_ORDER = ["g3-reading", "g3-writing", "g3-math", "g6-reading", "g6-writing", "g6-math", "g9-math", "g9-math-academic", "g9-math-applied", "osslt"]
# the Greater Toronto Area: the City of Toronto and the regions of Peel, York, Durham and Halton, as the Ministry's list names them
GTA = {"Toronto, City of", "Mississauga, City of", "Brampton, City of", "Caledon, Town of", "Markham, City of", "Vaughan, City of", "Richmond Hill, City of", "Aurora, Town of", "Newmarket, Town of", "King, Township of",
       "Whitchurch-Stouffville, Town of", "East Gwillimbury, Town of", "Georgina, Town of", "Pickering, City of", "Ajax, Town of", "Whitby, Town of", "Oshawa, City of", "Clarington, Municipality of", "Scugog, Township of",
       "Uxbridge, Township of", "Brock, Township of", "Oakville, Town of", "Burlington, City of", "Milton, Town of", "Halton Hills, Town of"}
SYSTEM_ORDER = ["english-public", "english-catholic", "french-public", "french-catholic", "first-nation", "other"]
FIRST_NATION = "first-nation"
LEVELS = ("elementary", "secondary", "both", "unconfirmed")  # First Nation schools: "both" levels, or a level no source confirms


def level_code(level: str) -> str:
    """Map and index level code: E, S, B for a school with both, U for a level not confirmed."""
    return {"elementary": "E", "secondary": "S", "both": "B", "unconfirmed": "U"}[level]


def level_label(level: str) -> str:
    return {"elementary": _("Elementary"), "secondary": _("Secondary"), "both": _("Elementary and secondary"), "unconfirmed": _("Level not confirmed")}[level]
REGION_LABEL = {"K": "Eastern Ontario", "L": "Central Ontario", "M": "Toronto", "N": "Southwestern Ontario", "P": "Northern Ontario"}
SBPR_ROWS = ["g6_reading", "g6_reading_change", "osslt", "osslt_change", "credits_g10", "credits_g10_change", "credits_g11", "credits_g11_change",
             "grad_4yr", "grad_4yr_change", "grad_5yr", "grad_5yr_change"]


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def human_date(iso: str | None) -> str:
    if not iso:
        return _("unknown")
    d = date.fromisoformat(iso[:10])
    first = "1er" if d.day == 1 and i18n.CURRENT.lang == "fr" else d.day
    return _("{month} {day}, {year}", month=_(d.strftime("%B")), day=first, year=d.year)


def split_cols(items: list, most: int = 7) -> list[list]:
    """An A to Z list cut into at most `most` columns whose lengths differ by one at most, top to bottom then left to
    right. CSS columns fill to equal heights instead: 44 places in 7 columns came out 7, 7, 7, 7, 7, 7 and 2, now
    7, 7, 6, 6, 6, 6, 6. Wide screens show these columns; narrower ones let the names flow as before (D7, 2026-12-14)."""
    items = list(items)
    k = max(1, min(most, len(items)))
    base, extra = divmod(len(items), k)
    out, i = [], 0
    for c in range(k):
        n = base + (1 if c < extra else 0)
        out.append(items[i:i + n])
        i += n
    return [c for c in out if c]


def listing(s: str | None) -> str:
    """A licensing file's comma list, cleaned and translated item by item: "English, French, Other, ARABIC,
    ENGLISH" -> "English, French, Other, Arabic"; French "anglais, français, autre, arabe". Commas inside
    parentheses ("Flexible Hours(e.g. shifts, evenings)") stay inside their item."""
    out, seen = [], set()
    for part in re.split(r",\s*(?![^()]*\))", s or ""):
        part = part.strip()
        name = part.title() if part.isupper() else part
        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())
        out.append(_(name))
    if i18n.CURRENT.lang == "fr" and out:  # French writes language names and these options in lower case
        out = [out[0]] + [x[:1].lower() + x[1:] for x in out[1:]]
    return ", ".join(out)


_EN_DATE = re.compile(r"\b(January|February|March|April|May|June|July|August|September|October|November|December)(?: (\d{1,2}),)? (\d{4})\b")


def date_text(s: str | None) -> str:
    """A date as a board's plan writes it, in the current language: "October 31, 2023" -> "31 octobre 2023",
    "June 2024" -> "juin 2024". "current" is the plan's undated current count. Other text passes through."""
    if not s:
        return ""
    if s == "current":
        return _("current (no date given)")
    if i18n.CURRENT.lang == "en":
        return s

    def fr(m):
        month = _(m.group(1)).lower()
        day = m.group(2)
        return f"{'1er' if day == '1' else day} {month} {m.group(3)}" if day else f"{month} {m.group(3)}"
    return _EN_DATE.sub(fr, s)


def grades_text(g: str | None) -> str:
    """A grade range as the Ministry writes it ("JK-8"), in the current language: French writes M (maternelle) and
    JE (jardin d'enfants, senior kindergarten), as Ontario's French-language boards do. Same rule as lib.js gradesText."""
    if not g or i18n.CURRENT.lang != "fr":
        return g or ""
    return re.sub(r"\bSK\b", "JE", re.sub(r"\bJK\b", "M", g))


def month_year(ym: str | None) -> str:
    """"2026-11" -> "November 2026" (month name in the current language)."""
    if not ym:
        return ""
    d = datetime.strptime(ym, "%Y-%m")
    return _("{month} {year}", month=_(d.strftime("%B")), year=d.year)


_TAG = re.compile(r"""(<(?:[^>"']|"[^"]*"|'[^']*')*>)""")
_NO_TERMS_IN = {"a", "abbr", "script", "style", "button", "h1", "textarea", "option", "svg", "title"}


def link_terms(html: str) -> str:
    """A school page's first plain-text mention of a glossary abbreviation (BSID, IPRC, SHSM, OTG, IEP, LIM-AT) becomes
    <abbr title="its definition"> linking to /glossary/#term. One per term per page, in the page's main text only,
    never inside a link, heading 1, button or script. The English catalogue strings stay untouched, so the French
    page gets the same treatment from the same abbreviations."""
    start = html.find('<main id="main">')
    end = html.find("</main>", start)
    if start < 0 or end < 0:
        return html
    terms = {g["abbr"]: g for g in family.GLOSSARY if g["abbr"]}
    pattern = re.compile(r"(?<![\w-])(" + "|".join(re.escape(t) for t in terms) + r")(?![\w-])")
    seen: set[str] = set()
    depth: Counter = Counter()
    out = []
    for tok in _TAG.split(html[start:end]):
        if tok.startswith("<"):
            m = re.match(r"<(/?)([a-zA-Z0-9]+)", tok)
            if m and m.group(2).lower() in _NO_TERMS_IN and not tok.endswith("/>"):
                depth[m.group(2).lower()] += -1 if m.group(1) else 1
            out.append(tok)
        elif not any(v > 0 for v in depth.values()) and len(seen) < len(terms):
            def sub(m):
                t = m.group(1)
                if t in seen:
                    return t
                seen.add(t)
                g = terms[t]
                return f'<abbr class="gl" title="{escape(_(g["def"]))}"><a href="{i18n.CURRENT.url("/glossary/")}#{g["key"]}">{t}</a></abbr>'
            out.append(pattern.sub(sub, tok))
        else:
            out.append(tok)
    return html[:start] + "".join(out) + html[end:]


def clip(text: str, limit: int) -> str:
    """Shorten to at most `limit` characters at a word boundary, ending with an ellipsis."""
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,.;:—-")
    return cut + "…"


def short_hash(*parts: bytes) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(p)
    return h.hexdigest()[:10]


class Assets:
    """Versioned URLs (?v=) for static files, which nginx lets browsers keep for a year.

    Scripts are ES modules that import each other, so they all share one version: a hash of every
    script and the vendored map library. The import specifiers inside them get the same ?v= at
    copy time (`version_scripts`), so a deploy that changes any script changes every script URL and
    no browser can pair a new page with an old cached module.
    """

    def __init__(self, root: Path):
        self.root = root
        self.cache: dict[str, str] = {}
        code = sorted(p for p in [*(root / "js").glob("*.js"), *(root / "vendor").rglob("*")] if p.is_file())
        self.js_v = short_hash(*(p.relative_to(root).as_posix().encode() + p.read_bytes() for p in code))

    def __call__(self, rel: str) -> str:
        if rel not in self.cache:
            h = self.js_v if rel.startswith("js/") else short_hash((self.root / rel).read_bytes())
            self.cache[rel] = f"/static/{rel}?v={h}"
        return self.cache[rel]


# `from "./x.js"`, `import "./x.js"`, `import("./x.js")`, and the vendored map library's URLs in maps.js
_IMPORT_RE = re.compile(r"""((?:\bfrom|\bimport)\s*\(?\s*)(["'])(\./[\w.-]+\.js)\2""")
_VENDOR_RE = re.compile(r"""(["'])(/static/vendor/[^"'?]+)\1""")


def maplibre_dir() -> str:
    """The vendored MapLibre folder, `vendor/maplibre/<version>` (scripts/vendor.mjs keeps exactly one),
    checked against the path site/static/js/maps.js loads so an upgrade can't ship half done."""
    root = STATIC / "vendor" / "maplibre"
    found = sorted(d.name for d in root.iterdir() if d.is_dir()) if root.exists() else []
    if len(found) != 1:
        raise SystemExit(f"expected one MapLibre version in {root}, found {found or 'none'}: run `npm run vendor`")
    rel = f"vendor/maplibre/{found[0]}"
    if f"/static/{rel}/maplibre-gl.mjs" not in (STATIC / "js" / "maps.js").read_text(encoding="utf-8"):
        raise SystemExit(f"site/static/js/maps.js doesn't load /static/{rel}/maplibre-gl.mjs: update LIB there")
    return rel


def version_scripts(js_dir: Path, v: str) -> int:
    """Give every relative import and vendor URL in the copied scripts the build's script version."""
    n = 0
    for p in js_dir.glob("*.js"):
        src = p.read_text(encoding="utf-8")
        out, k1 = _IMPORT_RE.subn(lambda m: f"{m[1]}{m[2]}{m[3]}?v={v}{m[2]}", src)
        for m in _VENDOR_RE.finditer(out):
            if not (js_dir.parent / m[2].removeprefix("/static/")).is_file():
                raise SystemExit(f"{p.name} refers to {m[2]}, which isn't in site/static")
        out, k2 = _VENDOR_RE.subn(lambda m: f"{m[1]}{m[2]}?v={v}{m[1]}", out)
        if k1 or k2:
            p.write_text(out, encoding="utf-8")
            n += k1 + k2
    return n


def pct(v) -> str:
    if v is None:
        return "—"
    return i18n.pct(v)  # EQAO prints shares under 0.5% as "<1%"; French spaces the sign: "45 %"


def median(vals):
    vals = [v for v in vals if v is not None]
    return round(statistics.median(vals), 1) if vals else None


class Site:
    def __init__(self):
        t0 = time.time()
        self.meta = load(DATA / "meta.json")
        self.meta["data_updated_human"] = human_date(self.meta.get("data_updated"))
        self.sources = load(DATA / "sources.json")
        ps_methodology.augment(self.meta, self.sources)
        self.index = load(DATA / "schools-index.json")
        self.boards_index = load(DATA / "boards-index.json")
        self.fsa_index = load(DATA / "fsa-index.json")
        self.schools = {p.stem: load(p) for p in (DATA / "schools").glob("*.json")}
        # school website links from the Ministry's list that no longer work (site/school-links.json, reviewed by hand):
        # never link a family to a dead, parked or unrelated site; say why instead
        links = json.loads((HERE / "school-links.json").read_text(encoding="utf-8"))
        self.links_checked = links["checked"]
        for bsid, bad in links["schools"].items():
            s = self.schools.get(bsid)
            if s and s.get("website") == bad["url"]:
                s["website"] = None
                s["website_note"] = {**bad, "checked": links["checked"]}
                # someone else runs that address now, so mail sent there could reach a stranger
                domain = urlparse(bad["url"]).hostname.removeprefix("www.")
                if bad["status"] == "unrelated" and (s.get("email") or "").lower().endswith("@" + domain):
                    s["email"] = None
        # the school's current site as its board links to it (site/school-websites.json): used only where the Ministry's
        # list has no working address, so a corrected Ministry entry wins by itself
        found = json.loads((HERE / "school-websites.json").read_text(encoding="utf-8"))
        for bsid, url in found["schools"].items():
            s = self.schools.get(bsid)
            if s and not s.get("website"):
                s["website"], s["website_found"] = url, found["checked"]
                s.pop("website_note", None)
        # place names shown the way the place spells itself (site/place-overrides.json); data files keep the source's.
        # A place the lists spell several ways ("St Catharines" / "St. Catharines") shows the fullest of them everywhere:
        # city pages, school addresses, private schools and search (display.learn_places, D6 2026-12-14).
        pj = HERE / "private-schools.json"
        private_places = [s.get("city") for s in json.loads(pj.read_text(encoding="utf-8"))["schools"]] if pj.exists() else []
        display.learn_places([s.get("city") for s in self.schools.values()] + private_places)
        for s in self.schools.values():
            s["city"] = display.place(s.get("city"))
            # the pipeline's relocation note is English; keep its distance so the page can say it in its own language
            # (data built before coord_off_km has only the note)
            m = re.match(r"The Ministry's coordinates for this school were ([\d.]+) km outside", s.get("coord_note") or "")
            if m and s.get("coord_off_km") is None:
                s["coord_off_km"] = float(m[1])
        self.boards = {p.stem: load(p) for p in (DATA / "boards").glob("*.json")}
        self.fsas = {p.stem: load(p) for p in (DATA / "fsa").glob("*.json")}
        self.cities = cities.build(self.schools)
        self.peers = similar.build(self.schools)
        self.shsm = shsm.load(self.schools)
        self.load_private()
        self.load_postsecondary()
        tp = DATA / "transitions.json"
        self.transitions = load(tp) if tp.exists() else None
        print(f"loaded {len(self.schools)} schools, {len(self.boards)} boards, {len(self.fsas)} FSAs, {len(self.cities)} cities and towns in {time.time() - t0:.1f}s")
        self.assets = Assets(STATIC)
        self.env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=select_autoescape(["html"]),
                               trim_blocks=True, lstrip_blocks=True)
        codes = self.meta["codes"]
        loc = load(HERE / "locators.json")  # hand-checked links to each board's "which school serves my address" page
        self.env.globals.update(
            asset=self.assets, meta=self.meta, site_url=SITE_URL, pct=pct, pts=i18n.pts, contact_email=CONTACT_EMAIL, source_series=source_series, source_summary=source_summary, repo_url=REPO_URL, support_url=SUPPORT_URL,
            code_text=lambda c: i18n.CURRENT(codes.get(c, {}).get("explain", "")) if c else "",
            locators=loc["boards"], locators_checked=loc["checked"], maplibre_dir=maplibre_dir(), city_slug=cities.slug,
        )
        self.env.filters["month_year"] = month_year
        in_use = board_aliases()
        in_use = {b["name"]: in_use.get(b["number"], []) for b in self.boards.values()}
        self.env.filters["board_words"] = lambda name: board_words(name, in_use.get(name, ()))
        self.env.filters["listing"] = listing
        self.env.filters["split_cols"] = split_cols
        self.env.filters["grades"] = grades_text
        self.env.filters["date_text"] = date_text
        # an email may break after the @ and nowhere else (it was breaking mid-word: "...on.c" / "a")
        # a source id in a pill may wrap in a narrow table, but never inside its year ("sif-2021-22", "eqao-g3-2025-26")
        self.env.filters["id_years"] = lambda v: Markup(re.sub(r"\b((?:19|20)\d{2}-\d{2}(?:\d{2})?)\b", r'<span class="nowrap">\1</span>', str(escape(v or ""))))
        self.env.filters["wbr_at"] = lambda v: Markup("<wbr>@").join(escape(p) for p in str(v or "").split("@"))
        # a field such as "Multi/Interdisciplinary Studies" may wrap after its slash, never mid-word (R5)
        self.env.filters["wbr_slash"] = lambda v: Markup("/<wbr>").join(escape(p) for p in str(v or "").split("/"))
        # a school year ("2024-25", "2019-2020") or a span ("2011-12 to 2024-25") that never breaks at its hyphen
        # (U+2011); 19xx/20xx only, so a StatCan table number such as 37-10-0281-01 keeps its plain hyphens
        self.env.filters["nobreak_years"] = lambda v: re.sub(r"\b((?:19|20)\d{2})-(\d{2}(?:\d{2})?)\b", "\\1\u2011\\2", str(v or ""))
        # an ISO date as the site writes dates elsewhere ("December 3, 2026"); anything else passes through
        self.env.filters["long_date"] = lambda v: human_date(v) if isinstance(v, str) and re.match(r"\d{4}-\d{2}-\d{2}", v) else (v or "")
        self.env.globals["ib_names"] = lambda codes: ", ".join(i18n.CURRENT(family.IB_NAMES[c]) for c in codes)
        self.env.globals["ap_year"] = family.AP_YEAR
        # numbers in the page's language: 1,234 / 1 234 (pc is the percent sign, spaced in French)
        self.env.filters.update(num=lambda v, d=None: "" if isinstance(v, Undefined) else i18n.num(v, d), money=lambda v: i18n.money(v))
        self.env.globals["pc"] = "%"
        self.env.globals["shsm_paths"] = self.shsm["path"]
        # the "After high school" guide is built only with its figures and the colleges and universities list
        self.env.globals["student_guides"] = getattr(self, "student_guides", {})
        self.env.globals["support_kinds"] = SUPPORT
        self.env.globals["intakes"] = getattr(self, "intakes", [])
        self.env.globals["has_programs"] = bool(self.cprog)
        self.env.globals["after_hs_guide"] = bool(self.transitions) and bool(getattr(self, "ps", None))
        # every page is rendered once per language: _ and _h translate, u() makes a link in the current language
        self.env.globals.update(_=lambda s, **kw: i18n.CURRENT(s, **kw), _h=lambda s, **kw: i18n.CURRENT.html(s, **kw),
                                u=lambda p: i18n.CURRENT.url(p), lang="en")
        self.pages = 0
        self.cards = {}
        self.saved_index = {}
        svg, w, h = hero_svg(self.index)
        # bounds and colours go to the page too, so home.js can light up search matches on the same picture
        self.hero = {"svg": svg, "w": w, "h": h, "bounds": HERO_BOUNDS, "colors": HERO_COLORS,
                     "src": f"/static/img/hero-map.svg?v={short_hash(svg.encode())}"}
        self.context_medians()
        # Data the scripts fetch (/data/...) is versioned by the pipeline run plus what this generator
        # derives from it, and stamped on every page as <html data-v> for lib.js's dataUrl().
        self.ctx_json = self.context_json()
        self.env.globals["data_v"] = short_hash((DATA / "meta.json").read_bytes(), self.assets.js_v.encode(), self.ctx_json.encode(), *(p.read_bytes() for p in family.BoardInfo.files(HERE / "board-info")), (HERE / "school-links.json").read_bytes(), (HERE / "board-dates.json").read_bytes(), *((DATA / "college-programs.json").read_bytes() for _p in [1] if self.cprog), json.dumps(ps_paths.search_index()).encode(),
            # lists read from schools' own sites change without a new pipeline run
            (HERE / "post-secondary" / "publishing.json").read_bytes(), *(p.read_bytes() for d in ("college-status", "degree-programs") for p in sorted((HERE / "post-secondary" / d).glob("*.json"))))
        self.official_by_board = self._official()
        # hand-checked board records (registration, programs, transfers, supports, planning), inherited by schools
        self.info = family.BoardInfo(HERE / "board-info")
        self.info.dates = board_dates.BoardDates(HERE / "board-dates.json")
        self.admission = board_admission.BoardAdmission(HERE / "board-admission.json")
        self.common = common_questions.CommonQuestions(HERE / "common-questions.json")
        self.supervision = family.load_supervision(HERE / "board-supervision.json")  # S3: two readers, board pages
        # a board's own bell-time list, shown only once a second reader has checked it (site/bell-times/)
        self.bells = family.BellTimes(HERE / "bell-times")
        # each school's building capacity where its board's plan gives one (hand-transcribed records)
        self.capacity = {}
        for bsid, rec in self.info.schools.items():
            r = next((r for r in rec.get("records", []) if (r.get("facts") or {}).get("capacity_otg")), None)
            if r:
                self.capacity[bsid] = {"otg": r["facts"]["capacity_otg"], "title": r.get("title"), "url": r.get("url"), "date": r.get("source_date")}
        self.env.globals.update(level_label=level_label, program_help=family.PROGRAM_HELP, coverage=family.COVERAGE, grade_label=family.GRADE_LABEL,
                                board_info_coverage=self.info.coverage())

    # ------------------------------------------------------------------
    def context_json(self) -> str:
        """/data/context-medians.json: board and province medians of each student-context measure, for Compare."""
        ctx = {"board": defaultdict(dict), "province": defaultdict(dict)}
        for (bn, key), v in self.ctx_board.items():
            ctx["board"][bn][key] = v
        for (lang, key), v in self.ctx_prov.items():
            ctx["province"][lang][key] = v
        return json.dumps(ctx, separators=(",", ":"))

    def context_medians(self):
        board_vals, prov_vals = defaultdict(list), defaultdict(list)
        for s in self.schools.values():
            for it in (s.get("context") or {}).get("items", []):
                if it["value"] is not None:
                    board_vals[(s["board_number"], it["key"])].append(it["value"])
                    prov_vals[(s["language"], it["key"])].append(it["value"])
        self.ctx_board = {k: median(v) for k, v in board_vals.items() if len(v) >= 3}
        self.ctx_prov = {k: median(v) for k, v in prov_vals.items()}

    def _official(self):
        out = {}
        for bn, b in self.boards.items():
            d = {}
            for i in b["indicators"]:
                if i["key"] in ("g6_reading", "osslt") and i["value"] is not None:
                    d.setdefault(i["key"], {})[i["year"]] = i
            out[b["number"]] = d
        return out

    # ------------------------------------------------------------------
    def set_lang(self, lang: str) -> None:
        i18n.use(lang)
        self.env.globals["lang"] = lang
        self.info.lang = lang
        self.meta["data_updated_human"] = human_date(self.meta.get("data_updated"))  # month names in this language
        self.env.globals["pc"] = i18n.NBSP + "%" if lang == "fr" else "%"

    def glossary_groups(self) -> list[dict]:
        """D4: the glossary's groups, each A to Z in the page's own language (each language renders on its own), with
        an index of short labels sorted the way they read: the abbreviation, the short "chip" label or the term."""
        az = lambda s: unicodedata.normalize("NFKD", s).casefold()  # noqa: E731
        out = []
        for key, title in family.GLOSSARY_GROUPS:
            terms = sorted((g for g in family.GLOSSARY if g["group"] == key), key=lambda g: az(_(g["term"])))
            chips = [{"key": g["key"], "label": g["abbr"] or _(g.get("chip") or g["term"]),
                      "title": _(g["term"]) if (g["abbr"] or g.get("chip")) else ""} for g in terms]
            out.append({"key": key, "title": title, "terms": terms, "chips": sorted(chips, key=lambda c: az(c["label"]))})
        return out

    def render(self, rel: str, template: str, **ctx) -> None:
        en_path = ctx.pop("path", None) or "/" + rel.replace("index.html", "")
        lang = i18n.CURRENT.lang
        if lang != "en":
            rel = f"{lang}/{rel}"
        ctx["path"] = i18n.CURRENT.url(en_path)
        ctx["alternates"] = {lg: (en_path if lg == "en" else f"/{lg}{en_path}") for lg in i18n.LANGS}
        card = ctx.pop("card", None)
        if card:
            # a share picture of its own: name and place only, never a result (see scripts/share-cards.mjs)
            spec = {"t": str(card["t"]), "s": str(card.get("s") or ""), "m": str(card.get("m") or ""), "c": CARD_COLORS.get(card.get("sys"), CARD_COLORS["other"])}
            self.cards[card["file"]] = spec
            ctx["og_image"] = f"/static/og/{card['file']}.png?v={short_hash(json.dumps(spec, sort_keys=True).encode())}"
            ctx["og_alt"] = spec["t"]
        ld = list(ctx.pop("ld", None) or [])
        crumbs = ctx.pop("crumbs", None)
        if crumbs:
            # the visible breadcrumb, as data for search engines
            trail = [(_("Home"), "/")] + list(crumbs)
            ld.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": i, "name": str(name), "item": SITE_URL + i18n.CURRENT.url(href or en_path)}
                for i, (name, href) in enumerate(trail, 1)]})
        ctx["ld"] = [json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") for x in ld]
        ctx.setdefault("description", _("Find Ontario public schools by name, city or postal code. EQAO results in context, with a source for every number."))
        html = self.env.get_template(template).render(**ctx)
        if ctx.get("page_kind") == "school":
            html = link_terms(html)
        if "<pre" not in html:
            html = re.sub(r"\n[ \t]+", "\n", html)  # drop template indentation (≈30% smaller pages)
        html = re.sub(r"\n\s*\n+", "\n", html)
        # a distance never splits from its unit at a line end ("3.2" / "km"): a no-break space works in text and attributes
        html = KM_RE.sub("\\1\u00a0km", html)
        out = DIST / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
        self.pages += 1

    # ------------------------------------------------------------------
    def school_page(self, s: dict) -> None:
        if s["system"] == FIRST_NATION:
            return self.first_nation_page(s)
        years_all = self.meta["eqao_years"]
        by_a = defaultdict(list)
        for e in s["eqao"]:
            by_a[e["assessment"]].append(e)
        results = []
        historical = []  # paper-era results (2016-17 to 2018-19): kept, shown apart, never joined to the current trend
        official = self.official_by_board.get(s["board_number"], {})
        current_years = [y for y in years_all if y >= self.meta["eqao_eras"]["current_from"]]
        for aid in ASSESSMENT_ORDER:
            all_rows = sorted(by_a.get(aid, []), key=lambda r: r["year"])
            if not all_rows:
                continue
            a = self.meta["assessments"][aid]
            paper = [r for r in all_rows if r.get("era") == "paper"]
            rows = [r for r in all_rows if r.get("era") != "paper"]
            if paper:
                historical.append({"id": aid, "grade": a["grade"], "subject": a["subject"], "rows": paper,
                                   "codes": sorted({r["code"] for r in paper if r.get("code")})})
            if not rows:
                continue  # Grade 9 academic/applied: historical only
            yrs = [y for y in current_years if any(r["year"] == y for r in rows)] or [r["year"] for r in rows]
            last = rows[-1]
            summary = self.summary_sentence(s, a, last, rows)
            off = None
            key = {"g6-reading": "g6_reading", "osslt": "osslt"}.get(aid)
            if key and key in official:
                yr = max(official[key])
                off = {"year": yr, "value": official[key][yr]["value"], "source_id": official[key][yr]["source_id"]}
            # EQAO's open data adds the level split and participation for its years (shown under the chart)
            detail = None
            if last.get("levels") or last.get("participation") is not None:
                lv = last.get("levels") or []
                detail = {"year": last["year"], "participation": last.get("participation"),
                          "levels": [{"n": 4 - i, "v": v, "w": (v if isinstance(v, (int, float)) else 0.5)} for i, v in enumerate(lv) if v is not None]}
            results.append({
                "id": aid, "grade": a["grade"], "subject": a["subject"], "rows": rows, "summary": summary, "official": off, "detail": detail,
                "svg": charts.card_line_chart(rows, yrs, gap=False,
                                         title=_("{grade} {subject}: this school, median school in the board and Ontario median by year, {first} to {last}",
                                                 grade=_(a["grade"]), subject=_(a["subject"]), first=yrs[0], last=yrs[-1])),
                "codes": sorted({r["code"] for r in rows if r.get("code")}),
                "paper_years": [r["year"] for r in paper],
            })
        enrol = s["enrolment"]
        enrol_latest = enrol[-1] if enrol else None
        enrol_change = None
        vals = [e for e in enrol if e["value"] is not None]
        if len(vals) >= 2 and enrol_latest and enrol_latest["value"] is not None:
            past = next((e for e in reversed(vals) if e["year"][:4] <= str(int(enrol_latest["year"][:4]) - 5)), vals[0])
            if past is not enrol_latest:
                d = enrol_latest["value"] - past["value"]
                enrol_change = _("{change} since {year}", change=("+" if d >= 0 else "−") + i18n.num(abs(d)), year=past["year"])
        context_rows = []
        for it in s["context"]["items"]:
            context_rows.append({**it, "board_median": self.ctx_board.get((s["board_number"], it["key"])),
                                 "province_median": self.ctx_prov.get((s["language"], it["key"]))})
        cs = s.get("class_size") or []
        cs_view = None
        if cs:
            cyears = [r["year"] for r in cs]
            latest_cs = cs[-1]
            cs_view = {
                "latest": latest_cs, "first": cs[0]["year"],
                "svg": charts.wide_line_chart(cs, cyears, title=_("Average Grades 1 to 3 class size at {name}, board median and Ontario median by year", name=s["name"]),
                                              main_key="primary_avg", board_key="primary_board_median", prov_key="primary_province_median",
                                              ymax=30, unit="", gap=False, digits=1),
            }
        ge = s.get("grade_enrolment") or []
        grade_view = None
        if ge:
            order = ["JK", "K"] + [f"G{i}" for i in range(1, 13)]
            used = [g for g in order if any(g in r["grades"] for r in ge)]
            grade_view = {"years": [r["year"] for r in ge][-5:], "rows": [], "latest": ge[-1]}
            for g in used:
                label = _("Junior kindergarten") if g == "JK" else _("Kindergarten") if g == "K" else _(family.GRADE_LABEL[g[1:]])
                cells = []
                for r in ge[-5:]:
                    if g not in r["grades"]:
                        cells.append({"v": None, "code": None})
                    else:
                        cells.append({"v": r["grades"][g], "code": r["codes"].get(g)})
                grade_view["rows"].append({"label": label, "cells": cells})
        neighbours = [self.schools[n["bsid"]] for n in s["nearby"] if n["bsid"] in self.schools]
        # the nearby list shows each school's programs, so a family can see which nearby school offers Immersion
        nearby_badges = {n["bsid"]: family.program_badges(n, self.info.board_listed(n)) for n in neighbours}
        map_data = {
            "center": [s["lon"], s["lat"]],
            "school": {"id": s["bsid"], "n": s["name"], "sys": s["system"], "x": s["lon"], "y": s["lat"]},
            "nearby": [{"id": n["bsid"], "n": n["name"], "sys": n["system"], "x": n["lon"], "y": n["lat"], "g": n["grades"], **self.pt_flags(n)} for n in neighbours],
            # the board's own attendance area when it publishes one, else the nearest-school estimate
            "area": (s.get("official_area") or {}).get("geometry") or s.get("nearest_area"),
            "area_kind": "official" if s.get("official_area") else "nearest",
        }
        official_label = official_when = None
        if s.get("official_area"):
            oa = s["official_area"]
            ed = oa.get("edited")
            when = month_year(ed) if ed else None
            if oa.get("effective"):
                official_label = _("Official boundary from {board}, for {effective}", board=s["board_name"], effective=oa["effective"])
            elif when:
                official_label = _("Official boundary from {board}, edited {when}", board=s["board_name"], when=when)
            else:
                official_label = _("Official boundary from {board}", board=s["board_name"])
            # the school year a layer says it is for is not the same thing as when its map was last edited
            official_when = {"effective": oa.get("effective"), "effective_note": oa.get("effective_note"), "edited": when}
        addr = ", ".join(x for x in [s["address"], s["suite"], s["city"], "ON", s["postal_code"]] if x)
        family_view = self.family_view(s, results=results)
        jsonld = {
            "@context": "https://schema.org", "@type": "School" if s["level"] == "elementary" else "HighSchool",
            "name": s["name"], "url": f"{SITE_URL}/school/{s['bsid']}/", "telephone": s["phone"],
            "address": {"@type": "PostalAddress", "streetAddress": s["address"], "addressLocality": s["city"], "addressRegion": "ON",
                        "postalCode": s["postal_code"], "addressCountry": "CA"},
            "geo": {"@type": "GeoCoordinates", "latitude": s["lat"], "longitude": s["lon"]},
            "parentOrganization": {"@type": "Organization", "name": s["board_name"]},
        }
        if s["level"] == "elementary":
            jsonld["@type"] = "ElementarySchool"
        if s["website"]:
            jsonld["sameAs"] = s["website"]
        sys_label = self.meta["systems"][s["system"]]
        latest_eqao = max((e["year"] for e in s["eqao"]), default=None)
        desc = _("{name}, {city}: {level} school ({grades}), {board}.", name=s["name"], city=s["city"] or "Ontario", level=_(s["level"]),
                 grades=s["grades"], board=s["board_name"]) + " "
        if latest_eqao:
            desc += _("EQAO {first} to {last} with board and Ontario medians, enrolment and sources.", first=min(e["year"] for e in s["eqao"]), last=latest_eqao)
        else:
            desc += _("Enrolment, student context, nearby schools and child care, with sources.")
        desc = clip(desc, 160)  # search results cut descriptions at about 160 characters
        # the board's official result under each EQAO chart links to its file: list that file in Sources too
        # (the school's own source list only holds files with a row for the school, so "#src-sbpr-…" led nowhere)
        cited = {r["official"]["source_id"] for r in results if r.get("official")}
        extra = [self.sources[i] for i in sorted(cited - {x["source_id"] for x in s["sources"]}) if i in self.sources]
        if extra:
            s = {**s, "sources": s["sources"] + extra}
        self.render(f"school/{s['bsid']}/index.html", "school.html",
                    title=f"{s['name']} — {s['city'] or s['board_name']}", description=desc, page_kind="school", map=True,
                    ps_near=self.ps_near_view(s), supervision=self.supervision_of(s["board_number"]), s=s, results=results, historical=historical, system_label=sys_label, address_line=addr, official_label=official_label,
                    official_when=official_when, fv=family_view, nearby_badges=nearby_badges,
                    contact_label=self.sources.get("contact-2026-11", {}).get("year", _("current")),
                    enrol_latest=enrol_latest, enrol_change=enrol_change,
                    enrol_svg=charts.wide_bar_chart(enrol, title=_("Enrolment at {name} by school year", name=s["name"])),
                    enrol_svg_card=charts.card_bar_chart(enrol, title=_("Enrolment at {name} by school year", name=s["name"])),
                    latest_eqao=latest_eqao, eqao_span=_("{first} to {last}", first=min(e["year"] for e in s["eqao"]), last=latest_eqao) if latest_eqao else "",
                    context_rows=context_rows, childcare_date=human_date(s["childcare"]["snapshot"]), cs_view=cs_view, grade_view=grade_view,
                    map_json=json.dumps(map_data, separators=(",", ":")).replace("</", "<\\/"),
                    crumbs=[(s["board_name"], f"/board/{s['board_number']}/"), (s["name"], None)], peers=self.peer_view(s),
                    # one picture for both languages: a school's name, town, board and grades read the same
                    card={"file": f"s/{s['bsid']}", "t": s["name"], "s": " · ".join(x for x in [s["city"], s["board_name"]] if x), "m": (s["grades"] or "").replace("-", "–"), "sys": s["system"]},
                    jsonld=json.dumps({k: v for k, v in jsonld.items() if v}, ensure_ascii=False).replace("</", "<\\/"))

    # ------------------------------------------------------------------
    # First Nation schools: a fifth system with the same /school/<id>/ address and page layout as every school.
    # Ontario publishes no results, enrolment or class sizes for them, and nothing is borrowed from elsewhere:
    # results belong to the community (pipeline/first_nation.py).
    FN_LABEL = {"adult": "Adult education", "online": "Online learning", "education-body": "Education body",
                "preschool": "Early learning", "alternative": "Alternative program"}
    FN_PROGRAM_TYPE = {"Site based only": "In person", "Online/Site Based": "In person and online", "Online Only": "Online only"}
    FN_KIND = {"first-nation": "Run by the First Nation", "education-authority": "Run by an education authority",
               "federal": "Run by the federal government", "other": "Run by a First Nation organization"}

    def fn_view(self, s: dict) -> dict:
        """What every First Nation school page and list shares: who runs it, community, label, sources."""
        fnd = s["first_nation"]
        op = fnd.get("operator") or None
        hosts = []
        for x in s.get("record_sources") or []:
            host = re.sub(r"^www\.", "", re.sub(r"^https?://([^/]+).*$", r"\1", x["url"]))
            hosts.append({"url": x["url"], "host": host, "verified": human_date(x["verified"]) if x.get("verified") else None})
        return {"op": op, "kind": _(self.FN_KIND[op["kind"]]) if op else None, "community": fnd.get("community"),
                "label": _(self.FN_LABEL[fnd["label"]]) if fnd.get("label") else None,
                "program_type": _(self.FN_PROGRAM_TYPE.get(fnd.get("program_type") or "", fnd.get("program_type") or "")) if fnd.get("program_type") else None,
                "reg": fnd.get("regulation") or [], "ministry_number": fnd.get("ministry_number"), "ossd": fnd.get("ossd"),
                "sites": fnd.get("sites") or [], "reports": fnd.get("reports") or [], "pinned": s.get("point_kind") == "school",
                "pin": fnd.get("pin"), "reserves": (s.get("community_area") or {}).get("reserves") or [],
                "verified": human_date(fnd.get("verified")), "record_sources": hosts}

    def first_nation_page(self, s: dict) -> None:
        v = self.fn_view(s)
        neighbours = [self.schools[n["bsid"]] for n in s["nearby"] if n["bsid"] in self.schools]
        nearby_badges = {n["bsid"]: family.program_badges(n, self.info.board_listed(n)) for n in neighbours}
        community_pt = {} if v["pinned"] else {"pk": "c"}
        map_data = {
            "center": [s["lon"], s["lat"]],
            "school": {"id": s["bsid"], "n": s["name"], "sys": s["system"], "x": s["lon"], "y": s["lat"], **community_pt},
            "nearby": [{"id": n["bsid"], "n": n["name"], "sys": n["system"], "x": n["lon"], "y": n["lat"], "g": n["grades"], **self.pt_flags(n),
                        **({"pk": "c"} if n.get("point_kind") in ("community", "postal") else {})} for n in neighbours],
            # the community (reserve boundary), or the postal area for a school in a town with no agreed pin yet
            "area": (s.get("community_area") or s.get("postal_area") or {}).get("geometry"),
            "area_kind": "community" if s.get("community_area") else "postal",
        }
        offered = family.grades_offered(s.get("grades"))
        # a school that publishes no street, town or postal code gets no address line (not a lone "ON")
        addr = ", ".join(x for x in [s["address"], s["city"], "ON", s["postal_code"]] if x) if (s["address"] or s["city"] or s["postal_code"]) else None
        op = v["op"]
        jsonld = {
            "@context": "https://schema.org", "@type": {"elementary": "ElementarySchool", "secondary": "HighSchool"}.get(s["level"], "School"),
            "name": s["name"], "url": f"{SITE_URL}/school/{s['bsid']}/", "telephone": s["phone"], "alternateName": s.get("aliases") or None,
            # only the parts the school publishes (three publish no street, town or postal code: no nulls)
            "address": {k: val for k, val in {"@type": "PostalAddress", "streetAddress": s["address"], "addressLocality": s["city"],
                                              "addressRegion": "ON", "postalCode": s["postal_code"], "addressCountry": "CA"}.items() if val},
            "geo": {"@type": "GeoCoordinates", "latitude": s["lat"], "longitude": s["lon"]} if v["pinned"] else None,
            "parentOrganization": {"@type": "Organization", "name": op["name"], **({"url": op["url"]} if op.get("url") else {})} if op else None,
            "sameAs": s["website"] or None,
        }
        where = s["city"] or v["community"] or "Ontario"
        run = _("run by {who}", who=op["name"]) if op else _("First Nation school")
        desc = clip(_("{name}, {where}: a First Nation school ({level}), {run}. Who runs it, grades, the community, nearby schools and child care, with sources.",
                      name=s["name"], where=where, level=level_label(s["level"]).lower(), run=run), 160)
        questions = self.fn_questions(s, v, offered)
        self.render(f"school/{s['bsid']}/index.html", "school-fn.html",
                    title=f"{s['name']} — {where}", description=desc, page_kind="school", map=True,
                    ps_near=self.ps_near_view(s), s=s, v=v, system_label=self.meta["systems"][s["system"]], address_line=addr, offered=offered,
                    grade_span=family.grade_span_label(s.get("grades")) if offered else None,
                    nearby_badges=nearby_badges, childcare_date=human_date(s["childcare"]["snapshot"]), questions=questions,
                    map_json=json.dumps(map_data, separators=(",", ":")).replace("</", "<\\/"),
                    crumbs=[(_("First Nation schools"), "/first-nation-schools/"), (s["name"], None)],
                    card={"file": f"s/{s['bsid']}", "t": s["name"], "s": " · ".join(x for x in [where, op["name"] if op else None] if x),
                          "m": (s["grades"] or "").replace("-", "–"), "sys": s["system"]},
                    jsonld=json.dumps({k: val for k, val in jsonld.items() if val}, ensure_ascii=False).replace("</", "<\\/"))

    def fn_questions(self, s: dict, v: dict, offered: list | None) -> list[str]:
        """Questions for a visit or call, written for First Nation schools; built only from what the page shows."""
        q = [_("Who can attend, and how do families register?")]
        if offered:
            q.append(_("Which grades will the school offer next year, and is there room in the grade my child is entering?"))
        else:
            q.append(_("Which grades does the school offer?"))
        if s["level"] in ("secondary", "both") or v["ossd"]:
            q.append(_("How do students earn credits toward the Ontario Secondary School Diploma here, and where do they go to finish high school?"))
        q.append(_("What language and culture programs does the school offer?"))
        q.append(_("How does the school arrange support if my child needs extra help, and who do we speak to first?"))
        q.append(_("Is transportation provided, and is there child care or early learning nearby?"))
        if v["reg"]:
            q.append(_("If we live in a provincial school board’s area, how does the Reciprocal Education Approach work for this school?"))
        q.append(_("Does the school or its education authority publish an annual report we can read?"))
        return q[:8]

    def first_nation_pages(self) -> None:
        """/first-nation-schools/ (every First Nation school, with a map of their communities) and
        /for-first-nations/ (what the site shows, and how a community corrects, removes, adds or shares)."""
        fn = sorted((s for s in self.schools.values() if s["system"] == FIRST_NATION), key=lambda s: plain(s["name"]))
        rows = []
        for s in fn:
            v = self.fn_view(s)
            rows.append({"bsid": s["bsid"], "name": s["name"], "community": v["community"], "city": s["city"], "level": s["level"], "grades": s["grades"],
                         "operator": (v["op"] or {}).get("name"), "label": v["label"], "pinned": v["pinned"], "reg": bool(v["reg"])})
        geo_path = DATA / "geo" / "first-nation-communities.geojson"
        feats = load(geo_path)["features"] if geo_path.exists() else []
        # the map draws the community outlines from data/geo (first-nation.js) and pins only where two readers agree
        pts = [{"id": s["bsid"], "n": s["name"], "sys": s["system"], "x": s["lon"], "y": s["lat"], "in": True, "g": s["grades"], "l": level_code(s["level"]),
                **({"pk": "c"} if s.get("point_kind") != "school" else {})} for s in fn]
        counts = self.meta["counts"]
        fnm = self.meta.get("first_nation") or {}
        self.render("first-nation-schools/index.html", "first-nation-schools.html", title=_("First Nation schools in Ontario"), page_kind="first-nation-index", map=True,
                    crumbs=[(_("First Nation schools"), None)], rows=rows, n=len(rows), n_pins=sum(1 for r in rows if r["pinned"]),
                    n_reg=sum(1 for r in rows if r["reg"]), n_communities=len(feats), provincial=counts.get("provincial"), fnm=fnm,
                    card={"file": "first-nation" + ("" if i18n.CURRENT.lang == "en" else f"-{i18n.CURRENT.lang}"), "t": _("First Nation schools in Ontario"),
                          "s": _("{n} schools", n=i18n.num(len(rows))), "m": "", "sys": FIRST_NATION},
                    map_json=json.dumps({"schools": pts, "names": {s["bsid"]: s["name"] for s in fn}}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
                    description=_("Every First Nation school on this site: who runs it, its community and grades, on the same footing as provincially funded schools. Results belong to each community."))
        self.render("for-first-nations/index.html", "for-first-nations.html", title=_("For First Nations and education authorities"), page_kind="for-first-nations",
                    crumbs=[(_("For First Nations and education authorities"), None)], contact_email=CONTACT_EMAIL, corrections_url=CORRECTIONS_URL,
                    n=len(rows), n_pins=sum(1 for r in rows if r["pinned"]), today=human_date(date.today().isoformat()),
                    description=_("For First Nations, education authorities and school staff: what this site shows about First Nation schools, where it comes from, and how to correct it, remove it, add a school or share results."))

    def family_view(self, s: dict, *, results: list) -> dict:
        """Everything a family needs to act on: grades, programs, the board's sourced records, student
        experience, coverage states for missing sections, and questions to ask."""
        offered = family.grades_offered(s.get("grades"))
        listed = self.info.board_listed(s)
        badges = family.program_badges(s, listed)
        keys = {b["key"] for b in badges}
        info = self.info.for_school(s, keys)
        sq = self.sq_view(s)
        cs = s.get("class_size_status") or {}
        cs_text = None
        if cs.get("status") == "match_unresolved":
            names = [self.schools[b]["name"] + (f" ({self.schools[b]['city']})" if self.schools[b].get("city") else "") for b in cs["others"] if b in self.schools]
            cs_text = _("The Ministry's class lists name schools rather than numbering them, and {board} has another school with this same name ({names}). The lists can't tell the two apart, so we show no class sizes for either rather than guess.",
                        board=s["board_name"], names=", ".join(names))
        elif cs.get("status") == "not_listed":
            cs_text = _("This school is not in the Ministry's elementary class lists under any name it has used since 2015-16.")
        prox = s.get("proximity_area")
        prox_text = None
        if not s.get("official_area"):
            if prox == "immersion_only":
                prox_text = _("No nearest-school area is drawn for this school. The Ministry lists it as offering French Immersion but neither Core nor Extended French, so it is most likely a French Immersion school that families choose for the program, not a neighbourhood school. Who can attend is set by the board's program rules.")
            elif prox == "not_regular":
                prox_text = _("No nearest-school area is drawn for {kind} schools: families don't attend them by neighbourhood.",
                              kind=_(s.get("special") or "special-purpose").lower())
            elif prox == "other_system":
                prox_text = _("No nearest-school area is drawn for provincial and other special schools.")
        questions = family.visit_questions(s, info=info, badges=badges, offered=offered, class_status=cs,
                                           has_childcare_here=bool(s["childcare"]["at_address"]), sq=s.get("student_experience") or [])
        return {"offered": offered, "grade_span": family.grade_span_label(s.get("grades")), "badges": badges, "listed": listed,
                "strip": self.freshness_strip(s, info), "key_dates": self.info.key_dates(s["board_number"], s["level"], s.get("grades")),
                "council": self.info.school_council(s["board_number"]), "office": self.info.dates.office(s["board_number"]), "bell": self.bells.for_school(s),
                "admission": self.admission.for_school(s["board_number"], s["level"]),
                "in_building": self.info.in_building(s),
                "opened": family.opened_label(s.get("date_open")),
                "info": info, "sq": sq, "cs_status": cs, "cs_text": cs_text, "prox_text": prox_text, "questions": questions,
                "locator": self.env.globals["locators"].get(s["board_number"])}

    def freshness_strip(self, s: dict, info: dict) -> list[dict]:
        """"Last updated" under a school's name, built only from fields the page already cites: the Ministry list's
        month, the latest EQAO school year, and the date the board's information was checked."""
        contact = self.sources.get("contact-2026-11") or {}
        years = sorted({e["year"] for e in s["eqao"]})
        out = []
        if contact.get("year"):
            out.append({"label": _("Ministry data"), "text": date_text(contact["year"]), "href": "#src-contact-2026-11"})
        out.append({"label": _("EQAO"), "text": years[-1] if years else _("no results listed"), "href": "#results"})
        out.append({"label": _("Board info checked"), "text": human_date(info["checked"]) if info.get("checked") else _("not collected"), "href": "#board-info"})
        return out

    def sq_view(self, s: dict) -> list[dict]:
        out = []
        for b in s.get("student_experience") or []:
            m = self.meta["student_questionnaire"].get(b["source_id"])
            if not m:
                continue
            qs = {q["key"]: q for q in m["questions"]}
            five = len(qs[next(iter(qs))]["options"]) > 4
            grade = {"3": _("Grade 3"), "6": _("Grade 6"), "9": _("Grade 9"), "10": _("Grade 10 (OSSLT)")}[b["grade"]]
            items = []
            for it in b["items"]:
                q = qs.get(it["key"])
                if not q:
                    continue
                dist = None
                if it.get("pct"):
                    dist = [{"label": lab, "pct": p, "n": n} for lab, p, n in zip(q["options"], it["pct"], it["counts"])]
                items.append({**it, "label": q["label"], "question": q["question"], "base": q["base"], "agree": q["agree"], "dist": dist})
            out.append({"grade": grade, "year": b["year"], "source_id": b["source_id"], "withheld": b["withheld"],
                        "respondents": b["respondents"], "five_point": five, "rows": items})
        return out

    def pt_flags(self, s: dict) -> dict:
        """Program flags for a map point, the same short keys as the search index (popups show badges from them)."""
        f = (s.get("programs") or {}).get("fsl") or {}
        sh = (s.get("programs") or {}).get("shsm")
        ap, ib = (s.get("programs") or {}).get("ap"), (s.get("programs") or {}).get("ib")
        listed = self.info.board_listed(s)
        out = {"lang": (s.get("language") or "")[:1], "fi": 1 if f.get("immersion") else 0, "ef": 1 if f.get("extended") else 0,
               "sh": len(sh["sectors"]) if sh else 0, "ap": len(ap["courses"]) if ap else 0, "ib": ",".join(ib["programmes"]) if ib else "",
               **self.board_flags(listed), **self.building_flags(s)}
        return {k: v for k, v in out.items() if v}

    # Search-index and map-point flags for programs a school's board lists it under (from site/board-info),
    # next to the official lists' flags: fb = French Immersion, eb = Extended French, apb = AP, ibb = IB.
    BOARD_FLAGS = {"french-immersion": "fb", "extended-french": "eb", "ap": "apb", "ib": "ibb"}

    def board_flags(self, listed: dict) -> dict:
        return {flag: 1 for prog, flag in self.BOARD_FLAGS.items() if prog in listed}

    def building_flags(self, s: dict) -> dict:
        """bab = the board lists a before- or after-school program it runs itself in this building (site/board-info
        board-before-after), so the before/after filter finds it next to licensed sites (ba). Special education classes
        get no flag: a child is placed in one by the board's IPRC, not by choosing a school."""
        return {"bab": 1} if self.info.in_building(s)["before_after"] else {}

    def official_areas_file(self) -> int:
        """/data/official-areas.json: the attendance areas boards publish themselves (the geometry each school page already
        draws), in one file for the "Search near {postal code}" result to test a point against in the browser. Fetched only
        when someone searches near a postal code. Coordinates are rounded to 5 decimals (about a metre)."""
        def rnd(c):
            return [round(x, 5) for x in c] if isinstance(c[0], (int, float)) else [rnd(i) for i in c]
        areas = []
        for s in sorted(self.schools.values(), key=lambda s: s["bsid"]):
            oa = s.get("official_area")
            if oa and oa.get("geometry"):
                g = oa["geometry"]
                areas.append({"id": s["bsid"], "n": s["name"], "b": s["board_name"], "l": s["level"], "e": oa.get("edited"),
                              "g": {"type": g["type"], "coordinates": rnd(g["coordinates"])}})
        (DIST / "data" / "official-areas.json").write_text(json.dumps({"areas": areas}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        return len(areas)

    def peers_file(self) -> int:
        """/data/peers.json: each school's "schools like this one" (up to five school numbers, as its page lists them), for
        Compare's "Start from a school's similar schools". Only schools whose page lists them (three or more)."""
        out = {}
        for bsid, ids in self.peers.items():
            ok = [i for i in ids if i in self.schools]
            if bsid in self.schools and len(ok) >= 3:
                out[bsid] = ok
        (DIST / "data" / "peers.json").write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
        return len(out)

    def board_records(self, board: str) -> dict:
        return self.info.for_board(board)

    def index_with_board_lists(self) -> int:
        """Add board-listed programs to the search index the browser loads (/data/schools-index.json), the
        BOARD_FLAGS keys (fb = the board lists it as a French Immersion school, shown even when the Ministry's
        preliminary FSL list doesn't flag it), so search, maps and the school page agree."""
        p = DIST / "data" / "schools-index.json"
        idx = load(p)
        n = 0
        for r in idx:
            r["c"] = display.place(r.get("c"))
            s = self.schools.get(r["id"])
            flags = {**self.board_flags(self.info.board_listed(s)), **self.building_flags(s)} if s else {}
            if flags:
                r.update(flags)
                n += 1
        for r in idx:
            if (self.schools.get(r["id"]) or {}).get("municipality") in GTA:
                r["gta"] = 1
        p.write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        # phone number -> schools, loaded only when someone types a phone number
        phones: dict[str, list[str]] = {}
        for s in self.schools.values():
            digits = re.sub(r"\D", "", s.get("phone") or "")
            if len(digits) == 10:
                phones.setdefault(digits, []).append(s["bsid"])
        (DIST / "data" / "school-phones.json").write_text(json.dumps(phones, separators=(",", ":")), encoding="utf-8")
        # Compare reads each school's JSON: give it the same practical facts the school page shows
        # (grades offered, program badges incl. the board's own lists, address lookup, registration page,
        # Immersion entry grade), so the two never disagree.
        for s in self.schools.values():
            listed = self.info.board_listed(s)
            badges = family.program_badges(s, listed)
            info = self.info.for_school(s, {b["key"] for b in badges})
            T = info["topics"]
            reg = next((r for r in T.get("registration", [])), None)
            fi_entry = family.entry_grades(T.get("program", []))
            loc = next((r for r in T.get("address_lookup", [])), None) or self.env.globals["locators"].get(s["board_number"])
            s_out = {**s, "family": {
                "grades_offered": family.grades_offered(s.get("grades")), "grade_span": family.grade_span_label(s.get("grades")),
                "badges": badges, "listed": listed, "info_collected": info["collected"], "checked": info["checked"],
                "locator": {"url": loc["url"], "title": loc.get("title") or "Check your address"} if loc else None,
                "register": {"url": reg["url"], "title": reg["title"]} if reg else None,
                "fi_entry": fi_entry, "opened": family.opened_label(s.get("date_open")),
                "fi_page": next(({"url": r["url"], "title": r["title"]} for r in T.get("program", []) if r.get("program") == "french-immersion"), None),
                "transfer": next(({"url": r["url"], "title": r["title"], "kind": r["kind"]} for r in T.get("transfer", [])), None),
                # before/after programs the board runs itself here (Compare's before/after row, next to licensed sites)
                "board_before_after": [{"url": e["url"], "title": e["title"], "options": e["options"]} for e in self.info.in_building(s)["before_after"]],
            }}
            (DIST / "data" / "schools" / f"{s['bsid']}.json").write_text(json.dumps(s_out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        return n

    def summary_sentence(self, s, a, last, rows=()) -> str:
        v = last["pct_at_or_above_standard"]
        yr = last["year"]
        if v is None:
            code = last.get("code") or ""
            expl = _(self.meta["codes"].get(code, {}).get("explain", "No value published."))
            return _("<b>{year}:</b> no result shown ({code}). {explain}", year=yr, code=code, explain=expl)
        if a["grade"] == "Grade 10":
            parts = [_("In <b>{year}</b>, <b>{v}%</b> of {grade} students passed the literacy test on their first try.", year=yr, v=i18n.num(v), grade=_(a["grade"]))]
        else:
            parts = [_("In <b>{year}</b>, <b>{v}%</b> of {grade} students met the provincial standard in {subject}.",
                       year=yr, v=i18n.num(v), grade=_(a["grade"]), subject=_(a["subject"]).lower())]
        bm, pm = last.get("board_median"), last.get("province_median")
        if bm is not None and pm is not None:
            parts.append(" " + _("Median school in the board {board}%, Ontario median {ontario}%.", board=i18n.num(bm), ontario=i18n.num(pm)))
        elif bm is not None:
            parts.append(" " + _("Median school in the board {board}%.", board=i18n.num(bm)))
        elif pm is not None:
            parts.append(" " + _("Ontario median {ontario}%.", ontario=i18n.num(pm)))
        # A change is only stated within one assessment era (EQAO's current trend line starts in 2021-22),
        # and it compares different groups of students, not the same children's progress.
        era = last.get("era")
        pts = [r for r in rows if r["pct_at_or_above_standard"] is not None and r.get("era") == era]
        if era == "current" and len(pts) >= 2 and pts[0]["year"] != pts[-1]["year"]:
            d = round(pts[-1]["pct_at_or_above_standard"] - pts[0]["pct_at_or_above_standard"], 1)
            n, y0 = i18n.num(abs(d)), pts[0]["year"]
            if not d:
                sent = _("That is the same as in {year} (a different group of students).", year=y0)
            elif d > 0:
                sent = (_("That is {n} point higher than in {year} (a different group of students).", n=n, year=y0) if abs(d) == 1
                        else _("That is {n} points higher than in {year} (a different group of students).", n=n, year=y0))
            else:
                sent = (_("That is {n} point lower than in {year} (a different group of students).", n=n, year=y0) if abs(d) == 1
                        else _("That is {n} points lower than in {year} (a different group of students).", n=n, year=y0))
            parts.append(" " + sent)
        return "".join(parts)

    # ------------------------------------------------------------------
    def board_page(self, b: dict) -> None:
        schools = sorted((self.schools[x] for x in b["schools"] if x in self.schools), key=lambda s: plain(s["name"]))
        rows = []
        for s in schools:
            e = s["enrolment"][-1] if s["enrolment"] else None
            rows.append({"bsid": s["bsid"], "name": s["name"], "level": s["level"], "grades": s["grades"], "city": s["city"],
                         "special": s["special"], "enrol": e["value"] if e and e["year"] == b["enrolment_total"]["year"] else None,
                         "fi": bool(((s.get("programs") or {}).get("fsl") or {}).get("immersion")) or "french-immersion" in self.info.board_listed(s),
                         "badges": family.program_badges(s, self.info.board_listed(s))})
        school_groups = []  # A-Z groups for the school list; "École" files under E
        for r in rows:
            first = plain(r["name"])[:1].upper()
            letter = first if first.isalpha() else "#"
            if not school_groups or school_groups[-1]["letter"] != letter:
                school_groups.append({"letter": letter, "schools": []})
            school_groups[-1]["schools"].append(r)
        releases = []
        for i in b["indicators"]:
            if i["source_id"] not in [r["source_id"] for r in releases]:
                releases.append({"source_id": i["source_id"], "label": self.sources.get(i["source_id"], {}).get("note", "").split(":")[0] or i["source_id"]})
        for r in releases:
            r["label"] = {"sbpr-2026-11": _("Nov 2026 release"), "sbpr-2026-05": _("May 2026 release")}.get(r["source_id"], r["source_id"])
        by_key = defaultdict(dict)
        for i in b["indicators"]:
            yl = _("cohort {cohort}", cohort=i["cohort"]) if i.get("cohort") else i["year"]
            by_key[i["key"]][i["source_id"]] = {**i, "year_label": yl}
        indicators = []
        labels = {}
        for i in b["indicators"]:
            labels[i["key"]] = i["label"]
        for k in SBPR_ROWS:
            if k in by_key:
                indicators.append({"label": labels[k], "change": k.endswith("_change"), "cells": [by_key[k].get(r["source_id"]) for r in releases]})
        headline = []
        if releases:
            first = releases[0]["source_id"]
            for k, lab in (("g6_reading", _("Grade 6 reading")), ("osslt", _("OSSLT pass, first try")), ("grad_5yr", _("5-year graduation"))):
                c = by_key.get(k, {}).get(first)
                if c:
                    headline.append({"label": lab, "value": c["value"], "code": c.get("code"), "year_label": c["year_label"]})
        years_all = self.meta["eqao_years"]
        med = defaultdict(list)
        for m in b["eqao_medians"]:
            med[m["assessment"]].append(m)
        medians = []
        medians_paper = []  # 2016-17 to 2018-19: a different test, listed apart and never joined to the current lines
        for aid in ASSESSMENT_ORDER:
            all_rws = sorted(med.get(aid, []), key=lambda r: r["year"])
            if not all_rws:
                continue
            a = self.meta["assessments"][aid]
            paper = [r for r in all_rws if r.get("era") == "paper"]
            rws = [r for r in all_rws if r.get("era") != "paper"]
            if paper:
                medians_paper.append({"grade": a["grade"], "subject": a["subject"], "rows": paper})
            if not rws:
                continue
            yrs = [y for y in years_all if any(r["year"] == y for r in rws)]
            medians.append({"grade": a["grade"], "subject": a["subject"], "rows": rws,
                            "svg": charts.card_line_chart(rws, yrs, gap=False, title=_("{grade} {subject}: board median and Ontario median, {first} to {last}", grade=_(a["grade"]), subject=_(a["subject"]), first=yrs[0], last=yrs[-1]),
                                         main_key="board_median", main_label=_("Board median"))})
        # chart helper draws board_median dashed too; blank it so only the two lines show
        for m in medians:
            m["svg"] = m["svg"].replace('class="s-board"', 'class="s-board" style="display:none"').replace('class="p-board"', 'class="p-board" style="display:none"')
        types = {"english-public": _("English-language public district school board"), "english-catholic": _("English-language Catholic district school board"),
                 "french-public": _("French-language public district school board"), "french-catholic": _("French-language Catholic district school board"),
                 "other": _("Provincial school, hospital school or school authority")}
        b = {**b, "full_type": types[b["system"]]}
        csm = b.get("class_size_medians") or []
        cs_board = None
        if csm:
            rows_cs = [{"year": r["year"], "board_median": r["primary_median"], "province_median": r["province_median"], "board_n": r["n"]} for r in csm]
            cs_board = {"rows": rows_cs, "svg": charts.wide_line_chart(rows_cs, [r["year"] for r in rows_cs], title=_("Average Grades 1 to 3 class size: median school in the board and in Ontario"),
                                                                      main_key="board_median", board_key="_none", prov_key="province_median", ymax=30, unit="", gap=False, digits=1)}
        # board context: suspension trend chart (board vs Ontario) and spending split
        ctx = b.get("context") or {}
        safe = ctx.get("safe")
        safe_view = None
        if safe and any(r["rate"] is not None for r in safe["series"]):
            sr = [{"year": r["year"], "board_median": r["rate"], "province_median": r["province_rate"], "code": r["rate_code"]} for r in safe["series"]]
            top = max([r["rate"] or 0 for r in safe["series"]] + [r["province_rate"] or 0 for r in safe["series"]])
            ymax = max(2, int(top) + (2 if top < 10 else 4))
            safe_view = {"rows": safe["series"], "last": next(r for r in reversed(safe["series"]) if r["rate"] is not None),
                         "svg": charts.wide_line_chart(sr, [r["year"] for r in sr], title=_("Share of {name} students suspended each year, with Ontario", name=b["name"]),
                                                       main_key="board_median", main_label=b["name"], board_key="_none", prov_key="province_median",
                                                       ymax=ymax, unit="%", gap=False)}
        spend = ctx.get("spending")
        spend_view = None
        if spend:
            parts = [("instruction", _("Classroom"), _("teachers, assistants, supplies, principals, guidance")),
                     ("accommodation", _("Buildings"), _("running, repairing and renewing schools")),
                     ("transportation", _("Transportation"), _("school buses")),
                     ("administration", _("Administration"), _("trustees, director, board offices")),
                     ("other", _("Other"), _("everything else"))]
            spend_view = {**spend, "parts": [{"key": k, "label": l, "what": w, "v": spend["parts"].get(k, 0),
                                              "pct": round(100 * spend["parts"].get(k, 0) / spend["per_student"])} for k, l, w in parts if spend["parts"].get(k, 0) > 0]}
        map_data = {"schools": [{"id": s["bsid"], "n": s["name"], "sys": s["system"], "x": s["lon"], "y": s["lat"], "l": level_code(s["level"]), "g": s["grades"], **self.pt_flags(s)} for s in schools],
                    "board": b["number"], "system": b["system"]}
        places = Counter(cities.slug(s["city"]) for s in self.schools.values() if s["board_number"] == b["number"])
        board_places = [{"slug": k, "name": self.cities[k]["name"], "count": n} for k, n in sorted(places.items(), key=lambda kv: kv[0]) if k in self.cities]
        self.render(f"board/{b['number']}/index.html", "board.html", title=b["name"], page_kind="board", map=True, board_places=board_places, table=self.board_table(b, schools), building=self.info.board_building(schools),
                    shsm_schools=self.shsm["boards"].get(b["number"], 0), shsm_year=self.shsm["listed"]["year"],
                    card={"file": f"b/{b['number']}" + ("" if i18n.CURRENT.lang == "en" else f"-{i18n.CURRENT.lang}"), "t": b["name"],
                          "s": _("1 school") if len(schools) == 1 else _("{n} schools", n=i18n.num(len(schools))), "m": _(b.get("system_label") or ""), "sys": b.get("system")},
                    crumbs=[(_("School boards"), "/boards/"), (b["name"], None)],
                    description=_("{name}: {n} schools, official board results, EQAO medians across its schools and a map, with sources.", name=b["name"], n=len(schools)),
                    safe_view=safe_view, spend_view=spend_view, fsl_enrol=ctx.get("fsl_enrolment"),
                    b=b, schools=rows, school_groups=school_groups, cs_board=cs_board, indicators=indicators, indicator_releases=releases, headline=headline, medians=medians, medians_paper=medians_paper, board_info=self.board_records(b["number"]), board_sq=self.sq_view(b),
                    key_dates=self.info.key_dates(b["number"]), school_council=self.info.school_council(b["number"]), support_office=self.info.dates.office(b["number"]), supervision=self.supervision_of(b["number"]), admission=self.admission.for_board(b["number"]),
                    map_json=json.dumps(map_data, separators=(",", ":")).replace("</", "<\\/"))

    # ------------------------------------------------------------------
    def fsa_page(self, f: dict) -> None:
        ids = [(x, True) for x in f["in"]] + [(x, False) for x in f["near"]] + [(x, False) for x in f.get("closest", [])]
        groups = defaultdict(list)
        seen = set()
        for bsid, inside in ids:
            if bsid in seen or bsid not in self.schools:
                continue
            seen.add(bsid)
            s = self.schools[bsid]
            groups[(s["system"], s["level"])].append({"bsid": bsid, "name": s["name"], "board_name": s["board_name"] or _("First Nation school"), "grades": s["grades"], "inside": inside,
                                                   "badges": family.program_badges(s, self.info.board_listed(s))})
        glist = []
        for system in SYSTEM_ORDER:
            for level in LEVELS:
                items = sorted(groups.get((system, level), []), key=lambda x: (not x["inside"], x["name"]))
                if items:
                    glist.append({"system": system, "system_label": self.meta["systems"][system], "level": level, "entries": items})
        c = f["census"] or {}
        fields = {x["key"]: x for x in self.meta["census_fields"]}

        def fmt(key):
            v = c.get(key)
            if v is None:
                return "—"
            unit = fields[key]["unit"]
            if unit == "pct":
                return i18n.pct(v)
            if unit == "dollars":
                return i18n.money(v)
            if unit == "count":
                return i18n.num(v)
            return i18n.num(v, 1)
        kpis = []
        # the Census Profile gives no density for FSAs: the pipeline divides population by the boundary file's land area
        density_line = None
        if c and c.get("density_per_km2") is not None:
            density_line = (_("{density} per km², calculated by this site", density=fmt("density_per_km2"))
                            if c.get("density_calculated") else _("{density} per km²", density=fmt("density_per_km2")))
        if c:
            kpis = [
                {"label": _("Population, 2021"), "value": fmt("population"), "d": density_line},
                {"label": _("Children 0–14"), "value": fmt("children_0_14"), "d": _("{pct} of residents", pct=fmt("children_0_14_pct"))},
                {"label": _("Households: couples with children"), "value": fmt("couple_hh_children_pct"), "d": _("One-parent: {pct}", pct=fmt("one_parent_hh_pct"))},
                {"label": _("Median household income (2020)"), "value": fmt("median_household_income"), "d": _("Before tax")},
                {"label": _("Children 0–17 in low income"), "value": fmt("low_income_0_17_pct"), "d": _("LIM-AT, 2020")},
                {"label": _("Non-official language at home"), "value": fmt("home_other_pct"), "d": _("French at home: {pct}", pct=fmt("home_french_pct"))},
            ]
            if c.get("edu_postsecondary_pct") is not None:
                kpis.append({"label": _("Adults 25–64 with a postsecondary credential"), "value": fmt("edu_postsecondary_pct"),
                             "d": _("College: {college} · Bachelor’s or higher: {degree}", college=fmt("edu_college_pct"), degree=fmt("edu_bachelor_plus_pct"))})
        census_rows = [{"label": x["label"], "value": fmt(x["key"]), "calculated": x["key"] == "density_per_km2" and bool(c.get("density_calculated"))}
                       for x in self.meta["census_fields"]] if c else []
        pts = []
        for bsid, inside in ids:
            if bsid in self.schools:
                s = self.schools[bsid]
                pts.append({"id": bsid, "n": s["name"], "sys": s["system"], "x": s["lon"], "y": s["lat"], "in": inside, "g": s["grades"], "l": level_code(s["level"]), **self.pt_flags(s), **({"pk": "c"} if s.get("point_kind") in ("community", "postal") else {})})
        map_data = {"fsa": f["fsa"], "boundary": f["boundary"], "schools": pts}
        place = f" ({f['place']})" if f["place"] else ""
        fsa_places = Counter(cities.slug(self.schools[x]["city"]) for x in f["in"] if x in self.schools)
        self.render(f"fsa/{f['fsa']}/index.html", "fsa.html", title=_("Schools in postal area {fsa}", fsa=f["fsa"]) + place, page_kind="fsa", map=True,
                    crumbs=[(_("Postal areas"), "/areas/"), (f["fsa"], None)], private=self.private_rows(self.private_by_fsa.get(f["fsa"], [])),
                    ps=self.ps_rows(self.ps_by_fsa.get(f["fsa"], [])),
                    fsa_places=[{"slug": k, "name": self.cities[k]["name"], "count": len(self.cities[k]["ids"])} for k, n in fsa_places.most_common() if k in self.cities],
                    description=_("Public schools in and near Ontario postal area {fsa}{place}, grouped by board and level, with 2021 Census context and licensed child care.", fsa=f["fsa"], place=place),
                    f=f, groups=glist, census_kpis=kpis, census_rows=census_rows, near_km=1.5, map_sketch=staticmap.svg(f["boundary"], pts),
                    childcare_date=human_date(next(iter(self.schools.values()))["childcare"]["snapshot"]),
                    map_json=json.dumps(map_data, separators=(",", ":")).replace("</", "<\\/"))

    # ------------------------------------------------------------------
    def peer_view(self, s: dict) -> dict | None:
        """Schools like this one (site/similar.py): similar size and student background, listed A to Z."""
        ids = [i for i in self.peers.get(s["bsid"], []) if i in self.schools]
        if len(ids) < 3:
            return None
        rows = []
        for q in sorted((self.schools[i] for i in ids), key=lambda q: plain(q["name"])):
            e = next((x["value"] for x in reversed(q.get("enrolment") or []) if x.get("value") and not x.get("suppressed")), None)
            rows.append({"bsid": q["bsid"], "name": q["name"], "city": q["city"], "board_name": q["board_name"], "enrol": e})
        return {"schools": rows, "compare": "/compare/?ids=" + ",".join([s["bsid"]] + [r["bsid"] for r in rows])}

    def board_table(self, b: dict, schools: list[dict]) -> dict:
        """One row per school for the board page's sortable tables and its CSV: the latest published figure of each
        kind, with its school year. Nothing is ranked; the page opens sorted A to Z."""
        year = self.meta["latest_eqao_year"]
        cols = {"elementary": ["g3-reading", "g3-writing", "g3-math", "g6-reading", "g6-writing", "g6-math"], "secondary": ["g9-math", "osslt"]}
        out = {"elementary": [], "secondary": []}
        cap_n = cap_enrol = cap_otg = 0
        for s in schools:
            e = next((x for x in reversed(s.get("enrolment") or []) if x.get("value") and not x.get("suppressed")), None)
            eq = {x["assessment"]: x for x in s["eqao"] if x["year"] == year and x.get("era") != "paper"}
            cs = next((c for c in reversed(s.get("class_size") or []) if c.get("primary_avg") is not None), None)
            cap = self.capacity.get(s["bsid"])
            full = round(100 * e["value"] / cap["otg"]) if cap and e else None
            if full is not None:
                cap_n += 1
                cap_enrol += e["value"]
                cap_otg += cap["otg"]
            row = {"bsid": s["bsid"], "name": s["name"], "city": s["city"], "grades": s["grades"], "level": s["level"],
                   "enrol": e["value"] if e else None, "enrol_year": e["year"] if e else None,
                   "eqao": {a: (eq[a]["pct_at_or_above_standard"] if a in eq and eq[a]["pct_at_or_above_standard"] is not None else None) for a in cols[s["level"]]},
                   "eqao_code": {a: (eq[a].get("code") if a in eq else None) for a in cols[s["level"]]},
                   "class_avg": cs["primary_avg"] if cs else None, "class_year": cs["year"] if cs else None,
                   "capacity": cap["otg"] if cap else None, "full": full}
            out[s["level"]].append(row)
        labels = {a: (self.meta["assessments"][a]["grade"], self.meta["assessments"][a]["subject"]) for lv in cols.values() for a in lv}
        enrol_years = Counter(r["enrol_year"] for lv in out.values() for r in lv if r["enrol_year"])
        class_years = Counter(r["class_year"] for r in out["elementary"] if r["class_year"])
        roll = None
        if cap_n:
            roll = {"schools": cap_n, "of": len(schools), "enrol": cap_enrol, "capacity": cap_otg, "pct": round(100 * cap_enrol / cap_otg),
                    "over": sum(1 for lv in out.values() for r in lv if r["full"] is not None and r["full"] > 100),
                    "under": sum(1 for lv in out.values() for r in lv if r["full"] is not None and r["full"] < 60)}
        return {"levels": [{"key": k, "cols": cols[k], "rows": out[k]} for k in ("elementary", "secondary") if out[k]], "labels": labels, "year": year,
                "enrol_year": enrol_years.most_common(1)[0][0] if enrol_years else None,
                "class_year": class_years.most_common(1)[0][0] if class_years else None,
                "has_capacity": bool(cap_n), "roll": roll, "csv": f"/data/downloads/boards/{b['number']}.csv"}

    def board_csvs(self) -> int:
        """The same rows as each board page's tables, as a CSV per board (English headers, raw numbers)."""
        out = DIST / "data" / "downloads" / "boards"
        out.mkdir(parents=True, exist_ok=True)
        ids = ["g3-reading", "g3-writing", "g3-math", "g6-reading", "g6-writing", "g6-math", "g9-math", "osslt"]
        n = 0
        for b in self.boards.values():
            schools = sorted((self.schools[x] for x in b["schools"] if x in self.schools), key=lambda s: plain(s["name"]))
            t = self.board_table(b, schools)
            buf = io.StringIO()
            w = csv.writer(buf, lineterminator="\n")
            w.writerow(["school_number", "school", "board", "level", "grades", "city", "enrolment", "enrolment_year"] +
                       [f"eqao_{a.replace('-', '_')}_pct_{t['year'].replace('-', '_')}" for a in ids] +
                       ["primary_class_size_avg", "class_size_year", "capacity_otg_board_plan", "percent_full", "page"])
            for lv in t["levels"]:
                for r in lv["rows"]:
                    w.writerow([r["bsid"], r["name"], b["name"], r["level"], r["grades"] or "", r["city"] or "", r["enrol"] if r["enrol"] is not None else "", r["enrol_year"] or ""] +
                               [r["eqao"].get(a) if r["eqao"].get(a) is not None else (r["eqao_code"].get(a) or "") for a in ids] +
                               [r["class_avg"] if r["class_avg"] is not None else "", r["class_year"] or "", r["capacity"] or "", r["full"] if r["full"] is not None else "",
                                f"{SITE_URL}/school/{r['bsid']}/"])
            (out / f"{b['number']}.csv").write_text("\ufeff" + buf.getvalue(), encoding="utf-8", newline="")
            n += 1
        return n

    # ------------------------------------------------------------------
    def supervision_of(self, board: str | None) -> dict | None:
        """The board's supervision record; Ontario's own list has a French page to link to."""
        r = self.supervision.get(board)
        return {**r, "url": r["url_fr"]} if r and r.get("url_fr") and i18n.CURRENT.lang == "fr" else r

    def organizations_page(self) -> None:
        search_code = "\n".join([f'<form action="{SITE_URL}{i18n.CURRENT.url("/search/")}" method="get">', f'  <label for="osf-q">{_("Find an Ontario school")}</label>',
                                 f'  <input id="osf-q" name="q" type="search" placeholder="{_("School, city or postal code")}" required>', f'  <button type="submit">{_("Search")}</button>', "</form>"])
        links = [(_("A search for a town"), "/search/?q=London"), (_("Schools near a postal code"), "/search/?q=K1A%200B1&near=1"), (_("A town’s page"), "/city/oakville/"), (_("A postal area, by its first three characters"), "/fsa/M5V/"),
                 (_("A board, by its Ministry number"), "/board/B66052/"), (_("A school, by its Ministry number"), f"/school/{min(self.schools)}/"), (_("A college program search"), "/colleges-universities/programs/?q=nursing")]
        facts = [(_("Accounts and cookies"), _("None. A visitor’s lists stay in their own browser.")),
                 (_("Tracking and ads"), _("None, and nothing is sold.")),
                 (_("Student information"), _h('None is collected. Everything shown is already public. <a href="{url}">Privacy</a>', url=i18n.CURRENT.url("/privacy/"))),
                 (_("Other companies"), _("OpenFreeMap draws the maps. Natural Resources Canada looks up an address or postal code only when this site can’t place it.")),
                 (_("Connection"), _("Encrypted on every page. The site can’t be shown inside another site’s frame.")),
                 (_("Reporting a security problem"), _h('See <a href="/.well-known/security.txt">security.txt</a>.')),
                 (_("Accessibility"), _h('We aim for WCAG 2.1 level AA. Software checks run before each release, but nobody has tested the whole site with a screen reader. <a href="{url}">Accessibility</a>', url=i18n.CURRENT.url("/accessibility/"))),
                 (_("Languages"), _("English and French. The French was translated by computer and hasn’t all been reviewed by a person.")),
                 (_("Who runs it"), _h('One person, independently. There is no contract, support line or promise of uptime. <a href="{url}">About this site</a>', url=i18n.CURRENT.url("/about/"))),
                 (_("If the site stopped"), _h('Copies of the downloads stay yours to use under their licences, and the <a href="{url}">code is public</a>.', url=REPO_URL))]
        self.render("for-organizations/index.html", "for-organizations.html", title=_("For organizations"), page_kind="for-organizations", crumbs=[(_("For organizations"), None)], contact_email=CONTACT_EMAIL,
                    search_code=search_code, links=links, facts=facts,
                    description=_("For libraries, settlement agencies and guidance offices: a search box for your site, links you can build, and answers on privacy, security and accessibility."))

    def write_feed(self, entries: list[dict]) -> None:
        """What's new as an Atom feed, one in each language, so an office can follow changes without checking the page."""
        page, feed = SITE_URL + i18n.CURRENT.url("/whats-new/"), SITE_URL + i18n.CURRENT.url("/whats-new/feed.xml")
        entries = sorted(entries, key=lambda e: e["date"], reverse=True)[:40]
        out = ['<?xml version="1.0" encoding="utf-8"?>', f'<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="{i18n.CURRENT.lang}">', f"<title>{xml_escape(str(_('What’s new')))} · Ontario School Finder</title>",
               f"<id>{feed}</id>", f'<link rel="self" href="{feed}"/>', f'<link href="{page}"/>', f"<updated>{entries[0]['date']}T12:00:00Z</updated>", "<author><name>Ontario School Finder</name></author>"]
        for e in entries:  # the id comes from the English title, so it is the same entry in both languages' readers
            out.append(f"<entry><title>{xml_escape(str(_(e['title'])))}</title><id>tag:ontarioschoolfinder.ca,{e['date']}:{short_hash(e['title'].encode())}-{i18n.CURRENT.lang}</id>"
                       f'<link href="{page}"/><updated>{e["date"]}T12:00:00Z</updated><summary>{xml_escape(str(_(e["text"])))}</summary></entry>')
        out.append("</feed>")
        p = DIST / i18n.CURRENT.url("/whats-new/feed.xml").lstrip("/")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("\n".join(out), encoding="utf-8", newline="\n")

    # files whose rows cite no source id: what they are made from, by licence status (checked against the files' notes)
    DOWNLOAD_EXTRA = {"colleges-universities.csv": ("open", "facts-only"), "first-nation-schools.csv": ("open", "legal-material", "facts-only"),
                      "fsa-census.csv": ("open",),
                      "college-programs.csv": ("open",)}  # Ministry list of approved programs, OGL-Ontario (its "source" column says so)
    DOWNLOAD_LICENCE_LABEL = {"open": "Open licences", "facts-only": "Facts read from public pages and lists", "legal-material": "Ontario law (© King’s Printer for Ontario)",
                              "no-licence-stated": "Published openly, no licence stated", "pending-permission": "Shown pending the publisher’s permission"}

    def download_licences(self, p: Path) -> list[str]:
        """What a download is made from, by licence status: every source id its rows cite (source_id, *_source_ids),
        plus DOWNLOAD_EXTRA for files without ids. A non-commercial source here stops the build (audit I7)."""
        if p.name == "sources.csv":
            return []  # the list of sources itself: titles, URLs and licences, no figures
        statuses = set(self.DOWNLOAD_EXTRA.get(p.name, ()))
        with p.open(encoding="utf-8") as fh:
            r = csv.DictReader(fh)
            cols = [c for c in r.fieldnames or [] if c == "source_id" or c.endswith("_source_ids")]
            for row in r:
                for c in cols:
                    statuses.update(self.sources[i]["licence_status"] for i in (row[c] or "").split() if i in self.sources)
        nc = statuses & {"crown-ontario-nc", "crown-canada-nc", "licensed-agreement"}
        if nc:
            raise SystemExit(f"{p.name} carries non-commercial or licensed figures ({', '.join(sorted(nc))}): keep them out of the open downloads")
        return [self.DOWNLOAD_LICENCE_LABEL.get(s, s) for s in sorted(statuses, key=lambda s: (s != "open", s))]

    # Private schools: a directory only (pipeline/private.py). Never in search, Compare, medians or any figure.
    def load_private(self) -> None:
        self.private, self.private_source = {}, None
        p = HERE / "private-schools.json"
        if p.exists():
            j = json.loads(p.read_text(encoding="utf-8"))
            self.private = {s["number"]: s for s in j["schools"]}
            self.private_source = j["source"]
            # names typed in capitals on the Ministry's list are shown in title case, and place names as the place
            # spells itself (site/display.py); the page says how the list spells a changed name
            for s in self.private.values():
                shown = display.display_name(s["name"])
                if shown != s["name"]:
                    s["name_listed"], s["name"] = s["name"], shown
                s["city"] = display.place(s.get("city"))
        links = HERE / "private-links.json"  # website check (scripts/check-school-links.mjs --private): hide links that no longer work
        if links.exists():
            j = json.loads(links.read_text(encoding="utf-8"))
            for num, status in j.get("schools", {}).items():
                s = self.private.get(num)
                if s and s.get("website") and status in ("dead", "parked", "elsewhere"):
                    s["website"], s["website_hidden"] = None, j.get("checked")
        # AP and IB lists matched to private schools by the pipeline (pipeline/programs.py)
        pp = DATA / "private-programs.json"
        programs = json.loads(pp.read_text(encoding="utf-8")) if pp.exists() else {}
        for num, s in self.private.items():
            s["programs"] = programs.get(num) or {}
        self.private_by_city, self.private_by_fsa = defaultdict(list), defaultdict(list)
        for s in sorted(self.private.values(), key=lambda s: plain(s["name"])):
            if s.get("city"):
                self.private_by_city[cities.slug(s["city"])].append(s)
            if s.get("fsa"):
                self.private_by_fsa[s["fsa"]].append(s)

    PRIVATE_LEVEL = {"elementary": "Elementary", "secondary": "Secondary", "both": "Elementary and secondary"}

    def private_title(self, s: dict) -> str:
        """The page title: the name alone, with the city when another private school has the same name, and the school
        number when that school is in the same city too."""
        same = [x for x in self.private.values() if x is not s and x["name"].lower() == s["name"].lower()]
        if not same or not s.get("city"):
            return _("{name} (private school)", name=s["name"])
        if any(x.get("city") == s["city"] for x in same):
            return _("{name} (private school {number}, {city})", name=s["name"], number=s["number"], city=s["city"])
        return _("{name} (private school, {city})", name=s["name"], city=s["city"])

    def private_rows(self, items: list[dict]) -> list[dict]:
        return [{"number": s["number"], "name": s["name"], "city": s.get("city"), "level": self.PRIVATE_LEVEL[s["level"]],
                 "ossd": s.get("ossd"), "postal_code": s.get("postal_code")} for s in items]

    def private_page(self, s: dict) -> None:
        slug = cities.slug(s.get("city"))
        city = self.cities.get(slug)
        addr = ", ".join(x for x in [s.get("address"), s.get("suite") and _("Suite {n}", n=s["suite"]), s.get("city"), "ON", s.get("postal_code")] if x) if s.get("address") else None
        ld = {"@context": "https://schema.org", "@type": "School", "name": s["name"], "url": f"{SITE_URL}{i18n.CURRENT.url('/private-school/' + s['number'] + '/')}",
              "telephone": s.get("phone")}
        if s.get("address"):
            ld["address"] = {"@type": "PostalAddress", "streetAddress": s["address"], "addressLocality": s.get("city"), "addressRegion": "ON",
                             "postalCode": s.get("postal_code"), "addressCountry": "CA"}
        if s.get("lat") is not None:
            ld["geo"] = {"@type": "GeoCoordinates", "latitude": s["lat"], "longitude": s["lon"]}
        pts = [{"id": s["number"], "n": s["name"], "sys": "other", "x": s["lon"], "y": s["lat"], "in": True, "href": f"/private-school/{s['number']}/"}] if s.get("lat") is not None else []
        where = _(" in {city}", city=s["city"]) if s.get("city") else ""
        self.render(f"private-school/{s['number']}/index.html", "private.html", page_kind="private", map=bool(pts),
                    title=self.private_title(s),
                    description=clip(_("{name}, a private school{where}: address, level and whether it offers Ontario diploma credits. The Ministry publishes no results for private schools.", name=s["name"], where=where), 160),
                    crumbs=[(_("Private schools"), "/private-schools/"), (s["name"], None)], ld=[{k: v for k, v in ld.items() if v}],
                    s=s, addr=addr, level=self.PRIVATE_LEVEL[s["level"]], city=city, has_fsa=s.get("fsa") in self.fsas, src=self.private_source,
                    ap_source=self.sources.get(f"ap-ledger-{family.AP_YEAR}"), ib_source=self.sources.get("ibso-schools"),
                    others=self.private_rows([x for x in self.private_by_city.get(slug, []) if x is not s][:12]) if slug else [],
                    n_others=max(0, len(self.private_by_city.get(slug, [])) - 1) if slug else 0,
                    map_json=json.dumps({"fsa": s["name"], "boundary": None, "schools": pts}, separators=(",", ":")).replace("</", "<\\/"))

    def private_index(self) -> None:
        groups = []
        for slug, items in sorted(self.private_by_city.items(), key=lambda kv: plain(kv[1][0]["city"])):
            groups.append({"slug": slug, "city": (self.cities.get(slug) or {}).get("name") or items[0]["city"], "has_page": slug in self.cities, "rows": self.private_rows(items)})
        nowhere = [s for s in self.private.values() if not s.get("city")]
        self.render("private-schools/index.html", "private-index.html", title=_("Private schools in Ontario"), page_kind="private-index",
                    crumbs=[(_("Private schools"), None)], groups=groups, total=len(self.private), src=self.private_source,
                    nowhere=self.private_rows(sorted(nowhere, key=lambda s: plain(s["name"]))),
                    n_ossd=sum(1 for s in self.private.values() if s.get("ossd") == "offers"),
                    description=_("A directory of Ontario private schools from the Ministry’s list: name, place, level and whether they offer diploma credits. No results are published for private schools, so none are shown."))

    # ------------------------------------------------------------------
    # ------------------------------------------------------------------
    # Colleges and universities: a directory beside the schools (pipeline/postsecondary.py). Never in a school's
    # figures, the schools' search index, Compare or a median. Campuses are listed apart on city and postal-area
    # pages, and each high school names its nearest college and university campus (straight-line distance).
    PS_PIN_KINDS = PIN_KINDS
    PS_KIND = {"main": "Main campus", "campus": "Campus", "partner": "Partner campus",
               "at-other-institution": "At another institution", "online": "Online", "unclear": "Other teaching site",
               "outside-ontario": "Outside Ontario"}
    PS_STATUS = {"ended": "No longer enrolling: the site has closed or its partnership has ended",
                 "closing": "Not taking new students", "paused": "Operations paused",
                 "announced": "The college has announced that this campus is closing"}
    PS_KPI = [("employment", "Graduates employed 6 months after graduating", "Graduates employed six months after graduating, among those in the labour force."),
              ("graduate_satisfaction", "Graduates satisfied with their program", "Graduates satisfied or very satisfied with the usefulness of their education for their goals."),
              ("employer_satisfaction", "Employers satisfied with graduates they hired", "Employers satisfied or very satisfied with the college graduates they hired."),
              ("graduation", "Graduation rate", "Students who finished their program within twice its length.")]

    PS_LEVELS = {"certificate": "Certificates", "diploma": "Diplomas", "bachelor": "Bachelor’s degrees", "master": "Master’s degrees", "doctoral": "Doctorates"}
    PS_GROUPS = [("science", "Science and science technology"), ("engineering", "Engineering and engineering technology"),
                 ("math_cs", "Mathematics, computer and information sciences"), ("business", "Business and administration"),
                 ("arts_humanities", "Arts and humanities"), ("social_behavioural", "Social and behavioural sciences"), ("legal", "Legal professions and studies"),
                 ("health", "Health care"), ("education", "Education and teaching"), ("trades_services", "Trades, services, natural resources and conservation")]
    PS_RANKS = [("full", "Full professors"), ("associate", "Associate professors"), ("assistant", "Assistant professors"),
                ("below_assistant", "Below assistant professor"), ("other", "Other ranks")]
    PS_GENDER = [("women", "Women"), ("men", "Men"), ("another", "Another gender or not reported")]
    PS_TONGUE = [("english", "English"), ("french", "French"), ("other", "Another language")]
    SMA_URL = "https://data.ontario.ca/dataset/college-and-university-strategic-mandate-agreements-historical-data-targets-and-results"

    def ps_study_view(self, inst: dict) -> dict | None:
        """What students study and who they are: the Ministry's detail sheets (universities) and Statistics Canada's
        graduates table (colleges and universities). Shares beside all Ontario colleges or universities."""
        fr = i18n.CURRENT.lang == "fr"
        d, g = inst.get("detail"), inst.get("psis_grads")
        if not d and not g:
            return None
        out = {"detail": d, "grads": g}
        if d:
            fields = [{**x, "label": x["fr"] if fr else x["en"], "path": explorer.field_path(x)} for x in d["fields"]]
            top = [x for x in fields if x["code"] != "89" and x["pct"] is not None and x["pct"] >= 1][:10]
            out["fields_top"] = top
            out["fields_all"] = fields
            out["gender"] = [{"label": _(lab), **d["gender"][k], "ontario": d["gender_ontario"][k]} for k, lab in self.PS_GENDER]
            out["tongue"] = [{"label": _(lab), **d["tongue"][k], "ontario": d["tongue_ontario"][k]} for k, lab in self.PS_TONGUE]
            out["levels"] = [{"label": _(lab), **d["levels"][k], "ontario": d["levels_ontario"][k]} for k, lab in (("Undergraduate", "Undergraduate"), ("Graduate", "Graduate"))]
            if any(x["n"] is None for x in out["levels"]):  # a hidden level isn't in the total, so the other one would read 100%
                out["levels"] = [{**x, "pct": None} for x in out["levels"]]
            elif any(x["note"] for x in out["levels"]):  # the total leaves out a hidden count
                out["levels"] = [{**x, "about": True} for x in out["levels"]]
            # a hidden count is missing from its own share and from the total, so a share can be a little high or low
            out["fields_approximate"] = any(x["note"] for x in fields)
            out["mix_approximate"] = any(x["note"] for x in out["gender"] + out["tongue"])
            out["countries"] = [{"label": c["fr"] if fr else c["en"], "n": c["n"]} for c in d["countries"]]
        if g:
            out["grad_levels"] = [{"label": _(lab), "n": g["levels"][k]} for k, lab in self.PS_LEVELS.items() if g["levels"].get(k)]
            out["grad_groups"] = [{"label": _(lab), "n": g["groups"][k], "pct": round(100 * g["groups"][k] / g["total"], 1) if g["groups"].get(k) and g["total"] else None}
                                  for k, lab in self.PS_GROUPS if g["groups"].get(k)]
        return out

    @staticmethod
    def ps_hidden(note: str | None) -> str | None:
        return {"suppressed": _("fewer than 10"), "unpublished": _("not published")}.get(note)

    def ps_staff_view(self, inst: dict) -> dict | None:
        u = inst.get("ucass")
        if not u:
            return None
        return {**u, "ranks": [{"label": _(lab), "n": u["staff"][k]} for k, lab in self.PS_RANKS if u["staff"].get(k)]}

    def load_postsecondary(self) -> None:
        self.ps, self.ps_near, self.ps_meta = {}, {}, {}
        self.ps_by_city, self.ps_by_fsa = defaultdict(list), defaultdict(list)
        cp = DATA / "college-programs.json"
        self.cprog = load(cp) if cp.exists() else None  # the Ministry's approved college programs (pipeline/college_programs.py)
        ep = DATA / "earnings.json"
        self.earn = load(ep) if ep.exists() else None  # Statistics Canada's earnings of Ontario graduates (pipeline/ps_earnings.py)
        tp = DATA / "tuition.json"
        self.tuition = load(tp) if tp.exists() else None  # Statistics Canada's Ontario tuition averages, degree programs (pipeline/ps_tuition.py)
        ap = DATA / "apprenticeships.json"
        self.apprenticeships = load(ap) if ap.exists() else None  # Statistics Canada RAIS: Ontario apprenticeship registrations and certifications (pipeline/ps_apprenticeship.py)
        sp = DATA / "university-subjects.json"
        self.subjects = load(sp) if sp.exists() else None  # university subjects and program names (pipeline/ps_subjects.py)
        p = DATA / "post-secondary.json"
        if not p.exists():
            return
        j = load(p)
        self.ps = {i["id"]: i for i in j["institutions"]}
        resources = reviewed_resources(load(HERE / "post-secondary" / "student-resources.json"), self.ps)
        self.student_guides = resources["common"]
        self.student_links = {key: resources_for(inst, resources) for key, inst in self.ps.items()}
        self.publishing = load(HERE / "post-secondary" / "publishing.json")["schools"]
        self.degrees = degree_programs.load(HERE / "post-secondary" / "degree-programs", load(HERE / "post-secondary" / "publishing.json"), self.ps)
        self.application_dates = upcoming(load(HERE / "post-secondary" / "application-dates.json"), self.ps)
        self.intakes = reviewed_intakes(load(HERE / "post-secondary" / "intakes.json"), self.ps,
                                        self.cprog["colleges"]) if self.cprog else []
        self.college_status = college_status.load(HERE / "post-secondary" / "college-status", load(HERE / "post-secondary" / "publishing.json"),
                                                  self.ps, self.cprog["colleges"]) if self.cprog else {}  # read from colleges' own sites once a month
        self.ps_near = j["near"]
        self.ps_meta = {k: j.get(k) for k in ("latest_year", "verified", "osap_ontario", "ougs_ontario")}
        for inst in sorted(self.ps.values(), key=lambda i: plain(i["name"])):
            for c in inst["campuses"]:
                if not discoverable(c) or not c["address"]:
                    continue
                row = {"id": inst["id"], "type": inst["type"], "name": inst["name"], "name_fr": inst.get("name_fr"), "href": self.ps_href(inst),
                       "campus": c["name"], "kind": c["kind"], "affiliated": c["affiliated"], "partner": c.get("partner_name"), "address": c["address"], "city": c["city"]}
                if c.get("city"):
                    self.ps_by_city[cities.slug(c["city"])].append(row)
                if c.get("fsa"):
                    self.ps_by_fsa[c["fsa"]].append(row)

    @staticmethod
    def ps_href(inst: dict) -> str:
        return f"/{inst['type']}/{inst['id']}/"

    def ps_name(self, inst: dict) -> str:
        return inst["name_fr"] if i18n.CURRENT.lang == "fr" and inst.get("name_fr") else inst["name"]

    def ps_near_view(self, s: dict) -> dict | None:
        """The nearest college and university campus to a secondary school, for its page."""
        n = self.ps_near.get(s["bsid"])
        if not n:
            return None
        out = {}
        for key, t in (("c", "college"), ("u", "university")):
            if key in n:
                iid, ci, km, *postal = n[key]  # a fourth item: the campus has no pin, measured to its postal area
                inst = self.ps[iid]
                c = next(c for c in inst["campuses"] if c["campus_id"] == ci and discoverable(c))
                out[t] = {"href": self.ps_href(inst), "name": self.ps_name(inst), "campus": c["name"], "main": c["kind"] == "main", "km": km, "city": c["city"],
                          "about": postal[0] if postal else None}
        return out or None

    # F3/F5: the Ministry's approved programs on a college page. Approved is not offered: the page says so and links the college.
    PS_CRED = {"Certificate": "Certificate", "Diploma": "Diploma", "Advanced Diploma": "Advanced Diploma", "Graduate Certificate": "Graduate Certificate",
               "Bachelor's degree (Baccalaureate)": "Bachelor’s degree (Baccalaureate)", "Master's degree": "Master’s degree"}

    # G2/G7: what Ontario graduates earned, and the period every outcome figure describes
    EARN_A = {2: "a career, technical or professional training short credential", 3: "a career, technical or professional training certificate",
              4: "a career, technical or professional training diploma",
              5: "a post career, technical or professional training program certificate", 6: "an undergraduate certificate",
              7: "an undergraduate degree", 8: "a post-baccalaureate non-graduate diploma", 9: "a professional degree",
              10: "a master’s diploma", 11: "a master’s degree", 12: "a doctoral degree"}
    EARN_LABEL = {2: "Career, technical or professional training short credential", 3: "Career, technical or professional training certificate",
                  4: "Career, technical or professional training diploma", 5: "Post career, technical or professional training program certificate",
                  6: "Undergraduate certificate", 7: "Undergraduate degree", 8: "Post-baccalaureate non-graduate diploma", 9: "Professional degree",
                  10: "Master’s diploma", 11: "Master’s degree", 12: "Doctoral degree"}

    def ps_published(self, source_id: str | None) -> str:
        """'February 2024': the month the publisher put the file out (sources.py `published`), in the page's language."""
        return month_year((self.sources.get(source_id or "") or {}).get("published"))

    def ps_earnings_view(self, inst: dict) -> dict | None:
        return ps_earnings_view.profile(self, inst)

    def tuition_view(self) -> dict | None:
        """Ontario's average tuition for degree programs (Statistics Canada), the latest academic year: undergraduate and graduate, Canadian
        and international, and the same four by field of study. Always labelled an Ontario average for degree programs, never an institution's."""
        t = self.tuition
        if not t:
            return None

        by = {x["key"]: x for x in t["levels"]}

        def cell(x):
            return {"value": x["value"], "note": None if x["value"] is not None else _("Statistics Canada does not publish this figure.")}

        rows = [{"label": _(label), "canadian": cell(by[f"can_{k}"]), "international": cell(by[f"intl_{k}"])} for k, label in (("ug", "Undergraduate"), ("grad", "Graduate"))]
        names = {r["name"]: r for r in t["fields"]["can_ug"]}
        intl = {r["name"]: r for r in t["fields"]["intl_ug"]}
        fields = [{"name": _(n), "canadian": cell(names[n]), "international": cell(intl[n])} for n in names if n in intl]  # Statistics Canada's order, never by amount
        y = t["year"]
        return {"year": f"{y[:4]}-{y[-2:]}", "rows": rows, "fields": fields, "preliminary": t["preliminary"], "dollars": t["dollars"],
                "source_id": t["levels"][0]["source_id"], "published_label": self.ps_published(t["levels"][0]["source_id"]),
                "field_sources": [(x["key"], x["field_source_id"]) for x in t["levels"]]}

    def apprenticeship_view(self) -> dict | None:
        """Ontario apprenticeship registrations and certifications in the latest calendar year (Statistics Canada RAIS), in total and by major trade
        group, in Statistics Canada's own order (never by size). Counts of records, not people."""
        a = self.apprenticeships
        if not a:
            return None

        def cell(v, why):
            return {"value": v, "note": None if v is not None else _("Statistics Canada does not publish this figure.")}

        def line(t):
            return {"name": _(t["name"]), "registrations": cell(t["registrations"], t["registrations_why"]), "certifications": cell(t["certifications"], t["certifications_why"])}

        sid = a["source_ids"]
        return {"year": a["year"], "total": line(a["total"]), "trades": [line(t) for t in a["trades"]],
                "reg_source_id": sid["registrations"], "cert_source_id": sid["certifications"],
                "published_label": self.ps_published(sid["registrations"])}

    def earnings_ladder(self) -> dict | None:
        """The After high school guide's credential ladder: Ontario median employment income two and ten years after graduating, by credential."""
        if not self.earn:
            return None
        two, ten = self.earn["tables"]["two"], self.earn["tables"]["ten"]

        def med(t, q):
            c = (t["cells"].get(str(q)) or {}).get("total") or {}
            return c.get("median"), c.get("n")

        rows = []
        for q in sorted(self.EARN_A):
            m2, n2 = med(two, q)
            m10, n10 = med(ten, q)
            if m2 is None and m10 is None:
                continue
            rows.append({"qual": q, "label": _(self.EARN_LABEL[q]), "two": m2, "ten": m10, "n_two": n2, "n_ten": n10})
        return {"rows": rows, "two": {**two, "published_label": self.ps_published(two["id"])}, "ten": {**ten, "published_label": self.ps_published(ten["id"])},
                "dollars": self.earn["dollars"]}

    @staticmethod
    def ps_osap_last(inst: dict) -> str:
        """The OSAP year the default rate counts: students whose last year of OSAP was three years before the file's year (2023 -> 2020-21)."""
        o = inst.get("osap")
        return f"{int(o['year']) - 3}-{str(int(o['year']) - 2)[2:]}" if o else ""

    def ps_programs_date(self) -> str:
        """The month of the Ministry's list ('November 2026') in the page's language."""
        d = datetime.strptime(self.cprog["source"]["year"], "%B %Y")
        return _("{month} {year}", month=_(d.strftime("%B")), year=d.year)

    def ps_programs_view(self, inst: dict) -> dict | None:
        if inst["type"] != "college" or not self.cprog or inst["id"] not in self.cprog["colleges"]:
            return None
        fr = i18n.CURRENT.lang == "fr"
        rows = [p for p in self.cprog["colleges"][inst["id"]] if not p["non_credit"]]  # non-credit basic skills are never listed
        groups = []
        for cred in self.cprog["source"]["credential_order"]:
            ps = sorted((p for p in rows if p["credential"] == cred), key=lambda p: (plain(p["aps_title"]), p["aps"]))
            if not ps:
                continue
            fr_label = Counter(p["credential_fr"] for p in ps if p["credential_fr"]).most_common(1)
            groups.append({"key": cred, "slug": re.sub(r"[^a-z]+", "-", cred.lower()).strip("-"), "label": fr_label[0][0] if fr and fr_label else _(self.PS_CRED[cred]), "n": len(ps),
                           "programs": [{"approval_id": p["approval_id"], "title": display.program_title(p["aps_title"]), "field": (p["cip_title_fr"] if fr and p["cip_title_fr"] else p["cip_title"])} for p in ps]})
        fam = Counter(p["cip"][:2] for p in rows)
        titles = self.cprog["cip_titles"]
        # A to Z by the family's title, never by size: this is a mix of approved programs, not a league table
        fields = sorted(({"code": k, "label": titles[k]["fr" if fr else "en"], "n": n, "pct": round(100 * n / len(rows), 1)} for k, n in fam.items()),
                        key=lambda f: plain(f["label"]))
        return {"groups": groups, "fields": fields, "total": len(rows), "date": self.ps_programs_date(), "source_id": self.cprog["source"]["id"],
                "titles_source_id": self.cprog["source"]["cip_titles_source"]}

    def ps_degrees_index(self) -> dict:
        """The university program search's list: only the schools publishing.json sets to "list", A to Z by name."""
        unis = [(uid, d) for uid, d in self.degrees.items() if d["programs"]]
        rows = [(degree_programs.fold(p["name"]), i, p) for i, (_uid, d) in enumerate(unis) for p in d["programs"]]
        rows.sort(key=lambda r: (r[0], plain(self.ps[unis[r[1]][0]]["name"]), plain(r[2].get("credential") or "")))
        return {"unis": [{"id": uid, "n": self.ps[uid]["name"], "nf": self.ps[uid].get("name_fr"), **({"a": names} if (names := also(self.ps[uid])) else {}), "l": d["list_url"], "d": d["checked_on"],
                          "c": sorted({c["city"] for c in self.ps[uid]["campuses"] if c.get("city") and discoverable(c)})} for uid, d in unis],
                "rows": [[i, p["name"], p.get("credential"), p.get("url"), p["lang"], p["areas"], p["key"], *([p["name_fr"]] if p.get("name_fr") else [])] for _key, i, p in rows]}

    def ps_home(self) -> list[tuple]:
        """The first crumb of every college and university page: the one postsecondary home (it exists when the program list does)."""
        return [(_("Postsecondary"), "/postsecondary/")] if self.cprog else []

    def ps_credentials(self) -> list[list[str]]:
        """[English, French] for each credential on the Ministry's list, in its order."""
        creds = []
        for cred in self.cprog["source"]["credential_order"]:
            fr_label = Counter(p["credential_fr"] for ps in self.cprog["colleges"].values() for p in ps if p["credential"] == cred and p["credential_fr"]).most_common(1)
            creds.append([self.PS_CRED[cred], fr_label[0][0] if fr_label else self.PS_CRED[cred]])
        return creds

    def ps_programs_index(self) -> dict | None:
        """A slim index for the program search page: colleges (with their campus pins), the CIP fields and one row per approved program."""
        if not self.cprog:
            return None
        colleges, ci = [], {}
        for iid in sorted(self.cprog["colleges"], key=lambda i: plain(self.ps[i]["name"])):
            inst = self.ps[iid]
            pins = [[round(c["lon"], 4), round(c["lat"], 4)] for c in inst["campuses"] if mapped(c)]
            cities = sorted({c["city"] for c in inst["campuses"] if discoverable(c) and c.get("city")}, key=plain)
            ci[iid] = len(colleges)
            colleges.append({"id": iid, "n": inst["name"], **({"sd": self.college_status[iid]["read"]} if iid in self.college_status else {}), **({"nf": inst["name_fr"]} if inst.get("name_fr") else {}), "p": pins, "c": cities})
        order, creds = self.cprog["source"]["credential_order"], self.ps_credentials()
        cips, cip_i, rows = [], {}, []
        for iid, ps in self.cprog["colleges"].items():
            for p in ps:
                if p["non_credit"]:
                    continue
                if p["cip"] not in cip_i:
                    cip_i[p["cip"]] = len(cips)
                    cips.append([p["cip_title"], p["cip_title_fr"] or p["cip_title"], p["cip"]])
                rows.append([ci[iid], order.index(p["credential"]), display.program_title(p["aps_title"]), cip_i[p["cip"]], p["approval_id"], p["aps"], p["mtcu"], *([s] if (s := ps_status.short(self, iid, p["approval_id"])) else [])])
        # A to Z by the program's own name: the list's "(P-T)" or "(T-P)" for part-time is a label, not where the title starts
        rows.sort(key=lambda r: (plain(re.sub(r"^\((?:P-T|T-P)\)\s*", "", r[2])), r[0], r[1]))
        return {"date": self.cprog["source"]["year"], "colleges": colleges, "creds": creds, "cips": cips, "rows": rows}

    def ps_programs_page(self) -> None:
        idx = self.ps_programs_index()
        if not idx:
            return
        self.render("colleges-universities/programs/index.html", "postsecondary-programs.html", page_kind="post-secondary-programs",
                    title=_("Search the programs Ontario’s public colleges are approved to offer"),
                    crumbs=[(_("Postsecondary"), "/postsecondary/"), (_("Program search"), None)],
                    status_colleges=[self.ps_name(self.ps[k]) for k in sorted(self.college_status)], fields=explorer.fields(self.cprog), n_programs=len(idx["rows"]), n_colleges=len(idx["colleges"]), date=self.ps_programs_date(),
                    colleges=[{"id": c["id"], "name": (c.get("nf") or c["n"]) if i18n.CURRENT.lang == "fr" else c["n"]} for c in idx["colleges"]],
                    creds=[{"i": i, "label": c[1] if i18n.CURRENT.lang == "fr" else c[0]} for i, c in enumerate(idx["creds"])],
                    description=_("Type a program or a field to see which of Ontario’s 24 public colleges the Ministry has approved to offer it. Check each college’s own site for current intakes."))

    def ps_rows(self, rows: list[dict]) -> list[dict]:
        out = []
        for r in rows:
            name = r["name_fr"] if i18n.CURRENT.lang == "fr" and r.get("name_fr") else r["name"]
            kind = _(self.PS_KIND[r["kind"]])
            # the campus and its kind, said once: not "Main Campus · Main campus" or "Brock University · Main campus"
            campus = r.get("campus") if plain(r.get("campus") or "") not in (plain(kind), plain(name), plain(r["name"])) else None
            out.append({**r, "name": name, "kind_label": kind, "sub": " · ".join(x for x in (campus, kind) if x)})
        return out

    def ps_trend_view(self, inst: dict, name: str) -> dict | None:
        """G6: a college with partner campuses gets its students each year stacked as own and partner campuses, with a domestic and an
        international view of the whole college (the Ministry's file gives no campus split by origin). Other pages keep the plain chart."""
        sp = inst.get("split")
        if not sp:
            return None
        labels = {"own": _("Own campuses"), "partner": _("Partner campuses"), "other": _("Other sites"), "total_only": _("total only: no campus detail for this year")}
        all_pts = [{"year": y["year"], "total": y["total"]["n"], "split": y["split"], "own": y["own"], "partner": y["partner"], "other": y["other"],
                    "code": self.ps_hidden(y["total"]["note"])} for y in sp["years"]]
        panels = [{"key": "all", "label": _("All students"), "svg": charts.wide_stacked_bar_chart(all_pts, title=_("Students at {name} each year, own and partner campuses", name=name), labels=labels)}]
        for key, label in (("domestic", _("Domestic students")), ("international", _("International students"))):
            rows = [{"year": r["year"], "value": r[key]} for r in inst["trend"]]
            pts = [{"year": r["year"], "value": r["value"]["n"], "code": self.ps_hidden(r["value"]["note"])} for r in rows]
            panels.append({"key": key, "label": label, "rows": rows, "svg": charts.wide_bar_chart(pts, title=_("{kind} at {name} each year", kind=label, name=name))})
        share = sp["share"]
        return {"panels": panels, "years": sp["years"], "any_other": sp["any_other"], "all_split": sp["all_split"],
                "sentence": share if share and share["over"] else None}

    def ps_page(self, inst: dict) -> None:
        t, name = inst["type"], self.ps_name(inst)
        href = self.ps_href(inst)
        main = next((c for c in inst["campuses"] if c["kind"] == "main" and discoverable(c)), {})
        # enrolment by year: a bar per year, a suppressed year drawn as an empty outline (never a zero)
        pts = [{"year": r["year"], "value": r["total"]["n"], "code": self.ps_hidden(r["total"]["note"])} for r in inst["trend"]]
        enrol_svg = charts.wide_bar_chart(pts, title=_("Students at {name} each year", name=name))
        trend_view = self.ps_trend_view(inst, name)
        kpis = []
        for key, label, explain in self.PS_KPI if inst["kpi"] else []:
            m = inst["kpi"][key]
            rows = [{"year": r["year"], "value": r["value"], "ontario": r["ontario"], "code": _("not published") if r["why"] == "suppressed" else None} for r in m["series"]]
            low = min([v for r in rows for v in (r["value"], r["ontario"]) if v is not None] or [0])
            kpis.append({"key": key, "label": _(label), "explain": _(explain), "m": m, "rows": rows,
                         "svg": charts.card_line_chart(rows, [r["year"] for r in rows], title=_("{measure} at {name} and all Ontario colleges, by year", measure=_(label), name=name),
                                                       main_key="value", main_label=name, board_key="_none", prov_key="ontario", gap=False, ymax=100)})
        ougs = []
        if inst["ougs"]:
            for key, label in (("six_months", _("Graduates employed 6 months after graduating")), ("two_years", _("Graduates employed 2 years after graduating"))):
                m = inst["ougs"][key]
                rows = [{"year": str(r["year"]), "value": r["value"], "ontario": r["ontario"], "code": _("not published") if r["why"] == "suppressed" else None} for r in m["series"]]
                ougs.append({"key": key, "label": label, "m": m, "rows": rows,
                             "svg": charts.card_line_chart(rows, [r["year"] for r in rows], title=_("{measure}: {name} and all Ontario universities, by graduating year", measure=label, name=name),
                                                           main_key="value", main_label=name, board_key="_none", prov_key="ontario", gap=False, ymax=100)})
        campuses = []
        pins = []
        for ci, c in enumerate(inst["campuses"]):
            campuses.append({**c, "kind_label": _(self.PS_KIND[c["kind"]]), "status_label": _(self.PS_STATUS[c["status"]]) if c["status"] != "open" else None,
                             "note_host": urlparse((c.get("note_source") or {}).get("url") or "").netloc.removeprefix("www."),
                             "city_slug": cities.slug(c["city"]) if c.get("city") and cities.slug(c["city"]) in self.cities else None,
                             "has_fsa": c.get("fsa") in self.fsas, "src_host": urlparse((c.get("source") or {}).get("url") or "").netloc.removeprefix("www.")})
            if mapped(c):
                pins.append({"id": c["campus_id"], "n": c["name"], "sys": "other", "x": c["lon"], "y": c["lat"], "in": True, "main": c["kind"] == "main",
                             "ps": t[0], "c": _(self.PS_KIND[c["kind"]])})
        listed = [c for c in campuses if c["kind"] in self.PS_PIN_KINDS]
        # a campus that teaches in another language than its institution is named in the page header (York: Glendon)
        other_language = [c for c in campuses if c["status"] == "open" and c.get("language_source") and c.get("language") not in (None, inst.get("language"))]
        other_sites = [c for c in campuses if c["kind"] not in self.PS_PIN_KINDS]
        alt = [a for a in (inst.get("aliases") or []) if a != name]
        ld = {"@context": "https://schema.org", "@type": "CollegeOrUniversity", "name": name, "legalName": inst.get("legal_name"),
              "alternateName": alt or None, "url": f"{SITE_URL}{i18n.CURRENT.url(href)}", "sameAs": [inst["website"]]}
        # every open campus with a confirmed address, as a place of the institution (the main campus is also "address")
        places = [{"@type": "Place", "name": c["name"], "address": {"@type": "PostalAddress", "streetAddress": c["address"], "addressLocality": c.get("city"),
                                                                    "addressRegion": "ON", "postalCode": c.get("postal_code"), "addressCountry": "CA"},
                   **({"geo": {"@type": "GeoCoordinates", "latitude": c["lat"], "longitude": c["lon"]}} if c.get("pin") else {})}
                  for c in inst["campuses"] if c.get("address") and discoverable(c)]
        if len(places) > 1:
            ld["location"] = [{k: ({kk: vv for kk, vv in v.items() if vv} if isinstance(v, dict) else v) for k, v in p.items()} for p in places]
        if inst.get("language") in ("English", "French"):
            ld["knowsLanguage"] = "en" if inst["language"] == "English" else "fr"
        elif inst.get("language") == "bilingual":
            ld["knowsLanguage"] = ["en", "fr"]
        if main.get("address"):
            ld["address"] = {"@type": "PostalAddress", "streetAddress": main["address"], "addressLocality": main.get("city"), "addressRegion": "ON",
                             "postalCode": main.get("postal_code"), "addressCountry": "CA"}
        if main.get("pin"):
            ld["geo"] = {"@type": "GeoCoordinates", "latitude": main["lat"], "longitude": main["lon"]}
        kind_name = _("Public college") if t == "college" else _("Public university")
        where = main.get("city") or ""
        study, staff, earn, tuition, programs = (self.ps_study_view(inst), self.ps_staff_view(inst), self.ps_earnings_view(inst), self.tuition_view(),
                                                 self.ps_programs_view(inst))
        degrees = self.degrees.get(inst["id"])
        profile, partners = ps_profile.view(self, inst), ps_profile.partnerships(self, inst)
        survey = self.ps_meta["ougs_ontario"] if t == "university" else None
        menu = ps_profile.menu(college=t == "college", programs=programs or degrees, partners=partners, former=any(c["status"] != "open" for c in campuses), tuition=tuition,
                               kpis=kpis, ougs=ougs, survey=survey, kpi_page=inst.get("kpi_page"), earn=earn, study=study, profile=profile, staff=staff)
        self.render(f"{t}/{inst['id']}/index.html", "postsecondary.html", page_kind="post-secondary", map=bool(pins),
                    title=_("{name} ({kind})", name=name, kind=kind_name.lower() if i18n.CURRENT.lang == "en" else kind_name),
                    description=clip(_("{name}, a public {type} in Ontario: its campuses, students and what they study, graduate outcomes and OSAP loan repayment, each from Ontario’s and Statistics Canada’s published data.",
                                       name=name, type=_("college") if t == "college" else _("university")), 160),
                    crumbs=[*self.ps_home(), (_("Colleges and universities"), "/colleges-universities/"), (name, None)], ld=[{k: v for k, v in ld.items() if v}],
                    card={"file": f"ps-{inst['id']}", "t": name, "s": where, "m": kind_name, "sys": "other"},
                    inst=inst, name=name, kind_name=kind_name, main=main, latest=inst["latest"], enrol_svg=enrol_svg, trend_view=trend_view, kpis=kpis, ougs=ougs,
                    study=study, staff=staff, earn=earn, tuition=tuition, degrees=degrees, college_status=ps_status.college(self, inst["id"]), page_menu=menu, profile=profile, partners=partners, ougs_ontario=survey, page_sources=ps_profile.page_sources(self, inst, partners),
                    survey_published=self.ps_published((survey or {}).get("source_id")),
                    subjects_year=(self.subjects or {}).get("year"), subjects_source=(self.subjects or {}).get("source_id"), fees=inst.get("fees"),
                    kpi_published=self.ps_published(((inst.get("kpi") or {}).get("employment") or {}).get("source_id")),
                    ougs_published=self.ps_published((inst.get("ougs") or {}).get("source_id")),
                    kpi_page=inst.get("kpi_page"), osap_last=self.ps_osap_last(inst), osap_saved=month_year((self.sources.get(((inst.get("osap") or {}).get("source_id")) or "") or {}).get("saved")), sma_url=self.SMA_URL, dli_url=self.student_guides["dli-" + i18n.CURRENT.lang]["url"],
                    links=self.student_links[inst["id"]],
                    osap_programs=[{**p, "label": _(p["program"]) if inst["type"] == "university" else p["program"]} for p in ((inst.get("osap") or {}).get("programs") or [])],
                    aliases=[a for a in (inst.get("aliases") or []) if a not in (name, inst.get("legal_name"))],
                    campuses=listed, other_sites=other_sites, other_language=other_language, ps_meta=self.ps_meta, src=self.sources,
                    unpinned=[c for c in listed if c["status"] == "open" and not c["pin"]], programs=programs,
                    map_json=json.dumps({"fsa": name, "boundary": None, "schools": pins, "maxZoom": 13}, separators=(",", ":")).replace("</", "<\\/"))

    def ps_index(self) -> None:
        groups, facts = [], ps_facts.cards(self)
        for t, label in (("college", _("Colleges")), ("university", _("Universities"))):
            items = sorted((i for i in self.ps.values() if i["type"] == t), key=lambda i: plain(self.ps_name(i)))
            # pins: every open campus with a pin (the place its address was found), for the "Near me" sort; tags: the sourced language field only
            groups.append({"type": t, "label": label, "sources": ps_facts.card_sources(self, t),
                           "rows": [{"href": self.ps_href(i), "name": self.ps_name(i), "facts": facts[i["id"]],
                                                                 "words": " ".join(dict.fromkeys(x for x in (i["name"], i.get("name_fr"), i.get("legal_name"), *also(i)) if x)),
                                                                 "tags": f"{t} {'french' if i.get('language') in ('French', 'bilingual') else ''}".strip(),
                                                                 "pins": " ".join(f"{c['lon']:.4f},{c['lat']:.4f}" for c in i["campuses"]
                                                                                  if mapped(c))} for i in items]})
        # Indigenous Institutes: no profile page here, so a row goes to the institute's own site, or to its entry on their list page
        institutes = [{"name": r["name"], "url": r["url"], "href": f"{ps_paths.INSTITUTES}#{r['id']}"} for r in ps_paths.institute_list()] if self.cprog else []
        by_city = defaultdict(list)
        for slug, rows in self.ps_by_city.items():
            for r in rows:
                by_city[slug].append(r)
        places = []
        for slug, rows in sorted(by_city.items(), key=lambda kv: plain(kv[1][0]["city"])):
            seen, uniq = set(), []
            for r in sorted(rows, key=lambda r: (r["type"], plain(r["name"]))):
                if r["id"] not in seen:
                    seen.add(r["id"])
                    uniq.append(r)
            places.append({"slug": slug, "city": (self.cities.get(slug) or {}).get("name") or rows[0]["city"], "has_page": slug in self.cities, "rows": self.ps_rows(uniq)})
        self.render("colleges-universities/index.html", "postsecondary-index.html", title=_("Colleges and universities in Ontario"), page_kind="post-secondary-index",
                    crumbs=[*self.ps_home(), (_("Colleges and universities"), None)], groups=groups, institutes=institutes, institutes_path=ps_paths.INSTITUTES, places=places, ps_meta=self.ps_meta, has_programs=bool(self.cprog),
                    n_campuses=sum(1 for i in self.ps.values() for c in i["campuses"] if discoverable(c)),
                    n_pins=sum(1 for i in self.ps.values() for c in i["campuses"] if mapped(c)),
                    n_college=sum(1 for i in self.ps.values() if i["type"] == "college"), n_univ=sum(1 for i in self.ps.values() if i["type"] == "university"),
                    description=_("Ontario’s publicly assisted colleges and universities, A to Z and by city: campuses, students each year and graduate outcomes from Ontario’s published data. Listed apart from schools, never ranked."))

    def ps_search_index(self) -> list[dict]:
        """A small list for the search box: institutions and their campus places (never mixed into the schools' index)."""
        out = []
        for i in sorted(self.ps.values(), key=lambda i: plain(i["name"])):
            places = sorted({c["city"] for c in i["campuses"] if c.get("city") and discoverable(c)})
            out.append({"id": i["id"], "t": i["type"][0], "n": i["name"], "nf": i.get("name_fr") or None, "a": " · ".join(x for x in [i.get("legal_name"), *also(i)] if x) or None, "p": places,
                        "u": ps_subjects_pages.campus_names(i) if i["type"] == "university" else None, "sc": ps_subjects_pages.campus_short_names(i)})
        for r in out:
            for k in ("nf", "a", "u", "sc"):
                if not r[k]:
                    del r[k]
        return out

    TR_LABELS = [("university", "University"), ("college", "College"), ("apprenticeship", "Apprenticeship"),
                 ("other", "Other (an OSAP record)"), ("total", "Any postsecondary"), ("none", "Didn’t enter within 7 years")]

    def transitions_view(self) -> dict | None:
        """The "After high school" guide's figures: the latest Grade 9 cohort for Ontario and its five regions, and a
        line for every cohort. Never shown for a school or board."""
        t = self.transitions
        if not t:
            return None
        latest = t["cohorts"][-1]
        m = latest["measures"]
        start = int(latest["cohort"][:4])
        rows = [{"year": c["cohort"], "total": c["measures"]["total"]["pct"], "university": c["measures"]["university"]["pct"],
                 "college": c["measures"]["college"]["pct"]} for c in t["cohorts"]]
        src = self.sources.get(t["source_ids"][0]) or {}
        return {
            "latest": {"cohort": latest["cohort"], "end": f"{start + 6}-{str(start + 7)[2:]}", "measures": m,
                       "cohort_n": (m["total"]["n"] or 0) + (m["none"]["n"] or 0) if m["total"]["n"] is not None and m["none"]["n"] is not None else None},
            "first": t["cohorts"][0]["cohort"],
            "labels": [(k, _(label)) for k, label in self.TR_LABELS],
            # the regions table: the total first, so it shows without scrolling on a phone
            "region_cols": [("total", _("Any postsecondary")), ("university", _("University")), ("college", _("College")),
                            ("apprenticeship", _("Apprenticeship")), ("other", _("Other"))],
            "regions": [{"label": _(r["region"]), "measures": r["measures"]} for r in t["regions"]],
            "chart": charts.wide_line_chart(rows, [r["year"] for r in rows], title=_("Students entering postsecondary education within 7 years of starting Grade 9, by the year they started"),
                                            main_key="total", board_key="university", prov_key="college", main_label=_("Any postsecondary"), gap=False),
            "rows": rows,
            "source": {"landing": (self.meta["datasets"].get("transitions") or {}).get("landing"), "retrieved": src.get("retrieved"),
                       "ids": t["source_ids"]},
        }

    def guides(self) -> None:
        """Plain-language guides. Each rests on sources this site already reads (EQAO's own pages, the boards' own pages)."""
        fi = []
        missing = []
        by_number = {b["number"]: b for b in self.boards.values()}  # self.boards is keyed by file name (lower case)
        for num, b in sorted(self.info.boards.items(), key=lambda kv: plain(kv[1]["name"])):
            board = by_number.get(num)
            if not board or board.get("language") != "English":
                continue
            recs = [self.info.localize(r) for r in b["records"] if r.get("program") == "french-immersion" and "elementary" in r.get("applies", ["elementary", "secondary"])]
            grades = family.entry_grades(recs)
            if not grades:
                missing.append({"number": num, "name": board["name"]})
                continue
            first = next((r for r in recs if (r.get("facts") or {}).get("entry_grades")), recs[0])
            fi.append({"number": num, "name": board["name"], "grades": family.grade_words(grades),
                       "codes": grades, "start": family.GRADE_ORDER.index(grades[0]), "url": first.get("url"), "title": first.get("title"),
                       "verified": first.get("verified") or b.get("checked")})
        published_grades = {code for row in fi for code in row["codes"]}
        fi_filters = [(code, family.grade_words([code])) for code in family.GRADE_ORDER if code in published_grades]
        fi_multiple = sum(len(row["codes"]) > 1 for row in fi)
        collected = set(self.info.boards)
        not_collected = [{"number": b["number"], "name": b["name"]} for b in sorted(self.boards.values(), key=lambda b: plain(b["name"]))
                         if b["number"] not in collected and b.get("language") == "English" and len(b["schools"]) > 3]
        # AP and IB: every school a provincial list (AP Course Ledger, IB Schools of Ontario) or its board's own list
        # names, by board; private schools apart. Offering a program, never results.
        apib = []
        for s in self.schools.values():
            pr, bl = s.get("programs") or {}, self.info.board_listed(s)
            ap, ib = pr.get("ap"), pr.get("ib")
            if not (ap or ib or "ap" in bl or "ib" in bl):
                continue
            apib.append({"bsid": s["bsid"], "name": s["name"], "city": s.get("city"), "board_number": s["board_number"], "board_name": s["board_name"],
                         "system": s["system"], "level": s["level"], "ap": len(ap["courses"]) if ap else 0, "ap_board": "ap" in bl,
                         "capstone": bool(ap and ap.get("capstone")), "ib": ib["programmes"] if ib else [], "ib_board": "ib" in bl})
        apib.sort(key=lambda r: (plain(r["board_name"]), plain(r["name"])))
        apib_private = []
        for s in sorted(self.private.values(), key=lambda s: plain(s["name"])):
            ap, ib = s["programs"].get("ap"), s["programs"].get("ib")
            if ap or ib:
                apib_private.append({"number": s["number"], "name": s["name"], "city": s.get("city"), "ap": len(ap["courses"]) if ap else 0,
                                     "capstone": bool(ap and ap.get("capstone")), "ib": ib["programmes"] if ib else []})
        systems = [k for k in self.meta["systems"] if any(r["system"] == k for r in apib)]
        apib_counts = [{"label": self.meta["systems"][k], "ap": sum(1 for r in apib if r["system"] == k and (r["ap"] or r["ap_board"])),
                        "ib": sum(1 for r in apib if r["system"] == k and (r["ib"] or r["ib_board"]))} for k in systems]
        apib_lists = sorted(({"number": num, "name": by_number[num]["name"], "program": lst["program"], "title": lst["title"], "url": lst["url"],
                              "verified": lst["verified"], "n": len(lst["schools"])}
                             for num, lists in self.info.lists.items() if num in by_number for lst in lists if lst["program"] in ("ap", "ib")),
                            key=lambda r: (plain(r["name"]), r["program"]))
        # the headline figures above the guide's table: publicly funded schools by program, private schools, boards with a list
        apib_totals = {"ap": sum(1 for r in apib if r["ap"] or r["ap_board"]), "ib": sum(1 for r in apib if r["ib"] or r["ib_board"]),
                       "private": len(apib_private), "boards": len({r["number"] for r in apib_lists})}
        apib_board_lists = {}  # one card per board, its AP and IB lists inside, in the same A to Z order
        for r in apib_lists:
            apib_board_lists.setdefault(r["number"], {"number": r["number"], "name": r["name"], "lists": []})["lists"].append(r)
        pages = [
            ("reading-eqao-results", "guide-eqao.html", _("How to read EQAO results"), _("What the Grade 3, 6, 9 and 10 assessments measure, what “provincial standard” means, why small schools swing, and why 2021-22 started a new trend line.")),
            ("comparing-schools-without-rankings", "guide-rankings.html", _("Comparing schools without rankings"), _("Why this site doesn’t rank schools, what EQAO says about rankings, and four fairer ways to compare.")),
            ("french-immersion-by-board", "guide-fi.html", _("French Immersion entry grades by school board"), _("The grade French Immersion starts in at each Ontario English-language board, with a link to the board’s own page and the date it was read.")),
            ("ap-ib-schools", "guide-ap-ib.html", _("Advanced Placement and IB schools"), _("Which Ontario schools have College Board-authorized Advanced Placement courses or an International Baccalaureate programme, by school board, with private schools listed apart.")),
        ]
        tr = self.transitions_view()
        if tr and self.ps:
            pages.append(("after-high-school", "guide-after-high-school.html", _("After high school"),
                          _("College, university, an apprenticeship or work: the paths after an Ontario high school, how many students take each, and what to ask a high school about the programs that lead there.")))
        # kindergarten registration, only from boards' own pages (site/board-dates.json); hospital and one-school
        # authorities have no kindergarten to register for
        kg_boards = [{"number": b["number"], "name": b["name"], "language": b.get("language"), "website": b.get("website")} for b in sorted(self.boards.values(), key=lambda b: plain(b["name"]))
                     if any(self.schools[x]["level"] == "elementary" for x in b["schools"] if x in self.schools) and len(b["schools"]) > 1]
        kg, kg_none = self.info.dates.kindergarten_rows(kg_boards)
        pages.insert(3, ("kindergarten-registration-by-board", "guide-kindergarten.html", _("Kindergarten registration by school board"),
                         _("When each Ontario school board opens kindergarten registration for September {year}, from the board’s own page, with the date it was read.", year=self.info.dates.next_year[:4])))
        # who can enrol (site/board-admission.json) and asking for another school (the "transfer" records in site/board-info/)
        by_name = [{"number": b["number"], "name": b["name"], "system": b.get("system"), "website": b.get("website")} for b in sorted(self.boards.values(), key=lambda b: plain(b["name"])) if len(b["schools"]) > 1]
        adm, adm_none = self.admission.rows(by_name)
        pages.insert(4, ("who-can-enrol", "guide-admission.html", _("Catholic and French-language schools: who can enrol"),
                         _("Whether a child has to be Catholic, or a parent French-speaking, at each Ontario board, in the board’s own terms and with its page.")))
        moves = [{**b, "records": self.info.for_board(b["number"]).get("topics", {}).get("transfer", [])} for b in by_name if b["system"] in SYSTEM_ORDER[:4]]
        pages.insert(5, ("schools-outside-your-area", "guide-transfer.html", _("Going to a school outside your area"),
                         _("How to ask for a school other than the one your address gives you, board by board: who decides, the deadlines the board gives, and its page.")))
        # what no list of schools can answer (site/common-questions.json)
        pages.append(("common-questions", "guide-common.html", _("Common school questions"),
                      _("Homeschooling, free tutoring, summer and night school, finishing high school as an adult, meals, uniforms and vaccines: short answers for Ontario families, with the official page for each.")))
        listing = [{"slug": slug, "title": title, "desc": desc} for slug, _tpl, title, desc in pages]
        self.guide_slugs = [slug for slug, *_rest in pages]  # the sitemap lists the guides that were built
        self.guide_slugs += shsm.render(self, listing)  # adds its card to the list
        self.render("guides/index.html", "guides.html", title=_("Guides for families"), page_kind="guides", crumbs=[(_("Guides"), None)], guides=listing,
                    description=_("Short, plain-language guides to Ontario school data: reading EQAO results, comparing schools fairly, French Immersion entry grades by board, AP and IB schools, and what comes after high school."))
        for slug, tpl, title, desc in pages:
            self.render(f"guides/{slug}/index.html", tpl, title=title, page_kind="guide", description=desc, crumbs=[(_("Guides"), "/guides/"), (title, None)],
                        guides=[g for g in listing if g["slug"] != slug], fi=fi, fi_missing=missing, fi_not_collected=not_collected,
                        fi_filters=fi_filters, fi_multiple=fi_multiple, kg=sorted(kg, key=lambda r: (r["sort"], plain(r["name"]))), kg_none=kg_none, kg_year=self.info.dates.next_year, kg_this=self.info.dates.year[:4], kg_next=self.info.dates.next_year[:4], kg_read=self.info.dates.read,
                        cq=self.common, adm=adm, adm_none=adm_none, adm_read=self.admission.read, adm_catholic=[b for b in adm if b["system"] == "english-catholic"],
                        moves=[b for b in moves if any(r["kind"] != "not_found" for r in b["records"])], moves_unknown=[b for b in moves if b["records"] and all(r["kind"] == "not_found" for r in b["records"])], moves_unread=[b for b in moves if not b["records"]],
                        apib=apib, apib_private=apib_private, apib_counts=apib_counts, apib_lists=apib_lists, apib_totals=apib_totals, apib_board_lists=list(apib_board_lists.values()),
                        ap_source=self.sources.get(f"ap-ledger-{family.AP_YEAR}"), ib_source=self.sources.get("ibso-schools"),
                        eras=self.meta["eqao_eras"], latest=self.meta["latest_eqao_year"], n_peers=len(self.peers),
                        tr=tr, ladder=self.earnings_ladder(), tuition=self.tuition_view(), appr=self.apprenticeship_view(), n_college=sum(1 for i in self.ps.values() if i["type"] == "college"), n_univ=sum(1 for i in self.ps.values() if i["type"] == "university"),
                        ld=[{"@context": "https://schema.org", "@type": "Article", "headline": str(title), "description": str(desc), "inLanguage": "fr-CA" if i18n.CURRENT.lang == "fr" else "en-CA",
                             "dateModified": (self.meta.get("data_updated") or "")[:10], "author": {"@type": "Organization", "name": "Ontario School Finder", "url": SITE_URL},
                             "mainEntityOfPage": SITE_URL + i18n.CURRENT.url(f"/guides/{slug}/")}])

    # ------------------------------------------------------------------
    def city_page(self, c: dict) -> None:
        """Every school whose address is in this city or town, grouped the way families choose: by system and level."""
        own = [self.schools[i] for i in c["ids"]]
        rows = [(s, True) for s in own]
        if len(own) < cities.SMALL:
            # a small place: also the closest schools outside it, so the page answers "what else is near"
            near = {}
            for s in own:
                for n in s.get("nearby") or []:
                    if n["bsid"] in self.schools and n["bsid"] not in c["ids"] and n["km"] < near.get(n["bsid"], 1e9):
                        near[n["bsid"]] = n["km"]
            rows += [(self.schools[i], False) for i, km in sorted(near.items(), key=lambda kv: kv[1])[:8]]
        groups = defaultdict(list)
        progs = defaultdict(list)
        for s, inside in rows:
            badges = family.program_badges(s, self.info.board_listed(s))
            e = {"bsid": s["bsid"], "name": s["name"], "board_name": s["board_name"] or _("First Nation school"), "grades": s["grades"], "inside": inside, "badges": badges,
                 "place": None if inside else self.cities.get(cities.slug(s["city"]), {}).get("name", s["city"])}
            groups[(s["system"], s["level"])].append(e)
            if inside:
                for b in badges:
                    if b["key"] in ("french-immersion", "extended-french", "shsm", "ap", "ib"):
                        progs[b["key"]].append(e)
        glist = []
        for system in SYSTEM_ORDER:
            for level in LEVELS:
                items = sorted(groups.get((system, level), []), key=lambda x: (not x["inside"], x["name"]))
                if items:
                    glist.append({"system": system, "system_label": self.meta["systems"][system], "level": level, "entries": items,
                                  "count": sum(1 for x in items if x["inside"])})
        prog_titles = {"french-immersion": _("French Immersion"), "extended-french": _("Extended French"), "shsm": _("Specialist High Skills Major (SHSM)"),
                       "ap": _("Advanced Placement (AP)"), "ib": _("International Baccalaureate (IB)")}
        plist = [{"key": k, "title": prog_titles[k], "entries": sorted(progs[k], key=lambda x: x["name"])} for k in prog_titles if progs.get(k)]
        boards = Counter((s["board_number"], s["board_name"]) for s in own if s["board_number"])
        blist = [{"number": num, "name": name, "count": k} for (num, name), k in sorted(boards.items(), key=lambda kv: (-kv[1], kv[0][1]))]
        # the summary keeps the publicly funded schools and the First Nation schools (a system of their own) apart
        prov = [s for s in own if s["system"] != FIRST_NATION]
        n_fn = len(own) - len(prov)
        n_el = sum(1 for s in prov if s["level"] == "elementary")
        n = len(prov)
        # the place at a glance: how many schools each system has here, by level (each number jumps to its list)
        by_sys = Counter((s["system"], s["level"]) for s in own)
        glance = [{"system": k, "label": self.meta["systems"][k], "el": by_sys.get((k, "elementary"), 0), "sec": by_sys.get((k, "secondary"), 0),
                   "both": by_sys.get((k, "both"), 0) + by_sys.get((k, "unconfirmed"), 0)}
                  for k in SYSTEM_ORDER if any(by_sys.get((k, lv)) for lv in LEVELS)]
        pts = [{"id": s["bsid"], "n": s["name"], "sys": s["system"], "x": s["lon"], "y": s["lat"], "in": inside, "g": s["grades"],
                "l": level_code(s["level"]), **self.pt_flags(s), **({"pk": "c"} if s.get("point_kind") in ("community", "postal") else {})} for s, inside in rows if s.get("lat") is not None]
        src_ids = sorted({s["contact_source"] for s in own if s.get("contact_source") in self.sources})
        name = c["name"]
        only_fn = all(s["system"] == FIRST_NATION for s in own)
        if only_fn:
            desc = (_("1 First Nation school in {city}, Ontario, and the closest schools nearby: who runs it, grades and sources.", city=name) if n_fn == 1 else
                    _("{n} First Nation schools in {city}, Ontario, and the closest schools nearby: who runs them, grades and sources.", n=n_fn, city=name))
        else:
            desc = (_("1 publicly funded school in {city}, Ontario, and the closest schools nearby: grades, board, programs and EQAO results in context.", city=name) if n == 1 else
                    _("All {n} publicly funded schools in {city}, Ontario: elementary and secondary, public and Catholic, English and French, with French Immersion, boards and postal areas.", n=n, city=name))
        self.render(f"city/{c['slug']}/index.html", "city.html", page_kind="city", map=True, ps=self.ps_rows(self.ps_by_city.get(c["slug"], [])),
                    title=_("Schools in {city}, Ontario", city=name), description=clip(desc, 160),
                    card={"file": f"c/{c['slug']}" + ("" if i18n.CURRENT.lang == "en" else f"-{i18n.CURRENT.lang}"), "t": _("Schools in {city}", city=name),
                          "s": (_("1 school") if len(own) == 1 else _("{n} schools", n=i18n.num(len(own)))) + " · Ontario", "m": "", "sys": "brand"},
                    crumbs=[(_("Cities and towns"), "/cities/"), (name, None)],
                    c=c, n=n, n_el=n_el, n_sec=n - n_el, n_fn=n_fn, glance=glance, private=self.private_rows(self.private_by_city.get(c["slug"], [])), groups=glist, progs=plist, boards=blist, small=len(own) < cities.SMALL,
                    fsas=[{"fsa": f, "place": self.fsas[f].get("place")} for f in c["fsas"] if f in self.fsas],
                    sources=[self.sources[i] for i in src_ids],
                    map_json=json.dumps({"fsa": name, "boundary": None, "schools": pts}, separators=(",", ":")).replace("</", "<\\/"))

    def cities_index(self) -> None:
        letters = defaultdict(list)
        for c in self.cities.values():
            letters[c["slug"][0].upper()].append({"slug": c["slug"], "name": c["name"], "count": len(c["ids"])})
        biggest = sorted(self.cities.values(), key=lambda c: (-len(c["ids"]), c["name"]))[:24]
        self.render("cities/index.html", "cities.html", title=_("Cities and towns"), page_kind="cities",
                    description=_("Every Ontario city and town with a publicly funded school: pick a place to see its schools by level, system and program."),
                    crumbs=[(_("Cities and towns"), None)],
                    groups=[{"letter": k, "entries": sorted(v, key=lambda x: x["slug"])} for k, v in sorted(letters.items())],
                    biggest=[{"slug": c["slug"], "name": c["name"], "count": len(c["ids"])} for c in biggest], total=len(self.cities))

    # ------------------------------------------------------------------
    def index_pages(self) -> None:
        self.render("index.html", "home.html", title=_("Ontario School Finder — find a school, see the facts in context"), home=True, page_kind="home",
                    og_title="Ontario School Finder", hero=self.hero,
                    ld=[{"@context": "https://schema.org", "@type": "WebSite", "name": "Ontario School Finder", "url": SITE_URL + i18n.CURRENT.url("/"),
                         "inLanguage": "fr-CA" if i18n.CURRENT.lang == "fr" else "en-CA",
                         "potentialAction": {"@type": "SearchAction", "target": {"@type": "EntryPoint", "urlTemplate": SITE_URL + i18n.CURRENT.url("/search/") + "?q={search_term_string}"},
                                             "query-input": "required name=search_term_string"}}])
        self.cities_index()
        groups = []
        for system in SYSTEM_ORDER:
            bs = [b for b in self.boards_index if b["sys"] == system]
            if bs:
                groups.append({"system": system, "label": self.meta["systems"][system], "boards": [{"number": b["n"], "name": b["name"], "count": b["count"]} for b in bs]})
        self.render("boards/index.html", "boards.html", title=_("School boards"), page_kind="boards", groups=groups, crumbs=[(_("School boards"), None)],
                    description=_("All Ontario school boards and school authorities, grouped by English/French and public/Catholic."))
        areas = defaultdict(list)
        for a in self.fsa_index:
            areas[a["f"][0]].append({"fsa": a["f"], "place": a["p"], "count": a["count"]})
        self.render("areas/index.html", "areas.html", title=_("Postal areas"), page_kind="areas", crumbs=[(_("Postal areas"), None)],
                    groups=[{"letter": k, "label": _(REGION_LABEL.get(k, "")), "entries": v} for k, v in sorted(areas.items())],
                    description=_("Every Ontario forward sortation area (first three characters of a postal code) with its schools."))
        self.render("search/index.html", "search.html", title=_("Search"), page_kind="search",
                    description=_("Search every publicly funded school in Ontario by name, city, postal code or street address, then filter by level, language, program and grade."),
                    shsm_json=json.dumps(shsm.search_sectors(self.shsm), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
        self.render("compare/index.html", "compare.html", title=_("Compare schools"), page_kind="compare",
                    description=_("Put up to six Ontario schools side by side: grades, programs, results, class sizes and enrolment for the same school years. Schools are never ranked."))
        self.render("map/index.html", "map.html", title=_("Map"), page_kind="map", map=True,
                    systems=[(k, self.meta["systems"][k]) for k in SYSTEM_ORDER],
                    description=_("Map of every Ontario public school with postal areas, approximate board areas, nearest-school areas and the official attendance areas boards publish, each clearly labelled."))
        ds = []
        files = defaultdict(list)
        for x in self.sources.values():
            files[x["dataset"]].append(x)
        for key, d in sorted(self.meta["datasets"].items(), key=lambda kv: kv[1]["brief_no"]):
            fl = files.get(key, [])
            retrieved = sorted(f["retrieved"] for f in fl if f.get("retrieved"))
            ds.append({**d, "key": key, "files": fl, "retrieved": retrieved[-1] if retrieved else None})
        rate = 100 * (self.meta["fsa_check"]["checked"] - self.meta["fsa_check"]["mismatches"]) / max(1, self.meta["fsa_check"]["checked"])
        self.render("methodology/index.html", "methodology.html", title=_("How it works"), page_kind="methodology",
                    datasets=ds, licence_groups=[{"status": k, "rows": [d for d in ds if d["licence_status"] == k]} for k in sorted({d["licence_status"] for d in ds}, key=lambda k: (k != "open", k))], licence_counts=sorted(Counter(d["licence_status"] for d in ds if d["status"] == "used").items(), key=lambda kv: (kv[0] != "open", kv[0])), codes=[(k, v) for k, v in self.meta["codes"].items() if k != "BLANK"], fsa_check_rate=i18n.pct(round(rate, 1)),
                    description=_("Sources, licences, definitions, how withheld values are handled and how map areas are drawn."))
        self.render("about/index.html", "about.html", title=_("About"), page_kind="about", operator=_(OPERATOR), contact_email=CONTACT_EMAIL,
                    description=_("Why Ontario School Finder exists, who runs it, why it's free and how it protects your privacy."))
        for page, title, desc in [
            ("privacy", _("Privacy"), _("No accounts, no tracking and no ads: what Ontario School Finder keeps, and what stays in your browser.")),
            ("accessibility", _("Accessibility"), _("What we check, what we haven’t checked yet, and how to report an accessibility problem on Ontario School Finder.")),
            ("terms", _("Terms of use"), _("How you can use Ontario School Finder and its data, and what to check before you rely on a fact.")),
        ]:
            self.render(f"{page}/index.html", f"{page}.html", title=title, page_kind="policy", description=desc, contact_email=CONTACT_EMAIL, policy_date=human_date(POLICY_DATE))
        self.render("corrections/index.html", "corrections.html", title=_("Report a correction"), page_kind="corrections",
                    description=_("Found something wrong on a school page? See who can fix it, and send a correction with the details filled in."),
                    contact_email=CONTACT_EMAIL, corrections_url=CORRECTIONS_URL)
        downloads = []
        for name, title, desc in [
            ("schools.csv", _("Schools"), _("One row per school: board, level, grades, address, coordinates, contact, status.")),
            ("first-nation-schools.csv", _("First Nation schools"), _("One row per First Nation school: who runs it, community, grades, address, where the point comes from, and the pages each fact rests on.")),
            ("eqao.csv", _("EQAO results"), _("Every school, assessment and year, with codes, board and Ontario medians.")),
            ("enrolment.csv", _("Enrolment"), _("Every school and year from 2011-12.")),
            ("student-experience.csv", _("Student experience"), _("EQAO questionnaire answers by school, with the whole board and Ontario.")),
            ("fsa-census.csv", _("Postal-area census"), _("2021 Census figures for every Ontario FSA.")),
            ("colleges-universities.csv", _("Colleges and universities"), _("One row per campus of every public college and university: kind, address, coordinates, students in the latest year, and where the address comes from.")),
            ("college-programs.csv", _("College programs"), _("The programs the Ministry has approved for each public college, with credential and field of study in English and French. Approved, not necessarily offered this year.")),
            ("sources.csv", _("Sources"), _("Every source file with URL, licence and retrieval date.")),
        ]:
            p = DATA / "downloads" / name
            if not p.exists():
                continue
            downloads.append({"href": f"/data/downloads/{name}", "title": title, "desc": desc, "licences": self.download_licences(p), "size": _("{n} MB", n=i18n.num(p.stat().st_size / 1e6, 1)) if p.stat().st_size > 1e5 else _("{n} KB", n=p.stat().st_size // 1024)})
        self.render("data/index.html", "data.html", title=_("Download the data"), page_kind="data", downloads=downloads, crumbs=[(_("Data"), None)],
                    ld=[{"@context": "https://schema.org", "@type": "Dataset", "name": str(_("Ontario School Finder data downloads")),
                         "description": str(_("Download Ontario school data as CSV and JSON, with the source of each figure.")),
                         "url": SITE_URL + i18n.CURRENT.url("/data/"), "isAccessibleForFree": True, "dateModified": (self.meta.get("data_updated") or "")[:10],
                         "spatialCoverage": {"@type": "Place", "name": "Ontario, Canada"},
                         "creator": {"@type": "Organization", "name": "Ontario School Finder", "url": SITE_URL},
                         "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "name": str(d["title"]), "contentUrl": SITE_URL + d["href"]} for d in downloads]}],
                    description=_("Download Ontario school data as CSV and JSON, with the source of each figure."))
        data_dictionary.check(DATA / "downloads")
        if i18n.CURRENT.lang == "en":
            (DIST / "data").mkdir(parents=True, exist_ok=True)
            (DIST / "data" / "datapackage.json").write_text(data_dictionary.package(SITE_URL, (self.meta.get("data_updated") or "")[:10], {Path(d["href"]).name: (DATA / "downloads" / Path(d["href"]).name).stat().st_size for d in downloads},
                                                                                   {Path(d["href"]).name: [str(x) for x in d["licences"]] for d in downloads}), encoding="utf-8", newline="\n")
        self.render("data/dictionary/index.html", "data-dictionary.html", title=_("Data dictionary"), page_kind="data-dictionary", crumbs=[(_("Data"), "/data/"), (_("Data dictionary"), None)],
                    files=[f for f in data_dictionary.files() if (DATA / "downloads" / f["name"]).exists()], school_json=data_dictionary.school_json(), example=min(self.schools),
                    description=_("Every column in Ontario School Finder’s downloads: what it means, the values it can hold, and what an empty cell says."))
        self.organizations_page()
        news = json.loads((HERE / "whats-new.json").read_text(encoding="utf-8"))
        self.write_feed(news["entries"])
        self.render("whats-new/index.html", "whats-new.html", title=_("What’s new"), page_kind="whats-new", crumbs=[(_("What’s new"), None)],
                    entries=[{**e, "when": human_date(e["date"])} for e in sorted(news["entries"], key=lambda e: e["date"], reverse=True)],
                    description=_("Dated notes on what changed on Ontario School Finder: new data, new pages and fixes."))
        self.render("for-school-boards/index.html", "for-school-boards.html", title=_("For school boards"), page_kind="for-boards", crumbs=[(_("For school boards"), None)],
                    contact_email=CONTACT_EMAIL, corrections_url=CORRECTIONS_URL, n_boundary_boards=len({x["board"] for x in self.meta.get("official_boundaries", [])}),
                    n_capacity=len(self.capacity), today=human_date(date.today().isoformat()),
                    description=_("For school board staff, principals and trustees: where each figure comes from, how to correct it, how to send boundary files or registration information, and how to cite a page."))
        self.render("glossary/index.html", "glossary.html", title=_("Glossary"), page_kind="glossary", crumbs=[(_("Glossary"), None)],
                    # D4: grouped, and A to Z in the page's own language (each language renders on its own)
                    groups=self.glossary_groups(), n_terms=len(family.GLOSSARY),
                    description=_("Plain definitions of {n} terms used on Ontario School Finder, from BSID, EQAO and the median school to OSAP and ontariocolleges.ca, in the words the site already uses.", n=len(family.GLOSSARY)))
        self.render("shortlist/index.html", "shortlist.html", title=_("Your shortlist"), page_kind="shortlist", crumbs=[(_("Your shortlist"), None)],
                    description=_("Schools you saved on this device. The list stays in your browser: no account, nothing sent to us."))
        self.private_index()
        if self.ps:
            self.ps_index()
            self.ps_programs_page()
            if self.cprog:
                self.explorer_paths = explorer.render(self, output_dir=DIST)
        self.first_nation_pages()
        self.guides()
        self.render("404.html", "404.html", title=_("Page not found"), page_kind="404", path="/404.html")

    # ------------------------------------------------------------------
    def extras(self) -> None:
        sections = {
            "pages": ["/", "/search/", "/map/", "/boards/", "/areas/", "/cities/", "/compare/", "/methodology/", "/about/", "/privacy/", "/accessibility/", "/terms/", "/glossary/", "/data/", "/data/dictionary/", "/for-school-boards/", "/for-organizations/", "/whats-new/", "/private-schools/", "/guides/",
                      "/first-nation-schools/", "/for-first-nations/"] + [f"/guides/{slug}/" for slug in getattr(self, "guide_slugs", [])],
            "schools": [f"/school/{s}/" for s in self.schools],
            "boards": [f"/board/{b['number']}/" for b in self.boards.values()],
            "areas": [f"/fsa/{f}/" for f in self.fsas],
            "cities": [f"/city/{c}/" for c in sorted(self.cities)],
            "private-schools": [f"/private-school/{n}/" for n in sorted(self.private)],
            "post-secondary": ["/colleges-universities/"] + (["/colleges-universities/programs/"] if self.cprog else []) + [self.ps_href(i) for i in sorted(self.ps.values(), key=lambda i: i["id"])],
        }
        if self.cprog:
            sections.update(self.explorer_paths)
        lastmod = (self.meta.get("data_updated") or "")[:10]
        at = lambda lg, path: f"{SITE_URL}{path if lg == 'en' else '/' + lg + path}"  # noqa: E731
        # One sitemap per kind of page and language, listed in a sitemap index, so Search Console's Page indexing
        # report can be filtered by sitemap: it shows which kinds of page (and which language) Google leaves out.
        # Each page still names its counterpart with the same hreflang codes as the page head (en-CA, fr-CA,
        # x-default = English), so search engines pair them.
        out = DIST / "sitemaps"
        if out.exists():
            shutil.rmtree(out)
        out.mkdir()
        index = ['<?xml version="1.0" encoding="UTF-8"?>', '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        for name, paths in sections.items():
            for lg in i18n.LANGS:
                sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
                for path in paths:
                    alts = "".join(f'<xhtml:link rel="alternate" hreflang="{a}-CA" href="{at(a, path)}"/>' for a in i18n.LANGS)
                    alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{at("en", path)}"/>'
                    sm.append(f"<url><loc>{at(lg, path)}</loc><lastmod>{lastmod}</lastmod>{alts}</url>")
                sm.append("</urlset>")
                (out / f"{name}-{lg}.xml").write_text("\n".join(sm), encoding="utf-8", newline="\n")
                index.append(f"<sitemap><loc>{SITE_URL}/sitemaps/{name}-{lg}.xml</loc><lastmod>{lastmod}</lastmod></sitemap>")
        index.append("</sitemapindex>")
        (DIST / "sitemap.xml").write_text("\n".join(index), encoding="utf-8", newline="\n")
        # Every school page links to a pre-filled correction form and to Compare with its nearby schools: ~19,000
        # query-string addresses (both languages) that only repeat /corrections/ and /compare/ (their canonical).
        # Google crawled them as "Alternate page with proper canonical tag" and spent a new site's crawl on them
        # instead of the real pages, so they are kept out of the crawl. The pages themselves stay open.
        keep_out = [f"{p}{tool}/?" for p in ("", "/fr") for tool in ("/compare", "/corrections", "/search")]
        robots = ["User-agent: *", "Allow: /", *(f"Disallow: {d}" for d in keep_out), f"Sitemap: {SITE_URL}/sitemap.xml", ""]
        (DIST / "robots.txt").write_text("\n".join(robots), encoding="utf-8", newline="\n")  # LF on Windows too
        # How to report a security problem (RFC 9116). It expires after 11 months, so a site nobody maintains says so.
        (DIST / ".well-known").mkdir(exist_ok=True)
        expires = (datetime.now(timezone.utc) + timedelta(days=335)).strftime("%Y-%m-%dT00:00:00Z")
        (DIST / ".well-known" / "security.txt").write_text("\n".join([
            f"Contact: mailto:{CONTACT_EMAIL}" if CONTACT_EMAIL else f"Contact: {REPO_URL}/issues", f"Expires: {expires}",
            "Preferred-Languages: en, fr", f"Canonical: {SITE_URL}/.well-known/security.txt", ""]), encoding="utf-8", newline="\n")
        if INDEXNOW_KEY:
            # IndexNow asks for the key as a text file at the site root; scripts/indexnow.mjs reads it back before pinging
            (DIST / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY, encoding="utf-8")
        shutil.copy2(STATIC / "favicon.ico", DIST / "favicon.ico")  # browsers and crawlers still ask for /favicon.ico
        manifest = {
            "name": "Ontario School Finder", "short_name": "School Finder", "start_url": "/?source=app", "scope": "/",
            "display": "standalone", "background_color": "#f6f5f1", "theme_color": "#0b5d4f",
            "description": "Find Ontario public schools and see their public results in context.",
            "icons": [{"src": "/static/img/icon-192.png", "sizes": "192x192", "type": "image/png"},
                      {"src": "/static/img/icon-512.png", "sizes": "512x512", "type": "image/png"},
                      {"src": "/static/img/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
                      {"src": "/static/img/icon.svg", "sizes": "any", "type": "image/svg+xml"}],
        }
        (DIST / "manifest.webmanifest").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
        (DIST / "healthz").write_text("ok\n", encoding="utf-8")
        # First Nation schools used to be listed as private schools: their old addresses move permanently to the
        # school page (nginx reads this map; scripts/serve.py does the same for tests). Two lines per address so
        # the link works with or without its final slash.
        moved = []
        for s in sorted(self.schools.values(), key=lambda s: s["bsid"]):
            num = (s.get("first_nation") or {}).get("ministry_number")
            if num and num not in self.private:
                for lg in i18n.LANGS:
                    pre = "" if lg == "en" else f"/{lg}"
                    for old in (f"{pre}/private-school/{num}/", f"{pre}/private-school/{num}"):
                        moved.append(f"{old} {pre}/school/{s['bsid']}/;")
        (DIST / "redirects.map").write_text("".join(x + "\n" for x in moved), encoding="utf-8", newline="\n")


# share pictures: the accent colour of each system (the light-theme colours in app.css)
CARD_COLORS = {"english-public": "#0b6e8a", "english-catholic": "#7a3d9b", "french-public": "#b04a17", "french-catholic": "#2f6f2a", "first-nation": "#a3264b", "other": "#5b6068", "brand": "#0b5d4f"}

HERO_BOUNDS = (-83.3, -74.3, 41.9, 46.4)  # min lon, max lon, min lat, max lat: southern Ontario
HERO_COLORS = {"english-public": "#1f8fb0", "english-catholic": "#9a5cc0", "french-public": "#d0682f", "french-catholic": "#4c9a44", "first-nation": "#c8476b", "other": "#8a8f98"}


def hero_svg(index: list[dict]) -> tuple[str, int, int]:
    """Dot map of every school in southern Ontario, drawn from the data.

    Written to /static/img/hero-map.svg (cached by browsers) instead of inlined: ~4,000
    dots would otherwise add ~250 KB to every home page load. Colours are mid-tones that
    read on both the light and the dark card; the legend lives in HTML so it follows the theme.
    """
    import math
    minx, maxx, miny, maxy = HERO_BOUNDS
    kx = math.cos(math.radians((miny + maxy) / 2))  # equirectangular correction
    w = 440
    h = round(w * (maxy - miny) / ((maxx - minx) * kx))
    colors = HERO_COLORS
    groups: dict[str, list[str]] = {}
    for r in index:
        if r.get("pk") == "c" or not (minx <= r["x"] <= maxx and miny <= r["y"] <= maxy):
            continue  # pk c: a First Nation school with no agreed pin is never drawn as a dot
        px = (r["x"] - minx) / (maxx - minx) * w
        py = h - (r["y"] - miny) / (maxy - miny) * h
        groups.setdefault(r["sys"], []).append(f'<circle cx="{px:.0f}" cy="{py:.0f}" r="1.9"/>')
    body = "".join(f'<g fill="{colors.get(k, "#8a8f98")}">{"".join(v)}</g>' for k, v in groups.items())
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><g opacity=".92">{body}</g></svg>', w, h)


def split_board_areas() -> int:
    """One small area file per board (data/geo/board/<number>.geojson) for the board pages, which used
    to download every board's area (1.7 MB) to draw one. The Map page still uses boards.geojson."""
    by_board = defaultdict(list)
    for f in load(DATA / "geo" / "boards.geojson")["features"]:
        by_board[f["properties"]["board"]].append(f)
    out = DIST / "data" / "geo" / "board"
    out.mkdir(parents=True, exist_ok=True)
    for board, feats in by_board.items():
        (out / f"{board}.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")), encoding="utf-8")
    return len(by_board)


def copy_static_and_data() -> None:
    shutil.copytree(STATIC, DIST / "static", dirs_exist_ok=True)
    out = DIST / "data"
    out.mkdir(parents=True, exist_ok=True)
    for name in ["schools-index.json", "boards-index.json", "boards-context.json", "fsa-index.json", "meta.json", "sources.json"]:
        shutil.copy2(DATA / name, out / name)
    for sub in ["geo", "downloads", "schools", "boards", "fsa"]:
        shutil.copytree(DATA / sub, out / sub, dirs_exist_ok=True)
    report = HERE.parent / "pipeline" / "report.md"
    if report.exists():
        shutil.copy2(report, out / "report.md")
    # the address search index (scripts/address-index.mjs); without it, address search uses the geolocation service only
    if (HERE / "addresses" / "meta.json").exists():
        shutil.copytree(HERE / "addresses", out / "addresses", dirs_exist_ok=True)
    else:
        print("note: site/addresses is missing (node scripts/address-index.mjs): address search will use the geolocation service only", file=sys.stderr)


def precompress() -> int:
    n = 0
    for p in DIST.rglob("*"):
        # HTML is compressed on the fly by nginx; precompress the big shared assets only
        if p.is_file() and p.suffix in (".css", ".js", ".mjs", ".json", ".geojson", ".svg", ".xml", ".csv", ".md", ".webmanifest"):
            # per-item files (and the address index's 2,900) are compressed by nginx as they are asked for
            if p.stat().st_size < 8192 or any(d in p.as_posix() for d in ("/data/schools/", "/data/fsa/", "/data/boards/", "/data/addresses/")):
                continue
            data = p.read_bytes()
            (p.parent / (p.name + ".gz")).write_bytes(gzip.compress(data, compresslevel=6, mtime=0))
            n += 1
    return n


def clear_dir(d: Path) -> None:
    """Empty the output folder but keep it (Windows refuses to delete a folder a local preview server is serving)."""
    d.mkdir(parents=True, exist_ok=True)
    for child in d.iterdir():
        for attempt in range(8):
            try:
                if child.is_dir():
                    shutil.rmtree(child)
                else:
                    child.unlink()
                break
            except OSError:  # file locks / "directory not empty" while Windows indexing or scanning catches up
                if attempt == 7:
                    raise
                time.sleep(1 + attempt)


def main() -> int:
    t0 = time.time()
    if not (DATA / "meta.json").exists():
        print("site/data is missing: run `python -m pipeline.build` first", file=sys.stderr)
        return 2
    clear_dir(DIST)
    # the browser scripts' French dictionary is a module next to them, so it shares their version (?v=)
    (STATIC / "js" / "i18n-fr.js").write_text(i18n.js_module("fr"), encoding="utf-8")
    site = Site()
    for lang in i18n.LANGS:
        site.set_lang(lang)
        for s in site.schools.values():
            site.school_page(s)
        for b in site.boards.values():
            site.board_page(b)
        for f in site.fsas.values():
            site.fsa_page(f)
        for c in site.cities.values():
            site.city_page(c)
        for s in site.private.values():
            site.private_page(s)
        for inst in site.ps.values():
            site.ps_page(inst)
        site.index_pages()
    missing = sorted(i18n.CURRENT.missing)
    (HERE / "i18n" / "missing-fr.txt").write_text("".join(m + "\n" for m in missing), encoding="utf-8")
    site.set_lang("en")
    copy_static_and_data()
    for filename, records in (("meta.json", site.meta), ("sources.json", site.sources)):
        (DIST / "data" / filename).write_text(json.dumps(records, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (DIST / "static" / "og").mkdir(parents=True, exist_ok=True)
    (DIST / "static" / "og" / "manifest.json").write_text(json.dumps({"cards": site.cards}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    site.index_with_board_lists()
    site.official_areas_file()
    site.peers_file()
    site.board_csvs()
    split_board_areas()
    if not version_scripts(DIST / "static" / "js", site.assets.js_v):
        raise SystemExit("version_scripts found no imports to version: check _IMPORT_RE against site/static/js")
    site.extras()
    (DIST / "static" / "img" / "hero-map.svg").write_text(site.hero["svg"], encoding="utf-8")
    (DIST / "data" / "context-medians.json").write_text(site.ctx_json, encoding="utf-8")
    (DIST / "data" / "post-secondary-index.json").write_text(json.dumps(site.ps_search_index(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    if site.cprog:
        (DIST / "data" / "ps-saved.json").write_text(json.dumps(site.saved_index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        (DIST / "data" / "college-programs-index.json").write_text(json.dumps(site.ps_programs_index(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        (DIST / "data" / "college-intakes-index.json").write_text(json.dumps(ps_intakes.index(site), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        (DIST / "data" / "careers-index.json").write_text(json.dumps(ps_paths.search_index(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        (DIST / "data" / "degree-programs-index.json").write_text(json.dumps(site.ps_degrees_index(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (DIST / "data" / "university-subjects-index.json").write_text(json.dumps(ps_subjects_pages.search_index(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    gz = precompress()
    counts = {"school": len(list((DIST / "school").glob("*/index.html"))), "board": len(list((DIST / "board").glob("*/index.html"))),
              "fsa": len(list((DIST / "fsa").glob("*/index.html"))), "city": len(list((DIST / "city").glob("*/index.html"))), "private": len(list((DIST / "private-school").glob("*/index.html"))),
              "post_secondary": len(list((DIST / "college").glob("*/index.html"))) + len(list((DIST / "university").glob("*/index.html")))}
    (DIST / "build.json").write_text(json.dumps({"built": datetime.now().isoformat(timespec="seconds"), "pages": site.pages, **counts}), encoding="utf-8")
    print(f"generated {site.pages} pages ({counts}) and {gz} gzip files in {time.time() - t0:.1f}s -> {DIST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
