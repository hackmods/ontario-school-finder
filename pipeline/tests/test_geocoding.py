"""Placing addresses with the geolocator (pipeline/geocoding.py): an answer on another street is never a pin.

The address pairs below are real: the asked address from the Ministry's lists, the answer from the geolocator."""
import json

import pytest
from shapely.geometry import box

from pipeline import build, config, geocoding, private


# ---------------- same street ----------------

@pytest.mark.parametrize("asked,town,answer", [
    ("805 SHELBORNE ST", "London", "805 Shelborne Street, City Of London, Ontario"),
    ("20 Tangreen Crt.", "Toronto", "20 Tangreen Court, City Of Toronto, Ontario"),
    ("161 Louis-Pasteur Prvt", "Ottawa", "161 Louis Pasteur Private, City Of Ottawa, Ontario"),
    ("2723 ST. CLAIR EAST AVE.", "East York", "2723 St Clair Avenue East, City Of Toronto, Ontario"),
    ("5700 St Yonge", "North York", "5700 Yonge Street, City Of Toronto, Ontario"),
    ("999 LAKESHORE RD EAST", "Mississauga", "999 Lakeshore Road East, City Of Mississauga, Ontario"),
    ("15 Nebula Star Way", "North York", "15 Nebula Starway, City Of Toronto, Ontario"),
    ("600 E C Row ouest avenue", "Windsor", "600 E C Row Avenue West, City Of Windsor, Ontario"),
    ("13 S Elizabeth Street", "Teeswater", "13 Elizabeth Street South, Municipality Of South Bruce, Ontario"),
    ("3300 Ninth Line", "Oakville", "3300 9th Line, Town Of Oakville, Ontario"),
    ("2447 Three Bridges Road 4", "Elmira", "2447 3 Bridges Road, Township Of Woolwich, Ontario"),
    ("337 Bell Mill Side Road", "Courtland", "337 Bell Mill Sideroad, Norfolk County, Ontario"),
    ("1978 2nd Concession W RR 1", "Lynden", "1978 Concession 2 West, City Of Hamilton, Ontario"),
    # the private list ends some rural addresses with the rural route: "Line 76 1" is Line 76, RR 1
    ("4036 Line 76 1", "Newton", "4036 76 Line, Township Of Perth East, Ontario"),
    ("2740 Chalmers-Forrest Road 1", "Millbank", "2740 Chalmers Forrest Road, Township Of Wellesley, Ontario"),
    ("7021 Perth Rd 147 2", "Atwood", "7021 Perth Road 147, Municipality Of North Perth, Ontario"),
    ("4852 Line 72 2", "Milverton", "4852 Perth Line 72, Township Of Perth East, Ontario"),
    ("7573 Sideroad 3 East 6", "Mount Forest", "7573 Sideroad 3 East, Township Of Wellington North, Ontario"),
    # a word naming the town or the answer's municipality
    ("5710 Stouffville Main Street", "Stouffville", "5710 Main Street, Town Of Whitchurch-Stouffville, Ontario"),
    ("829 Concession Road 6 Arran-Elderslie", "Paisley", "829 Concession 6 Elderslie, Municipality Of Arran-Elderslie, Ontario"),
    ("217 Concession 14 Brockton East 1", "Chesley", "217 Concession 14 East, Municipality Of Brockton, Ontario"),
    # units, repeats and stray notes around the house number
    ("6120 A Yonge St", "North York", "6120 Yonge Street, City Of Toronto, Ontario"),
    ("16B 235 Dixon Road", "Etobicoke", "235 Dixon Road, City Of Toronto, Ontario"),
    ("Unit C - 11210 Creditview Road", "Brampton", "11210 Creditview Road, City Of Brampton, Ontario"),
    ("7215 7215 MILLCREEK Drive", "Mississauga", "7215 Millcreek Drive, City Of Mississauga, Ontario"),
    ("80 Ridley Road, Building F", "St Catharines", "80 Ridley Road, City Of St. Catharines, Ontario"),
    ("355 Wyecroft Road 43.442042497292455, -79.70", "Oakville", "355 Wyecroft Road, Town Of Oakville, Ontario"),
    ("1200 Markham M1H 3C3", "Scarborough", "1200 Markham Road, City Of Toronto, Ontario"),
    ("#2 Ridley Road", "St Catharines", "2 Ridley Road, City Of St. Catharines, Ontario"),
    # no type, or no direction, in one of the two
    ("85 Broadway Street", "Tillsonburg", "85 Broadway, Town Of Tillsonburg, Ontario"),
    ("544 St. Clair ave", "Toronto", "544 St Clair Avenue West, City Of Toronto, Ontario"),
])
def test_the_same_street_written_another_way(asked, town, answer):
    assert geocoding.same_street(asked, answer, town)


@pytest.mark.parametrize("asked,town,answer", [
    # pins the first-answer geocoder had put on the map (pipeline/report.md, "Private school pins")
    ("314 Ninth Street West", "Cornwall", "314 8th Street West, City Of Cornwall, Ontario"),
    ("100 Pertosa Drive", "Brampton", "100 Archdekin Drive, City Of Brampton, Ontario"),
    ("2832 16th Avenue", "Markham", "2832 14th Avenue, City Of Markham, Ontario"),
    ("299 BRUCE ROAD 11 3", "Chesley", "299 Bruce Road 3, Municipality Of South Bruce, Ontario"),
    ("6020 Perth Line 87", "Listowel", "6020 Perth Line 72, Municipality Of North Perth, Ontario"),
    ("4875 King St", "Beamsville", "4875 King Road, Township Of King, Ontario"),
    ("202 Ontario Street", "Stayner", "202 Stayner Street, Township Of Clearview, Ontario"),
    ("320 Station Street", "Smithville", "320 Smithville Road, Haldimand County, Ontario"),
    ("423281 Concession 6 RR 1", "Durham", "6 Concession 6, Municipality Of Brockton, Ontario"),
    ("4th Line", "Cookstown", "4 Line 4 South, Township Of Oro-Medonte, Ontario"),
    ("86054 Creek Line RR1 1", "Lucknow", "86054 Lucknow Line, Township Of Ashfield-Colborne-Wawanosh, Ontario"),
    ("1575 Clarkson Road North", "Mississauga", "1575 Clarkson Road, City Of Mississauga, Ontario"),
    ("1143 Kandalore Road", "Algonquin Highlands", "1143 Camp Kandalore Drive, Township Of Algonquin Highlands, Ontario"),
    ("1200 Kennedy Road", "Scarborough", "1200 Old Kennedy Road, City Of Toronto, Ontario"),
    ("50 West Street", "Brantford", "50 East Street, City Of Brantford, Ontario"),
])
def test_another_street_is_not_the_address(asked, town, answer):
    assert not geocoding.same_street(asked, answer, town)


def test_street_parts():
    s = geocoding.street("1001 Grand Ave. W.")
    assert (s.number, s.words, s.kind, s.ways) == ("1001", ("grand",), "avenue", frozenset({"west"}))
    assert geocoding.street("60 9e Rue").numbers == (("9", False),)
    assert geocoding.street("4036 Line 76 1").numbers == (("76", True), ("1", True))
    assert geocoding.street("59 St. George Street").words == ("st", "george")
    assert geocoding.street("50 West Street").words == ("west",)
    assert geocoding.street("4th Line").number == ""


def test_the_answer_naming_the_town_wins():
    a = {"lat": 1, "lon": 1, "match": "10 Main Street, Town Of Lucknow, Ontario", "precision": "INTERPOLATED_POSITION"}
    b = {"lat": 2, "lon": 2, "match": "10 Main Street, Town Of Wingham, Ontario", "precision": "INTERPOLATED_POSITION"}
    assert geocoding.pick([a, b], lambda h: True, "Wingham") is b
    assert geocoding.pick([a, b], lambda h: True, "Teeswater") is a
    assert geocoding.pick([a, b], lambda h: h is a, "Wingham") is a
    assert geocoding.pick([a, b], lambda h: False, "Wingham") is None
    assert geocoding.names_town("12 Main Street, City Of Hamilton, Ontario", "Stoney Creek")  # the municipality it is part of now
    assert not geocoding.names_town("12 Hamilton Street, Town Of Cobourg, Ontario", "Hamilton")  # the street part doesn't count


# ---------------- asking, and the cache ----------------

def hit(title, lon, lat, q="INTERPOLATED_POSITION"):
    return {"title": title, "qualifier": q, "geometry": {"coordinates": [lon, lat]}}


@pytest.fixture
def service(monkeypatch, tmp_path):
    """A pretend geolocator: answers[query] is what it says (a list, or an error), and asked lists every query."""
    monkeypatch.setattr(config, "GEOCODE_CACHE", tmp_path / "geocode.json")
    monkeypatch.setattr(geocoding, "_cache", None)
    monkeypatch.setattr(geocoding, "_unsaved", 0)
    monkeypatch.setattr(geocoding, "_errors_in_a_row", 0)
    monkeypatch.setattr(geocoding.time, "sleep", lambda s: None)
    state = {"answers": {}, "asked": []}

    def get_json(url, params=None, retries=1, **kw):
        state["asked"].append(params["q"])
        a = state["answers"].get(params["q"], [])
        if isinstance(a, Exception):
            raise a
        return a
    monkeypatch.setattr(geocoding.fetch, "get_json", get_json)
    return state


def test_a_cached_first_answer_that_passes_is_not_asked_again(service):
    first = {"lat": 43.1, "lon": -79.2, "match": "2 Ridley Road, City Of St. Catharines, Ontario", "precision": "INTERPOLATED_POSITION"}
    config.GEOCODE_CACHE.write_text(json.dumps({"2 Ridley Road|St Catharines|L2R 7C3": first}), encoding="utf-8")
    found = geocoding.answers("2 Ridley Road", "St Catharines", "L2R 7C3", lambda h: geocoding.same_street("2 Ridley Road", h["match"]))
    assert found == [first] and service["asked"] == []


def test_a_cached_first_answer_on_another_street_is_asked_again(service):
    key, q = "100 Pertosa Drive|Brampton|L6X 5E9", "100 Pertosa Drive, Brampton, Ontario"
    wrong = {"lat": 43.69, "lon": -79.79, "match": "100 Archdekin Drive, City Of Brampton, Ontario", "precision": "INTERPOLATED_POSITION"}
    config.GEOCODE_CACHE.write_text(json.dumps({key: wrong}), encoding="utf-8")
    service["answers"][q] = [hit("100 Archdekin Drive, City Of Brampton, Ontario", -79.79, 43.69),
                             hit("100 Pertosa Drive, City Of Brampton, Ontario", -79.80, 43.68),
                             hit("100 Pertosa Drive, Somewhere, Alberta", -114, 51)]
    good = lambda h: geocoding.same_street("100 Pertosa Drive", h["match"], "Brampton")  # noqa: E731
    found = geocoding.answers("100 Pertosa Drive", "Brampton", "L6X 5E9", good)
    assert [h["match"] for h in found] == ["100 Archdekin Drive, City Of Brampton, Ontario", "100 Pertosa Drive, City Of Brampton, Ontario"]
    assert geocoding.pick(found, good, "Brampton")["lon"] == -79.80
    geocoding.save()
    saved = json.loads(config.GEOCODE_CACHE.read_text(encoding="utf-8"))[key]
    assert saved["match"] == "100 Archdekin Drive, City Of Brampton, Ontario"  # the first answer stays on top, for older code
    assert len(saved["answers"]) == 2
    assert geocoding.answers("100 Pertosa Drive", "Brampton", "L6X 5E9", good) == found and service["asked"] == [q]


def test_an_error_answer_is_never_cached(service):
    q = "1 Main Street, Lucknow, Ontario"
    service["answers"][q] = {"message": "Internal server error"}
    assert geocoding.answers("1 Main Street", "Lucknow", None, lambda h: True) is None
    service["answers"][q] = geocoding.SourceUnavailable("HTTP 500")
    assert geocoding.answers("1 Main Street", "Lucknow", None, lambda h: True) is None
    service["answers"][q] = []
    assert geocoding.answers("1 Main Street", "Lucknow", None, lambda h: True) == []  # a real "nothing found" is kept
    geocoding.save()
    assert json.loads(config.GEOCODE_CACHE.read_text(encoding="utf-8")) == {"1 Main Street|Lucknow|None": {"answers": []}}
    assert service["asked"] == [q, q, q]


def test_an_old_nothing_found_is_asked_again(service):
    config.GEOCODE_CACHE.write_text(json.dumps({"1 Main Street|Lucknow|None": None}), encoding="utf-8")
    service["answers"]["1 Main Street, Lucknow, Ontario"] = [hit("1 Main Street, Township Of Huron-Kinloss, Ontario", -81.5, 43.95)]
    assert len(geocoding.answers("1 Main Street", "Lucknow", None, lambda h: True)) == 1


def test_asking_stops_when_the_service_keeps_failing(service):
    for i in range(geocoding.STOP_AFTER_ERRORS + 5):
        service["answers"][f"{i} Main Street, Lucknow, Ontario"] = {"message": "Too many requests"}
        assert geocoding.answers(f"{i} Main Street", "Lucknow", None, lambda h: True) is None
    assert len(service["asked"]) == geocoding.STOP_AFTER_ERRORS


# ---------------- the school geocoders ----------------

def test_provincial_school_is_placed_only_on_its_street_inside_its_postal_area(service):
    outline = box(-79.85, 43.65, -79.75, 43.75)  # lon/lat
    q = "100 Pertosa Drive, Brampton, Ontario"
    service["answers"][q] = [hit("100 Archdekin Drive, City Of Brampton, Ontario", -79.79, 43.69),
                             hit("100 Pertosa Drive, City Of Brampton, Ontario", -79.80, 43.68)]
    h, why = build.geocode("100 Pertosa Drive", "Brampton", "L6X5E9", outline, ("Brampton", "Brampton"))
    assert (h["match"], why) == ("100 Pertosa Drive, City Of Brampton, Ontario", "")

    q = "314 Ninth Street West, Cornwall, Ontario"
    service["answers"][q] = [hit("314 8th Street West, City Of Cornwall, Ontario", -74.74, 45.03)]
    h, why = build.geocode("314 Ninth Street West", "Cornwall", "K6J3K6", box(-74.8, 45.0, -74.7, 45.1), ("Cornwall", "Cornwall"))
    assert h is None and why == "the geolocator's answers are on another street: 314 8th Street West, City Of Cornwall, Ontario"

    q = "333 High Street, Thunder Bay, Ontario"
    service["answers"][q] = [hit("333 High Street, City Of Thunder Bay, Ontario", -89.2, 48.4)]
    h, why = build.geocode("333 High Street", "Thunder Bay", "P7A5S3", box(-79.85, 43.65, -79.75, 43.75), ("Thunder Bay", None))
    assert h is None and why.startswith("the answer on its street is outside its postal area")
    h, why = build.geocode("333 High Street", "Thunder Bay", "P7A5S3", None, ("Thunder Bay", None))  # no outline: the town is named
    assert h["lat"] == 48.4


def test_private_school_placing_reads_every_answer(service, monkeypatch):
    monkeypatch.setattr(private, "_fsa_box", lambda fsa: (43.6, 43.8, -79.9, -79.7) if fsa == "L6X" else None)
    schools = [
        {"number": "1", "name": "A", "address": "100 Pertosa Drive", "city": "Brampton", "postal_code": "L6X 5E9", "fsa": "L6X"},
        {"number": "2", "name": "B", "address": "314 Ninth Street West", "city": "Cornwall", "postal_code": "K6J 3K6", "fsa": "K6J"},
        {"number": "3", "name": "C", "address": None, "city": "Cornwall", "postal_code": "K6J 3K6", "fsa": "K6J"},
    ]
    service["answers"]["100 Pertosa Drive, Brampton, Ontario"] = [hit("100 Archdekin Drive, City Of Brampton, Ontario", -79.79, 43.69),
                                                                 hit("100 Pertosa Drive, City Of Brampton, Ontario", -79.80, 43.68)]
    for q in ("314 Ninth Street West, Cornwall, Ontario", "314 Ninth Street West, Ontario"):
        service["answers"][q] = [hit("314 8th Street West, City Of Cornwall, Ontario", -74.74, 45.03)]
    tally, placing = private.place(schools)
    assert (schools[0]["lat"], schools[0]["geocode"]) == (43.68, "address")
    assert schools[1]["lat"] is None and schools[1]["geocode"] is None
    assert tally == {"placed": 1, "not placed": 1, "no address": 1}
    assert placing["later_answer"] == [{"number": "1", "name": "A", "asked": "100 Pertosa Drive",
                                        "first": "100 Archdekin Drive, City Of Brampton, Ontario", "used": "100 Pertosa Drive, City Of Brampton, Ontario"}]
    assert placing["not_placed"] == [{"number": "2", "name": "B", "asked": "314 Ninth Street West, Cornwall",
                                      "why": "the geolocator's answers are on another street: 314 8th Street West, City Of Cornwall, Ontario"}]
