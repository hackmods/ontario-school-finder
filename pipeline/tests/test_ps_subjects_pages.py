"""The links and search names behind the university subject pages (site/ps_subjects_pages.py)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "site"))
import ps_subjects_pages as pages  # noqa: E402


def cell(n):
    return {"n": n, "note": None if n else "suppressed"}


@pytest.fixture
def subjects(monkeypatch):
    data = {"subjects": {
        "14.0801": {"n_universities": 2, "rows": [{"id": "a", "undergraduate": cell(20), "graduate": None},
                                                  {"id": "b", "undergraduate": None, "graduate": cell(30)}]},
        # only b has a published count, and it isn't the first row
        "14.0899": {"n_universities": 1, "rows": [{"id": "a", "undergraduate": cell(None), "graduate": None},
                                                  {"id": "b", "undergraduate": cell(None), "graduate": cell(12)}]}}}
    monkeypatch.setattr(pages, "load", lambda: data)


def test_a_subject_links_to_its_page_or_to_the_one_university_with_a_count(subjects):
    assert pages.subject_href("14.0801") == "/postsecondary/universities/subjects/14-0801/"
    assert pages.subject_href("14.0899") == "/university/b/#study"


def test_a_link_under_a_university_never_opens_another_universitys_profile(subjects):
    assert pages.subject_href("14.0899", "a") == "/university/a/#study"
    assert pages.subject_href("14.0801", "a") == "/postsecondary/universities/subjects/14-0801/"


def test_titles_sort_without_accents():
    assert sorted(["Études", "Eau", "Œuvres", "Zoologie", "Odontologie"], key=pages.az) == ["Eau", "Études", "Odontologie", "Œuvres", "Zoologie"]


def test_campus_search_names_are_open_affiliates_that_add_a_name():
    def campus(name, **over):
        return {"name": name, "kind": "campus", "affiliated": True, "status": "open", "city": "London", **over}

    inst = {"name": "Western University", "name_fr": None, "legal_name": "The University of Western Ontario", "aliases": ["UWO"],
            "campuses": [campus("Huron University College"), campus("Brescia University College", status="ended"),
                         campus("Western University"), campus("LONDON"), campus("UWO"), campus("Downtown", affiliated=False),
                         campus("Nursing at a college", kind="at-other-institution", affiliated=False)]}
    assert pages.campus_names(inst) == ["Huron University College"]


def test_a_campus_is_found_by_its_short_name_and_shown_by_its_full_one():
    def campus(name, **over):
        return {"name": name, "kind": "campus", "affiliated": False, "status": "open", "city": "Toronto", **over}

    inst = {"name": "University of Toronto", "name_fr": None, "legal_name": None, "aliases": [],
            "campuses": [campus("University of Toronto Scarborough (formerly Scarborough College)", short_name="UTSC"), campus("St. George"),
                         campus("Old campus", short_name="OLD", status="ended")]}
    assert pages.campus_short_names(inst) == [["UTSC", "University of Toronto Scarborough"]]
    assert pages.campus_names(inst) == []  # not an affiliated college


def test_a_field_missing_from_the_subjects_file_keeps_its_cards_without_levels(monkeypatch):
    """Series 53 (college preparation) has a field page, but pipeline/ps_subjects.py leaves it out."""
    monkeypatch.setattr(pages, "load", lambda: {"subjects": {}, "residencies": {}, "fields": {}})
    site = type("Site", (), {"ps": {}})()
    group = {"code": "53", "title": "College preparation", "terms": [], "members": [{"inst": {"id": "a"}}]}
    pages.extend_fields(site, [group])
    assert group["members"][0]["levels"] == group["levels"] == group["subjects"] == group["specialties"] == []
    assert group["start"] == "" and not group["residency"]
