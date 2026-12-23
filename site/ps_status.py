"""How the site shows the intake statuses colleges publish (pipeline/college_status.py). Dates first, words second, no advice."""
from collections import defaultdict
from datetime import date


from i18n import _

ORDER = ("open", "waitlisted", "soon", "closed", "suspended")  # also the numbers in the search index


def word(status: str) -> str:
    return {"open": _("Open"), "waitlisted": _("Waitlisted"), "soon": _("Opening soon"), "closed": _("Closed"), "suspended": _("Suspended")}[status]


def no_list(reason: str) -> str:
    """Why a university's programs aren't listed here (site/post-secondary/degree-programs/)."""
    return {"refused": _("Its website does not allow automated reading"), "no-list": _("We could not confirm a complete list"), "terms": _("Shown as a link only")}[reason]


def when(term: str | None) -> str:
    if not term:
        return _("Start date not given")
    d = date.fromisoformat(term + "-01")
    return _("{month} {year}", month=_(d.strftime("%B")), year=d.year)


def _lines(rows: list[dict]) -> list[dict]:
    """One line for each start date and campus, soonest first. A college can list two versions of a program with different
    statuses for one date: they share a line, with the college's own codes when those tell them apart. When the versions have
    pages of their own (online and on campus, say), each page's statuses keep their own lines, and `url` says which page."""
    pages = {r.get("url") for r in rows}
    found = defaultdict(lambda: defaultdict(set))
    for r in rows:
        found[r["term"] or "", r["campus"] or "", r.get("url") if len(pages) > 1 else None][ORDER.index(r["status"])].add(r["code"])
    lines = []
    for (term, campus, url), by_status in sorted(found.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2] or "")):
        codes = [c for s in by_status.values() for c in s]
        apart = len(by_status) > 1 and None not in codes and len(codes) == len(set(codes))
        text = " / ".join(word(ORDER[s]) + (f" ({', '.join(sorted(by_status[s]))})" if apart else "") for s in sorted(by_status))
        lines.append(dict(term=term, when=when(term or None), campus=campus, word=text, versions=len(by_status) > 1, url=url))
    return lines


def approval(site, cid: str, approval_id: str) -> dict | None:
    """The statuses for one approval's page, or None when the college publishes none that surely fits it."""
    d = site.college_status.get(cid)
    rows = d["by_approval"].get(approval_id) if d else None
    if not rows:
        return None
    lines = _lines(rows)
    return dict(lines=lines, campuses=any(x["campus"] for x in lines), versions=any(x["versions"] for x in lines), read=d["read"], url=rows[0]["url"], source=d["source"], everyone=d["applicants"] == "all")


def short(site, cid: str, approval_id: str) -> list[list]:
    """For the search and the shortlist: [["2027-09", 0], ["2028-01", 4]], each number a place in ORDER."""
    d = site.college_status.get(cid)
    rows = d["by_approval"].get(approval_id, []) if d else []
    return [list(x) for x in sorted({(r["term"] or "", ORDER.index(r["status"])) for r in rows})]


def college(site, cid: str) -> dict | None:
    """Every program a college lists with a status, A to Z, under the college's own name for it."""
    d = site.college_status.get(cid)
    if not d or not d["rows"]:
        return None
    own = {id(r): aid for aid, rows in d["by_approval"].items() for r in rows}
    groups = defaultdict(list)
    for r in d["rows"]:
        groups[r["name"], r["credential"]].append(r)
    programs = [dict(name=name, url=rows[0]["url"], lines=_lines(rows), approval=next((own[id(r)] for r in rows if id(r) in own), None))
                for (name, _cred), rows in sorted(groups.items(), key=lambda kv: (kv[0][0].casefold(), kv[0][1] or ""))]
    return dict(programs=programs, versions=any(x["versions"] for p in programs for x in p["lines"]), read=d["read"], source=d["source"], everyone=d["applicants"] == "all")
