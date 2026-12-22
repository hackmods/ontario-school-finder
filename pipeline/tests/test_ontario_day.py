"""The dates the site prints for its downloads are Ontario's, not UTC's."""
from pipeline import fetch


def test_a_late_evening_download_keeps_its_ontario_date():
    assert fetch.ontario_day("2026-12-22T04:38:56Z") == "2026-12-21"  # 11:38 pm the day before
    assert fetch.ontario_day("2026-12-22T14:00:00Z") == "2026-12-22"
    assert fetch.ontario_day("2026-07-01T03:30:00Z") == "2026-06-30"  # summer time


def test_plain_dates_and_blanks_pass_through():
    assert fetch.ontario_day("2026-12-15") == "2026-12-15"
    assert fetch.ontario_day("") is None and fetch.ontario_day(None) is None
