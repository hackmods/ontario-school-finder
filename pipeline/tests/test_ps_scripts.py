"""The reprocessing scripts for colleges and universities (scripts/ps_*.py) still fit the pipeline they read."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import ps_clear_cache  # noqa: E402
import ps_inspect  # noqa: E402
import ps_statcan_members  # noqa: E402
from pipeline import sources  # noqa: E402


@pytest.mark.parametrize("name, iid", [
    ("Toronto Metropolitan University (formerly Ryerson University)", "toronto-metropolitan-university"),
    ("University Of Toronto ", "university-of-toronto"),
    ("Ontario College of Art and Design University", "ocad-university"),
    ("UNIVERSITY OF ONTARIO INSTITUTE OF TECHNOLOGY", "ontario-tech-university"),
    ("University of Western Ontario - Including medical and dental", "western-university"),
    ("Sunnybrook Health Sciences Centre", None),
])
def test_names_match_through_every_name_the_records_hold(name, iid):
    assert ps_inspect.match(name, ps_inspect.name_index()) == iid


def test_every_cache_group_names_a_real_dataset():
    known = {r["dataset"] for r in ps_inspect.ps_resources()}
    for group, datasets in ps_clear_cache.GROUPS.items():
        assert datasets <= known, group
    assert set().union(*ps_clear_cache.GROUPS.values()) == known  # every post-secondary download can be cleared


def test_member_lists_read_back_from_the_source_urls():
    for res in sources.STATCAN_PS_RESOURCES:
        members = ps_statcan_members._requested(res["url"])
        assert len(members) == len(res["dims"]) + 1  # the geography dimension, then each named one
        inst = members[res["label_dim"]]
        if res.get("ontario"):
            assert res["ontario"] in inst
