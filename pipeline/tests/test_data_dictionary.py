"""The data dictionary describes every download exactly, in both languages, and the data package says the same."""
import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "site"))
import data_dictionary  # noqa: E402

DOWNLOADS = ROOT / "site" / "data" / "downloads"
have_data = pytest.mark.skipif(not DOWNLOADS.exists(), reason="no built data")
BY_NAME = {f["name"]: f for f in data_dictionary.files()}


def rows(name):
    with (DOWNLOADS / name).open(encoding="utf-8-sig", newline="") as fh:
        yield from csv.DictReader(fh)


@have_data
def test_every_download_and_column_is_described():
    assert {p.name for p in DOWNLOADS.glob("*.csv")} == set(BY_NAME)
    data_dictionary.check(DOWNLOADS)
    for f in BY_NAME.values():
        for column, kind, meaning, _values in f["columns"]:
            assert kind in {"string", "number", "integer", "boolean", "date"} and str(meaning).endswith((".", "%")) or len(str(meaning)) > 5, (f["name"], column)


def test_a_new_column_stops_the_build(tmp_path):
    header = [c[0] for c in BY_NAME["enrolment.csv"]["columns"]]
    (tmp_path / "enrolment.csv").write_text(",".join([*header, "surprise"]) + "\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="surprise"):
        data_dictionary.check(tmp_path)


@have_data
@pytest.mark.parametrize("name", sorted(BY_NAME))
def test_values_match_what_the_dictionary_says(name):
    f = BY_NAME[name]
    # a list of values that ends in … gives examples, and a sentence isn't a list
    listed = {c: {v.split(":")[0].strip() for v in vals.split(" | ")} for c, _k, _m, vals in f["columns"] if vals and "…" not in vals and "–" not in vals and vals not in ("%", "$")}
    kinds = {c: k for c, k, _m, _v in f["columns"]}
    seen, keys, n = {c: set() for c in listed}, set(), 0
    for r in rows(name):
        n += 1
        keys.add(tuple(r[k] for k in f["key"]))
        for c, k in kinds.items():
            v = r[c]
            if not v:
                continue
            if k in ("number", "integer"):
                float(v)
            elif k == "date":
                assert len(v) == 10 and v[4] == v[7] == "-", (c, v)
            elif k == "boolean":
                assert v in ("True", "False"), (c, v)
            if c in seen:
                seen[c].add(v)
    assert len(keys) == n, f"{name}: {f['key']} doesn't identify a row"
    for c, values in seen.items():
        values = {x for v in values for x in v.split()} if c == "ib_programmes" else values
        assert values <= listed[c], (c, sorted(values - listed[c])[:8])


def test_the_data_package_holds_every_column():
    p = json.loads(data_dictionary.package("https://example.test", "2026-12-23", {n: 1 for n in BY_NAME}, {}))
    assert [r["path"] for r in p["resources"]] == [f"downloads/{n}" for n in BY_NAME]
    for r, f in zip(p["resources"], BY_NAME.values()):
        assert [x["name"] for x in r["schema"]["fields"]] == [c[0] for c in f["columns"]]
        assert all(x["description"] for x in r["schema"]["fields"])


def test_every_meaning_has_french():
    fr = {}
    for p in (ROOT / "site" / "i18n" / "fr").glob("*.json"):
        fr |= json.loads(p.read_text(encoding="utf-8"))
    said = {str(x) for f in BY_NAME.values() for x in (f["title"], f["about"], *(c[2] for c in f["columns"]))} | {str(m) for _k, m in data_dictionary.school_json()}
    assert not sorted(said - set(fr))
