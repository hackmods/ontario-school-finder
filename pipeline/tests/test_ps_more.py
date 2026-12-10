"""Colleges and universities, the 2026-12-09 audit pass: Statistics Canada tables (pipeline/ps_statcan.py), what students
study (pipeline/ps_detail.py), a campus the Ministry counts with another, names with their sources, and the
data-quality gates on the built file (every figure a share between 0 and 100, beside an Ontario figure, from a
source on the page; no page says Ontario has no university graduation rates at all)."""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import pytest

from pipeline import fetch, postsecondary as ps, ps_detail, ps_statcan as sc, sources
from pipeline.tests.test_postsecondary import _fixture

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "site" / "data"
OUT = DATA / "post-secondary.json"
TEMPLATES = ROOT / "site" / "templates"

ENROL_DIMS = sources.STATCAN_PS_RESOURCES[0]["dims"]


def _csv(rows, dims=ENROL_DIMS):
    head = ",".join(f'"{h}"' for h in sc.LEAD + dims + sc.TAIL)
    out = ["﻿" + head]
    for ref, geo, coord, value, status in rows:
        labels = ["x"] * len(dims)
        out.append(",".join(f'"{v}"' for v in [ref, geo, ""] + labels + ["Number", "223", "units", "0", "v1", coord, value, status, "", "", "0"]))
    return "\n".join(out) + "\n\n"


# ---------------- Statistics Canada ----------------

def test_statcan_csv_reads_coordinates_and_keeps_suppressed_cells_as_none():
    rows = sc.parse_table(_csv([
        ("2024/2025", "Ontario Tech University, Ontario", "145.1.1.1.1.2.1.1", "11451", ""),
        ("2024/2025", "Ontario Tech University, Ontario", "145.1.1.1.1.3.1.1", "", "x"),
        ("2024/2025", "Ontario Tech University, Ontario", "145.1.1.1.1.1.1.1", "", ".."),
        ("2024/2025", "Ontario Tech University, Ontario", "145.1.1.1.2.1.1.1", "", "F"),
        ("2024/2025", "Ontario Tech University, Ontario", "145.1.1.1.3.1.1.1", "12", "E"),
    ]), "t", ENROL_DIMS)
    assert rows[0]["coord"] == (145, 1, 1, 1, 1, 2, 1, 1) and rows[0]["value"] == 11451.0
    assert [r["why"] for r in rows[1:4]] == ["suppressed", "not_available", "unreliable"]
    assert all(r["value"] is None for r in rows[1:4])
    assert rows[4]["value"] == 12.0 and rows[4]["flag"] == "E"


def test_statcan_csv_with_a_renamed_column_or_a_negative_count_stops_the_build():
    good = _csv([("2024/2025", "Brock University, Ontario", "126.1.1.1.1.1.1.1", "5", "")])
    with pytest.raises(fetch.SchemaChanged):
        sc.parse_table(good.replace("Registration status", "Registration"), "t", ENROL_DIMS)
    with pytest.raises(fetch.SchemaChanged):
        sc.parse_table(good.replace('"5"', '"-5"'), "t", ENROL_DIMS)
    with pytest.raises(fetch.SchemaChanged):
        sc.parse_table(good.replace('"126.1.1.1.1.1.1.1"', '"126.a"'), "t", ENROL_DIMS)


def _enrol_table():
    t = sc.Table(sc.parse_table(_csv([
        ("2024/2025", "Ontario Tech University, Ontario", "145.1.1.1.1.1.1.1", "12453", ""),
        ("2024/2025", "Ontario Tech University, Ontario", "145.1.1.1.1.2.1.1", "11451", ""),
        ("2024/2025", "Ontario Tech University, Ontario", "145.1.1.1.1.3.1.1", "999", ""),
        ("2024/2025", "Ontario", "125.1.1.1.2.1.1.1", "600", ""),
        ("2024/2025", "Ontario", "125.1.1.1.2.2.1.1", "500", ""),
        ("2024/2025", "Ontario", "125.1.1.1.2.3.1.1", "100", ""),
    ]), "e", ENROL_DIMS), 0)
    t.source_id, t.res = "e", {"ontario": 125}
    return t


def test_full_and_part_time_beside_all_ontario_universities():
    t = _enrol_table()
    assert t.labels[145] == "Ontario Tech University"  # ", Ontario" is Statistics Canada's suffix, not the name
    v = sc.enrol_view(t, "Ontario Tech University", "university")
    assert (v["full_time"], v["part_time"], v["part_time_pct"]) == (11451, 999, 8.0)
    assert v["ontario"]["part_time_pct"] == 16.7
    assert sc.enrol_view(t, "Nowhere University", "university") is None


def test_students_per_teaching_staff_uses_the_same_academic_year():
    dims = sources.STATCAN_PS_RESOURCES[2]["dims"]
    rows = [("2024/2025", "Canada", "1.59.11.1", "324", ""), ("2025/2026", "Canada", "1.59.11.1", "318", ""),
            ("2025/2026", "Canada", "1.59.2.1", "84", ""), ("2025/2026", "Canada", "1.59.11.4", "160675", "")]
    text = _csv(rows, dims).replace('"x","x","x"', '"University of Ontario Institute of Technology","r","s"')
    t = sc.Table(sc.parse_table(text, "u", dims), 1)
    t.source_id = "u"
    enrol = {"year": "2024/2025", "full_time": 11451}
    v = sc.ucass_view(t, "University of Ontario Institute of Technology", enrol, None)
    assert v["year"] == "2025/2026" and v["staff"]["all"] == 318 and v["staff"]["full"] == 84 and v["median_salary"] == 160675
    assert v["ratio"] == {"year": "2024/2025", "students": 11451, "staff": 324, "value": 35.3, "ontario": None}  # 2024/2025 staff, not 2025/2026
    assert sc.ontario_ratio(t, [("University of Ontario Institute of Technology", enrol)])["value"] == 35.3


def test_every_statcan_name_matches_and_an_unknown_institution_stops_the_build():
    records, *_ = _fixture()
    rec = copy.deepcopy(records)
    rec["ignore"]["statcan"] = [{"name": "Ridgetown College", "why": "campus"}]

    def table(labels, label_dim=0):
        t = sc.Table([{"ref": "y", "geo": lab if label_dim == 0 else "Canada", "labels": [lab], "coord": (i, i), "value": 1.0, "why": None, "flag": None}
                      for i, lab in enumerate(labels)], label_dim)
        t.source_id = "t"
        return t

    ok = {"enrol": table(["Ontario", "Test College of Applied Arts", "Ridgetown College"]), "grads": table(["Ontario"]),
          "ucass": table(["Some University - Excluding medical and dental"], 1)}
    assert sc.validate(rec, ok) == []  # a college with no graduates yet, and the "excluding medical" twin, are fine
    bad = dict(ok, enrol=table(["Ontario", "Test College of Applied Arts", "Mystery College"]))
    assert any("Mystery College" in p for p in sc.validate(rec, bad))
    rec["institutions"][0]["names"]["psis"] = "Renamed College"
    assert any("Renamed College" in p for p in sc.validate(rec, ok))


def test_statcan_downloads_are_filtered_get_links_with_their_own_member_ids():
    for r in sources.STATCAN_PS_RESOURCES:
        assert r["url"].startswith("https://www150.statcan.gc.ca/t1/tbl1/en/dtl!downloadDbLoadingData-nonTraduit.action?pid=" + r["pid"])
        assert "selectedMembers=%5B%5B" in r["url"]
    ds = sources.DATASETS
    assert all(ds[k]["licence"] == sources.STATCAN for k in ("statcan_psis_enrol", "statcan_psis_grads", "statcan_ucass"))
    assert ds["sma_university"]["status"] == "skipped" and "terms of use" in ds["sma_university"]["licence"][0]


# ---------------- what students study (the Ministry's detail sheets) ----------------

def _count(*vals):
    c = ps.Count()
    for v in vals:
        c.add(v, "t")
    return c


def _detail():
    y = "2024-25"
    return {
        "latest": y, "source_id": "univ-enrol-2024-25", "country_fr": {"INDIA": "INDE", "UNITED STATES OF AMERICA": "ÉTATS-UNIS D'AMÉRIQUE"},
        "level": {"A": {y: {"Undergraduate": _count(90), "Graduate": _count(10)}}, "B": {y: {"Undergraduate": _count(50), "Graduate": _count(50)}}},
        "cip": {"A": {y: {"14": _count(60), "11": _count(30), "45": _count("*"), "89": _count(10)}}, "B": {y: {"14": _count(10), "45": _count(90)}}},
        "gender": {"A": {y: {"women": _count(40), "men": _count(60)}}, "B": {y: {"women": _count(60), "men": _count(40)}}},
        "tongue": {"A": {y: {"english": _count(80), "other": _count(20)}}, "B": {y: {"english": _count(100)}}},
        "country": {"A": {y: {"CANADA": _count(80), "INDIA": _count(12), "UNITED STATES OF AMERICA": _count(11), "PERU": _count("*")}}},
    }


def test_fields_of_study_are_this_universitys_own_list_beside_all_ontario():
    v = ps_detail.view(_detail(), "A", ["A", "B"])
    codes = [f["code"] for f in v["fields"]]
    assert codes == ["14", "11", "45", "89"]  # largest first, suppressed next, "not reported" last
    eng = v["fields"][0]
    assert eng["en"] == "Engineering" and eng["fr"] == "Génie" and eng["pct"] == 60.0 and eng["ontario_pct"] == 35.0
    assert v["fields"][2]["n"] is None and v["fields"][2]["pct"] is None  # suppressed: no share, never 0
    assert v["levels"]["Graduate"]["pct"] == 10.0 and v["levels_ontario"]["Graduate"] == 30.0
    assert v["gender"]["another"] == {"n": 0, "note": None, "pct": 0.0}


def test_countries_leave_out_canada_and_suppressed_cells_and_read_well():
    v = ps_detail.view(_detail(), "A", ["A", "B"])
    assert v["countries"] == [{"en": "India", "fr": "Inde", "n": 12}, {"en": "United States of America", "fr": "États-Unis d'Amérique", "n": 11}]
    assert ps_detail.country_name("CORÉE DU SUD") == "Corée du Sud"


def test_a_cip_series_with_no_official_title_stops_the_build():
    with pytest.raises(fetch.SchemaChanged):
        ps_detail._cip_series("99.0101")
    assert ps_detail._cip_series("14.0901") == "14"


# ---------------- records: a campus counted with another, names with sources ----------------

def test_a_teaching_location_the_ministry_counts_with_another_campus():
    records, *rest = _fixture()
    camps = records["institutions"][0]["campuses"]
    downtown = {"mcu": None, "name": "Downtown", "kind": "campus", "counted_with": "Main (main)", "status": "open",
                "address": "61 Charles Street", "city": "Town", "postal_code": "L1H 4X8", "source": {"url": "https://test.example.ca/d", "read": "2026-12-08"},
                "note": "Faculty of Education", "note_source": {"url": "https://test.example.ca/n", "read": "2026-12-08"}}
    camps.append(downtown)
    assert ps.validate(records, *rest, today="2026-12-08") == []
    downtown["counted_with"] = "Nowhere"
    assert any("counted_with" in p for p in ps.validate(records, *rest, today="2026-12-08"))
    downtown["counted_with"], downtown["address"] = "Main (main)", None
    assert any("needs an address" in p for p in ps.validate(records, *rest, today="2026-12-08"))


def test_a_legal_name_aliases_and_a_campus_language_need_their_sources():
    records, *rest = _fixture()
    inst = records["institutions"][0]
    inst.update(legal_name="Test College of Applied Arts", aliases=["TC"])
    inst["campuses"][0]["language"] = "bilingual"
    problems = ps.validate(records, *rest, today="2026-12-08")
    assert any("legal name needs its source" in p for p in problems)
    assert any("aliases need their source" in p for p in problems)
    assert any("campus language needs its source" in p for p in problems)


def test_an_earlier_osap_spelling_is_known_and_an_unknown_one_stops_the_build():
    records, mcu, kpi, ougs, osap, bps = _fixture()
    assert ps.validate(records, mcu, kpi, ougs, osap, bps, today="2026-12-08") == []
    records["institutions"][0]["osap_also"] = []
    assert any("TEST COLL OF APPLIED ARTS" in p for p in ps.validate(records, mcu, kpi, ougs, osap, bps, today="2026-12-08"))


def test_the_osap_view_has_each_year_and_the_latest_by_program():
    osap = {"latest": "2023", "programs": {"NEW NAME": [{"program": "Engineering", "rate": 0.6, "why": None, "rap": 15.8, "rap_why": None, "combined": 16.3, "recipients": 526}]},
            "program_source": {"NEW NAME": "p23"},
            "years": {y: {"institutions": {nm: {"rate": r, "why": None, "rap": 17.5, "rap_why": None, "combined": 19.4, "recipients": 1996, "source_id": f"s{y}"}},
                          "totals": {"university": {"rate": 1.9, "rap": 13.4, "combined": 15.1}}}
                      for y, nm, r in (("2021", "OLD NAME", 2.5), ("2023", "NEW NAME", 2.3))}}
    v = ps._osap_view(osap, {"type": "university", "names": {"osap": "NEW NAME"}, "osap_also": ["OLD NAME"]})
    assert [r["year"] for r in v["series"]] == ["2021", "2023"] and v["rate"] == 2.3 and v["rap"] == 17.5 and v["ontario_rap"] == 13.4
    assert v["programs"][0]["program"] == "Engineering" and v["programs_source"] == "p23"


# ---------------- the records file itself (Ontario Tech, from the audit) ----------------

def test_ontario_tech_has_both_oshawa_locations_and_its_legal_name():
    rec = {i["id"]: i for i in ps.load_records()["institutions"]}["ontario-tech-university"]
    assert rec["legal_name"] == "University of Ontario Institute of Technology" and "UOIT" in rec["aliases"]
    names = {c["name"]: c for c in rec["campuses"]}
    assert set(names) == {"North Oshawa location", "Downtown Oshawa location"}
    down = names["Downtown Oshawa location"]
    assert down["mcu"] is None and down["counted_with"] == "University of Ontario Institute of Technology" and down["postal_code"] == "L1H 4X8"
    # Ontario Tech's own pages state no language of instruction, so none is set (the rule: only where a page says it)
    assert rec["language"] is None


def test_every_university_names_its_statcan_rows():
    for inst in ps.load_records()["institutions"]:
        assert inst["names"].get("psis"), inst["id"]
        if inst["type"] == "university":
            assert "ucass" in inst["names"], inst["id"]


# ---------------- copy: no page says there are no university graduation rates at all ----------------

def test_no_template_says_ontario_has_no_university_graduation_rates_at_all():
    text = "\n".join(p.read_text(encoding="utf-8") for p in TEMPLATES.glob("*.html"))
    assert "Ontario publishes no open file of university graduation rates" not in text
    assert "dataset has no data in it" not in text
    assert "Strategic Mandate Agreement data" in (TEMPLATES / "postsecondary.html").read_text(encoding="utf-8")


# ---------------- quality gates on the built file ----------------

needs_build = pytest.mark.skipif(not OUT.exists(), reason="site/data/post-secondary.json not built")


@pytest.fixture(scope="module")
def built():
    return json.loads(OUT.read_text(encoding="utf-8"))


def _shares(obj, path=""):
    """Every key ending in pct or named rate/rap/combined/ontario*, with its value."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}"
            if isinstance(v, (int, float)) and not isinstance(v, bool) and (k.endswith("pct") or k in ("rate", "rap", "combined", "ontario_rap", "ontario_combined")):
                yield p, v
            else:
                yield from _shares(v, p)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _shares(v, f"{path}[{i}]")


@needs_build
def test_every_share_is_between_0_and_100(built):
    for inst in built["institutions"]:
        for k in ("detail", "psis_enrol", "psis_grads", "osap"):
            for p, v in _shares(inst.get(k)):
                assert 0 <= v <= 100, (inst["id"], k, p, v)


@needs_build
def test_full_and_part_time_add_up_within_statistics_canada_rounding(built):
    for inst in built["institutions"]:
        e = inst.get("psis_enrol")
        if e and None not in (e["full_time"], e["part_time"], e["total"]):
            assert abs(e["full_time"] + e["part_time"] - e["total"]) <= 6, inst["id"]  # each cell rounded to a multiple of 3
            assert e["ontario"]["part_time_pct"] is not None, inst["id"]


@needs_build
def test_every_figure_has_an_ontario_figure_beside_it_and_its_source_on_the_page(built):
    src = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))
    for inst in built["institutions"]:
        on_page = {s["source_id"] for s in inst["sources"]}
        o = inst.get("osap")
        if o:
            assert o["ontario"] is not None and o["ontario_rap"] is not None, inst["id"]
        if inst.get("psis_grads") and inst["psis_grads"]["stem_pct"] is not None:
            assert inst["psis_grads"]["ontario"]["stem_pct"] is not None, inst["id"]
        if (inst.get("ucass") or {}).get("ratio"):
            assert inst["ucass"]["ratio"]["ontario"]["value"], inst["id"]
        for k in ("detail", "psis_enrol", "psis_grads", "ucass"):
            if inst.get(k):
                sid = inst[k]["source_id"]
                assert sid in on_page and sid in src, (inst["id"], k)
                assert src[sid]["licence"] and src[sid]["retrieved"], sid


@needs_build
def test_ontario_tech_page_data_has_both_locations_and_no_double_count(built):
    ot = next(i for i in built["institutions"] if i["id"] == "ontario-tech-university")
    down = next(c for c in ot["campuses"] if c["name"] == "Downtown Oshawa location")
    assert down["headcount"] == {"n": None, "note": "counted_with"} and down["counted_with"] == "North Oshawa location"
    assert down["note"] and down["note_source"]["url"].startswith("https://")  # the note is shown with its page
    assert ot["detail"]["fields"] and ot["psis_enrol"]["full_time"] and ot["ucass"]["staff"]["all"]
    assert re.match(r"\d{4}/\d{4}$", ot["psis_enrol"]["year"])


# --- OSAP by-program names: UTF-8 read as code page 850 in the 2023 sheets -----------------------------------------

@pytest.mark.parametrize("raw, fixed", [
    ("Administration des affaires - comptabilit\x86\xae", "Administration des affaires - comptabilité"),
    ("H\x86\x88tellerie - Gestion des services d'h\x86\xaebergement", "Hôtellerie - Gestion des services d'hébergement"),
    ("Protection, s\x86\xaecurit\x86\xae et enqu\x86\xacte - s\x86\x94ret\x86\xae", "Protection, sécurité et enquête - sûreté"),
    ("Broadcasting \xd4\xc7\xf4 Radio and Podcasting", "Broadcasting – Radio and Podcasting"),
    ("Children\xd4\xc7\xd6s Media", "Children’s Media"),
    ("Arts culinaires", "Arts culinaires"),
    ("Thérapie respiratoire", "Thérapie respiratoire"),  # already right: left alone
])
def test_program_names_are_repaired(raw, fixed):
    assert ps._unmangle(raw, "t") == fixed


def test_a_program_name_that_cant_be_repaired_stops_the_build():
    with pytest.raises(fetch.SchemaChanged):
        ps._unmangle("Pr\x86\x99mes", "t")


@pytest.mark.skipif(not OUT.exists(), reason="build the data first")
def test_no_built_program_name_is_still_garbled():
    bad = [p["program"] for i in json.loads(OUT.read_text(encoding="utf-8"))["institutions"]
           for p in ((i.get("osap") or {}).get("programs") or []) if re.search("[\x80-\x9f─-╿]|ÔÇ", p["program"])]
    assert bad == []


@pytest.mark.skipif(not OUT.exists(), reason="build the data first")
def test_the_ministry_university_count_tracks_statcan_full_time_not_the_total():
    """Methodology says the Ministry's university count tracks Statistics Canada's full-time count, not full-time plus
    part-time (found 2026-12-09: within 1% at 22 of 23 universities; NOSM's Ministry total is a minimum)."""
    near_ft = near_total = 0
    for i in json.loads(OUT.read_text(encoding="utf-8"))["institutions"]:
        p, n = i.get("psis_enrol"), ((i.get("latest") or {}).get("total") or {}).get("n")
        if i["type"] != "university" or not p or not n or not p.get("full_time") or not p.get("total"):
            continue
        near_ft += abs(n - p["full_time"]) <= 0.02 * p["full_time"]
        near_total += abs(n - p["total"]) <= 0.02 * p["total"]
    assert near_ft >= 20 and near_total <= 2, (near_ft, near_total)
