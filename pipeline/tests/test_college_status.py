"""College intake statuses: own-site links, known words, sure matches only, and a removal switch that really removes."""
import copy
from datetime import date
import json
from pathlib import Path

import pytest

from pipeline import college_status as cs

ROOT = Path(__file__).resolve().parents[2] / "site"
TODAY = date(2026, 12, 21)
INST = {"id": "niagara-college", "type": "college", "website": "https://www.niagaracollege.ca/"}


def approval(aid, title, cred="Diploma", **kw):
    return dict(approval_id=aid, aps_title=title, credential=cred, non_credit=False, **kw)


def row(**kw):
    return dict(dict(name="Practical Nursing", credential="Ontario College Diploma", campus="Welland", code="0001", term="2027-09", status="open",
                     url="https://www.niagaracollege.ca/0001"), **kw)


def snapshot(*rows, **kw):
    return dict(dict(id="niagara-college", source="https://www.niagaracollege.ca/list/", read="2026-12-21", applicants="domestic", pages=1,
                     pages_without_status=0, rows=list(rows)), **kw)


def saved(tmp_path, data):
    (tmp_path / "niagara-college.json").write_text(json.dumps(data), encoding="utf-8")
    return tmp_path


def load(tmp_path, data, approvals, mode="list", today=TODAY):
    return cs.load(saved(tmp_path, data), {"schools": {"niagara-college": mode}}, {"niagara-college": INST}, {"niagara-college": approvals}, today)


def test_the_published_statuses_pass():
    read = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
    owners = {i["id"]: i for i in read("post-secondary/institutions.json")["institutions"]}
    files = list((ROOT / "post-secondary/college-status").glob("*.json"))
    assert len(files) >= 7
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        cs.check(path.stem, data, owners[path.stem], date.today())
        assert len({r["name"] for r in data["rows"]}) >= 40  # a page that changed shape usually loses most of its rows


def test_a_status_needs_exactly_one_approval_with_its_title_and_credential():
    approvals = [approval("a", "Practical Nursing"), approval("b", "Practical Nursing", "Certificate"), approval("c", "Welding"), approval("d", "Welding"),
                 approval("e", "(P-T) Carpentry")]
    found, left = cs.match([row(), row(name="PRACTICAL  nursing", term="2028-01"), row(name="Welding"), row(name="Practical Nursing (Co-op)"), row(name="Carpentry"),
                            row(credential="Ontario College Graduate Certificate"), row(credential=None)], approvals)
    assert {k: len(v) for k, v in found.items()} == {"a": 2}
    assert [r["why"][:4] for r in left] == ["more", "no a", "no a", "no a", "more"]


@pytest.mark.parametrize("words,label", [("Ontario College Diploma", "Diploma"), ("ontario college advanced diploma", "Advanced Diploma"),
                                         ("Ontario College Graduate Certificate", "Graduate Certificate"), ("Ontario College Certificate", "Certificate"),
                                         ("Honours Bachelor of Science", "Bachelor's degree (Baccalaureate)"), ("Mohawk College Certificate", None), (None, None)])
def test_credential_words(words, label):
    assert cs.credential(words) == label


def test_a_status_goes_when_its_month_begins_and_never_before(tmp_path):
    data = snapshot(row(term="2027-01"), row(term="2027-09"), row(term=None))
    approvals = [approval("a", "Practical Nursing")]
    assert len(load(tmp_path, data, approvals, today=date(2026, 12, 31))["niagara-college"]["by_approval"]["a"]) == 3
    assert [r["term"] for r in load(tmp_path, data, approvals, today=date(2027, 1, 1))["niagara-college"]["rows"]] == ["2027-09", None]
    assert len(load(tmp_path, data, approvals, today=date(2027, 8, 31))["niagara-college"]["rows"]) == 2  # eight months old, still shown with its date


def test_link_removes_the_college(tmp_path):
    assert load(tmp_path, snapshot(row()), [approval("a", "Practical Nursing")], mode="link") == {}


@pytest.mark.parametrize("change", [dict(status="full"), dict(url="https://www.ontariocolleges.ca/x"), dict(url="http://www.niagaracollege.ca/x"),
                                    dict(url="https://niagaracollege.ca.example.com/"), dict(term="Fall 2027"), dict(name="")])
def test_a_bad_row_stops_the_build(change):
    data = snapshot(row(**change))
    with pytest.raises(ValueError):
        cs.check("niagara-college", data, INST, TODAY)


def test_a_future_reading_stops_the_build():
    with pytest.raises(ValueError):
        cs.check("niagara-college", copy.deepcopy(snapshot(row(), read="2027-01-01")), INST, TODAY)


def test_two_statuses_for_one_date_share_a_line_that_says_which_code():
    import sys
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import ps_status
    row = lambda code, status, term="2027-09": {"term": term, "campus": None, "code": code, "status": status}
    assert [(x["word"], x["versions"]) for x in ps_status._lines([row("B604", "closed"), row("D600", "open"), row("K600", "closed")])] == [("Open (D600) / Closed (B604, K600)", True)]
    assert [x["word"] for x in ps_status._lines([row("OAE3", "closed"), row("OAE3", "open")])] == ["Open / Closed"]  # one code can't tell them apart
    assert [(x["word"], x["versions"]) for x in ps_status._lines([row("A1", "open"), row("A2", "open")])] == [("Open", False)]


def test_every_college_has_statuses_or_a_reason():
    import ps_intakes

    colleges = {i["id"] for i in json.loads((ROOT / "post-secondary/institutions.json").read_text(encoding="utf-8"))["institutions"] if i["type"] == "college"}
    read = {p.stem for p in (ROOT / "post-secondary/college-status").glob("*.json")}
    assert read | set(ps_intakes.NO_STATUS) == colleges
    assert not read & set(ps_intakes.NO_STATUS), "a college with statuses still has a reason for having none"


def test_versions_with_their_own_pages_keep_their_own_lines_and_links():
    import ps_status

    row = lambda url, status, campus="Ottawa": {"term": "2027-09", "campus": campus, "code": "X", "status": status, "url": url}
    apart = ps_status._lines([row("https://a/online", "open"), row("https://a/campus", "suspended")])
    assert sorted((x["word"], x["url"], x["versions"]) for x in apart) == [("Open", "https://a/online", False), ("Suspended", "https://a/campus", False)]
    assert [x["url"] for x in ps_status._lines([row("https://a/one", "open"), row("https://a/one", "open", "Pembroke")])] == [None, None]  # one page: the program's own link is enough


def test_no_campus_is_a_bare_code():
    codes = {(p.stem, r["campus"]) for p in (ROOT / "post-secondary/college-status").glob("*.json")
             for r in json.loads(p.read_text(encoding="utf-8"))["rows"] if r["campus"] and len(r["campus"]) < 4}
    assert not codes, "name it in that college's `campus` list in scripts/read-college-status.mjs"
