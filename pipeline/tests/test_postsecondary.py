"""Colleges and universities (pipeline/postsecondary.py): the loaders stop on a changed file, the records are checked
against every list, suppressed values never become 0, and nothing reaches a school's figures."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import pytest

from pipeline import fetch, postsecondary as ps, sources

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "site" / "data"
OUT = DATA / "post-secondary.json"


# ---------------- parsing ----------------

def test_a_suppressed_count_is_none_never_zero_and_a_partly_suppressed_total_is_a_minimum():
    c = ps.Count()
    c.add("*", "t")
    assert c.out() == {"n": None, "note": "suppressed"}
    c.add("*", "t")  # two hidden counts can add up to 18, so together they aren't "fewer than 10"
    assert c.out() == {"n": None, "note": "unpublished"}
    c.add(12, "t")
    assert c.out() == {"n": 12, "note": "at_least"}
    d = ps.Count()
    d.add(5, "t")
    d.add(7.0, "t")
    assert d.out() == {"n": 12, "note": None}
    with pytest.raises(fetch.SchemaChanged):
        d.add("about 40", "t")


KPI = """﻿Graduate Employment Rate at 6 months after graduation (expressed as a percentage),,
,,
College,2021 to 2022 KPI (2020 to 2021 Grads),2022 to 2023 KPI (2021 to 2022 Grads)
Algonquin,84.6,86.3
Hearst Test,*,
Province,83.4,85.8
"""


def test_kpi_tables_parse_and_a_renamed_header_stops_the_build():
    t = ps.parse_kpi_csv(KPI, "kpi")
    assert t["years"] == [{"year": "2021-22", "grads": "2020-21"}, {"year": "2022-23", "grads": "2021-22"}]
    assert t["rows"]["Algonquin"] == [(84.6, None), (86.3, None)]
    assert t["rows"]["Hearst Test"] == [(None, "suppressed"), (None, "missing")]
    with pytest.raises(fetch.SchemaChanged):
        ps.parse_kpi_csv(KPI.replace("2022 to 2023 KPI (2021 to 2022 Grads)", "KPI 2022-23"), "kpi")
    with pytest.raises(fetch.SchemaChanged):
        ps.parse_kpi_csv(KPI.replace("Province", "Ontario"), "kpi")


def _ougs_rows(cell="x"):
    rows = []
    for title in ps.OUGS_TITLES.values():
        rows += [(title + " (and Graduation Year)",), ("Institution", 2019, 2020), ("Hearst", 0.8, cell), ("Province", 0.904, 0.862), (None,)]
    return rows


def test_ougs_x_is_suppressed_and_fractions_become_percent():
    t = ps.parse_ougs(_ougs_rows(), "ougs")
    assert t["six_months"]["years"] == [2019, 2020]
    assert t["six_months"]["rows"]["Hearst"] == [(80.0, None), (None, "suppressed")]
    assert t["two_years"]["rows"]["Province"] == [(90.4, None), (86.2, None)]
    with pytest.raises(fetch.SchemaChanged):
        ps.parse_ougs(_ougs_rows(cell=1.7), "ougs")  # not a share
    with pytest.raises(fetch.SchemaChanged):
        ps.parse_ougs([r for r in _ougs_rows() if not (r and str(r[0]).startswith(ps.OUGS_TITLES["two_years"]))], "ougs")


def _answers(key, counts):
    """One question as the workbook lays it out: 6 months, then 2 years."""
    _, question, answers, _take = ps.OUGS_QUESTIONS[key]
    rows = [(question, None, None, None, None, None), ("8/23.", question, "6 Months", None, "2 Years", None), (None, None, "n", "%", "n", "%")]
    return rows + [(None, a, 1, 0.1, n, 0.1) for a, n in zip([*answers, "Total responses"], counts)]


def _answer_sheets(study=(30, 10, 160, 200), related=(50, 25, 20, 5, 100)):
    return {"Additional Schooling": _answers("further_study", study), "Paid Employment": _answers("related", related)}


TITLE = "2022-23 Ontario University Graduate Survey: Results for 2020-2021 Graduates"


def test_ougs_ontario_answers_are_the_two_year_counts():
    t = ps.parse_ougs_answers(_answer_sheets(), TITLE, "ougs", "2022-23 survey")
    assert t == {"graduates": "2020-21", "further_study": {"n": 40, "of": 200, "pct": 20.0}, "related": {"n": 75, "of": 100, "pct": 75.0}}


def test_ougs_answers_stop_the_build_when_the_file_changes():
    renamed = _answer_sheets()
    renamed["Paid Employment"][3] = (None, "Very related", 1, 0.1, 50, 0.1)
    moved = _answer_sheets()
    moved["Additional Schooling"][1] = (None, ps.OUGS_QUESTIONS["further_study"][1], "2 Years", None, "6 Months", None)
    gone = {**_answer_sheets(), "Paid Employment": []}
    for sheets in (renamed, moved, gone, _answer_sheets(study=(30, 10, 160, 201)), _answer_sheets(related=(50, "x", 20, 5, 100))):
        with pytest.raises(fetch.SchemaChanged):
            ps.parse_ougs_answers(sheets, TITLE, "ougs", "2022-23 survey")
    with pytest.raises(fetch.SchemaChanged):
        ps.parse_ougs_answers(_answer_sheets(), TITLE, "ougs", "2023-24 survey")


OSAP_HEAD = ("Institution ", " 2023 Canada-Ontario Integrated Student Loan Default Rate (2)/(1)", "2023 RAP Usage Rate (3)/(1)",
             "2023 RAP Usage/Canada-Ontario Integrated Student Loan Default Rate (4)/(1)", "(1) # of Canada-Ontario Integrated Student Loan Recipients in 2020-21")


def test_osap_rows_parse_with_the_repayment_assistance_plan_and_a_moved_column_stops_the_build():
    rows = [("title",), OSAP_HEAD, ("ALGONQUIN COLLEGE", 0.0523, 0.15, 0.2, 4835), ("TINY COLLEGE", "*", "*", "*", "*"), ("*",), ("Notes for rates",)]
    t = ps.parse_osap(rows, "osap")
    assert t["ALGONQUIN COLLEGE"] == {"rate": 5.2, "why": None, "rap": 15.0, "rap_why": None, "combined": 20.0, "recipients": 4835}
    assert t["TINY COLLEGE"] == {"rate": None, "why": "suppressed", "rap": None, "rap_why": "suppressed", "combined": None, "recipients": None}
    with pytest.raises(fetch.SchemaChanged):
        ps.parse_osap([rows[0], (OSAP_HEAD[0], OSAP_HEAD[2], OSAP_HEAD[1], *OSAP_HEAD[3:]), *rows[2:]], "osap")


def test_osap_by_program_carries_the_institution_down_and_closes_it_on_its_total():
    head = ("INSTITUTION NAME", "PROGRAM NAME", *OSAP_HEAD[1:])
    rows = [("title",), head, ("*",) * 6,
            ("SENECA COLLEGE ", "Business", 0.05, 0.2, 0.25, 300), ("*", "Nursing", "*", "*", "*", "*"), ("SENECA COLLEGE - all campuses Total", "*", 0.05, 0.2, 0.25, 310),
            ("*",) * 6, ("ONTARIO COLLEGES Total", "*", 0.05, 0.2, 0.25, 9999), ("Notes for rates",)]
    t = ps.parse_osap_programs(rows, "p")
    assert list(t) == ["SENECA COLLEGE"]
    assert t["SENECA COLLEGE"][0] == {"program": "Business", "rate": 5.0, "why": None, "rap": 20.0, "rap_why": None, "combined": 25.0, "recipients": 300}
    assert t["SENECA COLLEGE"][1]["rate"] is None and t["SENECA COLLEGE"][1]["why"] == "suppressed"
    with pytest.raises(fetch.SchemaChanged):  # a total that closes another institution
        ps.parse_osap_programs(rows[:5] + [("OTHER COLLEGE Total", "*", 0.05, 0.2, 0.25, 1)] + rows[6:], "p")


# ---------------- validation against the lists ----------------

def _fixture():
    def count(n):
        c = ps.Count()
        c.add(n, "t")
        return c

    camp = defaultdict(lambda: defaultdict(dict))
    camp["Test College"]["Main (main)"]["2024-25"] = count(500)
    camp["Test College"]["Partner A"]["2024-25"] = count("*")
    status = defaultdict(lambda: defaultdict(dict))
    status["Test College"]["2024-25"] = {"Domestic": count(400), "International": count(100)}
    mcu_c = {"campus": camp, "status": status, "latest": "2024-25", "years": ["2024-25"], "origins": ["Domestic", "International"]}
    mcu_u = {"campus": defaultdict(dict), "status": defaultdict(dict), "latest": "2024-25", "years": ["2024-25"], "origins": ["Domestic", "International"]}
    records = {"verified": "2026-12-08", "ignore": {"osap": [{"name": "RMC", "why": "federal"}]}, "institutions": [{
        "id": "test-college", "type": "college", "name": "Test College", "names": {"mcu": "Test College", "kpi": "Test", "osap": "TEST COLLEGE", "psis": "Test College of Applied Arts", "pfos": "TEST"},
        "osap_also": ["TEST COLL OF APPLIED ARTS"],
        "website": "https://test.example.ca/", "admissions_url": None, "language": None, "language_source": None,
        "campuses": [
            {"mcu": "Main (main)", "name": "Main", "kind": "main", "status": "open", "address": "1 College Way", "city": "Town", "postal_code": "K1A 0B1",
             "source": {"energy": {"organization": "Test College", "property": "Main building"}}},
            {"mcu": "Partner A", "name": "Partner A", "kind": "partner", "status": "ended", "status_source": {"url": "https://test.example.ca/a", "read": "2026-12-08"},
             "address": None, "city": None, "postal_code": None, "source": None},
        ]}]}
    kpi = {"employment": {"source_id": "k", "years": [], "rows": {"Test": [], "Province": []}}}
    ougs = {"source_id": "o", "six_months": {"years": [], "rows": {"Province": []}}, "two_years": {"years": [], "rows": {"Province": []}}}
    osap = {"latest": "2023", "programs": {"TEST COLLEGE": []}, "years": {"2023": {"institutions": {"TEST COLLEGE": {}, "RMC": {}}, "totals": {}},
                                                                     "2021": {"institutions": {"TEST COLL OF APPLIED ARTS": {}}, "totals": {}}}}
    bps = {("Test College", "Main building"): [("1 College Way", "Town", "K1A0B1")]}
    return records, {"college": mcu_c, "university": mcu_u}, kpi, ougs, osap, bps


def test_matching_records_and_lists_pass():
    assert ps.validate(*_fixture(), today="2026-12-08") == []


def test_a_new_campus_in_the_enrolment_file_stops_the_build():
    records, mcu, *rest = _fixture()
    c = ps.Count()
    c.add(40, "t")
    mcu["college"]["campus"]["Test College"]["New Campus"]["2024-25"] = c
    problems = ps.validate(records, mcu, *rest, today="2026-12-08")
    assert any("New Campus" in p for p in problems), problems


def test_a_name_in_a_figures_file_that_matches_nothing_stops_the_build():
    records, mcu, kpi, ougs, osap, bps = _fixture()
    osap["years"]["2021"]["institutions"]["MYSTERY UNIVERSITY"] = {}
    kpi["employment"]["rows"]["Mystery"] = []
    problems = ps.validate(records, mcu, kpi, ougs, osap, bps, today="2026-12-08")
    assert any("MYSTERY UNIVERSITY" in p for p in problems) and any("'Mystery'" in p for p in problems), problems


def test_an_energy_row_that_no_longer_gives_the_address_stops_the_build():
    records, mcu, kpi, ougs, osap, bps = _fixture()
    bps[("Test College", "Main building")] = [("9 Other Road", "Town", "K1A 0B1")]
    problems = ps.validate(records, mcu, kpi, ougs, osap, bps, today="2026-12-08")
    assert any("energy-file row" in p for p in problems), problems


def test_an_address_needs_a_dated_source_and_a_closed_campus_needs_its_source():
    records, *rest = _fixture()
    camp = records["institutions"][0]["campuses"]
    camp[0]["source"] = {"url": "https://test.example.ca/campus", "read": "2027-01-01"}  # read in the future
    camp[1]["status_source"] = None
    problems = ps.validate(records, *rest, today="2026-12-08")
    assert any("an address needs its source" in p for p in problems) and any("closed or paused" in p for p in problems), problems


def test_a_campus_note_or_announced_closing_needs_two_readers_and_a_page():
    records, *rest = _fixture()
    camp = records["institutions"][0]["campuses"][0]
    page = {"url": "https://test.example.ca/closing", "read": "2026-12-08", "read_by": "first", "checked_by": "second", "checked_on": "2026-12-08"}
    camp.update(note="The college plans to close this campus in 2027.", note_source=page)
    assert ps.validate(records, *rest, today="2026-12-08") == []
    camp["note_source"] = {**page, "checked_by": "first"}
    assert any("a note needs its source" in p for p in ps.validate(records, *rest, today="2026-12-08"))
    del camp["note"], camp["note_source"]
    camp.update(status="announced", status_source=page)
    assert ps.validate(records, *rest, today="2026-12-08") == []
    camp["status_source"] = None
    assert any("needs its source" in p for p in ps.validate(records, *rest, today="2026-12-08"))


def test_a_campus_announced_as_closing_leaves_the_map():
    from pipeline.ps_discovery import mapped
    campus = {"status": "open", "kind": "campus", "pin": True}
    assert mapped(campus) and not mapped({**campus, "status": "announced"})


# ---------------- nearest campuses ----------------

def test_nearest_campus_counts_main_campuses_and_campuses_only():
    insts = [
        {"id": "far-college", "type": "college", "campuses": [{"pin": True, "kind": "main", "affiliated": False, "status": "open", "lat": 43.0, "lon": -80.0}]},
        {"id": "near-partner", "type": "college", "campuses": [
            {"pin": True, "kind": "partner", "affiliated": False, "status": "open", "lat": 43.65, "lon": -79.38},
            {"pin": True, "kind": "campus", "affiliated": False, "status": "ended", "lat": 43.651, "lon": -79.381},
            {"pin": False, "kind": "campus", "affiliated": False, "status": "open", "lat": None, "lon": None}]},
        {"id": "uni", "type": "university", "campuses": [
            {"pin": True, "kind": "campus", "affiliated": True, "status": "open", "lat": 43.65, "lon": -79.38},
            {"pin": True, "kind": "main", "affiliated": False, "status": "open", "lat": 43.7, "lon": -79.4}]},
    ]
    schools = [{"bsid": "1", "level": "secondary", "lat": 43.65, "lon": -79.38}, {"bsid": "2", "level": "elementary", "lat": 43.65, "lon": -79.38}]
    near = ps.nearest(schools, insts)
    assert set(near) == {"1"}
    assert near["1"]["c"][:2] == ["far-college", 0]
    assert near["1"]["u"][:2] == ["uni", 1]
    assert 5 < near["1"]["u"][2] < 7


def test_a_campus_with_no_pin_is_measured_to_its_town_postal_area_and_says_so():
    # Brock's own address can't be placed: without a stand-in, a St. Catharines high school was told its nearest
    # university was McMaster, in Hamilton
    insts = [
        {"id": "far", "type": "university", "campuses": [{"pin": True, "kind": "main", "affiliated": False, "status": "open", "lat": 43.26, "lon": -79.92}]},
        {"id": "here", "type": "university", "campuses": [{"pin": False, "kind": "main", "affiliated": False, "status": "open", "lat": None, "lon": None, "fsa": "L2S"}]},
        {"id": "rural", "type": "college", "campuses": [{"pin": False, "kind": "main", "affiliated": False, "status": "open", "lat": None, "lon": None, "fsa": "L0S"}]},
    ]
    school = [{"bsid": "1", "level": "secondary", "lat": 43.14, "lon": -79.26}]
    without = ps.nearest(school, insts)
    assert without["1"]["u"][0] == "far" and len(without["1"]["u"]) == 3 and "c" not in without["1"]
    stand_in = {"L2S": (43.12, -79.24)}  # a rural area (second character 0) never stands in: town_points leaves it out
    near = ps.nearest(school, insts, stand_in)
    assert near["1"]["u"][0] == "here" and near["1"]["u"][3] == "L2S" and near["1"]["u"][2] < 5
    assert "c" not in near["1"]


def test_town_points_leave_out_rural_postal_areas():
    import geopandas as gpd
    from shapely.geometry import box
    gdf = gpd.GeoDataFrame({"fsa": ["L2S", "L0S"]}, geometry=[box(-79.3, 43.1, -79.2, 43.2), box(-80, 43, -79, 44)], crs="EPSG:4326")
    pts = ps.town_points(gdf)
    assert set(pts) == {"L2S"}
    lat, lon = pts["L2S"]
    assert 43.1 < lat < 43.2 and -79.3 < lon < -79.2


# ---------------- the built data ----------------

needs_build = pytest.mark.skipif(not OUT.exists(), reason="site/data/post-secondary.json not built")


@pytest.fixture(scope="module")
def built():
    return json.loads(OUT.read_text(encoding="utf-8"))


@needs_build
def test_every_institution_names_only_sources_in_the_sources_table(built):
    src = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))
    ids = {r["id"] for r in sources.all_resources()}
    for inst in built["institutions"]:
        used = {inst["enrolment_source"]} | {m["source_id"] for m in (inst["kpi"] or {}).values()}
        if inst["type"] == "university":
            used.add(built["ougs_ontario"]["source_id"])
        if inst["osap"]:
            used |= {r["source_id"] for r in inst["osap"]["series"]}
        for k in ("detail", "psis_enrol", "psis_grads", "ucass"):
            if inst.get(k):
                used.add(inst[k]["source_id"])
        assert used <= ids and used <= set(src), (inst["id"], used - set(src))
        assert used <= {s["source_id"] for s in inst["sources"]}, inst["id"]


@needs_build
def test_the_ontario_survey_answers_read_by_hand(built):
    """Additional Schooling and Paid Employment sheets, '2 Years' columns, read on 2026-12-18."""
    o = built["ougs_ontario"]
    assert (o["graduates"], o["survey"]) == ("2020-21", "2022-23 survey")
    assert (o["further_study"]["n"], o["further_study"]["of"]) == (6369 + 1504, 30456)
    assert (o["related"]["n"], o["related"]["of"]) == (12006 + 7714, 25264)


@needs_build
def test_suppressed_values_are_none_never_zero(built):
    for inst in built["institutions"]:
        for c in inst["campuses"]:
            assert not (c["headcount"]["note"] == "suppressed" and c["headcount"]["n"] is not None), (inst["id"], c["mcu"])
        for r in inst["trend"]:
            for k in ("total", "domestic", "international"):
                assert not (r[k]["note"] == "suppressed" and r[k]["n"] is not None), (inst["id"], r["year"], k)
        for m in (inst["kpi"] or {}).values():
            for r in m["series"]:
                assert (r["value"] is None) == (r["why"] is not None), (inst["id"], r)


@needs_build
def test_every_pin_has_its_postal_area_and_open_status(built):
    for inst in built["institutions"]:
        for c in inst["campuses"]:
            if c["pin"]:
                assert c["fsa"] and c["fsa"] == c["postal_code"][:3] and c["status"] == "open" and c["kind"] in ps.PIN_KINDS, (inst["id"], c["mcu"])
            else:
                assert c["lat"] is None, (inst["id"], c["mcu"])


@needs_build
def test_institutions_never_enter_the_schools_data(built):
    idx = json.loads((DATA / "schools-index.json").read_text(encoding="utf-8"))
    ps_ids = {i["id"] for i in built["institutions"]}
    assert not ps_ids & {r["id"] for r in idx}
    sample = next((DATA / "schools").glob("*.json"))
    assert "ps_near" not in json.loads(sample.read_text(encoding="utf-8"))
    schools = {p.stem for p in (DATA / "schools").glob("*.json")}
    assert set(built["near"]) <= schools


# ---------------- placing campuses ----------------

def test_addresses_are_asked_the_way_the_geolocator_reads_them():
    assert ps.query_forms("280-33 City Centre Dr.", "Mississauga") == [("33 City Centre Dr.", "Mississauga"), ("33 City Centre Drive", "Mississauga")]
    assert ps.query_forms("24 Queen St. East (A-101 Welcome Centre)", "Brampton")[-1] == ("24 Queen Street East", "Brampton")
    assert ps.query_forms("One Georgian Drive", "Barrie") == [("1 Georgian Drive", "Barrie")]
    assert ps.query_forms("21, boulevard Lasalle", "Sudbury") == [("21 Lasalle Boulevard", "Sudbury")]
    assert ("481 Barton Street", "Hamilton") in ps.query_forms("481 Barton Street", "Stoney Creek")
    assert ps.query_forms("211 Consumers Rd, Unit 1000", "North York")[0] == ("211 Consumers Rd", "North York")


@pytest.mark.parametrize("asked,answer,ok", [
    ("395 Theriault Boulevard", "395 Lonergan Boulevard, City Of Timmins, Ontario", False),
    ("140 Government Road East", "140 Government Road West, Town Of Kirkland Lake, Ontario", False),
    ("100 College Drive", "100 College Street, Township Of North Dundas, Ontario", False),
    ("59 St. George Street", "59 George Street, City Of Toronto, Ontario", False),
    ("100 Niagara College Boulevard", "100 Niagara Street, City Of Welland, Ontario", False),
    ("60 9e Rue", "60 9 Street, Town Of Hearst, Ontario", True),
    ("1001 Grand Ave. W.", "1001 Grand Avenue West, Municipality Of Chatham-Kent, Ontario", True),
    ("27 King's College Circle", "27 Kings College Circle, City Of Toronto, Ontario", True),
    ("9500 Airport Rd", "9500 Airport Road West, City Of Hamilton, Ontario", True),  # no direction given: any
])
def test_an_answer_on_another_street_is_never_a_pin(asked, answer, ok):
    assert ps.same_street(asked, answer) is ok


# When the geolocator's address service doesn't know a campus street, its general search's OpenStreetMap features
# place the pin, held to the same tests (Niagara College's Welland campus had no pin until 2026-12-09).
WELLAND = (-79.26508, 43.01537)
NIAGARA_ST = {"lat": 42.994119, "lon": -79.252681, "qualifier": "INTERPOLATED_POSITION", "title": "100 Niagara Street, City Of Welland, Ontario"}


def _outline_around(lon, lat, metres=600):
    from pyproj import Transformer
    from shapely.geometry import Point
    from pipeline import config
    x, y = Transformer.from_crs(config.GEO_CRS, config.PROJECTED_CRS, always_xy=True).transform(lon, lat)
    return {"L3C": Point(x, y).buffer(metres)}


def _feature(name, lon, lat):
    m = ps.geocoding.OSM_ADDRESS.search(name)
    return {"name": name, "title": f"{m[1]} {m[2]}", "lat": lat, "lon": lon, "category": "Amenity"}


def _cache(*features):
    return {"100 Niagara College Boulevard, Welland, Ontario": [NIAGARA_ST],
            "search:100 Niagara College Boulevard, Welland": list(features)}


def test_an_openstreetmap_feature_at_the_address_places_the_campus_the_locate_service_cant():
    hit, why = ps.place_campus("100 Niagara College Boulevard", "Welland", "L3C", _outline_around(*WELLAND),
                               _cache(_feature("Niagara College, 100, Niagara College Boulevard", *WELLAND)), ("Niagara College", "Welland Campus"))
    assert why == "" and hit["via"] == "osm" and (hit["lon"], hit["lat"]) == WELLAND


def test_an_openstreetmap_feature_on_another_street_or_far_away_is_never_a_pin():
    other = _feature("Something, 100, Niagara Street", *WELLAND)
    far = _feature("Niagara College, 100, Niagara College Boulevard", -79.0, 43.3)
    hit, why = ps.place_campus("100 Niagara College Boulevard", "Welland", "L3C", _outline_around(*WELLAND), _cache(other, far))
    assert hit is None and "km from postal area L3C" in why


def test_where_several_features_share_the_address_the_one_naming_the_institution_wins():
    shop = _feature("Subway, 376, Wallbridge-Loyalist Road", -77.42991, 44.15588)
    college = _feature("Loyalist College, 376, Wallbridge-Loyalist Road", -77.43026, 44.15719)
    cache = {"376 Wallbridge-Loyalist Road, Belleville, Ontario": [], "search:376 Wallbridge-Loyalist Road, Belleville": [shop, college]}
    outline = _outline_around(-77.43, 44.156)
    hit, _ = ps.place_campus("376 Wallbridge-Loyalist Road", "Belleville", "L3C", outline, cache, ("Loyalist College", "Main Campus"))
    assert hit["title"].startswith("Loyalist College")


@pytest.mark.parametrize("name,title", [
    ("Niagara College, 100, Niagara College Boulevard", "100 Niagara College Boulevard"),
    ("Collège Boréal - Timmins Campus, 395, Thériault Boulevard", "395 Thériault Boulevard"),
    ("School of Pharmacy, 10A, Victoria Street South", "10A Victoria Street South"),
    ("Craig Street, Perth, Lanark County", None),  # a street, no house number: never an address
])
def test_a_features_own_address_is_read_from_the_end_of_its_name(name, title):
    m = ps.geocoding.OSM_ADDRESS.search(name)
    assert (f"{m[1]} {m[2]}" if m else None) == title


# ---------------- fee pages (H1): optional, shown only once a second reader has checked them ----------------

def _fees(**kw):
    records, *rest = _fixture()
    records["institutions"][0].update(kw)
    return ps.validate(records, *rest, today="2026-12-08"), records["institutions"][0]


GOOD_FEES = dict(fees_url="https://test.example.ca/fees", fees_read="2026-12-08", fees_read_by="Ana", fees_checked_by="Ben", fees_checked_on="2026-12-08")


def test_fee_fields_are_optional_and_null_by_default():
    problems, inst = _fees()
    assert problems == [] and ps._fees_view(inst) is None
    assert ps._fees_view({**inst, "fees_url": None, "fees_read": None}) is None


def test_a_fee_page_is_shown_only_once_a_different_person_has_checked_it():
    problems, inst = _fees(**GOOD_FEES)
    assert problems == []
    assert ps._fees_view(inst) == {"url": "https://test.example.ca/fees", "intl_url": None, "read": "2026-12-08", "checked_on": "2026-12-08"}
    assert ps._fees_view({**inst, "fees_checked_by": None}) is None  # read but not yet checked
    assert ps._fees_view({**inst, "fees_checked_by": "Ana"}) is None  # the same reader is not a second reader


@pytest.mark.parametrize("change, word", [
    ({"fees_url": "not a url"}, "fees_url"),
    ({"fees_read": None}, "fees_read"),
    ({"fees_read_by": None}, "fees_read_by"),
    ({"fees_checked_by": "Ana"}, "second reader"),
    ({"fees_checked_on": None}, "fees_checked_on"),
    ({"fees_url": None, "fees_intl_url": None}, "fees_url"),
    ({"fees_intl_url": "ftp://x"}, "fees_intl_url"),
])
def test_a_bad_fee_record_stops_the_build(change, word):
    problems, _inst = _fees(**{**GOOD_FEES, **change})
    assert any(word in p for p in problems), problems


# ---------------- enrolment split (G6): own and partner campuses, from the Campus sheet only ----------------

def _cnt(n):
    c = ps.Count()
    c.add(n, "t")
    return c


def _rows(**by_label):
    return {label: {y: _cnt(v) for y, v in years.items()} for label, years in by_label.items()}


def _trend(**totals):
    return [{"year": y, "total": {"n": n, "note": None}, "domestic": {"n": None, "note": None}, "international": {"n": None, "note": None}} for y, n in totals.items()]


def test_a_college_with_no_partner_campus_gets_no_split():
    assert ps.campus_split(_rows(M={"2024-25": 10}), _trend(**{"2024-25": 10}), set(), {"M"}) is None


def test_students_split_into_own_and_partner_campuses_and_the_share_is_calculated():
    rows = _rows(M={"2023-24": 600, "2024-25": 500}, P={"2023-24": 100, "2024-25": 250}, Old={"2023-24": 50})
    sp = ps.campus_split(rows, _trend(**{"2023-24": 750, "2024-25": 750}), {"P"}, {"M"})
    a, b = sp["years"]
    assert (a["own"], a["partner"], a["other"], a["split"]) == (600, 100, 50, True)  # a campus the records don't list is "other", never guessed
    assert (b["own"], b["partner"], b["other"]) == (500, 250, 0)
    assert sp["share"] == {"year": "2024-25", "pct": 33, "partner": 250, "total": 750, "over": True}
    assert sp["any_other"] is True and sp["all_split"] is True


def test_the_share_sentence_needs_more_than_a_quarter():
    sp = ps.campus_split(_rows(M={"2024-25": 75}, P={"2024-25": 25}), _trend(**{"2024-25": 100}), {"P"}, {"M"})
    assert sp["share"]["pct"] == 25 and sp["share"]["over"] is False  # exactly 25% is not more than 25%
    sp = ps.campus_split(_rows(M={"2024-25": 74}, P={"2024-25": 26}), _trend(**{"2024-25": 100}), {"P"}, {"M"})
    assert sp["share"]["over"] is True


def test_a_year_without_usable_campus_detail_shows_the_total_only():
    rows = _rows(M={"2023-24": 90, "2024-25": 80}, P={"2024-25": 20})
    rows["M"]["2022-23"] = _cnt(5)  # campus rows that don't add up to the Status total
    s = ps.Count()
    s.add("*", "t")
    rows["P"]["2022-23"] = s  # a suppressed count
    sp = ps.campus_split(rows, _trend(**{"2021-22": 40, "2022-23": 40, "2023-24": 100, "2024-25": 100}), {"P"}, {"M"})
    by = {y["year"]: y for y in sp["years"]}
    assert not by["2021-22"]["split"] and by["2021-22"]["own"] is None  # no campus rows at all
    assert not by["2022-23"]["split"]
    assert not by["2023-24"]["split"]  # 90 != 100
    assert by["2024-25"]["split"] and sp["all_split"] is False


# ---------------- partner-campus KPIs (G5): optional, shown only once a second reader has checked them ----------------

GOOD_CKPI = dict(url="https://test.example.ca/kpi", read="2026-12-08", read_by="Ana", checked_by="Ben", checked_on="2026-12-08", period="2023-24",
                 employment_rate=81, satisfaction_rate=None, graduation_rate=72.4)


def _ckpi(change=None, kind="partner"):
    records, *rest = _fixture()
    c = records["institutions"][0]["campuses"][1]
    c["kind"] = kind
    if change is not None:
        c["kpi"] = {**GOOD_CKPI, **change} if isinstance(change, dict) else change
    return ps.validate(records, *rest, today="2026-12-08"), c


def test_campus_kpis_are_optional_and_absent_by_default():
    problems, c = _ckpi()
    assert problems == [] and ps._campus_kpi_view(c) is None
    assert _ckpi(None)[0] == []


def test_a_campus_kpi_record_is_shown_only_once_a_different_person_has_checked_it():
    problems, c = _ckpi({})
    assert problems == []
    assert ps._campus_kpi_view(c) == {"url": "https://test.example.ca/kpi", "read": "2026-12-08", "checked_on": "2026-12-08", "period": "2023-24",
                                      "employment_rate": 81.0, "satisfaction_rate": None, "graduation_rate": 72.4}
    assert ps._campus_kpi_view({"kpi": {**GOOD_CKPI, "checked_by": None, "checked_on": None}}) is None
    assert ps._campus_kpi_view({"kpi": {**GOOD_CKPI, "checked_by": "Ana"}}) is None


@pytest.mark.parametrize("change, word", [
    ({"url": "nope"}, "page URL"),
    ({"read": "2099-01-01"}, "read"),
    ({"read_by": None}, "read_by"),
    ({"checked_by": "Ana"}, "second reader"),
    ({"checked_on": None}, "checked_on"),
    ({"checked_on": "2099-01-01"}, "checked_on"),
    ({"checked_by": None}, "checked_by"),
    ({"period": ""}, "period"),
    ({"employment_rate": 101}, "employment_rate"),
    ({"graduation_rate": "81%"}, "graduation_rate"),
    ({"extra": 1}, "unknown"),
])
def test_a_bad_campus_kpi_record_stops_the_build(change, word):
    problems, _c = _ckpi(change)
    assert any(word in p for p in problems), problems


def test_a_campus_kpi_record_is_only_for_a_partner_campus():
    problems, _c = _ckpi({}, kind="campus")
    assert any("only for a partner campus" in p for p in problems), problems


# ---------------- the page pieces: rendered from a fixture, not real data ----------------

def _render(macro_call, **ctx):
    import sys
    sys.path.insert(0, str(ROOT / "site"))
    import i18n
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    i18n.use("en")
    env = Environment(loader=FileSystemLoader(ROOT / "site" / "templates"), autoescape=select_autoescape(["html"]), trim_blocks=True, lstrip_blocks=True)
    env.globals.update(pct=i18n.pct, _=i18n._, _h=i18n._h)
    env.filters["num"] = i18n.num
    env.filters["long_date"] = lambda v: v
    return env.from_string('{% from "_ps_trends.html" import trend_split, campus_kpi %}' + macro_call).render(**ctx)


def test_a_checked_campus_kpi_line_says_not_published_for_a_null_rate_and_links_the_page():
    html = _render("{{ campus_kpi(k, 'Test College') }}", k=ps._campus_kpi_view({"kpi": GOOD_CKPI}))
    assert "Graduate employment" in html and "81%" in html and "72.4%" in html
    assert "satisfaction <span class=\"muted\">not published</span>" in html
    assert "(2023-24)" in html and "Test College’s own KPI page, read 2026-12-08" in html and 'href="https://test.example.ca/kpi"' in html


def test_the_trend_component_shows_the_split_table_and_the_sentence_only_when_given():
    sp = ps.campus_split(_rows(M={"2024-25": 500}, P={"2024-25": 250}), _trend(**{"2024-25": 750}), {"P"}, {"M"})
    tv = {"panels": [{"key": "all", "label": "All students", "svg": "<svg></svg>"},
                     {"key": "domestic", "label": "Domestic students", "svg": "<svg></svg>", "rows": [{"year": "2024-25", "value": {"n": 600, "note": None}}]}],
          "years": sp["years"], "any_other": False, "all_split": True, "sentence": sp["share"]}
    html = _render("{{ trend_split(tv, 'Test College', 'src-x') }}", tv=tv)
    assert "Own campuses" in html and "Partner campuses" in html and "data-ps-partner-share" in html
    assert "In 2024-25, 33% of Test College’s students were at partner campuses run with private colleges." in html
    assert "Calculated by this site from the Ministry’s enrolment file." in html
    html = _render("{{ trend_split(tv, 'Test College', 'src-x') }}", tv={**tv, "sentence": None})
    assert "data-ps-partner-share" not in html
