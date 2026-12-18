"""Extract the Ontario program subset and 2023 career college history. No live provider status."""
import argparse
from collections import Counter
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from openpyxl import load_workbook

from .career_paths import INSTITUTES, ROOT

FILE = ROOT / "sector-history.json"
PROGRAMS = "https://data.ontario.ca/dataset/71493fc6-59c4-48c7-b93e-6fbaa04e455a/resource/855eec5d-4888-4d65-92ea-b08afba532d9/download/indigenous_institute_programs_in-demand_careers.csv"
REPORT = "https://data.ontario.ca/dataset/1d2f74c5-7bf7-453f-8622-111a71d875f2/resource/707adb0b-745f-4e47-bc56-d97941ed25a4/download/overall_kpi_report_2023_en.xlsx"
# Publisher names in this release. Never join a provider on similar spelling.
NAMES = {
    "Anishinabek Educational Institute (AEI)": "aei",
    "First Nations Technical Institute (FNTI)": "fnti",
    "Iohahi:io Akwesasne Education and Training Institute (IAETI)": "iohahiio",
    "Kenjgewin Teg (KT)": "kenjgewin",
    "Ogwehoweh Skills and Trades Training Centre (OSTTC)": "osttc",
    "Oshki-Pimache-O-Win: The Wenjack Education Institute (Oshki)": "oshki",
    "Seven Generations Education Institute (SGEI)": "seven-generations",
    "Shingwauk Kinoomaage Gamig": "shingwauk",
    "Six Nations Polytechnic (SNP)": "six-nations",
}
CREDENTIALS = {"Diploma": "Diploma", "Certificate": "Certificate",
               "Degree – Undergraduate": "Undergraduate degree",
               "Other type of credential associated with a program": "Other credential"}
COLUMNS = ["College ID", "College Name", "Campus ID", "Campus", "City/Town", "Postal Code",
           "Program Name", "Program Type", "Program Category", "Audit", "GRADUATION RATE (%)",
           "GRADUATE EMPLOYMENT RATE (%)", "GRADUATE EMPLOYMENT RATE IN THE FIELD OF STUDY (%)",
           "GRADUATE SATISFACTION RATE (%)", "EMPLOYER SATISFACTION RATE (%)", "OSAP DEFAULT RATE (%)"]


def subset(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["Institute", "Program", "Program webpage", "Credential", "In-demand career"]:
            raise ValueError("Institute program columns changed")
        # Link only to independently reviewed destinations, not stale deep links in the file.
        return [dict(id=NAMES[r["Institute"].strip()], title=r["Program"].strip(),
                     credential=CREDENTIALS[r["Credential"].strip()], occupation=r["In-demand career"].strip())
                for r in reader]


def history(path):
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = book["Legal, Operating, Program"].values
        if [" ".join(x.split()) for x in next(rows)] != COLUMNS:
            raise ValueError("Career college KPI columns changed")
        campuses, overall, colleges = [], [], {}
        for r in rows:
            if r[0] == "PROV":
                if r[1] != "OVERALL - SURVEY POPULATION (All 2023 OSAP-APPROVED PCCS)":
                    raise ValueError("Unexpected survey population")
                overall.append(list(r[10:]))
            elif r[6] == "+" and r[2] == "+":
                if type(r[0]) is not int or r[0] in colleges:
                    raise ValueError("Invalid college identity")
                colleges[r[0]] = r[1]
            elif r[6] == "+":
                if type(r[2]) is not int or colleges.get(r[0]) != r[1]:
                    raise ValueError("Unresolved historical campus")
                campuses.append(dict(id=str(r[2]), college=str(r[0]), name=r[1].strip(),
                                     campus=r[3].strip(), city=r[4].strip()))
        if len(overall) != 1 or set(map(str, colleges)) != {r["college"] for r in campuses}:
            raise ValueError("Incomplete 2023 campus inventory")
        return overall[0], sorted(campuses, key=lambda c: (c["city"], c["campus"], c["id"]))
    finally:
        book.close()


def validate(data):
    if (data["year"] != 2023 or data["sources"] != [PROGRAMS, REPORT]
            or date.fromisoformat(data["retrieved"]) > date.today()):
        raise ValueError("Unknown sector snapshot")
    seen = Counter(r["id"] for r in data["campuses"])
    if not seen or max(seen.values()) != 1 or any(not r["id"].isdigit() or not r["college"].isdigit()
            or not all(r[k].strip() for k in ("name", "campus", "city")) for r in data["campuses"]):
        raise ValueError("Duplicate or incomplete campus")
    if len(data["rates"]) != 6 or not all(type(v) in (float, int) and 0 <= v <= 1 for v in data["rates"]):
        raise ValueError("Missing or invalid sector rate")
    if not data["programs"] or any(r["id"] not in INSTITUTES or not r["title"] or not r["occupation"]
            or r["credential"] not in CREDENTIALS.values() for r in data["programs"]):
        raise ValueError("Unmatched institute program")
    return data


def load():
    return validate(json.loads(FILE.read_text(encoding="utf-8")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("programs", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--retrieved", required=True)
    args = parser.parse_args()
    rates, campuses = history(args.report)
    snapshot = validate(dict(year=2023, retrieved=args.retrieved, sources=[PROGRAMS, REPORT],
                             sha256=[sha256(f.read_bytes()).hexdigest() for f in (args.programs, args.report)],
                             rates=rates, campuses=campuses, programs=subset(args.programs)))
    FILE.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
