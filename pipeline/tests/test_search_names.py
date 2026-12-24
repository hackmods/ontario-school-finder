"""The names people type for a school board, a college or a university, as the search boxes know them."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "site"))
import generate  # noqa: E402
import ps_names  # noqa: E402

INSTITUTIONS = {i["id"]: i for i in json.loads((ROOT / "site" / "post-secondary" / "institutions.json").read_text(encoding="utf-8"))["institutions"]}


def test_a_board_is_found_by_its_full_name_and_its_initials():
    assert generate.board_words("Peel DSB").split()[-1].upper() == "PDSB"  # the box ignores capitals
    assert "Peel district school board" in generate.board_words("Peel DSB")
    assert "HWDSB" in generate.board_words("Hamilton-Wentworth DSB").upper().split()  # the hyphen starts a word
    assert "HDSB" not in generate.board_words("Hamilton-Wentworth DSB").upper().split()  # that is Halton
    assert generate.board_words("DSB Niagara", ["dsbn"]).split()[-1] == "dsbn"


def test_the_filter_boxes_read_the_site_search_list_of_board_names():
    names = generate.board_aliases()
    assert "dsbn" in names["B66150"]
    assert {"viamonde", "csviamonde"} <= set(names["B66303"])


def test_names_in_use_belong_to_schools_the_site_has_and_repeat_nothing():
    assert set(ps_names.IN_USE) <= set(INSTITUTIONS)
    for iid, inst in INSTITUTIONS.items():
        names = [inst["name"], inst.get("name_fr"), *ps_names.also(inst)]
        said = [n.casefold() for n in names if n]
        assert len(said) == len(set(said)), iid
    everyone = [n.casefold() for i in INSTITUTIONS.values() for n in ps_names.also(i)]
    assert len(everyone) == len(set(everyone))  # a short name means one school
    assert "UofT" in ps_names.also(INSTITUTIONS["university-of-toronto"])
