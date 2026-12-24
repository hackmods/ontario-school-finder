"""site/common-questions.json: the official pages behind /guides/common-questions/."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "site"))
import common_questions  # noqa: E402

FILE = ROOT / "site" / "common-questions.json"
TEMPLATE = (ROOT / "site" / "templates" / "guide-common.html").read_text(encoding="utf-8")


def _write(tmp_path, **change):
    page = {"url": "https://e.ca", "facts": [{"says": "a", "quote": "b"}]}
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"read": "2026-12-24", "read_by": "a", "checked_by": "b", "pages": {"p": page}, "links": {}, **change}), encoding="utf-8")
    return p


def test_every_page_in_the_file_is_on_the_guide_and_the_other_way_round():
    c = common_questions.CommonQuestions(FILE)
    used = set(re.findall(r'src\("([a-z-]+)"', TEMPLATE)) | set(re.findall(r'cq\.page\("([a-z-]+)"', TEMPLATE))
    assert used == set(c.pages) | set(c.links)


def test_pages_that_refused_reading_are_only_linked():
    c = common_questions.CommonQuestions(FILE)
    assert not [k for k, p in c.pages.items() if "ontario.ca/" in p["url"] and "://www.ontario.ca" in p["url"]]
    assert all("facts" not in p for p in c.links.values())


@pytest.mark.parametrize("change", [
    {"checked_by": "a"},  # one reader
    {"pages": {"p": {"url": "http://e.ca", "facts": [{"says": "a", "quote": "b"}]}}},
    {"pages": {"p": {"url": "https://e.ca", "facts": []}}},  # nothing read
    {"pages": {"p": {"url": "https://e.ca", "facts": [{"says": "a", "quote": "w " * 15}]}}},  # too long a quote
    {"links": {"p": {"url": "https://e.ca"}}},  # both read and only linked
])
def test_a_bad_file_stops_the_build(tmp_path, change):
    common_questions.CommonQuestions(_write(tmp_path))
    with pytest.raises(ValueError):
        common_questions.CommonQuestions(_write(tmp_path, **change))
