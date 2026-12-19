"""What Ontario graduates earned two years after graduating, as college profiles, university profiles and approval pages show it.

Every page reads the same cell of site/data/earnings.json here, by Statistics Canada's category and the two-digit field, so
a profile and an approval page can't disagree. A cell that isn't published says so: no page falls back to another field,
another credential or "all fields".
"""
from i18n import _
import i18n
from pipeline import sources
from pipeline.ps_earnings import CRED_QUAL, cell


def line(site, qual: int, code: str, title: str) -> dict:
    """One category and field: the median, or the sentence that says why there isn't one."""
    c = cell(site.earn, "two", qual, code) or {"median": None, "why": "not_in_table"}
    note = None
    if c["median"] is None:
        note = (_("Statistics Canada does not publish this figure: too few graduates.") if c["why"] == "suppressed"
                else _("Statistics Canada does not publish this figure."))
    return {"qual": qual, "code": code, "median": c["median"], "field_label": title, "credential_label": _(site.EARN_A[qual]), "note": note}


def period(site) -> dict:
    """The graduating class, income year, source and publication month that every figure is shown with."""
    two = site.earn["tables"]["two"]
    return {"cohort": two["cohort"], "measured": two["measured"], "source_id": two["id"],
            "landing": site.sources[two["id"]]["landing"], "published_label": site.ps_published(two["id"])}


def profile(site, inst: dict) -> dict | None:
    """A college's or university's fields, chosen by the pipeline (ps_earnings.attach)."""
    e = inst.get("earnings")
    if not e or not e["lines"] or not site.earn:
        return None
    fr = i18n.CURRENT.lang == "fr"
    lines = [{**x, **line(site, x["qual"], x["code"], x["field_fr"] if fr else x["field"])} for x in e["lines"]]
    return {**e, **period(site), "lines": lines, "n_skipped": len(e["skipped"])}


def for_approvals(site) -> dict:
    """{(credential, field): view} for approval pages, made once per language. A pair that isn't here gets no section: the
    credential has no Statistics Canada category, or the table doesn't carry the field."""
    if not site.earn:
        return {}
    shared, lang = period(site), i18n.CURRENT.lang
    titles = {k: v[lang] for k, v in site.cprog["cip_titles"].items() if k in sources.EARNINGS_FIELDS}
    by_qual = {(q, k): {**shared, **line(site, q, k, t)} for q in set(CRED_QUAL.values()) for k, t in titles.items()}
    return {(cred, k): by_qual[q, k] for cred, q in CRED_QUAL.items() for k in titles}
