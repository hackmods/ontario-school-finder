"""check.sh step 5: /methodology/ must list every source from the brief's table that was used,
with its licence and retrieval date (and say why the others were skipped)."""
import html
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent


def registry(directory, name):
    return json.loads((root / "site" / directory / name).read_text(encoding="utf-8"))


# The static generator adds independently refreshed datasets to the pipeline registry.
# Verify the published superset without allowing a dropped pipeline record to go unnoticed.
meta = registry("dist/data", "meta.json")
sources = registry("dist/data", "sources.json")
for name, original, published in (
    ("dataset", registry("data", "meta.json")["datasets"], meta["datasets"]),
    ("source", registry("data", "sources.json"), sources),
):
    for key, record in original.items():
        if published.get(key) != record:
            sys.exit(f"check_methodology: missing or altered pipeline {name} {key}")
for key in ("esdc_wages", "esdc_outlook", "esdc_cops", "statcan_field_occupation",
            "indigenous_in_demand", "career_college_kpi"):
    if meta["datasets"].get(key, {}).get("status") != "used":
        sys.exit(f"check_methodology: missing supplementary dataset {key}")
page = (root / "site" / "dist" / "methodology" / "index.html").read_text(encoding="utf-8")
table = page[page.index('id="sources"'):]
# since the audit (#62) each dataset is a card (<li class="ds" id="dataset-<key>">) with its files nested inside, so a
# card's text runs from its anchor to the next card's anchor; keys can hold digits (reg_261_19)
marks = [(m.group(1), m.start()) for m in re.finditer(r'id="dataset-([a-z0-9_]+)"', table)]
ends = [start for _, start in marks[1:]] + [len(table)]
by_key = {k: html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", table[start:end]))) for (k, start), end in zip(marks, ends)}
if not by_key:
    sys.exit("check_methodology: no dataset cards found on /methodology/ (did the markup change again?)")

ok = True
for key, d in sorted(meta["datasets"].items(), key=lambda kv: kv[1]["brief_no"]):
    row = by_key.get(key)
    problems = []
    if row is None:
        problems.append("not listed")
    else:
        if d["title"] not in row:
            problems.append("title missing")
        if d["licence"].split(" (")[0] not in row:
            problems.append("licence missing")
        if d["status"] == "used":
            dates = [s["retrieved"] for s in sources.values() if s["dataset"] == key and s["retrieved"]]
            if not dates or max(dates) not in row:
                problems.append("retrieval date missing")
        elif "Skipped" not in row and "Later" not in row:
            problems.append("status missing")
    ok &= not problems
    print(f"#{d['brief_no']:>2} {d['status']:8s} {d['title'][:60]:60s} {'ok' if not problems else ', '.join(problems)}")
sys.exit(0 if ok else 1)
