"""Audit step 10: hand-collected board facts (key dates, school council link, bell times) stay hidden until a second
reader is named; the glossary links its abbreviations once; times read the way each language writes them."""
import json
import re
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "site"))
import family  # noqa: E402
import generate  # noqa: E402

META = {"refresh_days": {"dates": 90, "contacts": 180, "rules": 365, "plans": 365}}


def _info(tmp_path, second_reader):
    item = {"id": "x-kd-1", "kind": "first_day", "summary": "The first day of school is September 8, 2026.",
            "url": "https://example.ca/cal", "read": "2026-12-10", "second_reader": second_reader, "second_read": ""}
    pa = {**item, "id": "x-kd-2", "kind": "pa_days", "levels": ["secondary"], "second_reader": "A. Reader"}
    (tmp_path / "_meta.json").write_text(json.dumps(META), encoding="utf-8")
    (tmp_path / "B99997.json").write_text(json.dumps({
        "board": "B99997", "name": "Test DSB", "short": "Test DSB", "checked": "2026-12-10", "records": [],
        "school_council": {"url": "https://example.ca/council", "read": "2026-12-10", "second_reader": second_reader},
        "key_dates": {"school_year": "2026-27", "items": [item, pa]}}), encoding="utf-8")
    return family.BoardInfo(tmp_path, today=date(2026, 12, 10))


def test_key_dates_and_council_wait_for_a_second_reader(tmp_path):
    info = _info(tmp_path, "")
    kd = info.key_dates("B99997")
    assert [i["kind"] for i in kd["items"]] == ["pa_days"]  # only the item a second reader checked
    assert info.key_dates("B99997", "elementary") is None  # the checked item is secondary only
    assert info.school_council("B99997") is None


def test_key_dates_show_after_a_second_reader(tmp_path):
    info = _info(tmp_path, "B. Checker")
    kd = info.key_dates("B99997", "secondary")
    assert [i["kind"] for i in kd["items"]] == ["first_day", "pa_days"]
    assert info.school_council("B99997")["url"] == "https://example.ca/council"


def test_pilot_boards_show_only_what_a_second_reader_checked():
    """The two Niagara boards' hand-collected dates were second-read on 2026-12-10: every shown item names its second
    reader, and the bell times name who checked them."""
    info = family.BoardInfo(ROOT / "site" / "board-info", today=date(2026, 12, 10))
    for b in ("B66150", "B67156"):
        raw = json.loads((ROOT / "site" / "board-info" / f"{b}.json").read_text(encoding="utf-8"))
        kd = info.key_dates(b)
        assert kd and kd["items"], b
        assert all((i.get("second_reader") or "").strip() for i in raw["key_dates"]["items"]), b
    assert info.school_council("B66150")["url"].startswith("https://www.dsbn.org/")
    assert family.BellTimes(ROOT / "site" / "bell-times").checked("B67156") is not None


def test_bell_times_need_checked_by(tmp_path):
    row = {"board": "B99997", "board_name": "T", "school_year": "2026-27", "source": {"title": "Bells", "url": "https://e.ca/b.pdf", "read": "2026-12-10"},
           "checked_by": "", "schools": {"111111": {"name_on_list": "Maple", "start": "08:50", "end": "14:50"}}}
    (tmp_path / "B99997.json").write_text(json.dumps(row), encoding="utf-8")
    s = {"bsid": "111111", "board_number": "B99997"}
    assert family.BellTimes(tmp_path).for_school(s) is None
    (tmp_path / "B99997.json").write_text(json.dumps({**row, "checked_by": "C. Checker"}), encoding="utf-8")
    bt = family.BellTimes(tmp_path)
    assert bt.for_school(s)["start"] == "8:50 a.m." and bt.for_school(s)["end"] == "2:50 p.m."
    assert bt.for_school({"bsid": "222222", "board_number": "B99997"})["listed"] is False  # unlisted school says so


@pytest.mark.parametrize("p", family.BellTimes.files(ROOT / "site" / "bell-times"), ids=lambda p: p.stem)
def test_bell_time_file_shape(p):
    b = json.loads(p.read_text(encoding="utf-8"))
    assert b["source"]["url"].startswith("https://") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", b["source"]["read"])
    assert b["checked_by"].strip() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", b["checked_on"])
    for bsid, r in b["schools"].items():
        assert re.fullmatch(r"\d{6}", bsid) and re.fullmatch(r"\d\d:\d\d", r["start"]) and re.fullmatch(r"\d\d:\d\d", r["end"])
        assert r["start"] < r["end"]


def test_clock_label_in_both_languages():
    assert family.clock_label("14:50") == "2:50 p.m." and family.clock_label("08:05") == "8:05 a.m."
    from i18n import use
    try:
        use("fr")
        assert family.clock_label("14:50") == "14 h 50"
    finally:
        use("en")


def test_glossary_links_the_first_mention_once_and_only_in_main():
    html = ('<html><title>IEP</title><nav>BSID</nav><main id="main"><h1>BSID</h1><p>The BSID is the school number. A second BSID. '
            'See <a href="/x">IPRC</a> and an IPRC, an IEP.</p></main><footer>SHSM</footer></html>')
    out = generate.link_terms(html)
    assert out.count('<abbr class="gl"') == 3  # BSID, IPRC (outside the link), IEP
    assert out.count('href="/glossary/#bsid"') == 1
    assert "<h1>BSID</h1>" in out and "<nav>BSID</nav>" in out and "<footer>SHSM</footer>" in out
    assert out.index('#bsid') < out.index("A second BSID")


def test_every_glossary_term_has_a_definition_and_unique_key():
    keys = [g["key"] for g in family.GLOSSARY]
    assert len(keys) == len(set(keys)) and len(keys) >= 9
    for g in family.GLOSSARY:
        assert g["term"].strip() and len(g["def"]) > 30
