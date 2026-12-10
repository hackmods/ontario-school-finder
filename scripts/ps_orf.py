"""Probe: Ontario Research Fund awards by lead institution (data.ontario.ca "Ontario Research Funding – Summary
(current)", Open Government Licence – Ontario). Not a site source yet: this reads the file, matches each lead
institution to the college and university records, and prints what a page could say, with the checks a source
would need. It writes nothing but its download.

    python scripts/ps_orf.py                    # every matched institution: projects, Ontario commitment, years
    python scripts/ps_orf.py --inst ontario-tech-university
    python scripts/ps_orf.py --unmatched        # lead institutions the records don't know (hospitals, institutes...)
    python scripts/ps_orf.py --fresh            # download again

What was learned on 2026-12-09: one row per project, July 2018 to January 2026; names vary (trailing spaces,
"Toronto Metropolitan University (formerly Ryerson University)", full legal names, "University Of Toronto"), so
matching goes through every name the records hold. Commitments are the Province's share, not the project's cost.
"""
from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from pipeline import fetch, postsecondary as ps  # noqa: E402
from ps_inspect import EXPLORE, explore_download, match, name_index  # noqa: E402

PACKAGE = "https://data.ontario.ca/api/3/action/package_show?id=ontario-research-funding-summary-current"
COLS = ["Program", "Project Number", "Project Title", "Lead Research Institution", "Institution Type",
        "Approval Date", "Fiscal Year", "Ontario Commitment", "Total Project Costs"]


def english_xlsx_url() -> str:
    res = fetch.session().get(PACKAGE, timeout=60).json()["result"]["resources"]
    hits = [r["url"] for r in res if r["url"].lower().endswith("_en.xlsx")]
    if len(hits) != 1:
        raise SystemExit(f"expected one English .xlsx in the package, found {[r['url'] for r in res]}")
    return hits[0]


def load(fresh: bool) -> list[dict]:
    path = EXPLORE / "orf-current-en.xlsx"
    if fresh and path.exists():
        path.unlink()
    path = explore_download(path.name, english_xlsx_url()) if not path.exists() else path
    wb = ps._workbook(path)
    sheet = next(ws for ws in wb.worksheets if ws.title != "Legend")
    rows = list(sheet.iter_rows(values_only=True))
    head = [str(h or "").strip() for h in rows[0]]
    missing = [c for c in COLS if c not in head]
    if missing:
        raise SystemExit(f"sheet {sheet.title!r}: columns changed, missing {missing}; found {head}")
    print(f"sheet {sheet.title!r}: {len(rows) - 1} projects", file=sys.stderr)
    return [dict(zip(head, r)) for r in rows[1:] if any(v is not None for v in r)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--inst", help="one institution id: list its projects")
    ap.add_argument("--unmatched", action="store_true")
    ap.add_argument("--fresh", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    rows = load(a.fresh)
    index = name_index()
    by = defaultdict(list)
    unmatched = defaultdict(int)
    problems = []
    for r in rows:
        lead = str(r["Lead Research Institution"] or "").strip()
        iid = match(lead, index)
        if iid is None:
            unmatched[(lead, str(r["Institution Type"] or "").strip())] += 1
            continue
        by[iid].append(r)
        c = r["Ontario Commitment"]
        if not isinstance(c, (int, float)) or c < 0:
            problems.append(f"{r['Project Number']}: Ontario commitment {c!r}")
        d = r["Approval Date"]
        if isinstance(d, datetime) and d.date() > date.today():
            problems.append(f"{r['Project Number']}: approval date in the future {d:%Y-%m-%d}")

    if a.unmatched:
        for (lead, kind), n in sorted(unmatched.items(), key=lambda kv: (kv[0][1], kv[0][0])):
            print(f"{n:>5}  {kind:<20} {lead}")
        return 0
    if a.inst:
        for r in sorted(by.get(a.inst, []), key=lambda r: str(r["Approval Date"])):
            print(f"{str(r['Approval Date'])[:10]}  {r['Ontario Commitment']:>14,.0f}  {r['Program']} | {r['Project Title']}")
        return 0
    print(f"{'institution':<40} {'projects':>8} {'Ontario commitment':>20}  approved")
    for iid, rs in sorted(by.items(), key=lambda kv: kv[0]):
        total = sum(r["Ontario Commitment"] for r in rs if isinstance(r["Ontario Commitment"], (int, float)))
        dates = sorted(str(r["Approval Date"])[:10] for r in rs if r["Approval Date"])
        print(f"{iid:<40} {len(rs):>8} {total:>20,.0f}  {dates[0]} to {dates[-1]}")
    print(f"\n{sum(unmatched.values())} projects led by {len(unmatched)} institutions not in the records (--unmatched lists them)")
    for p in problems:
        print("CHECK:", p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
