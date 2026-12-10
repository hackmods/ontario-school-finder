"""Official titles of the two-digit CIP series, English and French (Statistics Canada).

Source: "Classification of Instructional Programs (CIP) Canada 2021, Version 1.0", classification structure, the CSV
files on statcan.gc.ca (Statistics Canada Open Licence). The college program list names each program's field with a CIP
code; the field-mix block on a college page groups programs by the code's first two digits (the "series") and needs
the series' official title, never one made up from the programs in it.

The build stops (``SchemaChanged``) when a column header changes, when the English and French files list different
series, or when a series title is empty.
"""
from __future__ import annotations

import csv
import io
import re
from pathlib import Path

from . import fetch, sources

HEADERS = {
    "en": ["Level", "Hierarchical structure", "Code", "Parent", "Class title", "Superscript", "Class definition"],
    "fr": ["Niveau", "Structure hiérarchique", "Code", "Parent", "Titres de classes", "Supérieurs", "Définitions de la classe"],
}
SERIES_LABEL = {"en": "Series", "fr": "Série"}
SERIES_CODE = re.compile(r"^\d{2}\.$")


def parse(text: str, lang: str, source_id: str) -> dict[str, str]:
    """One structure CSV's text -> {"01": title, ...} for its level-1 rows (the series)."""
    rows = csv.reader(io.StringIO(text.lstrip("\ufeff")))
    found = [c.strip() for c in next(rows, [])]
    if found != HEADERS[lang]:
        raise fetch.SchemaChanged(f"{source_id} ({lang}): CIP structure columns changed.\n  expected: {HEADERS[lang]}\n  found:    {found}")
    out: dict[str, str] = {}
    for n, r in enumerate(rows, start=2):
        if not r or r[0].strip() != "1":
            continue
        label, code, title = r[1].strip(), r[2].strip(), r[4].strip()
        if label != SERIES_LABEL[lang] or not SERIES_CODE.match(code) or not title:
            raise fetch.SchemaChanged(f"{source_id} ({lang}) row {n}: expected a series like '01.' with a title, found {r[:5]!r}")
        out[code[:2]] = title
    if not out:
        raise fetch.SchemaChanged(f"{source_id} ({lang}): no series (level 1) rows found")
    return out


def series(en: dict[str, str], fr: dict[str, str], source_id: str = "statcan-cip-2021") -> dict[str, dict[str, str]]:
    if set(en) != set(fr):
        raise fetch.SchemaChanged(f"{source_id}: the English and French files list different series: {sorted(set(en) ^ set(fr))}")
    return {k: {"en": en[k], "fr": fr[k]} for k in sorted(en)}


def build(log=print) -> dict[str, dict[str, str]]:
    """Download (once) and read both structure files -> {"46": {"en": ..., "fr": ...}, ...}."""
    res = sources.CIP_TITLES_RESOURCE
    paths: dict[str, Path] = {}
    for lang, rid, url in (("en", res["id"], res["url"]), ("fr", res["id"] + "-fr", res["url_fr"])):
        paths[lang] = fetch.download(rid, url, expect="csv")
    parsed = {lang: parse(p.read_text(encoding="utf-8"), lang, res["id"]) for lang, p in paths.items()}
    out = series(parsed["en"], parsed["fr"], res["id"])
    log(f"CIP Canada 2021 series titles: {len(out)}")
    return out
