"""Earnings of Ontario graduates (pipeline/ps_earnings.py): the build stops when Statistics Canada's table changes shape or a member
id means something else, suppressed medians stay None (never 0), and the joins to colleges and universities say what they are."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from pipeline import fetch, ps_earnings as pe, sources
from pipeline import ps_statcan as sc

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "site" / "data" / "earnings.json"
RES = sources.STATCAN_EARNINGS_RESOURCES[0]
DIMS = sources.EARNINGS_DIMS
FIELD = {"engineering": ("14", 41, "Engineering [14]")}


def _row(qual=7, field=41, char=4, stat=2, value="81000", status="", ref="2022", geo=7, labels=None):
    code = next((c for c, (m, _n) in sources.EARNINGS_FIELDS.items() if m == field), None)
    lab = labels or [sources.EARNINGS_QUALS[qual], f"{sources.EARNINGS_FIELDS[code][1]} [{int(code)}]" if code else "Total, field of study", "Total, gender", "15 to 64 years ",
                     "Canadian and international students", "Graduates reporting employment income", "Median employment income" if stat == 2 else "Number of graduates"]
    coord = f"{geo}.{qual}.{field}.1.1.1.{char}.{stat}"
    return [ref, "Ontario", "2021A000235"] + lab + ["x", "1", "units", "0", "v1", coord, value, status, "", "", "0"]


def _csv(rows, head=None):
    import csv
    import io
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(head or sc.LEAD + DIMS + sc.TAIL)
    for r in rows:
        w.writerow(r)
    return "﻿" + out.getvalue() + "\n\n"


def test_a_good_table_is_read_by_qualification_and_field():
    t = pe.parse(_csv([_row(), _row(stat=1, value="6530"), _row(qual=4, field=1, value="46200")]), RES)
    assert t["cohort"] == "2022"
    assert t["cells"][7]["14"] == {"n": 6530, "median": 81000, "why": None}
    assert t["cells"][4]["total"]["median"] == 46200


def test_suppressed_is_none_never_zero():
    t = pe.parse(_csv([_row(value="", status="x"), _row(qual=9, value="", status="..")]), RES)
    c = t["cells"][7]["14"]
    assert c["median"] is None and c["why"] == "suppressed"
    assert t["cells"][9]["14"]["median"] is None and t["cells"][9]["14"]["why"] == "not_available"


def test_a_changed_header_stops_the_build():
    head = sc.LEAD + DIMS[:-1] + ["Graduate numbers"] + sc.TAIL
    with pytest.raises(fetch.SchemaChanged, match="columns changed"):
        pe.parse(_csv([_row()], head=head), RES)


def test_a_member_that_means_something_else_stops_the_build():
    bad_qual = _row(labels=["Undergraduate certificate", "Engineering [14]", "Total, gender", "15 to 64 years", "Canadian and international students",
                            "Graduates reporting employment income", "Median employment income"])
    with pytest.raises(fetch.SchemaChanged, match="educational qualification"):
        pe.parse(_csv([bad_qual]), RES)
    bad_field = _row(labels=["Undergraduate degree", "Physical sciences [40]", "Total, gender", "15 to 64 years", "Canadian and international students",
                             "Graduates reporting employment income", "Median employment income"])
    with pytest.raises(fetch.SchemaChanged, match="field of study"):
        pe.parse(_csv([bad_field]), RES)
    wrong_pop = _row(labels=["Undergraduate degree", "Engineering [14]", "Man", "15 to 64 years", "Canadian and international students",
                             "Graduates reporting employment income", "Median employment income"])
    with pytest.raises(fetch.SchemaChanged, match="Total, gender"):
        pe.parse(_csv([wrong_pop]), RES)
    with pytest.raises(fetch.SchemaChanged, match="Ontario"):
        pe.parse(_csv([_row(geo=6)]), RES)


def test_two_graduating_classes_in_one_file_stop_the_build():
    with pytest.raises(fetch.SchemaChanged, match="one graduating class"):
        pe.parse(_csv([_row(ref="2021"), _row(ref="2022")]), RES)


def test_every_field_member_is_distinct_and_named_after_its_series():
    ids = [m for m, _n in sources.EARNINGS_FIELDS.values()]
    assert len(ids) == len(set(ids))
    assert all(isinstance(c, str) and len(c) == 2 and c.isdigit() for c in sources.EARNINGS_FIELDS)
    assert set(sources.EARNINGS_FIELDS) >= {"11", "14", "51", "52"}


def test_a_college_line_takes_its_three_largest_fields_and_the_credential_most_common_in_each():
    def prog(cip, cred):
        return {"cip": cip + ".0101", "credential": cred, "non_credit": False}
    programs = ([prog("52", "Diploma")] * 5 + [prog("52", "Advanced Diploma")] * 2 + [prog("15", "Advanced Diploma")] * 4 + [prog("51", "Certificate")] * 3
                + [prog("11", "Diploma")] * 1 + [prog("36", "Certificate")] * 9)  # 36 is not a series the table reports: skipped, not guessed
    cell = {"median": 50000, "why": None, "n": 10}
    data = {"tables": {"two": {"cells": {"4": {"52": cell, "15": cell}, "3": {"51": cell}}}}}
    titles = {k: {"en": f"T{k}", "fr": f"F{k}"} for k in ("52", "15", "51", "11", "36")}
    e = pe.for_college(data, programs, titles)
    assert [x["code"] for x in e["lines"]] == ["52", "15", "51"]  # by count of programs, then code
    assert [x["qual"] for x in e["lines"]] == [4, 4, 3]  # diploma is the most common in 52; advanced diploma pairs with diploma
    assert e["skipped"] == ["36"] and e["basis"] == "programs"
    assert e["lines"][2]["median"] == 50000


def _college(counts):
    cell = {"median": 50000, "why": None, "n": 10}
    data = {"tables": {"two": {"cells": {q: {"51": cell} for q in ("3", "4", "5", "7", "11")}}}}
    programs = [{"cip": "51.0101", "credential": c, "non_credit": False} for c, n in counts.items() for _ in range(n)]
    return pe.for_college(data, programs, {"51": {"en": "Health", "fr": "Santé"}})["lines"][0]


def test_diplomas_and_advanced_diplomas_are_counted_as_the_one_category_they_share():
    line = _college({"Certificate": 11, "Diploma": 7, "Advanced Diploma": 6})  # Cambrian's health programs
    assert (line["qual"], line["credential_programs"]) == (4, 13)
    assert _college({"Certificate": 14, "Diploma": 7, "Advanced Diploma": 6})["qual"] == 3


def test_a_tie_goes_to_the_lower_category_whatever_the_order_of_the_list():
    for counts in ({"Graduate Certificate": 5, "Diploma": 3, "Advanced Diploma": 2}, {"Diploma": 3, "Advanced Diploma": 2, "Graduate Certificate": 5}):
        assert _college(counts)["qual"] == 4


PROGRAMS = ROOT / "site" / "data" / "college-programs.json"
PS = ROOT / "site" / "data" / "post-secondary.json"


@pytest.mark.skipif(not (PROGRAMS.exists() and PS.exists()), reason="needs built site/data")
def test_every_built_college_line_shows_its_most_common_category():
    colleges = json.loads(PROGRAMS.read_text(encoding="utf-8"))["colleges"]
    built = {i["id"]: i for i in json.loads(PS.read_text(encoding="utf-8"))["institutions"]}
    category = {"Certificate": 3, "Diploma": 4, "Advanced Diploma": 4, "Graduate Certificate": 5, "Bachelor's degree (Baccalaureate)": 7, "Master's degree": 11}
    checked = 0
    for iid, rows in colleges.items():
        for line in (built[iid].get("earnings") or {"lines": []})["lines"]:
            have = [category[r["credential"]] for r in rows if not r["non_credit"] and r["cip"][:2] == line["code"]]
            most = max(have.count(q) for q in have)
            assert line["qual"] == min(q for q in have if have.count(q) == most), (iid, line["code"])
            assert line["credential_programs"] == most
            checked += 1
    assert checked >= 60
    cambrian = {x["code"]: x["qual"] for x in built["cambrian-college"]["earnings"]["lines"]}
    assert cambrian["51"] == 4


def test_a_missing_cell_is_none_with_a_reason_not_zero():
    data = {"tables": {"two": {"cells": {}}}}
    line = pe._line(data, "52", 4, {}, {"en": "B", "fr": "B"})
    assert line["median"] is None and line["why"] == "not_in_table"


@pytest.mark.skipif(not OUT.exists(), reason="needs a built site/data/earnings.json")
def test_the_built_file_has_both_tables_and_no_zero_incomes():
    d = json.loads(OUT.read_text(encoding="utf-8"))
    assert set(d["tables"]) == {"two", "ten"}
    assert d["tables"]["two"]["measured"] == int(d["tables"]["two"]["cohort"]) + 2
    assert d["tables"]["ten"]["measured"] == int(d["tables"]["ten"]["cohort"]) + 10
    n = 0
    for t in d["tables"].values():
        for q in t["cells"].values():
            for c in q.values():
                n += 1
                assert c["median"] is None or c["median"] > 0
                if c["median"] is None:
                    assert c["why"] in ("suppressed", "not_available", "not_applicable", "unreliable", None)
    assert n > 100
