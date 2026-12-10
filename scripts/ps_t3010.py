"""Probe: universities' charity returns (CRA "List of charities", T3010 data, Open Government Licence – Canada).
Not a site source yet. This prints each university's revenue lines for the fiscal periods in one release, plus
flags for the problems a source would have to handle. It writes nothing but its downloads.

    python scripts/ps_t3010.py                  # the 2025 release
    python scripts/ps_t3010.py --release 2024
    python scripts/ps_t3010.py --bn 859248049RR0001

Business numbers below were found by searching the CRA list on 2026-12-09; the script prints the legal name the
identification file gives for each, so a wrong number shows. Line numbers are the T3010's (data dictionary:
"open-data-data-dictionary-v2.0_eng.pdf" in each release):
  4500 receipted gifts, 4510 gifts from other charities, 4530 other gifts, 4540 federal, 4550 provincial,
  4560 municipal revenue, 4700 total revenue, 5100 total expenditures;
  Schedule 3: 300 permanent full-time positions, 370 part-time employees, 390 total compensation.

What was found on 2026-12-09 (why it is not on the site yet): Algoma's receipted gifts were $259M of $304M
revenue (2024 release; $235M of $272M in 2025) and its federal revenue is above provincial; UOF's federal and
provincial lines look swapped; Windsor's period ending 2025-04-30 repeats its 2024 figures (--release all); fiscal
years end on different dates (Ontario Tech 31 March, OCAD 31 May, most 30 April).
"""
from __future__ import annotations

import argparse
import csv
import io
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from pipeline import fetch  # noqa: E402
from ps_inspect import explore_download  # noqa: E402

RELEASES = {"2025": "4b60228a-2b78-45d3-8e05-f7150b8fe8d8", "2024": "80c00cdb-1358-415c-bb8b-0de7f12675b8"}
PACKAGE = "https://open.canada.ca/data/api/3/action/package_show?id={}"
FILES = {"ident": "ident_", "fin": "financial_d_and_schedule_6_", "comp": "schedule_3_compensation_"}

BNS = {  # business number -> institution id in site/post-secondary/institutions.json
    "826630865RR0001": "algoma-university", "118819531RR0001": "brock-university", "118838937RR0001": "carleton-university",
    "108161829RR0001": "university-of-guelph", "123504821RR0001": "universite-de-hearst", "119002681RR0001": "lakehead-university",
    "119009686RR0001": "laurentian-university", "119035988RR0001": "mcmaster-university", "119058154RR0001": "nipissing-university",
    "864660352RR0001": "nosm-university", "107797250RR0001": "ocad-university", "859248049RR0001": "ontario-tech-university",
    "119278877RR0001": "university-of-ottawa", "107868705RR0001": "queens-university", "119130383RR0001": "toronto-metropolitan-university",
    "108162330RR0001": "university-of-toronto", "119268928RR0001": "trent-university", "735923286RR0001": "universite-de-l-ontario-francais",
    "119260685RR0001": "university-of-waterloo", "108162587RR0001": "western-university", "108208786RR0002": "wilfrid-laurier-university",
    "108162611RR0001": "university-of-windsor", "119306736RR0001": "york-university",
}
FIN = ["4500", "4510", "4530", "4540", "4550", "4560", "4700", "5100"]
COMP = ["300", "370", "390"]


def files(release: str) -> dict[str, Path]:
    pkg = fetch.session().get(PACKAGE.format(RELEASES[release]), timeout=60).json()["result"]
    out = {}
    for key, stem in FILES.items():
        hits = [r["url"] for r in pkg["resources"] if r["url"].rsplit("/", 1)[-1].startswith(stem) and r["url"].endswith(".csv")]
        if len(hits) != 1:
            raise SystemExit(f"{release}: expected one {stem}*.csv, found {hits}")
        url = hits[0] if hits[0].startswith("http") else "https://open.canada.ca" + hits[0]
        out[key] = explore_download(f"t3010-{release}-{key}.csv", url)
    return out


def rows(path: Path, bns: set[str]) -> dict[str, list[dict]]:
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:  # older releases
        text = raw.decode("cp1252", errors="replace")
    out = defaultdict(list)
    for r in csv.DictReader(io.StringIO(text)):
        r = {k.strip(): (v or "").strip() for k, v in r.items() if k}
        if r.get("BN") in bns:
            out[r["BN"]].append(r)
    return out


def num(v: str) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--release", default="2025", choices=[*sorted(RELEASES), "all"],
                    help="one release, or all of them (shows a period repeated from one release to the next)")
    ap.add_argument("--bn", help="one business number")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    bns = {a.bn} if a.bn else set(BNS)
    ident, fin, comp = defaultdict(list), defaultdict(list), defaultdict(list)
    for rel in (sorted(RELEASES) if a.release == "all" else [a.release]):
        f = files(rel)
        for target, key in ((ident, "ident"), (fin, "fin"), (comp, "comp")):
            for bn, rs in rows(f[key], bns).items():
                target[bn] += [{**r, "release": rel} for r in rs]
    for bn in sorted(bns, key=lambda b: BNS.get(b, b)):
        legal = (ident.get(bn) or [{}])[0].get("Legal Name", "NOT IN THE IDENTIFICATION FILE")
        print(f"\n{BNS.get(bn, '?')}  {bn}  {legal}")
        periods = sorted(fin.get(bn, []), key=lambda r: (r.get("FPE", ""), r["release"]))
        if not periods:
            print("   no financial rows in this release")
        seen = {}
        for r in periods:
            c = next((x for x in comp.get(bn, []) if x.get("FPE") == r.get("FPE") and x["release"] == r["release"]), {})
            vals = {k: num(r.get(k)) for k in FIN}
            print(f"   {r['release']} release, FPE {r.get('FPE')}  section {r.get('Section Used')}  " +
                  "  ".join(f"{k}={vals[k]:,.0f}" if vals[k] is not None else f"{k}=-" for k in FIN) +
                  "  | " + "  ".join(f"{k}={c.get(k) or '-'}" for k in COMP))
            flags = []
            rev, gifts = vals["4700"], vals["4500"]
            if rev and gifts and gifts > 0.5 * rev:
                flags.append("receipted gifts are more than half of total revenue")
            if (vals["4540"] or 0) > (vals["4550"] or 0) > 0:
                flags.append("federal revenue above provincial (swapped lines?)")
            sig = tuple(vals.values())
            if sig in seen and seen[sig][1] != r.get("FPE") and any(sig):
                flags.append(f"same figures as FPE {seen[sig][1]} ({seen[sig][0]} release)")
            seen.setdefault(sig, (r["release"], r.get("FPE")))
            for fl in flags:
                print(f"      CHECK: {fl}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
