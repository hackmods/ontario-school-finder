"""The build must inspect the published files independently of the CSV writer."""
import csv
from pathlib import Path

import pytest

from scripts.check_program_pages import _research_downloads


@pytest.fixture
def exports(tmp_path):
    source = dict(licence_status="open", licence="Test", url="https://example.org/data",
                  year="2024", licence_url="https://example.org/terms", retrieved="2026-12-18")
    for lang, prefix in (("en", ""), ("fr", "fr")):
        route = Path("data/downloads/postsecondary-research") / lang / "counts.csv"
        page = tmp_path / prefix / "postsecondary/research"
        page.mkdir(parents=True)
        (page / "index.html").write_text(f'<a href="/{route.as_posix()}">CSV</a>', encoding="utf-8")
        dest = tmp_path / route
        dest.parent.mkdir(parents=True)
        row = dict(source_id="test", licence="Test", licence_url=source["licence_url"],
                   retrieved=source["retrieved"], source_url=source["url"], source_version="2024",
                   period="2024", value="120", dimension_label=lang, missing_reason="")
        with dest.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=row.keys())
            writer.writeheader()
            writer.writerow(row)
    return tmp_path, {"test": source}, dest


def test_export_licence_and_inventory(exports):
    dist, sources, file = exports
    _research_downloads(dist, sources)
    sources["test"]["licence_status"] = "display-only"
    with pytest.raises(ValueError, match="permission"):
        _research_downloads(dist, sources)
    sources["test"]["licence_status"] = "open"
    file.with_name("stale.csv").write_bytes(file.read_bytes())
    with pytest.raises(ValueError, match="unlinked"):
        _research_downloads(dist, sources)


@pytest.mark.parametrize("replacement,error", [("121", "differ"), ("=1+2", "unsafe"), ("", "metadata")])
def test_export_bad_observation(exports, replacement, error):
    dist, sources, file = exports
    file.write_text(file.read_text(encoding="utf-8").replace("120", replacement), encoding="utf-8")
    with pytest.raises(ValueError, match=error):
        _research_downloads(dist, sources)
