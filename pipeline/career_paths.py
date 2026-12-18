"""Two-reader evidence for Ontario pathways. Eligibility and delivery are never inferred."""
from datetime import date, timedelta
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "site" / "post-secondary"
IAESC = "https://iaesc.ca/community/indigenous-institutes/"
CNO = "https://cno.org/become-a-nurse/approved-nursing-programs/practical-nursing-pn-programs?l=en-ca"
TRADE = "https://www.skilledtradesontario.ca/trade-information/electrician-construction-and-maintenance/"
DIRECTORY = "https://www.skilledtradesontario.ca/fr/renseignements-sur-les-metiers/"
STUDY = "https://www150.statcan.gc.ca/n1/pub/36-28-0001/2024007/article/00001-eng.htm"
# Canada, May 2–8 2021, ages 25–34. Tables A.1 (men) and A.2 (women).
# The denominator is workers in each field, never workers in an occupation.
OBSERVED = {
    "51.3901": dict(noc="32101", men=60.0, women=61.1),
    "46.0302": dict(noc="72200", men=49.8, women=None),
}
ASSOCIATIONS = {(cip, "observed"): STUDY for cip in OBSERVED}
INSTITUTES = {
    "aei": ("Anishinabek Educational Institute", "aeipostsecondary.ca"),
    "fnti": ("First Nations Technical Institute", "www.fnti.net"),
    "iohahiio": ("Iohahi:io Akwesasne Education & Training Institute", "iohahiioeducationtraininginstitute.org"),
    "kenjgewin": ("Kenjgewin Teg", "www.kenjgewinteg.ca"),
    "osttc": ("Ogwehoweh Skills and Trades Training Center", "osttc.com"),
    "oshki": ("Oshki-Pimache-O-Win: The Wenjack Education Institute", "www.oshki.ca"),
    "seven-generations": ("Seven Generations Education Institute", "www.7generations.org"),
    "shingwauk": ("Shingwauk Kinoomaage Gamig", "shingwauku.org"),
    "six-nations": ("Six Nations Polytechnic", "www.snpolytechnic.com"),
}
PILOT = ("algonquin-college", "durham-college", "niagara-college")
CAREER = {(i, "diploma"): CNO for i in PILOT} | {("309a", "trade"): TRADE, ("309a", "directory"): DIRECTORY}
SECTOR = {(i, "institute"): IAESC for i in INSTITUTES} | {
    ("iaesc", "directory"): IAESC,
    ("registry", "directory"): "https://www.pcc.tcu.gov.on.ca/PARISSearchWeb/search.xhtml",
    ("micro", "directory"): "https://microlearnontario.ca/",
}


def reviewed(rows, expected, today):
    found = {}
    for row in rows:
        key = row["id"], row["kind"]
        url = expected.get(key)
        if expected is SECTOR and key[1] == "homepage" and key[0] in INSTITUTES:
            url = "https://" + INSTITUTES[key[0]][1] + "/"
        if not url or key in found or row["url"] != url:
            raise ValueError(f"Unknown, duplicate or misdirected career evidence {key}")
        names = {row[k].strip().casefold() for k in ("read_by", "checked_by")}
        read, checked = (date.fromisoformat(row[k]) for k in ("read", "checked_on"))
        if len(names) != 2 or "" in names or not read <= checked <= today:
            raise ValueError(f"Two independent dated readings required for {key}")
        found[key] = dict(row, current=today <= checked + timedelta(days=180))
    if missing := expected.keys() - found.keys():
        raise ValueError(f"Missing pathway evidence {sorted(missing)}")
    return found


def evidence(name, expected, today=None):
    return reviewed(json.loads((ROOT / (name + "-sources.json")).read_text(encoding="utf-8")),
                    expected, today or date.today())


def selections(approvals, sources):
    """Return editorial examples only if the current catalogue has a single exact match."""
    result = {"nursing": [], "electrician": []}
    for key, cip, credential, title in (
        ("nursing", "51.3901", "Diploma", "Practical Nursing"),
        ("electrician", "46.0302", "Certificate", "Electrical Techniques"),
    ):
        for college in PILOT:
            matches = [p for p in approvals if p["college_id"] == college and not p["non_credit"]
                       and p["cip"] == cip and p["credential"] == credential and p["aps_title"] == title]
            if len(matches) != 1:
                continue
            review = sources[college, "diploma"] if key == "nursing" else sources["309a", "trade"]
            if review["current"]:
                result[key].append(dict(program=matches[0], review=review))
    return result
