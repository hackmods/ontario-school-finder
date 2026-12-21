"""Reviewed planning dates. No academic cycle is inferred or rolled forward."""
from datetime import date, datetime
import re
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo


TORONTO = ZoneInfo("America/Toronto")
# Keyed by audience, so a milestone cannot silently change meaning on refresh.
RULES = {
    "group-a": ("university", "www.ouac.on.ca", {"application_deadline", "latest_decision", "earliest_required_response"}),
    "domestic": ("college", "www.ocas.ca", {"application_open", "equal_consideration", "earliest_offer",
                                         "earliest_acceptance", "common_acceptance_deadline", "earliest_required_tuition"}),
    "competitive": ("college", None, {"equal_consideration", "documents_deadline"}),
    "engineering": ("university", None, {"application_deadline", "documents_deadline"}),
    "other": ("university", None, {"application_deadline", "documents_deadline"}),
    "first-year": ("university", None, {"acceptance_deadline"}),
    "group-b": ("university", None, {"application_deadline", "supplementary_deadline", "documents_deadline"}),
    "ocad-portfolio": ("university", None, {"supplementary_deadline"}),
    "york-international": ("university", None, {"application_deadline"}),
    "york-transfer-mature": ("university", None, {"application_deadline", "supplementary_deadline"}),
    "queens-selected-first-year": ("university", None, {"application_deadline", "supplementary_deadline"}),
    "queens-other-first-year": ("university", None, {"application_deadline"}),
    "queens-nursing-ast": ("university", None, {"documents_deadline"}),
    "mcmaster-engineering": ("university", None, {"supplementary_deadline"}),
}
# Audiences any institution can have (December 21, 2026). Each date needs a note, and "programs" needs the programs' names.
OWN = {"application_deadline", "recommended_application", "equal_consideration", "documents_deadline", "supplementary_deadline",
       "acceptance_deadline", "earliest_required_response"}
SHARED_GROUPS = ("most-programs", "ontario-high-school", "non-ontario-high-school", "canadian", "international", "transfer", "programs")


# Verified admissions and faculty subdomains supplement each institution website host.
ADMISSIONS_HOSTS = {
    "ocad-university": {"admissions.ocadu.ca"},
    "mcmaster-university": {"eng.mcmaster.ca"},
    "york-university": {"futurestudents.yorku.ca"},
    "carleton-university": {"admissions.carleton.ca"},
    "ontario-tech-university": {"admissions.ontariotechu.ca"},
    "universite-de-l-ontario-francais": {"uof.ca"},
    "university-of-toronto": {"future.utoronto.ca"},
    "western-university": {"welcome.uwo.ca"},
}
SCOPED_INSTITUTIONS = {
    "group-b": "ocad-university",
    "ocad-portfolio": "ocad-university",
    "york-international": "york-university",
    "york-transfer-mature": "york-university",
    "queens-selected-first-year": "queens-university",
    "queens-other-first-year": "queens-university",
    "queens-nursing-ast": "queens-university",
    "mcmaster-engineering": "mcmaster-university",
}

def upcoming(data, institutions, today=None):
    """Validate the complete ledger before removing elapsed dates. Keep the local day inclusive."""
    today = today or datetime.now(TORONTO).date()
    if data["timezone"] != TORONTO.key:
        raise ValueError("Unexpected application timezone")
    seen, identities, years, rows = set(), set(), set(), []
    for cycle in data["cycles"]:
        year = cycle["year"]
        if year in years or not isinstance(year, int):
            raise ValueError("Invalid or repeated application cycle")
        years.add(year)
        for item in cycle["events"]:
            key = item["id"]
            src = cycle["sources"][item["source"]]
            shared = item["group"] in SHARED_GROUPS
            if shared and src["institution"] not in institutions:
                raise ValueError(f"{key}: this audience needs an institution’s own date")
            sector, host, kinds = (src["sector"], None, OWN) if shared else RULES[item["group"]]
            if item["type"] not in kinds or src["sector"] != sector:
                raise ValueError(f"{key}: inconsistent date type or audience")
            iid = src["institution"]
            if item["group"] in SCOPED_INSTITUTIONS:
                note = item.get("note")
                if iid != SCOPED_INSTITUTIONS[item["group"]] or not isinstance(note, str) or not note.strip():
                    raise ValueError(f"{key}: reviewed institution and scope note required")
            if shared and (not str(item.get("note") or "").strip() or bool(item.get("program")) != (item["group"] == "programs")):
                raise ValueError(f"{key}: a note is required, and program names for selected programs only")
            cutoff = item.get("cutoff")
            if cutoff is not None and (item["type"] != "supplementary_deadline"
                    or not isinstance(cutoff, str) or not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", cutoff)):
                raise ValueError(f"{key}: invalid Eastern cutoff time")
            if host:
                if iid is not None:
                    raise ValueError(f"{key}: central date attached to an institution")
            else:
                inst = institutions[iid]
                if inst["type"] != sector:
                    raise ValueError(f"{key}: wrong sector")
                host = urlsplit(inst["website"]).hostname.removeprefix("www.")
            hosts = {host.removeprefix("www.")} | ADMISSIONS_HOSTS.get(iid, set())
            validate_source(src, hosts, key, today)
            cutoff_src = None
            if "cutoff_source" in item:
                cutoff_src = cycle["sources"][item["cutoff_source"]]
                if cutoff is None or cutoff_src["institution"] != iid or cutoff_src["sector"] != sector:
                    raise ValueError(f"{key}: invalid cutoff source attribution")
                validate_source(cutoff_src, hosts, key, today)
            start = date.fromisoformat(item["intake"] + "-01")
            day = date.fromisoformat(item["date"])
            if (start not in (date(year, 9, 1), date(year + 1, 1, 1), date(year + 1, 5, 1))
                    or not date(year - 1, 1, 1) <= day < start or day.isoformat() != item["date"]):
                raise ValueError(f"{key}: invalid intake or milestone day")
            identity = (iid, item["group"], item.get("program"), item["intake"], item["type"])
            if not re.fullmatch("[a-z0-9-]+", key) or key in seen or identity in identities:
                raise ValueError(f"{key}: invalid or duplicate application date")
            seen.add(key)
            identities.add(identity)
            if day >= today:
                rows.append(dict(item, **src, cycle=year, timezone=TORONTO.key,
                                 cutoff_url=cutoff_src["url"] if cutoff_src else None))
    return sorted(rows, key=lambda r: (r["date"], r["sector"], r["id"]))


def validate_source(src, hosts, key, today):
    parsed = urlsplit(src["url"])
    if (parsed.scheme != "https" or parsed.username is not None or parsed.password is not None
            or parsed.port not in (None, 443) or not parsed.hostname
            or parsed.hostname.removeprefix("www.") not in hosts):
        raise ValueError(f"{key}: invalid source")
    readers = {src[k].strip().casefold() for k in ("read_by", "checked_by")}
    if (len(readers) != 2 or "" in readers or
            not date.fromisoformat(src["read"]) <= date.fromisoformat(src["checked_on"]) <= today):
        raise ValueError(f"{key}: two dated readings required")
