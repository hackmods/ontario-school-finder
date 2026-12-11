"""Delete cached college and university source files so the next pipeline build downloads them again.

The pipeline downloads each file once and keeps it in pipeline/cache/raw. Some sources keep the same address when
they publish a new year (the Statistics Canada filtered downloads ask for "the latest year"), so a refresh needs
the cached copy gone. Nothing else in the cache is touched; the geocode cache is never touched.

    python scripts/ps_clear_cache.py statcan         # Statistics Canada tables (each November)
    python scripts/ps_clear_cache.py osap            # OSAP default and RAP files (each spring)
    python scripts/ps_clear_cache.py enrolment kpi ougs energy
    python scripts/ps_clear_cache.py all
    python scripts/ps_clear_cache.py statcan --dry-run

Then rebuild: python -m pipeline.build && python site/generate.py
(`python -m pipeline.build --refresh` instead asks every publisher whether its file changed, for the whole site.)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from pipeline import config  # noqa: E402
from ps_inspect import ps_resources  # noqa: E402

GROUPS = {
    "statcan": {"statcan_psis_enrol", "statcan_psis_grads", "statcan_ucass", "statcan_earnings", "statcan_tuition"},
    "osap": {"osap_default"},
    "enrolment": {"college_enrol", "univ_enrol"},
    "kpi": {"college_kpi", "college_grad_rate"},
    "ougs": {"ougs"},
    "programs": {"college_programs", "statcan_cip"},
    "energy": {"bps_energy"},
}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("groups", nargs="+", choices=[*GROUPS, "all"])
    ap.add_argument("--dry-run", action="store_true", help="list the files without deleting them")
    a = ap.parse_args()
    want = set().union(*GROUPS.values()) if "all" in a.groups else set().union(*(GROUPS[g] for g in a.groups))
    n = 0
    for r in ps_resources():
        if r["dataset"] not in want:
            continue
        for p in sorted([*config.RAW.glob(f"{r['id']}.*"), *config.RAW.glob(f"{r['id']}-fr.*")]):  # -fr: the French file read with it (CIP titles)
            print(("would delete " if a.dry_run else "deleted ") + str(p.relative_to(ROOT)))
            if not a.dry_run:
                p.unlink()
            n += 1
    print(f"{n} file(s){' to delete' if a.dry_run else ' deleted'}; the next build downloads them again.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
