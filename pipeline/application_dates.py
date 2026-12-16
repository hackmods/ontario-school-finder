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
            sector, host, kinds = RULES[item["group"]]
            if item["type"] not in kinds or src["sector"] != sector:
                raise ValueError(f"{key}: inconsistent date type or audience")
            iid = src["institution"]
            if host:
                if iid is not None:
                    raise ValueError(f"{key}: central date attached to an institution")
            else:
                inst = institutions[iid]
                if inst["type"] != sector:
                    raise ValueError(f"{key}: wrong sector")
                host = urlsplit(inst["website"]).hostname.removeprefix("www.")
            parsed = urlsplit(src["url"])
            if (parsed.scheme != "https" or parsed.username or not parsed.hostname
                    or parsed.hostname.removeprefix("www.") != host.removeprefix("www.")):
                raise ValueError(f"{key}: invalid source")
            readers = {src[k].strip().casefold() for k in ("read_by", "checked_by")}
            if (len(readers) != 2 or "" in readers or
                    not date.fromisoformat(src["read"]) <= date.fromisoformat(src["checked_on"]) <= today):
                raise ValueError(f"{key}: two dated readings required")
            start = date.fromisoformat(item["intake"] + "-01")
            day = date.fromisoformat(item["date"])
            if (start not in (date(year, 9, 1), date(year + 1, 1, 1), date(year + 1, 5, 1))
                    or not date(year - 1, 1, 1) <= day < start or day.isoformat() != item["date"]):
                raise ValueError(f"{key}: invalid intake or milestone day")
            identity = (iid, item["group"], item["intake"], item["type"])
            if not re.fullmatch("[a-z0-9-]+", key) or key in seen or identity in identities:
                raise ValueError(f"{key}: invalid or duplicate application date")
            seen.add(key)
            identities.add(identity)
            if day >= today:
                rows.append(dict(item, **src, cycle=year, timezone=TORONTO.key))
    return sorted(rows, key=lambda r: (r["date"], r["sector"], r["id"]))
