"""Hand-kept corrections in sources.py: each says why, and reaches the built data."""
import json
import re

import pytest

from pipeline import config, sources


@pytest.mark.parametrize("board,fix", sorted(sources.BOARD_WEBSITE_FIXES.items()))
def test_board_website_fixes_are_explained(board, fix):
    url, why = fix
    assert re.fullmatch(r"B\d{5}", board)
    assert url.startswith("https://") and " " not in url
    assert "checked 20" in why, "say when the old link was checked"


def test_board_website_fixes_reach_the_board_pages():
    d = config.OUT / "boards"
    if not d.exists():
        pytest.skip("site/data not built yet")
    for board, (url, _why) in sources.BOARD_WEBSITE_FIXES.items():
        p = d / f"{board.lower()}.json"
        if p.exists():
            assert json.loads(p.read_text(encoding="utf-8"))["website"] == url, board


def test_school_link_list_is_well_formed():
    links = json.loads((config.ROOT / "site" / "school-links.json").read_text(encoding="utf-8"))
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", links["checked"])
    for bsid, v in links["schools"].items():
        assert re.fullmatch(r"\d{6}", bsid)
        assert v["status"] in ("dead", "parked", "unrelated") and v["detail"] and v["url"].startswith("http")


def test_school_websites_are_secure_unique_and_only_for_schools_without_a_working_link():
    found = json.loads((config.ROOT / "site" / "school-websites.json").read_text(encoding="utf-8"))
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", found["checked"])
    assert len(found["schools"]) > 800
    for bsid, url in found["schools"].items():
        assert re.fullmatch(r"\d{6}", bsid)
        assert url.startswith("https://") and " " not in url, bsid
    d = config.OUT / "schools"
    if d.exists():
        dead = json.loads((config.ROOT / "site" / "school-links.json").read_text(encoding="utf-8"))["schools"]
        where = {}  # an elementary and a secondary school in one building can share a site; schools elsewhere can't
        for bsid, url in found["schools"].items():
            s = json.loads((d / f"{bsid}.json").read_text(encoding="utf-8"))
            assert where.setdefault(url, s["postal_code"]) == s["postal_code"], f"{url} is given to schools in two places"
            assert not s["website"] or bsid in dead, f"{bsid}: the Ministry's list has a working address again"


def test_every_census_field_has_statcans_name_and_a_renamed_id_stops_the_build():
    from pipeline import loaders
    from pipeline.fetch import SchemaChanged
    assert {c for _, c, _, _, _ in sources.CENSUS_FIELDS} <= set(sources.CENSUS_NAMES)
    def xml(names):
        codes = "".join(f'<structure:Code id="{k}"><common:Name xml:lang="en">{v}</common:Name></structure:Code>' for k, v in names.items())
        return f"<x>{codes}</x>"
    loaders.check_census_names(xml({**sources.CENSUS_NAMES, "2024": "Bachelor&#8217;s degree or higher"}))  # curly apostrophe is fine
    with pytest.raises(SchemaChanged, match="2022"):
        loaders.check_census_names(xml({**sources.CENSUS_NAMES, "2022": "Master's degree"}))
