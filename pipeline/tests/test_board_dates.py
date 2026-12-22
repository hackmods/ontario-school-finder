"""site/board-dates.json: two readers, real dates, and sentences that say only what the board's page said."""
import json
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "site"))
import board_dates  # noqa: E402
import family  # noqa: E402

FILE = ROOT / "site" / "board-dates.json"


def _write(tmp_path, boards, **extra):
    raw = {"school_year": "2026-27", "registration_year": "2027-28", "read": "2026-12-21", "read_by": "a", "checked_by": "b", "boards": boards, **extra}
    p = tmp_path / "d.json"
    p.write_text(json.dumps(raw), encoding="utf-8")
    return p


def test_the_file_is_valid_and_every_board_is_known():
    d = board_dates.BoardDates(FILE)
    info = family.BoardInfo(ROOT / "site" / "board-info")
    assert set(d.boards) <= set(info.boards)
    assert sum("office" in b for b in d.boards.values()) >= 60
    assert sum("kindergarten" in b for b in d.boards.values()) >= 25


@pytest.mark.parametrize("bad", [
    {"kindergarten": {"url": "https://e.ca", "state": "dates"}},  # no date
    {"kindergarten": {"url": "https://e.ca", "state": "dates", "opens": "2027-02-01", "closes": "2027-01-01"}},
    {"calendar": {"url": "https://e.ca", "first_day": {"elementary": "2025-09-02"}}},  # last year's calendar
    {"calendar": {"url": "https://e.ca", "pa_days": {"elementary": ["2026-10-09", "2026-09-02"]}}},
    {"office": {"url": "https://e.ca", "phone": "555-1234"}},
    {"office": {"url": "http://e.ca"}},
])
def test_a_bad_fact_stops_the_build(tmp_path, bad):
    with pytest.raises(ValueError):
        board_dates.BoardDates(_write(tmp_path, {"B1": bad}))


def test_one_reader_is_not_enough(tmp_path):
    with pytest.raises(ValueError):
        board_dates.BoardDates(_write(tmp_path, {}, checked_by="a"))


def test_sentences(tmp_path):
    d = board_dates.BoardDates(_write(tmp_path, {}))
    say = d.registration
    assert say({"state": "dates", "opens": "2027-01-05", "for": "2027-28"}) == "Opens January 5, 2027. For the 2027-28 school year."
    assert say({"state": "dates", "opens": "2027-01-18", "closes": "2027-01-29"}) == "Opens January 18, 2027. Closes January 29, 2027."
    assert say({"state": "yearly", "month": 2}) == "The board’s page says registration usually starts in February. It gave no exact day."
    assert "when we read it" in say({"state": "open", "for": "2027-28"})
    assert board_dates.day_list(["2026-09-02", "2026-10-26", "2026-11-27", "2027-01-15"]) == "September 2, October 26 and November 27, 2026; January 15, 2027"


def test_newer_dates_replace_the_board_file_by_kind():
    info = family.BoardInfo(ROOT / "site" / "board-info", today=date(2026, 12, 21))
    info.dates = board_dates.BoardDates(FILE)
    kinds = [i["kind"] for i in info.key_dates("B66150", "elementary")["items"]]
    assert kinds == ["kindergarten_registration", "french_immersion_intake", "first_day", "last_day", "pa_days"]
    of = lambda grades: [i["kind"] for i in info.key_dates("B66150", "elementary", grades)["items"]]  # noqa: E731
    assert "kindergarten_registration" in of("JK-8") and "kindergarten_registration" in of(None)
    assert "kindergarten_registration" not in of("1-8")  # no kindergarten at this school
    assert "January 25, 2027" in next(i["summary"] for i in info.key_dates("B66150")["items"] if i["kind"] == "french_immersion_intake")
    assert info.dates.office("B29122")["tel"] == "+17056739770,450"
