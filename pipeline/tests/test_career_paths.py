from datetime import date
from pathlib import Path
import re
import sys
import pytest
from pipeline import career_paths as cp

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "site"))

TODAY = date(2026, 12, 18)


def test_authority_and_institute_inventory():
    links = cp.evidence("sector", cp.SECTOR, TODAY)
    assert len([k for k in links if k[1] == "institute"]) == 9
    assert ("kenjgewin", "homepage") not in links
    assert cp.evidence("career", cp.CAREER, TODAY)["niagara-college", "diploma"]["current"]


def test_institute_links_fall_back_when_a_reading_lapses():
    import ps_paths
    now = {r["id"]: r for r in ps_paths.institute_list(cp.evidence("sector", cp.SECTOR, TODAY))}
    later = ps_paths.institute_list(cp.evidence("sector", cp.SECTOR, date(2027, 12, 18)))
    assert set(now) == set(cp.INSTITUTES) and [r["name"] for r in later] == sorted(r["name"] for r in later)
    assert now["fnti"]["url"] == "https://www.fnti.net/" and now["kenjgewin"]["url"] is None
    assert not any(r["url"] for r in later)


def test_no_source_says_the_institutes_are_unlisted():
    site = Path(__file__).resolve().parents[2] / "site"
    files = [*site.glob("*.py"), *(site / "templates").glob("*.html"), *(site / "static" / "js").glob("*.js"), *(site / "i18n" / "fr").glob("*.json")]
    old = re.compile("Not listed on this site yet|Not listed yet|are not listed yet|doesn’t list (?:them|these) yet|[Pp]as encore répertoriés|ne les répertorie pas encore")
    assert len(files) > 50
    assert [f.name for f in files if old.search(f.read_text(encoding="utf-8"))] == []


def test_independent_checks_and_ownership():
    rows = list(cp.evidence("career", cp.CAREER, TODAY).values())
    for patch in (dict(checked_by="FIRST READER"), dict(checked_on="2027-01-01"),
                  dict(url="https://cno.org.example.org/")):
        with pytest.raises(ValueError):
            cp.reviewed([dict(rows[0], **patch), *rows[1:]], cp.CAREER, TODAY)
    for invalid in (rows[:-1], rows + rows[:1]):
        with pytest.raises(ValueError):
            cp.reviewed(invalid, cp.CAREER, TODAY)


def test_no_recommendation_for_ambiguous_retired_wrong_credential_or_stale():
    p = dict(college_id="niagara-college", cip="51.3901", credential="Diploma",
             aps_title="Practical Nursing", non_credit=False)
    src = cp.evidence("career", cp.CAREER, TODAY)
    cert = dict(p, credential="Certificate")
    assert cp.selections([cert, p], src)["nursing"][0]["program"] == p
    for rows in ([cert], [p, p], [dict(p, non_credit=True)], [dict(p, cip="51.3801")]):
        assert not cp.selections(rows, src)["nursing"]
    expired = cp.evidence("career", cp.CAREER, date(2027, 7, 1))
    assert not cp.selections([p], expired)["nursing"]


def test_ten_careers_are_official_and_read_twice(tmp_path):
    import json
    from pipeline import ps_labour
    nocs = {o["noc"] for o in ps_labour.load()["occupations"]}
    rows = cp.careers(date(2026, 12, 21), nocs=nocs)
    assert len(rows) == 10
    for change in (dict(checked_by=rows[0]["read_by"]), dict(checked_on="2027-12-21"), dict(noc="99999"), dict(facts=[]), dict(programs=[]),
                   dict(facts=[dict(text="x", url="https://ontario.ca.example.org/")]), dict(facts=[dict(text="x", url="http://www.ontario.ca/")])):
        path = tmp_path / "careers.json"
        path.write_text(json.dumps({"careers": [dict(rows[0], **change)]}), encoding="utf-8")
        with pytest.raises(ValueError):
            cp.careers(date(2026, 12, 21), path, nocs)


def test_related_programs_need_the_field_and_the_credential():
    career = dict(programs=[dict(cip="51.2602", credential=["Certificate"])])
    p = dict(cip="51.2602", credential="Certificate", non_credit=False)
    rows = [p, dict(p, credential="Diploma"), dict(p, cip="51.2603"), dict(p, non_credit=True)]
    assert cp.related(career, rows) == [p]


def test_the_site_search_lists_every_career_page_in_both_languages():
    import ps_paths
    rows = ps_paths.search_index()
    assert {r[2] for r in rows} == {f"{ps_paths.CAREERS}{c['id']}/" for c in cp.careers()} | {ps_paths.CAREERS + p for p in ("practical-nursing/", "electrician/")}
    assert set(ps_paths.SEARCH_WORDS) == {r[2].split("/")[-2] for r in rows}
    assert all(en and fr and en != fr and words for en, fr, _path, words in rows)
