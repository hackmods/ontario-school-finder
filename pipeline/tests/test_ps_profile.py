"""University profiles (site/ps_profile.py): the order, the links, the labels a figure must carry, and the page menu."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "site"))

import ps_profile as pp  # noqa: E402

DATA = ROOT / "site" / "data"


def _share(n, note=None, pct=None, ontario=10.0):
    return {"n": n, "note": note, "pct": pct, "ontario_pct": ontario}


def _cell(n):
    return {"n": n, "note": None if n else "suppressed"}


def _site():
    """University a has 12 subjects, one suppressed; b shares one of them and hides its count of older students."""
    rows = {f"14.{i:04d}": {"en": f"Subject {i:02d}", "fr": f"Matière {i:02d}", "n_universities": 1,
                            "rows": [{"id": "a", "undergraduate": _cell(10 * i if i else None), "graduate": None}]} for i in range(12)}
    rows["14.0005"]["n_universities"] = 2
    rows["14.0005"]["rows"].append({"id": "b", "undergraduate": _cell(30), "graduate": None})
    uni = lambda **kw: {"programs": [], "programs_suppressed": [], "first_year": _share(20, pct=20.0), "age_25_plus": _share(20, pct=20.0),  # noqa: E731
                        "credentials": [], **kw}
    data = {"year": "2024-25", "source_id": "s", "subjects": rows,
            "residencies": {"60.0001": {"en": "Surgery", "fr": "Chirurgie", "n_universities": 2, "rows": [{"id": "a", "residents": _cell(40)}]}},
            "universities": {"a": uni(programs=[{"name": "Zoology", "level": "undergraduate", "n": 90}, {"name": "Économie", "level": "undergraduate", "n": 10},
                                                {"name": "Law", "level": "graduate", "n": 11, "note": "at_least"}],
                                      programs_suppressed=[{"name": "B", "level": "graduate"}]),
                             "b": uni(age_25_plus=_share(None, "suppressed"))},
            "partnerships": [{"university": "a", "college": "c", "program": "Nursing at C", "level": "undergraduate", "n": 50}]}
    inst = lambda i, t: {"id": i, "type": t, "name": i.upper(), "language": "English", "campuses": [], "latest": {"total": {"n": 100, "note": None}}}  # noqa: E731
    return SimpleNamespace(subjects=data, ps={"a": inst("a", "university"), "b": inst("b", "university"), "c": inst("c", "college"), "d": inst("d", "college")},
                           ps_name=lambda i: i["name"], ps_href=lambda i: f"/{i['type']}/{i['id']}/")


def test_subjects_run_largest_first_with_hidden_counts_last_and_ten_before_the_fold():
    s = _site()
    (level,) = pp.view(s, s.ps["a"])["levels"]
    rows = level["top"] + level["rest"]
    assert [r["n"] for r in rows] == [*range(110, 0, -10), None]
    assert (level["n"], len(level["top"]), len(level["rest"])) == (12, 10, 2)
    assert pp.view(s, s.ps["b"])["levels"][0]["rest"] == []


def test_only_a_subject_at_two_universities_has_a_page():
    s = _site()
    (level,) = pp.view(s, s.ps["a"])["levels"]
    links = {r["code"]: r["path"] for r in level["top"] + level["rest"] if r["path"]}
    assert links == {"14.0005": "/postsecondary/universities/subjects/14-0005/"}


def test_residencies_are_a_list_of_their_own_with_no_page():
    s = _site()
    v = pp.view(s, s.ps["a"])
    assert [(r["label"], r["n"], r["path"]) for r in v["residencies"]["top"]] == [("Surgery", 40, None)]
    assert not any(r["code"].startswith("60") for g in v["levels"] for r in g["top"] + g["rest"])
    assert pp.view(s, s.ps["b"])["residencies"] is None


def test_program_names_are_a_to_z_by_level_and_keep_at_least():
    s = _site()
    v = pp.view(s, s.ps["a"])
    assert [(g["key"], [r["name"] for r in g["rows"]]) for g in v["programs"]] == [("undergraduate", ["Économie", "Zoology"]), ("graduate", ["Law"])]
    assert v["programs"][1]["rows"][0]["note"] == "at_least"
    assert (v["n_programs"], v["n_hidden"]) == (3, 1)


def test_ontario_is_a_minimum_when_any_university_hides_a_count():
    s = _site()
    year1, older = pp.view(s, s.ps["a"])["students"]["undergraduates"]
    assert (year1["ontario_at_least"], older["ontario_at_least"], older["note"]) == (False, True, None)


def test_a_share_is_about_when_the_universitys_own_total_leaves_out_a_hidden_count():
    s = _site()
    uni, cells = s.ps["a"], s.subjects["universities"]["a"]
    cells["age_25_plus"] = _share(20, "at_least", pct=20.0)
    notes = lambda: [x["note"] for x in pp.view(s, uni)["students"]["undergraduates"]]  # noqa: E731
    assert notes() == [None, "at_least"]
    uni["detail"] = {"levels": {"Undergraduate": {"n": 100, "note": "at_least"}}}
    assert notes() == ["about", "about"]
    cells["age_25_plus"] = _share(None, "suppressed")
    assert notes() == ["about", "suppressed"]


def test_a_partnership_shows_on_both_sides_and_nowhere_else():
    s = _site()
    assert [(r["partner"], r["path"], r["n"]) for r in pp.partnerships(s, s.ps["a"])] == [("C", "/college/c/", 50)]
    assert [(r["partner"], r["path"], r["n"]) for r in pp.partnerships(s, s.ps["c"])] == [("A", "/university/a/", 50)]
    assert pp.partnerships(s, s.ps["b"]) == pp.partnerships(s, s.ps["d"]) == []


def test_only_a_partner_college_gains_the_enrolment_file_as_a_source():
    s = _site()
    s.sources = {"s": {"source_id": "s"}}
    s.ps["a"]["sources"] = [{"source_id": "s"}]
    s.ps["c"]["sources"] = s.ps["d"]["sources"] = [{"source_id": "other"}]
    ids = {i: [x["source_id"] for x in pp.page_sources(s, s.ps[i], pp.partnerships(s, s.ps[i]))] for i in "acd"}
    assert ids == {"a": ["s"], "c": ["other", "s"], "d": ["other"]}


@pytest.mark.parametrize("own, campus, expected", [("English", None, "en"), ("French", None, "fr"), ("bilingual", None, None), (None, None, None),
                                                   ("English", "bilingual", None)])
def test_names_carry_a_language_only_when_the_whole_university_teaches_in_one(own, campus, expected):
    assert pp.names_lang({"language": own, "campuses": [{"language": campus}]}) == expected


@pytest.mark.skipif(not (DATA / "university-subjects.json").exists(), reason="site/data/university-subjects.json not built")
def test_every_university_lists_each_of_its_subjects_once():
    data = json.loads((DATA / "university-subjects.json").read_text(encoding="utf-8"))
    records = json.loads((DATA / "post-secondary.json").read_text(encoding="utf-8"))["institutions"]
    site = SimpleNamespace(subjects=data)
    universities = [i for i in records if i["type"] == "university"]
    assert len(universities) == 23
    for inst in universities:
        v = pp.view(site, inst)
        assert v["levels"], inst["id"]
        for g in v["levels"]:
            want = {c: r[g["key"]]["n"] for c, s in data["subjects"].items() for r in s["rows"] if r["id"] == inst["id"] and r[g["key"]]}
            assert {r["code"]: r["n"] for r in g["top"] + g["rest"]} == want, (inst["id"], g["key"])
