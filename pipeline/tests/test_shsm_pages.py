"""The SHSM guide: every row of the Ministry's list on exactly one sector page (reads site/data and, when built, site/dist)."""
import csv
import html
import io
import json
import re
import sys
import unicodedata
from collections import Counter

import pytest

from pipeline import config

sys.path.insert(0, str(config.ROOT / "site"))
import shsm  # noqa: E402

DATA, DIST = config.ROOT / "site" / "data", config.ROOT / "site" / "dist"
LISTED = DATA / "shsm.json"
AZ = lambda s: unicodedata.normalize("NFKD", html.unescape(s)).encode("ascii", "ignore").decode().lower().replace(".", "")  # noqa: E731
pytestmark = pytest.mark.skipif(not LISTED.exists(), reason="run the pipeline first")


@pytest.fixture(scope="module")
def listed():
    return json.loads(LISTED.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def pairs(listed):
    """(school number, sector) from the school files and the unmatched schools, without the page code."""
    out = [(s["number"], p["sector"], False) for s in listed["unmatched"] for p in s["sectors"]]
    for f in (DATA / "schools").glob("*.json"):
        s = json.loads(f.read_text(encoding="utf-8"))
        out += [(s["bsid"], p["sector"], True) for p in ((s["programs"] or {}).get("shsm") or {}).get("sectors", [])]
    return out


def test_no_row_of_the_ministry_list_is_dropped(listed, pairs):
    assert len(pairs) == listed["rows"] and len({p[0] for p in pairs}) == listed["schools"]
    assert len({p[:2] for p in pairs}) == len(pairs), "a school lists a sector twice"
    raw = config.RAW / f"{listed['source_id']}.csv"
    if raw.exists():
        rows = list(csv.DictReader(io.StringIO(raw.read_bytes().decode("utf-8-sig"))))
        assert Counter((r["MIDENT"].strip().zfill(6), r["Sector"].strip()) for r in rows) == Counter(p[:2] for p in pairs)
        given = {r["MIDENT"].strip(): (r["School_Name"].strip(), r["City"].strip(), r["Board_Name"].strip()) for r in rows}
        for s in listed["unmatched"]:
            assert (s["name"], s["city"], s["board"]) == given[s["number"]]


def test_addresses_are_ascii_and_unique(pairs):
    slugs = shsm.slugs({p[1] for p in pairs})
    assert all(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", s) for s in slugs.values())
    with pytest.raises(SystemExit):
        shsm.slugs(["Arts & Culture", "Arts, Culture"])


@pytest.mark.parametrize("lang", ["", "fr/"])
def test_pages_hold_every_school_once_and_the_guide_counts_them(lang, listed, pairs):
    hub = DIST / lang / "guides" / "shsm"
    if not (hub / "index.html").exists():
        pytest.skip("build the site first")
    want = {}
    for number, sector, linked in pairs:
        want.setdefault(shsm.slugs([sector])[sector], set()).add((number, linked))
    built = {p.parent.name for p in hub.glob("*/index.html")}
    assert built == set(want)
    guide = (hub / "index.html").read_text(encoding="utf-8")
    cards = re.findall(r'guides/shsm/([a-z0-9-]+)/" data-sector="([^"]+)" data-boards="([^"]+)">.*?<span data-n>([^<]+)</span><span data-b>([^<]+)<', guide, re.S)
    assert {c[0] for c in cards} == built and len(cards) == len(built)
    names = [AZ(c[1]) for c in cards]
    assert names == sorted(names)
    total = 0
    for slug, _name, boards, n, n_boards in cards:
        page = (hub / slug / "index.html").read_text(encoding="utf-8")
        rows = re.findall(r'<li data-school="([^"]+)"[^>]*>\s*<(a|div)', page)
        assert len(rows) == len(set(rows)) and {(a, b == "a") for a, b in rows} == want[slug], slug
        for number, tag in rows:
            assert (f'/school/{number}/"' in page) == (tag == "a")
        number = lambda s: int(re.sub(r"\D", "", s))  # noqa: E731
        groups = re.findall(r'<div class="city-group" data-board="([^"]+)">', page)
        assert number(n) == len(rows) and number(n_boards) == len(groups) == len(set(groups)), slug
        assert sum(int(b.rsplit(":", 1)[1]) for b in boards.split("|")) == len(rows) and {b.rsplit(":", 1)[0] for b in boards.split("|")} == set(groups)
        heads = [AZ(x) for x in re.findall(r"data-board-name>([^<]+)<", page)]
        assert heads == sorted(heads)
        for block in page.split('<div class="city-group"')[1:]:
            schools = [AZ(x) for x in re.findall(r'<span class="t">([^<]+)<', block)]
            assert schools == sorted(schools), slug
        assert re.findall(r'data-sort="([^"]+)"', page) == ["az", "near"]  # the only orders, and the years are neither
        total += len(rows)
        note = re.search(r"<strong>(?:Ask the school first|Renseignez-vous d’abord).*?</p>", page, re.S)
        assert note and listed["year"] in note[0], slug  # the list can be older than the school year the reader is in
    assert total == listed["rows"]
    sitemap = (DIST / "sitemaps" / f"pages-{'fr' if lang else 'en'}.xml").read_text(encoding="utf-8")
    for slug in built:
        assert f"/{lang}guides/shsm/{slug}/</loc>" in sitemap


def test_french_says_listed_where_english_does():
    """The file proves a school is on the list, not that it offers the program now. Only the years running may say "offert"."""
    for name in ("shsm.json", "js-shsm.json"):
        for en, fr in json.loads((config.ROOT / "site" / "i18n" / "fr" / name).read_text(encoding="utf-8")).items():
            if not en.startswith(("running ", "The years are", "<strong>Ask")):
                assert not re.search(r"\boffr|\boffert", fr), fr
