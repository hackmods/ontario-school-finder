"""Statistics Canada tables for colleges and universities (Statistics Canada Open Licence).

Three tables give figures the Ministry's files don't:

- 37-10-0277-01, Postsecondary Student Information System (PSIS) enrolments: full-time and part-time students at
  each institution, beside all Ontario colleges or all Ontario universities;
- 37-10-0233-01, PSIS graduates: credentials awarded each year by level (bachelor's, master's, doctoral; certificate
  and diploma at colleges) and by STEM and BHASE grouping;
- 37-10-0108-01, full-time teaching staff at Canadian universities (FT-UCASS): staff by rank and their median salary.

Each is read from Statistics Canada's own "download selected data" CSV (a GET link, so the raw cache keeps the file
like any other), filtered to Ontario institutions: the full enrolment table is 921 MB. Cells are read by their
COORDINATE (member ids), never by label, and each institution's label is checked against the records
(``names.psis``, ``names.ucass``), so a renamed institution stops the build instead of going quietly missing.

Statistics Canada rounds PSIS counts at random to a multiple of 3, so parts may not add up to the total exactly; a
cell marked x (suppressed), .. (not available), ... (not applicable) or F (too unreliable) has no value and becomes
None with that reason, never 0.
"""
from __future__ import annotations

import csv
import io
import re

from . import fetch, sources

SYMBOLS = {"x": "suppressed", "..": "not_available", "...": "not_applicable", "F": "unreliable"}
# the columns every "download selected data" CSV starts with, then one column per dimension after GEO
LEAD = ["REF_DATE", "GEO", "DGUID"]
TAIL = ["UOM", "UOM_ID", "SCALAR_FACTOR", "SCALAR_ID", "VECTOR", "COORDINATE", "VALUE", "STATUS", "SYMBOL", "TERMINATED", "DECIMALS"]


def parse_table(text: str, source_id: str, dims: list[str]) -> list[dict]:
    """One StatCan CSV -> [{"ref": "2024/2025", "geo": label, "coord": (ints...), "value": float|None, "why": None|reason,
    "flag": "E"|None}]. dims are the dimension column names after GEO, in order; any change stops the build."""
    rows = list(csv.reader(io.StringIO(text.lstrip("﻿"))))
    if not rows:
        raise fetch.SchemaChanged(f"{source_id}: the file is empty")
    head = [h.strip() for h in rows[0]]
    want = LEAD + dims + TAIL
    if head != want:
        raise fetch.SchemaChanged(f"{source_id}: columns changed.\n  expected: {want}\n  found:    {head}")
    ix = {h: i for i, h in enumerate(head)}
    out = []
    for r in rows[1:]:
        if len(r) < len(head):
            if any(c.strip() for c in r):  # StatCan's CSV ends with blank lines; anything else is a broken row
                raise fetch.SchemaChanged(f"{source_id}: expected {len(head)} columns, found a row of {len(r)}: {r[:4]}")
            continue
        r = [c.strip() for c in r]
        try:
            coord = tuple(int(x) for x in r[ix["COORDINATE"]].split("."))
        except ValueError:
            raise fetch.SchemaChanged(f"{source_id}: expected a coordinate like 145.1.1.1, found {r[ix['COORDINATE']]!r}") from None
        if len(coord) < len(dims) + 1:
            raise fetch.SchemaChanged(f"{source_id}: expected {len(dims) + 1} coordinate parts, found {coord}")
        status, raw = r[ix["STATUS"]], r[ix["VALUE"]]
        value, why = None, None
        if status in SYMBOLS:
            why = SYMBOLS[status]
        elif raw == "":
            why = "not_available"
        else:
            try:
                value = float(raw)
            except ValueError:
                raise fetch.SchemaChanged(f"{source_id}: expected a number, found {raw!r} at {coord}") from None
            if value < 0:
                raise fetch.SchemaChanged(f"{source_id}: expected a count or salary of 0 or more, found {value} at {coord}")
        out.append({"ref": r[ix["REF_DATE"]], "geo": r[ix["GEO"]], "labels": [r[ix[d]] for d in dims], "coord": coord[: len(dims) + 1],
                    "value": value, "why": why, "flag": status if status == "E" else None})
    if not out:
        raise fetch.SchemaChanged(f"{source_id}: no data rows")
    return out


def _download(res: dict) -> str:
    path = fetch.download(res["id"], res["url"], expect="csv")
    return path.read_text(encoding="utf-8-sig")


class Table:
    """Cells keyed by (reference period, coordinate); labels of the first (or institution) dimension by member id."""

    def __init__(self, rows: list[dict], label_dim: int):
        self.cells = {(r["ref"], r["coord"]): r for r in rows}
        self.refs = sorted({r["ref"] for r in rows})
        self.labels: dict[int, str] = {}
        for r in rows:
            mid = r["coord"][label_dim]
            lab = label_of(r["geo"]) if label_dim == 0 else r["labels"][label_dim - 1]
            self.labels.setdefault(mid, lab)

    def get(self, ref: str, coord: tuple) -> tuple[float | None, str | None]:
        c = self.cells.get((ref, coord))
        if c is None:
            return None, "not_in_table"
        return c["value"], c["why"]


def load() -> dict:
    """{"enrol": Table, "grads": Table, "ucass": Table} for the Ontario institutions in sources.STATCAN_PS_RESOURCES."""
    out = {}
    for res in sources.STATCAN_PS_RESOURCES:
        t = Table(parse_table(_download(res), res["id"], res["dims"]), res["label_dim"])
        t.source_id, t.res = res["id"], res
        out[res["key"]] = t
    return out


def label_of(name: str) -> str:
    """'Ontario Tech University, Ontario' -> 'Ontario Tech University' (PSIS appends the province)."""
    return re.sub(r", Ontario$", "", name)


def validate(records: dict, sc: dict) -> list[str]:
    """Every names.psis / names.ucass is a label in the table, and every Ontario institution in the table is in the records
    or in ignore.statcan with a reason."""
    P = []
    ignored = {x["name"] for x in (records.get("ignore") or {}).get("statcan", [])}
    for key, name_key, kinds in (("enrol", "psis", ("college", "university")), ("grads", "psis", ("college", "university")), ("ucass", "ucass", ("university",))):
        t = sc[key]
        member = {lab: mid for mid, lab in t.labels.items()}
        known = set()
        for inst in records["institutions"]:
            if inst["type"] not in kinds:
                continue
            nm = (inst.get("names") or {}).get(name_key)
            if nm is None:
                continue
            known.add(nm)
            if nm not in member and key != "grads":  # a new institution can have no graduates yet (Université de l'Ontario français)
                P.append(f"{t.source_id}: expected {inst['id']}'s names.{name_key} {nm!r} in the table, found none (renamed? the table has {sorted(member)[:8]}...)")
        for lab in sorted(member):
            # the staff table gives universities with a medical school twice; the records use "including medical and dental"
            if lab in known or lab in ignored or lab == "Ontario" or lab.endswith(" - Excluding medical and dental"):
                continue
            P.append(f"{t.source_id}: {lab!r} matches no institution's names.{name_key} (add it, or list it in ignore.statcan with a reason)")
    return P


def _n(v):
    return None if v is None else int(round(v))


def _share(part, whole):
    return round(100 * part / whole, 1) if part is not None and whole else None


def enrol_view(t: Table, label: str | None, kind: str) -> dict | None:
    """Full-time and part-time students in the latest year, beside all Ontario colleges or universities."""
    if not label:
        return None
    res = t.res
    mid = next((m for m, lab in t.labels.items() if lab == label), None)
    if mid is None:
        return None
    ref = t.refs[-1]
    itype = {"university": 2, "college": 3}[kind]

    def three(geo, it):
        vals = {}
        for key, reg in (("total", 1), ("full_time", 2), ("part_time", 3)):
            # Geography, field (total), program type (total), credential (total), institution type, registration, status, gender
            v, why = t.get(ref, (geo, 1, 1, 1, it, reg, 1, 1))
            vals[key], vals[key + "_why"] = _n(v), why
        vals["part_time_pct"] = _share(vals["part_time"], (vals["full_time"] or 0) + (vals["part_time"] or 0)) if vals["full_time"] is not None and vals["part_time"] is not None else None
        return vals

    me = three(mid, 1)
    if me["total"] is None and me["full_time"] is None:
        return None
    return {"year": ref, **me, "ontario": three(res["ontario"], itype), "source_id": t.source_id}


ISCED = {3: "certificate", 4: "diploma", 5: "bachelor", 6: "master", 7: "doctoral"}  # member id -> key
CIP_GROUPS = {2: "stem", 3: "science", 4: "engineering", 5: "math_cs", 6: "bhase", 7: "business", 8: "arts_humanities",
              9: "social_behavioural", 10: "legal", 11: "health", 12: "education", 13: "trades_services", 14: "unclassified"}


def grads_view(t: Table, label: str | None, kind: str) -> dict | None:
    """Credentials awarded in the latest year: total, by level, and by STEM / BHASE grouping (with all Ontario colleges or
    universities beside the STEM share)."""
    if not label:
        return None
    mid = next((m for m, lab in t.labels.items() if lab == label), None)
    if mid is None:
        return None
    ref = t.refs[-1]
    itype = {"university": 2, "college": 3}[kind]

    def one(geo, it):
        # Geography, ISCED, institution type, CIP STEM/BHASE grouping, status of student, gender
        total, why = t.get(ref, (geo, 1, it, 1, 1, 1))
        levels = {k: _n(t.get(ref, (geo, m, it, 1, 1, 1))[0]) for m, k in ISCED.items()}
        groups = {k: _n(t.get(ref, (geo, 1, it, m, 1, 1))[0]) for m, k in CIP_GROUPS.items()}
        classified = (groups["stem"] or 0) + (groups["bhase"] or 0)
        return {"total": _n(total), "why": why, "levels": levels, "groups": groups,
                "stem_pct": _share(groups["stem"], classified), "bhase_pct": _share(groups["bhase"], classified)}

    me = one(mid, 1)
    if me["total"] is None:
        return None
    on = one(t.res["ontario"], itype)
    return {"year": ref, **me, "ontario": {"total": on["total"], "stem_pct": on["stem_pct"], "bhase_pct": on["bhase_pct"]}, "source_id": t.source_id}


RANKS = {2: "full", 5: "associate", 8: "assistant", 9: "below_assistant", 10: "other", 11: "all"}


def ucass_view(t: Table, label: str | None, enrol: dict | None, ontario_ratio: dict | None) -> dict | None:
    """Full-time teaching staff by rank and median salary (all ranks), in the latest year; and full-time students per
    full-time teaching staff member when PSIS has the same academic year."""
    if not label:
        return None
    mid = next((m for m, lab in t.labels.items() if lab == label), None)
    if mid is None:
        return None
    ref = t.refs[-1]
    ranks = {k: _n(t.get(ref, (1, mid, m, 1))[0]) for m, k in RANKS.items()}
    median, why = t.get(ref, (1, mid, 11, 4))
    if ranks["all"] is None:
        return None
    out = {"year": ref, "staff": ranks, "median_salary": _n(median), "median_why": why, "source_id": t.source_id, "ratio": None}
    if enrol and enrol.get("full_time"):
        staff, _why = t.get(enrol["year"], (1, mid, 11, 1))
        if staff:
            out["ratio"] = {"year": enrol["year"], "students": enrol["full_time"], "staff": _n(staff),
                            "value": round(enrol["full_time"] / staff, 1), "ontario": ontario_ratio}
    return out


def ontario_ratio(t: Table, pairs: list[tuple[str, dict]]) -> dict | None:
    """All Ontario universities in both tables: full-time students (PSIS) over full-time teaching staff (FT-UCASS),
    for the PSIS year. pairs: [(ucass label, enrol view)]."""
    students = staff = 0
    year = None
    n = 0
    for label, enrol in pairs:
        mid = next((m for m, lab in t.labels.items() if lab == label), None)
        if mid is None or not enrol or not enrol.get("full_time"):
            continue
        s, _why = t.get(enrol["year"], (1, mid, 11, 1))
        if not s:
            continue
        year = enrol["year"]
        students += enrol["full_time"]
        staff += s
        n += 1
    if not staff:
        return None
    return {"year": year, "students": students, "staff": int(staff), "value": round(students / staff, 1), "institutions": n}


def views(sc: dict, inst: dict) -> dict:
    names = inst.get("names") or {}
    e = enrol_view(sc["enrol"], names.get("psis"), inst["type"])
    g = grads_view(sc["grads"], names.get("psis"), inst["type"])
    return {"psis_enrol": e, "psis_grads": g}


def attach(sc: dict, records: dict, institutions: list[dict]) -> None:
    """Add psis_enrol, psis_grads and ucass to each built institution (in place)."""
    by_id = {i["id"]: i for i in records["institutions"]}
    for inst in institutions:
        inst.update(views(sc, by_id[inst["id"]]))
    pairs = [(by_id[i["id"]]["names"].get("ucass"), i["psis_enrol"]) for i in institutions if i["type"] == "university"]
    on = ontario_ratio(sc["ucass"], pairs)
    for inst in institutions:
        inst["ucass"] = ucass_view(sc["ucass"], by_id[inst["id"]]["names"].get("ucass"), inst["psis_enrol"], on) if inst["type"] == "university" else None


def used_sources(inst: dict) -> set[str]:
    return {v["source_id"] for k in ("psis_enrol", "psis_grads", "ucass") if (v := inst.get(k))}

