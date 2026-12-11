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
