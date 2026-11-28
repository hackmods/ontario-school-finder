"""City and town pages: one place per name, whatever the punctuation, and useful links between places."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "site"))
import cities  # noqa: E402


def school(bsid, city, lat, lon, municipality="Niagara, Regional Municipality of", fsa="L2S"):
    return {"bsid": bsid, "name": f"School {bsid}", "city": city, "lat": lat, "lon": lon, "municipality": municipality, "fsa": fsa}


def test_slug_ignores_punctuation_and_accents():
    assert cities.slug("St. Catharines") == cities.slug("St Catharines") == "st-catharines"
    assert cities.slug("Sault Ste. Marie") == cities.slug("Sault-Ste-Marie") == "sault-ste-marie"
    assert cities.slug("Niagara-On-The-Lake") == cities.slug("Niagara On The Lake")
    assert cities.slug("Val-d'Or Épine") == "val-dor-epine"
    assert cities.slug(None) == ""


def test_municipality_is_written_the_way_people_say_it():
    assert cities.tidy_municipality("Chatham-Kent, Municipality of") == "Municipality of Chatham-Kent"
    assert cities.tidy_municipality("Toronto") == "Toronto"
    assert cities.tidy_municipality(None) is None


def test_build_merges_spellings_and_links_places():
    schools = {s["bsid"]: s for s in [
        school("1", "St. Catharines", 43.16, -79.24), school("2", "St Catharines", 43.17, -79.25), school("3", "St. Catharines", 43.15, -79.23),
        school("4", "Thorold", 43.12, -79.20), school("5", "Kingston", 44.23, -76.48, municipality="Kingston, City of", fsa="K7L"),
        school("6", "", 44.0, -77.0),
    ]}
    places = cities.build(schools)
    assert set(places) == {"st-catharines", "thorold", "kingston"}  # a school with no city makes no place
    st = places["st-catharines"]
    assert st["name"] == "St. Catharines" and st["ids"] == ["1", "2", "3"]
    assert st["municipality"] == "Regional Municipality of Niagara"
    assert [p["slug"] for p in st["near_places"]] == ["thorold", "kingston"]  # closest first
    assert st["near_places"][0]["km"] < 10
    assert [p["slug"] for p in st["same_municipality"]] == ["thorold"]
    assert places["kingston"]["fsas"] == ["K7L"]
