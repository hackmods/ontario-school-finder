"""Keep sector boundaries and historical references intact."""
from copy import deepcopy

import pytest
from pipeline import career_paths as cp, sector_history as history


def test_archive_reconciles_to_report():
    d = history.load()
    assert len({c["college"] for c in d["campuses"]}) == 354
    assert len({c["id"] for c in d["campuses"]}) == 485
    assert all(set(c) == {"college", "id", "name", "campus", "city"} for c in d["campuses"])
    assert [round(r * 100, 1) for r in d["rates"]] == [76.0, 73.8, 53.6, 78.1, 93.8, 7.4]
    assert len(d["programs"]) == 37
    assert {p["id"] for p in d["programs"]} == set(cp.INSTITUTES)


def test_ambiguity_and_unknowns_fail_closed():
    d = history.load()
    for mutate in (
        lambda data: data["campuses"].append(data["campuses"][0]),
        lambda data: data["programs"][0].update(id="unverified"),
        lambda data: data["rates"].__setitem__(0, "SS"),
        lambda data: data.update(year=2026),
    ):
        bad = deepcopy(d)
        mutate(bad)
        with pytest.raises(ValueError):
            history.validate(bad)


def test_observations_do_not_impute_or_reverse():
    checks = cp.evidence("observed", cp.ASSOCIATIONS)
    assert set(checks) == {("51.3901", "observed"), ("46.0302", "observed")}
    assert cp.OBSERVED["46.0302"] == {"men": 49.8, "women": None, "noc": "72200"}
    assert cp.OBSERVED["51.3901"] == {"men": 60.0, "women": 61.1, "noc": "32101"}
