"""The intake finder: every status colleges publish for a start date, and what this site has for each school that has none here."""
from collections import defaultdict
from datetime import date, datetime

import i18n
import ps_status
from i18n import _
from pipeline import college_status
from pipeline.ps_discovery import discoverable
from shsm import alpha

# Why a college has no statuses here (docs/DECISIONS.md, December 21, 2026). Take a college out once it has a file in
# site/post-secondary/college-status/. The build stops when a college has neither a file nor a reason.
NO_STATUS = {
    "cambrian-college": "none", "college-boreal": "none", "georgian-college": "none", "loyalist-college": "none",
    "northern-college": "none", "sault-college": "none", "st-lawrence-college": "none",
    "lambton-college": "no-year",
    "canadore-college": "refused", "confederation-college": "refused", "george-brown-college": "refused", "humber-college": "refused",
    "seneca-polytechnic": "elsewhere", "la-cite-collegiale": "elsewhere",
    "centennial-college": "terms",
}


def _reason(cid: str) -> str:
    return {"none": _("We found no status for Canadian applicants on the pages we checked"),
            "no-year": _("It lists start months without a year"),
            "refused": _("Its website does not allow automated reading"),
            "elsewhere": _("Its statuses load from another company’s service, which we don’t copy"),
            "terms": _("Its terms do not allow automated copying"),
            "link": _("Shown as a link only")}[NO_STATUS.get(cid, "link")]


def index(site) -> dict:
    """data/college-intakes-index.json: one row for each page a college has for a program it lists with a status, A to Z, under the
    college's own name. A row's lines are [start month or "", [places in ps_status.ORDER], campuses]. A college that names no
    credential takes the one of the approval its program surely fits; without that, the row says none."""
    order = site.cprog["source"]["credential_order"]
    colleges, rows = [], []
    for cid in sorted(site.college_status, key=lambda i: alpha(site.ps[i]["name"])):
        d, inst = site.college_status[cid], site.ps[cid]
        own = {id(r): aid for aid, found in d["by_approval"].items() for r in found}
        cities = sorted({c["city"] for c in inst["campuses"] if discoverable(c) and c.get("city")}, key=alpha)
        colleges.append({"id": cid, "n": inst["name"], **({"nf": inst["name_fr"]} if inst.get("name_fr") else {}), "c": cities, "read": d["read"]})
        approved = {p["approval_id"]: p["credential"] for p in site.cprog["colleges"][cid]}
        groups = defaultdict(list)
        for r in d["rows"]:
            groups[r["name"], r["credential"], r["url"]].append(r)
        for (name, raw, url), found in groups.items():
            by_campus = defaultdict(set)
            for r in found:
                by_campus[r["term"] or "", r["campus"] or ""].add(ps_status.ORDER.index(r["status"]))
            lines = defaultdict(set)  # campuses with the same status for a date share a line
            for (term, campus), statuses in by_campus.items():
                lines[term, tuple(sorted(statuses))].add(campus)
            approval = next((own[id(r)] for r in found if id(r) in own), None)
            label = college_status.credential(raw) if raw else approved.get(approval)
            rows.append([len(colleges) - 1, name, order.index(label) if label in order else None, None if label in order else raw, url,
                         [[term, list(statuses), sorted(c for c in campuses if c)] for (term, statuses), campuses in sorted(lines.items(), key=lambda kv: (kv[0][0] or "9", kv[0][1]))],
                         approval])
    rows.sort(key=lambda r: (alpha(r[1]), r[0], r[2] if r[2] is not None else 99, r[3] or "", r[4]))
    return {"colleges": colleges, "creds": site.ps_credentials(), "rows": rows}


def everyone(site) -> list[str]:
    """The colleges that show one status for Canadian and international applicants."""
    return sorted((site.ps_name(site.ps[cid]) for cid, d in site.college_status.items() if d["applicants"] == "all"), key=alpha)


ALSO = {"laurentian-university": "Université Laurentienne"}  # a name in use that the records don't have


def named(inst, url) -> dict:
    """A school the search has nothing for, as `schoolNamed` in static/js/ps-query.js reads it."""
    return {"n": inst["name"], "nf": inst.get("name_fr"), "a": ALSO.get(inst["id"]), "u": url}


def schools(site) -> dict:
    """{"college": [...], "university": [...]}: what the site has for each school, and where to look when it has nothing."""
    today = datetime.now(college_status.TORONTO).date()
    dates = defaultdict(list)
    for e in site.application_dates:
        if e["institution"] and date.fromisoformat(e["date"]) >= today:
            dates[e["institution"]].append(e["date"])
    out = {"college": [], "university": []}
    without = []
    for iid, inst in site.ps.items():
        d = site.college_status.get(iid)
        if inst["type"] == "college" and not d and iid not in NO_STATUS and site.publishing[iid] == "list":
            raise ValueError(f"{iid}: no status file and no reason in ps_intakes.NO_STATUS")
        degrees = site.degrees.get(iid) if inst["type"] == "university" else None
        found = sorted(dates[iid])
        if inst["type"] == "college" and not d:
            without.append(named(inst, inst.get("admissions_url") or inst["website"]))
        out[inst["type"]].append(dict(
            id=iid, name=site.ps_name(inst), path=site.ps_href(inst), admissions=inst.get("admissions_url") or inst["website"],
            programs=len({(r["name"], r["credential"]) for r in d["rows"]}) if d else 0, read=d["read"] if d else None, source=d["source"] if d else None,
            why=None if d or (degrees and degrees["programs"]) else _reason(iid) if inst["type"] == "college" else ps_status.no_list(degrees["reason"]) if degrees else None,
            degrees=len(degrees["programs"]) if degrees else 0, degrees_url=degrees["list_url"] if degrees else None,
            dates=len(found), next=found[0] if found else None))
    for rows in out.values():
        rows.sort(key=lambda r: alpha(r["name"]))
    out["without"] = without
    return out
