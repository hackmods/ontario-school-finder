"""Two-letter codes for the Specialist High Skills Major sectors, so that the search index can carry each school's list."""
from __future__ import annotations

# the Ministry's sector name -> its code in schools-index.json ("ss"). A code is never reused for another sector.
CODES = {
    "Agriculture": "ag",
    "Arts and Culture": "ac",
    "Aviation and Aerospace": "av",
    "Business": "bu",
    "Construction": "co",
    "Energy": "en",
    "Environment": "ev",
    "Food Processing": "fp",
    "Forestry": "fo",
    "Health and Wellness": "hw",
    "Horticulture and Landscaping": "hl",
    "Hospitality and Tourism": "ht",
    "Information and Communications Technology": "ic",
    "Justice, Community Safety and Emergency Services": "ju",
    "Manufacturing": "ma",
    "Mining": "mi",
    "Non-Profit, Education and Child Care": "np",
    "Sports": "sp",
    "Transportation": "tr",
}


def check(names) -> None:
    """Stops the pipeline on a sector with no code: without one, search would leave its schools out and say nothing."""
    unknown = sorted(set(names) - set(CODES))
    if unknown:
        raise SystemExit(f"SHSM: no code for {unknown}. If the Ministry added or renamed a sector, add it to CODES in "
                         "pipeline/shsm_sectors.py and its French name to site/i18n/fr.")


def encode(names) -> str:
    """A school's sectors as codes joined by commas, in the order of the table."""
    names = set(names)
    check(names)
    return ",".join(code for name, code in CODES.items() if name in names)
