"""Facts shown side by side: the figure rows on /postsecondary/compare/ and the facts on the directory cards. Values come
from the profiles' own views, so a page that compares can't differ from the profile. Nothing here orders institutions."""
from collections import defaultdict

import explorer
import ps_profile
import ps_subjects_pages
import i18n
from i18n import _

TOP_FIELDS = 5
TOP_SUBJECTS = 3


def definitions() -> dict:
    """The rows in page order. `hash` is the profile section a figure comes from; `osap` rows sit beside the Crown credit."""
    def row(key, label, kind, section, **kw):
        return {"key": key, "label": label, "kind": kind, "hash": section, **kw}

    change = row("change", _("Change in fall headcount"), "change", "students")
    international = row("international", _("International share"), "percent", "students")
    osap = [row("osap_default", _("OSAP loan default rate"), "percent", "osap", osap=True),
            row("osap_rap", _("Used the Repayment Assistance Plan"), "percent", "osap", osap=True)]
    return {
        "college": [row("headcount", _("Fall headcount"), "count", "students"), change, international, *osap],
        "university": [
            row("headcount", _("Fall headcount"), "count", "students"), change,
            row("undergraduate", _("Undergraduate share"), "percent", "who-studies"), international,
            row("first_year", _("Undergraduates in year 1 of study"), "percent", "who-studies"),
            row("age_25_plus", _("Undergraduates aged 25 and older"), "percent", "who-studies"),
            row("fields", _("Largest fields of study"), "fields", "study"),
            row("credentials", _("Credentials awarded"), "count", "study"),
            row("stem", _("Credentials in STEM fields"), "percent", "study"),
            row("ratio", _("Full-time enrolments for each full-time teacher"), "ratio", "staff"), *osap],
        "credit": _("Source: OSAP default rates and Repayment Assistance Plan usage rates, Ontario Ministry of Colleges and Universities. © King’s Printer for Ontario. Reproduced for non-commercial use; the figures are shown as published."),
    }


def change(trend: list[dict]) -> dict:
    """Last year minus first. A hidden count makes a total a minimum, and only a minimum in the last year alone still
    gives a true "at least": with one in the first year the real change could be smaller."""
    first, last = trend[0]["total"], trend[-1]["total"]
    if first["n"] is None or last["n"] is None or first["note"]:
        return {"value": None}
    n = last["n"] - first["n"]
    if last["note"] and n < 0:  # "at least 50 fewer" would say the opposite of what is known
        return {"value": None}
    return {"value": n, "pct": round(100 * n / first["n"], 1) if first["n"] else None, "note": last["note"]}


def international_share(latest: dict) -> dict:
    """"about" when the total itself leaves out a hidden count: the share could then be too high or too low."""
    total, part = latest["total"], latest["international"]
    if not total["n"] or part["n"] is None:
        return {"value": None}
    return {"value": round(100 * part["n"] / total["n"], 1), "note": "about" if total["note"] else part["note"]}


def figures(site, inst: dict) -> dict:
    """{row key: figure}, its note "at_least" or "about" where the number needs one. Two figures stand side by side only when source, period, population and Ontario's figure are
    equal (ps-comparison-table.js). A missing key has no record; a null value was hidden or can't be worked out."""
    college = inst["type"] == "college"
    ministry, statcan = _("Ministry of Colleges and Universities"), _("Statistics Canada")
    latest, trend, out = inst["latest"], inst["trend"], {}
    students = _("Full-time students") if college else _("Undergraduate and graduate students")
    fall = _("fall {year}", year=latest["year"])

    def add(key, values, population, period, source, by, ontario=None, ontario_at_least=False):
        out[key] = {k: v for k, v in {**values, "population": population, "period": period, "source": source, "by": by,
                                      "ontario": ontario, "ontario_at_least": ontario_at_least}.items() if v is not None and v is not False}

    enrol = inst["enrolment_source"]
    add("headcount", {"value": latest["total"]["n"], "note": latest["total"]["note"]}, students, fall, enrol, ministry)
    add("change", change(trend), students, _("fall {first} to fall {last}", first=trend[0]["year"], last=trend[-1]["year"]), enrol, ministry)
    add("international", international_share(latest), _("Share of full-time students") if college else _("Share of all students"), fall, enrol, ministry)

    if o := inst.get("osap"):
        for key, value, ontario in (("osap_default", "rate", "ontario"), ("osap_rap", "rap", "ontario_rap")):
            add(key, {"value": o[value]}, _("Former students with an OSAP loan"),
                _("last year of OSAP {last}, loans checked in July {year}", last=site.ps_osap_last(inst), year=o["year"]), o["source_id"], ministry, o[ontario])
    if college:
        return out

    study, profile = site.ps_study_view(inst) or {}, ps_profile.view(site, inst)
    if d := study.get("detail"):
        year = _("fall {year}", year=d["year"])
        level = study["levels"][0]
        add("undergraduate", {"value": level["pct"], "note": "about" if level.get("about") else None}, _("Share of all students"), year, d["source_id"], ministry, level["ontario"])
        add("fields", {"value": [{"label": x["label"], "path": x["path"]} for x in study["fields_top"][:TOP_FIELDS]]},
            _("Up to five, in each university’s own order"), year, d["source_id"], ministry)
    if profile:
        for key, r in zip(("first_year", "age_25_plus"), profile["students"]["undergraduates"]):
            add(key, {"value": r["pct"], "note": r["note"]}, _("Share of undergraduates"), _("fall {year}", year=site.subjects["year"]),
                site.subjects["source_id"], ministry, r["ontario"], r["ontario_at_least"])
    if g := study.get("grads"):
        add("credentials", {"value": g["total"]}, _("Certificates, diplomas and degrees"), g["year"], g["source_id"], statcan, g["ontario"]["total"])
        add("stem", {"value": g["stem_pct"]}, _("Share of credentials awarded"), g["year"], g["source_id"], statcan, g["ontario"]["stem_pct"])
    if ratio := (inst.get("ucass") or {}).get("ratio"):
        add("ratio", {"value": ratio["value"]}, _("Full-time program enrolments and teaching staff"), ratio["year"].replace("/", "-"),
            f"{inst['ucass']['source_id']}+{inst['psis_enrol']['source_id']}", statcan, (ratio["ontario"] or {}).get("value"))
    return out


def has_residents(site, inst: dict) -> bool:
    """Residents are counted among a university's undergraduates, which the profile says beside its shares."""
    return bool(site.subjects) and any(r["id"] == inst["id"] for s in site.subjects["residencies"].values() for r in s["rows"])


def top_subjects(site) -> dict[str, list[dict]]:
    """{university: its largest subjects}, undergraduate and graduate counts added, residencies left out. A subject whose
    counts are all hidden comes last; A to Z among equals."""
    lang = i18n.CURRENT.lang
    held = defaultdict(list)
    for code, s in (site.subjects or {"subjects": {}})["subjects"].items():
        for r in s["rows"]:
            n = sum((r[key] or {}).get("n") or 0 for key in ("undergraduate", "graduate"))
            held[r["id"]].append((-n, ps_subjects_pages.az(s[lang]), code, s[lang]))
    return {uid: [{"label": label, "href": ps_subjects_pages.subject_href(code, uid) if site.cprog else None}
                  for _n, _key, code, label in sorted(rows)[:TOP_SUBJECTS]] for uid, rows in held.items()}


def cards(site) -> dict[str, dict]:
    """{institution: the facts on its directory card (_ps-card.html)}."""
    subjects, out = top_subjects(site), {}
    for inst in site.ps.values():
        college = inst["type"] == "college"
        main = next((c["city"] for c in inst["campuses"] if c["kind"] == "main" and explorer.discoverable(c)), None)
        rows = (site.cprog or {"colleges": {}})["colleges"].get(inst["id"]) if college else None
        out[inst["id"]] = {"type": inst["type"], "city": main, "language": inst.get("language"), "year": inst["latest"]["year"], "headcount": inst["latest"]["total"],
                           "programs": sum(not p["non_credit"] for p in rows) if rows else None, "subjects": subjects.get(inst["id"], [])}
    return out


def card_sources(site, kind: str) -> dict:
    """The sources named once above a list of cards."""
    inst = next(i for i in site.ps.values() if i["type"] == kind)
    return {"type": kind, "enrolment": site.sources[inst["enrolment_source"]], "programs": site.cprog["source"] if site.cprog else None,
            "date": site.ps_programs_date() if site.cprog else None}
