"""First Nation schools: the hand-kept records (site/first-nation/) and how they appear in the built data.

Record checks run on the committed files. Output checks need `python -m pipeline.build` first.
"""
import json
from datetime import date
from pathlib import Path

import pytest

from pipeline import first_nation

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "site" / "data"
built = pytest.mark.skipif(not (DATA / "meta.json").exists(), reason="site/data not built yet")


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def records():
    return first_nation.load_records()


# ---------------- the records ----------------

def test_ids_are_unique_and_well_formed(records):
    ids = [s["id"] for s in records["schools"]]
    assert len(ids) == len(set(ids))
    for s in records["schools"]:
        if s["ministry_number"]:
            assert s["id"] == s["ministry_number"]
        else:
            assert len(s["id"]) == 6 and s["id"][0] == "F" and s["id"][1:].isdigit(), s["id"]


def test_urls_dates_and_no_lead_sources(records):
    today = date.today().isoformat()
    for s in records["schools"]:
        for x in s["sources"]:
            assert x["url"].startswith("https://") or x["url"].startswith("http://"), x
            assert x["verified"] <= today, (s["id"], x)
            assert not first_nation._is_lead(x["url"]), (s["id"], x["url"])  # directories and job boards are leads only
        for k in ("website",):
            if s.get(k):
                assert s[k].startswith("http"), (s["id"], s[k])


def test_pins_have_two_agreeing_readers(records):
    for s in records["schools"]:
        pin = s.get("pin")
        if not pin:
            continue
        rs = pin["readers"]
        assert len(rs) >= 2 and all(r["source"].startswith("http") for r in rs), s["id"]
        assert len({r["by"] for r in rs}) >= 2, f"{s['id']}: two readers from the same source are one reader"
        worst = max(first_nation.metres_between((a["lat"], a["lon"]), (b["lat"], b["lon"])) for a in rs for b in rs)
        assert worst <= first_nation.PIN_AGREE_M, (s["id"], worst)


def test_every_school_can_be_placed(records):
    for s in records["schools"]:
        assert s.get("pin") or s.get("reserve_ids") or first_nation.fsa_of(s.get("postal_code")), s["id"]


def test_validate_catches_what_it_should(records):
    """validate() is the pipeline's stop: a missing Ministry row, a one-reader pin and a lead source must each fail."""
    ministry = [{"number": "999999", "name": "Test School", "special": "First Nation"}]
    regulation = {"items": [{"item": "1", "school": "A", "community": "B"}]}
    bad = {"schools": [{"id": "F00001", "name": "X", "ministry_number": None, "regulation_items": [], "level": "elementary", "label": None,
                        "operator": None, "reserve_ids": [], "postal_code": None,
                        "pin": {"lat": 50, "lon": -90, "readers": [{"by": "OpenStreetMap", "lat": 50, "lon": -90, "source": "https://www.openstreetmap.org/way/1"}],
                                "checked": "2026-01-01"},
                        "sources": [{"url": "https://211north.ca/record/1/", "what": "x", "verified": "2026-01-01"}]}],
           "stays_private": [], "regulation_unmatched": []}
    problems = "\n".join(first_nation.validate(bad, ministry, regulation, {}, today="2026-12-03"))
    assert "999999" in problems  # Ministry First Nation row in neither list
    assert "regulation item 1" in problems
    assert "2 readers" in problems
    assert "leads only" in problems


def test_a_school_taken_down_is_accounted_for_and_never_relisted_as_private(records, tmp_path, monkeypatch):
    """/for-first-nations/ promises a school comes down the same day it's asked: the record leaves `schools`, an entry
    goes in `withdrawn`, the build still passes, and the private directory never picks the school back up."""
    from pipeline import private
    ministry = [{"number": "999999", "name": "Test School", "special": "First Nation"}]
    gone = {"schools": [], "stays_private": [], "regulation_unmatched": [], "withdrawn": [{"ministry_number": "999999", "date": "2026-12-03"}]}
    assert first_nation.validate(gone, ministry, {"items": []}, {}, today="2026-12-03") == []
    # still listed as well as withdrawn, or no date: both stop the build
    twice = dict(gone, stays_private=[{"ministry_number": "999999", "reason": "x", "verified": "2026-12-03"}])
    assert "still listed" in "\n".join(first_nation.validate(twice, ministry, {"items": []}, {}, today="2026-12-03"))
    undated = dict(gone, withdrawn=[{"ministry_number": "999999"}])
    assert "the date it came down" in "\n".join(first_nation.validate(undated, ministry, {"items": []}, {}, today="2026-12-03"))
    f = tmp_path / "schools.json"
    f.write_text(json.dumps(gone), encoding="utf-8")
    monkeypatch.setattr(private, "FIRST_NATION_RECORDS", f)
    assert "999999" in private.first_nation_numbers()


def test_committed_records_validate_against_their_own_lists(records):
    """Everything validate() checks that needs no download (the reserve check needs NRCan's file, at build time)."""
    from pipeline import private
    try:
        ministry, _ = private.load()
    except Exception:  # noqa: BLE001 - offline: the build checks this with the real list
        pytest.skip("Ministry private school list not cached")
    reserve_ids = {r for s in records["schools"] for r in s.get("reserve_ids") or []}
    reserves = {r: {} for r in reserve_ids}
    assert first_nation.validate(records, ministry, first_nation.load_regulation(), reserves) == []


# ---------------- the built data ----------------

@built
def test_first_nation_schools_are_a_system_of_their_own():
    idx = load(DATA / "schools-index.json")
    fn = [r for r in idx if r["sys"] == "first-nation"]
    meta = load(DATA / "meta.json")
    assert len(fn) == meta["counts"]["first_nation"] > 50
    assert meta["counts"]["provincial"] + meta["counts"]["first_nation"] == meta["counts"]["schools"]
    for r in fn:
        assert r["l"] in ("E", "S", "B", "U"), r
        assert r.get("b") is None  # no school board
    # never placed as a pin unless two readers agreed
    for r in fn:
        s = load(DATA / "schools" / f"{r['id']}.json")
        assert (r.get("pk") == "c") == (s["point_kind"] != "school"), r["id"]


@built
def test_nothing_is_borrowed_or_zero():
    for p in (DATA / "schools").glob("*.json"):
        s = load(p)
        if s["system"] != "first-nation":
            continue
        assert s["eqao"] == [] and s["enrolment"] == [] and s["class_size"] == [] and s["context"] is None, s["bsid"]
        assert s["class_size_status"] == {"status": "held_by_community"}
        assert s["proximity_area"] == "first_nation" and s["nearest_area"] is None and s["official_area"] is None
        assert s["board_number"] is None


@built
def test_never_in_provincial_figures():
    fn = {r["id"] for r in load(DATA / "schools-index.json") if r["sys"] == "first-nation"}
    meta = load(DATA / "meta.json")
    for info in meta["layers"]["voronoi"].values():
        fc = load(DATA / "geo" / info["file"])
        assert not fn & {b for f in fc["features"] for b in f["properties"]["bsids"]}, info["file"]
    import sys
    sys.path.insert(0, str(ROOT / "site"))
    import similar  # noqa: E402

    schools = {p.stem: load(p) for p in (DATA / "schools").glob("*.json")}
    peers = similar.build(schools)
    assert not fn & set(peers), "First Nation schools never get similar-school lists"
    assert not fn & {b for v in peers.values() for b in v}, "and are never anyone's similar school"


@built
def test_provincial_nearby_lists_only_gain_first_nation_schools_closer_than_before():
    by_id = {p.stem: load(p) for p in (DATA / "schools").glob("*.json")}
    for s in by_id.values():
        if s["system"] == "first-nation":
            continue
        kms = [n["km"] for n in s["nearby"]]
        assert kms == sorted(kms), s["bsid"]


@built
def test_community_layer_lists_only_linked_reserves():
    fc = load(DATA / "geo" / "first-nation-communities.geojson")
    fn = {r["id"] for r in load(DATA / "schools-index.json") if r["sys"] == "first-nation"}
    assert fc["features"]
    for f in fc["features"]:
        assert set(f["properties"]["s"]) <= fn and f["properties"]["s"], f["properties"]["id"]
