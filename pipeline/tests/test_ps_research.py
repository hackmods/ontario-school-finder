"""Research projections preserve source scope, suppression and download terms."""
import csv
from io import StringIO
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "site"))
import ps_research as research


def count(value, note=None):
    return {"n": value, "note": note}


def test_complete_total_refuses_partial_or_lower_bound():
    members = [
        {"trend": [{"year": "2024-25", "total": count(50)}, {"year": "2023-24", "total": count(60)}]},
        {"trend": [{"year": "2024-25", "total": count(10, "at_least")}]},
    ]
    assert research.complete_total(members, "2024-25", "total") is None
    assert research.complete_total(members, "2023-24", "total") is None
    members[1]["trend"][0]["total"] = count(10)
    assert research.complete_total(members, "2024-25", "total") == 60


def test_download_retains_source_and_distinguishes_restricted_and_missing():
    source = dict(licence_status="open", title="Fixture", url="https://example.org/data",
                  year="2024", retrieved="2026-12-18", licence="Open", licence_url="https://example.org/terms")
    rows = [research.row("2024", "total", "Total", 110, "open", reference=222),
            research.row("2024", "domestic", "Domestic", None, "open", missing="suppressed"),
            research.row("2024", "international", "International", 10, "open", missing="at_least"),
            research.row("2025", "total", "restricted", 333, "restricted")]
    section = research.group("test", "Measure", "count", "college", "Fixture", rows, institution="example")
    content, n = research.export_csv(section, {"open": source, "restricted": dict(source, licence_status="crown-ontario-nc")})
    data = list(csv.DictReader(StringIO(content)))
    assert n == 3 == len(data)
    assert data[0]["value"] == "110" and data[0]["ontario_reference"] == "222"
    assert data[1]["value"] == "" and data[1]["missing_reason"] == "suppressed"
    assert data[2]["value"] == "10" and data[2]["missing_reason"] == "at_least"
    assert all(r["institution_id"] == "example" and r["source_id"] == "open" for r in data)
    assert all(r["source_version"] == "2024" and r["retrieved"] == "2026-12-18" for r in data)
    assert "restricted" not in content


def test_reference_deduplicated_and_conflict_rejected():
    inst = {"id": "one", "type": "college", "psis_enrol": {
        "year": "2024/2025", "total": 5, "full_time": 4, "part_time": 1,
        "source_id": "s", "ontario": {"total": 99, "full_time": 65, "part_time": 34}}}
    second = dict(inst, id="two")
    groups = research.provincial_benchmarks([inst, second], [])
    assert len(groups) == 1
    assert len(groups[0]["rows"]) == 3
    assert next(r for r in groups[0]["rows"] if r["dimension"] == "total")["value"] == 99
    second["psis_enrol"] = dict(inst["psis_enrol"], ontario={"total": 123})
    with pytest.raises(ValueError, match="Conflicting Ontario benchmark"):
        research.provincial_benchmarks([inst, second], [])


def test_approval_count_is_id_based_and_cybersecurity_is_exact_classification():
    rows = [
        {"approval_id": "a", "cip": "11.1003", "credential": "Diploma"},
        {"approval_id": "b", "cip": "11.1003", "credential": "Diploma"},
        {"approval_id": "c", "cip": "11.1001", "credential": "Diploma"},
        {"approval_id": "x", "cip": "11.1003", "credential": "Diploma", "non_credit": True},
    ]
    assert research.approval_counts(rows, lambda r: r["credential"]) == {"Diploma": 3}
    assert [r["approval_id"] for r in research.cybersecurity_rows(rows)] == ["a", "b"]
    with pytest.raises(ValueError, match="Duplicate approval ID"):
        research.approval_counts(rows + [rows[0]], lambda r: r["credential"])
