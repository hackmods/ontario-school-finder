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
import zipfile
from collections import Counter, defaultdict
from datetime import date
from urllib.parse import urlsplit

import openpyxl

from . import config, fetch, geo, geocoding, sources
from .geocoding import query_forms, same_street
from .ps_discovery import PIN_KINDS, discoverable, mapped

RECORDS = config.ROOT / "site" / "post-secondary" / "institutions.json"
TYPES = ("college", "university")
KINDS = {"main", "campus", "partner", "at-other-institution", "online", "unclear", "outside-ontario"}
NEAR_KINDS = {"main", "campus"}  # what "nearest campus" measures to (not partners, not affiliated colleges)
STATUSES = {"open", "ended", "paused", "closing", "announced"}
LANGUAGES = {None, "English", "French", "bilingual"}
NAME_KEYS = {"college": {"mcu", "kpi", "osap", "psis", "pfos"}, "university": {"mcu", "ougs", "osap", "psis", "ucass"}}
NULLABLE_NAMES = {"psis", "ucass"}  # Statistics Canada tables: null where the institution is not in the table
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
# Two of the survey's Ontario-wide questions: (sheet, question, every answer in order, the answers the page adds up)
OUGS_QUESTIONS = {
    "further_study": ("Additional Schooling", "Were you attending school?",
                      ["Yes - Going to school full-time", "Yes - Going to school part-time", "Not in school"], 2),
    "related": ("Paid Employment", "How closely was your work related to the subject matter of the program of study?",
                ["Closely related", "Somewhat related", "Not related at all", "Do not know"], 2),
}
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
        """{"n": total or None, "note": None | "at_least" (some parts suppressed) | "suppressed" (one hidden count, so fewer
        than 10) | "unpublished" (several hidden counts, which can add up to 10 or more)}"""
        if self.suppressed and not self.n:
            return {"n": None, "note": "suppressed" if self.suppressed == 1 else "unpublished"}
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


def parse_ougs_answers(sheets: dict[str, list[tuple]], title: str, source_id: str, survey: str) -> dict:
    """Two provincial answers, two years after graduating -> {"graduates": "2020-21", "further_study"|"related": {n, of, pct}}.
    The file gives no figure by university for either. Shares come from the counts: the file's own are whole percents."""
    m = re.fullmatch(r"(\d{4}-\d{2}) Ontario University Graduate Survey: Results for (\d{4}-\d{4}) Graduates", str(title).strip())
    if not m or not survey.startswith(m[1]):
        raise fetch.SchemaChanged(f"{source_id}: expected the {survey} results and their graduating year, found {title!r}")
    out = {"graduates": year_label(m[2])}
    for key, (sheet, question, answers, take) in OUGS_QUESTIONS.items():
        where, rows = f"{source_id} {sheet}/{question}", sheets[sheet]
        start = next((i for i, r in enumerate(rows) if len(r) > 5 and str(r[1]).strip() == question), None)
        if start is None or len(rows) < start + 3 + len(answers):
            raise fetch.SchemaChanged(f"{where}: expected this question and its answers")
        if (rows[start][2], rows[start][4]) != ("6 Months", "2 Years") or list(rows[start + 1][2:6]) != ["n", "%", "n", "%"]:
            raise fetch.SchemaChanged(f"{where}: expected counts at 6 months and 2 years, found {rows[start]} and {rows[start + 1]}")
        table = rows[start + 2: start + 3 + len(answers)]
        if [str(r[1]).strip() for r in table] != [*answers, "Total responses"]:
            raise fetch.SchemaChanged(f"{where}: unexpected answers {[r[1] for r in table]}")
        counts = [_whole(r[4]) for r in table]
        if None in counts or not counts[-1] or sum(counts[:-1]) != counts[-1]:
            raise fetch.SchemaChanged(f"{where}: the answers at 2 years don't add up to the total: {counts}")
        n, of = sum(counts[:take]), counts[-1]
        out[key] = {"n": n, "of": of, "pct": round(100 * n / of, 1)}
    return out


def load_ougs() -> dict:
    res = sources.OUGS_RESOURCE
    path = fetch.download(res["id"], res["url"], expect="xlsx")
    wb = _workbook(path)
    name = next((n for n in wb.sheetnames if n.startswith("Summary")), None)
    if not name:
        raise fetch.SchemaChanged(f"{res['id']}: expected a sheet named 'Summary (...)', found {wb.sheetnames}")
    rows = list(wb[name].iter_rows(values_only=True))
    rate = next((n for n in wb.sheetnames if n.endswith("Graduate Employment Rate")), None)
    wanted = {q[0] for q in OUGS_QUESTIONS.values()}
    if not rate or not wanted <= set(wb.sheetnames):
        raise fetch.SchemaChanged(f"{res['id']}: expected sheets {sorted(wanted)} and '... Graduate Employment Rate', found {wb.sheetnames}")
    title = next(wb[rate].iter_rows(values_only=True))[0]
    answers = parse_ougs_answers({n: list(wb[n].iter_rows(values_only=True)) for n in wanted}, title, res["id"], res["year"])
    wb.close()
    meta = {"source_id": res["id"], "survey": res["year"]}
    return {**parse_ougs(rows, res["id"]), **meta, "ontario": {**answers, **meta}}


def _whole(v) -> int | None:
    return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _osap_rates(r: tuple, at: int, where: str) -> dict:
    """Default rate, RAP usage rate, combined rate and the number of borrowers, starting at column ``at``."""
    rate, why = _pct(r[at], where, fraction=True)
    rap, rap_why = _pct(r[at + 1], where, fraction=True)
    combined, _ = _pct(r[at + 2], where, fraction=True)
    return {"rate": rate, "why": why, "rap": rap, "rap_why": rap_why, "combined": combined, "recipients": _whole(r[at + 3])}


def _osap_head(rows: list[tuple], source_id: str, first: str, at: int) -> int:
    head_i = next((i for i, r in enumerate(rows[:5]) if r and str(r[0] or "").strip().casefold().startswith(first)), None)
    if head_i is None:
        raise fetch.SchemaChanged(f"{source_id}: expected a header row starting {first!r}, found {rows[:3]}")
    head = [str(c or "").strip() for c in rows[head_i]]
    if (len(head) < at + 4 or "Default Rate" not in head[at] or "RAP Usage Rate" not in head[at + 1]
            or "RAP Usage/" not in head[at + 2] or "Recipients" not in head[at + 3]):
        raise fetch.SchemaChanged(f"{source_id}: expected the default rate, RAP usage rate, combined rate and number of recipients "
                                  f"from column {at + 1}, found {head[at:at + 4]}")
    return head_i


def parse_osap(rows: list[tuple], source_id: str) -> dict:
    """An OSAP institution sheet -> {NAME: {"rate", "why", "rap", "rap_why", "combined", "recipients"}}.

    The default rate is the share of borrowers in default; the RAP usage rate the share who used the Repayment
    Assistance Plan (reduced or no payments); the combined rate the share who did either (a few did both)."""
    head_i = _osap_head(rows, source_id, "institution", 1)
    out = {}
    for r in rows[head_i + 1:]:
        name = str(r[0] or "").strip()
        if not name or name == "*" or name.startswith("Notes"):
            break
        out[name] = _osap_rates(r, 1, f"{source_id} {name}")
    return out


# The 2023 by-program sheets hold some names as UTF-8 bytes read as code page 850, with three of the box-drawing
# characters that produces stored as C1 control characters ("Pr\x86\xaesciences", "Broadcasting \xd4\xc7\xf4 Radio").
_CP850_BOX = {0x86: "\u251c", 0x88: "\u2524", 0x94: "\u2557"}
_MANGLED = re.compile("[\x80-\x9f]|\xd4\xc7")


def _unmangle(name: str, where: str) -> str:
    """Undo the sheets' UTF-8-as-cp850 damage; a name that doesn't come back clean stops the build."""
    if not _MANGLED.search(name):
        return name
    try:
        fixed = name.translate(_CP850_BOX).encode("cp850").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        fixed = None
    if fixed is None or re.search("[\x80-\x9f\u2500-\u257f]", fixed):
        raise fetch.SchemaChanged(f"{where}: can't repair the characters in program name {name!r}")
    return fixed


def parse_osap_programs(rows: list[tuple], source_id: str) -> dict:
    """An OSAP by-program sheet -> {INSTITUTION: [{"program", "rate", ..., "recipients"}]}. The institution's name is
    on its first program row only ('*' below it), and its "<NAME> Total" row closes it."""
    head_i = _osap_head(rows, source_id, "institution name", 2)
    out: dict[str, list] = {}
    current = None
    for r in rows[head_i + 1:]:
        first, prog = str(r[0] or "").strip(), str(r[1] or "").strip()
        if first.startswith("Notes") or first.upper() in OSAP_TOTALS:  # "ONTARIO COLLEGES Total"
            break
        if first.endswith(" Total"):
            if current is None or not first[: -len(" Total")].strip().startswith(current):  # "SENECA COLLEGE - all campuses Total"
                raise fetch.SchemaChanged(f"{source_id}: expected {current!r} Total, found {first!r}")
            current = None
            continue
        if not prog or prog == "*":
            continue
        if first and first != "*":
            current = first
            out[current] = []
        if current is None:
            raise fetch.SchemaChanged(f"{source_id}: program row {prog!r} comes before any institution")
        out[current].append({"program": _unmangle(prog, source_id), **_osap_rates(r, 2, f"{source_id} {current} {prog}")})
    if not out:
        raise fetch.SchemaChanged(f"{source_id}: no institutions found")
    return out


def _sheet(res: dict) -> list[tuple]:
    path = fetch.download(res["id"], res["url"], expect="xlsx")
    wb = _workbook(path)
    if res["sheet"] not in wb.sheetnames:
        raise fetch.SchemaChanged(f"{res['id']}: expected a sheet named {res['sheet']!r}, found {wb.sheetnames}")
    rows = list(wb[res["sheet"]].iter_rows(values_only=True))
    wb.close()
    return rows


def load_osap() -> dict:
    """{"latest": "2023", "years": {year: {"institutions": {NAME: ...}, "totals": {type: ...}}}, "programs": {NAME: [...]}}."""
    out = {"years": {}, "programs": {}, "program_source": {}}
    for res in sources.OSAP_RESOURCES:
        y = out["years"].setdefault(res["year"], {"institutions": {}, "totals": {}})
        for name, v in parse_osap(_sheet(res), res["id"]).items():
            v["source_id"] = res["id"]
            if name in OSAP_TOTALS:
                if OSAP_TOTALS[name] != res["type"]:
                    raise fetch.SchemaChanged(f"{res['id']}: expected the {res['type']} total, found {name!r}")
                y["totals"][res["type"]] = v
            else:
                y["institutions"][name] = v
    for year, y in out["years"].items():
        missing = set(OSAP_TOTALS.values()) - set(y["totals"])
        if missing:
            raise fetch.SchemaChanged(f"OSAP default rates {year}: expected the all-Ontario rows {sorted(OSAP_TOTALS)}, found none for {sorted(missing)}")
    out["latest"] = max(out["years"])
    for res in sources.OSAP_PROGRAM_RESOURCES:
        if res["year"] != out["latest"]:
            raise fetch.SchemaChanged(f"{res['id']}: expected the by-program file for {out['latest']}, found {res['year']}")
        for name, progs in parse_osap_programs(_sheet(res), res["id"]).items():
            out["programs"][name] = progs
            out["program_source"][name] = res["id"]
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
    if any(k in src for k in ("read_by", "checked_by", "checked_on")):
        readers = [src.get(k) for k in ("read_by", "checked_by")]
        if not all(isinstance(r, str) and r.strip() for r in readers) or readers[0].strip().casefold() == readers[1].strip().casefold():
            return "two distinct source readers"
        if not _date_ok(src.get("checked_on"), today) or src["checked_on"] < src["read"]:
            return "a second check on or after the first reading"
    return None


def _university_link_problems(inst: dict, today: str) -> list[str]:
    problems = []
    for key in ("academic_resource", "admissions_source"):
        src = inst.get(key)
        if src is None:
            continue
        where = f"{inst['id']}.{key}"
        if ((key == "academic_resource" and inst["type"] != "university") or _source_ok(src, today)
                or "energy" in src or not src.get("checked_by")):
            problems.append(f"{where}: expected a dated institution link confirmed by two readers")
            continue
        host = urlsplit(inst["website"]).hostname or ""
        url = urlsplit(src["url"])
        domain = host.removeprefix("www.")
        if url.scheme != "https" or not domain or not ("." + (url.hostname or "")).endswith("." + domain):
            problems.append(f"{where}: expected an HTTPS link on the institution domain")
        if key == "academic_resource" and src.get("kind") not in {"calendar", "programs", "archive", "courses", "resources"}:
            problems.append(f"{where}: unknown academic resource type")
        if key == "admissions_source" and src["url"] != inst.get("admissions_url"):
            problems.append(f"{where}: admission link differs from the reviewed URL")
    return problems


def _kpi_page_problems(inst: dict, today: str) -> list[str]:
    """A university's own graduation-rate page (G1), read by hand: {url, read, cohort, rate, read_by, checked_by}. Optional; checked_by
    stays null until a second reader has re-read the page, and the page shows the rate only then."""
    kp = inst.get("kpi_page")
    where = f"institution {inst.get('id')}: kpi_page"
    if kp is None:
        return []
    if inst.get("type") != "university":
        return [f"{where} is only for universities"]
    if not isinstance(kp, dict):
        return [f"{where}: expected {{url, read, cohort, rate, read_by, checked_by}}, found {kp!r}"]
    P = []
    extra = set(kp) - {"url", "read", "cohort", "rate", "years", "read_by", "checked_by", "note"}
    if extra:
        P.append(f"{where}: unknown fields {sorted(extra)}")
    if why := _source_ok({"url": kp.get("url"), "read": kp.get("read")}, today):
        P.append(f"{where}: expected {why}")
    if not re.fullmatch(r"\d{4}", str(kp.get("cohort") or "")):
        P.append(f"{where}: expected cohort as the fall year the students started (like '2016'), found {kp.get('cohort')!r}")
    rate = kp.get("rate")
    if not isinstance(rate, (int, float)) or isinstance(rate, bool) or not 0 <= rate <= 100:
        P.append(f"{where}: expected rate as a percent from 0 to 100 (null is not allowed: leave the record out instead), found {rate!r}")
    if kp.get("years", 7) not in (4, 5, 6, 7, 8, 9, 10):
        P.append(f"{where}: expected years (how long students had to graduate) between 4 and 10, found {kp.get('years')!r}")
    for k in ("read_by", "checked_by"):
        if kp.get(k) is not None and not (isinstance(kp[k], str) and kp[k].strip()):
            P.append(f"{where}: expected {k} as a name or null, found {kp[k]!r}")
    if not kp.get("read_by"):
        P.append(f"{where}: expected read_by (who read the page)")
    if kp.get("checked_by") and kp.get("checked_by") == kp.get("read_by"):
        P.append(f"{where}: expected checked_by to be a second reader, found the same person as read_by")
    return P


def _kpi_page_view(inst: dict) -> dict | None:
    """The page's record, only once a second reader has checked it (spec G1)."""
    kp = inst.get("kpi_page")
    if not kp or not kp.get("checked_by"):
        return None
    return {"url": kp["url"], "read": kp["read"], "cohort": kp["cohort"], "rate": round(float(kp["rate"]), 1), "years": kp.get("years", 7)}


FEES_KEYS = ("fees_url", "fees_intl_url", "fees_calculator_url", "fees_read", "fees_read_by", "fees_checked_by", "fees_checked_on")


def _fees_problems(inst: dict, today: str) -> list[str]:
    """An institution's own tuition and fees pages (H1), read by hand: fees_url (and fees_intl_url for international students) with
    fees_read (the date) and fees_read_by; fees_checked_by (a second reader) and fees_checked_on once re-read. All optional, null until
    researched; the page shows the link only once a different person has checked it."""
    where = f"institution {inst.get('id')}: fees"
    P = []
    for k in ("fees_url", "fees_intl_url", "fees_calculator_url"):
        if inst.get(k) is not None and not (isinstance(inst[k], str) and URL_RE.match(inst[k])):
            P.append(f"{where}: expected {k} as a page URL or null, found {inst[k]!r}")
    for k in ("fees_read_by", "fees_checked_by"):
        if inst.get(k) is not None and not (isinstance(inst[k], str) and inst[k].strip()):
            P.append(f"{where}: expected {k} as a name or null, found {inst[k]!r}")
    has_url = bool(inst.get("fees_url") or inst.get("fees_intl_url") or inst.get("fees_calculator_url"))
    if has_url:
        if not _date_ok(inst.get("fees_read"), today):
            P.append(f"{where}: expected fees_read as the date the page was read (YYYY-MM-DD, not in the future), found {inst.get('fees_read')!r}")
        if not inst.get("fees_read_by"):
            P.append(f"{where}: expected fees_read_by (who read the page)")
    elif any(inst.get(k) for k in ("fees_read", "fees_read_by", "fees_checked_by", "fees_checked_on")):
        P.append(f"{where}: expected a fees_url (or fees_intl_url) beside the reader and date, found none")
    if inst.get("fees_checked_by"):
        if not _date_ok(inst.get("fees_checked_on"), today):
            P.append(f"{where}: expected fees_checked_on as the date of the second reading (YYYY-MM-DD, not in the future), found {inst.get('fees_checked_on')!r}")
        elif _date_ok(inst.get("fees_read"), today) and inst["fees_checked_on"] < inst["fees_read"]:
            P.append(f"{where}: second check predates the first reading")
        if inst.get("fees_checked_by") == inst.get("fees_read_by"):
            P.append(f"{where}: expected fees_checked_by to be a second reader, found the same person as fees_read_by")
    elif inst.get("fees_checked_on"):
        P.append(f"{where}: expected fees_checked_by beside fees_checked_on, found none")
    return P


def _fees_view(inst: dict) -> dict | None:
    """The fee page links, only once a second reader has checked them (H1). Nothing otherwise: the page shows no card."""
    if not inst.get("fees_checked_by") or inst["fees_checked_by"] == inst.get("fees_read_by"):
        return None
    if not (inst.get("fees_url") or inst.get("fees_intl_url") or inst.get("fees_calculator_url")):
        return None
    return {"url": inst.get("fees_url"), "intl_url": inst.get("fees_intl_url"),
            **({"calculator_url": inst["fees_calculator_url"]} if inst.get("fees_calculator_url") else {}),
            "read": inst.get("fees_read"), "checked_on": inst.get("fees_checked_on")}


CAMPUS_KPI_KEYS = {"url", "read", "read_by", "checked_by", "checked_on", "period", "employment_rate", "satisfaction_rate", "graduation_rate"}
CAMPUS_KPI_RATES = ("employment_rate", "satisfaction_rate", "graduation_rate")


def _campus_kpi_problems(inst: dict, today: str) -> list[str]:
    """A partner campus's own published KPIs (G5), read by hand from the college's page: {url, read, read_by, checked_by, checked_on, period,
    employment_rate, satisfaction_rate, graduation_rate}. Optional and null until researched; each rate is the printed percent or null
    (not published). The page shows it only once a second reader, who is not the first, has checked it."""
    P = []
    for c in inst.get("campuses") or []:
        if "kpi" not in c or c["kpi"] is None:
            continue
        kp = c["kpi"]
        where = f"institution {inst.get('id')} campus {c.get('mcu') or c.get('name')!r}: kpi"
        if c.get("kind") != "partner":
            P.append(f"{where} is only for a partner campus, found kind {c.get('kind')!r}")
        if not isinstance(kp, dict):
            P.append(f"{where}: expected {{url, read, read_by, checked_by, checked_on, period, employment_rate, satisfaction_rate, graduation_rate}}, found {kp!r}")
            continue
        extra = set(kp) - CAMPUS_KPI_KEYS
        if extra:
            P.append(f"{where}: unknown fields {sorted(extra)}")
        if why := _source_ok({"url": kp.get("url"), "read": kp.get("read")}, today):
            P.append(f"{where}: expected {why}")
        for k in ("read_by", "checked_by"):
            if kp.get(k) is not None and not (isinstance(kp[k], str) and kp[k].strip()):
                P.append(f"{where}: expected {k} as a name or null, found {kp[k]!r}")
        if not kp.get("read_by"):
            P.append(f"{where}: expected read_by (who read the page)")
        if kp.get("checked_by"):
            if not _date_ok(kp.get("checked_on"), today):
                P.append(f"{where}: expected checked_on as the date of the second reading (YYYY-MM-DD, not in the future), found {kp.get('checked_on')!r}")
            if kp["checked_by"] == kp.get("read_by"):
                P.append(f"{where}: expected checked_by to be a second reader, found the same person as read_by")
        elif kp.get("checked_on"):
            P.append(f"{where}: expected checked_by beside checked_on, found none")
        if not (isinstance(kp.get("period"), str) and kp["period"].strip()):
            P.append(f"{where}: expected period (the years the page says the figures describe, as printed), found {kp.get('period')!r}")
        for k in CAMPUS_KPI_RATES:
            v = kp.get(k)
            if v is not None and (not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 100):
                P.append(f"{where}: expected {k} as a printed percent from 0 to 100 or null (not published), found {v!r}")
    return P


def _campus_kpi_view(c: dict) -> dict | None:
    """A partner campus's KPIs, only once a second reader has checked them (G5). Nothing otherwise."""
    kp = c.get("kpi")
    if not kp or not kp.get("checked_by") or kp["checked_by"] == kp.get("read_by"):
        return None
    return {"url": kp["url"], "read": kp["read"], "checked_on": kp.get("checked_on"), "period": kp["period"],
            **{k: (None if kp.get(k) is None else round(float(kp[k]), 1)) for k in CAMPUS_KPI_RATES}}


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
        for k in NAME_KEYS[t] - NULLABLE_NAMES - {"mcu"}:
            if k in names and names[k] is not None and not isinstance(names[k], str):
                P.append(f"{where}: expected names.{k} as text or null, found {names[k]!r}")
        aliases = inst.get("aliases") or []
        if not isinstance(aliases, list) or not all(isinstance(a, str) and a.strip() for a in aliases):
            P.append(f"{where}: expected aliases as a list of names, found {aliases!r}")
        elif aliases and (why := _source_ok(inst.get("aliases_source"), today)):
            P.append(f"{where}: aliases need their source: expected {why}")
        if inst.get("legal_name") and (why := _source_ok(inst.get("legal_name_source"), today)):
            P.append(f"{where}: a legal name needs its source: expected {why}")
        if not isinstance(inst.get("osap_also") or [], list):
            P.append(f"{where}: expected osap_also as a list of earlier spellings")
        if not (isinstance(inst.get("website"), str) and URL_RE.match(inst["website"])):
            P.append(f"{where}: expected a website URL, found {inst.get('website')!r}")
        if inst.get("admissions_url") is not None and not URL_RE.match(str(inst["admissions_url"])):
            P.append(f"{where}: expected an admissions URL or null, found {inst.get('admissions_url')!r}")
        P.extend(_university_link_problems(inst, today))
        P.extend(_kpi_page_problems(inst, today))
        P.extend(_fees_problems(inst, today))
        P.extend(_campus_kpi_problems(inst, today))
        if inst.get("language") not in LANGUAGES:
            P.append(f"{where}: expected language English, French, bilingual or null, found {inst.get('language')!r}")
        if inst.get("language") and (why := _source_ok(inst.get("language_source"), today)):
            P.append(f"{where}: a language needs its source: expected {why}")
        camps = inst.get("campuses") or []
        if not any(c.get("kind") == "main" for c in camps):
            P.append(f"{where}: expected one campus of kind 'main', found none")
        labels = Counter(c.get("mcu") for c in camps if c.get("mcu") is not None)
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
            if c.get("mcu") is None:
                cw = f"{where} campus {c.get('name')!r}"
                # a teaching location the Ministry does not list apart: its students are counted with another campus
                if c.get("counted_with") not in labels:
                    P.append(f"{cw}: a campus with no Ministry row (mcu null) needs counted_with naming a campus of this institution, found {c.get('counted_with')!r}")
                if not c.get("address") or c.get("kind") not in ("main", "campus"):
                    P.append(f"{cw}: a campus with no Ministry row needs an address and kind main or campus")
            elif c.get("counted_with") is not None:
                P.append(f"{cw}: counted_with is only for a campus with no Ministry row of its own")
            if c.get("language") is not None:
                if c["language"] not in LANGUAGES:
                    P.append(f"{cw}: expected language English, French, bilingual or null, found {c['language']!r}")
                elif why := _source_ok(c.get("language_source"), today):
                    P.append(f"{cw}: a campus language needs its source: expected {why}")
            if c.get("short_name") is not None:  # what everyone calls it ("UTSC"): a search name, never shown in place of the name
                if not (isinstance(c["short_name"], str) and c["short_name"].strip()):
                    P.append(f"{cw}: expected short_name as text, found {c['short_name']!r}")
                elif why := _source_ok(c.get("short_name_source"), today):
                    P.append(f"{cw}: a short name needs its source: expected {why}")
            if c.get("note") is not None:
                if not isinstance(c["note"], str) or not (c.get("source") or c.get("note_source")):
                    P.append(f"{cw}: a note needs to be text from the campus's source page")
                elif c.get("note_source") and (why := _source_ok(c["note_source"], today)):
                    P.append(f"{cw}: a note needs its source: expected {why}")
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
            mine = {c.get("mcu") for c in inst.get("campuses") or [] if c.get("mcu") is not None}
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
    # OSAP: every row of every year names an institution (by names.osap, or an earlier spelling in osap_also) or is
    # set aside in ignore.osap; every institution is in the latest year
    osap_names = {}
    for t in TYPES:
        for i in by_type[t]:
            for nm in [i["names"].get("osap")] + list(i.get("osap_also") or []):
                if nm:
                    osap_names[nm.strip()] = i["id"]
    ignored = {x["name"].strip() for x in ignore.get("osap", [])}
    for year, y in sorted(osap["years"].items()):
        for row in y["institutions"]:
            if row.strip() not in osap_names and row.strip() not in ignored:
                P.append(f"OSAP default rates {year}: row {row!r} matches no institution's names.osap or osap_also (add it, or list it in ignore.osap with a reason)")
    latest = osap["years"][osap["latest"]]["institutions"]
    for t in TYPES:
        for i in by_type[t]:
            nm = i["names"].get("osap")
            if nm and nm not in latest:
                P.append(f"OSAP default rates {osap['latest']}: expected a row for {i['id']} ({nm!r}), found none")
    for row in osap["programs"]:
        if row.strip() not in osap_names and row.strip() not in ignored:
            P.append(f"OSAP default rates by program: {row!r} matches no institution's names.osap (add it, or list it in ignore.osap with a reason)")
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


def _osap_names(inst: dict) -> list[str]:
    return [n for n in [inst["names"].get("osap")] + list(inst.get("osap_also") or []) if n]


def _osap_view(osap: dict, inst: dict) -> dict | None:
    """The latest year's default rate, RAP usage rate and combined rate beside all Ontario colleges or universities,
    each year the files have, and the latest year by program area."""
    names, t = _osap_names(inst), inst["type"]
    if not names:
        return None
    series = []
    for year in sorted(osap["years"]):
        y = osap["years"][year]
        v = next((y["institutions"][n] for n in names if n in y["institutions"]), None)
        if v is None:
            continue
        tot = y["totals"][t]
        series.append({"year": year, "rate": v["rate"], "why": v["why"], "rap": v["rap"], "rap_why": v["rap_why"], "combined": v["combined"],
                       "recipients": v["recipients"], "ontario": tot["rate"], "ontario_rap": tot["rap"], "ontario_combined": tot["combined"],
                       "source_id": v["source_id"]})
    if not series or series[-1]["year"] != osap["latest"]:
        return None
    last = series[-1]
    progs = next((osap["programs"][n] for n in names if n in osap["programs"]), None)
    return {**last, "series": series,
            "programs": [{k: p[k] for k in ("program", "rate", "why", "rap", "combined", "recipients")} for p in progs] if progs else [],
            "programs_source": next((osap["program_source"][n] for n in names if n in osap["programs"]), None)}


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


PARTNER_SHARE_PCT = 25  # the plain sentence on a college page appears when partner campuses are more than this share of the latest year


def campus_split(campus_rows: dict, trend: list[dict], partner_labels: set[str], own_labels: set[str]) -> dict | None:
    """Each year's full-time students split into the college's own campuses and its partner campuses (G6), from the Ministry's Campus
    sheet. The sheet gives a headcount per campus and year and no split by student origin, so none is made: domestic and international
    stay at the whole-college level (the trend). A campus the file names that this site's campus list does not (one that closed before
    the latest year) is counted apart as "other", never guessed to be own or partner. A year where the campus rows are missing, have a
    suppressed count, or don't add up to the Status sheet's total gets the total only (``split`` False). None when the college has no
    partner campus, so its page shows no split.

    -> {"years": [{"year", "total": Count out, "split": bool, "own", "partner", "other"}], "share": {"year", "pct", "partner", "total"} | None}"""
    if not partner_labels:
        return None
    years = []
    for row in trend:
        y, tot = row["year"], row["total"]
        parts = {"own": 0, "partner": 0, "other": 0}
        seen, suppressed = False, False
        for label, by_year in campus_rows.items():
            c = by_year.get(y)
            if not c or not c.seen():
                continue
            seen = True
            suppressed = suppressed or bool(c.suppressed)
            key = "partner" if label in partner_labels else ("own" if label in own_labels else "other")
            parts[key] += c.n
        ok = seen and not suppressed and tot["n"] is not None and tot["note"] is None and sum(parts.values()) == tot["n"]
        years.append({"year": y, "total": tot, "split": ok, **({k: v for k, v in parts.items()} if ok else {"own": None, "partner": None, "other": None})})
    last = years[-1] if years else None
    share = None
    if last and last["split"] and last["total"]["n"]:
        share = {"year": last["year"], "pct": round(100 * last["partner"] / last["total"]["n"]), "partner": last["partner"], "total": last["total"]["n"],
                 "over": 100 * last["partner"] / last["total"]["n"] > PARTNER_SHARE_PCT}
    return {"years": years, "share": share, "any_other": any(y["split"] and y["other"] for y in years), "all_split": all(y["split"] for y in years)}


# ---------------- placing campuses ----------------
# With pipeline/geocoding.py, as the schools are: the address written the way the geolocator reads it (query_forms),
# every answer looked at, and an answer kept only when it is the street address itself, on the street asked, in the same
# city, inside the campus's postal area or within BESIDE_M of it (a big campus's postal code can belong to the area next
# door: Laurentian's P3E code, its buildings in P0M). Answers are cached per query; an error answer is never cached.
CAMPUS_CACHE = config.CACHE / "geocode-campuses.json"
BESIDE_M = 1500


def _ask(query: str, cache: dict) -> list[dict]:
    if query in cache:
        return cache[query]
    found = geocoding.ask(query, retries=3)
    if found is None:
        return []  # {"message": "Internal server error"}: ask again next build
    cache[query] = [{"title": h["match"], "qualifier": h["precision"], "lon": h["lon"], "lat": h["lat"]} for h in found]
    return cache[query]


def _search(query: str, cache: dict) -> list[dict]:
    key = "search:" + query  # the search's answers sit beside the locate answers, under their own key
    if key in cache:
        return cache[key]
    found = geocoding.search(query, retries=3)
    if found is None:
        return []
    cache[key] = found
    return found


def place_campus(address: str, city: str, fsa: str, fsa_proj, cache: dict, names: tuple[str, ...] = ()) -> tuple[dict | None, str]:
    """The geolocator's answer for a campus, or None and why. fsa_proj: FSA code -> outline in config.PROJECTED_CRS.

    The locate service first; when none of its answers is the street address, the geo.ca search's OpenStreetMap
    features, held to the same tests (same number and street, in or beside the postal area). Several features can
    share one address (a campus's buildings, a shop in it): one whose name has the institution's or campus's name
    (names) wins, else the first."""
    from pyproj import Transformer
    from shapely.geometry import Point
    to_proj = Transformer.from_crs(config.GEO_CRS, config.PROJECTED_CRS, always_xy=True)
    outline = fsa_proj.get(fsa)
    why = "the geocoder found no street-level match"

    def distance(h):
        return outline.distance(Point(*to_proj.transform(h["lon"], h["lat"]))) if outline is not None else None

    for addr, c in query_forms(address, city):
        for h in _ask(f"{addr}, {c}, Ontario", cache):
            if not geocoding.address_level(h) or not geocoding.names_town(h["title"], city) or not same_street(addr, h["title"], city):
                continue
            d = distance(h)
            if d is None:
                why = "its postal area has no outline to check against"
                continue
            if d <= BESIDE_M:
                return {**h, "query": f"{addr}, {c}", "beside_m": round(d) if d else 0, "via": "locate"}, ""
            why = f"the geocoder's street-level answer ({h['title']}) is {d / 1000:.1f} km from postal area {fsa}"
    wanted = [geocoding.simple(n) for n in names if n]
    for addr, c in query_forms(address, city):
        good = []
        for h in _search(f"{addr}, {c}", cache):
            if not same_street(addr, h["title"], city):
                continue
            d = distance(h)
            if d is None:
                why = "its postal area has no outline to check against"
                continue
            if d > BESIDE_M:
                why = f"the OpenStreetMap feature at that address ({h['name']}) is {d / 1000:.1f} km from postal area {fsa}"
                continue
            good.append((h, d))
        if good:
            named = [g for g in good if any(w and w in geocoding.simple(g[0]["name"]) for w in wanted)]
            h, d = (named or good)[0]
            return {"title": f"{h['name']} (OpenStreetMap)", "qualifier": "OSM", "lat": h["lat"], "lon": h["lon"],
                    "query": f"{addr}, {c}", "beside_m": round(d) if d else 0, "via": "osm"}, ""
    return None, why


def build(fsa_gdf, log=print) -> dict:
    """Load and check every file, then return the institutions (with campuses placed where the address is
    confirmed and the geocoder lands inside the campus's own postal area) and a report."""
    from . import ps_detail, ps_statcan  # they use this module's helpers
    records = load_records()
    mcu = {"college": load_enrolment("college"), "university": load_enrolment("university")}
    kpi, ougs, osap, bps = load_kpi(), load_ougs(), load_osap(), load_bps()
    sc = ps_statcan.load()
    detail = ps_detail.load()
    problems = validate(records, mcu, kpi, ougs, osap, bps) + ps_statcan.validate(records, sc)
    if detail["latest"] != mcu["university"]["latest"]:
        problems.append(f"university enrolment: the detail sheets end in {detail['latest']}, the campus sheet in {mcu['university']['latest']}")
    univ_names = [i["names"]["mcu"] for i in records["institutions"] if i["type"] == "university"]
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
            hc = m["campus"][nm].get(c["mcu"], {}).get(m["latest"]) if c.get("mcu") else None
            pc = c.get("postal_code")
            fsa = fsa_of(pc) if fsa_of(pc) in fsa_codes else None
            camp = {k: c.get(k) for k in ("mcu", "name", "kind", "partner_name", "affiliated", "status", "status_source", "address", "city", "postal_code", "source",
                                          "counted_with", "note", "note_source", "language", "language_source", "short_name")}
            camp["kpi"] = _campus_kpi_view(c)
            if c.get("counted_with"):
                camp["counted_with"] = next(x["name"] for x in inst["campuses"] if x.get("mcu") == c["counted_with"])
            camp.update({"fsa": fsa, "headcount": hc.out() if hc else ({"n": None, "note": "counted_with"} if c.get("counted_with") else {"n": None, "note": "unpublished"}),
                         "lat": None, "lon": None, "pin": False, "pin_from": None})
            if c.get("address") and discoverable(c):
                if not fsa:
                    unplaced.append({"id": inst["id"], "campus": c["name"], "why": "no postal code, so the point can't be checked against its postal area"})
                else:
                    hit, why = place_campus(c["address"], c["city"], fsa, fsa_proj, cache, (inst["name"], c["name"]))
                    if hit:
                        camp.update({"lat": hit["lat"], "lon": hit["lon"], "pin": True, "pin_from": hit["via"]})
                        if hit["beside_m"]:
                            beside.append({"id": inst["id"], "campus": c["name"], "fsa": fsa, "m": hit["beside_m"], "match": hit["title"]})
                    else:
                        unplaced.append({"id": inst["id"], "campus": c["name"], "why": why})
            campuses.append(camp)
        trend = _trend(m["status"], nm, m["origins"])
        partners = {c["mcu"] for c in inst["campuses"] if c["kind"] == "partner" and c.get("mcu")}
        own = {c["mcu"] for c in inst["campuses"] if c["kind"] != "partner" and c.get("mcu")}
        split = campus_split(m["campus"].get(nm, {}), trend, partners, own) if t == "college" else None
        out.append({
            "id": inst["id"], "type": t, "name": inst["name"], "legal_name": inst.get("legal_name"), "legal_name_source": inst.get("legal_name_source"),
            "aliases": inst.get("aliases") or [], "aliases_source": inst.get("aliases_source"), "name_fr": inst.get("name_fr"),
            "mcu_name": nm, "language": inst.get("language"), "language_source": inst.get("language_source"),
            "website": inst["website"], "admissions_url": inst.get("admissions_url"),
            **{k: inst[k] for k in ("academic_resource", "admissions_source") if k in inst},
            "latest": trend[-1] if trend else None, "trend": trend, "split": split, "enrolment_source": res["id"],
            "campuses": campuses,
            "kpi": _kpi_view(kpi, inst["names"].get("kpi")) if t == "college" else None,
            "ougs": _ougs_view(ougs, inst["names"].get("ougs")) if t == "university" else None,
            "osap": _osap_view(osap, inst),
            "kpi_page": _kpi_page_view(inst),
            "fees": _fees_view(inst),
            "detail": ps_detail.view(detail, nm, univ_names) if t == "university" else None,
        })
    ps_statcan.attach(sc, records, out)
    CAMPUS_CACHE.parent.mkdir(parents=True, exist_ok=True)
    CAMPUS_CACHE.write_text(json.dumps(cache, indent=1, sort_keys=True, ensure_ascii=False), encoding="utf-8")
    camps = [c for i in out for c in i["campuses"]]
    report = {
        "institutions": len(out), "colleges": sum(1 for i in out if i["type"] == "college"), "universities": sum(1 for i in out if i["type"] == "university"),
        "campuses": len(camps), "pins": sum(1 for c in camps if c["pin"]),
        "from_energy_file": sum(1 for c in camps if (c.get("source") or {}).get("energy")),
        "no_address": sorted(({"id": i["id"], "campus": c["name"], "kind": c["kind"]} for i in out for c in i["campuses"]
                              if not c["address"] and discoverable(c)), key=lambda x: (x["id"], x["campus"])),
        "unplaced": unplaced, "beside": beside, "beside_limit_m": BESIDE_M, "not_open": sorted(({"id": i["id"], "campus": c["name"], "status": c["status"]} for i in out for c in i["campuses"] if c["status"] != "open"), key=lambda x: x["id"]),
        "ignored": records.get("ignore") or {}, "latest_year": mcu["college"]["latest"], "records_verified": records.get("verified"),
        "ougs_ontario": ougs["ontario"],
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
            if c["kind"] not in NEAR_KINDS or c["affiliated"] or not discoverable(c):
                continue
            if c["pin"]:
                cands[inst["type"]].append((inst["id"], c.get("campus_id", ci), math.radians(c["lat"]), math.radians(c["lon"]), None))
            elif c.get("fsa") in stand_in:
                lat, lon = stand_in[c["fsa"]]
                cands[inst["type"]].append((inst["id"], c.get("campus_id", ci), math.radians(lat), math.radians(lon), c["fsa"]))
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
        if inst["type"] == "university":
            used.add(sources.OUGS_RESOURCE["id"])  # its Ontario-wide answers are on every university's page
        if inst["osap"]:
            used.update(r["source_id"] for r in inst["osap"]["series"])
            if inst["osap"].get("programs_source"):
                used.add(inst["osap"]["programs_source"])
        if inst.get("detail"):
            used.add(inst["detail"]["source_id"])
        for k in ("psis_enrol", "psis_grads", "ucass"):
            if inst.get(k):
                used.add(inst[k]["source_id"])
        if any(c["pin"] for c in inst["campuses"]):
            used.add(sources.FSA_RESOURCE["id"])
        if inst.get("earnings"):
            used.add(inst["earnings"]["source_id"])
        used.add(sources.STATCAN_TUITION_RESOURCES[0]["id"])  # "What it costs": the Ontario tuition averages, on every page
        if inst["type"] == "college":
            # the Programs section (the Ministry's list) and the official CIP series titles (Statistics Canada's classification file)
            used.update((sources.COLLEGE_PROGRAMS_RESOURCE["id"], sources.CIP_TITLES_RESOURCE["id"]))
        inst["sources"] = [src_table[i] for i in sorted(used) if i in src_table]


def write(out_dir, geo_dir, institutions: list[dict], near: dict, report: dict) -> None:
    """post-secondary.json (pages), the campus map layer, and a CSV download."""
    data = {"latest_year": report["latest_year"], "verified": report["records_verified"], "institutions": institutions, "near": near,
            "ougs_ontario": report["ougs_ontario"],
            "osap_ontario": {t: next((i["osap"]["ontario"] for i in institutions if i["type"] == t and i["osap"]), None) for t in TYPES}}
    (out_dir / "post-secondary.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    from shapely.geometry import Point
    feats = []
    for inst in institutions:
        for ci, c in enumerate(inst["campuses"]):
            if mapped(c):
                feats.append(geo.feature(Point(c["lon"], c["lat"]), {"id": c["campus_id"], "i": inst["id"], "t": inst["type"][0], "n": inst["name"], "c": c["name"],
                                                                     "k": c["kind"], "a": 1 if c["affiliated"] else 0}))
    geo.write_geojson(geo_dir / "post-secondary.geojson", feats)
    (out_dir / "downloads").mkdir(parents=True, exist_ok=True)
    with open(out_dir / "downloads" / "colleges-universities.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["institution", "type", "campus_ministry_name", "campus", "kind", "affiliated", "status", "address", "city", "postal_code",
                    "lat", "lon", f"headcount_{report['latest_year']}", "headcount_note", "address_source", "point_source", "campus_id", "ministry_population", "enrolment_source"])
        for inst in institutions:
            for c in inst["campuses"]:
                src = c.get("source") or {}
                where = (f"energy file: {src['energy']['organization']} / {src['energy']['property']}" if src.get("energy")
                         else (f"{src['url']} (read {src['read']})" if src.get("url") else ""))
                w.writerow([inst["name"], inst["type"], c["mcu"], c["name"], c["kind"], "yes" if c["affiliated"] else "", c["status"],
                            c["address"] or "", c["city"] or "", c["postal_code"] or "", c["lat"] if c["pin"] else "", c["lon"] if c["pin"] else "",
                            "" if c["headcount"]["n"] is None else c["headcount"]["n"],
                            (f"counted with {c['counted_with']}" if c["headcount"]["note"] == "counted_with" else c["headcount"]["note"] or ""), where,
                            {"locate": "NRCan geolocator", "osm": "OpenStreetMap via the NRCan geolocator search"}.get(c.get("pin_from"), ""),
                            c["campus_id"], "full-time fall headcount" if inst["type"] == "college" else "fall headcount", inst["enrolment_source"]])
