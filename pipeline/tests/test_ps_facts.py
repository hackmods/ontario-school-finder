"""Figure rows on the postsecondary comparison and facts on the directory cards (site/ps_facts.py). Expected figures are
worked out here from site/data, never from the module's own helpers."""
from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "site"))

import generate  # noqa: E402
import i18n  # noqa: E402
import ps_facts  # noqa: E402
import ps_profile  # noqa: E402

DATA = ROOT / "site" / "data"
pytestmark = pytest.mark.skipif(not (DATA / "university-subjects.json").exists(), reason="site/data not built")


def _load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def site():
    s = object.__new__(generate.Site)  # only what the views read, without loading every school
    s.ps = {i["id"]: i for i in _load("post-secondary.json")["institutions"]}
    s.subjects, s.cprog = _load("university-subjects.json"), _load("college-programs.json")
    s.sources = _load("sources.json")
    return s


@pytest.fixture(scope="module")
def rows(site):
    return {uid: ps_facts.figures(site, inst) for uid, inst in site.ps.items()}


def _total(value, note=None):
    return {"total": {"n": value, "note": note}}


def test_every_count_and_published_rate_equals_the_data(site, rows):
    for uid, inst in site.ps.items():
        got = rows[uid]
        total = inst["latest"]["total"]
        assert (got["headcount"]["value"], got["headcount"].get("note")) == (total["n"], total["note"]), uid
        assert inst["latest"]["year"] in got["headcount"]["period"]
        osap = inst["osap"]
        assert ("osap_default" in got, "osap_rap" in got) == (bool(osap), bool(osap)), uid
        if osap:
            assert [got[k][f] for k in ("osap_default", "osap_rap") for f in ("value", "ontario")] == [osap[k] for k in ("rate", "ontario", "rap", "ontario_rap")]
            assert osap["year"] in got["osap_default"]["period"]
        if inst["type"] == "college":
            assert set(got) <= {"headcount", "change", "international", "osap_default", "osap_rap"}
            continue
        grads, ratio = inst["psis_grads"], (inst["ucass"] or {}).get("ratio")
        assert ("credentials" in got, "ratio" in got) == (bool(grads), bool(ratio)), uid
        if grads:
            assert (got["credentials"]["value"], got["stem"].get("value"), got["stem"]["ontario"]) == (grads["total"], grads["stem_pct"], grads["ontario"]["stem_pct"])
            assert got["credentials"]["period"] == grads["year"]
        if ratio:
            assert (got["ratio"]["value"], got["ratio"]["ontario"]) == (ratio["value"], ratio["ontario"]["value"])


def test_shares_of_students_equal_the_data(site, rows):
    for uid, inst in site.ps.items():
        latest = inst["latest"]
        part, total = latest["international"]["n"], latest["total"]["n"]
        share = rows[uid]["international"].get("value")
        assert share is None if part is None else abs(share - 100 * part / total) <= 0.0501, uid
        if part is not None:  # an incomplete total makes any share of it approximate, never a minimum
            assert rows[uid]["international"].get("note") == ("about" if latest["total"]["note"] else latest["international"]["note"]), uid
        if inst["type"] != "university":
            continue
        levels = inst["detail"]["levels"]
        hidden = any(x["n"] is None for x in levels.values())
        assert rows[uid]["undergraduate"].get("value") == (None if hidden else levels["Undergraduate"]["pct"]), uid
        about = not hidden and any(x["note"] for x in levels.values())
        assert rows[uid]["undergraduate"].get("note") == ("about" if about else None), uid
        mine = site.subjects["universities"][uid]
        shown = ps_profile.view(site, inst)["students"]["undergraduates"]
        for key, r in zip(("first_year", "age_25_plus"), shown):
            assert (rows[uid][key].get("value"), rows[uid][key].get("note")) == (mine[key]["pct"], r["note"]), (uid, key)
            whole = levels["Undergraduate"]["note"] == "at_least" and mine[key]["pct"] is not None
            assert r["note"] == ("about" if whole else mine[key]["note"]), (uid, key)
            assert rows[uid][key]["ontario"] == mine[key]["ontario_pct"]
        fields = [f["en"] for f in inst["detail"]["fields"] if f["code"] != "89" and (f["pct"] or 0) >= 1][:5]
        assert [f["label"] for f in rows[uid]["fields"]["value"]] == fields, uid


def test_the_change_names_both_years_and_says_at_least_only_where_that_is_true(site, rows):
    for uid, inst in site.ps.items():
        first, last, got = inst["trend"][0], inst["trend"][-1], rows[uid]["change"]
        assert first["year"] in got["period"] and last["year"] in got["period"]
        if not first["total"]["note"]:
            assert got["value"] == last["total"]["n"] - first["total"]["n"], uid
            assert got.get("note") == last["total"]["note"], uid
        else:
            assert "value" not in got, uid
    assert rows["nosm-university"]["change"]["note"] == "at_least" and rows["universite-de-hearst"]["change"]["note"] == "at_least"
    for uid in ("nipissing-university", "northern-college", "sault-college"):
        assert "value" not in rows[uid]["change"]
    # its first year is later than everyone else's, so its period never matches theirs
    assert rows["universite-de-l-ontario-francais"]["change"]["period"] != rows["york-university"]["change"]["period"]


@pytest.mark.parametrize("first, last, expected", [
    (_total(100), _total(150), {"value": 50, "pct": 50.0, "note": None}),
    (_total(100), _total(80), {"value": -20, "pct": -20.0, "note": None}),
    (_total(100), _total(150, "at_least"), {"value": 50, "pct": 50.0, "note": "at_least"}),
    (_total(100), _total(80, "at_least"), {"value": None}),
    (_total(100, "at_least"), _total(150), {"value": None}),
    (_total(100, "at_least"), _total(150, "at_least"), {"value": None}),
    (_total(None, "suppressed"), _total(150), {"value": None}),
    (_total(100), _total(None, "suppressed"), {"value": None}),
])
def test_change_never_turns_two_minimums_into_one(first, last, expected):
    assert ps_facts.change([first, _total(1), last]) == expected


def test_gaps_stay_gaps_and_a_published_zero_stays_a_zero(rows):
    nosm, uof, hearst = (rows[k] for k in ("nosm-university", "universite-de-l-ontario-francais", "universite-de-hearst"))
    assert "value" not in nosm["international"] and "value" not in nosm["undergraduate"]
    assert nosm["osap_default"]["value"] == 0
    assert "value" not in hearst["stem"] and hearst["credentials"]["value"]
    assert not {"osap_default", "osap_rap", "ratio"} & (set(uof) | set(hearst))
    assert not {"credentials", "stem"} & set(uof)
    assert "ratio" not in rows["algoma-university"] and "ratio" not in nosm


def test_no_row_holds_a_graduation_rate_and_every_figure_names_its_source(site, rows):
    defs = ps_facts.definitions()
    assert "King’s Printer" in defs["credit"]
    assert not [r["key"] for kind in ("college", "university") for r in defs[kind] if "graduation" in (r["key"] + r["label"]).lower()]
    assert len(defs["university"]) >= 10
    for uid, got in rows.items():
        assert set(got) <= {r["key"] for r in defs[site.ps[uid]["type"]]}
        for f in got.values():
            assert f["period"] and f["population"] and f["by"]
            assert all(source in site.sources for source in f["source"].split("+"))


def test_the_six_universities_with_residents_carry_the_note(site):
    resident = {r["id"] for s in site.subjects["residencies"].values() for r in s["rows"]}
    for uid, inst in site.ps.items():
        assert ps_facts.has_residents(site, inst) == (uid in resident)
    assert len(resident) == 6


@pytest.mark.parametrize("lang", ["en", "fr"])
def test_cards_show_the_three_largest_subjects_and_the_profile_s_program_count(site, lang):
    i18n.use(lang)
    try:
        cards = ps_facts.cards(site)
    finally:
        i18n.use("en")
    fold = lambda s: "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).casefold().replace("œ", "oe")  # noqa: E731
    assert set(cards) == set(site.ps)
    for uid, inst in site.ps.items():
        card = cards[uid]
        assert card["headcount"] == inst["latest"]["total"] and card["city"]
        if inst["type"] == "college":
            assert card["programs"] == len([p for p in site.cprog["colleges"][uid] if not p["non_credit"]])
            continue
        counts = {}
        for code, s in site.subjects["subjects"].items():
            for r in s["rows"]:
                if r["id"] == uid:
                    counts[code] = sum(r[k]["n"] for k in ("undergraduate", "graduate") if r[k] and r[k]["n"])
        want = sorted(counts, key=lambda c: (-counts[c], fold(site.subjects["subjects"][c][lang])))[:3]
        assert [s["label"] for s in card["subjects"]] == [site.subjects["subjects"][c][lang] for c in want], uid
    assert len(cards["nosm-university"]["subjects"]) == 2


def test_the_profile_s_about_reaches_the_rows(site, monkeypatch):
    inst = site.ps["nipissing-university"]
    study, profile = site.ps_study_view(inst), ps_profile.view(site, inst)
    study = {**study, "levels": [{**study["levels"][0], "about": True}, study["levels"][1]]}
    for r in profile["students"]["undergraduates"]:
        r["note"] = "about"
    monkeypatch.setattr(generate.Site, "ps_study_view", lambda self, i: study)
    monkeypatch.setattr(ps_profile, "view", lambda s, i: profile)
    got = ps_facts.figures(site, inst)
    assert [got[k]["note"] for k in ("undergraduate", "international", "first_year", "age_25_plus")] == ["about"] * 4
