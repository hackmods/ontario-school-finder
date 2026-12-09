"""Colleges and universities: a directory beside the schools, never in a school figure.

Ontario's publicly assisted colleges and universities, with their campuses as the Ministry of Colleges and
Universities' enrolment files name them. The hand-kept records (site/post-secondary/institutions.json) add what the
files don't have: each campus's street address with its source, the language of instruction where the institution
states it, and campuses that closed. Figures come only from openly published files:

- college and university enrolment (headcount by campus, domestic and international by year);
- the college Key Performance Indicators (graduate employment, graduate and employer satisfaction, graduation rate);
- the Ontario University Graduate Survey (graduates employed 6 months and 2 years after graduating);
- OSAP's default rates (no licence stated; used with the owner's approval, labelled like board finance).

Nothing here is ranked or sorted by a figure, and nothing enters a school's figures, medians, similar schools,
nearest-school areas or Compare. School files are untouched: each secondary school's nearest college and university
campus goes in post-secondary.json, and the generator looks it up (so scripts/diff_provincial.py stays clean).

The build stops with expected-vs-found whenever the records and the Ministry's files disagree: an institution or
campus the records don't know, a renamed column, a name in a figures file that matches no institution, or an
energy-file row a campus cites that is no longer there.
"""
from __future__ import annotations

import csv
import io
import json
import math
import re
import time
import zipfile
from collections import Counter, defaultdict
from datetime import date

import openpyxl

from . import config, fetch, geo, sources
from .fetch import SourceUnavailable

RECORDS = config.ROOT / "site" / "post-secondary" / "institutions.json"
TYPES = ("college", "university")
KINDS = {"main", "campus", "partner", "at-other-institution", "online", "unclear", "outside-ontario"}
PIN_KINDS = {"main", "campus", "partner", "at-other-institution"}  # a pin where the address is confirmed
NEAR_KINDS = {"main", "campus"}  # what "nearest campus" measures to (not partners, not affiliated colleges)
STATUSES = {"open", "ended", "paused", "closing"}
LANGUAGES = {None, "English", "French", "bilingual"}
NAME_KEYS = {"college": {"mcu", "kpi", "osap"}, "university": {"mcu", "ougs", "osap"}}
POSTAL_RE = re.compile(r"^[A-Z]\d[A-Z] \d[A-Z]\d$")
SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
URL_RE = re.compile(r"^https?://[^\s/]+\.[^\s]+$")

COLLEGE_SHEETS = {
    "Campus": ["College Name", "Fiscal Year", "Campus Name", "Headcount Full-Time Fall"],
    "Status": ["College Name", "Fiscal Year", "Funding Status Student Origin", "Headcount Full-Time Fall"],
}
UNIV_SHEETS = {
    "Campus": ["Institution Name (D)", "Fiscal Year", "Study Level 1 Desc", "University Campus En Desc", "HEADCOUNT"],
    "Status": ["Institution", "Fiscal Year", "Study Level", "Immigration Status", "HEADCOUNT"],
}
KPI_HEADER_RE = re.compile(r"^(\d{4}) to (\d{4}) KPI \((\d{4}) to (\d{4}) Grads\)$")
OUGS_TITLES = {"six_months": "Graduate Employment Rates Six Months after Graduation by Institution",
               "two_years": "Graduate Employment Rates Two Years after Graduation by Institution"}
OSAP_TOTALS = {"ONTARIO COLLEGES TOTAL": "college", "ONTARIO UNIVERSITIES TOTAL": "university"}
BPS_COLUMNS = ["Organization", "Property Name", "Address", "City", "Postal Code"]


class RecordsInvalid(fetch.SchemaChanged):
    """The college and university records and the Ministry's files disagree; the message says what and where."""


# ---------------------------------------------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------------------------------------------
def year_label(y: str) -> str:
    """'2024-2025' -> '2024-25' (the site's way of writing school years)."""
    m = re.fullmatch(r"(\d{4})-(\d{4})", str(y).strip())
    return f"{m.group(1)}-{m.group(2)[2:]}" if m else str(y).strip()


def fsa_of(postal: str | None) -> str | None:
    p = (postal or "").replace(" ", "").upper()
    return p[:3] if re.fullmatch(r"[A-Z]\d[A-Z]\d[A-Z]\d", p) else None


def norm(s) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip().casefold()


class Count:
    """A headcount summed from parts, some of which may be suppressed ('*', fewer than 10 students)."""

    __slots__ = ("n", "suppressed")

    def __init__(self):
        self.n, self.suppressed = 0, 0

    def add(self, v, where: str) -> None:
        if v is None or (isinstance(v, str) and not v.strip()):
            return
        if isinstance(v, str) and v.strip() == "*":
            self.suppressed += 1
            return
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            if v < 0 or v != int(v):
                raise fetch.SchemaChanged(f"{where}: expected a whole headcount, found {v!r}")
            self.n += int(v)
            return
        raise fetch.SchemaChanged(f"{where}: expected a headcount or '*', found {v!r}")

    def out(self) -> dict:
        """{"n": total or None, "note": None | "at_least" (some parts suppressed) | "suppressed" (all of it)}"""
        if self.suppressed and not self.n:
            return {"n": None, "note": "suppressed"}
        return {"n": self.n, "note": "at_least" if self.suppressed else None}

    def seen(self) -> bool:
        return bool(self.n or self.suppressed)


def _pct(v, where: str, *, fraction: bool) -> tuple[float | None, str | None]:
    """A rate cell -> (percent with one decimal, None) or (None, why). 'x' and '*' are suppressed; '---' is none."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None, "missing"
    if isinstance(v, str):
        t = v.strip()
        if t.lower() in ("x", "*"):
            return None, "suppressed"
        if t in ("---", "--", "-", "N/A", "n/a", "NA"):
            return None, "not_available"
        try:
            v = float(t)
        except ValueError:
            raise fetch.SchemaChanged(f"{where}: expected a rate, 'x', '*' or '---', found {v!r}") from None
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        raise fetch.SchemaChanged(f"{where}: expected a rate, found {v!r}")
    p = v * 100 if fraction else float(v)
    if not 0 <= p <= 100 or (fraction and v > 1):
        raise fetch.SchemaChanged(f"{where}: expected a rate between 0 and {1 if fraction else 100}, found {v!r}")
    return round(p, 1), None


def _workbook(path):
    """Open a workbook; OSAP's university file carries a broken print-titles name ('#N/A') that openpyxl refuses,
    so on that error the defined names (print settings only, no data) are dropped and it is opened again."""
    try:
        return openpyxl.load_workbook(path, read_only=True, data_only=True)
    except ValueError as e:
        why = f"{e} {e.__cause__ or ''}"
        if "print titles" not in why and "assign names" not in why:
            raise
    buf = io.BytesIO()
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "xl/workbook.xml":
                data = re.sub(rb"<definedNames>.*?</definedNames>", b"", data, flags=re.S)
            zout.writestr(item, data)
    buf.seek(0)
    return openpyxl.load_workbook(buf, read_only=True, data_only=True)


def _sheet_rows(wb, name: str, source_id: str, header: list[str]) -> list[tuple]:
    if name not in wb.sheetnames:
        raise fetch.SchemaChanged(f"{source_id}: expected a sheet named {name!r}, found {wb.sheetnames}")
    it = wb[name].iter_rows(values_only=True)
    found = [str(h).strip() if h is not None else "" for h in next(it)]
    if found[: len(header)] != header:
        raise fetch.SchemaChanged(f"{source_id}: sheet {name!r} columns changed.\n  expected: {header}\n  found:    {found}")
    return [r for r in it if any(v is not None and str(v).strip() for v in r)]


# ---------------------------------------------------------------------------------------------------------------
# loading
# ---------------------------------------------------------------------------------------------------------------
def load_records() -> dict:
    return json.loads(RECORDS.read_text(encoding="utf-8"))


def load_enrolment(kind: str) -> dict:
    """The Ministry's enrolment file -> {"campus": {inst: {campus: {year: Count}}}, "status": {inst: {year: {origin: Count}}}}."""
    res = sources.COLLEGE_ENROL_RESOURCE if kind == "college" else sources.UNIV_ENROL_RESOURCE
    sheets = COLLEGE_SHEETS if kind == "college" else UNIV_SHEETS
    path = fetch.download(res["id"], res["url"], expect="xlsx")
    wb = _workbook(path)
    campus: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(Count)))
    status: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(Count)))
    for r in _sheet_rows(wb, "Campus", res["id"], sheets["Campus"]):
        inst, year = str(r[0]).strip(), year_label(r[1])
        name, v = (r[2], r[3]) if kind == "college" else (r[3], r[4])
        campus[inst][str(name).strip()][year].add(v, f"{res['id']} Campus {inst}/{name}/{year}")
    for r in _sheet_rows(wb, "Status", res["id"], sheets["Status"]):
        inst, year = str(r[0]).strip(), year_label(r[1])
        origin, v = (r[2], r[3]) if kind == "college" else (r[3], r[4])
        status[inst][year][str(origin).strip()].add(v, f"{res['id']} Status {inst}/{origin}/{year}")
    wb.close()
    years = sorted({y for i in status.values() for y in i})
    if not years:
        raise fetch.SchemaChanged(f"{res['id']}: no rows in the Status sheet")
    origins = {o for i in status.values() for y in i.values() for o in y}
    if not {"Domestic", "International"} <= origins:
        raise fetch.SchemaChanged(f"{res['id']}: expected Domestic and International students in the Status sheet, found {sorted(origins)}")
    return {"campus": campus, "status": status, "years": years, "latest": years[-1], "origins": sorted(origins)}


def parse_kpi_csv(text: str, source_id: str) -> dict:
    """One KPI table -> {"years": [{"year": "2022-23", "grads": "2021-22"}...], "rows": {college: [pct...]}}."""
    rows = list(csv.reader(io.StringIO(text.lstrip("﻿"))))
    head_i = next((i for i, r in enumerate(rows[:6]) if r and r[0].strip() == "College"), None)
    if head_i is None:
        raise fetch.SchemaChanged(f"{source_id}: expected a header row starting 'College' in the first rows, found {rows[:4]}")
    years = []
    for h in [c.strip() for c in rows[head_i][1:] if c.strip()]:
        m = KPI_HEADER_RE.match(h)
        if not m:
            raise fetch.SchemaChanged(f"{source_id}: expected columns like '2022 to 2023 KPI (2021 to 2022 Grads)', found {h!r}")
        years.append({"year": f"{m.group(1)}-{m.group(2)[2:]}", "grads": f"{m.group(3)}-{m.group(4)[2:]}"})
    out = {}
    for r in rows[head_i + 1:]:
        if not r or not r[0].strip():
            continue
        name = r[0].strip()
        vals = [_pct(c, f"{source_id} {name}", fraction=False) for c in (r[1: 1 + len(years)] + [""] * len(years))[: len(years)]]
        out[name] = vals
    if "Province" not in out:
        raise fetch.SchemaChanged(f"{source_id}: expected a 'Province' row (all Ontario colleges), found {sorted(out)[:30]}")
    return {"years": years, "rows": out}


def load_kpi() -> dict:
    out = {}
    for res in sources.COLLEGE_KPI_RESOURCES + [sources.COLLEGE_GRAD_RESOURCE]:
        path = fetch.download(res["id"], res["url"], expect="csv")
        out[res["measure"]] = {**parse_kpi_csv(path.read_text(encoding="utf-8-sig"), res["id"]), "source_id": res["id"]}
    return out


def parse_ougs(rows: list[tuple], source_id: str) -> dict:
    """The OUGS summary sheet -> {"six_months"|"two_years": {"years": [2010...], "rows": {inst: [(pct, why)...]}}}."""
    out = {}
    for key, title in OUGS_TITLES.items():
        start = next((i for i, r in enumerate(rows) if r and isinstance(r[0], str) and r[0].strip().startswith(title)), None)
        if start is None:
            raise fetch.SchemaChanged(f"{source_id}: expected a table titled {title!r}")
        head = [c for c in rows[start + 1] if c is not None]
        if not head or str(head[0]).strip() != "Institution" or not all(isinstance(y, int) for y in head[1:]):
            raise fetch.SchemaChanged(f"{source_id}: expected 'Institution' then graduating years under {title!r}, found {head}")
        years = head[1:]
        table = {}
        for r in rows[start + 2:]:
            if not r or r[0] is None or not str(r[0]).strip():
                break
            name = str(r[0]).strip()
            table[name] = [_pct(c, f"{source_id} {key} {name}", fraction=True) for c in list(r[1: 1 + len(years)])]
            if name == "Province":
                break
        if "Province" not in table:
            raise fetch.SchemaChanged(f"{source_id}: expected a 'Province' row under {title!r}")
        out[key] = {"years": years, "rows": table}
    return out


def load_ougs() -> dict:
    res = sources.OUGS_RESOURCE
    path = fetch.download(res["id"], res["url"], expect="xlsx")
    wb = _workbook(path)
    name = next((n for n in wb.sheetnames if n.startswith("Summary")), None)
    if not name:
        raise fetch.SchemaChanged(f"{res['id']}: expected a sheet named 'Summary (...)', found {wb.sheetnames}")
    rows = list(wb[name].iter_rows(values_only=True))
    wb.close()
    return {**parse_ougs(rows, res["id"]), "source_id": res["id"], "survey": res["year"]}


def parse_osap(rows: list[tuple], source_id: str) -> dict:
    """An OSAP institution sheet -> {NAME: {"rate": pct|None, "why": .., "recipients": n|None}}."""
    head_i = next((i for i, r in enumerate(rows[:5]) if r and str(r[0] or "").strip().startswith("Institution")), None)
    if head_i is None:
        raise fetch.SchemaChanged(f"{source_id}: expected a header row starting 'Institution', found {rows[:3]}")
    head = [str(c or "").strip() for c in rows[head_i]]
    if len(head) < 5 or "Default Rate" not in head[1] or "Recipients" not in head[4]:
        raise fetch.SchemaChanged(f"{source_id}: expected the default rate in column 2 and the number of recipients in column 5, found {head[:5]}")
    out = {}
    for r in rows[head_i + 1:]:
        name = str(r[0] or "").strip()
        if not name or name == "*" or name.startswith("Notes"):
            break
        rate, why = _pct(r[1], f"{source_id} {name}", fraction=True)
        n = r[4] if isinstance(r[4], (int, float)) and not isinstance(r[4], bool) else None
        out[name] = {"rate": rate, "why": why, "recipients": int(n) if n is not None else None}
    return out


def load_osap() -> dict:
    out = {"institutions": {}, "totals": {}}
    for res in sources.OSAP_RESOURCES:
        path = fetch.download(res["id"], res["url"], expect="xlsx")
        wb = _workbook(path)
        if res["sheet"] not in wb.sheetnames:
            raise fetch.SchemaChanged(f"{res['id']}: expected a sheet named {res['sheet']!r}, found {wb.sheetnames}")
        rows = list(wb[res["sheet"]].iter_rows(values_only=True))
        wb.close()
        for name, v in parse_osap(rows, res["id"]).items():
            v["source_id"] = res["id"]
            if name in OSAP_TOTALS:
                out["totals"][OSAP_TOTALS[name]] = v
            else:
                out["institutions"][name] = v
    missing = set(OSAP_TOTALS.values()) - set(out["totals"])
    if missing:
        raise fetch.SchemaChanged(f"OSAP default rates: expected the all-Ontario rows {sorted(OSAP_TOTALS)}, found none for {sorted(missing)}")
    return out


def load_bps() -> dict:
    """(organization, property) -> [(address, city, postal)] from the energy-use file."""
    res = sources.BPS_ENERGY_RESOURCE
    path = fetch.download(res["id"], res["url"], expect="xlsx")
    wb = _workbook(path)
    ws = wb.worksheets[0]
    it = ws.iter_rows(values_only=True)
    head = [str(h).strip() if h is not None else "" for h in next(it)]
    missing = [c for c in BPS_COLUMNS if c not in head]
    if missing:
        raise fetch.SchemaChanged(f"{res['id']}: columns changed.\n  expected: {BPS_COLUMNS}\n  missing:  {missing}\n  found:    {head[:20]}")
    ix = {c: head.index(c) for c in BPS_COLUMNS}
    out = defaultdict(list)
    for r in it:
        org, prop = str(r[ix["Organization"]] or "").strip(), str(r[ix["Property Name"]] or "").strip()
        if org and prop:
            out[(org, prop)].append(tuple(str(r[ix[c]] or "").strip() for c in ("Address", "City", "Postal Code")))
    wb.close()
    return out


# ---------------------------------------------------------------------------------------------------------------
# validation
# ---------------------------------------------------------------------------------------------------------------
def _date_ok(d, today: str) -> bool:
    return isinstance(d, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) is not None and d <= today


def _source_ok(src, today: str) -> str | None:
    if not isinstance(src, dict):
        return "a source (a page with the date read, or an energy-file row)"
    if "energy" in src:
        e = src["energy"]
        return None if isinstance(e, dict) and e.get("organization") and e.get("property") else "an energy-file row with organization and property"
    if not (isinstance(src.get("url"), str) and URL_RE.match(src["url"])):
        return "a page URL"
    if not _date_ok(src.get("read"), today):
        return "the date the page was read (YYYY-MM-DD, not in the future)"
    return None


def validate(records: dict, mcu: dict, kpi: dict, ougs: dict, osap: dict, bps: dict, today: str | None = None) -> list[str]:
    """Every list accounted for and every record well formed; an empty list means all is well."""
    today = today or date.today().isoformat()
    P: list[str] = []
    if not _date_ok(records.get("verified"), today):
        P.append(f"records: expected 'verified' as a date not in the future, found {records.get('verified')!r}")
    ignore = records.get("ignore") or {}
    for k, items in ignore.items():
        for x in items:
            if not (x.get("name") and x.get("why")):
                P.append(f"ignore.{k}: every entry needs a name and a reason, found {x}")
    ids = Counter(i.get("id") for i in records["institutions"])
    for d, n in ids.items():
        if n > 1:
            P.append(f"institution id {d!r}: expected once, found {n} times")
    by_type = defaultdict(list)
    for inst in records["institutions"]:
        iid = inst.get("id")
        where = f"institution {iid}"
        if not (isinstance(iid, str) and SLUG_RE.match(iid)):
            P.append(f"{where}: expected a lower-case slug id")
        t = inst.get("type")
        if t not in TYPES:
            P.append(f"{where}: expected type college or university, found {t!r}")
            continue
        by_type[t].append(inst)
        if not inst.get("name"):
            P.append(f"{where}: expected a name")
        names = inst.get("names") or {}
        if set(names) != NAME_KEYS[t]:
            P.append(f"{where}: expected names for {sorted(NAME_KEYS[t])}, found {sorted(names)}")
        if not names.get("mcu"):
            P.append(f"{where}: expected the Ministry enrolment file's name (names.mcu)")
        if not (isinstance(inst.get("website"), str) and URL_RE.match(inst["website"])):
            P.append(f"{where}: expected a website URL, found {inst.get('website')!r}")
        if inst.get("admissions_url") is not None and not URL_RE.match(str(inst["admissions_url"])):
            P.append(f"{where}: expected an admissions URL or null, found {inst.get('admissions_url')!r}")
        if inst.get("language") not in LANGUAGES:
            P.append(f"{where}: expected language English, French, bilingual or null, found {inst.get('language')!r}")
        if inst.get("language") and (why := _source_ok(inst.get("language_source"), today)):
            P.append(f"{where}: a language needs its source: expected {why}")
        camps = inst.get("campuses") or []
        if not any(c.get("kind") == "main" for c in camps):
            P.append(f"{where}: expected one campus of kind 'main', found none")
        labels = Counter(c.get("mcu") for c in camps)
        for lab, n in labels.items():
            if n > 1:
                P.append(f"{where}: campus {lab!r} listed {n} times")
        for c in camps:
            cw = f"{where} campus {c.get('mcu')!r}"
            if c.get("kind") not in KINDS:
                P.append(f"{cw}: expected kind in {sorted(KINDS)}, found {c.get('kind')!r}")
            if c.get("status") not in STATUSES:
                P.append(f"{cw}: expected status in {sorted(STATUSES)}, found {c.get('status')!r}")
            elif c["status"] != "open" and (why := _source_ok(c.get("status_source"), today)):
                P.append(f"{cw}: a closed or paused campus needs its source: expected {why}")
            if not c.get("name"):
                P.append(f"{cw}: expected a display name")
            if c.get("address"):
                if not c.get("city"):
                    P.append(f"{cw}: an address needs its city")
                if c.get("postal_code") is not None and not POSTAL_RE.match(c["postal_code"]):
                    P.append(f"{cw}: expected a postal code like 'A1A 1A1' or null, found {c['postal_code']!r}")
                if why := _source_ok(c.get("source"), today):
                    P.append(f"{cw}: an address needs its source: expected {why}")
                elif "energy" in c["source"]:
                    e = c["source"]["energy"]
                    rows = bps.get((e["organization"], e["property"]), [])
                    want = (norm(c["address"]), norm(c["city"]), norm(c.get("postal_code")).replace(" ", ""))
                    if not rows:
                        P.append(f"{cw}: expected the energy-file row {e['organization']!r} / {e['property']!r}, found none (renamed or removed)")
                    elif want not in {(norm(a), norm(ci), norm(p).replace(" ", "")) for a, ci, p in rows}:
                        P.append(f"{cw}: expected the energy-file row to give {c['address']}, {c['city']}, {c.get('postal_code')}, found {rows[:3]}")
            elif c.get("postal_code") or c.get("source"):
                P.append(f"{cw}: no address, so expected no postal code and no source")
    # the Ministry's enrolment files: every institution and campus with students in the latest year is in the records
    for t in TYPES:
        m = mcu[t]
        latest = m["latest"]
        current = {i for i, years in m["status"].items() if latest in years and any(c.seen() for c in years[latest].values())}
        known = {i["names"].get("mcu") for i in by_type[t]}
        ignored = {x["name"] for x in ignore.get("mcu", [])}
        for i in sorted(current - known - ignored):
            P.append(f"{t} enrolment {latest}: expected every institution in the records, found {i!r} with none (add it, or list it in ignore.mcu with a reason)")
        for inst in by_type[t]:
            nm = inst["names"].get("mcu")
            if nm not in current:
                P.append(f"institution {inst['id']}: expected {nm!r} with students in the {t} enrolment file for {latest}, found none")
                continue
            camp_rows = m["campus"].get(nm, {})
            live = {c for c, years in camp_rows.items() if latest in years and years[latest].seen()}
            mine = {c.get("mcu") for c in inst.get("campuses") or []}
            for c in sorted(live - mine):
                P.append(f"institution {inst['id']}: the {latest} enrolment file has campus {c!r}, the records don't (add it)")
            for c in sorted(mine - set(camp_rows)):
                P.append(f"institution {inst['id']}: campus {c!r} is not in the enrolment file (renamed? the file has {sorted(live)[:12]})")
    # figures files: every row names an institution in the records, and every name in the records is in its file
    for measure, table in kpi.items():
        names = {i["names"]["kpi"]: i["id"] for i in by_type["college"] if i["names"].get("kpi")}
        for row in table["rows"]:
            if row != "Province" and row not in names:
                P.append(f"{table['source_id']}: row {row!r} matches no college's names.kpi")
        for nm, iid in names.items():
            if nm not in table["rows"]:
                P.append(f"{table['source_id']}: expected a row for {iid} ({nm!r}), found none")
    for key, table in ((k, v) for k, v in ougs.items() if k in OUGS_TITLES):
        names = {i["names"]["ougs"]: i["id"] for i in by_type["university"] if i["names"].get("ougs")}
        for row in table["rows"]:
            if row != "Province" and row not in names:
                P.append(f"{ougs['source_id']} ({key}): row {row!r} matches no university's names.ougs")
        for nm, iid in names.items():
            if nm not in table["rows"]:
                P.append(f"{ougs['source_id']} ({key}): expected a row for {iid} ({nm!r}), found none")
    osap_names = {i["names"]["osap"]: i["id"] for t in TYPES for i in by_type[t] if i["names"].get("osap")}
    ignored = {x["name"] for x in ignore.get("osap", [])}
    for row in osap["institutions"]:
        if row not in osap_names and row not in ignored:
            P.append(f"OSAP default rates: row {row!r} matches no institution's names.osap (add it, or list it in ignore.osap with a reason)")
    for nm, iid in osap_names.items():
        if nm not in osap["institutions"]:
            P.append(f"OSAP default rates: expected a row for {iid} ({nm!r}), found none")
    return P


# ---------------------------------------------------------------------------------------------------------------
# building
# ---------------------------------------------------------------------------------------------------------------
def _series(table: dict, name: str) -> list[dict]:
    rows, prov = table["rows"].get(name) or [], table["rows"]["Province"]
    out = []
    for i, y in enumerate(table["years"]):
        v, why = rows[i] if i < len(rows) else (None, "missing")
        out.append({**y, "value": v, "why": why, "ontario": prov[i][0]})
    return out


def _kpi_view(kpi: dict, name: str | None) -> dict | None:
    if not name:
        return None
    out = {}
    for measure, table in kpi.items():
        s = _series(table, name)
        last = s[-1]
        out[measure] = {"year": last["year"], "grads": last["grads"], "value": last["value"], "why": last["why"],
                        "ontario": last["ontario"], "series": s, "source_id": table["source_id"]}
    return out


def _ougs_view(ougs: dict, name: str | None) -> dict | None:
    if not name:
        return None
    out = {}
    for key in OUGS_TITLES:
        t = ougs[key]
        rows, prov = t["rows"][name], t["rows"]["Province"]
        series = [{"year": y, "value": rows[i][0], "why": rows[i][1], "ontario": prov[i][0]} for i, y in enumerate(t["years"])]
        out[key] = {"year": t["years"][-1], "value": series[-1]["value"], "why": series[-1]["why"], "ontario": series[-1]["ontario"], "series": series}
    out["source_id"] = ougs["source_id"]
    out["survey"] = ougs["survey"]
    return out


def _osap_view(osap: dict, name: str | None, t: str) -> dict | None:
    if not name:
        return None
    v, tot = osap["institutions"][name], osap["totals"][t]
    return {"year": sources.OSAP_RESOURCES[0]["year"], "rate": v["rate"], "why": v["why"], "recipients": v["recipients"],
            "ontario": tot["rate"], "source_id": v["source_id"]}


def _trend(status: dict, inst: str, origins: list[str]) -> list[dict]:
    out = []
    for year in sorted(status.get(inst, {})):
        parts = status[inst][year]
        total = Count()
        for o in origins:
            c = parts.get(o)
            if c:
                total.n += c.n
                total.suppressed += c.suppressed
        dom, intl = parts.get("Domestic", Count()).out(), parts.get("International", Count()).out()
        out.append({"year": year, "total": total.out(), "domestic": dom, "international": intl})
    return out


# ---------------- placing campuses ----------------
# The schools' geocoder (build.geocode) keeps only the geolocator's first answer, so "100 College Drive, North Bay"
# became "100 College Street, North Dundas". Campuses get their own: the address written the way the geolocator reads
# it, every answer looked at, and an answer kept only when it is the street address itself, in the same city, inside
# the campus's postal area or within BESIDE_M of it (a big campus's postal code can belong to the area next door:
# Laurentian's P3E code, its buildings in P0M). Answers are cached per query; an error answer is never cached.
GEOCODER = "https://www.geolocator.api.geo.ca/geolocation/en/locate"
CAMPUS_CACHE = config.CACHE / "geocode-campuses.json"
BESIDE_M = 1500
# places the geolocator knows only by today's municipality (it answers "City Of Hamilton", not Stoney Creek)
MUNICIPALITY = {"Stoney Creek": "Hamilton", "Mount Hope": "Hamilton", "Ancaster": "Hamilton", "Dundas": "Hamilton", "North York": "Toronto",
                "Scarborough": "Toronto", "Etobicoke": "Toronto", "Haileybury": "Temiskaming Shores", "Sturgeon Falls": "West Nipissing",
                "Ridgetown": "Chatham-Kent", "Simcoe": "Norfolk", "Orleans": "Ottawa", "Kanata": "Ottawa", "Nepean": "Ottawa",
                "King City": "King", "Lindsay": "Kawartha Lakes"}
ABBREV = [(r"\bBlvd\b\.?", "Boulevard"), (r"\bAve\b\.?", "Avenue"), (r"\bRd\b\.?", "Road"), (r"\bDr\b\.?", "Drive"), (r"\bCres\b\.?", "Crescent"),
          (r"\bSt\b\.?(?=\s*(?:[NSEW]\b\.?|North|South|East|West)?\s*$)", "Street"), (r"\bW\b\.?$", "West"), (r"\bE\b\.?$", "East"),
          (r"\bS\b\.?$", "South"), (r"\bN\b\.?$", "North"), (r"\bLakeshore\b", "Lake Shore")]
FRENCH_TYPES = {"boulevard": "Boulevard", "rue": "Street", "avenue": "Avenue", "chemin": "Road", "promenade": "Drive"}


def query_forms(address: str, city: str) -> list[tuple[str, str]]:
    """(address, city) pairs to ask the geolocator, in order: no unit, suite or note in brackets, "1" for "One",
    a French street type moved after the name, then abbreviations spelled out, then today's municipality."""
    a = re.sub(r"\([^)]*\)", " ", address)
    a = re.sub(r"(?:,\s*|\s+)(?:#|unit\b|suite\b)\s*[\w-]+", " ", a, flags=re.I)
    a = re.sub(r"^\s*\w+-(?=\d)", "", a)  # 280-33 City Centre Dr. = unit 280 at 33
    a = re.sub(r"^\s*one\b", "1", a, flags=re.I)
    a = re.sub(r"^(\d+\w?),\s*", r"\1 ", a)
    if m := re.match(r"^(\d+\w?)\s+(boulevard|rue|avenue|chemin|promenade)\s+(.+)$", a.strip(), flags=re.I):
        a = f"{m[1]} {m[3]} {FRENCH_TYPES[m[2].lower()]}"
    a = re.sub(r"\s+", " ", a).strip(" ,")
    full = a
    for pat, rep in ABBREV:
        full = re.sub(pat, rep, full)
    forms = []
    for c in [city, MUNICIPALITY.get(city)]:
        for x in [a, full]:
            if c and (x, c) not in forms:
                forms.append((x, c))
    return forms


def _ask(query: str, cache: dict) -> list[dict]:
    if query in cache:
        return cache[query]
    time.sleep(1.1)  # the service's fair use: one request a second
    try:
        js = fetch.get_json(GEOCODER, params={"q": query})
    except SourceUnavailable:
        return []
    if not isinstance(js, list):
        return []  # {"message": "Internal server error"}: ask again next build
    cache[query] = [{"title": r.get("title", ""), "qualifier": r.get("qualifier", ""), "lon": round(r["geometry"]["coordinates"][0], 6),
                     "lat": round(r["geometry"]["coordinates"][1], 6)} for r in js if "Ontario" in r.get("title", "")]
    return cache[query]


def _simple(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"[’']", "", (text or "").lower()).replace("é", "e").replace("è", "e")).strip()


STREET_TYPES = {"street": "street", "road": "road", "avenue": "avenue", "boulevard": "boulevard", "drive": "drive", "crescent": "crescent",
                "way": "way", "court": "court", "place": "place", "lane": "lane", "parkway": "parkway", "circle": "circle", "terrace": "terrace",
                "trail": "trail", "highway": "highway", "rue": "street", "chemin": "road", "promenade": "drive"}
DIRECTIONS = {"east", "west", "north", "south"}


def _street(text: str) -> tuple[str, frozenset, str | None, str | None]:
    """House number, street-name words, street type and direction of "395 Theriault Boulevard" or a geolocator title
    ("395 Lonergan Boulevard, City Of Timmins, Ontario"). "9e Rue" reads as 9 Street."""
    words = _simple(text.split(",")[0]).split()
    num = words[0] if words and words[0][0].isdigit() else ""
    rest = [re.sub(r"^(\d+)(?:e|st|nd|rd|th)$", r"\1", w) for w in words[1 if num else 0:]]
    kind = next((STREET_TYPES[w] for w in rest if w in STREET_TYPES), None)
    way = next((w for w in rest if w in DIRECTIONS), None)
    return num, frozenset(w for w in rest if w not in STREET_TYPES and w not in DIRECTIONS), kind, way


def same_street(asked: str, answer: str) -> bool:
    """The geolocator answers the nearest thing it knows: "395 Theriault Boulevard" came back as "395 Lonergan
    Boulevard", "140 Government Road East" as "...West", "100 College Drive" as "100 College Street". Keep an answer
    only when the number and street name agree, and the type and direction too where the address gives them."""
    full = asked
    for pat, rep in ABBREV:
        full = re.sub(pat, rep, full)
    a, b = _street(full), _street(answer)
    return (a[0] == b[0] and bool(a[1]) and a[1] <= b[1] and (a[2] is None or a[2] == b[2])
            and (a[3] is None or a[3] == b[3]))


def place_campus(address: str, city: str, fsa: str, fsa_proj, cache: dict) -> tuple[dict | None, str]:
    """The geolocator's answer for a campus, or None and why. fsa_proj: FSA code -> outline in config.PROJECTED_CRS."""
    from pyproj import Transformer
    from shapely.geometry import Point
    to_proj = Transformer.from_crs(config.GEO_CRS, config.PROJECTED_CRS, always_xy=True)
    outline = fsa_proj.get(fsa)
    why = "the geocoder found no street-level match"
    towns = {_simple(x) for x in (city, MUNICIPALITY.get(city)) if x}
    for addr, c in query_forms(address, city):
        for h in _ask(f"{addr}, {c}, Ontario", cache):
            if not re.search(r"POSITION|ADDRESS", h["qualifier"]):
                continue
            if not any(f" {t} " in f" {_simple(h['title'])} " for t in towns) or not same_street(addr, h["title"]):
                continue
            d = outline.distance(Point(*to_proj.transform(h["lon"], h["lat"]))) if outline is not None else None
            if d is None:
                why = "its postal area has no outline to check against"
                continue
            if d <= BESIDE_M:
                return {**h, "query": f"{addr}, {c}", "beside_m": round(d) if d else 0}, ""
            why = f"the geocoder's street-level answer ({h['title']}) is {d / 1000:.1f} km from postal area {fsa}"
    return None, why


def build(fsa_gdf, log=print) -> dict:
    """Load and check every file, then return the institutions (with campuses placed where the address is
    confirmed and the geocoder lands inside the campus's own postal area) and a report."""
    records = load_records()
    mcu = {"college": load_enrolment("college"), "university": load_enrolment("university")}
    kpi, ougs, osap, bps = load_kpi(), load_ougs(), load_osap(), load_bps()
    problems = validate(records, mcu, kpi, ougs, osap, bps)
    if problems:
        raise RecordsInvalid("College and university records don't match the Ministry's files:\n  " + "\n  ".join(problems[:40])
                             + (f"\n  ... and {len(problems) - 40} more" if len(problems) > 40 else ""))
    fsa_codes = set(fsa_gdf["fsa"])
    fsa_proj = dict(zip(fsa_gdf["fsa"], fsa_gdf.to_crs(config.PROJECTED_CRS).geometry))
    cache = json.loads(CAMPUS_CACHE.read_text(encoding="utf-8")) if CAMPUS_CACHE.exists() else {}
    out, unplaced, beside = [], [], []
    for inst in records["institutions"]:
        t = inst["type"]
        m = mcu[t]
        nm = inst["names"]["mcu"]
        res = sources.COLLEGE_ENROL_RESOURCE if t == "college" else sources.UNIV_ENROL_RESOURCE
        campuses = []
        for c in inst["campuses"]:
            hc = m["campus"][nm].get(c["mcu"], {}).get(m["latest"])
            pc = c.get("postal_code")
            fsa = fsa_of(pc) if fsa_of(pc) in fsa_codes else None
            camp = {k: c.get(k) for k in ("mcu", "name", "kind", "partner_name", "affiliated", "status", "status_source", "address", "city", "postal_code", "source")}
            camp.update({"fsa": fsa, "headcount": hc.out() if hc else {"n": 0, "note": None}, "lat": None, "lon": None, "pin": False})
            if c.get("address") and c["kind"] in PIN_KINDS and c["status"] == "open":
                if not fsa:
                    unplaced.append({"id": inst["id"], "campus": c["name"], "why": "no postal code, so the point can't be checked against its postal area"})
                else:
                    hit, why = place_campus(c["address"], c["city"], fsa, fsa_proj, cache)
                    if hit:
                        camp.update({"lat": hit["lat"], "lon": hit["lon"], "pin": True})
                        if hit["beside_m"]:
                            beside.append({"id": inst["id"], "campus": c["name"], "fsa": fsa, "m": hit["beside_m"], "match": hit["title"]})
                    else:
                        unplaced.append({"id": inst["id"], "campus": c["name"], "why": why})
            campuses.append(camp)
        trend = _trend(m["status"], nm, m["origins"])
        out.append({
            "id": inst["id"], "type": t, "name": inst["name"], "legal_name": inst.get("legal_name"), "name_fr": inst.get("name_fr"),
            "mcu_name": nm, "language": inst.get("language"), "language_source": inst.get("language_source"),
            "website": inst["website"], "admissions_url": inst.get("admissions_url"),
            "latest": trend[-1] if trend else None, "trend": trend, "enrolment_source": res["id"],
            "campuses": campuses,
            "kpi": _kpi_view(kpi, inst["names"].get("kpi")) if t == "college" else None,
            "ougs": _ougs_view(ougs, inst["names"].get("ougs")) if t == "university" else None,
            "osap": _osap_view(osap, inst["names"].get("osap"), t),
        })
    CAMPUS_CACHE.parent.mkdir(parents=True, exist_ok=True)
    CAMPUS_CACHE.write_text(json.dumps(cache, indent=1, sort_keys=True, ensure_ascii=False), encoding="utf-8")
    camps = [c for i in out for c in i["campuses"]]
    report = {
        "institutions": len(out), "colleges": sum(1 for i in out if i["type"] == "college"), "universities": sum(1 for i in out if i["type"] == "university"),
        "campuses": len(camps), "pins": sum(1 for c in camps if c["pin"]),
        "from_energy_file": sum(1 for c in camps if (c.get("source") or {}).get("energy")),
        "no_address": sorted(({"id": i["id"], "campus": c["name"], "kind": c["kind"]} for i in out for c in i["campuses"]
                              if not c["address"] and c["kind"] in PIN_KINDS and c["status"] == "open"), key=lambda x: (x["id"], x["campus"])),
        "unplaced": unplaced, "beside": beside, "beside_limit_m": BESIDE_M, "not_open": sorted(({"id": i["id"], "campus": c["name"], "status": c["status"]} for i in out for c in i["campuses"] if c["status"] != "open"), key=lambda x: x["id"]),
        "ignored": records.get("ignore") or {}, "latest_year": mcu["college"]["latest"], "records_verified": records.get("verified"),
        "by_kind": dict(Counter(c["kind"] for c in camps)),
    }
    log(f"  colleges and universities: {len(out)} institutions, {len(camps)} campuses, {report['pins']} placed on the map, {len(unplaced)} not placed")
    return {"institutions": out, "report": report}


def town_points(fsa_gdf) -> dict[str, tuple[float, float]]:
    """A point inside each town postal area, to stand in for a campus with no pin. Rural postal areas (second
    character 0) are left out: they can be 100 km across, too large to stand in for a campus."""
    return {f: (round(g.representative_point().y, 6), round(g.representative_point().x, 6))
            for f, g in zip(fsa_gdf["fsa"], fsa_gdf.geometry) if f and f[1] != "0"}


def nearest(schools: list[dict], institutions: list[dict], stand_in: dict[str, tuple[float, float]] | None = None) -> dict[str, dict]:
    """For each secondary school: the nearest open college campus and the nearest open university campus (main
    campuses and campuses, not partner sites or affiliated colleges), straight-line km to one decimal.

    A campus with a pin is measured to its pin. A campus with no pin yet is measured to a point inside its town
    postal area (``stand_in``), and the answer carries that postal area as a fourth item so the page can say
    "about": without it, a St. Catharines high school was told its nearest university was in Hamilton, because
    Brock's own address can't be placed."""
    stand_in = stand_in or {}
    cands = {"college": [], "university": []}
    for inst in institutions:
        for ci, c in enumerate(inst["campuses"]):
            if c["kind"] not in NEAR_KINDS or c["affiliated"] or c["status"] != "open":
                continue
            if c["pin"]:
                cands[inst["type"]].append((inst["id"], ci, math.radians(c["lat"]), math.radians(c["lon"]), None))
            elif c.get("fsa") in stand_in:
                lat, lon = stand_in[c["fsa"]]
                cands[inst["type"]].append((inst["id"], ci, math.radians(lat), math.radians(lon), c["fsa"]))
    out = {}
    for s in schools:
        if s.get("level") not in ("secondary", "both") or s.get("lat") is None:
            continue
        la, lo = math.radians(s["lat"]), math.radians(s["lon"])
        rec = {}
        for t, key in (("college", "c"), ("university", "u")):
            best = None
            for iid, ci, cla, clo, fsa in cands[t]:
                h = math.sin((cla - la) / 2) ** 2 + math.cos(la) * math.cos(cla) * math.sin((clo - lo) / 2) ** 2
                d = 2 * 6371.0 * math.asin(math.sqrt(h))
                if best is None or d < best[2]:
                    best = (iid, ci, d, fsa)
            if best:
                rec[key] = [best[0], best[1], round(best[2], 1)] + ([best[3]] if best[3] else [])
        if rec:
            out[s["bsid"]] = rec
    return out


def finish(institutions: list[dict], src_table: dict) -> None:
    """Each institution's sources table (only the files its page uses)."""
    for inst in institutions:
        used = {inst["enrolment_source"], sources.PS_PAGES_RESOURCE["id"]}
        if any((c.get("source") or {}).get("energy") for c in inst["campuses"]):
            used.add(sources.BPS_ENERGY_RESOURCE["id"])
        for m in (inst["kpi"] or {}).values():
            used.add(m["source_id"])
        if inst["ougs"]:
            used.add(inst["ougs"]["source_id"])
        if inst["osap"]:
            used.add(inst["osap"]["source_id"])
        if any(c["pin"] for c in inst["campuses"]):
            used.add(sources.FSA_RESOURCE["id"])
        inst["sources"] = [src_table[i] for i in sorted(used) if i in src_table]


def write(out_dir, geo_dir, institutions: list[dict], near: dict, report: dict) -> None:
    """post-secondary.json (pages), the campus map layer, and a CSV download."""
    data = {"latest_year": report["latest_year"], "verified": report["records_verified"], "institutions": institutions, "near": near,
            "osap_ontario": {t: next((i["osap"]["ontario"] for i in institutions if i["type"] == t and i["osap"]), None) for t in TYPES}}
    (out_dir / "post-secondary.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    from shapely.geometry import Point
    feats = []
    for inst in institutions:
        for ci, c in enumerate(inst["campuses"]):
            if c["pin"]:
                feats.append(geo.feature(Point(c["lon"], c["lat"]), {"i": inst["id"], "t": inst["type"][0], "n": inst["name"], "c": c["name"],
                                                                     "k": c["kind"], "a": 1 if c["affiliated"] else 0}))
    geo.write_geojson(geo_dir / "post-secondary.geojson", feats)
    (out_dir / "downloads").mkdir(parents=True, exist_ok=True)
    with open(out_dir / "downloads" / "colleges-universities.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["institution", "type", "campus_ministry_name", "campus", "kind", "affiliated", "status", "address", "city", "postal_code",
                    "lat", "lon", f"headcount_{report['latest_year']}", "headcount_note", "address_source"])
        for inst in institutions:
            for c in inst["campuses"]:
                src = c.get("source") or {}
                where = (f"energy file: {src['energy']['organization']} / {src['energy']['property']}" if src.get("energy")
                         else (f"{src['url']} (read {src['read']})" if src.get("url") else ""))
                w.writerow([inst["name"], inst["type"], c["mcu"], c["name"], c["kind"], "yes" if c["affiliated"] else "", c["status"],
                            c["address"] or "", c["city"] or "", c["postal_code"] or "", c["lat"] if c["pin"] else "", c["lon"] if c["pin"] else "",
                            "" if c["headcount"]["n"] is None else c["headcount"]["n"], c["headcount"]["note"] or "", where])
