"""Transitions to postsecondary education (pipeline/transitions.py): the file is read exactly, a changed column stops
the build, and a suppressed value is None, never 0."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from pipeline import fetch, transitions as tr

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "site" / "data" / "transitions.json"

PROV = """Cohort|Postsecondary Entry Within 7 Years of Starting Grade 9|Number of Students|Percentage of Students
2016-2017|University Entry| 62,645 |44.8%
2016-2017|College Entry| 36,165 |25.9%
2016-2017|Apprenticeship Entry| * |*
"""


def test_counts_and_shares_are_read_exactly_and_a_suppressed_value_is_none():
    t = tr.parse(PROV, False, "t")
    assert t["2016-17"]["university"] == {"n": 62645, "pct": 44.8}
    assert t["2016-17"]["apprenticeship"] == {"n": None, "pct": None}


def test_a_changed_column_or_label_stops_the_build():
    with pytest.raises(fetch.SchemaChanged):
        tr.parse(PROV.replace("Number of Students", "Students"), False, "t")
    with pytest.raises(fetch.SchemaChanged):
        tr.parse(PROV.replace("College Entry", "College"), False, "t")
    with pytest.raises(fetch.SchemaChanged):
        tr.parse(PROV.replace("44.8%", "0.448"), False, "t")
    with pytest.raises(fetch.SchemaChanged):
        tr.parse("Region|" + PROV.splitlines()[0] + "\nAtlantic Region|2016-2017|University Entry|10|1.0%\n", True, "t")


@pytest.mark.skipif(not OUT.exists(), reason="site/data/transitions.json not built")
def test_the_built_figures_add_up_and_name_their_sources():
    d = json.loads(OUT.read_text(encoding="utf-8"))
    src = json.loads((ROOT / "site" / "data" / "sources.json").read_text(encoding="utf-8"))
    assert set(d["source_ids"]) <= set(src)
    last = d["cohorts"][-1]["measures"]
    assert d["latest"] == d["cohorts"][-1]["cohort"]
    # the parts add up to the total (each is rounded to the nearest 5 by the Ministry)
    parts = sum(last[k]["n"] for k in ("university", "college", "apprenticeship", "other"))
    assert abs(parts - last["total"]["n"]) <= 20
    assert abs(last["total"]["pct"] + last["none"]["pct"] - 100) < 0.2
    assert [r["region"] for r in d["regions"]] == tr.REGIONS
