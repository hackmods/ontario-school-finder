"""Validate supplementary methodology entries against the existing metadata contract."""
from pathlib import Path
import copy
import json
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "site"))
import ps_methodology  # noqa: E402

have_data = pytest.mark.skipif(not (ROOT / "site" / "data" / "meta.json").exists(), reason="no built data")


def _read(name):
    return json.loads((ROOT / "site" / "data" / name).read_text(encoding="utf-8"))


@have_data
def test_supplementary_methodology_preserves_prior_registry():
    meta, sources = _read("meta.json"), _read("sources.json")
    old_meta, old_sources = copy.deepcopy(meta), copy.deepcopy(sources)
    ps_methodology.augment(meta, sources)
    assert all(meta["datasets"][k] == v for k, v in old_meta["datasets"].items())
    assert all(sources[k] == v for k, v in old_sources.items())
    new_datasets = set(meta["datasets"]) - set(old_meta["datasets"])
    assert new_datasets == {
        "esdc_wages", "esdc_outlook", "esdc_cops", "statcan_field_occupation",
        "indigenous_in_demand", "career_college_kpi",
    }
    assert len({row["brief_no"] for row in meta["datasets"].values()}) == len(meta["datasets"])
    new_sources = set(sources) - set(old_sources)
    assert new_sources == {
        "esdc-wages", "esdc-outlook", "esdc-cops", "statcan-field-occupation",
        "indigenous-in-demand", "career-college-kpi", "statcan-37100219-history",
        "statcan-37100220-history",
    }
    for key in new_sources:
        source = sources[key]
        assert source["dataset"] in meta["datasets"]
        assert source["licence_status"] == "open"
        assert source["retrieved"] == "2026-12-18"
        assert source["url"].startswith("https://")
        assert source["licence_url"].startswith("https://")
    assert sources["statcan-37100219-history"]["year"] == "2020-2025"
    assert sources["esdc-cops"]["year"] == "2026-2035"
    assert sources["career-college-kpi"]["historical"]
    current = copy.deepcopy((meta, sources))
    ps_methodology.augment(meta, sources)
    assert (meta, sources) == current


@have_data
def test_conflicting_registry_fails_closed():
    meta, sources = _read("meta.json"), _read("sources.json")
    meta["datasets"]["esdc_wages"] = {"brief_no": 999}
    with pytest.raises(ValueError, match="Conflicting"):
        ps_methodology.augment(meta, sources)
