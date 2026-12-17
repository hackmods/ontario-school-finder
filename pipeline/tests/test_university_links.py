"""Official academic resources must keep their independent review and scope."""
from datetime import date
import json

import pytest

from pipeline import postsecondary as ps


def test_institution_links_have_two_readers_and_match_the_official_domain():
    records = json.loads(ps.RECORDS.read_text(encoding="utf-8"))
    for inst in records["institutions"]:
        assert not ps._university_link_problems(inst, date.today().isoformat())
        if inst["type"] == "university":
            assert inst["admissions_url"] and inst["academic_resource"]


@pytest.mark.parametrize("change", [
    {"checked_by": "First"}, {"checked_by": None}, {"checked_on": "2026-12-10"},
    {"kind": "intake"}, {"url": "https://baduni.ca/calendar"}, {"url": "http://uni.ca/"},
])
def test_unverified_or_unrelated_resources_are_rejected(change):
    link = dict(url="https://study.uni.ca/", kind="calendar", read="2026-12-15",
                checked_on="2026-12-16", read_by="First", checked_by="Second")
    inst = dict(id="uni", type="university", website="https://www.uni.ca/", academic_resource=link)
    assert not ps._university_link_problems(inst, "2026-12-16")
    link.update(change)
    assert ps._university_link_problems(inst, "2026-12-16")


def test_college_admissions_must_match_the_reviewed_official_link():
    url = "https://www.example.ca/apply/"
    link = dict(url=url, read="2026-12-15", checked_on="2026-12-16", read_by="First", checked_by="Second")
    inst = dict(id="college", type="college", website="https://example.ca/", admissions_source=link, admissions_url=url)
    assert not ps._university_link_problems(inst, "2026-12-16")
    for change in (dict(admissions_url="https://example.ca/"), dict(website="https://other.ca/"),
                   dict(admissions_source=dict(link, checked_by="First")), dict(academic_resource=link)):
        assert ps._university_link_problems(dict(inst, **change), "2026-12-16")
