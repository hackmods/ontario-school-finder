"""Family-facing views built from the pipeline output and the hand-checked board records.

Kept apart from generate.py so the rules are small, testable functions:
- `grades_offered` reads the Ministry's grade range ("JK-8") into the grades a school offers;
- `program_badges` is the one program vocabulary used on school pages, board lists and Compare
  (lib.js has the same labels for search results and map popups; a test keeps them in step);
- `BoardInfo` serves the records in site/board-info/ (one file per board) to each school by board, level and program;
- `visit_questions` turns verified facts into questions to ask on a visit. No model, no guessing.
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

import i18n
from i18n import _

GRADE_ORDER = ["JK", "K"] + [str(i) for i in range(1, 13)]
GRADE_LABEL = {"JK": "Junior kindergarten", "K": "Senior kindergarten", **{str(i): f"Grade {i}" for i in range(1, 13)}}


def entry_grades(records: list[dict], program: str = "french-immersion") -> list[str] | None:
    """Every entry grade a board publishes for a program (early and middle Immersion can both apply), in grade order."""
    grades = {g for r in records if r.get("program") == program for g in (r.get("facts") or {}).get("entry_grades", [])}
    return [g for g in GRADE_LABEL if g in grades] or None


def grade_words(grades: list[str]) -> str:
    """["K", "4"] -> "Senior kindergarten or Grade 4"."""
    labels = [_(GRADE_LABEL[g]) if g in GRADE_LABEL else _("Grade {n}", n=g) for g in grades]
    out = labels[0] if labels else ""
    for lab in labels[1:]:
        out = _("{a} or {b}", a=out, b=lab)
    return out

# One program vocabulary everywhere (keep in step with PROGRAM_LABELS in site/static/js/lib.js).
PROGRAM_LABELS = {
    "french-language": "French-language school",
    "french-immersion": "French Immersion",
    "extended-french": "Extended French",
    "shsm": "Specialist High Skills Major",
    "ap": "Advanced Placement (AP)",
    "ib": "International Baccalaureate (IB)",
}
# IB programmes, in the order a student meets them (codes as the IB Schools of Ontario list writes them)
IB_NAMES = {"PYP": "Primary Years", "MYP": "Middle Years", "DP": "Diploma", "CP": "Career-related"}
PROGRAM_HELP = {
    "french-language": "A school of a French-language board: students learn in French all day. This is French-language education, not French as a second language.",
    "french-immersion": "French as a second language in an English-language school: most subjects taught in French, at least half of the day.",
    "extended-french": "French as a second language in an English-language school: some subjects taught in French, at least a quarter of the day.",
    "shsm": "A bundle of high-school courses, certifications and work experience in one career sector, recorded on the diploma.",
    "ap": "University-level high-school courses designed by the College Board, with exams in May; good results can earn university credit or placement. Listed when at least one of the school's AP courses is authorized for this school year.",
    "ib": "International Baccalaureate programmes: Primary Years (to about Grade 6), Middle Years (about Grades 6 to 10), the Diploma (Grades 11 and 12) and Career-related.",
}

# Programs a board itself says run inside a school building, from its own published lists (site/board-info
# school_programs; docs/special-ed-sources.md): special education classes, where entry is decided by the board through
# an Identification, Placement and Review Committee (IPRC), and before- and after-school programs the board runs
# itself. They are not program badges or "Sources differ" notes. Special education classes are never a search flag or
# a Compare row (placement is the board's); a board-run before/after program counts in the before/after filter and
# Compare row next to licensed sites (generate.building_flags, flag bab).
BUILDING_PROGRAMS = ("special-ed-class", "board-before-after")
# Kinds of special education class, as boards group them (the board's own wording is kept next to it, in "label").
SPECIAL_ED_TYPES = {
    "gifted": "Gifted",
    "autism": "Autism",
    "intellectual": "Developmental or intellectual disability",
    "learning": "Learning disability",
    "behaviour": "Behaviour",
    "language": "Language and communication",
    "deaf-hh": "Deaf or hard of hearing",
    "vision": "Blind or low vision",
    "physical": "Physical or medical needs",
    "multiple": "Multiple exceptionalities",
    "general": "Special education class",
}
BEFORE_AFTER = {"before": "Before school", "after": "After school"}

# Key dates a board publishes (site/board-info/<board>.json "key_dates"). Hand-collected, so an item is shown only
# once a second reader has checked it against the board's page (second_reader is empty until then). The label is
# the family's question; the summary is the board's answer in our words, with the page it came from and the date
# we read it.
KEY_DATE_KINDS = {
    "kindergarten_registration": "Kindergarten registration",
    "french_immersion_intake": "French Immersion registration",
    "course_selection": "Secondary course selection",
    "first_day": "First day of school",
    "last_day": "Last day of school",
    "pa_days": "PA days (no school for students)",
}
LEVELS_ALL = ("elementary", "secondary")


# The glossary (/glossary/). No definition is invented: each one is the wording the site already uses on its school,
# board, college, guide and methodology pages (the place it comes from is in "from"), or a pointer to the page that
# explains it. "abbr" is the short form a school page links to the glossary (see generate.link_terms); terms added
# later leave it None, so a school page never carries more than a handful of dotted links. "chip" is a short label
# for the index at the top of the page when the term is long. "group" files the term
# under one of GLOSSARY_GROUPS; within a group the page lists terms A to Z in its own language.
GLOSSARY_GROUPS = [
    ("schools", "Schools and boards"),
    ("figures", "Results and figures"),
    ("post-secondary", "Colleges and universities"),
]
GLOSSARY = [
    # ---- schools and boards
    {"key": "bsid", "group": "schools", "abbr": "BSID", "term": "School number (BSID)",
     "def": "The Ministry of Education's number for a school. A school's page on this site uses it as its address, so the address does not change.",
     "from": "For school boards, “Linking to and citing a page”", "see": [("For school boards", "/for-school-boards/#cite", False)]},
    {"key": "otg", "group": "schools", "abbr": "OTG", "term": "Capacity (on-the-ground, OTG)",
     "def": "Capacity is the building's space as the board's plan counts it, not open seats in a grade or program; forecasts are the board's.",
     "from": "School pages, “Figures from the plan”", "see": []},
    {"key": "shsm", "group": "schools", "abbr": "SHSM", "term": "Specialist High Skills Major (SHSM)",
     "def": "A bundle of high-school courses, certifications and work experience in one career sector, recorded on the diploma.",
     "from": "School pages, program badges", "see": [("Find high schools by SHSM sector", "/guides/shsm/", False)]},
    {"key": "iprc", "group": "schools", "abbr": "IPRC", "term": "Identification, Placement and Review Committee (IPRC)",
     "def": "The board's committee through which a child is placed in a special education class. Entry is decided by the board, not by choosing or registering at a school.",
     "from": "School pages, “Special education classes”", "see": [("Special education in Ontario (Ontario.ca)", "https://www.ontario.ca/page/special-education", True)]},
    {"key": "iep", "group": "schools", "abbr": "IEP", "term": "Individual Education Plan (IEP)",
     "def": "Individual Education Plans are explained on Ontario.ca's page about special education in Ontario, with the Identification, Placement and Review Committees that decide placement.",
     "from": "School pages, “Supports”", "see": [("Special education in Ontario (Ontario.ca)", "https://www.ontario.ca/page/special-education", True)]},
    {"key": "french-programs", "chip": "French programs", "group": "schools", "abbr": None, "term": "French Immersion, Extended French and Core French",
     "def": "French Immersion is French as a second language in an English-language school: most subjects taught in French, at least half of the day. Extended French is French as a second language in an English-language school: some subjects taught in French, at least a quarter of the day. Core French is French taught as a subject.",
     "from": "School pages, “Programs”", "see": [("French Immersion entry grades by school board", "/guides/french-immersion-by-board/", False)]},
    {"key": "french-language-school", "group": "schools", "abbr": None, "term": "French-language school",
     "def": "Students learn in French all day. That is French-language education for families with French-language rights, which is different from French Immersion (French as a second language in an English-language school).",
     "from": "School pages, “Programs”", "see": []},
    {"key": "school-board", "chip": "School boards", "group": "schools", "abbr": None, "term": "School board and school system",
     "def": "Ontario has four publicly funded systems: English public, English Catholic, French public and French Catholic. Each area of the province is served by one board from each system, plus a few small school authorities and provincial schools.",
     "from": "School boards", "see": [("School boards", "/boards/", False)]},
    {"key": "attendance-boundary", "chip": "Attendance boundary", "group": "schools", "abbr": None, "term": "Attendance boundary (designated school)",
     "def": "School attendance boundaries are set by each board and change over time. Only the board decides which school serves an address. Distance, postal code and the map are not a guarantee.",
     "from": "Home; school pages, “Attendance and registration”", "see": [("Map areas", "/methodology/#boundaries", False)]},
    {"key": "postal-area", "chip": "Postal area (FSA)", "group": "schools", "abbr": None, "term": "Postal area (forward sortation area, FSA)",
     "def": "A forward sortation area is the first three characters of a postal code, like L2S. Postal areas are Canada Post delivery areas mapped by Statistics Canada. They are not school attendance boundaries.",
     "from": "Postal areas; postal-area pages", "see": [("Postal areas", "/areas/", False)]},
    {"key": "kindergarten", "chip": "Kindergarten", "group": "schools", "abbr": None, "term": "Junior and senior kindergarten (JK, SK)",
     "def": "The two grades before Grade 1 in a school's grade range: junior kindergarten (JK) and senior kindergarten (SK), which the Ministry's lists write as K.",
     "from": "School pages, “Attendance and registration”", "see": []},
    {"key": "program-school", "group": "schools", "abbr": None, "term": "Program school",
     "def": "Program schools are matched with other program schools: a school that families most likely choose for French Immersion is compared with schools like that.",
     "from": "School pages, “Schools like this one”", "see": []},
    {"key": "ap-ib", "chip": "AP and IB", "group": "schools", "abbr": None, "term": "Advanced Placement (AP) and International Baccalaureate (IB)",
     "def": "Advanced Placement (AP) courses are authorized by the College Board; an International Baccalaureate (IB) programme is offered by schools on the IB Schools of Ontario member list. A tag says a school offers the program, not how its students did.",
     "from": "Guide: Advanced Placement and IB schools", "see": [("Advanced Placement and IB schools", "/guides/ap-ib-schools/", False)]},
    {"key": "dual-credit", "chip": "Dual credit, co-op, OYAP", "group": "schools", "abbr": None, "term": "Dual credit, co-op and the Ontario Youth Apprenticeship Program (OYAP)",
     "def": "No list this site reads covers them, so ask the school: can students take a college course for a high school credit, do a co-op placement, or start an apprenticeship while in high school, and how do they sign up?",
     "from": "Guide: After high school, “In high school: programs that point the way”", "see": [("After high school", "/guides/after-high-school/#in-high-school", False)]},
    {"key": "ossd", "chip": "OSSD", "group": "schools", "abbr": None, "term": "Ontario Secondary School Diploma (OSSD)",
     "def": "Passing the Grade 10 literacy test (OSSLT), or the literacy course that replaces it, is needed to graduate. The Ministry inspects private high schools that offer credits toward the diploma.",
     "from": "Guide: How to read EQAO results; private school pages", "see": [("How to read EQAO results", "/guides/reading-eqao-results/#what", False)]},
    {"key": "seac", "chip": "SEAC", "group": "schools", "abbr": None, "term": "Special Education Advisory Committee (SEAC)",
     "def": "The Special Education Advisory Committee advises the board on special education programs and services.",
     "from": "School pages, “Learning supports”, from the board's own pages", "see": []},
    {"key": "earlyon", "chip": "EarlyON", "group": "schools", "abbr": None, "term": "EarlyON Child and Family Centre",
     "def": "Free drop-in programs for children up to age 6 with a parent or caregiver.",
     "from": "Map, “EarlyON”", "see": []},
    # ---- results and figures
    {"key": "eqao", "group": "figures", "abbr": None, "term": "EQAO",
     "def": "EQAO (the Education Quality and Accountability Office) gives the same reading, writing and math assessments to every Ontario student in Grades 3, 6 and 9, plus the Grade 10 literacy test (OSSLT). The number we show is the share of a school’s students who met the provincial standard.",
     "from": "Home, “What EQAO results are — and what they aren’t”", "see": [("How to read EQAO results", "/guides/reading-eqao-results/", False)]},
    {"key": "provincial-standard", "group": "figures", "abbr": None, "term": "Provincial standard",
     "def": "The standard is a target for being ready for the next grades. EQAO says it is not a pass or a fail, and these results are not on the report card. The OSSLT is different: each student is either successful or not yet successful.",
     "from": "Guide: How to read EQAO results", "see": [("How to read EQAO results", "/guides/reading-eqao-results/#standard", False)]},
    {"key": "osslt", "chip": "OSSLT", "group": "figures", "abbr": None, "term": "Ontario Secondary School Literacy Test (OSSLT)",
     "def": "The Grade 10 literacy test. Passing it, or the literacy course that replaces it, is needed to graduate.",
     "from": "Guide: How to read EQAO results, “What EQAO tests”", "see": [("How to read EQAO results", "/guides/reading-eqao-results/#what", False)]},
    {"key": "student-experience", "chip": "Student experience", "group": "figures", "abbr": None, "term": "Student experience (EQAO questionnaire)",
     "def": "Share of students who agreed, from EQAO’s questionnaire: students’ own views, not a measure of a school’s quality. Grades use different answer scales, so compare within a grade only.",
     "from": "Compare, “Student experience”", "see": []},
    {"key": "median-school", "group": "figures", "abbr": None, "term": "Median school",
     "def": "The middle value among the board's schools that have a result for that assessment and year (shown only when at least 3 schools have one). It is not the same as the official percentage of all students in a board or the province: a large school and a small school count the same.",
     "from": "How it works, “Board and Ontario comparisons”", "see": [("Board and Ontario comparisons", "/methodology/#medians", False)]},
    {"key": "calculated", "group": "figures", "abbr": None, "term": "Calculated by this site",
     "def": "A figure this site computes rather than copies: the board and Ontario comparison lines beside each school, computed from the same Ministry file and year, or a postal area's density (population ÷ land area in the boundary file).",
     "from": "How it works, “Board and Ontario comparisons”; postal-area pages", "see": [("Board and Ontario comparisons", "/methodology/#medians", False)]},
    {"key": "withheld", "chip": "Missing values", "group": "figures", "abbr": None, "term": "Missing and withheld values (—, <10, N/R)",
     "def": "“—” means no value for that school and year. <10 means fewer than 10 students: the exact number is withheld to protect privacy, so a total that includes it is a minimum. Other codes, such as N/R, are explained in How it works.",
     "from": "Compare; How it works, “Codes for missing or withheld values”", "see": [("Codes for missing or withheld values", "/methodology/#codes", False)]},
    {"key": "census-2021", "group": "figures", "abbr": None, "term": "2021 Census",
     "def": "Statistics Canada’s 2021 Census for a postal area. It describes everyone who lives there, not only families at its schools.",
     "from": "Postal-area pages, “About the area”", "see": [("Postal areas", "/areas/", False)]},
    {"key": "lim-at", "group": "figures", "abbr": "LIM-AT", "term": "Low income (LIM-AT)",
     "def": "The figure “Children 0–17 in low income (LIM-AT, 2020)” on postal-area pages comes from Statistics Canada's 2021 Census. The census file gives its own definition of the measure.",
     "from": "Postal-area pages", "see": [("Sources and licences", "/methodology/#sources", False)]},
    # ---- colleges and universities
    {"key": "applying", "group": "post-secondary", "abbr": None, "term": "ontariocolleges.ca and OUAC",
     "def": "Ontario high school students apply to colleges through ontariocolleges.ca and to universities through the Ontario Universities’ Application Centre (OUAC). Programs, admission requirements, costs and aid rules are on those sites; this site doesn’t copy them.",
     "from": "College and university pages; Guide: After high school, “Applying and paying”", "see": [("After high school", "/guides/after-high-school/#applying", False)]},
    {"key": "osap", "group": "post-secondary", "abbr": None, "term": "OSAP",
     "def": "Ontario’s student financial aid. Each college and university page links to it.",
     "from": "Guide: After high school, “Applying and paying”", "see": [("After high school", "/guides/after-high-school/#applying", False)]},
    {"key": "osap-default", "chip": "Loan default rate", "group": "post-secondary", "abbr": None, "term": "Student loan default rate (OSAP)",
     "def": "Of the students with an OSAP loan who left a college or university after 2020-21 (their last year of OSAP), the share whose loan was in default by July 2023: they had missed payments under the loan’s terms. A default rate reflects many things besides the institution, such as the programs it offers and the jobs where its graduates live.",
     "from": "College and university pages, “Student loan default rate (OSAP)”", "see": []},
    {"key": "kpi", "chip": "KPI", "group": "post-secondary", "abbr": None, "term": "Key Performance Indicators (KPI)",
     "def": "Ontario’s Key Performance Indicators for colleges, shown beside the result for all Ontario colleges. Each year is the reporting year; it describes students who graduated the year before.",
     "from": "College pages, “Graduates”", "see": []},
    {"key": "graduation-rate", "group": "post-secondary", "abbr": None, "term": "Graduation rate",
     "def": "At a college, the students who finished their program within twice its length. At a university, the full-time students who started in a given fall and graduated within a set number of years. Graduation rates by university are not in any openly licensed file.",
     "from": "College and university pages, “Graduates”", "see": []},
    {"key": "sma", "chip": "Mandate agreement data", "group": "post-secondary", "abbr": None, "term": "Strategic Mandate Agreement (SMA) data",
     "def": "Ontario’s Strategic Mandate Agreement data (posted in 2021) has each university’s graduation rate for 2016-17 to 2018-19, but under Ontario.ca’s terms of use rather than an open licence, so this site links to it instead of copying it.",
     "from": "University pages, “Graduates”", "see": []},
    {"key": "cip", "group": "post-secondary", "abbr": None, "term": "Field of study (CIP)",
     "def": "The field is the program’s Classification of Instructional Programs title. A college page counts its approved programs by the first two digits of each program’s code: a count of programs, not of students.",
     "from": "College pages, “What the programs cover”; Search college programs", "see": [("Find a university subject", "/postsecondary/universities/subjects/", False)]},
    {"key": "credentials", "group": "post-secondary", "abbr": None, "term": "Credential types",
     "def": "Program levels as the Ministry’s list names them: Certificate, Diploma, Advanced Diploma, Graduate Certificate, Bachelor’s degree (Baccalaureate) and Master’s degree. Credentials awarded are counted by calendar year, by level and by STEM and BHASE grouping, randomly rounded to a multiple of 3.",
     "from": "College pages, “Programs”; How it works, “Sources and licences”", "see": [("Colleges and universities", "/colleges-universities/", False)]},
    {"key": "partner-campus", "chip": "Partner campuses", "group": "post-secondary", "abbr": None, "term": "Partner campus and affiliated college",
     "def": "Partner campuses are run with a private college that teaches the public college’s or university’s programs; affiliated colleges are separate institutions whose students the Ministry counts with their university.",
     "from": "College and university pages, “Campuses”", "see": []},
    {"key": "median-earnings", "chip": "Median earnings", "group": "post-secondary", "abbr": None, "term": "Median earnings by credential",
     "def": "The median employment income of Ontario graduates who reported employment income, two and ten years after they graduated, by the credential they earned. These are all Ontario graduates with that credential, in every field and at every institution, not those of any one school, college or university.",
     "from": "Guide: After high school, “What graduates earn, by credential”", "see": [("After high school", "/guides/after-high-school/#earnings", False)]},
    {"key": "indigenous-institutes", "chip": "Indigenous Institutes", "group": "post-secondary", "abbr": None, "term": "Indigenous Institutes and private career colleges",
     "def": "Indigenous Institutes are Indigenous-governed institutions, listed on this site apart from the public colleges and universities. Private career colleges are a separate kind of institution: check a college and its program in Ontario’s registry. This site’s map shows neither.",
     "from": "Colleges and universities", "see": [("Indigenous Institutes", "/postsecondary/other-pathways/indigenous-institutes/", False), ("Career colleges", "/postsecondary/other-pathways/career-colleges/", False)]},
]


def clock_label(hhmm: str) -> str:
    """"14:50" -> "2:50 p.m." in English, "14 h 50" in French."""
    h, m = (int(x) for x in hhmm.split(":"))
    if i18n.CURRENT.lang == "fr":
        return f"{h} h {m:02d}" if m else f"{h} h"
    return f"{(h % 12) or 12}:{m:02d} {'a.m.' if h < 12 else 'p.m.'}"

# How a missing value is described (never collapse these into "No" or an unexplained dash).
COVERAGE = {
    "reported": "Reported",
    "suppressed": "Withheld to protect privacy",
    "not_applicable": "Not applicable",
    "not_published": "Not published by the source",
    "not_collected": "Not yet collected for this board",
    "match_unresolved": "Not shown: two schools share this name in the source",
    "historical": "Historical only",
    "held_by_community": "Held by the community",
}


def grades_offered(grade_range: str | None) -> list[str] | None:
    """'JK-8' -> ['JK', 'K', '1', ..., '8']; None when the range is missing or unreadable (unknown, not "none")."""
    if not grade_range:
        return None
    m = re.fullmatch(r"\s*(JK|SK|K|\d{1,2})\s*-\s*(JK|SK|K|\d{1,2})\s*", grade_range.upper())
    if not m:
        return None
    lo, hi = (("K" if g == "SK" else g) for g in m.groups())
    if lo not in GRADE_ORDER or hi not in GRADE_ORDER:
        return None
    i, j = GRADE_ORDER.index(lo), GRADE_ORDER.index(hi)
    return GRADE_ORDER[i:j + 1] if i <= j else None


def grade_span_label(grade_range: str | None) -> str:
    g = grades_offered(grade_range)
    if not g:
        return _("Grades not listed in the Ministry's file")
    first = _(GRADE_LABEL[g[0]])
    return _("{first} to {last}", first=first, last=_(GRADE_LABEL[g[-1]])) if g[-1] not in ("JK", "K") else first


EARLIEST_OPEN_DATE = "1969-09-01"  # half of all schools carry this date: the list's floor, not a real opening


def opened_label(date_open: str | None) -> str | None:
    """The year a school number entered the Ministry's contact list. 1969-09-01 is the earliest date the list uses
    (about half of schools have it): it tells families nothing, so it is not shown (None), like a missing date.
    Never a building's age."""
    if not date_open or date_open <= EARLIEST_OPEN_DATE:
        return None
    return date_open[:4]


def _merged_badge(key: str, bl: dict, official: str | None, official_list: str, label: str | None = None) -> dict | None:
    """A program badge shown when the official list (official: its short source label) or the board's own list
    has the school, saying which. official_missing: only the board lists it, so the page says the sources differ
    and names the list that left it out (official_list)."""
    src = [x for x in (official, _("board's list") if key in bl else None) if x]
    if not src:
        return None
    return {"key": key, "label": label or _(PROGRAM_LABELS[key]), "source": src[0] if len(src) == 1 else _("{a} and {b}", a=src[0], b=src[1]),
            "official_missing": key in bl and not official, "official_list": official_list}


def program_badges(s: dict, board_listed: dict | None = None) -> list[dict]:
    """Badges for a school's programs, each with where it came from. board_listed: {program: entry} from board-info."""
    out = []
    if s.get("language") == "French":
        out.append({"key": "french-language", "label": _(PROGRAM_LABELS["french-language"]), "source": _("Ministry school list")})
    f = (s.get("programs") or {}).get("fsl") or {}
    bl = board_listed or {}
    fsl_src = lambda flag: _("Ministry FSL list {year}", year=f.get("year")) if f.get(flag) else None
    fsl_list = _("the Ministry’s preliminary {year} French as a second language list", year=f.get("year") or "2024-25")
    for key, flag in (("french-immersion", "immersion"), ("extended-french", "extended")):
        b = _merged_badge(key, bl, fsl_src(flag), fsl_list)
        if b:
            out.append(b)
    sh = (s.get("programs") or {}).get("shsm")
    if sh:
        n = len(sh["sectors"])
        out.append({"key": "shsm", "label": _("SHSM · 1 sector") if n == 1 else _("SHSM · {n} sectors", n=n), "source": _("Ministry SHSM list {year}", year=sh.get("year"))})
    ap = (s.get("programs") or {}).get("ap")
    n = len(ap["courses"]) if ap else 0
    b = _merged_badge("ap", bl, _("AP Course Ledger {year}", year=ap["year"]) if ap else None,
                      _("the College Board’s AP Course Ledger for {year}", year=AP_YEAR),
                      label=(_("AP · 1 course") if n == 1 else _("AP · {n} courses", n=n)) if ap else _("AP"))
    if b:
        out.append(b)
    ib = (s.get("programs") or {}).get("ib")
    b = _merged_badge("ib", bl, _("IB Schools of Ontario list") if ib else None, _("the IB Schools of Ontario member list"),
                      label=_("IB · {programmes}", programmes=", ".join(_(IB_NAMES[p]) for p in ib["programmes"])) if ib else _("IB"))
    if b:
        out.append(b)
    return out


AP_YEAR = "2026-27"  # the AP Course Ledger snapshot's school year (pipeline/sources.py AP_RESOURCE)


class BoardInfo:
    """site/board-info/: _meta.json plus one <board number>.json per board, served per school. Records are
    inherited from the board, filtered by the school's level (and program, for program records), plus anything
    recorded for the school itself and approved decisions that name it."""

    TOPICS = ["registration", "address_lookup", "program", "transfer", "transportation", "special_education", "seac",
              "accessibility", "newcomer", "planning", "achievement_plan", "involvement", "concerns"]

    def __init__(self, folder: Path, today: date | None = None):
        self.meta = json.loads((folder / "_meta.json").read_text(encoding="utf-8"))
        self.dates = None  # board_dates.BoardDates, set by the generator
        self.today = today or date.today()
        self.refresh = self.meta.get("refresh_days", {})
        self.boards: dict[str, dict] = {}
        self.schools: dict[str, dict] = {}
        self.decisions: list[dict] = []
        self.lists: dict[str, list[dict]] = {}
        # translations of records for French pages: site/board-info/fr/<board>.json, {record id: {summary, title}}
        # (machine translations; the English record is the reference). Language set by the generator per pass.
        self.lang = "en"
        self.tr: dict[str, dict[str, dict]] = {}
        for lang_dir in (d for d in folder.iterdir() if d.is_dir()):
            for p in lang_dir.rglob("B*.json"):  # fr/<board>.json, and fr/capacity/<board>.json for generated ones
                for rid, v in json.loads(p.read_text(encoding="utf-8")).items():
                    if not rid.startswith("_"):
                        self.tr.setdefault(lang_dir.name, {})[rid] = v
        for p in sorted(folder.glob("B*.json")):
            b = json.loads(p.read_text(encoding="utf-8"))
            num = b["board"]
            if p.stem != num:
                raise ValueError(f"{p.name} holds board {num}")
            self.boards[num] = b
            for bsid, s in (b.get("schools") or {}).items():
                self.schools[bsid] = s
            self.decisions += [{**d, "board": num} for d in b.get("decisions") or []]
            if b.get("school_programs"):
                self.lists[num] = b["school_programs"]

    @staticmethod
    def files(folder: Path) -> list[Path]:
        """Every file the site is built from (for the data version hash)."""
        return [folder / "_meta.json", *sorted(folder.glob("B*.json"))]

    def coverage(self) -> dict:
        """How many boards have records, and the range of dates they were checked."""
        checked = sorted(b.get("checked") for b in self.boards.values() if b.get("checked"))
        return {"boards": len(self.boards), "first": checked[0] if checked else None, "last": checked[-1] if checked else None}

    def localize(self, rec: dict) -> dict:
        """The record in the current language: a translated summary and title where one exists, else English."""
        tr = self.tr.get(self.lang, {}).get(rec["id"]) if self.lang != "en" else None
        if not tr:
            return rec
        return {**rec, **{k: v for k, v in tr.items() if k in ("summary", "title") and v}, "translated": True}

    def stale(self, rec: dict) -> bool:
        """True when a record is older than its lifecycle allows (deadlines go stale faster than rules)."""
        days = self.refresh.get(rec.get("lifecycle", "rules"), 365)
        return (self.today - date.fromisoformat(rec["verified"])).days > days

    def has_board(self, board: str) -> bool:
        return board in self.boards

    def key_dates(self, board: str, level: str | None = None, grades: str | None = None) -> dict | None:
        """The board's key dates that a second reader has checked, for one school level or (level None) for the whole
        board. None when there is nothing to show. Items still waiting for a second reader are counted, not shown.
        grades is a school's range ("1-8"): one without kindergarten doesn't show kindergarten registration."""
        b = self.boards.get(board)
        kd = (b or {}).get("key_dates") or {}
        order = list(KEY_DATE_KINDS)
        read = self.dates.items(board) if self.dates and b else []  # site/board-dates.json: newer, so it wins by kind
        newer = {i["kind"] for i in read}
        items = []
        for it in [i for i in kd.get("items", []) if i["kind"] not in newer]:
            lv = it.get("levels") or list(LEVELS_ALL)
            if level and level not in lv:
                continue
            if not (it.get("second_reader") or "").strip():
                continue
            loc = self.localize(it)
            items.append({"kind": it["kind"], "label": _(KEY_DATE_KINDS[it["kind"]]), "summary": loc["summary"], "url": it["url"],
                          "read": it["read"], "levels": lv, "all_levels": set(lv) == set(LEVELS_ALL),
                          "stale": self._old(it["read"])})
        for it in read:
            lv = it["levels"] or list(LEVELS_ALL)
            if not level or level in lv:
                items.append({**it, "label": _(KEY_DATE_KINDS[it["kind"]]), "levels": lv, "all_levels": set(lv) == set(LEVELS_ALL), "stale": self._old(it["read"])})
        offered = grades_offered(grades)
        if offered and not {"JK", "K"} & set(offered):
            items = [i for i in items if i["kind"] != "kindergarten_registration"]
        if not items:
            return None
        items.sort(key=lambda i: order.index(i["kind"]))
        return {"year": kd.get("school_year") or self.dates.year, "items": items, "board_name": b["name"]}

    def _old(self, read: str) -> bool:
        return (self.today - date.fromisoformat(read)).days > self.refresh.get("dates", 90)

    def school_council(self, board: str) -> dict | None:
        """The board's own school council page ({title, url, read}), shown once a second reader has checked it."""
        c = (self.boards.get(board) or {}).get("school_council")
        if not c or not (c.get("second_reader") or "").strip():
            return None
        return {"url": c["url"], "read": c["read"], "title": c.get("title") or "School councils"}

    def board_listed(self, s: dict) -> dict:
        """{program: {title, url, name_on_list, verified}} for programs the school's board lists it under."""
        out = {}
        for lst in self.lists.get(s["board_number"], []):
            if lst["program"] in BUILDING_PROGRAMS:
                continue
            if s["bsid"] in lst["schools"]:
                out[lst["program"]] = {"title": lst["title"], "url": lst["url"], "name_on_list": lst["schools"][s["bsid"]], "verified": lst["verified"]}
        return out

    def in_building(self, s: dict) -> dict:
        """Programs the school's board lists in this building ({"special_ed": [...], "before_after": [...]}), one entry
        per board list that names the school: the list's title, link, date checked and school year, the name as the
        board wrote it, and the classes (kind, its label in the page's language, the board's own wording) or the
        before/after options."""
        out: dict[str, list] = {"special_ed": [], "before_after": []}
        for lst in self.lists.get(s["board_number"], []):
            row = lst["schools"].get(s["bsid"]) if lst["program"] in BUILDING_PROGRAMS else None
            if not row:
                continue
            year = lst.get("source_date")  # "2026-27"; left out when the title already says it ("Plan 2026-2027")
            if year and (year in lst["title"] or f"{year[:4]}-{year[:2]}{year[5:]}" in lst["title"]):
                year = None
            base = {"title": lst["title"], "url": lst["url"], "verified": lst["verified"], "source_date": year,
                    "name_on_list": row["name"], "stale": (self.today - date.fromisoformat(lst["verified"])).days > self.refresh.get("rules", 365)}
            if lst["program"] == "special-ed-class":
                classes = []  # a board listing two identical classes at one school shows the kind once
                for c in row["classes"]:
                    c = {"type": c["type"], "type_label": _(SPECIAL_ED_TYPES[c["type"]]), "label": c.get("label") or ""}
                    if c not in classes:
                        classes.append(c)
                out["special_ed"].append({**base, "classes": classes})
            else:
                opts = [o for o in ("before", "after") if o in row.get("options", [])]
                out["before_after"].append({**base, "options": opts, "options_label": " · ".join(_(BEFORE_AFTER[o]) for o in opts)})
        return out

    def board_building(self, schools: list[dict]) -> dict:
        """The same lists for a whole board page: each kind of special education class with the schools that have it,
        the schools with a board-run before- or after-school program, and the board documents they come from."""
        kinds: dict[str, dict] = {}
        before_after, sources = [], {}
        for s in sorted(schools, key=lambda s: s["name"]):
            here = self.in_building(s)
            for e in here["special_ed"]:
                sources[e["url"]] = e
                for c in e["classes"]:
                    k = kinds.setdefault(c["type"], {"type": c["type"], "type_label": c["type_label"], "schools": []})
                    if not any(x["bsid"] == s["bsid"] for x in k["schools"]):
                        k["schools"].append({"bsid": s["bsid"], "name": s["name"]})
            for e in here["before_after"]:
                sources[e["url"]] = e
                if not any(x["bsid"] == s["bsid"] for x in before_after):
                    before_after.append({"bsid": s["bsid"], "name": s["name"], "options_label": e["options_label"]})
        order = list(SPECIAL_ED_TYPES)
        return {"special_ed": sorted(kinds.values(), key=lambda k: order.index(k["type"])), "before_after": before_after,
                "sources": [{k: e[k] for k in ("title", "url", "verified", "source_date", "stale")} for e in sources.values()]}

    def for_board(self, board: str) -> dict:
        b = self.boards.get(board)
        if not b:
            return {}
        by_topic: dict[str, list] = {}
        for r in b["records"]:
            by_topic.setdefault(r["topic"], []).append({**self.localize(r), "stale": self.stale(r)})
        return {"name": b["name"], "short": b.get("short") or b["name"], "topics": by_topic}

    def for_school(self, s: dict, offered: set[str]) -> dict:
        """Records for one school: board records for its level (program records only for programs it offers),
        the school's own records, and board decisions that name it."""
        b = self.boards.get(s["board_number"])
        by_topic: dict[str, list] = {}
        if b:
            for r in b["records"]:
                if s["level"] not in r.get("applies", ["elementary", "secondary"]):
                    continue
                if r.get("program") and r["program"] not in offered:
                    continue
                by_topic.setdefault(r["topic"], []).append({**self.localize(r), "stale": self.stale(r), "scope": "board"})
        for r in (self.schools.get(s["bsid"]) or {}).get("records", []):
            by_topic.setdefault(r["topic"], []).append({**self.localize(r), "stale": self.stale(r), "scope": "school"})
        for d in self.decisions:
            if s["bsid"] in d["schools"]:
                by_topic.setdefault(d["topic"], []).append({**self.localize(d), "stale": self.stale(d), "scope": "school"})
        return {"collected": bool(b), "board_name": b["name"] if b else s["board_name"], "topics": by_topic,
                "checked": b.get("checked") if b else None}


class BellTimes:
    """site/bell-times/<board number>.json: a board's own list of start and end times, transcribed by hand. A board's
    list is used only when checked_by names the second reader who compared every row with the board's document;
    until then nothing from it is shown. A school the list does not name says so (never a blank, never "none")."""

    def __init__(self, folder: Path):
        self.boards: dict[str, dict] = {}
        if folder.is_dir():
            for p in sorted(folder.glob("B*.json")):
                b = json.loads(p.read_text(encoding="utf-8"))
                if b["board"] != p.stem:
                    raise ValueError(f"{p.name} holds board {b['board']}")
                self.boards[b["board"]] = b

    @staticmethod
    def files(folder: Path) -> list[Path]:
        return sorted(folder.glob("B*.json")) if folder.is_dir() else []

    def checked(self, board: str) -> dict | None:
        b = self.boards.get(board)
        return b if b and (b.get("checked_by") or "").strip() else None

    def for_school(self, s: dict) -> dict | None:
        """{start, end, year, title, url, read, listed} for a school of a board whose list has been checked: listed False
        (and no times) when the list leaves the school out. None when the board has no checked list."""
        b = self.checked(s["board_number"])
        if not b:
            return None
        src = {"year": b["school_year"], "title": b["source"]["title"], "url": b["source"]["url"], "read": b["source"]["read"]}
        row = b["schools"].get(s["bsid"])
        if not row:
            return {**src, "listed": False}
        out = {**src, "listed": True, "start": clock_label(row["start"]), "end": clock_label(row["end"])}
        if row.get("label"):
            out["label"] = row["label"]
        return out


def visit_questions(s: dict, *, info: dict, badges: list[dict], offered: list[str] | None, class_status: dict | None,
                    has_childcare_here: bool, sq: list[dict]) -> list[str]:
    """Questions to ask the school or board, built only from facts on the page. Deterministic and short."""
    q = []
    keys = {b["key"] for b in badges}
    topics = info.get("topics", {})
    if offered:
        first = _("kindergarten") if offered[0] in ("JK", "K") else _(GRADE_LABEL[offered[0]])
        span = _("{first} to {last}", first=first, last=_(GRADE_LABEL[offered[-1]]))
        if i18n.CURRENT.lang == "fr":  # mid-sentence in French: "de 9e année à 12e année"
            span = span[:1].lower() + span[1:]
        q.append(_("Which grades will the school offer next year, and is there room in the grade my child is entering? (The Ministry lists {span}.)", span=span))
    if "french-immersion" in keys:
        prog = topics.get("program") or []
        entry = entry_grades(prog)
        if entry:
            q.append(_("How do families apply for French Immersion (the board lists entry in {grades}), when is the registration window, and is there a waitlist?", grades=grade_words(entry)))
        else:
            q.append(_("How do families apply for French Immersion, when is the registration window, and is there a waitlist?"))
        q.append(_("If my child lives outside this school's area, is transportation provided to the Immersion program?"))
    if topics.get("transfer"):
        q.append(_("If we want a school other than our area school, how do we ask, by when, and who decides?"))
    else:
        q.append(_("Is this the school for our address? How are requests to attend another school handled?"))
    if s.get("level") == "secondary":
        # No open list says which schools offer dual credit, co-op or OYAP, so families ask; before- and
        # after-school care is a question for younger children.
        if "shsm" in keys:
            q.append(_("Does the school offer dual credit courses with a college, cooperative education (co-op) or the Ontario Youth Apprenticeship Program (OYAP), and how do students join a Specialist High Skills Major?"))
        else:
            q.append(_("Does the school offer dual credit courses with a college, cooperative education (co-op) or the Ontario Youth Apprenticeship Program (OYAP), and how do students sign up?"))
    elif has_childcare_here:
        q.append(_("How do we register for the child care at the school, and is there before- and after-school care for my child's age?"))
    else:
        q.append(_("Is there before- and after-school care nearby, and how do families register?"))
    q.append(_("How does the school arrange support if my child needs extra help (including an IEP or an IPRC), and who do we speak to first?"))
    if any(r.get("kind") in ("decision", "projection", "proposal") for r in topics.get("planning", [])):
        q.append(_("The board has published plans or decisions that mention this school. What do they mean for my child's grade and program?"))
    if class_status and class_status.get("status") == "reported":
        q.append(_("How many classes combine grades this year, and what is the class size for my child's grade?"))
    if any(not b.get("withheld") for b in sq):
        q.append(_("What does the school do with what students said in EQAO's questionnaire (for example, how prepared they feel for next year)?"))
    return q[:8]


# S3: boards the Minister of Education has placed under supervision. While it lasts, an appointed Supervisor makes
# the decisions trustees normally make (Catholic boards keep denominational matters with trustees), so "contact your
# trustee" is the wrong advice there. Read by hand from each board's own page, two readers: a record shows only once
# checked_by names a reader other than read_by. site/board-supervision.json; YCDSB's earlier "Ministry Supervision"
# card in board-info moved here so all boards read the same.
def supervision_problems(data: dict) -> list[str]:
    out = []
    iso = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    for board, r in (data.get("boards") or {}).items():
        if not re.fullmatch(r"B\d{5}", board):
            out.append(f"{board}: not a board number")
        if not str(r.get("url", "")).startswith("https://"):
            out.append(f"{board}: url must be https")
        if r.get("source") == "ontario" and not all(str(r.get(k, "")).startswith("https://www.ontario.ca/") for k in ("url", "url_fr", "quote_url")):
            out.append(f"{board}: url, url_fr and quote_url must be Ontario's pages")
        if r.get("since_url") and not str(r["since_url"]).startswith("https://"):
            out.append(f"{board}: since_url must be https")
        for k in ("read", "checked_on"):
            if r.get(k) and not iso.match(r[k]):
                out.append(f"{board}: {k} is not YYYY-MM-DD")
        if r.get("since") is not None and not iso.match(str(r["since"])):
            out.append(f"{board}: since is not YYYY-MM-DD or null")
        if len(str(r.get("quote", "")).split()) >= 15:
            out.append(f"{board}: quote is 15 words or more")
        if r.get("status") not in ("under supervision", "supervision ended"):
            out.append(f"{board}: status must be 'under supervision' or 'supervision ended'")
    return out


def load_supervision(path: Path) -> dict[str, dict]:
    """Confirmed records only, keyed by board number."""
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    bad = supervision_problems(data)
    if bad:
        raise ValueError("board-supervision.json: " + "; ".join(bad))
    out = {}
    for board, r in data.get("boards", {}).items():
        by, chk = (r.get("read_by") or "").strip(), (r.get("checked_by") or "").strip()
        if r.get("status") == "under supervision" and chk and chk != by:
            out[board] = r
    return out
