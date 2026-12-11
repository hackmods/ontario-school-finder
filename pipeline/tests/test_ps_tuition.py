"""Ontario tuition averages (pipeline/ps_tuition.py): the build stops when Statistics Canada's table changes shape, a member id means
something else, or two tables disagree; suppressed cells stay None with the reason (never 0)."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

import pytest

from pipeline import fetch, ps_tuition as pt, sources
from pipeline import ps_statcan as sc

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "site" / "data" / "tuition.json"
LEVELS = sources.STATCAN_TUITION_RESOURCES[0]
FIELDS = sources.STATCAN_TUITION_RESOURCES[1]


def _row(res, mid, value="9306", status="", ref="2026/2027", geo=7, uom="Current dollars", name=None):
    name = name or res["members"][mid]
    return [ref, "Ontario", "2021A000235", name, uom, "75", "units", "0", "v1", f"{geo}.{mid}", value, status, "", "", "0"]


def _csv(res, rows, head=None):
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(head or sc.LEAD + res["dims"] + sc.TAIL)
    for r in rows:
        w.writerow(r)
    return "﻿" + out.getvalue() + "\n\n"


def _all(res, over=None):
    over = over or {}
    return [_row(res, m, **over.get(m, {})) for m in res["members"]]


def test_a_good_table_is_read_by_member_id():
    t = pt.parse(_csv(LEVELS, _all(LEVELS)), LEVELS)
    assert t["year"] == "2026/2027"
    assert {r["id"]: r["name"] for r in t["rows"]} == sources.TUITION_LEVELS
    assert all(r["value"] == 9306 and r["why"] is None for r in t["rows"])


def test_a_suppressed_cell_is_none_with_its_reason_never_zero():
    rows = _all(FIELDS, {15: {"value": "", "status": "x"}, 5: {"value": "", "status": ".."}, 3: {"value": "", "status": "F"}})
    t = {r["id"]: r for r in pt.parse(_csv(FIELDS, rows), FIELDS)["rows"]}
    assert t[15]["value"] is None and t[15]["why"] == "suppressed"
    assert t[5]["value"] is None and t[5]["why"] == "not_available"
    assert t[3]["value"] is None and t[3]["why"] == "unreliable"


def test_a_changed_header_stops_the_build():
    head = sc.LEAD + ["Level"] + sc.TAIL
    with pytest.raises(fetch.SchemaChanged, match="columns changed"):
        pt.parse(_csv(LEVELS, _all(LEVELS), head=head), LEVELS)


def test_a_member_that_means_something_else_stops_the_build():
    rows = _all(LEVELS)
    rows[0][3] = "Canadian graduate"  # member 1 is now called something else
    with pytest.raises(fetch.SchemaChanged, match="Canadian undergraduate"):
        pt.parse(_csv(LEVELS, rows), LEVELS)


def test_another_province_a_missing_member_and_two_years_stop_the_build():
    with pytest.raises(fetch.SchemaChanged, match="Ontario"):
        pt.parse(_csv(LEVELS, [_row(LEVELS, 1, geo=6)] + _all(LEVELS)[1:]), LEVELS)
    with pytest.raises(fetch.SchemaChanged, match="expected members"):
        pt.parse(_csv(LEVELS, _all(LEVELS)[:-1]), LEVELS)
    with pytest.raises(fetch.SchemaChanged, match="one academic year"):
        pt.parse(_csv(LEVELS, [_row(LEVELS, 1, ref="2025/2026")] + _all(LEVELS)[1:]), LEVELS)


def test_a_unit_that_is_not_current_dollars_stops_the_build():
    with pytest.raises(fetch.SchemaChanged, match="current dollars"):
        pt.parse(_csv(LEVELS, _all(LEVELS, {1: {"uom": "Constant 2020 dollars"}})), LEVELS)


def test_every_resource_names_its_total_and_members():
    for res in sources.STATCAN_TUITION_RESOURCES[1:]:
        assert res["members"][res["total"]] == "Total, field of study"
        assert res["level"] in sources.TUITION_LEVELS
    assert len({r["id"] for r in sources.STATCAN_TUITION_RESOURCES}) == 5


def test_two_tables_that_disagree_stop_the_build(monkeypatch):
    texts = {}
    for res in sources.STATCAN_TUITION_RESOURCES:
        over = {res["total"]: {"value": "9999"}} if res["key"] == "can_ug" else {}
        texts[res["id"]] = _csv(res, _all(res, over)) if res["key"] != "levels" else _csv(res, _all(res))

    class P:
        def __init__(self, t):
            self.t = t

        def read_text(self, encoding=None):
            return self.t

    monkeypatch.setattr(fetch, "download", lambda sid, url, expect: P(texts[sid]))
    with pytest.raises(fetch.SchemaChanged, match="to equal"):
        pt.build(log=lambda *_: None)


@pytest.mark.skipif(not OUT.exists(), reason="needs a built site/data/tuition.json")
def test_the_built_file_has_the_four_averages_and_no_zero():
    d = json.loads(OUT.read_text(encoding="utf-8"))
    assert [x["key"] for x in d["levels"]] == ["can_ug", "can_grad", "intl_ug", "intl_grad"]
    assert d["dollars"] == "current dollars" and d["year"].count("/") == 1
    assert all(x["value"] is None or x["value"] > 0 for x in d["levels"])
    assert all(r["value"] is None or r["value"] > 0 for rows in d["fields"].values() for r in rows)
