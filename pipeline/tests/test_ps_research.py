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

def test_snapshot_changes_gate_and_replay():
    source = {"id": "college-programs", "period": "2026-11", "cip_version": "2021"}
    first = {"revision": 1, "source": source, "previous_checksums": None}
    assert research.snapshot_change_groups(first, [first]) == []
    second = {"revision": 2, "source": dict(source, period="2026-12"),
              "previous_checksums": {"approvals": "abc"},
              "changes": {"approvals": {"added": 1, "changed": 2, "returned": 0, "last_listed": 3}}}
    groups = research.snapshot_change_groups(second, [first, second])
    assert [r["value"] for r in groups[0]["rows"]] == [1, 2, 0, 3]
    assert research.snapshot_change_groups(second, [first, second]) == groups
    same_period = dict(second, source=source)
    assert research.snapshot_change_groups(same_period, [first, same_period]) == []
    incompatible = dict(second, source=dict(source, period="2026-12", cip_version="2026"))
    assert research.snapshot_change_groups(incompatible, [first, incompatible]) == []


def test_exports_are_static_same_origin_and_scoped(tmp_path):
    sources = {"s": {"source_id": "s", "licence_status": "open", "url": "https://example.org/",
                     "year": "2026", "retrieved": "2026-12-18", "licence": "Open"}}
    section = research.group("sample", "Measure", "count", "college", "Total",
                             [research.row("2026", "x", "Label", 5, "s")])
    result = research.available_groups([section], sources, research.ROOT + "institutions/abc/", tmp_path)
    href = result[0]["csv_url"]
    assert href.startswith("/data/downloads/postsecondary-research/")
    csv_file = tmp_path / href.lstrip("/")
    with csv_file.open(encoding="utf-8-sig") as f:
        value = next(csv.DictReader(f))
    assert value["value"] == "5"
    assert "data:" not in href

def test_sector_totals_do_not_expose_complement():
    members = [{"trend": [{"year": "2024-25", "total": count(50), "domestic": count(40),
                            "international": count(10, "at_least")}]}]
    assert research.sector_totals(members, "2024-25") == {
        "total": 50, "domestic": None, "international": None}
    members[0]["trend"][0]["international"] = count(10)
    assert research.sector_totals(members, "2024-25") == {
        "total": 50, "domestic": 40, "international": 10}


def test_income_fields_use_verified_classification_title_fallback():
    from types import SimpleNamespace
    site = SimpleNamespace(earn={"quals": {"3": "Certificate"},
        "tables": {"one": {"id": "source", "years_after": 2, "cohort": "2022",
                           "measured": 2024, "cells": {"3": {
                               "28": {"median": 42000, "n": 123, "why": None}}}}}},
        cprog={"cip_titles": {"28": {"en": "Verified field", "fr": "Domaine vérifié"}}})
    group = research.earnings_field_groups(site)[0]
    obs = group["rows"][0]
    assert obs["label"].endswith("28")
    assert obs["value"] == 42000 and obs["sample_count"] == 123
    assert obs["denominator"] is None
