"""Display forms of names copied from source files. Display only: data files and downloads keep the source's text.

- display_name(): a name typed entirely in capitals (26 private schools on the Ministry's list) is shown in title
  case, keeping short all-capital words that are probably acronyms (CLSF, CLCI, ILAC) as they are. A name that is a
  single word in capitals (ADRABA, CVS, OVS, TFS) is left alone: it may be an acronym, and we can't tell.
- place(): place names from site/place-overrides.json ("Niagara On The Lake" -> "Niagara-on-the-Lake"), each
  with the reason it is changed.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent

# all-capital words kept as they are in an all-capital name: known acronyms, plus GEN (the school's own name
# is not published anywhere we read, so it is not guessed)
KEEP = {"CLSF", "CLCI", "ILAC", "GEN", "ÉÉC", "CDSB", "DSB", "CSC", "CS", "CVS", "OVS", "TFS", "IB", "AP", "STEM"}
SMALL = {"of", "and", "the", "for", "in", "at", "de", "du", "des", "la", "le", "et"}
WORD_RE = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?", re.UNICODE)

_places: dict[str, str] | None = None


def display_name(name: str | None) -> str | None:
    if not name or name != name.upper() or not re.search(r"[A-Z]{2}", name):
        return name
    if not re.search(r"[\s.\-/]", name.strip()):
        return name  # one word in capitals: may be an acronym
    first = True

    def fix(m: re.Match) -> str:
        nonlocal first
        w = m.group(0)
        if w in KEEP or w.strip("()") in KEEP:
            out = w
        elif w.lower() in SMALL and not first:
            out = w.lower()
        else:
            out = w[:1] + w[1:].lower()
        first = False
        return out

    return WORD_RE.sub(fix, name)


def place(name: str | None) -> str | None:
    global _places
    if _places is None:
        p = HERE / "place-overrides.json"
        _places = {k: v["to"] for k, v in json.loads(p.read_text(encoding="utf-8"))["places"].items()} if p.exists() else {}
    return _places.get(name, name) if name else name
