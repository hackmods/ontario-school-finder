"""Transitions to postsecondary education (Ontario Data Catalogue, Open Government Licence – Ontario): of the
students who started Grade 9 in a publicly funded Ontario school in a given year, how many entered college,
university, an apprenticeship or other postsecondary education (an OSAP record) within 7 years. Provincial and
by the Ministry of Education's five regions. The Ministry rounds every number to the nearest 5 and suppresses counts
under 10; a suppressed value is None, never 0.

Writes site/data/transitions.json. The figures appear only in the "After high school" guide: never on a school,
board or postal-area page, and never compared between schools."""
from __future__ import annotations

import json
import re

from . import fetch, sources

MEASURES = {  # the file's label -> key
    "University Entry": "university",
    "College Entry": "college",
    "Apprenticeship Entry": "apprenticeship",
    "Other PSE Entry (OSAP record)": "other",
    "Total Entry": "total",
    "Did Not Enter": "none",
}
HEAD_PROV = ["Cohort", "Postsecondary Entry Within 7 Years of Starting Grade 9", "Number of Students", "Percentage of Students"]
HEAD_REG = ["Region"] + HEAD_PROV
REGIONS = ["Central Region", "East Region", "North Region", "Toronto Region", "West Region"]


def _num(v: str, where: str) -> int | None:
    v = v.strip()
    if v in {"*", "", "x", "X"}:
        return None
    if not re.fullmatch(r"[\d,]+", v):
        raise fetch.SchemaChanged(f"{where}: expected a count, found {v!r}")
    return int(v.replace(",", ""))


def _pct(v: str, where: str) -> float | None:
    v = v.strip()
    if v in {"*", "", "x", "X"}:
        return None
    m = re.fullmatch(r"(\d+(?:\.\d+)?)%", v)
    if not m:
        raise fetch.SchemaChanged(f"{where}: expected a percentage, found {v!r}")
    return float(m[1])


def parse(text: str, regional: bool, where: str) -> dict:
    """{cohort: {measure: {"n", "pct"}}} (provincial) or {region: {cohort: ...}} (regional)."""
    lines = [ln for ln in text.lstrip("﻿").splitlines() if ln.strip()]
    head = [h.strip() for h in lines[0].split("|")]
    want = HEAD_REG if regional else HEAD_PROV
    if head != want:
        raise fetch.SchemaChanged(f"{where}: expected columns {want}, found {head}")
    out: dict = {}
    for i, ln in enumerate(lines[1:], 2):
        cells = [c.strip() for c in ln.split("|")]
        if len(cells) != len(want):
            raise fetch.SchemaChanged(f"{where} line {i}: expected {len(want)} cells, found {len(cells)}")
        region = cells.pop(0) if regional else None
        cohort, label, n, pct = cells
        if not re.fullmatch(r"\d{4}-\d{4}", cohort):
            raise fetch.SchemaChanged(f"{where} line {i}: expected a cohort like 2016-2017, found {cohort!r}")
        if label not in MEASURES:
            raise fetch.SchemaChanged(f"{where} line {i}: expected one of {list(MEASURES)}, found {label!r}")
        if regional and region not in REGIONS:
            raise fetch.SchemaChanged(f"{where} line {i}: expected one of {REGIONS}, found {region!r}")
        node = out.setdefault(region, {}) if regional else out
        node.setdefault(f"{cohort[:4]}-{cohort[7:]}", {})[MEASURES[label]] = {"n": _num(n, where), "pct": _pct(pct, where)}
    return out


def build(log=print) -> dict:
    """Download both files, parse and check them, and return what the guide shows: every cohort provincially, and
    the latest cohort by region."""
    prov_res, reg_res = sources.TRANSITIONS_RESOURCES
    prov = parse(fetch.download(prov_res["id"], prov_res["url"], expect="txt").read_text(encoding="utf-8-sig"), False, prov_res["id"])
    reg = parse(fetch.download(reg_res["id"], reg_res["url"], expect="txt").read_text(encoding="utf-8-sig"), True, reg_res["id"])
    cohorts = sorted(prov)
    if not cohorts:
        raise fetch.SchemaChanged(f"{prov_res['id']}: no cohorts")
    for c in cohorts:
        missing = set(MEASURES.values()) - set(prov[c])
        if missing:
            raise fetch.SchemaChanged(f"{prov_res['id']} {c}: expected every measure, missing {sorted(missing)}")
    latest = cohorts[-1]
    for r in REGIONS:
        if latest not in reg.get(r, {}):
            raise fetch.SchemaChanged(f"{reg_res['id']}: expected {r} for cohort {latest}, not found")
    log(f"  transitions to postsecondary: cohorts {cohorts[0]} to {latest}, {len(REGIONS)} regions")
    return {
        "cohorts": [{"cohort": c, "measures": prov[c]} for c in cohorts],
        "latest": latest,
        "regions": [{"region": r, "measures": reg[r][latest]} for r in REGIONS],
        "source_ids": [prov_res["id"], reg_res["id"]],
    }


def write(out_dir, data: dict) -> None:
    (out_dir / "transitions.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
