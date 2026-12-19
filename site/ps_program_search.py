"""A college's own program search, opened with the approval's title already in it (site/post-secondary/program-search.json).

Two readers checked every address. A college that isn't in the file shows its website link alone, and the page doesn't say
that a search is missing: a college can refuse automated reading and still have one.
"""
from datetime import datetime
import json
from pathlib import Path
import re
from urllib.parse import quote, urlsplit

from pipeline.application_dates import TORONTO
from pipeline.student_resources import reviewed_by_two

FILE = Path(__file__).parent / "post-secondary" / "program-search.json"
KINDS = ("program", "site")

# what a title carries in brackets that a college's search doesn't know: part-time markers, the credential, a code
_IN_BRACKETS = re.compile(r"""[(\[]\s*(?:
    P-T | T-P                                                  # part-time, temps partiel
  | hon(?:ou)?rs | h?b\.?(?:a|sc|scn|com|comm|eng|tech)\.?     # (Honours), (HBScN)
  | [^()\[\]]*\b(?:certificate|diploma|degree|certificat|dipl[oô]me|grade)
  | (?:APS|MTCU|CIP)?\s*[A-Z]{0,4}\d[\d.]{2,}[A-Z]?
)\s*[)\]]""", re.I | re.X)
_CODE = re.compile(r"\b(?:APS|MTCU|CIP)\s*\d[\d.]+|\b\d{4,}\b")
_DASH = re.compile(r"\s+[-–—]+\s*|\s*[-–—]+\s+")  # " - " joins two parts of a title; "Pre-Health" keeps its hyphen


def clean(title: str) -> str:
    """The words of a program title, for a search box."""
    words = _CODE.sub(" ", _IN_BRACKETS.sub(" ", title))
    words = re.sub(r"[()\[\]]", " ", _DASH.sub(" ", words))
    return " ".join(words.split()) or title.strip()


def _words(text: str | None) -> set[str]:
    return set(re.findall(r"[^\W\d_]{3,}", (text or "").casefold()))


def french_title(row: dict) -> str:
    """The title to search a French-language site with. The college's own title is usually French already. One that shares more
    words with the Ministry's English title than with its French one, and has no accent, is English: use the French one."""
    title = row["aps_title"]
    if re.search(r"[À-ÖØ-öø-ÿ]", title):
        return re.split(r"/\s+", title)[-1]  # "Bachelor of … / Baccalauréat …": the French half comes last
    given, en, fr = (_words(t) for t in (title, row.get("mtcu_title"), row.get("mtcu_title_fr")))
    return row["mtcu_title_fr"] if fr and len(given & en) > len(given & fr) else title


def reviewed(rows: list[dict], institutions: dict, today=None) -> dict:
    """{college id: row}, or ValueError: a wrong address here would reach every approval page of a college."""
    today = today or datetime.now(TORONTO).date()
    out = {}
    for row in rows:
        iid = row["id"]
        if iid in out or (institutions.get(iid) or {}).get("type") != "college":
            raise ValueError(f"{iid}: unknown college or duplicate program search")
        if row["kind"] not in KINDS or row.get("words") not in (None, "fr") or not row["evidence"].strip():
            raise ValueError(f"{iid}: program search needs a known kind and an evidence phrase")
        reviewed_by_two(iid, row, today)
        domain = urlsplit(institutions[iid]["website"]).hostname.removeprefix("www.")
        for template in filter(None, (row["template"], row["template_fr"])):
            url = urlsplit(template)
            if (url.scheme != "https" or not ("." + (url.hostname or "")).endswith("." + domain) or url.username is not None
                    or url.port is not None or any(c.isspace() or c == "\\" for c in template)):
                raise ValueError(f"{iid}: unexpected program search address {template}")
            if template.count("{q}") != 1 or "{q}" not in url.query + url.fragment or re.search(r"utm_|gclid|fbclid", template):
                raise ValueError(f"{iid}: program search needs one {{q}}, in its query, and no tracking")
        out[iid] = row
    return out


def load(institutions: dict) -> dict:
    return reviewed(json.loads(FILE.read_text(encoding="utf-8")), institutions)


def link(row: dict | None, program: dict, lang: str) -> dict | None:
    """The address for one program, with its words encoded the same way after a "?" or a "#"."""
    if not row:
        return None
    title = french_title(program) if row.get("words") == "fr" else program["aps_title"]
    template = (row["template_fr"] if lang == "fr" else None) or row["template"]
    return {"kind": row["kind"], "url": template.replace("{q}", quote(clean(title), safe=""))}
