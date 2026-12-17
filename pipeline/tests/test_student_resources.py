"""Guard ownership, purpose and provenance before exposing student resources."""
from datetime import date
import json
from pathlib import Path

import pytest

from pipeline.student_resources import SHARED, reviewed, resources_for

TODAY = date(2026, 12, 17)
SCHOOLS = {"sample": {"type": "university", "website": "https://www.sample.ca/"}}


def resource(**kwargs):
    row = dict(id="sample", kind="accessibility", url="https://help.sample.ca/access/",
               read="2026-12-16", checked_on="2026-12-17", read_by="A", checked_by="B")
    return row | kwargs


def common():
    return [resource(id="common", kind=k, url=f"https://{host}/{'fr' if k.endswith('-fr') else 'en'}/guide/")
            for k, host in SHARED.items()]


def test_separate_fee_source_and_missing_support():
    index = reviewed(common(), SCHOOLS, TODAY)
    assert resources_for({"id": "sample"}, index) == {}
    fee = {"intl_url": "https://sample.ca/fees", "read": "2026-12-11", "checked_on": "2026-12-12"}
    links = resources_for({"id": "sample", "fees": fee}, index)
    assert links["fees"]["url"] == fee["intl_url"]
    assert links["fees"]["checked_on"] == fee["checked_on"]
    assert not index["sample"]


@pytest.mark.parametrize("change", [
    {"checked_by": " a "}, {"read": "2026-12-18"}, {"checked_on": "2026-12-18"},
    {"id": "other"}, {"kind": "cice"}, {"kind": "score"},
    {"url": "http://sample.ca/access"}, {"url": "https://notsample.ca/access"},
    {"url": "https://www.sample.ca/"}, {"url": "https://user@sample.ca/access"},
])
def test_bad_destination_or_review_fails_build(change):
    with pytest.raises(ValueError):
        reviewed(common() + [resource(**change)], SCHOOLS, TODAY)


def test_requires_complete_guides_unique_topics_and_matched_language():
    bad = common()
    bad[0]["url"] = "https://www.canada.ca/fr/guide/"
    for rows in (common()[:-1], bad, common() + [resource(), resource()]):
        with pytest.raises(ValueError):
            reviewed(rows, SCHOOLS, TODAY)


def test_current_snapshot():
    site = Path(__file__).resolve().parents[2] / "site"
    rows = json.loads((site / "post-secondary/student-resources.json").read_text(encoding="utf8"))
    schools = json.loads((site / "post-secondary/institutions.json").read_text(encoding="utf8"))
    result = reviewed(rows, {i["id"]: i for i in schools["institutions"]})
    assert any("technology" in links for links in result.values())
    assert any("cice" in links for links in result.values())
