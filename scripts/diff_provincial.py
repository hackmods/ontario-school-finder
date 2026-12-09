"""Compare two builds of site/data and show that only First Nation schools were added: every provincial figure,
median, nearest-school area and board area is unchanged, and nearby lists and postal-area lists only gained First
Nation schools.

    python scripts/diff_provincial.py <old site/data> [<new site/data>]

Exit status 1 when anything provincial changed. Fields the First Nation build is allowed to touch are listed in
ALLOWED; anything else that differs is printed.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FN = "first-nation"


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def gained_only(old: list, new: list, fn_ids: set[str], key=lambda x: x) -> str | None:
    """None when `new` is `old` with First Nation entries inserted (order of the old entries kept, the list may be
    cut at the same length where a closer First Nation school pushed the last one out)."""
    kept = [x for x in new if key(x) not in fn_ids]
    added = [key(x) for x in new if key(x) in fn_ids]
    if not added:
        return None if old == new else "changed without a First Nation school added"
    if kept != old[: len(kept)]:
        return "provincial entries changed, not only First Nation ones added"
    return None


def main() -> int:
    old_dir = Path(sys.argv[1])
    new_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "site" / "data"
    problems: list[str] = []
    fn_ids = {p.stem for p in (new_dir / "schools").glob("*.json") if load(p)["system"] == FN}
    # 1. every provincial school file: identical except nearby lists, which may only gain First Nation schools
    n = 0
    for p in sorted((old_dir / "schools").glob("*.json")):
        o = load(p)
        q = new_dir / "schools" / p.name
        if o["system"] == FN or o["bsid"] in fn_ids:
            continue
        if not q.exists():
            problems.append(f"school {o['bsid']}: missing from the new build")
            continue
        nw = load(q)
        n += 1
        for k in sorted(set(o) | set(nw)):
            if o.get(k) == nw.get(k):
                continue
            if k == "nearby":
                why = gained_only(o[k], nw[k], fn_ids, key=lambda x: x["bsid"])
                if why:
                    problems.append(f"school {o['bsid']}: nearby {why}")
            else:
                problems.append(f"school {o['bsid']}: field {k!r} changed")
    # 2. postal-area files: school lists may only gain First Nation schools; everything else identical
    for p in sorted((old_dir / "fsa").glob("*.json")):
        o, nw = load(p), load(new_dir / "fsa" / p.name)
        for k in sorted(set(o) | set(nw)):
            if o.get(k) == nw.get(k):
                continue
            if k in ("in", "near") and isinstance(o.get(k), list):
                extra = [b for b in nw[k] if b not in o[k]]
                if [b for b in nw[k] if b not in fn_ids] != o[k] or not set(extra) <= fn_ids:
                    problems.append(f"fsa {p.stem}: {k} changed beyond adding First Nation schools")
            else:
                problems.append(f"fsa {p.stem}: field {k!r} changed")
    # 3. boards, medians and every map layer the four systems use: byte-for-byte the same data
    for rel in ["context-medians.json", "boards-context.json"]:
        if (old_dir / rel).exists() and load(old_dir / rel) != load(new_dir / rel):
            problems.append(f"{rel} changed")
    for p in sorted((old_dir / "boards").glob("*.json")):
        if load(p) != load(new_dir / "boards" / p.name):
            problems.append(f"board {p.stem} changed")
    for p in sorted((old_dir / "geo").glob("*.geojson")):
        if load(p) != load(new_dir / "geo" / p.name):
            problems.append(f"map layer {p.name} changed")
    old_meta, new_meta = load(old_dir / "meta.json"), load(new_dir / "meta.json")
    for k in ("province_medians", "eqao_years", "layers", "official_boundaries"):
        if old_meta.get(k) != new_meta.get(k):
            problems.append(f"meta.{k} changed")
    # an old build from before First Nation schools has no "provincial" count: its "schools" is the provincial count
    old_n = old_meta["counts"].get("provincial", old_meta["counts"]["schools"])
    new_n = new_meta["counts"].get("provincial", new_meta["counts"]["schools"])
    if new_n != old_n:
        problems.append(f"provincial school count {old_n} -> {new_n}")
    print(f"{n} provincial schools compared, {len(fn_ids)} First Nation schools added")
    for x in problems[:60]:
        print("  " + x)
    if len(problems) > 60:
        print(f"  ... and {len(problems) - 60} more")
    print("provincial data unchanged" if not problems else f"{len(problems)} provincial differences")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
