"""The programs each Ontario public college is approved to offer (Ministry of Colleges and Universities).

Source: "Ontario public college programs: postsecondary field of study table" (Open Government Licence - Ontario).
One sheet, named for the month of the list (``November_2026``), one row per approved program per college, with the
Ministry's program code (MTCU), its title, the credential, and the field of study (CIP) in English and French.

What this is, and is not: a list of programs the Ministry has *approved* for a college. It does not say what is on
offer this year, at which campus, how it is delivered, or how many students are in it. A count of programs is a
"share of approved programs", never a share of students. Nothing here is ranked.

The build stops (``SchemaChanged``) when the file's shape changes: the sheet, the twelve column headers in order, a
college code that matches no college in site/post-secondary/institutions.json (``names.pfos``), a college in the
records that the file no longer lists, a credential label we have not seen, or a malformed CIP code.
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import openpyxl

from . import cip_titles, config, fetch, postsecondary, sources

HEADERS = [
    "College", "MTCU Code", "MTCU Title English", "Titre du MFCU en français", "APS Code", "APS Title",
    "Credential Type English", "Type de titre de compétence en français", "CIP Code", "CIP Title English",
    "Titre de la CPE en français", "STEM/BHASE",
]

# Raw credential label -> the label the site uses. The list's order is how programs are grouped on a college page.
CREDENTIAL_ORDER = ["Certificate", "Diploma", "Advanced Diploma", "Graduate Certificate", "Bachelor's degree (Baccalaureate)",
                    "Master's degree"]
NOT_APPLICABLE = "Not applicable"  # non-credit basic skills (MTCU code NA); never in CREDENTIAL_ORDER
CREDENTIALS = {
    "Ontario College Certificate": "Certificate",
    "Ontario College Diploma": "Diploma",
    "Ontario College Advanced Diploma": "Advanced Diploma",
    "Ontario College Graduate Certificate": "Graduate Certificate",
    "Baccalaureate Degree": "Bachelor's degree (Baccalaureate)",
    "Masters Degree": "Master's degree",
    "Not Available or Not Applicable": NOT_APPLICABLE,
}
NA_CODE = "NA"
STEM_BHASE = {"STEM", "BHASE"}
SHEET_RE = re.compile(r"^([A-Za-z]+)_(\d{4})$")
CIP_RE = re.compile(r"^\d{2}\.\d{4}$")
FIELDS = ("mtcu", "mtcu_title", "mtcu_title_fr", "aps", "aps_title", "credential", "credential_original", "credential_fr", "cip", "cip_title",
          "cip_title_fr", "stem_bhase", "non_credit")


def _cell(v) -> str:
    """Every cell as stripped text (numbers the sheet stored as numbers come back as the digits it shows)."""
    if v is None:
        return ""
    if isinstance(v, float) and v == int(v):
        v = int(v)
    return re.sub(r"\s+", " ", str(v)).strip()


def _cip(v, where: str) -> str:
    """A CIP code as 'NN.NNNN'. One cell is stored as the number 15.1501 (and 04.0901 would lose its zero)."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        v = f"{float(v):07.4f}"
    t = _cell(v)
    if not CIP_RE.match(t):
        raise fetch.SchemaChanged(f"{where}: expected a CIP code like 52.0305, found {v!r}")
    return t


def month_year(sheet: str, source_id: str) -> str:
    """'November_2026' -> 'November 2026'."""
    m = SHEET_RE.match(sheet)
    if not m:
        raise fetch.SchemaChanged(f"{source_id}: expected the sheet to be named for a month and year, like 'November_2026', found {sheet!r}")
    return f"{m.group(1).capitalize()} {m.group(2)}"


def parse(wb, source_id: str) -> tuple[str, list[dict]]:
    """An open workbook -> (the month the list is dated, one dict per row with its College code)."""
    if len(wb.sheetnames) != 1:
        raise fetch.SchemaChanged(f"{source_id}: expected exactly one sheet (named like 'November_2026'), found {len(wb.sheetnames)}: {wb.sheetnames}")
    name = wb.sheetnames[0]
    year = month_year(name, source_id)
    it = wb[name].iter_rows(values_only=True)
    found = [_cell(h) for h in next(it, ())]
    if found != HEADERS:
        raise fetch.SchemaChanged(f"{source_id}: sheet {name!r} columns changed.\n  expected: {HEADERS}\n  found:    {found}")
    rows = []
    for n, r in enumerate(it, start=2):
        if not any(_cell(v) for v in r):
            continue
        r = list(r) + [None] * (len(HEADERS) - len(r))
        where = f"{source_id} row {n}"
        code, mtcu, mtcu_en, mtcu_fr, aps, aps_title, cred, cred_fr, cip, cip_en, cip_fr, stem = (_cell(v) for v in r[:12])
        # Excel sometimes stores a five-digit identifier as a number. Keep the leading zeros.
        for index, label in ((1, "MTCU"), (4, "APS")):
            value = r[index]
            if isinstance(value, (int, float)):
                if isinstance(value, bool) or not 0 <= value <= 99999 or int(value) != value:
                    raise fetch.SchemaChanged(f"{where}: invalid numeric {label} code {value!r}")
                if index == 1:
                    mtcu = f"{int(value):05d}"
                else:
                    aps = f"{int(value):05d}"
        cip = _cip(r[8], where)
        if cred not in CREDENTIALS:
            raise fetch.SchemaChanged(f"{where}: expected a credential type in {sorted(CREDENTIALS)}, found {cred!r}")
        # Non-credit (basic skills) rows carry the credential "Not Available or Not Applicable" and MTCU code NA. A few real
        # certificate programs also have MTCU code NA (no code issued yet); they are for credit, so they stay in the
        # student-facing list with no MTCU code (mtcu is None), and are never joined on a code.
        non_credit = CREDENTIALS[cred] == NOT_APPLICABLE
        if non_credit and mtcu != NA_CODE:
            raise fetch.SchemaChanged(f"{where}: a program with no credential has MTCU code {mtcu!r}; expected {NA_CODE!r}")
        if stem not in STEM_BHASE:
            raise fetch.SchemaChanged(f"{where}: expected STEM or BHASE, found {stem!r}")
        for label, v in (("College", code), ("MTCU Code", mtcu), ("APS Code", aps), ("APS Title", aps_title), ("MTCU Title English", mtcu_en),
                         ("CIP Title English", cip_en)):
            if not v:
                raise fetch.SchemaChanged(f"{where}: expected {label} to have a value, found none")
        if mtcu == NA_CODE:
            mtcu, mtcu_en, mtcu_fr = None, None, None
        rows.append({"college": code, "mtcu": mtcu, "mtcu_title": mtcu_en, "mtcu_title_fr": mtcu_fr or None, "aps": aps,
                     "aps_title": aps_title, "credential": CREDENTIALS[cred], "credential_original": cred, "credential_fr": cred_fr or None, "cip": cip,
                     "cip_title": cip_en, "cip_title_fr": cip_fr or None, "stem_bhase": stem, "non_credit": non_credit})
    return year, rows


def code_map(records: dict) -> dict[str, str]:
    """{College code: institution id} from names.pfos in the records; a missing, repeated or empty code is an error."""
    out: dict[str, str] = {}
    for inst in records["institutions"]:
        if inst["type"] != "college":
            continue
        code = (inst.get("names") or {}).get("pfos")
        if not code or not isinstance(code, str):
            raise fetch.SchemaChanged(f"site/post-secondary/institutions.json: expected names.pfos (the program file's College code) for {inst['id']}")
        if code in out:
            raise fetch.SchemaChanged(f"site/post-secondary/institutions.json: names.pfos {code!r} is on both {out[code]} and {inst['id']}")
        out[code] = inst["id"]
    return out


def assemble(year: str, rows: list[dict], records: dict, source: dict, titles: dict[str, dict[str, str]]) -> dict:
    """Group the rows by college through names.pfos. An unknown code, or a college with no rows, stops the build.
    ``titles`` is Statistics Canada's official title of each two-digit CIP series ({"46": {"en": ..., "fr": ...}})."""
    codes = code_map(records)
    unknown = sorted({r["college"] for r in rows} - set(codes))
    if unknown:
        raise fetch.SchemaChanged(f"{source['id']}: College codes {unknown} match no college's names.pfos in site/post-secondary/institutions.json "
                                  f"(known: {sorted(codes)}). A new or renamed college: add it, confirming the code against its programs.")
    by: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by[codes[r["college"]]].append({k: r[k] for k in FIELDS})
    absent = sorted(i for i in codes.values() if i not in by)
    if absent:
        raise fetch.SchemaChanged(f"{source['id']}: expected programs for every college in the records, found none for {absent}")
    # F5: every 2-digit CIP family in the list needs Statistics Canada's official title (CIP Canada 2021), or the build stops.
    missing = sorted({r["cip"][:2] for r in rows if not r["non_credit"]} - set(titles))
    if missing:
        raise fetch.SchemaChanged(f"{source['id']}: CIP families {missing} have no CIP Canada 2021 title in Statistics Canada's classification file")
    order = {c: n for n, c in enumerate(CREDENTIAL_ORDER)}
    colleges = {}
    families: dict[str, dict[str, int]] = {}
    for iid in sorted(by):
        progs = sorted(by[iid], key=lambda p: (p["non_credit"], order.get(p["credential"], 99), p["aps_title"].casefold(), p["aps"]))
        colleges[iid] = progs
        # F5: approved credit programs per 2-digit CIP family. A share of programs, never of students.
        fam = Counter(p["cip"][:2] for p in progs if not p["non_credit"])
        families[iid] = dict(sorted(fam.items()))
    return {"source": {**source, "year": year, "credential_order": CREDENTIAL_ORDER,
                       "note": "Programs the Ministry has approved for each college; not what is offered this year, and not a count of students."},
            "colleges": colleges, "cip_families": families,
            "cip_titles": {k: titles[k] for k in sorted({k for f in families.values() for k in f})}}


def load_workbook(path: Path):
    return openpyxl.load_workbook(path, read_only=True, data_only=True)


def fetch_file(res: dict) -> Path:
    """The file, found through the CKAN API when it has to be downloaded (or checked for a newer copy)."""
    cached = config.RAW / f"{res['id']}.xlsx"
    if not (cached.exists() and cached.stat().st_size > 0) or fetch.REVALIDATE:
        try:
            res["url"] = fetch.ckan_resource_url(res["ckan_package"], res["ckan_resource"])
        except fetch.SourceUnavailable:
            if not cached.exists():
                raise
    return fetch.download(res["id"], res["url"], expect="xlsx")


def build(log=print) -> dict:
    """Read the Ministry's list -> the data written by ``write``. Sets the resource's ``year`` (the sheet's month)."""
    res = sources.COLLEGE_PROGRAMS_RESOURCE
    log("college programs")
    path = fetch_file(res)
    wb = load_workbook(path)
    try:
        year, rows = parse(wb, res["id"])
    finally:
        wb.close()
    res["year"] = year
    retrieved = (fetch.manifest_entry(res["id"]).get("retrieved") or "")[:10] or None
    source = {"id": res["id"], "title": sources.DATASETS["college_programs"]["title"], "year": year, "retrieved": retrieved, "url": res["url"]}
    titles = cip_titles.build(log=log)
    source["cip_titles_source"] = sources.CIP_TITLES_RESOURCE["id"]
    data = assemble(year, rows, postsecondary.load_records(), source, titles)
    log(f"  {len(rows)} program rows, {len(data['colleges'])} colleges, list of {year}")
    return data


def write(out_dir: Path, data: dict, records: dict | None = None) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "college-programs.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    records = records or postsecondary.load_records()
    names = {i["id"]: i["name"] for i in records["institutions"] if i["type"] == "college"}
    (out_dir / "downloads").mkdir(parents=True, exist_ok=True)
    src = data["source"]
    with open(out_dir / "downloads" / "college-programs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["college", "college_id", "mtcu_code", "mtcu_title", "mtcu_title_fr", "aps_code", "aps_title", "credential", "credential_fr",
                    "cip_code", "cip_title", "cip_title_fr", "stem_bhase", "for_credit", "approval_id",
                    "source"])
        for iid, progs in data["colleges"].items():
            for p in progs:
                w.writerow([names[iid], iid, p["mtcu"], p["mtcu_title"], p["mtcu_title_fr"] or "", p["aps"], p["aps_title"], p["credential"],
                            p["credential_fr"] or "", p["cip"], p["cip_title"], p["cip_title_fr"] or "", p["stem_bhase"],
                            "no" if p["non_credit"] else "yes", p["approval_id"],
                            f"Ontario Ministry of Colleges and Universities, list of {src['year']}; Open Government Licence - Ontario"])
