"""Approval pages: one shared earnings lookup, and links into colleges' own program searches."""
from datetime import date
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace
from urllib.parse import unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "site"))
import i18n
import ps_earnings_view as view
import ps_program_search as search

TODAY = date(2026, 12, 18)
COLLEGES = {"sample": {"type": "college", "website": "https://www.sample.ca/"},
            "uni": {"type": "university", "website": "https://www.uni.ca/"}}


def site(cells):
    return SimpleNamespace(
        earn={"tables": {"two": {"id": "t2", "cohort": "2022", "measured": 2024, "cells": cells}}},
        cprog={"cip_titles": {"51": {"en": "Health", "fr": "Santé"}, "30": {"en": "Multi", "fr": "Multi"}, "52": {"en": "Business", "fr": "Commerce"}}},
        sources={"t2": {"landing": "https://example.org/t2"}}, ps_published=lambda _id: "June 2026",
        EARN_A={q: f"category {q}" for q in range(2, 13)})


def test_approvals_read_their_own_category_and_never_another():
    earnings = view.for_approvals(site({
        "3": {"51": {"median": 39000, "why": None}}, "1": {"51": {"median": 1}, "total": {"median": 2}},
        "4": {"51": {"median": 48000, "why": None}, "total": {"median": 3}, "52": {"median": None, "why": "suppressed"}}}))
    assert earnings["Certificate", "51"]["median"] == 39000
    assert earnings["Diploma", "51"]["median"] == earnings["Advanced Diploma", "51"]["median"] == 48000
    assert earnings["Diploma", "52"]["median"] is None and "too few graduates" in earnings["Diploma", "52"]["note"]
    missing = earnings["Graduate Certificate", "51"]  # the field is in the table, the category isn't
    assert missing["median"] is None and missing["note"] == "Statistics Canada does not publish this figure."
    assert not any(field == "30" for _cred, field in earnings)  # the table doesn't carry the series
    assert ("Micro-credential", "51") not in earnings


def test_profiles_and_approvals_share_the_cell():
    s = site({"4": {"51": {"median": 48000, "why": None}}})
    inst = {"earnings": {"basis": "programs", "skipped": [], "lines": [{"qual": 4, "code": "51", "field": "Health", "field_fr": "Santé", "median": 1, "programs": 9}]}}
    profile = view.profile(s, inst)
    assert profile["lines"][0]["median"] == view.for_approvals(s)["Diploma", "51"]["median"] == 48000
    assert profile["lines"][0]["programs"] == 9
    assert view.profile(s, {"earnings": None}) is None


def test_french_credentials_read_after_titulaires():
    french = {}
    for fragment in (ROOT / "site" / "i18n" / "fr").glob("*.json"):
        french.update(json.loads(fragment.read_text(encoding="utf-8")))
    source = (ROOT / "site" / "generate.py").read_text(encoding="utf-8").partition("EARN_A = {")[2].partition("}")[0]
    labels = re.findall(r'\d+: "([^"]+)"', source)
    assert len(labels) == 11
    for label in labels:
        assert french[label].startswith(("d’un ", "d’une ")), label


@pytest.mark.parametrize("title, words", [
    ("(P-T) Gas Technician 2", "Gas Technician 2"),
    ("(T-P) Conseils financiers", "Conseils financiers"),
    ("Honours Bachelor of Science in Nursing (HBScN)", "Honours Bachelor of Science in Nursing"),
    ("Bachelor of Design (Honours)", "Bachelor of Design"),
    ("Practical Nursing (Ontario College Diploma)", "Practical Nursing"),
    ("Welding Techniques (Certificate) 41407", "Welding Techniques"),
    ("Animation -2D/3D", "Animation 2D/3D"),
    ("Honours Bachelor of Commerce (Digital Marketing)", "Honours Bachelor of Commerce Digital Marketing"),
    ("Pre-Health Sciences Pathway to Certificates and Diplomas", "Pre-Health Sciences Pathway to Certificates and Diplomas"),
    ("911 et répartition en services d'urgence", "911 et répartition en services d'urgence"),
])
def test_a_title_is_cleaned_for_searching_without_losing_words(title, words):
    assert search.clean(title) == words


def test_a_french_site_is_searched_in_french():
    def title(aps, en, fr):
        return search.french_title({"aps_title": aps, "mtcu_title": en, "mtcu_title_fr": fr})
    assert title("Cosmetic Sales", "Cosmetic Sales", "Ventes de produits de beauté") == "Ventes de produits de beauté"
    assert title("Opticien", "Opticianry", "Fabrication et commerce d'instruments d'optique") == "Opticien"
    assert title("Sciences des données appliquées", "Sciences des données appliquées", "Applied Data Science") == "Sciences des données appliquées"
    assert title("Bachelor of Cybersecurity / Baccalauréat en cybersécurité", "Bachelor", "Baccalauréat") == "Baccalauréat en cybersécurité"
    assert title("Cosmetic Sales", "Cosmetic Sales", None) == "Cosmetic Sales"


def row(**kw):
    return dict(id="sample", kind="program", template="https://www.sample.ca/programs?q={q}", template_fr=None, evidence="3 results",
                read="2026-12-18", read_by="A", checked_on="2026-12-18", checked_by="B") | kw


def test_words_are_encoded_the_same_after_a_question_mark_and_a_hash():
    program = {"aps_title": "Arts & Design: l'été #1"}
    for template in ("https://www.sample.ca/programs?q={q}&x=1", "https://www.sample.ca/programs#q={q}&x=1"):
        url = search.link(row(template=template), program, "en")["url"]
        assert url == template.replace("{q}", "Arts%20%26%20Design%3A%20l%27%C3%A9t%C3%A9%20%231")
    french = row(template_fr="https://www.sample.ca/fr/programmes?q={q}")
    assert "/fr/" in search.link(french, program, "fr")["url"] and "/fr/" not in search.link(french, program, "en")["url"]
    assert search.link(None, program, "en") is None


@pytest.mark.parametrize("bad", [
    dict(id="uni"), dict(id="nobody"), dict(kind="page"), dict(evidence=" "), dict(checked_by="a"), dict(checked_on="2026-12-19"),
    dict(template="http://www.sample.ca/?q={q}"), dict(template="https://notsample.ca/?q={q}"), dict(template="https://www.sample.ca/programs"),
    dict(template="https://www.sample.ca/?q={q}&r={q}"), dict(template="https://www.sample.ca/{q}"), dict(template="https://www.sample.ca/?q={q}&utm_source=x"),
    dict(template_fr="https://elsewhere.ca/?q={q}"),
])
def test_an_unsafe_or_unchecked_search_stops_the_build(bad):
    with pytest.raises(ValueError):
        search.reviewed([row(**bad)], COLLEGES, TODAY)


def test_a_college_is_listed_once():
    assert set(search.reviewed([row()], COLLEGES, TODAY)) == {"sample"}
    with pytest.raises(ValueError):
        search.reviewed([row(), row()], COLLEGES, TODAY)


DATA = ROOT / "site" / "data"


@pytest.mark.skipif(not (DATA / "college-programs.json").exists(), reason="needs built site/data")
def test_the_committed_searches_carry_every_title_whole():
    programs = json.loads((DATA / "college-programs.json").read_text(encoding="utf-8"))["colleges"]
    institutions = {i["id"]: i for i in json.loads((DATA / "post-secondary.json").read_text(encoding="utf-8"))["institutions"]}
    rows = search.load(institutions)
    assert len(rows) == 18
    unread = {"george-brown-college", "humber-college", "confederation-college", "college-boreal", "fanshawe-college", "sault-college"}
    assert set(programs) - set(rows) == unread
    for iid, r in rows.items():
        before, after = r["template"].split("{q}")
        for program in programs[iid]:
            url = search.link(r, program, "en")["url"]
            assert url.startswith(before) and url.endswith(after) and url.isascii() and urlsplit(url).scheme == "https"
            words = unquote(url[len(before):len(url) - len(after)])
            assert words and "&" not in url[len(before):len(url) - len(after)]
            assert not set(words) & set("()[]")


def approval_html(**ctx):
    """The approval template's own markup, without the site around it."""
    from jinja2 import DictLoader, ChoiceLoader, Environment, FileSystemLoader
    env = Environment(autoescape=True, trim_blocks=True, lstrip_blocks=True, loader=ChoiceLoader([
        DictLoader({"base.html": "{% block head %}{% endblock %}{% block main %}{% endblock %}", "_ps-trail.html": "", "_ps-save.html": ""}),
        FileSystemLoader(ROOT / "site" / "templates")]))
    env.filters.update(wbr_slash=str, long_date=str, money=lambda v: f"${v:,}")
    env.globals.update(_=lambda text, **kw: i18n.CURRENT(text, **kw), _h=lambda text, **kw: i18n.CURRENT.html(text, **kw), u=str, lang="en")
    program = dict(aps_title="Nursing", aps="1", cip="51.3901", cip_version="2021", credential="Diploma", mtcu="2", approval_id="a", field="Nursing",
                   cred=dict(title="Diploma", path="/c/"), family=dict(title="Health", path="/f/"))
    return env.get_template("ps-approval.html").render(p=program, inst=dict(id="sample", name="Sample", website="https://www.sample.ca/"), intakes=[], source=dict(url="https://example.org", retrieved="2026"),
                                                       program_search=dict(kind="site", url="https://www.sample.ca/?q=Nursing"), **ctx)


def test_an_archived_approval_shows_no_earnings_or_search():
    # the current list has no archived approval, so no built page proves this
    earn = view.for_approvals(site({"4": {"51": {"median": 48000, "why": None}}}))["Diploma", "51"]
    current, archived = approval_html(earn=earn), approval_html(earn=earn, last="June 2026")
    assert "$48,000" in current and "not this program" in current and "data-program-search" in current
    assert "Last listed in June 2026" in archived
    for absent in ("$48,000", "earnings", "data-program-search"):
        assert absent not in archived


def test_the_page_check_catches_a_wrong_or_unlabelled_figure():
    sys.path.insert(0, str(ROOT / "scripts"))
    from check_program_pages import EARNINGS_BADGE, EARNINGS_NOTE, _check_earnings
    cells = {"4": {"51": {"median": 48000}}, "3": {"51": {"median": None}}}
    row = {"credential": "Diploma", "cip": "51.3901"}

    def problems(html, row=row, retired=False):
        errors = []
        _check_earnings(errors, "/x/", html, row, retired, cells, {})
        return len(errors)

    def block(amount="$48,000", badge=EARNINGS_BADGE, note=EARNINGS_NOTE["4"]):
        return f'<div data-outcome="earnings">{badge}<strong class="tnum big">{amount}</strong>{note}</div>'
    assert problems(block()) == 0
    for bad in (block(amount="$41,200"), block(badge=""), block(note=""), ""):
        assert problems(bad), bad
    assert problems(block(), retired=True)
    assert problems(block(), row={"credential": "Micro-credential", "cip": "51.3901"})
    assert problems(block(), row={"credential": "Diploma", "cip": "30.0101"})  # the table doesn't carry the field
    assert problems(block(), row={"credential": "Certificate", "cip": "51.3901"})  # suppressed


def teardown_module():
    i18n.CURRENT.lang = "en"
