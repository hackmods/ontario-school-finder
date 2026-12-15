"""Display forms of names copied from source files. Display only: data files and downloads keep the source's text.

- display_name(): a name typed entirely in capitals (26 private schools on the Ministry's list) is shown in title
  case, keeping short all-capital words that are probably acronyms (CLSF, CLCI, ILAC) as they are. A name that is a
  single word in capitals (ADRABA, CVS, OVS, TFS) is left alone: it may be an acronym, and we can't tell.
- place(): place names from site/place-overrides.json ("Niagara On The Lake" -> "Niagara-on-the-Lake"), each
  with the reason it is changed; then, for a place the source spells several ways that differ only in periods,
  hyphens or accents, the fullest of the source's own spellings (learn_places: "St Catharines" -> "St. Catharines").
- program_title(): joining words in lower case in a college program name the Ministry wrote in title case.
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent

# all-capital words kept as they are in an all-capital name: known acronyms, plus GEN (the school's own name
# is not published anywhere we read, so it is not guessed)
KEEP = {"CLSF", "CLCI", "ILAC", "GEN", "ÉÉC", "CDSB", "DSB", "CSC", "CS", "CVS", "OVS", "TFS", "IB", "AP", "STEM"}
SMALL = {"of", "and", "the", "for", "in", "at", "de", "du", "des", "la", "le", "et"}
WORD_RE = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?", re.UNICODE)

_places: dict[str, str] | None = None
_spellings: dict[str, str] = {}  # every spelling of a place -> the one shown (learn_places)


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


# Short joining words that a title-cased program name capitalises mid-title ("Acting For Film And Digital Media"),
# English and French. Never single letters ("Level A") and never a word after a dash, colon or slash (a new phrase).
PROGRAM_SMALL = {"and", "for", "of", "the", "in", "to", "with", "on", "at", "by", "or", "into", "from",
                 "de", "du", "des", "la", "le", "les", "et", "en", "pour", "au", "aux", "à"}
_PROG_WORD = re.compile(r"(?<![\w'’])([^\W\d_]+)(?![\w'’])", re.UNICODE)


def program_title(title: str | None) -> str | None:
    """A college program name from the Ministry's list, with joining words in lower case when the list capitalised
    them mid-title: "Acting For Film And Digital Media" -> "Acting for Film and Digital Media". Every other letter is
    left as the list has it, so a name already written that way is unchanged. Display only (P9, 2026-12-14)."""
    if not title:
        return title
    out, prev_end = [], 0
    for m in _PROG_WORD.finditer(title):
        w = m.group(1)
        gap = title[prev_end:m.start()]
        # the title's first word (even after a word with an apostrophe, which this pattern skips), or a new phrase
        before = title[:m.start()]
        new_phrase = not any(c.isalpha() for c in before) or any(c in gap for c in "-–—:/(")
        if not new_phrase and len(w) > 1 and w[0].isupper() and w[1:].islower() and w.lower() in PROGRAM_SMALL:
            w = w.lower()
        out.append(gap + w)
        prev_end = m.end()
    return "".join(out) + title[prev_end:]


def _overrides() -> dict[str, str]:
    global _places
    if _places is None:
        p = HERE / "place-overrides.json"
        _places = {k: v["to"] for k, v in json.loads(p.read_text(encoding="utf-8"))["places"].items()} if p.exists() else {}
    return _places


def place_key(name: str) -> str:
    """The same key as a city page's slug (site/cities.py): case, accents, periods and hyphens don't count."""
    t = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t.replace(".", "").replace("'", "")).strip("-")


def learn_places(names) -> dict[str, str]:
    """Pick one spelling for each place the source spells several ways (D6, status check 2026-12-14).

    The Ministry's school list writes "St Catharines" in 47 rows and "St. Catharines" in 6, "Sault Ste Marie",
    "Sault Ste. Marie" and "Sault-Ste-Marie", "Orleans" and "Orléans". Pages show the fullest of the source's own
    spellings: the most periods, then the most accented letters, then the most rows. Nothing is invented: a place
    the source only ever writes without a period ("St Jacobs") keeps that spelling. Returns {spelling: shown}."""
    counts = Counter(_overrides().get(n.strip(), n.strip()) for n in names if n and n.strip())
    by: dict[str, list[str]] = {}
    for n in counts:
        by.setdefault(place_key(n), []).append(n)
    _spellings.clear()
    for variants in by.values():
        if len(variants) < 2:
            continue
        best = max(variants, key=lambda n: (n.count("."), sum(1 for c in n if ord(c) > 127), counts[n], n.istitle(), -sum(ord(c) for c in n)))
        for v in variants:
            if v != best:
                _spellings[v] = best
    return dict(_spellings)


def place(name: str | None) -> str | None:
    if not name:
        return name
    shown = _overrides().get(name, name)
    return _spellings.get(shown.strip(), shown)
