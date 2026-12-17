"""Validate the hand-reviewed program pilot separately from historical subjects and approvals."""
from datetime import date, datetime
import re
from urllib.parse import urlsplit

from .application_dates import RULES, TORONTO


def reviewed(rows, institutions, colleges, today=None):
    today = today or datetime.now(TORONTO).date()
    seen, active = set(), []
    for row in rows:
        key, owner, term = row["id"], row["institution"], row["term"]
        inst = institutions[owner]
        start = date.fromisoformat(term + "-01")
        checked = date.fromisoformat(row["checked_on"])
        identity = (owner, row["code"], term, row["campus"])
        if (not re.fullmatch(r"[a-z0-9-]+", key) or not key.endswith("-" + term) or key in seen
                or identity in seen or not row["code"].strip() or not row["title"].strip()):
            raise ValueError(f"{key}: duplicate or invalid intake identity")
        seen.update((key, identity))
        readers = {row[k].strip().casefold() for k in ("read_by", "checked_by")}
        if len(readers) != 2 or "" in readers or not date.fromisoformat(row["read"]) <= checked <= today:
            raise ValueError(f"{key}: two dated reviews required")
        if not all(row[lang][field].strip() for lang in ("en", "fr")
                   for field in ("award", "format", "requirements", "next")):
            raise ValueError(f"{key}: incomplete program information")
        if not any(c["name"] == row["campus"] and c["status"] == "open" for c in inst["campuses"]):
            raise ValueError(f"{key}: unknown campus")
        domain = urlsplit(inst["website"]).hostname.removeprefix("www.")
        if not {"program", "intake"} <= row["sources"].keys():
            raise ValueError(f"{key}: missing program or intake evidence")
        for role, link in row["sources"].items():
            parsed = urlsplit(link)
            allowed = "ouinfo.ca" if role == "code" and inst["type"] == "university" else domain
            if (parsed.scheme != "https" or parsed.username is not None or not parsed.hostname
                    or not ("." + parsed.hostname).endswith("." + allowed)):
                raise ValueError(f"{key}: unexpected source for {role}")
        if not row["groups"] or any(RULES[g][0] != inst["type"] for g in row["groups"]):
            raise ValueError(f"{key}: invalid applicant scope")
        if inst["type"] == "college":
            matches = [p for p in colleges[owner] if p["approval_id"] == row["approval"] and not p["non_credit"]
                       and p["aps_title"] == row["title"] and p["cip"][:2] == row["field"]]
            if len(matches) != 1 or row["status"] != "open-domestic":
                raise ValueError(f"{key}: check the program approval and intake")
        elif (row["status"] != "university-window" or row.get("approval") or
              not any(f["code"] == row["field"] and (f["n"] or 0) > 0 for f in inst["detail"]["fields"])):
            raise ValueError(f"{key}: invalid university subject or status")
        if today < start:
            active.append(row)
    return active
