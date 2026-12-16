"""One campus eligibility rule shared by the pipeline and the static site."""
PIN_KINDS = frozenset({"main", "campus", "partner", "at-other-institution"})


def discoverable(campus: dict) -> bool:
    return campus["status"] == "open" and campus["kind"] in PIN_KINDS


def mapped(campus: dict) -> bool:
    return discoverable(campus) and bool(campus.get("pin"))


def coverage(institutions, programs):
    """Denominators include only open physical sites and approved credit rows."""
    campuses = [c for i in institutions for c in i["campuses"]]
    eligible = [c for c in campuses if discoverable(c)]
    rows = [p for group in programs["colleges"].values() for p in group]
    return {
        "campuses": len(campuses),
        "eligible": len(eligible),
        "pins": sum(map(mapped, eligible)),
        "missing_address": sum(not c.get("address") for c in eligible),
        "unplaced": sum(bool(c.get("address")) and not mapped(c) for c in eligible),
        "inactive": sum(c["status"] != "open" for c in campuses),
        "fees": sum(bool(i.get("fees")) for i in institutions),
        "non_credit": sum(p["non_credit"] for p in rows),
        "missing_ministry_code": sum(not p["non_credit"] and not p["mtcu"] for p in rows),
    }
