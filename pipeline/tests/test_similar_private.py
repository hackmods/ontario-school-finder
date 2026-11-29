"""Schools like this one (site/similar.py) and the private school list's tidy-up (pipeline/private.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "site"))
import similar  # noqa: E402

from pipeline import private  # noqa: E402


def school(bsid, enrol, low_income, no_degree, special_ed, lang_pct, *, level="elementary", language="English", special=None, status="open"):
    items = [("low_income", low_income), ("parents_no_degree", no_degree), ("special_ed", special_ed), ("new_non_english", 2),
             ("first_lang_not_english", lang_pct)]
    return {"bsid": bsid, "level": level, "language": language, "special": special, "status": status,
            "enrolment": [{"year": "2024-25", "value": enrol, "suppressed": False}],
            "context": {"items": [{"key": k, "value": v, "suppressed": False} for k, v in items]}}


def group():
    schools = {}
    # ten ordinary schools spread over size and background, then two near-twins of school "A"
    for i in range(10):
        schools[f"S{i}"] = school(f"S{i}", 150 + 60 * i, 5 + 4 * i, 3 + 3 * i, 8 + i, 5 + 6 * i)
    schools["A"] = school("A", 300, 20, 10, 12, 15)
    schools["A2"] = school("A2", 310, 21, 10, 12, 16)
    schools["A3"] = school("A3", 290, 19, 11, 11, 14)
    return schools


def test_peers_are_the_schools_that_serve_similar_families():
    peers = similar.build(group())
    assert set(peers["A"][:2]) == {"A2", "A3"}
    assert "A" not in peers["A"]  # never its own peer
    assert len(peers["A"]) <= similar.PEERS


def test_results_play_no_part():
    a, b = group(), group()
    b["A2"]["eqao"] = [{"assessment": "g3-reading", "pct_at_or_above_standard": 5}]
    b["A3"]["eqao"] = [{"assessment": "g3-reading", "pct_at_or_above_standard": 99}]
    assert similar.build(a) == similar.build(b)


def test_only_like_with_like():
    schools = group()
    schools["F"] = school("F", 300, 20, 10, 12, 15, language="French")     # same numbers, other language
    schools["H"] = school("H", 300, 20, 10, 12, 15, level="secondary")     # same numbers, other level
    schools["X"] = school("X", 300, 20, 10, 12, 15, special="Alternative")  # alternative program
    schools["C"] = school("C", 300, 20, 10, 12, 15, status="closed")
    peers = similar.build(schools)
    assert not {"F", "H", "X", "C"} & set(peers["A"])
    assert "X" not in peers and "C" not in peers and "F" not in peers and "H" not in peers  # groups of one have no peers


def test_a_school_with_too_little_published_has_no_list():
    schools = group()
    schools["T"] = {"bsid": "T", "level": "elementary", "language": "English", "special": None, "status": "open",
                    "enrolment": [{"year": "2024-25", "value": 300, "suppressed": False}], "context": {"items": [{"key": "low_income", "value": 20, "suppressed": False}]}}
    schools["N"] = {**school("N", 300, 20, 10, 12, 15), "enrolment": []}
    peers = similar.build(schools)
    assert "T" not in peers and "N" not in peers


def test_far_schools_are_not_called_similar():
    schools = group()
    schools["Z"] = school("Z", 2400, 95, 90, 60, 99)  # nothing like the others
    assert "Z" not in similar.build(schools)


def test_private_list_tidy_up():
    assert private.tidy_city("PICKERING") == "Pickering"
    assert private.tidy_city("Richmond hill") == "Richmond Hill"
    assert private.tidy_city("MIlton") == "Milton"
    assert private.tidy_city("NIAGARA-ON-THE-LAKE") == "Niagara-on-the-Lake"
    assert private.tidy_city("St. Catharines") == "St. Catharines"
    assert private.tidy_city(None) is None
    assert private.tidy_postal("l4z1x3") == "L4Z 1X3" and private.tidy_postal("L4Z 1X") is None
    assert private.tidy_website("www.School.ca") == "https://www.school.ca/"
    assert private.tidy_website("http://school.ca/about") == "http://school.ca/about"
    assert private.tidy_website("Garden River Education Unit") is None  # free text is not a web address
    assert private.tidy_website("Www.Toronto nature school.ca") is None
    assert private.tidy_website("office@school.ca") is None
    assert private.tidy_association("No Association Membership") is None and private.tidy_association("No") is None
    assert private.tidy_association("The League of Canadian Reformed School Societies") == "League of Canadian Reformed School Societies"
    assert private.ossd("Offers credits toward the Ontario Secondary School Diploma (OSSD)") == "offers"
    assert private.ossd("Applied to offer credits toward the Ontario secondary School Diploma (OSSD)") == "applied"
    assert private.ossd(None) is None


def test_only_an_address_level_answer_places_a_school():
    from pipeline.build import address_level

    assert address_level({"lat": 43.77, "lon": -79.33, "precision": "INTERPOLATED_POSITION"})
    assert address_level({"lat": 43.77, "lon": -79.33, "precision": "CIVIC_ADDRESS"})
    # a place of the same name somewhere else: not a location for the school
    assert not address_level({"lat": 43.93, "lon": -79.52, "precision": "LOCATION"})
    assert not address_level({"lat": 43.78, "lon": -79.35, "precision": "INTERPOLATED_CENTROID"})
    assert not address_level({"lat": 43.77, "lon": -79.33, "precision": ""})
    assert not address_level(None)
