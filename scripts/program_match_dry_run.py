"""Dry run of AP / IB matching (pipeline/programs.py) against the last build's school data, without a rebuild.

    python scripts/program_match_dry_run.py            IB Schools of Ontario rows (fetched or cached)
    python scripts/program_match_dry_run.py ap         also the AP Course Ledger snapshot named in AP_RESOURCE
    python scripts/program_match_dry_run.py ap -v      also list every match, to check them by eye

Prints each row that matched no school or two, with its candidates, so it can be settled in
pipeline/programs/overrides.json before the real build. Needs site/data from an earlier build. Run it as a file
(never piped into "python -" on Windows: that hangs).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import loaders, programs, sources  # noqa: E402


def main() -> int:
    schools = [json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "site" / "data" / "schools").glob("*.json")]
    if not schools:
        print("no site/data/schools: run the pipeline once first")
        return 1
    m = programs.Matcher(programs.candidates(schools, programs.load_private()))
    overrides = programs.load_overrides()
    sets = [("ib", loaders.load_ibso(sources.IBSO_RESOURCE)["rows"])]
    if "ap" in sys.argv[1:]:
        sets.append(("ap", loaders.load_ap_ledger(sources.AP_RESOURCE)["rows"]))
    unresolved = 0
    for key, rows in sets:
        r = programs.match_rows(key, rows, m, overrides)
        unresolved += len(r["unresolved"])
        print(f"== {key}: {len(rows)} rows, matched {len(r['matched'])} {r['how']}, unresolved {len(r['unresolved'])}, set aside {r['ignored']}")
        for u in r["unresolved"]:
            row = u["row"]
            cands = [f"{c} {m.by_id[c]['name']} ({m.by_id[c]['city']})" for c in u["candidates"][:4]]
            print(f"  ? {key}|{row['name']}|{row.get('city') or ''}  [{row.get('address')}, {row.get('postal')}] {u['why']} {cands}")
        if "-v" in sys.argv[1:]:
            for i, row in sorted(r["matched"].items(), key=lambda kv: kv[1]["name"]):
                print(f"  = {row['name']} ({row.get('city')}) -> {i} {m.by_id[i]['name']} ({m.by_id[i]['city']}) by {row['match']}")
    return 1 if unresolved else 0


if __name__ == "__main__":
    sys.exit(main())
