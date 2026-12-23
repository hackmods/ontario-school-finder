"""What every column of every download means: shown on /data/dictionary/ and written, in English, as /data/datapackage.json
(the Frictionless "data package" format, which R, Python and most data tools read). One list, so the two can't differ.
`check` stops the build when a file's header and this list disagree: a new or renamed column needs its line here first."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from i18n import _
from pipeline.sources import CENSUS_FIELDS

YES_NO = "yes | no"
TRUE_FALSE = "True | False"


def files() -> list[dict]:
    """[{name, title, about, key, columns: [(name, type, meaning, values)]}] in the page's language. Types are Frictionless ones."""
    school = [("bsid", "string", _("The Ministry’s school number, six digits. Keep it as text: some start with 0."), ""),
              ("name", "string", _("School name, as the Ministry lists it."), "")]
    source = ("source_id", "string", _("Which file the row comes from: look it up in sources.csv."), "")
    code = _("Why there is no number. Empty when there is one.")
    return [
        {"name": "schools.csv", "title": _("Schools"), "key": ["bsid"], "about": _("One row per publicly funded school. First Nation schools have their own file."), "columns": [
            *school,
            ("board_number", "string", _("The Ministry’s board number, such as B66052."), ""),
            ("board_name", "string", _("School board or school authority, shortened."), ""),
            ("board_type", "string", _("Kind of board."), "Public | Catholic | Hospital | Provincial | Protestant Separate"),
            ("language", "string", _("Language of instruction."), "English | French"),
            ("level", "string", _("Level the Ministry gives the school."), "elementary | secondary"),
            ("grades", "string", _("First and last grade, such as JK-8."), ""),
            ("special", "string", _("Kind of school, when it isn’t a regular one."), "Alternative | Adult | Online School | …"),
            ("address", "string", _("Street address."), ""), ("city", "string", _("City or town in the Ministry’s list."), ""),
            ("postal_code", "string", _("Postal code."), ""), ("fsa", "string", _("First three characters of the postal code."), ""),
            ("lat", "number", _("Latitude (WGS 84)."), ""), ("lon", "number", _("Longitude (WGS 84)."), ""),
            ("geocoded", "boolean", _("True when we placed the point from the address, because the Ministry’s file had none."), TRUE_FALSE),
            ("phone", "string", _("Phone number in the Ministry’s list."), ""), ("email", "string", _("Email address in the Ministry’s list."), ""),
            ("website", "string", _("The school’s own site, from the Ministry’s list or the board’s site. Empty when no working link is known."), ""),
            ("status", "string", _("Listed as open in the month of the file."), "open"),
            ("date_open", "date", _("Opening date in the Ministry’s list. Many older schools share a default date."), ""),
            source,
            ("french_immersion", "string", _("Offers French Immersion. Empty when the school isn’t in the Ministry’s French program list."), YES_NO),
            ("extended_french", "string", _("Offers Extended French."), YES_NO), ("core_french", "string", _("Offers Core French."), YES_NO),
            ("fsl_list_year", "string", _("School year of the French program list."), "2024-25"),
            ("shsm_sectors", "string", _("Specialist High Skills Major sectors, separated by semicolons."), ""),
            ("ap_courses", "string", _("Advanced Placement courses in the College Board’s ledger, separated by semicolons."), ""),
            ("ap_list_year", "string", _("School year of the Advanced Placement list."), "2026-27"),
            ("ib_programmes", "string", _("International Baccalaureate programmes, separated by spaces."), "PYP | MYP | DP | CP"),
            ("nutrition_program_historical", "string", _("Meals listed in December 2017. Old: don’t use it as current."), ""),
            ("class_size_status", "string", _("Whether class sizes could be matched to the school."), "reported | not_applicable | not_listed | match_unresolved"),
            ("nearest_school_area", "string", _("Whether this site draws a nearest-school area, or why it doesn’t. Not an official boundary."), "drawn | not_regular | immersion_only | other_system"),
            ("programs_source_ids", "string", _("Source ids of the program columns, separated by spaces."), ""),
            ("childcare_at_address", "string", _("Licensed child care centres at the school’s address, separated by semicolons."), ""),
            ("before_after_school_care_at_address", "string", _("Licensed spaces for school-age children at the address."), YES_NO),
            ("earlyon_at_address", "string", _("EarlyON centres at the school’s address, separated by semicolons."), "")]},
        {"name": "eqao.csv", "title": _("EQAO results"), "key": ["bsid", "year", "assessment"], "about": _("One row per school, assessment and school year. Rows for 2016-17 cite the Ministry’s file titled 2015-16, because that file holds those results."), "columns": [
            *school, ("year", "string", _("School year of the test."), ""),
            ("era", "string", _("current: tests since 2021-22. paper: tests up to 2018-19. Never compare across the two: the tests changed."), "current | paper"),
            ("assessment", "string", _("Which test."), "g3-reading | g6-math | g9-math | osslt | …"),
            ("grade", "string", _("Grade tested."), ""), ("subject", "string", _("Subject tested."), ""),
            ("pct_at_or_above_standard", "number", _("Percentage of students at or above the provincial standard, or successful on the literacy test."), "0–100"),
            ("suppressed", "boolean", _("True when the result exists but is withheld to protect students."), TRUE_FALSE),
            ("small_cohort", "boolean", _("True when it was withheld because very few students took part."), TRUE_FALSE),
            ("code", "string", code, "N/R: " + _("not reported") + " | N/D: " + _("no data")),
            ("board_median", "number", _("Middle result of the board’s schools. Our calculation, not the board’s official result."), "0–100"),
            ("board_n", "integer", _("How many schools that board median covers."), ""),
            ("province_median", "number", _("Middle result of Ontario’s schools. Our calculation."), "0–100"),
            ("province_n", "integer", _("How many schools that Ontario median covers."), ""), source]},
        {"name": "student-experience.csv", "title": _("Student experience"), "key": ["bsid", "year", "grade", "question_key"], "about": _("One row per school, grade, question and school year, from the questionnaire students fill in with EQAO’s tests."), "columns": [
            *school, ("year", "string", _("School year of the questionnaire."), ""), ("grade", "integer", _("Grade that answered."), "3 | 6 | 9 | 10"),
            ("question_key", "string", _("Short name for the question, the same every year."), ""), ("question", "string", _("The question’s words that year."), ""),
            ("students", "integer", _("How many students answered."), ""), ("agree_pct", "number", _("Percentage who agreed."), "0–100"),
            ("agree_pct_derived", "boolean", _("True when we added “agree” and “strongly agree” together; False when EQAO publishes the total."), TRUE_FALSE),
            ("missing_pct", "string", _("Percentage who left the question blank, as EQAO writes it: “<1” means less than 1. Latest year only."), "0–100 | <1"),
            ("code", "string", code, "N/R: " + _("not reported") + " | N/D: " + _("no data")),
            ("board_agree_pct", "number", _("The whole board’s percentage."), "0–100"), ("province_agree_pct", "number", _("Ontario’s percentage."), "0–100"), source]},
        {"name": "enrolment.csv", "title": _("Enrolment"), "key": ["bsid", "year"], "about": _("One row per school and school year, from 2011-12."), "columns": [
            *school, ("year", "string", _("School year."), ""), ("enrolment", "integer", _("Students enrolled."), ""),
            ("suppressed", "boolean", _("True when the number is withheld."), TRUE_FALSE),
            ("code", "string", code, "<10: " + _("fewer than 10 students")), source]},
        {"name": "fsa-census.csv", "title": _("Postal-area census"), "key": ["fsa"], "about": _("One row per postal area (the first three characters of a postal code), 2021 Census. Income is for 2020."), "columns": [
            ("fsa", "string", _("First three characters of the postal code."), ""),
            *[(k, "integer" if unit in ("count", "dollars") else "number", _(label), "%" if unit == "pct" else "$" if unit == "dollars" else "") for k, _id, _stat, label, unit in CENSUS_FIELDS], source]},
        {"name": "first-nation-schools.csv", "title": _("First Nation schools"), "key": ["id"], "about": _("One row per First Nation school. Ontario publishes no results for them and none are here."), "columns": [
            ("id", "string", _("This site’s number for the school."), ""), ("name", "string", _("School name."), ""),
            ("other_names", "string", _("Other names in use, separated by semicolons."), ""), ("community", "string", _("The First Nation or community."), ""),
            ("operator", "string", _("Who runs the school. Empty when no source says."), ""),
            ("operator_kind", "string", _("Kind of operator."), "first-nation | education-authority | federal | other"),
            ("ministry_number", "string", _("The Ministry’s number, when it has one."), ""),
            ("regulation_items", "string", _("Item numbers in Ontario Regulation 261/19, separated by spaces."), ""),
            ("level", "string", _("Level. “unconfirmed” when no source says."), "elementary | secondary | both | unconfirmed"),
            ("grades", "string", _("Grades taught, when a source gives them."), ""), ("label", "string", _("Kind of school, when it isn’t a regular one."), "preschool | adult | alternative | online"),
            ("address", "string", _("Street address."), ""), ("city", "string", _("City, town or community."), ""), ("postal_code", "string", _("Postal code."), ""),
            ("phone", "string", _("Phone number."), ""), ("website", "string", _("The school’s page."), ""),
            ("point", "string", _("How exact the point is."), "pin agreed by two readers | inside the community | postal area"),
            ("lat", "number", _("Latitude (WGS 84)."), ""), ("lon", "number", _("Longitude (WGS 84)."), ""),
            ("reserve_ids", "string", _("Reserve numbers of the community’s land, separated by spaces."), ""),
            ("verified", "date", _("Date the record was checked."), ""), ("sources", "string", _("The pages the record rests on, separated by spaces. Empty when the only source is the Ministry’s school list."), "")]},
        {"name": "colleges-universities.csv", "title": _("Colleges and universities"), "key": ["campus_id"], "about": _("One row per campus. Student numbers are for the campus."), "columns": [
            ("institution", "string", _("College or university."), ""), ("type", "string", _("Kind of institution."), "college | university"),
            ("campus_ministry_name", "string", _("Campus name in the Ministry’s enrolment file."), ""), ("campus", "string", _("Campus name used on this site."), ""),
            ("kind", "string", _("Kind of campus. A partner campus is run with another organization."), "main | campus | partner | online | at-other-institution | outside-ontario | unclear"),
            ("affiliated", "string", _("“yes” for a university’s affiliated or federated college."), "yes"),
            ("status", "string", _("Whether the campus is running."), "open | announced | closing | paused | ended"),
            ("address", "string", _("Street address."), ""), ("city", "string", _("City or town."), ""), ("postal_code", "string", _("Postal code."), ""),
            ("lat", "number", _("Latitude (WGS 84)."), ""), ("lon", "number", _("Longitude (WGS 84)."), ""),
            ("headcount_2024-25", "integer", _("Students counted in fall 2024: read it with ministry_population."), ""),
            ("headcount_note", "string", _("What to know about the count, such as numbers withheld or counted with another campus."), ""),
            ("address_source", "string", _("Page the address was read from, with the date."), ""), ("point_source", "string", _("Where the point comes from."), ""),
            ("campus_id", "string", _("This site’s number for the campus."), ""),
            ("ministry_population", "string", _("Who is counted. Colleges count full-time students only, so don’t compare a college with a university."), "full-time fall headcount | fall headcount"),
            ("enrolment_source", "string", _("Source id of the count: look it up in sources.csv."), "")]},
        {"name": "college-programs.csv", "title": _("College programs"), "key": ["approval_id"], "about": _("One row per program the Ministry has approved at a public college. Approved doesn’t mean offered this year."), "columns": [
            ("college", "string", _("College."), ""), ("college_id", "string", _("This site’s name for the college, as used in its page’s address."), ""),
            ("mtcu_code", "string", _("The Ministry’s program code."), ""), ("mtcu_title", "string", _("The Ministry’s program title, in English."), ""), ("mtcu_title_fr", "string", _("The Ministry’s program title, in French."), ""),
            ("aps_code", "string", _("Approved program sequence number, which identifies one approval at one college. Keep it as text."), ""), ("aps_title", "string", _("The college’s own program title. (P-T) means part-time."), ""),
            ("credential", "string", _("Credential, in English."), ""), ("credential_fr", "string", _("Credential, in French."), ""),
            ("cip_code", "string", _("Field of study: Classification of Instructional Programs code. Keep it as text."), ""), ("cip_title", "string", _("Field of study, in English."), ""), ("cip_title_fr", "string", _("Field of study, in French."), ""),
            ("stem_bhase", "string", _("Statistics Canada’s broad group. STEM: science, technology, engineering and mathematics. BHASE: everything else."), "STEM | BHASE"),
            ("for_credit", "string", _("Whether the Ministry lists it as for credit."), YES_NO),
            ("approval_id", "string", _("This site’s number for the approval, as used in its page’s address."), ""), ("source", "string", _("The list the row comes from, and its licence."), "")]},
        {"name": "sources.csv", "title": _("Sources"), "key": ["source_id"], "about": _("One row per file or page the data comes from."), "columns": [
            ("source_id", "string", _("The id used in the other files."), ""), ("title", "string", _("Title of the file."), ""), ("publisher", "string", _("Who publishes it."), ""),
            ("url", "string", _("Where it was downloaded or read."), ""), ("licence", "string", _("Licence or terms."), ""), ("licence_url", "string", _("The licence’s own page."), ""),
            ("licence_status", "string", _("Short form of the licence. Only “open” sources are under an open licence."), "open | facts-only | …"),
            ("retrieved", "date", _("Date we downloaded it, which isn’t how current it is."), ""), ("year", "string", _("Period the file describes."), ""),
            ("release", "string", _("“preliminary” when the publisher may still change the numbers."), ""), ("historical", "string", _("“yes” when the publisher no longer updates it."), "yes")]},
    ]


def school_json() -> list[tuple[str, str]]:
    """The parts of /data/schools/<BSID>.json that a program would read. The plain ones share their meaning with schools.csv."""
    return [
        ("eqao", _("Results by assessment and year, with the same fields as eqao.csv.")),
        ("enrolment", _("Students by school year, with the same codes as enrolment.csv.")),
        ("grade_enrolment", _("Students by grade and school year.")),
        ("context", _("The Ministry’s figures on the student population, beside Ontario’s. A code replaces a number that is withheld.")),
        ("class_size", _("Average class sizes by year, from the Ministry’s list of classes.")),
        ("programs", _("French, Specialist High Skills Major, Advanced Placement, International Baccalaureate and nutrition programs, each with its source id.")),
        ("student_experience", _("Questionnaire answers, with the same fields as student-experience.csv.")),
        ("childcare", _("Licensed child care at the address and nearby.")),
        ("nearby", _("The closest schools, in a straight line.")),
        ("nearest_area", _("This site’s own nearest-school area. Not an official boundary.")),
        ("official_area", _("The attendance area the board publishes, where one exists. No open licence: ask the board before reusing it.")),
        ("sources", _("The source ids used in the file.")),
    ]


def check(downloads: Path) -> None:
    for f in files():
        p = downloads / f["name"]
        if not p.exists():
            continue
        with p.open(encoding="utf-8-sig", newline="") as fh:
            header = next(csv.reader(fh))
        listed = [c[0] for c in f["columns"]]
        if header != listed:
            raise SystemExit(f"{f['name']}: site/data_dictionary.py lists {[c for c in listed if c not in header]} that the file lacks, "
                             f"and misses {[c for c in header if c not in listed]} (or the order differs)")


def package(site_url: str, version: str, sizes: dict[str, int], licences: dict[str, list[str]]) -> str:
    """The Frictionless data package. Call it in English."""
    licence = {"open": {"name": "OGL-Ontario-1.0", "title": "Open Government Licence – Ontario", "path": "https://www.ontario.ca/page/open-government-licence-ontario"},
               "census": {"name": "StatCan-OL", "title": "Statistics Canada Open Licence", "path": "https://www.statcan.gc.ca/en/reference/licence"}}
    out = {"$schema": "https://datapackage.org/profiles/2.0/datapackage.json", "name": "ontario-school-finder", "title": "Ontario School Finder data downloads", "homepage": f"{site_url}/data/", "version": version,
           "description": "Cleaned open data on Ontario's publicly funded schools, colleges and universities. Every value keeps the id of the file it came from; see sources.csv.",
           "licenses": [licence["open"], licence["census"]], "contributors": [{"title": "Ontario School Finder", "path": site_url, "role": "wrangler"}], "resources": []}
    for f in files():
        if f["name"] not in sizes:
            continue
        out["resources"].append({"name": f["name"].removesuffix(".csv"), "title": str(f["title"]), "description": str(f["about"]), "path": f"downloads/{f['name']}", "format": "csv", "mediatype": "text/csv", "encoding": "utf-8", "bytes": sizes[f["name"]],
                                 "licences_of_sources": licences.get(f["name"], []),
                                 "schema": {"primaryKey": f["key"], "missingValues": [""], "fields": [{"name": c, "type": t, "description": str(d) + (f" Values: {v}." if v else "")} | ({"trueValues": ["True"], "falseValues": ["False"]} if t == "boolean" else {}) for c, t, d, v in f["columns"]]}})
    return json.dumps(out, ensure_ascii=False, indent=1)
