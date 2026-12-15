"""Display forms of source names (site/display.py): capitals to title case, place overrides. Display only."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "site"))

import display  # noqa: E402


def test_all_capital_names_get_title_case_and_keep_acronyms():
    assert display.display_name("KENT INTERNATIONAL SCHOOL") == "Kent International School"
    assert display.display_name("CRESCENT ACADEMY (CLCI)") == "Crescent Academy (CLCI)"
    assert display.display_name("INSTITUTE OF BUSINESS AND TECHNOLOGY (PRIVATE SCHOOL)") == "Institute of Business and Technology (Private School)"
    assert display.display_name("ST.CUTHBERT CLASSICAL ACADEMY") == "St.Cuthbert Classical Academy"


def test_names_not_in_capitals_and_single_words_are_left_alone():
    assert display.display_name("St. Mary's CES") == "St. Mary's CES"
    assert display.display_name("ADRABA") == "ADRABA"  # one word: may be an acronym
    assert display.display_name(None) is None


def test_place_overrides_each_have_a_reason():
    j = json.loads((ROOT / "site" / "place-overrides.json").read_text(encoding="utf-8"))
    assert j["places"] and all(v.get("to") and v.get("_why") for v in j["places"].values())
    assert display.place("Niagara On The Lake") == "Niagara-on-the-Lake"
    assert display.place("Welland") == "Welland"


def test_official_names_add_a_period_only_with_a_cited_record():
    # five places the Ministry spells only without a period; the official names (NRCan geographical names database)
    # have one. St Pauls stays: its Perth County place is officially "St. Pauls Station", a different name.
    j = json.loads((ROOT / "site" / "place-overrides.json").read_text(encoding="utf-8"))
    for src, to in [("St Jacobs", "St. Jacobs"), ("St George", "St. George"), ("St Davids", "St. Davids"),
                    ("St Clements", "St. Clements"), ("St Anns", "St. Anns")]:
        assert display.place(src) == to
        assert "geonames.nrcan.gc.ca" in j["places"][src]["_why"]
    assert display.place("St Pauls") == "St Pauls"


def test_a_place_spelled_several_ways_shows_the_fullest_spelling_from_the_source():
    learned = display.learn_places(["St Catharines"] * 47 + ["St. Catharines"] * 6 + ["Sault Ste Marie"] * 30 + ["Sault Ste. Marie"] * 6
                                   + ["Sault-Ste-Marie", "Orleans", "Orleans", "Orléans", "M'chigeeng", "M'Chigeeng", "St Pauls", "Welland"])
    try:
        assert display.place("St Catharines") == "St. Catharines"
        assert display.place("Sault-Ste-Marie") == "Sault Ste. Marie" and display.place("Sault Ste Marie") == "Sault Ste. Marie"
        assert display.place("Orleans") == "Orléans"
        assert display.place("M'chigeeng") == "M'Chigeeng"
        # the source never writes it with a period, so nothing is invented
        assert display.place("St Pauls") == "St Pauls" and "St Pauls" not in learned
        assert display.place("Welland") == "Welland"
        # overrides still apply first
        assert display.place("Niagara On The Lake") == "Niagara-on-the-Lake"
    finally:
        display.learn_places([])


def test_program_titles_lower_joining_words_only_when_the_list_capitalised_them():
    assert display.program_title("Acting For Film And Digital Media") == "Acting for Film and Digital Media"
    assert display.program_title("Advanced Law Enforcement and Investigations") == "Advanced Law Enforcement and Investigations"
    assert display.program_title("Administration De Bureau - Bilingue General") == "Administration de Bureau - Bilingue General"
    # first word, a word starting a new phrase after a dash, single letters and apostrophes are left alone
    assert display.program_title("The Business Of Art - The Studio") == "The Business of Art - The Studio"
    assert display.program_title("Early Childhood Education (In Class)") == "Early Childhood Education (In Class)"
    assert display.program_title("Children's And Youth Services") == "Children's and Youth Services"
    assert display.program_title("Level A To Level B") == "Level A to Level B"
    assert display.program_title(None) is None
