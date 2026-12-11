"""Look inside the college and university source files and the built data, when a refresh fails or a figure looks off.
Read-only.

    python scripts/ps_inspect.py sheets FILE [-n 12] [--grep TEXT]
        Each sheet of a workbook: its size, the first rows, and any row containing TEXT. Opens the OSAP files whose
        broken print settings stop openpyxl (same opener as the pipeline).
    python scripts/ps_inspect.py chars [FILE ...]
        Every text cell with characters outside plain ASCII, and what the pipeline's repair makes of it
        (the 2023 OSAP by-program sheets hold French names as UTF-8 read as code page 850). Defaults to the
        OSAP files in the raw cache. "CAN'T REPAIR" means the build will stop on that name.
    python scripts/ps_inspect.py sources
        Every post-secondary source id, its cached file, size and URL; which cached files are missing.
    python scripts/ps_inspect.py inst ID [--json]
        One institution's built record (site/data/post-secondary.json): names, campuses, headcount, and each
        Statistics Canada, OSAP and enrolment-file block with its Ontario figure.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline import config, fetch, postsecondary as ps, sources  # noqa: E402

BUILT = ROOT / "site" / "data" / "post-secondary.json"
RECORDS = ROOT / "site" / "post-secondary" / "institutions.json"
EXPLORE = config.CACHE / "explore"  # files read by the probes (ps_t3010.py, ps_orf.py), never by the build


def _key(name: str) -> str:
    s = re.sub(r"\(formerly [^)]*\)|\s*-\s*including medical and dental\s*$", "", str(name), flags=re.I)
    s = s.replace("&", "and").casefold()
    return re.sub(r"[^a-z0-9À-ɏ]+", " ", s).strip()


def name_index() -> dict[str, str]:
    """Every name the records hold for an institution (display, legal, aliases, each file's spelling, OSAP's
    earlier spellings), normalised -> institution id. For matching a new file's names before it becomes a source."""
    out: dict[str, str] = {}
    for i in json.loads(RECORDS.read_text(encoding="utf-8"))["institutions"]:
        names = [i["name"], i.get("legal_name"), i.get("name_fr"), *(i.get("aliases") or []), *(i.get("osap_also") or []),
                 *((i.get("names") or {}).values())]
        for n in names:
            if n:
                out.setdefault(_key(n), i["id"])
    return out


def match(name: str, index: dict[str, str]) -> str | None:
    return index.get(_key(name))


def explore_download(name: str, url: str) -> Path:
    """Download a probe's file once into pipeline/cache/explore/ (not the build's cache or manifest)."""
    EXPLORE.mkdir(parents=True, exist_ok=True)
    path = EXPLORE / name
    if not path.exists() or path.stat().st_size == 0:
        r = fetch.session().get(url, timeout=600)
        r.raise_for_status()
        path.write_bytes(r.content)
        print(f"downloaded {url} -> {path.relative_to(ROOT)} ({len(r.content):,} B)", file=sys.stderr)
    return path


def cmd_sheets(a) -> None:
    wb = ps._workbook(a.file)
    pat = a.grep.lower() if a.grep else None
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        print(f"## sheet {ws.title!r}: {len(rows)} rows")
        for i, r in enumerate(rows):
            vals = [v for v in r if v is not None]
            if not vals:
                continue
            line = " | ".join(str(v) for v in vals)
            if i < a.n or (pat and pat in line.lower()):
                print(f"{i:>6}  {line[:400]}")
    wb.close()


def cmd_chars(a) -> None:
    files = a.files or sorted(str(p) for p in config.RAW.glob("osap-*.xlsx"))
    for f in files:
        wb = ps._workbook(f)
        seen = set()
        for ws in wb.worksheets:
            for r in ws.iter_rows(values_only=True):
                for v in r:
                    if isinstance(v, str) and v not in seen and re.search(r"[^\x00-\x7f]", v):
                        seen.add(v)
                        try:
                            fixed = ps._unmangle(v, f)
                        except fetch.SchemaChanged:
                            fixed = "CAN'T REPAIR"
                        mark = "" if fixed == v else f"  ->  {fixed}"
                        print(f"{Path(f).name} [{ws.title}]  {v!r}{mark}")
        wb.close()


def cmd_sources(a) -> None:
    for r in ps_resources():
        hits = sorted(config.RAW.glob(f"{r['id']}.*"))
        state = ", ".join(f"{p.name} {p.stat().st_size:,} B" for p in hits) or "NOT CACHED (the next build downloads it)"
        print(f"{r['id']:<42} [{r['dataset']}] {state}\n{'':<42} {r['url'][:160]}")


# The datasets behind the college and university pages (keys of sources.DATASETS).
PS_DATASETS = {"college_enrol", "univ_enrol", "college_kpi", "college_grad_rate", "ougs", "osap_default",
               "statcan_psis_enrol", "statcan_psis_grads", "statcan_ucass", "statcan_earnings", "statcan_tuition", "bps_energy", "college_programs", "statcan_cip"}  # ps_pages is the records file itself


def ps_resources() -> list[dict]:
    return [r for r in sources.all_resources() if r.get("dataset") in PS_DATASETS]


def cmd_inst(a) -> None:
    data = json.loads(BUILT.read_text(encoding="utf-8"))
    inst = next((i for i in data["institutions"] if i["id"] == a.id), None)
    if inst is None:
        ids = [i["id"] for i in data["institutions"] if a.id.split("-")[0] in i["id"]]
        raise SystemExit(f"no institution {a.id!r} in {BUILT}; close: {ids}")
    if a.json:
        print(json.dumps(inst, ensure_ascii=False, indent=1))
        return
    print(f"{inst['name']} ({inst['type']}), legal name {inst.get('legal_name')!r}, aliases {inst.get('aliases')}")
    for c in inst.get("campuses", []):
        hc = (c.get("headcount") or {})
        print(f"  campus {c.get('name')!r} kind={c.get('kind')} headcount={hc.get('n')} counted_with={c.get('counted_with')!r} "
              f"language={c.get('language')!r} pin={'yes' if c.get('lat') else 'no'}")
    for key in ("psis_enrol", "psis_grads", "ucass", "detail", "osap", "kpi", "ougs"):
        v = inst.get(key)
        if v is None:
            print(f"  {key}: none")
            continue
        brief = {k: x for k, x in v.items() if not isinstance(x, (list, dict))} if isinstance(v, dict) else v
        print(f"  {key}: {json.dumps(brief, ensure_ascii=False)[:600]}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sheets"); s.add_argument("file"); s.add_argument("-n", type=int, default=12); s.add_argument("--grep")
    s = sub.add_parser("chars"); s.add_argument("files", nargs="*")
    sub.add_parser("sources")
    s = sub.add_parser("inst"); s.add_argument("id"); s.add_argument("--json", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    {"sheets": cmd_sheets, "chars": cmd_chars, "sources": cmd_sources, "inst": cmd_inst}[a.cmd](a)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
