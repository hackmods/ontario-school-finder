"""What tuition averages in Ontario degree programs (Statistics Canada Open Licence).

Source: Statistics Canada's Tuition and Living Accommodation Costs survey, tables 37-10-0045-01 (the four overall averages: Canadian
and international students, undergraduate and graduate) and 37-10-0003-01 to 37-10-0006-01 (the same four by field of study). Ontario
only, the latest academic year, current dollars as published.

What a figure is: the average tuition fee for *degree programs* in Ontario, weighted with Statistics Canada's latest enrolment data
(2023/24), before financial aid and tax credits. Most college programs are diplomas and certificates, which these tables do not cover;
and the figure is never one institution's fee. The pages say so in those words. The newest year (2026/2027) is marked preliminary by
Statistics Canada; ``sources.TUITION_PRELIMINARY`` names it, and the label drops when the table moves on.

Cells are read by their COORDINATE (member ids) and each member's name is checked against sources.py, so a moved id or a renamed
member stops the build (``SchemaChanged``) instead of showing another figure under our label. The "Total, field of study" row of each
by-field table must equal the matching level in 37-10-0045-01: two tables that disagree stop the build too. A cell Statistics Canada
suppresses (``x``), doesn't publish (``..``) or marks too unreliable (``F``) is None with the reason, never 0.
"""
from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path

from . import fetch, sources
from .ps_statcan import parse_table

DOLLARS = "current dollars"


def parse(text: str, res: dict) -> dict:
    """One table's CSV -> {"year": "2026/2027", "rows": [{"id": member id, "name": ..., "value": dollars or None, "why": None|reason}]}."""
    rows = parse_table(text, res["id"], res["dims"])
    refs = sorted({r["ref"] for r in rows})
    if len(refs) != 1 or not re.fullmatch(r"\d{4}/\d{4}", refs[0]):
        raise fetch.SchemaChanged(f"{res['id']}: expected one academic year like 2026/2027, found {refs}")
    table = list(csv.reader(io.StringIO(text.lstrip("﻿"))))  # parse_table has checked the header; the unit of measure is not part of its rows
    ux = [h.strip() for h in table[0]].index("UOM")
    uoms = {r[ux].strip() for r in table[1:] if len(r) > ux}
    if uoms != {"Current dollars"}:
        raise fetch.SchemaChanged(f"{res['id']}: expected current dollars, found {sorted(uoms)}")
    out, seen = [], set()
    for r in rows:
        coord = r["coord"]
        where = f"{res['id']} at {'.'.join(map(str, coord))}"
        if coord[0] != 7 or r["geo"] != "Ontario":
            raise fetch.SchemaChanged(f"{where}: expected Ontario (member 7), found member {coord[0]} ({r['geo']!r})")
        mid, name = coord[1], r["labels"][0]
        if res["members"].get(mid) != name:
            raise fetch.SchemaChanged(f"{where}: expected {res['dims'][0].lower()} {res['members'].get(mid)!r}, found {name!r}")
        if mid in seen:
            raise fetch.SchemaChanged(f"{where}: expected each member once, found {name!r} twice")
        seen.add(mid)
        out.append({"id": mid, "name": name, "value": None if r["value"] is None else int(round(r["value"])), "why": r["why"]})
    missing = sorted(set(res["members"]) - seen)
    if missing:
        raise fetch.SchemaChanged(f"{res['id']}: expected members {missing} ({[res['members'][m] for m in missing]}), found none")
    return {"year": refs[0], "rows": out}


def build(log=print) -> dict:
    by_key, years = {}, set()
    for res in sources.STATCAN_TUITION_RESOURCES:
        path = fetch.download(res["id"], res["url"], expect="csv")
        t = parse(path.read_text(encoding="utf-8-sig"), res)
        years.add(t["year"])
        res["year"] = t["year"]  # the period the file describes, as the sources table says it
        by_key[res["key"]] = t
    if len(years) != 1:
        raise fetch.SchemaChanged(f"tuition tables: expected one academic year in all five tables, found {sorted(years)}")
    year = years.pop()
    levels = {r["id"]: r for r in by_key["levels"]["rows"]}
    out_levels, out_fields = [], {}
    for res in sources.STATCAN_TUITION_RESOURCES:
        if res["key"] == "levels":
            continue
        lv = levels[res["level"]]
        fields = [r for r in by_key[res["key"]]["rows"] if r["id"] != res["total"]]
        tot = next(r for r in by_key[res["key"]]["rows"] if r["id"] == res["total"])
        if tot["value"] != lv["value"]:
            raise fetch.SchemaChanged(f"{res['id']}: expected the total ({tot['value']}) to equal the {lv['name']} average in 37-10-0045-01 ({lv['value']})")
        out_levels.append({"key": res["key"], "level": res["level"], "label": lv["name"], "value": lv["value"], "why": lv["why"],
                           "source_id": "statcan-37100045", "field_source_id": res["id"]})
        out_fields[res["key"]] = [{"name": r["name"], "value": r["value"], "why": r["why"]} for r in fields]
        log(f"  tuition {lv['name'].lower()}, {year}: ${lv['value']:,} ({len(fields)} fields)")
    return {"year": year, "dollars": DOLLARS, "preliminary": year == sources.TUITION_PRELIMINARY, "levels": out_levels, "fields": out_fields,
            "note": "Average tuition fee for Ontario degree programs, weighted by 2023/24 enrolment, before financial aid and tax credits."}


def write(out_dir: Path, data: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "tuition.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
