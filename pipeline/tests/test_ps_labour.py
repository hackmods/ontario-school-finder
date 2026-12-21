"""Source reconciliation and release gates for the Tier 4 labour and trades pilot."""
import copy
import json
from pathlib import Path

import pytest

from pipeline import fetch, ps_labour, ps_labour_trades


def test_wage_occupations_outlooks_and_national_projections():
    data = ps_labour.load()
    assert data["noc_edition"] == 2021
    nursing, electrical = data["occupations"][:2]
    assert len(data["occupations"]) == 12
    assert nursing["noc"] == "32101"
    assert electrical["noc"] == "72200"
    assert nursing["regions"][1]["median"] == 33
    assert electrical["regions"][1]["median"] == 35
    assert nursing["regions"][1]["outlook"] == "Good"
    assert electrical["regions"][1]["outlook"] == "Moderate"
    assert nursing["projection"]["openings"] == 24300
    assert electrical["projection"]["openings"] == 59000
    assert electrical["projection"]["seekers"] == 44900
    assert data["sources"]["cops"]["period"] == "2026-2035"
    assert data["sources"]["outlook"]["period"] == "2025-2027"
    for item in data["occupations"]:
        assert len(item["regions"]) == 13
        rows = {row["region"]: row for row in item["regions"]}
        assert rows["ER00"]["outlook"] is None
        assert rows["ER35"]["period"] == "2024-2025"
        assert len([row for row in rows.values() if row["outlook"]]) == 12
    psw = next(o for o in data["occupations"] if o["noc"] == "33102")
    assert psw["regions"][1]["median"] == 25 and psw["regions"][1]["outlook"] == "Good"
    london = next(row for row in electrical["regions"] if row["region"] == "ER3560")
    assert all(london[key] is None for key in ("low", "median", "high", "period"))
    assert london["outlook"] == "Moderate"
    assert london["comment"] and london["comment_fr"]


def test_snapshot_rejects_edition_or_geography_drift(tmp_path):
    original = ps_labour.load()
    for mutator in (
        lambda d: d.update(noc_edition=2016),
        lambda d: d["occupations"][0]["regions"].pop(),
        lambda d: d["occupations"][0]["regions"][1].update(name="Quebec"),
        lambda d: d["occupations"][0]["regions"][1].update(low=1000),
        lambda d: d["occupations"][0]["projection"].update(condition="new code"),
    ):
        data = copy.deepcopy(original)
        mutator(data)
        path = tmp_path / "snapshot.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        with pytest.raises(fetch.SchemaChanged):
            ps_labour.load(path)


def test_history_reconciles_with_existing_rais_build():
    data = ps_labour_trades.load()
    assert len(data["series"]) == 26
    assert data["years"] == [str(year) for year in range(2020, 2026)]
    assert data["series"][0]["rows"][-1]["registrations"] == 122346
    assert data["series"][0]["rows"][-1]["certifications"] == 7854
    electricians = next(row for row in data["series"] if row["id"] == 6)
    assert electricians["rows"][-1]["registrations"] == 23883
    assert electricians["rows"][-1]["certifications"] == 1839
    path = Path("site/data/apprenticeships.json")
    if path.exists():
        snapshot = json.loads(path.read_text(encoding="utf-8"))
        if snapshot["year"] in data["years"]:
            source = {"total": snapshot["total"], **{str(row["id"]): row for row in snapshot["trades"]}}
            for row in data["series"]:
                expected = source["total" if row["id"] == 1 else str(row["id"])]
                actual = next(r for r in row["rows"] if r["year"] == snapshot["year"])
                assert actual["registrations"] == expected["registrations"]
                assert actual["certifications"] == expected["certifications"]


def test_history_rejects_non_rounded_or_missing_reason(tmp_path):
    data = ps_labour_trades.load()
    path = tmp_path / "trades.json"
    target = data["series"][0]["rows"][0]
    for bad in (4, -3, None):
        target["registrations"] = bad
        path.write_text(json.dumps(data), encoding="utf-8")
        with pytest.raises(fetch.SchemaChanged):
            ps_labour_trades.load(path)


def test_publisher_header_change(tmp_path):
    path = tmp_path / "wages.csv"
    path.write_text("NOC,Region,Median\n32101,Ontario,32\n", encoding="utf-8")
    with pytest.raises(fetch.SchemaChanged, match="headers"):
        ps_labour.parse_wages(path)
    with pytest.raises(fetch.SchemaChanged, match="header"):
        ps_labour.parse_cops(path)
