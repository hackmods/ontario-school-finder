"""AP and IB list rows are matched to a school only when the evidence points at exactly one; never guessed."""
import json

import pytest

from pipeline import programs

SCHOOLS = [
    {"id": "689726", "name": "Bishop Paul Francis Reding Catholic Secondary School", "address": "1120 Main St E", "city": "Milton", "postal": "L9T 6H7", "level": "secondary"},
    {"id": "919195", "name": "Kenner Collegiate and Vocational Institute", "address": "633 Monaghan Rd S", "city": "Peterborough", "postal": "K9J 5J2", "level": "secondary"},
    {"id": "289884", "name": "Kenner Intermediate School", "address": "633 Monaghan Rd S", "city": "Peterborough", "postal": "K9J 5J2", "level": "elementary"},
    {"id": "925535", "name": "Mississauga Secondary School", "address": "550 Courtneypark Dr. West", "city": "Mississauga", "postal": "L5W 1L9", "level": "secondary"},
    {"id": "847380", "name": "ÉÉC Mississauga", "address": "1 Other St", "city": "Mississauga", "postal": "L5A 1A1", "level": "elementary"},
    {"id": "733458", "name": "ÉSC Monseigneur-de-Charbonnel", "address": "110 Drewry Ave", "city": "Toronto", "postal": "M2M 1C8", "level": "secondary"},
    {"id": "705128", "name": "ÉIC Monseigneur-de-Charbonnel", "address": "110 Drewry Ave", "city": "Toronto", "postal": "M2M 1C8", "level": "elementary"},
    {"id": "111111", "name": "St Joseph Secondary School", "address": "5555 Creditview Rd", "city": "Mississauga", "postal": None, "level": "secondary"},
    {"id": "222222", "name": "St Joseph Secondary School", "address": "1 Lake St", "city": "Cornwall", "postal": None, "level": "secondary"},
    {"id": "private:884645", "name": "Bayview Glen (Elementary)", "address": "275 Duncan Mill Road", "city": "Toronto", "postal": None, "level": "elementary"},
    {"id": "private:887188", "name": "Bayview Glen", "address": "85 Moatfield Dr", "city": "Toronto", "postal": None, "level": "both"},
    {"id": "private:886912", "name": "Branksome Hall", "address": "10 Elm Avenue", "city": "Toronto", "postal": "M4W 1N4", "level": "both"},
]


@pytest.fixture
def matcher():
    return programs.Matcher(SCHOOLS)


def test_address_keys_ignore_units_street_types_and_spacing():
    assert programs.address_key("1455 Glen Abbey Gate") == ("1455", "glenabbe")
    assert programs.address_key("204-3105 Dundas St W") == ("3105", "dundas")
    assert programs.address_key("Unit 10 Plaza 1 350 Rutherford Rd South") == ("350", "rutherfo")
    assert programs.address_key("300 Rd Banbury") == programs.address_key("300 Banbury Road")
    assert programs.address_key("550 Courtney Park Dr W") == programs.address_key("550 Courtneypark Dr. West")
    assert programs.address_key(None) is None


def test_names_compare_on_their_distinctive_words():
    assert programs.name_key("St. Jude's Academy (ESC)") == programs.name_key("Saint Judes Academy")
    assert programs.name_key("Ecole Secondaire Catholique Mgr de Charbonnel") == programs.name_key("ÉSC Monseigneur-de-Charbonnel")
    assert programs.name_key("Lo Ellen Park S.S.") == {"lo", "ellen", "park"}


def test_a_row_at_a_schools_address_with_an_agreeing_name_matches(matcher):
    assert matcher.match({"name": "Bishop Paul Francis Reding Catholic Secondary School", "address": "1120 Main St E", "city": "Milton", "postal": None})[:2] == ("689726", "address")
    assert matcher.match({"name": "Branksome Hall", "address": "10 Elm Ave.", "city": "Toronto", "postal": "M4W1N4"})[0] == "private:886912"


def test_two_schools_in_one_building_are_split_by_the_level_the_program_is_for(matcher):
    # the Diploma Programme row names both schools; DP is Grades 11-12, so the collegiate
    kenner = {"name": "Kenner Collegiate Vocational Institute and Intermediate School", "address": "633 Monaghan Rd. S", "city": "Peterborough",
              "postal": "K9J5J2", "level": "secondary"}
    assert matcher.match(kenner)[0] == "919195"
    # no level to go on: the exact distinctive name decides
    assert matcher.match({**kenner, "level": None})[0] == "289884"
    assert matcher.match({**kenner, "name": "Kenner", "level": None})[0] == "919195"  # its distinctive name is just "Kenner"
    assert matcher.match({"name": "Ecole Secondaire Catholique Mgr de Charbonnel", "address": "110 Drewry Ave.", "city": "Toronto", "postal": None, "level": "secondary"})[0] == "733458"


def test_a_name_alone_matches_only_one_school_in_that_city(matcher):
    hit = matcher.match({"name": "Saint Joseph Secondary School", "address": "99 Nowhere Rd", "city": "Mississauga", "postal": None})
    assert hit[:2] == ("111111", "name")
    # a namesake elsewhere in Ontario, no address agreement: never guessed
    assert matcher.match({"name": "St Joseph Secondary School", "address": None, "city": "Ottawa", "postal": None})[0] is None
    assert matcher.match({"name": "St Joseph Secondary School", "address": None, "city": None, "postal": None})[1] == "several schools with this name"


def test_overrides_settle_rows_and_null_sets_a_row_aside(matcher):
    rows = [{"name": "Ontario Virtual School", "city": "Toronto", "address": "1501-2 Sheppard Ave E", "postal": None},
            {"name": "A School Board", "city": "Ottawa", "address": "4000 Labelle St", "postal": None},
            {"name": "Nowhere Academy", "city": "Toronto", "address": "1 Nowhere St", "postal": None}]
    out = programs.match_rows("ap", rows, matcher, {"ap|Ontario Virtual School|Toronto": "private:886912", "ap|A School Board|Ottawa": None})
    assert list(out["matched"]) == ["private:886912"] and out["matched"]["private:886912"]["match"] == "override"
    assert out["ignored"] == 1
    assert [u["row"]["name"] for u in out["unresolved"]] == ["Nowhere Academy"]


def test_a_secondary_program_is_never_put_on_an_elementary_only_campus(matcher):
    row = {"name": "Bayview Glen School", "address": "275 Duncan Mill Rd", "city": "Toronto", "postal": None, "level": "secondary"}
    out = programs.match_rows("ap", [row], matcher, {})
    assert not out["matched"] and "elementary-only" in out["unresolved"][0]["why"]


def test_two_rows_landing_on_one_school_are_reported_not_merged(matcher):
    row = {"name": "Branksome Hall", "address": "10 Elm Ave", "city": "Toronto", "postal": None}
    out = programs.match_rows("ib", [row, {**row, "name": "Branksome Hall School"}], matcher, {})
    assert len(out["matched"]) == 1 and out["unresolved"][0]["why"].startswith("same school as")


def test_committed_overrides_point_at_real_schools_and_say_why():
    data = json.loads(programs.OVERRIDES.read_text(encoding="utf-8"))
    keys = [k for k in data if not k.startswith("_")]
    assert keys and all(k.split("|")[0] in ("ap", "ib") for k in keys)
    assert set(keys) == set(data["_why"]), "every override needs a reason in _why"
    for k in keys:
        assert data[k] is None or data[k].startswith("private:") or (len(data[k]) == 6 and data[k].isdigit()), k
