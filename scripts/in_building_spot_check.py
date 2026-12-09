"""Print a random sample of child care and EarlyON sites matched to a school building by the street rule, to read by eye.

    .venv/Scripts/python scripts/in_building_spot_check.py             20 child care + 20 EarlyON street-rule matches
    .venv/Scripts/python scripts/in_building_spot_check.py 40 --seed 3   a different, larger sample

pipeline/build.in_school_building counts a site as in the school when it has the same postal code and street number,
or the same street number, street and city. The second rule is the one that can go wrong, so this lists matches
whose postal code differs from the school's: each line shows the school, then the site. A wrong match (a different
building on the same street number) means the rule needs tightening. Reads site/data from the last build; no rebuild.
Run it as a file (never piped into "python -" on Windows: that hangs).
"""
import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("n", nargs="?", type=int, default=20)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    files = list((ROOT / "site" / "data" / "schools").glob("*.json"))
    if not files:
        print("no site/data/schools: run the pipeline once first")
        return 1
    found = {"child care": [], "EarlyON": []}
    for p in files:
        s = json.loads(p.read_text(encoding="utf-8"))
        pc = (s.get("postal_code") or "").replace(" ", "")
        sites = [("child care", c) for c in (s.get("childcare") or {}).get("at_address", [])]
        sites += [("EarlyON", c) for c in s.get("earlyon_at_address") or []]
        for kind, c in sites:
            if (c.get("postal_code") or "").replace(" ", "") != pc:
                found[kind].append((s, c))
    rng = random.Random(args.seed)
    for kind, rows in found.items():
        print(f"{kind}: {len(rows)} street-rule matches; sample of {min(args.n, len(rows))}")
        for s, c in rng.sample(rows, min(args.n, len(rows))):
            print(f"  {s['bsid']} {s['name']} | {s.get('address')}, {s.get('city')} {s.get('postal_code')}")
            print(f"      -> {c['name']} | {c.get('address')}, {c.get('city')} {c.get('postal_code')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
