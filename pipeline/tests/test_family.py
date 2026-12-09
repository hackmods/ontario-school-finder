"""Family-facing rules: grades offered, one program vocabulary, board records inherited by schools, and
the hand-checked board records in site/board-info/ themselves."""
import json
import re
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "site"))
import family  # noqa: E402

INFO = ROOT / "site" / "board-info"
BOARD_FILES = sorted(INFO.glob("B*.json"))
# district school boards (English and French, public and Catholic) cover every topic; school authorities
# (hospital and treatment-centre schools, isolate boards, provincial schools) only what applies to them
DISTRICT = re.compile(r"B(28|29|66|67)\d{3}")


@pytest.mark.parametrize("rng,expect", [
    ("JK-8", ["JK", "K", "1", "2", "3", "4", "5", "6", "7", "8"]),
    ("1-8", ["1", "2", "3", "4", "5", "6", "7", "8"]),  # an Immersion school with no kindergarten
    ("9-12", ["9", "10", "11", "12"]),
    ("K-8", ["K", "1", "2", "3", "4", "5", "6", "7", "8"]),
    ("7-8", ["7", "8"]),
    ("SK-3", ["K", "1", "2", "3"]),
])
def test_grades_offered(rng, expect):
    assert family.grades_offered(rng) == expect


@pytest.mark.parametrize("rng", [None, "", "Grades vary", "8-1"])
def test_unknown_grades_are_unknown_not_none(rng):
    assert family.grades_offered(rng) is None
    assert "not listed" in family.grade_span_label(rng)


def test_opened_label_does_not_pretend_1969_is_an_opening_date():
    assert family.opened_label("1969-09-01") == "1969 or earlier"
    assert family.opened_label("2016-09-06") == "2016"
    assert family.opened_label(None) is None


def school(**kw):
    return {"bsid": "456110", "board_number": "B66150", "board_name": "DSB Niagara", "level": "elementary", "language": "English",
            "programs": {"fsl": None, "shsm": None}, **kw}


def test_program_vocabulary_keeps_french_language_and_immersion_apart():
    fr = family.program_badges(school(language="French"))
    assert [b["key"] for b in fr] == ["french-language"]
    fi = family.program_badges(school(programs={"fsl": {"immersion": True, "extended": False, "core": False, "year": "2024-25"}, "shsm": None}))
    assert [b["label"] for b in fi] == ["French Immersion"] and "Ministry FSL list" in fi[0]["source"]


def test_board_list_counts_when_the_ministry_list_misses_a_school():
    # DSBN lists Bridgeview as a French Immersion school; the Ministry's preliminary list doesn't
    b = family.program_badges(school(programs={"fsl": {"immersion": False, "extended": False, "core": True, "year": "2024-25"}, "shsm": None}),
                              {"french-immersion": {"url": "https://example.invalid"}})
    assert b[0]["key"] == "french-immersion" and b[0]["official_missing"] is True and b[0]["source"] == "board's list"


def test_board_extended_french_list_counts_too():
    # a board's own Extended French list used to be read but never shown
    only_board = family.program_badges(school(programs={"fsl": {"immersion": False, "extended": False, "core": True, "year": "2024-25"}, "shsm": None}),
                                       {"extended-french": {"url": "https://example.invalid"}})
    assert [b["key"] for b in only_board] == ["extended-french"]
    assert only_board[0]["official_missing"] is True and "2024-25" in only_board[0]["official_list"]
    both = family.program_badges(school(programs={"fsl": {"immersion": False, "extended": True, "core": True, "year": "2024-25"}, "shsm": None}),
                                 {"extended-french": {"url": "https://example.invalid"}})
    assert both[0]["official_missing"] is False and both[0]["source"] == "Ministry FSL list 2024-25 and board's list"


AP = {"courses": ["Calculus BC", "Research", "Seminar"], "last_year_only": [], "capstone": True, "delivery": "in person",
      "year": "2026-27", "source_id": "ap-ledger-2026-27"}


def test_ap_badge_counts_authorized_courses_and_names_the_ledger():
    b = family.program_badges(school(programs={"fsl": None, "shsm": None, "ap": AP}))
    assert [(x["key"], x["label"]) for x in b] == [("ap", "AP · 3 courses")]
    assert b[0]["source"] == "AP Course Ledger 2026-27" and b[0]["official_missing"] is False
    one = family.program_badges(school(programs={"ap": {**AP, "courses": ["Calculus BC"]}}))
    assert one[0]["label"] == "AP · 1 course"


def test_ap_from_the_boards_list_only_says_the_sources_differ():
    b = family.program_badges(school(programs={"fsl": None}), {"ap": {"url": "https://example.invalid"}})
    assert [(x["key"], x["label"], x["source"]) for x in b] == [("ap", "AP", "board's list")]
    assert b[0]["official_missing"] is True and b[0]["official_list"] == f"the College Board’s AP Course Ledger for {family.AP_YEAR}"
    both = family.program_badges(school(programs={"ap": AP}), {"ap": {"url": "https://example.invalid"}})
    assert both[0]["source"] == "AP Course Ledger 2026-27 and board's list" and both[0]["official_missing"] is False


def test_ib_badge_names_the_programmes_in_order():
    b = family.program_badges(school(programs={"ib": {"programmes": ["MYP", "DP"], "source_id": "ibso-schools"}}))
    assert [(x["key"], x["label"]) for x in b] == [("ib", "IB · Middle Years, Diploma")]
    only_board = family.program_badges(school(programs={}), {"ib": {"url": "https://example.invalid"}})
    assert only_board[0]["label"] == "IB" and only_board[0]["official_missing"] is True


def test_ap_year_is_the_same_everywhere():
    sys.path.insert(0, str(ROOT))
    from pipeline import sources
    js = (ROOT / "site" / "static" / "js" / "lib.js").read_text(encoding="utf-8")
    assert family.AP_YEAR == sources.AP_RESOURCE["year"] == re.search(r'export const AP_YEAR = "([^"]+)"', js).group(1)
    assert sources.AP_RESOURCE["local"].endswith(f"ap-ledger-{family.AP_YEAR}.json")


def test_program_labels_match_the_browser_copy():
    js = (ROOT / "site" / "static" / "js" / "lib.js").read_text(encoding="utf-8")
    block = re.search(r"export const PROGRAM_LABELS = \{(.*?)\};", js, re.S).group(1)
    pairs = dict(re.findall(r'"?([\w-]+)"?:\s*"([^"]+)"', block))
    assert pairs == family.PROGRAM_LABELS
    ib = re.search(r"export const IB_NAMES = \{(.*?)\};", js, re.S).group(1)
    assert dict(re.findall(r'"?(\w+)"?:\s*"([^"]+)"', ib)) == family.IB_NAMES


@pytest.fixture(scope="module")
def info():
    return family.BoardInfo(INFO, today=date(2026, 11, 27))


def test_records_are_inherited_by_level_and_program(info):
    elem_fi = info.for_school(school(), {"french-immersion"})
    topics = elem_fi["topics"]
    assert elem_fi["collected"] is True
    assert [r["id"] for r in topics["program"]] == ["dsbn-fi"]  # the elementary FI record, not the secondary one
    assert any(r["id"] == "dsbn-ltap-prince-philip-nf" and r["scope"] == "school" for r in topics["planning"])
    plain = info.for_school({**school(), "bsid": "000001"}, set())
    assert "program" not in plain["topics"]  # no program records for a school that doesn't offer the program
    sec = info.for_school({**school(), "bsid": "890200", "level": "secondary"}, {"french-immersion"})
    assert [r["id"] for r in sec["topics"]["program"]] == ["dsbn-fi-secondary"]
    other = info.for_school({**school(), "bsid": "000002", "board_number": "B99999"}, set())
    assert other["collected"] is False and other["topics"] == {}


def test_approved_decision_reaches_the_schools_it_names(info):
    s = {**school(), "bsid": "694304", "board_number": "B67156", "board_name": "Niagara CDSB"}
    plan = info.for_school(s, set())["topics"]["planning"]
    d = next(r for r in plan if r["kind"] == "decision")
    assert d["decided"] == "2026-06-16" and d["scope"] == "school"


def test_dates_go_stale_before_rules(info):
    assert info.stale({"verified": "2026-06-01", "lifecycle": "dates"}) is True
    assert info.stale({"verified": "2026-06-01", "lifecycle": "rules"}) is False


KINDS = {"rule", "process", "decision", "proposal", "projection", "plan", "not_found"}


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def all_records(b):
    yield from b["records"]
    for s in (b.get("schools") or {}).values():
        yield from s["records"]
    yield from b.get("decisions") or []


def named_schools(b):
    """Every school a board file names: school records, decisions and the board's own program lists."""
    named = set(b.get("schools") or {}) | {x for d in b.get("decisions") or [] for x in d["schools"]}
    return named | {x for lst in b.get("school_programs") or [] for x in lst["schools"]}


META = load(INFO / "_meta.json")


@pytest.mark.parametrize("path", BOARD_FILES, ids=lambda p: p.stem)
def test_board_file_schema(path):
    b = load(path)
    assert b["board"] == path.stem and b["name"] and b["short"]
    assert date.fromisoformat(b["checked"]) <= date.today()
    prefix = None
    for r in all_records(b):
        prefix = prefix or r["id"].split("-")[0]
        assert r["id"].split("-")[0] == prefix, f"{r['id']}: one id prefix per board file"
        assert r["topic"] in family.BoardInfo.TOPICS, r["id"]
        assert r["kind"] in KINDS, r["id"]
        assert r["url"].startswith("https://"), r["id"]
        assert r["title"].strip(), r["id"]
        assert date.fromisoformat(r["verified"]) <= date.today(), r["id"]
        assert 40 <= len(r["summary"]) <= 600, f"{r['id']}: summary should be a few plain sentences"
        assert r.get("lifecycle", "rules") in META["refresh_days"], r["id"]
        for x in r.get("related", []):
            assert x["url"].startswith("https://") and x["title"], r["id"]
        for lv in r.get("applies", []):
            assert lv in ("elementary", "secondary"), r["id"]
        if r.get("program"):
            assert r["program"] in ("french-immersion", "extended-french", "shsm", "ap", "ib"), r["id"]
        # "couldn't check" (the board's page couldn't be read) is a kind of not_found, never a claim about the board
        if r.get("unchecked"):
            assert r["kind"] == "not_found" and r["unchecked"] is True, r["id"]
        facts = r.get("facts") or {}
        for g in facts.get("entry_grades", []):
            assert g in family.GRADE_LABEL, f"{r['id']}: entry grade {g!r} (use JK, K or 1 to 12)"
        for k, v in (facts.get("walk_km") or {}).items():
            assert isinstance(v, (int, float)) and 0 < v <= 10 and k, f"{r['id']}: walk distance {k}={v}"
    for d in b.get("decisions") or []:
        # a board may publish only the month it decided; never invent a day
        assert re.fullmatch(r"\d{4}-\d{2}(-\d{2})?", d["decided"]) and d["schools"] and d["match"], d["id"]
        assert d["kind"] == "decision" and d["topic"] in family.BoardInfo.TOPICS, d["id"]
    for lst in b.get("school_programs") or []:
        assert lst["program"] in ("french-immersion", "extended-french", "ap", "ib", *family.BUILDING_PROGRAMS)
        assert lst["url"].startswith("https://") and lst["schools"] and lst["title"].strip()
        assert date.fromisoformat(lst["verified"]) <= date.today()
        assert re.fullmatch(r"\d{4}-\d{2}", lst.get("source_date", "2026-27")), f"{b['board']}: source_date is a school year (2026-27)"
        assert all(re.fullmatch(r"\d{6}", x) for x in lst["schools"])
        for bsid, row in lst["schools"].items():
            if lst["program"] == "special-ed-class":
                # where the class is and what kind, never who may join it (the board decides, through an IPRC)
                assert row["name"].strip() and row["classes"], f"{b['board']} {bsid}: name and classes"
                assert all(c["type"] in family.SPECIAL_ED_TYPES for c in row["classes"]), f"{b['board']} {bsid}: class type"
                assert set(row) <= {"name", "classes"}, f"{b['board']} {bsid}: only name and classes"
            elif lst["program"] == "board-before-after":
                assert row["name"].strip() and set(row.get("options", [])) <= {"before", "after"}, f"{b['board']} {bsid}"
            else:
                assert isinstance(row, str) and row.strip(), f"{b['board']} {bsid}: the name as the board lists it"
    if DISTRICT.fullmatch(b["board"]):
        missing = set(family.BoardInfo.TOPICS) - {r["topic"] for r in b["records"]}
        assert not missing, f"{b['board']}: no record for {sorted(missing)} (use kind not_found when the board doesn't publish it)"


def test_record_ids_are_unique_across_boards():
    seen = {}
    for p in BOARD_FILES:
        for r in all_records(load(p)):
            assert r["id"] not in seen, f"{r['id']} in {p.name} and {seen.get(r['id'])}"
            seen[r["id"]] = p.name


@pytest.mark.parametrize("path", BOARD_FILES, ids=lambda p: p.stem)
def test_board_file_names_only_its_own_schools(path):
    data = ROOT / "site" / "data" / "schools"
    if not data.exists():
        pytest.skip("site/data not built yet")
    b = load(path)
    for bsid in named_schools(b):
        p = data / f"{bsid}.json"
        assert p.exists(), f"{path.name} names school {bsid}, which isn't in the data"
        assert load(p)["board_number"] == b["board"], f"{path.name} names school {bsid} of another board"


def test_visit_questions_are_built_from_page_facts(info):
    s = {**school(), "childcare": {"at_address": [{"name": "x"}]}}
    badges = family.program_badges({**s, "programs": {"fsl": {"immersion": True, "core": False, "extended": False, "year": "2024-25"}, "shsm": None}})
    qs = family.visit_questions(s, info=info.for_school(s, {"french-immersion"}), badges=badges, offered=["1", "2", "8"],
                                class_status={"status": "match_unresolved"}, has_childcare_here=True, sq=[])
    text = " ".join(qs)
    assert "Grade 1" in text and "French Immersion" in text and "child care at the school" in text
    assert len(qs) <= 8


def test_entry_grades_join_every_immersion_entry_point():
    recs = [{"program": "french-immersion", "facts": {"entry_grades": ["4"]}},
            {"program": "french-immersion", "facts": {"entry_grades": ["K"]}},
            {"program": "extended-french", "facts": {"entry_grades": ["7"]}}, {"topic": "program"}]
    assert family.entry_grades(recs) == ["K", "4"]
    assert family.grade_words(["K", "4"]) == "Senior kindergarten or Grade 4"
    assert family.entry_grades(recs, "extended-french") == ["7"]
    assert family.entry_grades([{"topic": "program"}]) is None


def test_secondary_schools_ask_about_dual_credit_co_op_and_oyap(info):
    """No open list says which schools offer dual credit, co-op or OYAP, so secondary pages ask (and skip the
    before- and after-school care question meant for younger children)."""
    s = {**school(), "level": "secondary"}
    for shsm, words in ((None, "how do students sign up"), ({"sectors": [{"sector": "Health and Wellness"}], "year": "2025-26"}, "Specialist High Skills Major")):
        badges = family.program_badges({**s, "programs": {"shsm": shsm}})
        qs = family.visit_questions(s, info=info.for_school(s, set()), badges=badges, offered=["9", "12"],
                                    class_status=None, has_childcare_here=True, sq=[])
        text = " ".join(qs)
        assert "dual credit" in text and "OYAP" in text and words in text
        assert "child care" not in text and "after-school care" not in text
        assert len(qs) <= 8


def _info_with(tmp_path, lists):
    (tmp_path / "_meta.json").write_text(json.dumps({"refresh_days": {"dates": 90, "contacts": 180, "rules": 365, "plans": 365}}), encoding="utf-8")
    (tmp_path / "B99998.json").write_text(json.dumps({"board": "B99998", "name": "Test DSB", "short": "Test DSB", "checked": "2026-12-08",
                                                     "records": [], "school_programs": lists}), encoding="utf-8")
    return family.BoardInfo(tmp_path, today=date(2026, 12, 8))


SPECIAL_ED = {"program": "special-ed-class", "title": "Special Education Plan", "url": "https://example.ca/sep.pdf",
              "source_date": "2026-27", "verified": "2026-12-08",
              "schools": {"123456": {"name": "Maple PS (Town)", "classes": [{"type": "gifted", "label": "Gifted, Grades 4-8"},
                                                                            {"type": "autism", "label": "ASD"}]}}}
BEFORE_AFTER = {"program": "board-before-after", "title": "Extended Day Program locations", "url": "https://example.ca/edp",
                "verified": "2025-10-01", "schools": {"123456": {"name": "Maple PS", "options": ["after", "before"]}}}


def test_board_programs_in_the_building_come_with_their_source(tmp_path):
    info = _info_with(tmp_path, [SPECIAL_ED, BEFORE_AFTER])
    s = {**school(), "bsid": "123456", "board_number": "B99998"}
    here = info.in_building(s)
    [sp] = here["special_ed"]
    assert sp["url"] == SPECIAL_ED["url"] and sp["source_date"] == "2026-27" and sp["verified"] == "2026-12-08" and not sp["stale"]
    assert [(c["type"], c["type_label"], c["label"]) for c in sp["classes"]] == [("gifted", "Gifted", "Gifted, Grades 4-8"), ("autism", "Autism", "ASD")]
    [ba] = here["before_after"]
    assert ba["options"] == ["before", "after"] and ba["options_label"] == "Before school · After school"
    assert ba["source_date"] is None and ba["stale"] is True  # checked more than a year before "today"
    assert info.in_building({**s, "bsid": "654321"}) == {"special_ed": [], "before_after": []}
    # the school year is said once: not again after a title that already gives it
    titled = _info_with(tmp_path, [{**SPECIAL_ED, "title": "Special Education Plan 2026-2027"}])
    assert titled.in_building(s)["special_ed"][0]["source_date"] is None


def test_board_programs_in_the_building_are_not_program_badges(tmp_path):
    """A special education class is placed by the board's IPRC, not chosen: never a badge, a search flag or "Sources differ"."""
    ap = {"program": "ap", "title": "AP", "url": "https://example.ca/ap", "verified": "2026-12-08", "schools": {"123456": "Maple PS (Town)"}}
    info = _info_with(tmp_path, [SPECIAL_ED, BEFORE_AFTER, ap])
    s = {**school(), "bsid": "123456", "board_number": "B99998", "level": "secondary", "programs": {}}
    listed = info.board_listed(s)
    assert set(listed) == {"ap"}
    assert {b["key"] for b in family.program_badges(s, listed)} == {"ap"}


def test_every_class_kind_and_option_has_a_french_label():
    fr = {}
    for p in (ROOT / "site" / "i18n" / "fr").glob("*.json"):
        fr.update(json.loads(p.read_text(encoding="utf-8")))
    for label in [*family.SPECIAL_ED_TYPES.values(), *family.BEFORE_AFTER.values()]:
        assert fr.get(label), f"no French for {label!r}"


def test_board_page_lists_schools_by_kind_of_class(tmp_path):
    second = {**SPECIAL_ED, "schools": {**SPECIAL_ED["schools"], "222222": {"name": "Birch PS", "classes": [{"type": "autism"}, {"type": "autism"}]}}}
    info = _info_with(tmp_path, [second, BEFORE_AFTER])
    schools = [{**school(), "bsid": "123456", "name": "Maple PS", "board_number": "B99998"},
               {**school(), "bsid": "222222", "name": "Birch PS", "board_number": "B99998"},
               {**school(), "bsid": "333333", "name": "Cedar PS", "board_number": "B99998"}]
    b = info.board_building(schools)
    # in the order of SPECIAL_ED_TYPES, schools by name, each school once per kind
    assert [(k["type"], [x["name"] for x in k["schools"]]) for k in b["special_ed"]] == [("gifted", ["Maple PS"]), ("autism", ["Birch PS", "Maple PS"])]
    assert [(x["bsid"], x["options_label"]) for x in b["before_after"]] == [("123456", "Before school · After school")]
    assert {e["url"] for e in b["sources"]} == {SPECIAL_ED["url"], BEFORE_AFTER["url"]}
    assert info.board_building(schools[2:]) == {"special_ed": [], "before_after": [], "sources": []}
