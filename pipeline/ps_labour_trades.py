"""Extract comparable Ontario RAIS trade-group histories from six calendar years."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

from . import ps_apprenticeship, sources
from .ps_labour import require

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "site/post-secondary/labour-apprenticeships.json"
YEARS = list(map(str, range(2020, 2026)))


def parse(path, resource):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        header = next(reader)
        ix = header.index("REF_DATE")
        tables = {}
        for row in reader:
            if row and any(row):
                tables.setdefault(row[ix], []).append(row)
    require(set(tables) == set(YEARS), "RAIS history year set changed")
    result = {}
    for year in YEARS:
        chunk = io.StringIO()
        writer = csv.writer(chunk)
        writer.writerow(header)
        writer.writerows(tables[year])
        table = ps_apprenticeship.parse(chunk.getvalue(), resource)
        result[year] = {row["id"]: row for row in table["rows"]}
    return result


def build(reg_path, cert_path, retrieved):
    resources = sources.STATCAN_RAIS_RESOURCES
    tables = [parse(path, resource) for path, resource in zip((reg_path, cert_path), resources)]
    series = []
    for group, name in sources.RAIS_TRADES.items():
        rows = []
        for year in YEARS:
            row = {"year": year}
            for key, table in zip(("registrations", "certifications"), tables):
                row[key] = table[year][group]["value"]
                row[key + "_why"] = table[year][group]["why"]
            rows.append(row)
        series.append({"id": group, "name": name, "rows": rows})
    return {
        "geography": "Ontario", "years": YEARS, "classification": "RAIS major trade groups, NOC 2021",
        "license": "https://www.statcan.gc.ca/en/reference/licence",
        "sources": [dict(id=res["id"], url=res["landing"], retrieved=retrieved,
                         sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                    for path, res in zip((reg_path, cert_path), resources)],
        "series": series,
    }


def load(path=SNAPSHOT):
    data = json.loads(path.read_text(encoding="utf-8"))
    require(data["years"] == YEARS and data["geography"] == "Ontario", "unexpected RAIS coverage")
    require({row["id"]: row["name"] for row in data["series"]} == sources.RAIS_TRADES, "RAIS group labels changed")
    require(len(data["series"]) == len(sources.RAIS_TRADES), "duplicate trade group")
    for group in data["series"]:
        require([row["year"] for row in group["rows"]] == YEARS, "missing or duplicate history rows")
        for row in group["rows"]:
            for key in ("registrations", "certifications"):
                value, why = row[key], row[key + "_why"]
                require((value is None and bool(why)) or type(value) is int and value >= 0 and value % 3 == 0 and why is None,
                        "invalid RAIS count or missing-value reason")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registrations", type=Path, required=True)
    parser.add_argument("--certifications", type=Path, required=True)
    parser.add_argument("--retrieved", required=True)
    parser.add_argument("--out", type=Path, default=SNAPSHOT)
    args = parser.parse_args()
    value = build(args.registrations, args.certifications, args.retrieved)
    args.out.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    load(args.out)


if __name__ == "__main__":
    main()
