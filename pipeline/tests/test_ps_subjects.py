"""University subjects and program names (pipeline/ps_subjects.py): the rules on small in-memory sheets, then the built
file against numbers worked out here straight from the Ministry's workbook."""
from __future__ import annotations

import html
import json
import re
from collections import defaultdict
from pathlib import Path

import openpyxl
import pytest

from pipeline import config, fetch, ps_subjects as s, sources

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "site" / "data"
OUT = DATA / "university-subjects.json"
IDS = {"Brock": "brock-university", "Trent": "trent-university"}
Y = "2024-2025"


# ---------------- rules, on small sheets ----------------

def _sheets(**over) -> dict:
    """Two universities with 200 and 100 undergraduates; name a sheet (spaces as _) to replace its rows."""
    rows = {
        "Status": [("Brock", Y, "Undergraduate", "Domestic", 150), ("Brock", Y, "Undergraduate", "International", 50),
                   ("Trent", Y, "Undergraduate", "Domestic", 100)],
        "CIP": [("Brock", Y, "Undergraduate", "14.0801", "Civil engineering, general", "Génie civil (général)", 30)],
        "Program": [("Brock", Y, "Undergraduate", "Bachelor of Arts", 200)],
        "Study Year": [("Brock", Y, "Undergraduate", 1, 60), ("Trent", Y, "Undergraduate", 1, 30)],
        "Age": [("Brock", Y, "Undergraduate", "20 - 24", 200), ("Trent", Y, "Undergraduate", "25 - 29", 30)],
        "Credential": [("Brock", Y, "Undergraduate", "Certificate", 20), ("Trent", Y, "Undergraduate", "Diploma", "*")],
    }
    return {**rows, **{k.replace("_", " "): v for k, v in over.items()}}


def _parse(**over) -> dict:
    return s.parse(_sheets(**over), IDS, "t")


def _cip(inst, level, code, n, en="Title", fr="Titre", year=Y):
    return (inst, year, level, code, en, fr, n)


def _prog(inst, name, n, level="Undergraduate"):
    return (inst, Y, level, name, n)


def test_suppressed_is_null_and_zero_is_left_out():
    d = _parse(CIP=[_cip("Brock", "Undergraduate", "14.0801", 30), _cip("Brock", "Graduate", "14.0801", "*"),
                    _cip("Trent", "Undergraduate", "14.0801", 0), _cip("Trent", "Graduate", "14.0801", "*"),
                    _cip("Trent", "Undergraduate", "14.1001", 0), _cip("Trent", "Undergraduate", "14.1901", "*")])
    assert set(d["subjects"]) == {"14.0801"}
    assert d["subjects"]["14.0801"] == {"en": "Title", "fr": "Titre", "series": "14", "n_universities": 1, "rows": [
        {"id": "brock-university", "undergraduate": {"n": 30, "note": None}, "graduate": {"n": None, "note": "suppressed"}},
        {"id": "trent-university", "undergraduate": None, "graduate": {"n": None, "note": "suppressed"}}]}
    assert d["counts"]["subjects_all_suppressed"] == ["14.1901"]
    # the field keeps what a hidden subject hides
    assert d["fields"]["14"][1] == {"id": "trent-university", "undergraduate": {"n": None, "note": "suppressed"},
                                    "graduate": {"n": None, "note": "suppressed"}}


def test_only_the_latest_year_is_read():
    d = _parse(CIP=[_cip("Brock", "Undergraduate", "14.0801", 30), _cip("Brock", "Undergraduate", "14.0801", 500, year="2023-2024")])
    assert d["year"] == "2024-25" and d["subjects"]["14.0801"]["rows"][0]["undergraduate"]["n"] == 30


def test_a_residency_labelled_undergraduate_has_no_level():
    d = _parse(CIP=[_cip("Brock", "Undergraduate", "61.0202", 12), _cip("Brock", "Graduate", "61.0202", "*"),
                    _cip("Trent", "Graduate", "60.0101", 11)])
    assert d["subjects"] == {}
    row = {"id": "brock-university", "residents": {"n": 12, "note": "at_least"}}
    assert d["residencies"]["61.0202"]["rows"] == d["fields"]["61"] == [row]
    assert d["residencies"]["60.0101"]["rows"] == [{"id": "trent-university", "residents": {"n": 11, "note": None}}]


def test_college_preparation_and_not_reported_are_counted_but_never_listed():
    d = _parse(CIP=[_cip("Brock", "Undergraduate", "53.0102", 51), _cip("Brock", "Graduate", "89.9992", "*")])
    assert d["subjects"] == d["residencies"] == d["fields"] == {}
    assert d["counts"]["series_left_out"] == {"53": {"published": 1, "suppressed": 0, "zero": 0}, "89": {"published": 0, "suppressed": 1, "zero": 0}}


def test_a_malformed_code_is_no_subject_but_is_reported_and_stays_in_its_field():
    d = _parse(CIP=[_cip("Brock", "Graduate", "45.0101", 12), _cip("Brock", "Graduate", "45.", "*"), _cip("Trent", "Undergraduate", "14.05", 0)])
    assert set(d["subjects"]) == {"45.0101"}
    assert d["subjects"]["45.0101"]["rows"][0]["graduate"] == {"n": 12, "note": None}
    assert d["fields"] == {"45": [{"id": "brock-university", "undergraduate": None, "graduate": {"n": 12, "note": "at_least"}}]}
    text = "\n".join(s.report_lines(d))
    assert "`45.`: 0 published, 1 suppressed, 0 zero" in text and "`14.05`: 0 published, 0 suppressed, 1 zero" in text


def test_two_titles_for_one_code_stop_the_build():
    with pytest.raises(fetch.SchemaChanged, match="14.0801"):
        _parse(CIP=[_cip("Brock", "Undergraduate", "14.0801", 30), _cip("Trent", "Undergraduate", "14.0801", 30, en="Other")])


def test_names_are_decoded_and_identical_ones_added_up():
    d = _parse(Program=[_prog("Trent", "Child &amp; Youth  Studies ", 20), _prog("Trent", "Child & Youth Studies", 15),
                        _prog("Trent", "Child & Youth Studies", "*", "Graduate"), _prog("Trent", "Closed", 0)])
    t = d["universities"]["trent-university"]
    assert t["programs"] == [{"name": "Child & Youth Studies", "level": "undergraduate", "n": 35}]
    assert t["programs_suppressed"] == [{"name": "Child & Youth Studies", "level": "graduate"}]
    assert d["counts"]["names_merged"] == 1


def test_only_the_exact_names_listed_for_that_university_are_left_out():
    d = _parse(Program=[_prog("Brock", "Non-Program", 39), _prog("Brock", "Non-Program", "*", "Graduate"), _prog("Brock", "Non-Program Studies", 10),
                        _prog("Trent", "Non-Program", 11), _prog("Trent", "Special Student", "*")])
    assert [p["name"] for p in d["universities"]["brock-university"]["programs"]] == ["Non-Program Studies"]
    assert [p["name"] for p in d["universities"]["trent-university"]["programs"]] == ["Non-Program"]
    assert d["counts"]["not_programs"] == {"published": 1, "suppressed": 2}
    gone = d["counts"]["not_programs_gone"]
    assert "trent-university: Letter of Permission" in gone and "brock-university: Non-Program" not in gone
    assert "- trent-university: Letter of Permission" in s.report_lines(d)


def test_a_partnership_is_an_exact_name_and_a_missing_one_is_reported(monkeypatch):
    monkeypatch.setattr(s, "PARTNERSHIPS", {("trent-university", "Nursing A"): ["george-brown-college", "fleming-college"],
                                            ("trent-university", "Nursing B"): "fleming-college"})
    d = _parse(Program=[_prog("Trent", "Nursing A", 20), _prog("Brock", "Nursing A", 30), _prog("Trent", "Boreal Ecology", 12)])
    assert d["partnerships"] == [{"university": "trent-university", "college": c, "program": "Nursing A", "level": "undergraduate", "n": 20}
                                 for c in ("fleming-college", "george-brown-college")]
    assert d["counts"]["partnerships_gone"] == ["trent-university: Nursing B"]


def test_age_25_and_older_is_a_minimum_when_one_of_its_bands_is_suppressed():
    age = [("Brock", Y, "Undergraduate", "20 - 24", 100), ("Brock", Y, "Undergraduate", "25 - 29", 30), ("Brock", Y, "Undergraduate", "60+", "*"),
           ("Brock", Y, "Graduate", "25 - 29", 999), ("Trent", Y, "Undergraduate", "0 - 17", "*"), ("Trent", Y, "Undergraduate", "30 - 34", 15)]
    u = _parse(Age=age)["universities"]
    assert u["brock-university"]["age_25_plus"] == {"n": 30, "note": "at_least", "pct": 15.0, "ontario_pct": 15.0}
    assert u["trent-university"]["age_25_plus"] == {"n": 15, "note": None, "pct": 15.0, "ontario_pct": 15.0}  # a young band hides nothing here


def test_year_1_is_a_share_of_all_undergraduates_and_null_when_suppressed():
    u = _parse(Study_Year=[("Brock", Y, "Undergraduate", 1, 60), ("Brock", Y, "Undergraduate", 2, "*"), ("Trent", Y, "Undergraduate", 1, "*")])["universities"]
    assert u["brock-university"]["first_year"] == {"n": 60, "note": None, "pct": 30.0, "ontario_pct": 20.0}
    assert u["trent-university"]["first_year"] == {"n": None, "note": "suppressed", "pct": None, "ontario_pct": 20.0}


def test_credentials_are_shares_of_every_student():
    u = _parse()["universities"]
    assert u["brock-university"]["credentials"] == [{"key": "certificate", "label": "Certificate", "n": 20, "note": None, "pct": 10.0, "ontario_pct": 6.7}]
    assert u["trent-university"]["credentials"][0]["pct"] is None


@pytest.mark.parametrize("sheet,row", [
    ("Age", ("Brock", Y, "Undergraduate", "25 - 34", 12)),
    ("Study_Year", ("Brock", Y, "Undergraduate", 12, 12)),
    ("Study_Year", ("Brock", Y, "Graduate", 1, 12)),
    ("Credential", ("Brock", Y, "Undergraduate", "Microcredential", 12)),
    ("Program", ("Brock", Y, "Doctoral", "History", 12)),
    ("Program", ("Brock", Y, "Undergraduate", "History", "about 40")),
    ("Program", ("New University", Y, "Undergraduate", "History", 12)),
    ("Program", ("Brock", "2025-2026", "Undergraduate", "History", 12)),
])
def test_a_value_the_module_does_not_know_stops_the_build(sheet, row):
    with pytest.raises(fetch.SchemaChanged):
        _parse(**{sheet: [row]})


@pytest.mark.parametrize("changed", list(s.SHEETS))
def test_a_changed_column_heading_stops_the_build(monkeypatch, changed):
    wb = openpyxl.Workbook()
    for name, head in s.SHEETS.items():
        wb.create_sheet(name).append([*head[:-1], "Students"] if name == changed else head)
    monkeypatch.setattr(s.fetch, "download", lambda *a, **k: None)
    monkeypatch.setattr(s, "_workbook", lambda path: wb)
    with pytest.raises(fetch.SchemaChanged, match=f"'{changed}' columns changed"):
        s.load()


# ---------------- the built file, against the workbook ----------------

BOOK = config.RAW / f"{sources.UNIV_ENROL_RESOURCE['id']}.xlsx"
built = pytest.mark.skipif(not OUT.exists() or not BOOK.exists(), reason="needs a built site/data and the cached workbook")


@pytest.fixture(scope="module")
def data() -> dict:
    return json.loads(OUT.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def records() -> list[dict]:
    return json.loads((DATA / "post-secondary.json").read_text(encoding="utf-8"))["institutions"]


@pytest.fixture(scope="module")
def book(records) -> dict:
    """{sheet: its latest rows, the Ministry's name swapped for the site's id}"""
    ids = {i["mcu_name"]: i["id"] for i in records if i["type"] == "university"}
    wb = openpyxl.load_workbook(BOOK, read_only=True, data_only=True)
    out = {}
    for name in ("Status", "CIP", "Program", "Study Year", "Age", "Credential"):
        rows = [r for r in wb[name].iter_rows(min_row=2, values_only=True) if r[0]]
        last = max(r[1] for r in rows)
        out[name] = [(ids[r[0]], *r[2:]) for r in rows if r[1] == last]
    wb.close()
    return out


def _n(values) -> int:
    return sum(v for v in values if v != "*")


@built
def test_every_published_and_suppressed_subject_row_is_in_the_file_once(data, book):
    want = {}
    for uid, level, code, en, fr, n in book["CIP"]:
        if re.fullmatch(r"\d\d\.\d{4}", code) and n != 0 and code[:2] not in ("53", "60", "61", "89"):
            want[code, uid, level.lower()] = None if n == "*" else n
    listed = {c for (c, _, _), n in want.items() if n}
    got = {(c, r["id"], lv): r[lv]["n"] for c, x in data["subjects"].items() for r in x["rows"] for lv in ("undergraduate", "graduate") if r[lv]}
    assert got == {k: v for k, v in want.items() if k[0] in listed}
    for code, x in data["subjects"].items():
        assert x["n_universities"] == len({u for (c, u, _), n in want.items() if c == code and n}) > 0
        assert [r["id"] for r in x["rows"]] == sorted(r["id"] for r in x["rows"])
    c = data["counts"]
    assert len(data["subjects"]) == c["subjects"] == len(listed)
    assert c["subjects_undergraduate"] == len({k for (k, _, lv), n in want.items() if n and lv == "undergraduate"})
    assert c["subjects_two_or_more"] + c["subjects_one"] == c["subjects"]
    assert c["subjects_two_or_more"] == sum(x["n_universities"] >= 2 for x in data["subjects"].values())
    assert set(c["subjects_all_suppressed"]) == {k[0] for k in want} - listed


@built
def test_titles_are_the_files_own_in_both_languages(data, book):
    titles = {r[2]: (" ".join(r[3].split()), " ".join(r[4].split())) for r in book["CIP"]}
    for code, x in {**data["subjects"], **data["residencies"]}.items():
        assert (x["en"], x["fr"]) == titles[code] and x["series"] == code[:2]


@built
def test_residents_never_carry_a_level(data, book):
    want = defaultdict(int)
    for uid, _, code, _, _, n in book["CIP"]:
        if code[:2] in ("60", "61") and n not in (0, "*"):
            want[code, uid] += n
    got = {(c, r["id"]): r["residents"]["n"] for c, x in data["residencies"].items() for r in x["rows"] if r["residents"]["n"]}
    assert got == dict(want) and want
    rows = [r for x in data["residencies"].values() for r in x["rows"]] + data["fields"]["60"] + data["fields"]["61"]
    assert all(set(r) == {"id", "residents"} for r in rows)
    assert not {c[:2] for c in data["subjects"]} & {"53", "60", "61", "89"}


@built
def test_fields_agree_with_the_profiles(data, records):
    """Both levels of a field add up to the count already on the university's profile, "at least" included."""
    mine = {(r["id"], series): [c for k, c in r.items() if k != "id" and c] for series, rows in data["fields"].items() for r in rows}
    theirs = {(i["id"], f["code"]): f for i in records if i["type"] == "university" for f in i["detail"]["fields"]
              if f["code"] not in ("53", "89") and (f["n"] or f["note"])}
    assert set(mine) == set(theirs)
    for key, cells in mine.items():
        n, hidden = sum(c["n"] or 0 for c in cells), any(c["note"] for c in cells)
        alone = [c["note"] for c in cells] == ["suppressed"]  # two hidden levels together are no longer fewer than 10
        note = None if not hidden else "at_least" if n else "suppressed" if alone else "unpublished"
        assert (n or None, note) == (theirs[key]["n"], theirs[key]["note"]), key


@built
def test_program_names_account_for_every_row(data, book):
    want = defaultdict(list)
    for uid, level, name, n in book["Program"]:
        if n != 0:
            want[uid, level.lower(), re.sub(r"\s+", " ", html.unescape(name)).strip()].append(n)
    left_out = {k for k in want if k[2] in s.NOT_PROGRAMS.get(k[0], ())}
    got, hidden = {}, set()
    for uid, u in data["universities"].items():
        got |= {(uid, p["level"], p["name"]): p["n"] for p in u["programs"]}
        hidden |= {(uid, p["level"], p["name"]) for p in u["programs_suppressed"]}
        assert all(p["n"] > 0 and "&amp;" not in p["name"] and "  " not in p["name"] for p in u["programs"])
    assert got == {k: _n(v) for k, v in want.items() if _n(v) and k not in left_out}
    assert hidden == {k for k, v in want.items() if not _n(v) and k not in left_out}
    c = data["counts"]
    assert (c["programs"], c["programs_suppressed"]) == (len(got), len(hidden))
    assert c["not_programs"]["published"] + c["not_programs"]["suppressed"] == len(left_out)
    assert c["program_rows"]["published"] == sum(r[-1] not in (0, "*") for r in book["Program"])


@built
def test_year_1_age_and_credentials_match_the_workbook(data, book):
    def sums(sheet, keep):
        out = defaultdict(list)
        for uid, level, group, n in book[sheet]:
            if keep(level, str(group)):
                out[uid].append(n)
        return out

    whole = sums("Status", lambda lv, g: lv == "Undergraduate")
    everyone = sums("Status", lambda lv, g: True)
    parts = {"first_year": sums("Study Year", lambda lv, g: g == "1"),
             "age_25_plus": sums("Age", lambda lv, g: lv == "Undergraduate" and int(g[:2]) >= 25)}
    total = sum(_n(v) for v in whole.values())
    for uid, u in data["universities"].items():
        for key, by in parts.items():
            x, n = u[key], _n(by[uid])
            assert x["n"] == (n or None) and x["note"] == (None if "*" not in by[uid] else "at_least" if n else "suppressed" if by[uid].count("*") == 1 else "unpublished")
            assert x["pct"] == (round(100 * n / _n(whole[uid]), 1) if n else None)
            assert x["ontario_pct"] == round(100 * sum(_n(v) for v in by.values()) / total, 1)
        for x in u["credentials"]:
            by = sums("Credential", lambda lv, g: g == x["label"])
            n = _n(by[uid])
            assert x["n"] == (n or None) and x["pct"] == (round(100 * n / _n(everyone[uid]), 1) if n else None)
            assert x["ontario_pct"] == round(100 * sum(_n(v) for v in by.values()) / sum(_n(v) for v in everyone.values()), 1)


@built
def test_every_university_has_a_subject_and_every_partner_is_a_college(data, records):
    univs = {i["id"] for i in records if i["type"] == "university"}
    assert set(data["universities"]) == univs
    assert univs == {r["id"] for x in data["subjects"].values() for r in x["rows"] if any((r[k] or {}).get("n") for k in ("undergraduate", "graduate"))}
    colleges = {i["id"] for i in records if i["type"] == "college"}
    for p in data["partnerships"]:
        assert p["college"] in colleges
        assert {"name": p["program"], "level": p["level"], "n": p["n"]} in data["universities"][p["university"]]["programs"]
    assert len(data["partnerships"]) == data["counts"]["partnerships"]


@built
@pytest.mark.skipif(OUT.exists() and json.loads(OUT.read_text(encoding="utf-8"))["year"] != "2024-25", reason="these are 2024-25 figures")
def test_the_2024_25_figures_read_by_hand(data):
    def cell(code, uid):
        return next((r["undergraduate"] for r in data["subjects"][code]["rows"] if r["id"] == uid), None)

    assert [cell(c, "brock-university")["n"] for c in ("19.0706", "11.0701", "13.1202")] == [1204, 590, 385]
    # a university missing from one engineering subject can have its students under another
    assert cell("14.4701", "university-of-toronto")["n"] == 1463 and cell("14.1001", "university-of-toronto") is None
    assert data["universities"]["brock-university"]["first_year"]["n"] == 5930
    assert data["universities"]["algoma-university"]["first_year"]["n"] == 3352
    c = data["counts"]
    assert (c["cip_rows"], c["cip_codes_published"]) == ({"total": 2845, "published": 2294, "suppressed": 409, "zero": 142}, 593)
    assert (c["subjects"], c["subjects_undergraduate"], c["subjects_two_or_more"], c["subjects_one"]) == (499, 408, 272, 227)
    assert c["program_rows"] == {"total": 6285, "published": 2981, "suppressed": 2819, "zero": 485}
    assert len(data["partnerships"]) == 8 and not c["not_programs_gone"] and not c["partnerships_gone"]
