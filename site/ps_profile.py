"""What a university's profile shows from site/data/university-subjects.json (pipeline/ps_subjects.py): its subjects, the
program names it reported, its programs with a college, and who its students are. Lists are one university's own,
largest first or A to Z; nothing here compares two universities."""
import explorer
import i18n
from i18n import _

TOP = 10  # rows shown before a "Show all" fold
LEVELS = (("undergraduate", "Undergraduate"), ("graduate", "Graduate"))
CREDENTIALS = {"degree": "Degree", "diploma": "Diploma", "certificate": "Certificate",
               "other": "Another type of credential", "not_applicable": "Credential not applicable"}


def subject_path(code: str, subject: dict) -> str | None:
    """A subject has its own page only where two or more universities report it."""
    if subject["n_universities"] < 2:
        return None
    return f"{explorer.UNIVERSITIES}subjects/{code.replace('.', '-')}/"


def _split(rows: list[dict]) -> dict:
    """Largest first, the suppressed counts last, A to Z among equals."""
    rows = sorted(rows, key=lambda r: (-(r["n"] or 0), explorer.alpha(r["label"])))
    return {"n": len(rows), "top": rows[:TOP], "rest": rows[TOP:]}


def _subjects(data: dict, uid: str) -> tuple[list[dict], dict | None]:
    """(one list for each level, the residencies, which have no level)."""
    lang = i18n.CURRENT.lang

    def held(group: str, key: str) -> list[dict]:
        return [{**r[key], "code": code, "label": s[lang], "path": subject_path(code, s) if group == "subjects" else None}
                for code, s in data[group].items() for r in s["rows"] if r["id"] == uid and r.get(key)]

    levels = [{"key": key, "label": _(label), **_split(held("subjects", key))} for key, label in LEVELS]
    residents = held("residencies", "residents")
    return [x for x in levels if x["n"]], _split(residents) if residents else None


def _by_level(rows: list[dict]) -> list[dict]:
    out = []
    for key, label in LEVELS:
        mine = sorted((r for r in rows if r["level"] == key), key=lambda r: explorer.alpha(r["name"]))
        if mine:
            out.append({"key": key, "label": _(label), "rows": mine})
    return out


def names_lang(inst: dict) -> str | None:
    """The language of the reported names, for screen readers: only where the university, and every campus with a
    language of its own, teaches in one language. Never worked out from a name."""
    spoken = {inst.get("language")} | {c["language"] for c in inst["campuses"] if c.get("language")}
    return {"English": "en", "French": "fr"}.get(spoken.pop()) if len(spoken) == 1 else None


def _students(data: dict, uid: str, inst: dict) -> dict:
    """Shares beside Ontario's. Ontario's sum skips the same suppressed counts, so it is a minimum when any university's is.
    Where this university's own total leaves out a hidden count, its shares are "about": the total they divide by is too small."""
    unis, mine = data["universities"], data["universities"][uid]
    partial = inst["latest"]["total"]["note"] == "at_least"
    partial_undergraduates = ((inst.get("detail") or {}).get("levels") or {}).get("Undergraduate", {}).get("note") == "at_least"

    def row(label, cell, everyone, about):
        return {"label": label, "pct": cell["pct"], "note": "about" if about and cell["pct"] is not None else cell["note"], "ontario": cell["ontario_pct"],
                "ontario_at_least": any(c and c["note"] for c in everyone)}

    held = [{c["key"]: c for c in u["credentials"]} for u in unis.values()]
    return {
        "undergraduates": [row(_("Undergraduates in year 1 of study"), mine["first_year"], [u["first_year"] for u in unis.values()], partial_undergraduates),
                           row(_("Undergraduates aged 25 and older"), mine["age_25_plus"], [u["age_25_plus"] for u in unis.values()], partial_undergraduates)],
        "credentials": [row(_(CREDENTIALS[c["key"]]), c, [h.get(c["key"]) for h in held], partial) for c in mine["credentials"]],
        "approximate": partial,
    }


def partnerships(site, inst: dict) -> list[dict]:
    """The programs whose name in the Ministry's file names a college, seen from either side, A to Z."""
    if not site.subjects:
        return []
    here, other = ("university", "college") if inst["type"] == "university" else ("college", "university")
    rows = [{"name": p["program"], "n": p["n"], "note": p.get("note"), "partner": site.ps_name(site.ps[p[other]]), "path": site.ps_href(site.ps[p[other]])}
            for p in site.subjects["partnerships"] if p[here] == inst["id"]]
    return sorted(rows, key=lambda r: (explorer.alpha(r["name"]), explorer.alpha(r["partner"])))


def page_sources(site, inst: dict, partners: list[dict]) -> list[dict]:
    """The page's source rows. A college with a partnership also cites the universities' enrolment file."""
    if not partners or any(s["source_id"] == site.subjects["source_id"] for s in inst["sources"]):
        return inst["sources"]
    return [*inst["sources"], site.sources[site.subjects["source_id"]]]


def view(site, inst: dict) -> dict | None:
    data = site.subjects
    if not data or inst["type"] != "university":
        return None
    mine = data["universities"][inst["id"]]
    levels, residencies = _subjects(data, inst["id"])
    return {"levels": levels, "residencies": residencies,
            "programs": _by_level(mine["programs"]), "n_programs": len(mine["programs"]),
            "hidden": _by_level(mine["programs_suppressed"]), "n_hidden": len(mine["programs_suppressed"]),
            "names_lang": names_lang(inst), "students": _students(data, inst["id"], inst)}


def menu(*, college, programs, partners, former, tuition, kpis, ougs, survey, kpi_page, earn, study, profile, staff) -> list[dict]:
    """The page menu: each section, then the headings inside it that this page really has."""
    detail = study and study["detail"]

    def item(anchor, label, *subs):
        return {"id": anchor, "label": label, "subs": [{"id": i, "label": text} for shown, i, text in subs if shown]}

    work = [(True, f"kpi-{k['key']}", k["label"]) for k in kpis] if college else [(ougs, "ougs-six_months", _("Employment after graduating"))]
    sections = [
        item("overview", _("Overview")),
        programs and item("programs", _("Programs"), (partners and college, "partnerships", _("Programs with a university"))),
        item("campuses", _("Campuses"), (former, "campus-history", _("Campus history"))),
        item("admissions", _("Admissions")),
        item("costs", _("Fees and financial aid"), (True, "aid", _("Official fees and aid resources")), (tuition, "tuition", _("Average tuition"))),
        item("student-support", _("Student support")),
        item("international", _("International students")),
        item("outcomes", _("Graduate outcomes"), *work,
             (survey, "further-study", _("Further study and job match")),
             (kpi_page and not college, "grad-rate", _("Graduation rate")),
             (earn, "earnings", _("Earnings by field"))),
        item("institutional-data", _("Institutional data"),
             (True, "students", _("Students each year")),
             (study, "study", _("What students study")),
             (detail and profile, "subjects", _("Subjects")),
             (detail and profile, "program-names", _("Program names")),
             (detail and partners and not college, "partnerships", _("Programs with a college")),
             (detail, "who-studies", _("Who the students are")),
             (True, "osap", _("Student loans")),
             (staff or not college, "staff", _("Teaching staff"))),
        item("sources", _("Sources")),
    ]
    return [s for s in sections if s]
