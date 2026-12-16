"""Import the Ministry's May 2025 university non-degree classification workbook."""
from __future__ import annotations

import re
from collections import defaultdict

import openpyxl

from . import college_programs, fetch, sources

HEADERS = (
    "University", "DLI", "Unique ID", "Program Name", "URL Program Website",
    "CIP Code", "CIP Title English", "Titre de la CPE en français",
)

# Exact source pairs identify the university record. The DLI does not locate a program on a campus.
UNIVERSITIES = {
    ("Algoma University", "O19395422197"): "algoma-university",
    ("Nipissing University", "O19395535971"): "nipissing-university",
    ("Queen's University", "O19376023352"): "queens-university",
    ("Toronto Metropolitan University", "O19395677651"): "toronto-metropolitan-university",
    ("Western University", "O19375892122"): "western-university",
    ("York University", "O19361109242"): "york-university",
}
PROGRAM_ID = re.compile(r"[A-Z]+-[0-9]+")


def parse(workbook, source_id: str) -> dict[str, list[dict]]:
    if workbook.sheetnames != ["List"]:
        raise fetch.SchemaChanged(f"{source_id}: expected one sheet named List, found {workbook.sheetnames!r}")
    rows = workbook["List"].values
    headers = tuple(next(rows, ()))
    if headers[:len(HEADERS)] != HEADERS or any(value is not None for value in headers[len(HEADERS):]):
        raise fetch.SchemaChanged(f"{source_id}: unexpected columns {headers!r}")

    programs = defaultdict(list)
    seen = set()
    titles = {}
    for row_number, row in enumerate(rows, start=2):
        if not any(value is not None for value in row):
            continue
        where = f"{source_id} row {row_number}"
        if any(value is not None for value in row[len(HEADERS):]):
            raise fetch.SchemaChanged(f"{where}: unexpected data beyond the defined columns")
        name, dli, program_id, title, _, raw_cip, en, fr = row[:len(HEADERS)]
        institution = UNIVERSITIES.get((name, dli))
        if institution is None:
            raise fetch.SchemaChanged(f"{where}: unrecognized university and DLI pair {(name, dli)!r}")
        if not isinstance(program_id, str) or not PROGRAM_ID.fullmatch(program_id):
            raise fetch.SchemaChanged(f"{where}: invalid program ID {program_id!r}")
        key = institution, program_id
        if key in seen:
            raise fetch.SchemaChanged(f"{where}: duplicate program ID {program_id!r} for {institution}")
        seen.add(key)

        cip = college_programs._cip(raw_cip, where)
        if isinstance(raw_cip, (int, float)) and float(cip) != raw_cip:
            raise fetch.SchemaChanged(f"{where}: CIP code would lose precision: {raw_cip!r}")
        if any(not isinstance(value, str) or not value.strip() for value in (title, en, fr)):
            raise fetch.SchemaChanged(f"{where}: expected program title and both CIP titles")
        en, fr = en.strip(), fr.strip()
        if titles.setdefault(cip, (en, fr)) != (en, fr):
            raise fetch.SchemaChanged(f"{where}: inconsistent bilingual titles for CIP {cip}")
        programs[institution].append(
            {"id": program_id, "title": title.strip(), "cip": cip, "en": en, "fr": fr, "source_id": source_id}
        )

    missing = sorted(set(UNIVERSITIES.values()) - programs.keys())
    if missing:
        raise fetch.SchemaChanged(f"{source_id}: snapshot lost all listed programs for {missing}")
    return dict(programs)


def attach(institutions: list[dict], log=print) -> None:
    resource = sources.UNIV_NON_DEGREE_RESOURCE
    source_id = resource["id"]
    path = fetch.download(source_id, resource["url"], expect="xlsx")
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        programs = parse(workbook, source_id)
    finally:
        workbook.close()

    universities = {inst["id"]: inst for inst in institutions if inst["type"] == "university"}
    unmapped = sorted(programs.keys() - universities.keys())
    if unmapped:
        raise fetch.SchemaChanged(f"{source_id}: no university record for {unmapped}")
    for institution, record in universities.items():
        record["non_degree"] = programs.get(institution, [])
    log(f"university non-degree classifications: {sum(map(len, programs.values()))} programs at {len(programs)} universities")
