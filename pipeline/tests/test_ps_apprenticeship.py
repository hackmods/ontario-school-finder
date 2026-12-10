"""Ontario apprenticeships (pipeline/ps_apprenticeship.py): the build stops when Statistics Canada's table changes shape, a member id means
something else, or the two tables describe different years; suppressed cells stay None with the reason (never 0)."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

import pytest

from pipeline import fetch, ps_apprenticeship as pa, sources
from pipeline import ps_statcan as sc

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "site" / "data" / "apprenticeships.json"
REG, CERT = sources.STATCAN_RAIS_RESOURCES


def _row(res, mid, value="1200", status="", ref="2024", geo=7, uom="Number", name=None):
    labels = [x if x is not None else (name or res["members"][mid]) for x in res["fixed"]]
    coord = ".".join(map(str, [geo, 1, 1, mid] + [1] * (len(res["dims"]) - 3)))
    return [ref, "Ontario", "2021A000235", *labels, uom, "223", "units", "0", "v1", coord, value, status, "", "", "0"]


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
    for res in (REG, CERT):
        t = pa.parse(_csv(res, _all(res)), res)
        assert t["year"] == "2024"
        assert {r["id"]: r["name"] for r in t["rows"]} == sources.RAIS_TRADES
        assert all(r["value"] == 1200 and r["why"] is None for r in t["rows"])


def test_a_suppressed_cell_is_none_with_its_reason_never_zero():
    rows = _all(CERT, {18: {"value": "", "status": ".."}, 5: {"value": "", "status": "x"}, 3: {"value": "", "status": "F"}})
    t = {r["id"]: r for r in pa.parse(_csv(CERT, rows), CERT)["rows"]}
    assert t[18]["value"] is None and t[18]["why"] == "not_available"
    assert t[5]["value"] is None and t[5]["why"] == "suppressed"
    assert t[3]["value"] is None and t[3]["why"] == "unreliable"


def test_a_changed_header_stops_the_build():
    head = sc.LEAD + ["Age", "Sex", "Trade", "Statistics"] + sc.TAIL
    with pytest.raises(fetch.SchemaChanged, match="columns changed"):
        pa.parse(_csv(CERT, _all(CERT), head=head), CERT)


def test_a_member_that_means_something_else_stops_the_build():
    rows = _all(REG)
    rows[1][5] = "Welders"  # member 2 is now called something else
    with pytest.raises(fetch.SchemaChanged, match="Automotive service"):
        pa.parse(_csv(REG, rows), REG)


def test_another_province_a_missing_member_a_changed_filter_and_two_years_stop_the_build():
    with pytest.raises(fetch.SchemaChanged, match="Ontario"):
        pa.parse(_csv(CERT, [_row(CERT, 1, geo=6)] + _all(CERT)[1:]), CERT)
    with pytest.raises(fetch.SchemaChanged, match="expected members"):
        pa.parse(_csv(CERT, _all(CERT)[:-1]), CERT)
    with pytest.raises(fetch.SchemaChanged, match="one calendar year"):
        pa.parse(_csv(CERT, [_row(CERT, 1, ref="2023")] + _all(CERT)[1:]), CERT)
    rows = _all(REG)
    rows[0][6] = "New registration during the reporting period"  # not the total of the registration status
    with pytest.raises(fetch.SchemaChanged, match="registration status"):
        pa.parse(_csv(REG, rows), REG)


def test_a_unit_that_is_not_a_count_stops_the_build():
    with pytest.raises(fetch.SchemaChanged, match="counts"):
        pa.parse(_csv(CERT, _all(CERT, {1: {"uom": "Percent"}})), CERT)


def test_the_two_tables_must_describe_the_same_year(monkeypatch):
    texts = {REG["id"]: _csv(REG, _all(REG)), CERT["id"]: _csv(CERT, _all(CERT, {m: {"ref": "2023"} for m in CERT["members"]}))}

    class P:
        def __init__(self, t):
            self.t = t

        def read_text(self, encoding=None):
            return self.t

    monkeypatch.setattr(fetch, "download", lambda sid, url, expect: P(texts[sid]))
    with pytest.raises(fetch.SchemaChanged, match="both tables"):
        pa.build(log=lambda *_: None)


def test_a_built_result_keeps_none_and_statistics_canadas_order(monkeypatch):
    texts = {REG["id"]: _csv(REG, _all(REG)), CERT["id"]: _csv(CERT, _all(CERT, {18: {"value": "", "status": ".."}}))}

    class P:
        def __init__(self, t):
            self.t = t

        def read_text(self, encoding=None):
            return self.t

    monkeypatch.setattr(fetch, "download", lambda sid, url, expect: P(texts[sid]))
    d = pa.build(log=lambda *_: None)
    assert d["year"] == "2024" and d["total"]["registrations"] == 1200
    assert [t["id"] for t in d["trades"]] == list(range(2, 27))
    oil = next(t for t in d["trades"] if t["id"] == 18)
    assert oil["certifications"] is None and oil["certifications_why"] == "not_available" and oil["registrations"] == 1200


def test_every_resource_names_its_members():
    assert len({r["id"] for r in sources.STATCAN_RAIS_RESOURCES}) == 2
    for res in sources.STATCAN_RAIS_RESOURCES:
        assert res["members"][1] == "Total major trade groups" and res["dims"][res["trade_dim"]] == "Major trade groups"
        assert len(res["fixed"]) == len(res["dims"])


@pytest.mark.skipif(not OUT.exists(), reason="needs a built site/data/apprenticeships.json")
def test_the_built_file_has_totals_and_no_zero():
    d = json.loads(OUT.read_text(encoding="utf-8"))
    assert d["total"]["registrations"] and d["total"]["certifications"]
    assert len(d["trades"]) == 25
    for t in d["trades"]:
        for k in ("registrations", "certifications"):
            assert t[k] is None or t[k] > 0 or t[k + "_why"] is None
            if t[k] is None:
                assert t[k + "_why"]
