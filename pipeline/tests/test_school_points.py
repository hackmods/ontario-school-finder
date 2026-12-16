"""School points far from their own street address (pipeline/school-points.json, pipeline.build.fix_points).

The two known cases are real: the Ministry put St Francis de Sales (4 Ross Street, Smiths Falls) 1.7 km from its
address, and both St Matthew schools (323 Augustus Street, Cornwall) 1.4 km from theirs; the National Address Register
and the Natural Resources Canada geolocator agree on each address to within about 30 m."""
from pipeline import build, sources


def school(**kw):
    return {"bsid": "791938", "name": "St Francis de Sales Separate School", "address": "4 Ross Street", "geocoded": False,
            "lat": 44.89, "lon": -76.0, "coord_source": "sif-2025", **kw}


FIX = {"791938": {"address": "4 ROSS STREET", "lat": 44.9050, "lon": -76.0110, "register": "4 Ross St, Smiths Falls",
                  "geolocator": "4 Ross Street West, Town Of Smiths Falls, Ontario", "precision": "INTERPOLATED_POSITION", "agree_m": 29}}


def test_a_point_far_from_its_address_moves_there_and_says_so():
    s = school()
    moved, stale = build.fix_points([s], FIX)
    assert (s["lat"], s["lon"]) == (44.9050, -76.0110)
    assert s["geocoded"] and s["coord_fix"] == "address" and s["coord_agree_m"] == 29
    assert s["coord_source"] == sources.NAR_RESOURCE["id"]
    assert 1.7 < s["coord_off_km"] < 2.0 and "from its street address" in s["coord_note"]
    assert stale == [] and moved[0]["from"] == [44.89, -76.0] and moved[0]["register"] == "4 Ross St, Smiths Falls"


def test_a_fix_lapses_when_the_address_changes_or_the_ministry_point_is_corrected():
    moved, stale = build.fix_points([s := school(address="12 Main Street")], FIX)
    assert moved == [] and s["lat"] == 44.89 and "12 Main Street" in stale[0]["why"]
    moved, stale = build.fix_points([s := school(lat=44.9051, lon=-76.0112)], FIX)
    assert moved == [] and s["lon"] == -76.0112 and "m from the address" in stale[0]["why"]


def test_a_school_already_placed_by_address_and_a_school_without_a_fix_are_left_alone():
    placed, other = school(geocoded=True), school(bsid="000001")
    assert build.fix_points([placed, other], FIX) == ([], [])
    assert placed["lat"] == other["lat"] == 44.89


def test_every_recorded_fix_names_both_sources_and_moves_a_school_over_1_km():
    fixes = build.load_point_fixes()
    assert {"791938", "765428", "726176"} <= set(fixes)  # Smiths Falls, Cornwall (elementary and secondary)
    for bsid, f in fixes.items():
        assert bsid.isdigit() and len(bsid) == 6, bsid
        assert f["address"] and f["register"] and f["geolocator"].endswith("Ontario"), bsid
        assert 0 <= f["agree_m"] <= 300, bsid  # the geolocator agrees with the register
        assert build._km(tuple(f["ministry"]), (f["lat"], f["lon"])) > 1, bsid  # and both disagree with the Ministry
        assert 41.5 < f["lat"] < 57.5 and -95.5 < f["lon"] < -74.0, bsid
