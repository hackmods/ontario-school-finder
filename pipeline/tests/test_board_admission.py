"""site/board-admission.json: two readers, an answer for every Catholic and French-language board, nothing made up."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "site"))
import board_admission  # noqa: E402
import family  # noqa: E402

FILE = ROOT / "site" / "board-admission.json"
OPEN = {"answer": "open", "text": "Any faith.", "url": "https://e.ca"}


def _write(tmp_path, boards, **extra):
    p = tmp_path / "a.json"
    p.write_text(json.dumps({"read": "2026-12-23", "read_by": "a", "checked_by": "b", "boards": boards, "not_read": [], **extra}), encoding="utf-8")
    return p


def test_every_catholic_and_french_board_is_read_or_named_as_not_read():
    a = board_admission.BoardAdmission(FILE)
    info = family.BoardInfo(ROOT / "site" / "board-info")
    assert set(a.boards) <= set(info.boards)
    assert len(a.boards) + len(a.not_read) == 41


@pytest.mark.parametrize("bad", [
    {"answer": "yes", "text": "x", "url": "https://e.ca"},
    {"answer": "open", "url": "https://e.ca"},  # an answer without its words
    {"answer": "not_stated", "text": "Probably fine.", "url": "https://e.ca"},  # words without an answer
    {"answer": "conditions", "text": "x"},  # no page
    {"answer": "conditions", "text": "x", "url": "http://e.ca"},
])
def test_a_bad_answer_stops_the_build(tmp_path, bad):
    with pytest.raises(ValueError):
        board_admission.BoardAdmission(_write(tmp_path, {"B1": {"elementary": OPEN, "secondary": bad}}))


def test_one_reader_or_a_board_in_both_lists_stops_the_build(tmp_path):
    good = {"B1": {"elementary": OPEN, "secondary": OPEN}}
    for extra in ({"checked_by": "a"}, {"not_read": ["B1"]}):
        with pytest.raises(ValueError):
            board_admission.BoardAdmission(_write(tmp_path, good, **extra))


def test_what_a_school_shows(tmp_path):
    a = board_admission.BoardAdmission(_write(tmp_path, {"B1": {"elementary": OPEN, "secondary": {"answer": "no_schools"}}, "B2": {"elementary": OPEN, "secondary": {"answer": "not_stated", "url": "https://e.ca"}}}, not_read=["B3"]))
    assert a.for_school("B1", "elementary")["text"] == "Any faith."
    assert a.for_school("B1", "secondary") is None
    assert "don’t say" in a.for_school("B2", "secondary")["text"]
    assert a.for_school("B3", "elementary")["answer"] == "not_read"
    assert a.for_school("B9", "elementary") is None  # a public board has no such rule
    assert a.for_board("B1")["same"] is False and a.for_board("B9") is None
