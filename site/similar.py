"""Schools like this one: a short list of schools of similar size and student background.

Not a ranking and not a score. Schools are compared only with schools of the same level (elementary or
secondary), the same language of instruction and the same kind (a French Immersion program school with other
program schools), on what the Ministry publishes about who attends:
enrolment and the "About the students" measures. Results are never used, so a school's peers are the
schools that serve similar families, not the schools that score like it. The list is shown A to Z.

Method (also described on /methodology/#similar):
- each measure is put on a common scale within its group (how far from the group's average, in standard
  deviations), enrolment on a log scale so 200 vs 300 students counts like 400 vs 600;
- the distance between two schools is the average squared gap over the measures both publish;
- a school needs enrolment and at least three other measures, a peer must share at least four measures,
  and only close matches are kept (see MAX_DISTANCE)."""
from __future__ import annotations

import math
import warnings
from collections import defaultdict

import numpy as np

CONTEXT_KEYS = ["low_income", "parents_no_degree", "special_ed", "new_non_english", "new_non_french"]
# the home-language measure that matters differs by the school's language of instruction
LANG_KEY = {"English": "first_lang_not_english", "French": "first_lang_not_french"}
PEERS = 5  # with the school itself that fills Compare (six schools)
MIN_SHARED = 4
MAX_DISTANCE = 0.6  # average squared gap, in standard deviations squared: beyond this it is not "like"

MEASURES = [  # what the page says was compared, in plain words (translated by the templates)
    "enrolment", "children in lower-income households", "parents without a degree or diploma", "special education",
    "newcomers to Canada", "first language",
]


def _features(s: dict) -> list[float | None]:
    e = next((x["value"] for x in reversed(s.get("enrolment") or []) if x.get("value") and not x.get("suppressed")), None)
    items = {i["key"]: i for i in (s.get("context") or {}).get("items") or []}

    def val(key):
        i = items.get(key)
        return float(i["value"]) if i and i.get("value") is not None and not i.get("suppressed") else None

    lang_key = LANG_KEY.get(s.get("language"))
    return [math.log(e) if e else None] + [val(k) for k in CONTEXT_KEYS] + [val(lang_key) if lang_key else None]


def build(schools: dict[str, dict]) -> dict[str, list[str]]:
    """bsid -> up to PEERS bsids of the closest schools in its group (closest first; pages list them A to Z)."""
    groups = defaultdict(list)
    for s in schools.values():
        if s.get("system") == "first-nation":
            continue  # First Nation schools are never peers: Ontario publishes nothing to compare them by
        if s.get("special") or s.get("status") != "open":
            continue  # alternative, hospital and adult programs, and schools no longer in the list, have no peers
        f = _features(s)
        if f[0] is None or sum(v is not None for v in f[1:]) < 3:
            continue
        # a school families choose for French Immersion (no Core or Extended French) is matched with other such
        # schools, not with neighbourhood schools: the same rule that leaves it without a nearest-school area
        groups[(s["level"], s.get("language"), bool(s.get("immersion_only")))].append((s["bsid"], f))
    out: dict[str, list[str]] = {}
    for members in groups.values():
        if len(members) < PEERS + 1:
            continue
        ids = [m[0] for m in members]
        x = np.array([[np.nan if v is None else v for v in m[1]] for m in members], dtype=float)
        with warnings.catch_warnings():  # a measure nobody in the group publishes is an empty column: expected
            warnings.simplefilter("ignore", RuntimeWarning)
            mean = np.nanmean(x, axis=0)
            sd = np.nanstd(x, axis=0)
        sd[~np.isfinite(sd) | (sd == 0)] = 1.0
        z = (x - np.where(np.isfinite(mean), mean, 0.0)) / sd
        have = np.isfinite(z)
        z0 = np.where(have, z, 0.0)
        h = have.astype(float)
        # squared gaps over the measures both schools publish, without a Python loop over pairs
        sq = (z0 ** 2 * h) @ h.T + h @ (z0 ** 2 * h).T - 2 * (z0 @ z0.T)
        shared = h @ h.T
        with np.errstate(divide="ignore", invalid="ignore"):
            d = np.where(shared >= MIN_SHARED, sq / shared, np.inf)
        np.fill_diagonal(d, np.inf)
        for i, bsid in enumerate(ids):
            order = np.argsort(d[i])[:PEERS]
            peers = [ids[j] for j in order if d[i, j] <= MAX_DISTANCE]
            if len(peers) >= 3:
                out[bsid] = peers
    return out
