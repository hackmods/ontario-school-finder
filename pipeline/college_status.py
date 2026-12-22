"""Intake statuses that colleges publish on their own sites, copied once a month (scripts/read-college-status.mjs).

A status is shown with the day it was read and stays until its start month begins. It belongs to an approval on the
Ministry's list only when the college's title and credential fit exactly one approval there; everything else is reported,
never guessed. A program a college doesn't list has no status here. That never means closed or suspended.
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

TORONTO = ZoneInfo("America/Toronto")
STATUSES = ("open", "waitlisted", "soon", "closed", "suspended")
# A college's other addresses, beside its website's own domain.
HOSTS = {"algonquin-college": ("algonquincollege.com",), "conestoga-college": ("conestogac.on.ca",)}
# The words colleges use for a credential -> the credential on the Ministry's list.
CREDENTIALS = (("graduate certificate", "Graduate Certificate"), ("advanced diploma", "Advanced Diploma"),
               ("degree", "Bachelor's degree (Baccalaureate)"), ("bachelor", "Bachelor's degree (Baccalaureate)"),
               ("diploma", "Diploma"), ("ontario college certificate", "Certificate"))
ROW = {"name", "credential", "campus", "code", "term", "status", "url"}


def fold(s: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower().replace("&", " and ")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s.replace("’", "").replace("'", "")).split())


def credential(s: str | None) -> str | None:
    """The Ministry's word for a college's credential, or None when it isn't one of them (a college certificate, a trade)."""
    low = (s or "").lower()
    return next((label for word, label in CREDENTIALS if word in low), None)


def check(cid: str, data: dict, inst: dict, today: date) -> None:
    if data["id"] != cid or inst["type"] != "college" or data["applicants"] not in ("domestic", "all"):
        raise ValueError(f"{cid}: not a college status file")
    if date.fromisoformat(data["read"]) > today:
        raise ValueError(f"{cid}: read in the future")
    hosts = (urlsplit(inst["website"]).hostname.removeprefix("www."), *HOSTS.get(cid, ()))
    for url in {data["source"], *(r["url"] for r in data["rows"])}:
        p = urlsplit(url)
        if p.scheme != "https" or p.username or not any(("." + (p.hostname or "")).endswith("." + h) for h in hosts):
            raise ValueError(f"{cid}: {url} is not on the college's own site")
    if not data["rows"]:
        raise ValueError(f"{cid}: no statuses")
    for r in data["rows"]:
        if set(r) != ROW or r["status"] not in STATUSES or not r["name"] or "<" in r["name"]:
            raise ValueError(f"{cid}: check the row {r}")
        if r["term"] is not None:
            date.fromisoformat(r["term"] + "-01")


def match(rows: list[dict], approvals: list[dict]) -> tuple[dict[str, list[dict]], list[dict]]:
    """({approval_id: its rows}, the rows that fit no approval or more than one)."""
    by_title = defaultdict(list)
    for p in approvals:
        if not p["non_credit"] and not re.match(r"\((?:P-T|T-P)\)", p["aps_title"], re.I):  # part-time approvals have their own intakes
            by_title[fold(p["aps_title"])].append(p)
    found, left = defaultdict(list), []
    for r in rows:
        fits, cred = by_title.get(fold(r["name"]), []), credential(r["credential"])
        if r["credential"]:
            fits = [p for p in fits if p["credential"] == cred]
        if len(fits) == 1:
            found[fits[0]["approval_id"]].append(r)
        else:
            left.append(dict(r, why="no approval with this title and credential" if not fits else "more than one approval fits"))
    return dict(found), left


def load(folder: Path, publishing: dict, institutions: dict, programs: dict, today: date | None = None) -> dict[str, dict]:
    """{college_id: {source, read, applicants, listed, rows (still to come), by_approval, left}} for colleges set to "list"."""
    today = today or datetime.now(TORONTO).date()
    out = {}
    for path in sorted(Path(folder).glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        cid = data["id"]
        if cid != path.stem or cid not in institutions:
            raise ValueError(f"{path.name}: no such college")
        check(cid, data, institutions[cid], today)
        if publishing["schools"][cid] != "list":
            continue
        rows = [r for r in data["rows"] if r["term"] is None or date.fromisoformat(r["term"] + "-01") > today]
        found, left = match(rows, programs[cid])
        out[cid] = dict({k: data[k] for k in ("source", "read", "applicants")}, rows=rows, by_approval=found, left=left)
    return out


if __name__ == "__main__":  # python -m pipeline.college_status: what matched, and what didn't
    root = Path(__file__).resolve().parents[1]
    read = lambda p: json.loads((root / "site" / p).read_text(encoding="utf-8"))
    inst = {i["id"]: i for i in read("post-secondary/institutions.json")["institutions"]}
    data = load(root / "site/post-secondary/college-status", read("post-secondary/publishing.json"), inst, read("data/college-programs.json")["colleges"])
    for cid, d in data.items():
        names = {(r["name"], r["credential"]) for r in d["rows"]}
        miss = {(r["name"], r["credential"], r["why"]) for r in d["left"]}
        print(f"{cid}: read {d['read']}, {len(names)} programs, {len(d['by_approval'])} approvals matched, {len(miss)} programs left out")
        for name, cred, why in sorted(miss, key=str):
            print(f"   {name} | {cred} | {why}")
