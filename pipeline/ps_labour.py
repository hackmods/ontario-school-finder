"""Extract an explicit NOC 2021 pilot from government open-data files.

Run this module with the original publisher downloads, keeping them in pipeline/cache.
No Job Bank page scraping, title-based joins, inferred hourly wages or cross-edition mapping.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

from . import fetch

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "site/post-secondary/labour.json"
NOC = {
    "32101": "Licensed practical nurses",
    "72200": "Electricians (except industrial and power system)",
    "33102": "Nurse aides, orderlies and patient service associates",
    "42202": "Early childhood educators and assistants",
    "32102": "Paramedical occupations",
    "72300": "Plumbers",
    "72106": "Welders and related machine operators",
    "72410": "Automotive service technicians, truck and bus mechanics and mechanical repairers",
    "32111": "Dental hygienists and dental therapists",
    "42201": "Social and community service workers",
    "21232": "Software developers and programmers",
    "42100": "Police officers (except commissioned)",
}
REGIONS = {
    "ER00": "Canada", "ER35": "Ontario", "ER3510": "Ottawa",
    "ER3515": "Kingston--Pembroke", "ER3520": "Muskoka--Kawarthas",
    "ER3530": "Toronto", "ER3540": "Kitchener--Waterloo--Barrie",
    "ER3550": "Hamilton--Niagara Peninsula", "ER3560": "London",
    "ER3570": "Windsor--Sarnia", "ER3580": "Stratford--Bruce Peninsula",
    "ER3590": "Northeast", "ER3595": "Northwest",
}
SOURCES = {
    "wages": {"url": "https://open.canada.ca/data/en/dataset/adad580f-76b0-4502-bd05-20c125de9116",
              "download": "https://open.canada.ca/data/dataset/adad580f-76b0-4502-bd05-20c125de9116/resource/d40ef986-af07-4682-8f7f-43f019a6e588/download/2a71-das-wage2026opendata-esdc-all-18nov2026-vf.csv",
              "release": "2026-11-18", "period": "2024-2025"},
    "cops": {"url": "https://open.canada.ca/data/en/dataset/e80851b8-de68-43bd-a85c-c72e1b3a3890",
             "download": "https://open.canada.ca/data/dataset/e80851b8-de68-43bd-a85c-c72e1b3a3890/resource/7c4767a5-f807-441d-9776-a0074b5870a0/download/summary_sommaire_2026_2035.csv",
             "release": "2026-11-08", "period": "2026-2035"},
    "outlook": {"url": "https://open.canada.ca/data/en/dataset/b0e112e9-cf53-4e79-8838-23cd98debe5b",
                "download": "https://open.canada.ca/data/dataset/b0e112e9-cf53-4e79-8838-23cd98debe5b/resource/cb52e1d0-ab62-4357-91cc-d8f5a2114e02/download/20252027_outlook_n21_en_251208.xlsx",
                "release": "2025-12-08", "period": "2025-2027"},
}
LICENSE = "https://open.canada.ca/en/open-government-licence-canada"
WAGE_FIELDS = ["Low_Wage_Salaire_Minium", "Median_Wage_Salaire_Median", "High_Wage_Salaire_Maximal"]
OUTLOOK_HEADER = ["NOC_Code", "NOC Title", "Outlook", "Employment Trends", "Release Date", "Province",
                  "Economic Region Code", "Economic Region Name", "LANG"]
OUTLOOK_RATINGS = {"Very good", "Good", "Moderate", "Limited", "Very limited", "Undetermined"}
COPS_RATINGS = {"Strong risk of Shortage", "Moderate risk of Shortage", "Balance",
                "Moderate risk of Surplus", "Strong risk of Surplus"}


def require(ok, message):
    if not ok:
        raise fetch.SchemaChanged("Labour pilot: " + message)


def check_title(noc, actual):
    require(actual == NOC[noc], f"NOC {noc} title changed: {actual!r}")


def parse_wages(path):
    out = {noc: {} for noc in NOC}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"NOC_CNP", "NOC_Title_eng", "NOC_Title_fra", "prov", "ER_Code_Code_RE",
                    "ER_Name", "Nom_RE", "Data_Source_E", "Data_Source_F", "Reference_Period",
                    "Revision_Date_Date_revision", "Annual_Wage_Flag_Salaire_annuel",
                    "Wage_Comment_E", "Wage_Comment_F", *WAGE_FIELDS}
        require(required <= set(reader.fieldnames or []), "wage headers changed")
        for row in reader:
            noc = row["NOC_CNP"].removeprefix("NOC_")
            region = row["ER_Code_Code_RE"]
            if noc not in NOC or row["prov"] not in ("ON", "NAT"):
                continue
            check_title(noc, row["NOC_Title_eng"])
            require(region in REGIONS and row["ER_Name"] == REGIONS[region], f"unknown region {region}")
            require((region == "ER00") == (row["prov"] == "NAT"), "geography mismatch")
            require(region not in out[noc], f"duplicate wage {noc}, {region}")
            require(row["Annual_Wage_Flag_Salaire_annuel"] == "0", "expected hourly wages")
            require(row["Revision_Date_Date_revision"] == SOURCES["wages"]["release"], "wage release changed")
            try:
                numbers = [float(row[k]) if row[k] else None for k in WAGE_FIELDS]
            except ValueError as error:
                raise fetch.SchemaChanged("Non-numeric wage") from error
            present = all(v is not None and math.isfinite(v) and v >= 0 for v in numbers)
            require(present or numbers == [None, None, None], "partial or invalid wage range")
            require(not present or numbers == sorted(numbers), "unsorted wage range")
            period = row["Reference_Period"]
            require(period == (SOURCES["wages"]["period"] if present else "NA"), "unexpected reference period")
            require(present or bool(row["Wage_Comment_E"] and row["Wage_Comment_F"]), "missing wage reason")
            out[noc][region] = {
                "region": region, "name": row["ER_Name"], "name_fr": row["Nom_RE"],
                "title_fr": row["NOC_Title_fra"], "low": numbers[0], "median": numbers[1], "high": numbers[2],
                "period": period if present else None, "survey": row["Data_Source_E"] if present else None,
                "survey_fr": row["Data_Source_F"] if present else None,
                "comment": row["Wage_Comment_E"], "comment_fr": row["Wage_Comment_F"],
            }
    for noc in NOC:
        require(set(out[noc]) == set(REGIONS), f"incomplete region coverage {noc}")
    return out


def parse_cops(path):
    out = {}
    with path.open(encoding="cp1252", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = ["NOC2021_CNP2021", "Occupation_Name", "Employment_emploi_2025",
                  "Total_Job_Openings_Ouvertures_emploi", "Total_Job_Seekers_Chercheurs_emploi",
                  "Future_Labour_Market_Conditions"]
        require(set(fields) <= set(reader.fieldnames or []), "COPS header or NOC edition changed")
        for row in reader:
            noc = row[fields[0]]
            if noc not in NOC:
                continue
            check_title(noc, row[fields[1]])
            require(noc not in out, f"duplicate COPS occupation {noc}")
            try:
                employment, openings, seekers = (int(row[k].replace(",", "")) for k in fields[2:5])
            except ValueError as error:
                raise fetch.SchemaChanged("Invalid COPS count") from error
            require(min(employment, openings, seekers) >= 0, "negative COPS count")
            rating = row[fields[5]]
            require(rating in COPS_RATINGS, "unexpected COPS condition")
            out[noc] = {"employment": employment, "openings": openings, "seekers": seekers, "condition": rating}
    require(set(out) == set(NOC), "incomplete COPS coverage")
    return out


def parse_outlook(path):
    from openpyxl import load_workbook

    out = {noc: {} for noc in NOC}
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        require(workbook.sheetnames == ["20252027_OUTLOOK_N21_EN_251208"], "outlook edition changed")
        rows = workbook.active.values
        require(list(next(rows)) == OUTLOOK_HEADER, "outlook header changed")
        for code, title, rating, _, released, province, region_id, region_name, language in rows:
            noc = str(code).removeprefix("NOC_")
            if noc not in NOC or province != "ON":
                continue
            check_title(noc, title)
            region = "ER35" if region_id == "3500" else "ER" + str(region_id)
            require(region in REGIONS and region != "ER00", "unknown outlook region")
            require(region_name.replace(" - ", "--") == REGIONS[region], "outlook region label mismatch")
            require(region not in out[noc], "duplicate outlook region")
            require(language == "EN" and released.date().isoformat() == SOURCES["outlook"]["release"], "outlook date or language changed")
            require(rating in OUTLOOK_RATINGS, "unknown outlook rating")
            out[noc][region] = rating
        for noc in NOC:
            require(set(out[noc]) == set(REGIONS) - {"ER00"}, f"incomplete outlook coverage {noc}")
    finally:
        workbook.close()
    return out


def build(wages_path, cops_path, outlook_path, retrieved):
    wages, cops, outlook = parse_wages(wages_path), parse_cops(cops_path), parse_outlook(outlook_path)
    sources = {key: dict(meta, sha256=hashlib.sha256(path.read_bytes()).hexdigest(), retrieved=retrieved)
               for (key, meta), path in zip(SOURCES.items(), (wages_path, cops_path, outlook_path))}
    occupations = []
    for noc, name in NOC.items():
        rows = []
        for region in REGIONS:
            row = dict(wages[noc][region])
            title_fr = row.pop("title_fr")
            row["outlook"] = outlook[noc].get(region)
            rows.append(row)
        occupations.append({"noc": noc, "name": name, "name_fr": title_fr, "regions": rows, "projection": cops[noc]})
    return {"noc_edition": 2021, "license": LICENSE, "sources": sources, "occupations": occupations}


def load(path=SNAPSHOT):
    data = json.loads(path.read_text(encoding="utf-8"))
    require(data["noc_edition"] == 2021 and data["license"] == LICENSE, "snapshot edition or licence changed")
    for key, meta in SOURCES.items():
        record = data["sources"][key]
        require(all(record[k] == v for k, v in meta.items()) and len(record["sha256"]) == 64, "source metadata changed")
    require([r["noc"] for r in data["occupations"]] == list(NOC), "snapshot occupations changed")
    for item in data["occupations"]:
        check_title(item["noc"], item["name"])
        require([row["region"] for row in item["regions"]] == list(REGIONS), "snapshot regions changed")
        for row in item["regions"]:
            require(row["name"] == REGIONS[row["region"]], "snapshot region title changed")
            v = [row[k] for k in ("low", "median", "high")]
            require(v == [None]*3 or all(isinstance(w, (float, int)) and math.isfinite(w) and w >= 0 for w in v) and v == sorted(v), "invalid snapshot wages")
            require(row["outlook"] in OUTLOOK_RATINGS or row["region"] == "ER00" and row["outlook"] is None, "invalid outlook")
        require(item["projection"]["condition"] in COPS_RATINGS, "invalid COPS condition")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wages", type=Path, required=True)
    parser.add_argument("--cops", type=Path, required=True)
    parser.add_argument("--outlook", type=Path, required=True)
    parser.add_argument("--retrieved", required=True)
    parser.add_argument("--out", type=Path, default=SNAPSHOT)
    args = parser.parse_args()
    data = build(args.wages, args.cops, args.outlook, args.retrieved)
    args.out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    load(args.out)


if __name__ == "__main__":
    main()
