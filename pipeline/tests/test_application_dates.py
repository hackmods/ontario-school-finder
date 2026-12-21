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
    rows = upcoming(ledger(), INST, date(2026, 12, 21))
    assert len(rows) == len(ledger()["cycles"][0]["events"]) - 3  # three college dates from fall 2026 have passed
    assert all(r["date"] >= "2026-12-21" and r["timezone"] == "America/Toronto" for r in rows)
    durham = ["durham-canadian-equal-consideration-2028-05", "durham-canadian-acceptance-deadline-2028-05"]
    winter_docs = "ocad-group-b-documents-2028-01"
    assert {row["id"] for row in upcoming(ledger(), INST, date(2027, 11, 19))} == {
        "niagara-spring-documents-2028-05", winter_docs, *durham,
    }
    assert [row["id"] for row in upcoming(ledger(), INST, date(2027, 12, 1))] == [winter_docs, *durham]
    assert [row["id"] for row in upcoming(ledger(), INST, date(2027, 12, 2))] == durham
    assert upcoming(ledger(), INST, date(2028, 3, 2)) == []
    assert upcoming(ledger(), INST, date(2028, 9, 1)) == []


@pytest.mark.parametrize("key,value", [
    ("checked_by", "agent (first reader)"), ("checked_on", "2026-12-15"),
    ("checked_on", "2026-12-22"), ("url", "https://www.ouac.on.ca.example.org/"),
    ("sector", "college"), ("institution", "niagara-college"),
])
def test_unreviewed_or_misattributed_dates_fail(key, value):
    data = ledger()
    data["cycles"][0]["sources"]["ouac"][key] = value
    with pytest.raises(ValueError):
        upcoming(data, INST, date(2026, 12, 21))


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
        upcoming(data, INST, date(2026, 12, 21))


def test_institution_group_b_and_supplementary_cutoffs_keep_their_scope():
    rows = upcoming(ledger(), INST, date(2026, 12, 21))
    group_b = [row for row in rows if row["group"] == "group-b"]
    assert {row["institution"] for row in group_b} == {"ocad-university"}
    assert {row["intake"] for row in group_b} == {"2027-09", "2028-01"}
    queen = next(row for row in rows if row["id"] == "queens-selected-first-year-supplementary-2027-09")
    assert queen["cutoff"] == "23:59"
    assert queen["cutoff_url"].endswith("/supplementary-application-faq")
    assert queen["url"].endswith("/dates-deadlines")


@pytest.mark.parametrize("change,error", [
    ({"source": "ouac"}, "reviewed institution"),
    ({"source": "mcmaster-engineering"}, "reviewed institution"),
    ({"note": ""}, "scope note"),
    ({"cutoff": "24:01"}, "cutoff time"),
    ({"cutoff_source": "mcmaster-engineering"}, "cutoff source attribution"),
])
def test_invalid_supplementary_context_fails(change, error):
    data = ledger()
    events = data["cycles"][0]["events"]
    event = next(row for row in events if row["id"] == "queens-selected-first-year-supplementary-2027-09")
    event.update(change)
    with pytest.raises(ValueError, match=error):
        upcoming(data, INST, date(2026, 12, 21))


@pytest.mark.parametrize("url", [
    "https://admissions.ocadu.ca.example.org/guide",
    "https://staff.ocadu.ca/guide",
    "https://admissions.ocadu.ca:1234/guide",
])
def test_group_b_source_must_use_exact_verified_host(url):
    data = ledger()
    data["cycles"][0]["sources"]["ocad"]["url"] = url
    with pytest.raises(ValueError, match="invalid source"):
        upcoming(data, INST, date(2026, 12, 21))


@pytest.mark.parametrize("change", [{"note": " "}, {"program": None}, {"group": "transfer"}, {"type": "earliest_offer"}, {"source": "ocas"}])
def test_shared_audiences_need_a_note_and_named_programs(change):
    data = ledger()
    next(e for e in data["cycles"][0]["events"] if e["group"] == "programs").update(change)
    with pytest.raises(ValueError):
        upcoming(data, INST, date(2026, 12, 21))


def test_two_programs_can_share_a_deadline_type_but_never_repeat():
    data = ledger()
    events = data["cycles"][0]["events"]
    row = next(e for e in events if e["group"] == "programs")
    events.append(dict(row, id="another-program", program="Another program"))
    upcoming(data, INST, date(2026, 12, 21))
    events.append(dict(row, id="repeated"))
    with pytest.raises(ValueError, match="duplicate"):
        upcoming(data, INST, date(2026, 12, 21))
