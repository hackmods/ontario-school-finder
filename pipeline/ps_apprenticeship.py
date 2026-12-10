"""Apprenticeships in Ontario: registrations and certifications by major trade group (Statistics Canada Open Licence).

Source: Statistics Canada's Registered Apprenticeship Information System (RAIS), tables 37-10-0219-01 (apprenticeship registrations) and
37-10-0220-01 (apprenticeship certifications granted). Ontario only, both sexes, all ages, the latest calendar year.

What a figure is: a count of RECORDS, not people (the tables' footnote 3): one person registered in two trades counts twice. Statistics
Canada rounds each count at random to a multiple of 3, so the trade groups may not add to the total. The "major trade groups" are a
special grouping Statistics Canada made from the 2021 National Occupational Classification, not the list of trades Skilled Trades Ontario
names, and the tables do not separate Red Seal trades from others; the pages say so and link Skilled Trades Ontario for the trade list.
Ontario's own apprenticeship open file (2013) is not used.

Cells are read by their COORDINATE (member ids) and each member's name is checked against sources.py, so a moved id or a renamed member
stops the build (``SchemaChanged``) instead of showing another figure under our label. A cell Statistics Canada suppresses (``x``),
doesn't publish (``..``) or marks too unreliable (``F``) is None with the reason, never 0.
"""
from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path

from . import fetch, sources
from .ps_statcan import parse_table


def parse(text: str, res: dict) -> dict:
    """One table's CSV -> {"year": "2024", "rows": [{"id": trade member id, "name": ..., "value": count or None, "why": None|reason}]}."""
    rows = parse_table(text, res["id"], res["dims"])
    refs = sorted({r["ref"] for r in rows})
    if len(refs) != 1 or not re.fullmatch(r"\d{4}", refs[0]):
        raise fetch.SchemaChanged(f"{res['id']}: expected one calendar year like 2024, found {refs}")
    table = list(csv.reader(io.StringIO(text.lstrip("﻿"))))  # parse_table has checked the header; the unit of measure is not part of its rows
    ux = [h.strip() for h in table[0]].index("UOM")
    uoms = {r[ux].strip() for r in table[1:] if len(r) > ux and any(c.strip() for c in r)}
    if uoms != {"Number"}:
        raise fetch.SchemaChanged(f"{res['id']}: expected counts (unit Number), found {sorted(uoms)}")
    tdim = res["trade_dim"]
    out, seen = [], set()
    for r in rows:
        coord = r["coord"]
        where = f"{res['id']} at {'.'.join(map(str, coord))}"
        if coord[0] != 7 or r["geo"] != "Ontario":
            raise fetch.SchemaChanged(f"{where}: expected Ontario (member 7), found member {coord[0]} ({r['geo']!r})")
        for i, want in enumerate(res["fixed"]):
            if want is not None and r["labels"][i] != want:
                raise fetch.SchemaChanged(f"{where}: expected {res['dims'][i].lower()} {want!r}, found {r['labels'][i]!r}")
        mid, name = coord[tdim + 1], r["labels"][tdim]
        if res["members"].get(mid) != name:
            raise fetch.SchemaChanged(f"{where}: expected {res['dims'][tdim].lower()} {res['members'].get(mid)!r}, found {name!r}")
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
    for res in sources.STATCAN_RAIS_RESOURCES:
        path = fetch.download(res["id"], res["url"], expect="csv")
        t = parse(path.read_text(encoding="utf-8-sig"), res)
        years.add(t["year"])
        res["year"] = t["year"]  # the period the file describes, as the sources table says it
        by_key[res["key"]] = {r["id"]: r for r in t["rows"]}
    if len(years) != 1:
        raise fetch.SchemaChanged(f"apprenticeships: expected one calendar year in both tables, found {sorted(years)}")
    year = years.pop()
    reg, cert = by_key["registrations"], by_key["certifications"]
    trades = []
    for mid, name in sources.RAIS_TRADES.items():
        trades.append({"id": mid, "name": name, "registrations": reg[mid]["value"], "registrations_why": reg[mid]["why"],
                       "certifications": cert[mid]["value"], "certifications_why": cert[mid]["why"]})
    total, groups = trades[0], trades[1:]
    log(f"  apprenticeships, Ontario {year}: {total['registrations']} registrations, {total['certifications']} certifications, {len(groups)} trade groups")
    return {"year": year, "total": total, "trades": groups,
            "source_ids": {"registrations": sources.STATCAN_RAIS_RESOURCES[0]["id"], "certifications": sources.STATCAN_RAIS_RESOURCES[1]["id"]},
            "note": "Counts of records, not people; randomly rounded, so trade groups may not add to the total."}


def write(out_dir: Path, data: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "apprenticeships.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
