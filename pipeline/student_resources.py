"""Validate student resource destinations. A missing link says nothing about service availability."""
from datetime import date, datetime
from urllib.parse import urlsplit

from .application_dates import TORONTO

SUPPORT = ("accessibility", "accommodations", "technology", "housing", "counselling",
           "indigenous", "french", "transition", "cice")
INTERNATIONAL = ("international", "fees")
SHARED = {f"{key}-{lang}": host for key, host in (
    ("dli", "www.canada.ca"), ("permit", "www.canada.ca"), ("field", "www.canada.ca"),
    ("french", "www.ontario.ca"), ("indigenous", "www.ontario.ca"),
) for lang in ("en", "fr")}
SHARED["guide"] = "www.transitionresourceguide.ca"


def reviewed_by_two(key, row, today):
    """Two different named readers, in order, neither in the future."""
    names = {row[k].strip().casefold() for k in ("read_by", "checked_by")}
    if (len(names) != 2 or "" in names
            or not date.fromisoformat(row["read"]) <= date.fromisoformat(row["checked_on"]) <= today):
        raise ValueError(f"{key}: two dated reviews required")


def reviewed(rows, institutions, today=None):
    today = today or datetime.now(TORONTO).date()
    indexed = {owner: {} for owner in institutions}
    indexed["common"] = {}
    for row in rows:
        owner, kind = row["id"], row["kind"]
        key = f"{owner}/{kind}"
        if owner not in indexed or kind in indexed[owner]:
            raise ValueError(f"{key}: unknown institution or duplicate resource")
        reviewed_by_two(key, row, today)
        url = urlsplit(row["url"])
        if (url.scheme != "https" or not url.hostname or url.username is not None or url.port is not None
                or any(c.isspace() or c == "\\" for c in row["url"])):
            raise ValueError(f"{key}: invalid resource URL")
        if owner == "common":
            if SHARED.get(kind) != url.hostname or (kind.endswith("-fr") != url.path.startswith("/fr/")):
                raise ValueError(f"{key}: unexpected shared resource")
        else:
            inst = institutions[owner]
            if kind not in SUPPORT + INTERNATIONAL or (kind == "cice" and inst["type"] != "college"):
                raise ValueError(f"{key}: invalid resource type")
            domain = urlsplit(inst["website"]).hostname.removeprefix("www.")
            if (not ("." + url.hostname).endswith("." + domain)
                    or (not url.path.strip("/") and url.hostname in {domain, "www." + domain})):
                raise ValueError(f"{key}: unexpected institutional domain {url.hostname}")
            if kind == "fees" and (inst.get("fees") or {}).get("intl_url"):
                raise ValueError(f"{key}: duplicate international fee source")
        indexed[owner][kind] = row
    if set(indexed["common"]) != set(SHARED):
        raise ValueError("Incomplete bilingual student guidance")
    return indexed


def resources_for(inst, index):
    """Include independently reviewed international fee pages from the existing fee inventory."""
    links = index[inst["id"]].copy()
    fees = inst.get("fees") or {}
    if fees.get("intl_url"):
        links["fees"] = dict(url=fees["intl_url"], read=fees["read"], checked_on=fees["checked_on"])
    return links
