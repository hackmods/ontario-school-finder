from datetime import date
import json
from pathlib import Path

import pytest

from pipeline.application_dates import upcoming

ROOT = Path(__file__).resolve().parents[2] / "site" / "post-secondary"
INST = {x["id"]: x for x in json.loads((ROOT / "institutions.json").read_text(encoding="utf8"))["institutions"]}


def ledger():
    return json.loads((ROOT / "application-dates.json").read_text(encoding="utf8"))


def test_application_rollover_and_local_day():
    rows = upcoming(ledger(), INST, date(2026, 12, 16))
    assert len(rows) == 17
    assert all(r["date"] >= "2026-12-16" and r["timezone"] == "America/Toronto" for r in rows)
    assert len(upcoming(ledger(), INST, date(2027, 11, 19))) == 1
    assert upcoming(ledger(), INST, date(2027, 11, 20)) == []
    assert upcoming(ledger(), INST, date(2028, 9, 1)) == []


@pytest.mark.parametrize("key,value", [
    ("checked_by", "agent (first reader)"), ("checked_on", "2026-12-15"),
    ("checked_on", "2026-12-17"), ("url", "https://www.ouac.on.ca.example.org/"),
    ("sector", "college"), ("institution", "niagara-college"),
])
def test_unreviewed_or_misattributed_dates_fail(key, value):
    data = ledger()
    data["cycles"][0]["sources"]["ouac"][key] = value
    with pytest.raises(ValueError):
        upcoming(data, INST, date(2026, 12, 16))


@pytest.mark.parametrize("change", [
    {"date": "2028-01-15"}, {"date": "2027-02-29"}, {"type": "equal_consideration"},
    {"intake": "2028-09"}, {"intake": "2027-10"},
])
def test_bad_dates_fail_even_after_expiry(change):
    data = ledger()
    data["cycles"][0]["events"][0].update(change)
    with pytest.raises(ValueError):
        upcoming(data, INST, date(2030, 1, 1))


def test_repeated_event_with_new_id_fails():
    data = ledger()
    events = data["cycles"][0]["events"]
    events.append(dict(events[0], id="renamed"))
    with pytest.raises(ValueError, match="duplicate"):
        upcoming(data, INST, date(2026, 12, 16))
