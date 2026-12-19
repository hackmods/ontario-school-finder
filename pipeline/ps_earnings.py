"""What Ontario graduates earned after graduating, by credential and field of study (Statistics Canada Open Licence).

Source: Statistics Canada's Education and Labour Market Longitudinal Platform (ELMLP), "Labour market outcome indicators of
postsecondary graduates", tables 37-10-0281-01 (two years after graduation) and 37-10-0285-01 (ten years after), released
24 June 2026. Both use the "alternative primary groupings" of the Classification of Instructional Programs (CIP Canada 2021),
which carries each two-digit CIP series under its primary grouping, so a college's or university's field (a CIP series, as the
Ministry's files give it) joins to a row by its series code with no mapping of our own.

Why these two of the ten tables (37-10-0279 to -0288): the tables differ in the follow-up period (two, five, ten years, or the
same graduates followed over time) and in the field grouping (alternative primary groupings, or STEM and BHASE). The "alternative
primary groupings" tables are the only ones that give the field of study as the CIP series; the STEM and BHASE tables give
science, engineering, business and the like, which cannot be joined to a college's list of programs. Of those, the single-period
tables give the *latest* graduating class at each follow-up (2022 at two years, 2014 at ten), where the longitudinal tables
(-0280, -0283, -0287, -0288) stop at 2014 for every follow-up.

What a figure is: the median employment income, in 2024 constant dollars (rounded to the nearest $100), of Ontario graduates
with that credential in that field who reported employment income in the tax year, excluding full-time students that year. It
is the figure for *all Ontario graduates* in the field, never one institution's. Cells Statistics Canada suppresses (``x``) or
doesn't publish (``..``) are None with the reason, never 0.

The build stops (``SchemaChanged``) when a table's columns change, or when a member id no longer carries the name sources.py
expects (qualification, field, gender, age group, status, characteristic or statistic), or the file has more than one reference
period.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import fetch, sources
from .ps_statcan import parse_table


def _strip(label: str) -> str:
    """'Engineering [14]' -> 'Engineering' (the table's footnote marker is not part of the name)."""
    return re.sub(r"\s*\[[^\]]*\]$", "", label).strip()


def _gate(res: dict, row: dict) -> tuple[int, str | None, int, str]:
    """Check one row's members against the names in sources.py. Returns (qualification id, field code or None, statistic id)."""
    cell = sources.EARNINGS_CELL
    labels = row["labels"]  # qualification, field, gender, age group, status, characteristic, statistic
    coord = row["coord"]  # geography, then the same seven
    where = f"{res['id']} at {'.'.join(map(str, coord))}"
    if coord[0] != 7:
        raise fetch.SchemaChanged(f"{where}: expected Ontario (member 7), found member {coord[0]} ({row['geo']!r})")
    qual = coord[1]
    if sources.EARNINGS_QUALS.get(qual) != labels[0]:
        raise fetch.SchemaChanged(f"{where}: expected educational qualification {sources.EARNINGS_QUALS.get(qual)!r}, found {labels[0]!r}")
    fld = coord[2]
    code = next((k for k, (mid, _name) in sources.EARNINGS_FIELDS.items() if mid == fld), None)
    if code is not None:
        if _strip(labels[1]) != sources.EARNINGS_FIELDS[code][1]:
            raise fetch.SchemaChanged(f"{where}: expected field of study {sources.EARNINGS_FIELDS[code][1]!r}, found {labels[1]!r}")
    elif fld == 1:
        if labels[1] != "Total, field of study":
            raise fetch.SchemaChanged(f"{where}: expected 'Total, field of study', found {labels[1]!r}")
    for i, key in ((2, "gender"), (3, "age"), (4, "status"), (5, "characteristic")):
        want_id, want = cell[key]
        if coord[i + 1] != want_id or labels[i] != want:
            raise fetch.SchemaChanged(f"{where}: expected {want!r} (member {want_id}), found {labels[i]!r} (member {coord[i + 1]})")
    return qual, ("total" if fld == 1 else code), coord[7]


def parse(text: str, res: dict) -> dict:
    """One table's CSV -> {"cohort": "2022", "cells": {qualification id: {field code or "total": {"n", "median", "why"}}}}."""
    rows = parse_table(text, res["id"], sources.EARNINGS_DIMS)
    refs = sorted({r["ref"] for r in rows})
    if len(refs) != 1 or not re.fullmatch(r"\d{4}", refs[0]):
        raise fetch.SchemaChanged(f"{res['id']}: expected one graduating class (a year), found {refs}")
    number, median = sources.EARNINGS_CELL["number"], sources.EARNINGS_CELL["median"]
    cells: dict[int, dict[str, dict]] = {}
    for r in rows:
        qual, fld, stat = _gate(res, r)
        if fld is None:  # a primary grouping, not a series: read, checked above, not used
            continue
        want = {number[0]: number[1], median[0]: median[1]}
        if stat not in want or r["labels"][6] != want[stat]:
            raise fetch.SchemaChanged(f"{res['id']}: expected statistic {want}, found {r['labels'][6]!r} (member {stat})")
        c = cells.setdefault(qual, {}).setdefault(fld, {"n": None, "median": None, "why": None})
        if stat == number[0]:
            c["n"] = None if r["value"] is None else int(round(r["value"]))
        else:
            c["median"] = None if r["value"] is None else int(round(r["value"]))
            c["why"] = r["why"]
    if not cells:
        raise fetch.SchemaChanged(f"{res['id']}: no usable rows")
    return {"cohort": refs[0], "cells": cells}


def build(log=print) -> dict:
    out = {}
    for res in sources.STATCAN_EARNINGS_RESOURCES:
        path = fetch.download(res["id"], res["url"], expect="csv")
        t = parse(path.read_text(encoding="utf-8-sig"), res)
        cohort = int(t["cohort"])
        t.update({"id": res["id"], "years_after": res["years_after"], "measured": cohort + res["years_after"],
                  "published": res["published"], "pid": res["pid"]})
        res["year"] = f"graduating class of {cohort}"  # the period the file describes, as the sources table says it
        out[res["key"]] = t
        got = sum(1 for q in t["cells"].values() for c in q.values() if c["median"] is not None)
        log(f"  earnings {res['years_after']} years after graduating: class of {cohort}, {got} published medians")
    return {"tables": out, "quals": {str(k): v for k, v in sources.EARNINGS_QUALS.items()},
            "dollars": "2024 constant dollars",
            "note": "Median employment income of Ontario graduates reporting employment income (full-time students that year excluded), rounded to the nearest $100. All Ontario graduates in the field, not one institution's."}


def write(out_dir: Path, data: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    slim = {**data, "tables": {k: {**t, "cells": {str(q): c for q, c in t["cells"].items()}} for k, t in data["tables"].items()}}
    (out_dir / "earnings.json").write_text(json.dumps(slim, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def cell(data: dict, key: str, qual: int, field: str) -> dict | None:
    """The cell for a credential (qualification id) and a field (CIP series code, or "total") in table "two" or "ten"."""
    t = data["tables"].get(key)
    if not t:
        return None
    return (t["cells"].get(str(qual)) or t["cells"].get(qual) or {}).get(field)


# ---------------------------------------------------------------------------------------------------------------
# joining to institutions
# ---------------------------------------------------------------------------------------------------------------
# A college's credential, in Statistics Canada's categories. This pairing is the site's own matching (the Ministry's list says
# "Ontario College Diploma", Statistics Canada says "Career, technical or professional training diploma"), so the page says so.
CRED_QUAL = {"Certificate": 3, "Diploma": 4, "Advanced Diploma": 4, "Graduate Certificate": 5,
             "Bachelor's degree (Baccalaureate)": 7, "Master's degree": 11}
UNIVERSITY_QUAL = 7  # a university's fields are shares of all enrolment; the undergraduate degree is the one credential every field has
LINES = 3


def _line(data: dict, code: str, qual: int, size: dict, titles: dict) -> dict:
    c = cell(data, "two", qual, code) or {"median": None, "why": "not_in_table", "n": None}
    return {"code": code, "field": titles["en"], "field_fr": titles["fr"], "qual": qual, "credential": sources.EARNINGS_QUALS[qual],
            "median": c["median"], "why": c["why"], "n": c["n"], **size}


def for_college(data: dict, programs: list[dict], titles: dict) -> dict | None:
    """The college's three largest CIP families by count of approved programs that the table carries."""
    rows = [p for p in programs if not p["non_credit"]]
    fam: dict[str, list[dict]] = {}
    for p in rows:
        fam.setdefault(p["cip"][:2], []).append(p)
    order = sorted(fam, key=lambda k: (-len(fam[k]), k))
    lines, skipped = [], []
    for code in order:
        if code not in sources.EARNINGS_FIELDS:
            if len(lines) < LINES:
                skipped.append(code)
            continue
        if len(lines) == LINES:
            break
        # counted by Statistics Canada's category: diplomas and advanced diplomas share one, and apart each can lose to a smaller category
        quals: dict[int, int] = {}
        for p in fam[code]:
            q = CRED_QUAL[p["credential"]]
            quals[q] = quals.get(q, 0) + 1
        best = min(quals, key=lambda q: (-quals[q], q))
        lines.append(_line(data, code, best, {"programs": len(fam[code]), "of_programs": len(rows), "credential_programs": quals[best]}, titles[code]))
    return {"basis": "programs", "lines": lines, "skipped": skipped} if lines else None


def for_university(data: dict, detail: dict, titles: dict) -> dict | None:
    """The university's three largest fields by enrolment (the page's own "What students study" order) that the table carries."""
    lines, skipped = [], []
    for f in detail["fields"]:
        if f["code"] == "89" or f["n"] is None:
            continue
        if f["code"] not in sources.EARNINGS_FIELDS:
            if len(lines) < LINES:
                skipped.append(f["code"])
            continue
        if len(lines) == LINES:
            break
        lines.append(_line(data, f["code"], UNIVERSITY_QUAL, {"share_pct": f["pct"]}, titles[f["code"]]))
    return {"basis": "enrolment", "lines": lines, "skipped": skipped} if lines else None


def attach(data: dict, institutions: list[dict], cprog: dict) -> None:
    """Add "earnings" to each built institution: its three largest fields, each with the Ontario-wide median for the credential."""
    from .ps_detail import CIP_SERIES
    titles = {k: {"en": v[0], "fr": v[1]} for k, v in CIP_SERIES.items()}
    titles.update({k: v for k, v in (cprog.get("cip_titles") or {}).items()})
    two = data["tables"]["two"]
    for inst in institutions:
        e = (for_college(data, cprog["colleges"].get(inst["id"], []), titles) if inst["type"] == "college"
             else for_university(data, inst["detail"], titles) if inst.get("detail") else None)
        if e:
            e.update({"cohort": two["cohort"], "measured": two["measured"], "source_id": two["id"], "published": two["published"], "dollars": data["dollars"]})
        inst["earnings"] = e
