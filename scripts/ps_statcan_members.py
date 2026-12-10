"""Check the Statistics Canada tables the college and university pages read (sources.STATCAN_PS_RESOURCES) against
each table's current metadata, before a refresh or when the build says a label is unknown.

For each table it prints the latest reference period and release time, then the institution members:
  - every Ontario institution in the table, its member id, and whether the records know it
    (names.psis / names.ucass in site/post-secondary/institutions.json, or ignore.statcan);
  - member ids requested in sources.py that no longer exist, or now hold another institution;
  - institutions the records name that the table no longer has under that name;
  - the member list to paste into sources.py when anything changed.
It never edits a file. Member ids differ from table to table (Hearst is 260 in 37-10-0277 and 261 in 37-10-0233).

    python scripts/ps_statcan_members.py            # fetch metadata (cached in pipeline/cache/statcan-meta/)
    python scripts/ps_statcan_members.py --fresh    # ignore the cached metadata
    python scripts/ps_statcan_members.py --all      # also list every member of the institution dimension

Metadata comes from Statistics Canada's Web Data Service (getCubeMetadata), Statistics Canada Open Licence.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline import config, fetch, sources  # noqa: E402

WDS = "https://www150.statcan.gc.ca/t1/wds/rest/getCubeMetadata"
META_DIR = config.CACHE / "statcan-meta"
RECORDS = ROOT / "site" / "post-secondary" / "institutions.json"


def metadata(pid8: str, fresh: bool) -> dict:
    """getCubeMetadata for an 8-digit product id, cached as JSON."""
    META_DIR.mkdir(parents=True, exist_ok=True)
    path = META_DIR / f"{pid8}.json"
    if path.exists() and not fresh:
        return json.loads(path.read_text(encoding="utf-8"))
    r = fetch.session().post(WDS, json=[{"productId": int(pid8)}], timeout=120)
    r.raise_for_status()
    body = r.json()
    if not body or body[0].get("status") != "SUCCESS":
        raise SystemExit(f"{pid8}: getCubeMetadata answered {str(body)[:300]}")
    obj = body[0]["object"]
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    return obj


def label(name: str) -> str:
    return re.sub(r", Ontario$", "", name)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--fresh", action="store_true", help="fetch the metadata again instead of using the cached copy")
    ap.add_argument("--all", action="store_true", help="list every member of the institution dimension")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    records = json.loads(RECORDS.read_text(encoding="utf-8"))
    ignored = {x["name"] for x in (records.get("ignore") or {}).get("statcan", [])}
    changed = False
    for res in sources.STATCAN_PS_RESOURCES:
        pid8 = res["pid"][:8]
        meta = metadata(pid8, args.fresh)
        key = "ucass" if res["key"] == "ucass" else "psis"
        known = {(i.get("names") or {}).get(key): i["id"] for i in records["institutions"] if (i.get("names") or {}).get(key)}
        dim_i = res["label_dim"]
        dim = meta["dimension"][dim_i]
        members = {m["memberId"]: m for m in dim["member"]}
        requested = _requested(res["url"])[dim_i]
        print(f"\n== {res['id']} (table {pid8}): {meta['cubeTitleEn']}")
        print(f"   latest period {meta['cubeEndDate']}, released {meta['releaseTime']}; sources.py says year {res['year']!r}")
        print(f"   institution dimension {dim_i + 1}: {dim['dimensionNameEn']} ({len(members)} members)")

        if res.get("ontario"):  # PSIS: Ontario's institutions are the children of the Ontario member
            ontario = [m for m in dim["member"] if m["memberId"] == res["ontario"] or m.get("parentMemberId") == res["ontario"]]
        else:  # FT-UCASS has no hierarchy: take the requested ids plus any member whose name the records know
            ontario = [m for m in dim["member"] if m["memberId"] in requested or label(m["memberNameEn"]) in known
                       or label(m["memberNameEn"]) in ignored]
        want = sorted(m["memberId"] for m in ontario)

        for m in sorted(ontario, key=lambda m: m["memberId"]):
            name = label(m["memberNameEn"])
            who = ("Ontario" if m["memberId"] == res.get("ontario") else known.get(name)
                   or ("ignore.statcan" if name in ignored or name.endswith(" - Excluding medical and dental") else None))
            flag = "" if who else "   <-- NOT IN THE RECORDS: add names." + key + " or an ignore.statcan entry"
            print(f"   {m['memberId']:>4}  {name:<75} {who or ''}{flag}")

        gone = [i for i in requested if i not in members]
        if gone:
            print(f"   requested ids that no longer exist: {gone}")
        missing = sorted(n for n in known if n not in {label(m['memberNameEn']) for m in dim['member']})
        if missing:
            print(f"   records name these, the table doesn't (renamed?): {missing}")
        if sorted(requested) != want:
            changed = True
            print(f"   requested ids differ from the table's Ontario members:\n     now:  {sorted(requested)}\n     want: {want}")
        if not res.get("ontario") and want:  # no province grouping: show the neighbours so a new Ontario row is seen
            for i in (want[0] - 1, want[-1] + 1):
                if i in members:
                    print(f"   neighbour (is it in Ontario?): {i:>4}  {members[i]['memberNameEn']}")
        if args.all:
            for m in dim["member"]:
                print(f"     all: {m['memberId']:>4} parent={m.get('parentMemberId')} {m['memberNameEn']}")
    changed = earnings(args.fresh) or changed
    changed = tuition(args.fresh) or changed
    print("\nNothing to change in sources.py." if not changed else
          "\nUpdate the member lists in sources.STATCAN_PS_RESOURCES, then delete the statcan-*.csv files"
          " (scripts/ps_clear_cache.py statcan) and rebuild.")
    return 1 if changed else 0


def earnings(fresh: bool) -> bool:
    """The earnings tables (sources.STATCAN_EARNINGS_RESOURCES): is a newer graduating class out, and do the qualification and
    field-of-study member ids in sources.py (EARNINGS_QUALS, EARNINGS_FIELDS) still name the same things? True when sources.py needs a change."""
    bad = False
    for res in sources.STATCAN_EARNINGS_RESOURCES:
        pid8 = res["pid"][:8]
        meta = metadata(pid8, fresh)
        dims = {d["dimensionNameEn"]: {m["memberId"]: m for m in d["member"]} for d in meta["dimension"]}
        print(f"\n== {res['id']} (table {pid8}): {meta['cubeTitleEn'][:110]}")
        print(f"   latest graduating class {meta['cubeEndDate'][:4]}, released {meta['releaseTime']}; sources.py says {res['year']!r}, published {res['published']}")
        quals = dims["Educational qualification"]
        for mid, name in sources.EARNINGS_QUALS.items():
            if mid not in quals or quals[mid]["memberNameEn"] != name:
                bad = True
                print(f"   qualification {mid}: sources.py says {name!r}, the table has {quals.get(mid, {}).get('memberNameEn')!r}")
        for mid in quals:
            if mid != 1 and mid not in sources.EARNINGS_QUALS:
                bad = True
                print(f"   qualification {mid} ({quals[mid]['memberNameEn']!r}) is new: add it to EARNINGS_QUALS")
        fields = dims["Field of study"]
        for code, (mid, name) in sources.EARNINGS_FIELDS.items():
            m = fields.get(mid)
            if not m or m["memberNameEn"] != name or str(m.get("classificationCode")).zfill(2) != code or m.get("parentMemberId") == 1:
                bad = True
                print(f"   CIP series {code}: sources.py says member {mid} {name!r}, the table has {m and (m['memberNameEn'], m.get('classificationCode'))}")
        known = {mid for mid, _n in sources.EARNINGS_FIELDS.values()}
        for mid, m in fields.items():
            if m.get("parentMemberId") not in (None, 1) and mid not in known and str(m.get("classificationCode")).isdigit():
                print(f"   (a CIP series this site does not read: {mid} {m['memberNameEn']!r}, code {m.get('classificationCode')})")
    return bad


def tuition(fresh: bool) -> bool:
    """The tuition tables (sources.STATCAN_TUITION_RESOURCES): is a newer academic year out, is it still preliminary, and do the
    member ids in sources.py still name the same levels and fields? True when sources.py needs a change."""
    bad = False
    for res in sources.STATCAN_TUITION_RESOURCES:
        pid8 = res["pid"][:8]
        meta = metadata(pid8, fresh)
        dim = next(d for d in meta["dimension"] if d["dimensionNameEn"] == res["dims"][0])
        members = {m["memberId"]: m["memberNameEn"].strip() for m in dim["member"]}
        print(f"\n== {res['id']} (table {pid8}): {meta['cubeTitleEn'][:110]}")
        print(f"   latest academic year starts {meta['cubeEndDate'][:4]}, released {meta['releaseTime']}; sources.py says {res['year']!r}, published {res['published']}")
        for note in meta.get("footnote") or []:
            if "preliminary" in note["footnotesEn"] or "weighted" in note["footnotesEn"]:
                print(f"   note: {note['footnotesEn'][:230]}")
        if str(int(meta["cubeEndDate"][:4])) != res["year"][:4]:
            bad = True
            print(f"   a newer academic year is out: check TUITION_PRELIMINARY and every `year` in STATCAN_TUITION_RESOURCES")
        for mid, name in res["members"].items():
            if members.get(mid) != name:
                bad = True
                print(f"   member {mid}: sources.py says {name!r}, the table has {members.get(mid)!r}")
        for mid, name in members.items():
            if mid not in res["members"]:
                bad = True
                print(f"   member {mid} ({name!r}) is new: add it to the member list in sources.py")
    return bad


def _requested(url: str) -> list[list[int]]:
    from urllib.parse import parse_qs, urlsplit
    return json.loads(parse_qs(urlsplit(url).query)["selectedMembers"][0])


if __name__ == "__main__":
    raise SystemExit(main())
