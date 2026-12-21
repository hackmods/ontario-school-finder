"""Program eligibility, status and the semester must be tied to the reviewed offering."""
from datetime import date
import json
from pathlib import Path

import pytest

from pipeline.intakes import reviewed

ROOT = Path(__file__).resolve().parents[2] / "site" / "post-secondary"
TODAY = date(2026, 12, 21)


@pytest.fixture
def inputs():
    rows = json.loads((ROOT / "intakes.json").read_text(encoding="utf8"))
    owners = {i["id"]: i for i in json.loads((ROOT / "institutions.json").read_text(encoding="utf8"))["institutions"]}
    for row in rows:
        owner = owners[row["institution"]]
        owner["detail"] = {"fields": [{"code": "11", "n": 20}]}
    colleges = {"niagara-college": [{"non_credit": False, "approval_id": "approval-003514",
                                      "aps_title": "Computer Programming", "cip": "11.0201"}]}
    return rows, owners, colleges


def test_reviewed_programs_retire_at_start(inputs):
    assert len(reviewed(*inputs, TODAY)) == 2
    assert reviewed(*inputs, date(2027, 9, 1)) == []


@pytest.mark.parametrize("change", [
    {"checked_by": "agent (program research)"}, {"campus": "Different campus"},
    {"term": "2028-09"}, {"approval": "unknown"}, {"field": "14"}, {"groups": ["engineering"]},
    {"sources": {"program": "https://www.niagaracollege.ca/", "intake": "https://niagaracollege.ca.invalid/"}},
])
def test_unsupported_intake_fails_even_after_retirement(inputs, change):
    inputs[0][0].update(change)
    with pytest.raises(ValueError):
        reviewed(*inputs, date(2030, 9, 1))


def test_university_open_window_does_not_mean_program_open(inputs):
    inputs[0][1]["status"] = "open-domestic"
    with pytest.raises(ValueError):
        reviewed(*inputs, TODAY)
