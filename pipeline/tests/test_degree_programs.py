"""University program lists: facts only, two readers, own-site links, and a removal switch that really removes."""
import copy
from datetime import date
import json
from pathlib import Path

import pytest

from pipeline import degree_programs as dp

ROOT = Path(__file__).resolve().parents[2] / "site" / "post-secondary"
TODAY = date(2027, 1, 5)


@pytest.fixture
def owners():
    return {i["id"]: i for i in json.loads((ROOT / "institutions.json").read_text(encoding="utf8"))["institutions"]}


@pytest.fixture
def publishing():
    return json.loads((ROOT / "publishing.json").read_text(encoding="utf8"))


GOOD = {"id": "trent-university", "reason": None, "list_url": "https://www.trentu.ca/programs", "read": "2026-12-21", "checked_on": "2026-12-21",
        "read_by": "agent (first reader)", "checked_by": "agent (second reader)",
        "programs": [{"name": "Biology", "credential": "Bachelor of Science", "url": "https://www.trentu.ca/biology", "lang": "en"}]}


def test_the_published_lists_pass(owners, publishing):
    lists = dp.load(ROOT / "degree-programs", publishing, owners)
    assert set(lists) == {k for k, i in owners.items() if i["type"] == "university"}
    assert sum(bool(d["programs"]) for d in lists.values()) >= 15
    for uid in ("brock-university", "laurentian-university", "nipissing-university"):  # their sites refuse automated reading
        assert not lists[uid]["programs"] and lists[uid]["list_url"]


def test_link_removes_every_row(owners, publishing):
    before = dp.load(ROOT / "degree-programs", publishing, owners)
    uid = next(k for k, d in before.items() if d["programs"])
    changed = copy.deepcopy(publishing)
    changed["schools"][uid] = "link"
    after = dp.load(ROOT / "degree-programs", changed, owners)
    assert after[uid]["programs"] == [] and after[uid]["reason"] == "terms" and after[uid]["list_url"] == before[uid]["list_url"]
    assert {k: len(d["programs"]) for k, d in after.items() if k != uid} == {k: len(d["programs"]) for k, d in before.items() if k != uid}


def rows(*items):
    return [dict(name=n, credential=c, url=f"https://www.trentu.ca/{u}", lang="en") for n, c, u in items]


def test_a_saved_key_survives_an_ordinary_reread():
    before = dp.keys("trent-university", rows(("Arts & Science", None, "arts"), ("Études françaises", "BA", "fr")))
    after = dp.keys("trent-university", rows(("Arts and Science", "BASc", "new/arts"), ("ÉTUDES FRANÇAISES", None, "x"), ("New", None, "n")))
    assert before == ["arts-and-science", "etudes-francaises"] == after[:2]


@pytest.mark.parametrize("items,expected", [
    ([("History", "BA", "a/index.html"), ("History", "BA", "b/index.html")], ["history~a", "history~b"]),
    ([("Music", "BA", "m"), ("Music", "BCA", "m")], ["music~ba", "music~bca"]),
    ([("Art", "BA", "x"), ("Art", "BSc", "x"), ("Art", "BA", "y")], ["art~x.ba", "art~x.bsc", "art~y.ba"]),
])
def test_programs_with_one_name_get_different_keys(items, expected):
    assert dp.keys("trent-university", rows(*items)) == expected
    assert sorted(dp.keys("trent-university", rows(*items[::-1]))) == sorted(dp.keys("trent-university", rows(*items)))


def test_programs_that_cannot_be_told_apart_fail(owners):
    same = [dict(r, name=n) for r, n in zip(rows(("Art", None, "x"), ("Art", None, "x")), ("Art", "ART"))]
    with pytest.raises(ValueError, match="tells it apart"):
        dp.check("trent-university", dict(GOOD, programs=same), owners["trent-university"], TODAY)


def saved_index(lists, owners, monkeypatch):
    """The shortlist data that site/explorer.py writes for these lists, in both languages."""
    import sys
    from types import SimpleNamespace
    monkeypatch.syspath_prepend(str(ROOT.parent))
    import explorer
    site = SimpleNamespace(ps=owners, degrees=lists, saved_index={}, render=lambda *a, **k: None,
                           ps_name=lambda i: i["name"], ps_href=lambda i: f"/university/{i['id']}/")
    monkeypatch.setattr(explorer, "_", lambda s, **k: s)
    for lang in ("en", "fr"):
        monkeypatch.setattr(explorer.i18n, "CURRENT", SimpleNamespace(lang=lang))
        explorer.degree_pages(site, ("Postsecondary", "/postsecondary/"), [])
    return site.saved_index


def test_link_also_empties_the_saved_index(owners, publishing, monkeypatch):
    uid = "trent-university"
    before = saved_index(dp.load(ROOT / "degree-programs", publishing, owners), owners, monkeypatch)
    changed = copy.deepcopy(publishing)
    changed["schools"][uid] = "link"
    after = saved_index(dp.load(ROOT / "degree-programs", changed, owners), owners, monkeypatch)
    gone = {k for k in before if k.startswith(f"degree:{uid}/")}
    assert gone and set(before) - set(after) == gone
    assert before["degree-list:" + uid]["checked"] and after["degree-list:" + uid] == {"source": before["degree-list:" + uid]["source"], "checked": None}
    assert all(row["en"] and row["fr"] and row["source"].startswith("https://") for k, row in before.items() if k.startswith("degree:"))


def test_the_switch_must_name_every_school(owners, publishing):
    changed = copy.deepcopy(publishing)
    changed["schools"].pop("york-university")
    with pytest.raises(ValueError):
        dp.load(ROOT / "degree-programs", changed, owners)


@pytest.mark.parametrize("change", [
    {"checked_by": "agent (first reader)"}, {"checked_by": ""}, {"checked_on": "2027-02-01"}, {"checked_on": "2026-12-01"},
    {"list_url": "https://www.ouinfo.ca/programs"}, {"reason": "refused"}, {"programs": []},
])
def test_an_unsupported_list_fails(owners, change):
    with pytest.raises(ValueError):
        dp.check("trent-university", dict(GOOD, **change), owners["trent-university"], TODAY)


@pytest.mark.parametrize("change", [
    {"url": "https://www.ouinfo.ca/programs/trent"}, {"url": "http://www.trentu.ca/biology"}, {"url": "https://www.trentu.ca/b?utm_source=x"},
    {"name": " Biology"}, {"name": ""}, {"credential": ""}, {"lang": "de"}, {"admission_average": "80"},
])
def test_an_unsupported_row_fails(owners, change):
    dp.check("trent-university", GOOD, owners["trent-university"], TODAY)
    with pytest.raises(ValueError):
        dp.check("trent-university", dict(GOOD, programs=[dict(GOOD["programs"][0], **change)]), owners["trent-university"], TODAY)


@pytest.mark.parametrize("name,expected", [
    ("Computer Science", {"computing", "sciences"}), ("Nursing", {"health"}), ("Études françaises", {"humanities"}),
    ("Software Engineering", {"computing", "engineering"}), ("Law (JD)", {"law"}), ("Undeclared", set()), ("Earth Sciences", {"environment", "sciences"}),
])
def test_areas(name, expected):
    assert set(dp.areas(name)) == expected
