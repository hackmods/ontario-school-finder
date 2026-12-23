"""S3: boards under provincial supervision (site/board-supervision.json). Hand-read from each board's own page,
or from Ontario's list where the board's site refuses automated reading, by two readers; a record is shown only once a second reader, different from the first, has confirmed it."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "site"))
import family  # noqa: E402

FILE = ROOT / "site" / "board-supervision.json"
GOOD = {"status": "under supervision", "since": "2025-06-27", "url": "https://www.example-board.ca/supervision/",
        "quote": "The board is under supervision.", "read": "2026-12-15",
        "read_by": "agent (first reader, 2026-12-15)", "checked_by": "agent (second reader, 2026-12-15)",
        "checked_on": "2026-12-15", "denominational": False}


def test_the_file_has_a_valid_shape():
    data = json.loads(FILE.read_text(encoding="utf-8"))
    assert family.supervision_problems(data) == []
    for board, r in data["boards"].items():
        # evidence comes from the board's own site; Ontario's page only where the record says so
        assert ("ontario.ca" in r["url"]) == (r.get("source") == "ontario"), board
        assert "ontario.ca" not in (r.get("since_url") or ""), board


def test_a_record_needs_a_second_reader(tmp_path):
    p = tmp_path / "s.json"
    one = {**GOOD, "checked_by": ""}
    same = {**GOOD, "checked_by": GOOD["read_by"]}
    ended = {**GOOD, "status": "supervision ended"}
    p.write_text(json.dumps({"boards": {"B00001": GOOD, "B00002": one, "B00003": same, "B00004": ended}}), encoding="utf-8")
    assert list(family.load_supervision(p)) == ["B00001"]


def test_a_record_from_ontario_needs_ontarios_pages():
    page = "https://www.ontario.ca/page/school-board-oversight"
    good = {**GOOD, "source": "ontario", "since": None, "url": page, "url_fr": page.replace("/page/", "/fr/page/"), "quote_url": page}
    assert family.supervision_problems({"boards": {"B00001": good}}) == []
    for k in ("url", "url_fr", "quote_url"):
        assert any("Ontario's pages" in x for x in family.supervision_problems({"boards": {"B00001": {**good, k: "https://www.example.ca/"}}})), k


def test_bad_shapes_are_named():
    bad = {**GOOD, "url": "http://x", "since": "June 2025", "quote": " ".join(["word"] * 15), "status": "maybe"}
    out = family.supervision_problems({"boards": {"B1": bad}})
    assert any("not a board number" in x for x in out)
    assert any("https" in x for x in out)
    assert any("since" in x for x in out)
    assert any("15 words" in x for x in out)
    assert any("status" in x for x in out)


def test_ycdsb_card_moved_out_of_board_info():
    # one place for supervision, so all boards under it read the same
    info = json.loads((ROOT / "site" / "board-info" / "B67075.json").read_text(encoding="utf-8"))
    ids = [r.get("id") for r in info["records"]]
    assert "ycdsb-supervision" not in ids
    fr = json.loads((ROOT / "site" / "board-info" / "fr" / "B67075.json").read_text(encoding="utf-8"))
    assert "ycdsb-supervision" not in fr
