"""University subjects and program names, from the enrolment workbook the site already reads (Ontario Ministry of Colleges
and Universities, Open Government Licence – Ontario). Written to site/data/university-subjects.json, latest year only.

pipeline/ps_detail.py keeps the CIP sheet's two-digit fields; this module keeps its 6-digit subjects, and adds the
Program, Study Year, Age and Credential sheets. The counts say who studied something in that year, never that a
program is open.

- Published is above 0. '*' is fewer than 10 (n null, "suppressed"); a sum that skips one is "at_least". A zero row is dropped.
- Series 60 and 61 are residencies whatever level the file gives (it calls nearly all of them undergraduate), so their
  counts are "residents", with no level. Series 53 (college preparation) and 89 (not reported) are not subjects.
- A code that isn't NN.NNNN is not a subject. Its first two digits still say the field, so it counts in "fields",
  which then agree with ps_detail's.
- Shares divide by the Status sheet's headcount, not by the sheet's own rows: every sheet hides its own small cells, so
  its rows add up to less (Hearst's age bands come to 287 of 301 undergraduates), and Status is the total the site shows.
"""
from __future__ import annotations

import html
import json
import re
from collections import Counter, defaultdict

from . import fetch, sources
from .postsecondary import Count, _sheet_rows, _workbook, year_label
from .ps_detail import LEVELS, SHEETS as DETAIL_SHEETS, _cip_series

SHEETS = {
    "Status": DETAIL_SHEETS["Status"],
    "CIP": DETAIL_SHEETS["CIP"],
    "Program": ["Institution", "Fiscal Year", "Study Level", "Program Name", "HEADCOUNT"],
    "Study Year": ["Institution", "Fiscal Year", "Study Level", "Study Year", "HEADCOUNT"],
    "Age": ["Institution", "Fiscal Year", "Study Level", "Age Group", "HEADCOUNT"],
    "Credential": ["Institution", "Fiscal Year", "Study Level", "Credential", "HEADCOUNT"],
}
RESIDENCY = ("60", "61")
NOT_SUBJECTS = ("53", "89")
CODE = re.compile(r"\d{2}\.\d{4}")
STUDY_YEARS = {*"123456789", "99"}
AGES_UNDER_25 = {"0 - 17", "18 - 19", "20 - 24"}
AGES_25_PLUS = {"25 - 29", "30 - 34", "35 - 39", "40 - 44", "45 - 49", "50 - 54", "55 - 59", "60+"}
CREDENTIALS = {
    "Certificate": "certificate",
    "Diploma": "diploma",
    "Degree (includes applied degree)": "degree",
    "Not Applicable": "not_applicable",
    "Other type of credential associated with a program": "other",
}

# Names that say a student is in no program here: non-degree, exchange, visiting and special students, and a bare
# "undeclared". Read from every published and suppressed 2024-25 name on 2026-12-18, and matched exactly (after clean()).
# A name that could be a program stays, including an undeclared major inside a named degree.
NOT_PROGRAMS = {
    "algoma-university": {"Non-Degree"},
    "brock-university": {"Non-Program"},
    "carleton-university": {"Exchange: Other (UG)", "Graduate Exchange", "Major: not declared", "Special", "Undeclared"},
    "lakehead-university": {"SS.EXCHANGE", "SS.EXCHANGE.GR"},
    "laurentian-university": {"Exchange Programme", "Non Degree", "Non Degree (Graduate)", "Programme d'échange"},
    "mcmaster-university": {
        "Continuing Student - Arts&Sci", "Continuing Student - Hlth Sci", "Continuing Student - Science",
        "Continuing Student - Soc Sci", "Continuing Student -Humanities", "Continuing Student-Engineering",
        "Exchange Student(Incoming) -EN", "Exchange Student(Incoming) -HM", "Exchange Student(Incoming) -HS",
        "Exchange Student(Incoming) -SB", "Exchange Student(Incoming) -SC", "Exchange Student(Incoming) -SS",
        "LOP (Incoming) - SS",
    },
    "nipissing-university": {"Special Student - Arts/Bus/Sci", "Special Student - Special Interest", "Visiting Exchange Program"},
    "ontario-tech-university": {"Undeclared"},
    "queens-university": {
        "ASC - Non-Degree Continuing", "ASC Non-Degree", "Health Sciences - Non-Degree", "Hlth Science NonDeg Continuing",
        "Non-Degree Business", "Non-Degree Education", "Non-Degree Engineering", "Non-Degree Mining Technology",
        "Non-Degree Prof Grad Law",
    },
    "trent-university": {"Incoming International Exchange Students", "Letter of Permission", "Special Student"},
    "universite-de-hearst": {"Programme d'échange (HEARST)"},
    "university-of-guelph": {
        "Non-Degree Arts", "Non-Degree Bio-Resource Management", "Non-Degree Commerce", "Non-Degree DVM",
        "Non-Degree Guelph-Humber", "Non-Degree Science",
    },
    "university-of-ottawa": {
        "NdgUG-CLAW P Visit.(1er cy)-U. Calgary", "NdgUg-VRE P Non-degree Student (UGRD)", "NdgUg-VRE P etudiant libre (premier cyc.)",
        "SpGrad-VRE P Non-degree Student (Graduate)", "SpGrad-VRE P Visitor Graduate Research", "SpGrad-VRE P etudiant libre (etudes sup.)",
        "SpUg-VRE P Special Student (General)", "SpUg-VRE P Special Student (Undergrad. )",
        "SpUg-VRE P etudiant special (general)", "SpUg-VRE P etudiant special(premier cyc.)",
    },
    "university-of-toronto": {"Non-Program"},
    "university-of-waterloo": {
        "Architecture, Non-degree", "Arts Exchange", "Arts Non Degree", "Chemical Eng, Non-degree", "Civil Eng, Non-degree",
        "Comb & Opt, Non-degree", "Computer Science, Non-degree", "Elec & Comp Eng, Non-degree", "Engineering Exchange",
        "Engineering Non Degree", "Environmental Studies Exchange", "Environmental Studies ND", "French Studies, Non-degree",
        "Global Governance, Non-degree", "Health ND", "Mathematics Exchange", "Mathematics Non Degree", "Mechanical Eng, Non-degree",
        "Mgmt Sciences, Non-degree", "Physics, Non-degree", "Science Exchange", "Science Non Degree UG",
        "Social & Ecol Sust, Non-degree", "UG Study Abroad",
    },
    "university-of-windsor": {"NONPROGRAM"},
    "western-university": {"Special Student", "Special Student (Bachelor of Arts or Equivalent)", "Transfer of Credit"},
    "wilfrid-laurier-university": {"Unclassified Undergraduate Studies Without Designation"},
    "york-university": {"Special Grad", "Special Undergrad"},
}

# Programs whose name in the file names an Ontario college: (university, exact name) -> college id, or a list of them.
# Each row was read in the 2024-25 file on 2026-12-18. Never a text search: "Precambrian" and "Boreal" aren't colleges.
PARTNERSHIPS = {
    ("laurentian-university", "B.B.A. (LU @ St Lawrence)"): "st-lawrence-college",
    ("mcmaster-university", "Nursing (Post RPN) - Conestoga"): "conestoga-college",
    ("mcmaster-university", "Nursing (Post RPN) - Mohawk"): "mohawk-college",
    ("mcmaster-university", "Nursing - Conestoga"): "conestoga-college",
    ("mcmaster-university", "Nursing - Mohawk"): "mohawk-college",
    ("toronto-metropolitan-university", "Coll. Nursing Centennial"): "centennial-college",
    ("toronto-metropolitan-university", "Coll. Nursing George Brown"): "george-brown-college",
    ("trent-university", "Bachelor of Science Nursing - Compressed At George Brown"): "george-brown-college",
}


def clean(name) -> str:
    return " ".join(html.unescape(str(name)).split())


def _total(parts) -> Count:
    t = Count()
    for c in parts:
        t.n += c.n
        t.suppressed += c.suppressed
    return t


def _cell(c: Count | None) -> dict | None:
    return c.out() if c is not None and c.seen() else None


def _pct(c: Count, whole: Count) -> float | None:
    """None when the count is entirely suppressed, or there is nothing to divide by."""
    return round(100 * c.n / whole.n, 1) if whole.n and not (c.suppressed and not c.n) else None


def _share(mine: Count, my_whole: Count, ontario: Count, ontario_whole: Count) -> dict:
    return {**mine.out(), "pct": _pct(mine, my_whole), "ontario_pct": _pct(ontario, ontario_whole)}


def _kind(v) -> str:
    return "suppressed" if isinstance(v, str) and v.strip() == "*" else "published" if v else "zero"


def load() -> dict[str, list[tuple]]:
    res = sources.UNIV_ENROL_RESOURCE
    wb = _workbook(fetch.download(res["id"], res["url"], expect="xlsx"))
    try:
        return {name: _sheet_rows(wb, name, res["id"], head) for name, head in SHEETS.items()}
    finally:
        wb.close()


def _latest(rows: dict, ids: dict[str, str], sid: str) -> tuple[str, dict]:
    """The latest year and its rows as {sheet: [(institution id, level, ...middle columns, headcount)]}. Every sheet must
    end in the same year, use the two study levels, and name only universities in the records."""
    ends = {name: max((year_label(r[1]) for r in rs), default=None) for name, rs in rows.items()}
    year = ends["Status"]
    if year is None or set(ends.values()) != {year}:
        raise fetch.SchemaChanged(f"{sid}: expected every sheet to end in the same year, found {ends}")
    out = {}
    for name, rs in rows.items():
        out[name] = []
        for r in rs:
            if year_label(r[1]) != year:
                continue
            inst, level, v = str(r[0]).strip(), str(r[2]).strip(), r[len(SHEETS[name]) - 1]
            if level not in LEVELS:
                raise fetch.SchemaChanged(f"{sid} {name}: expected study level {LEVELS}, found {level!r}")
            Count().add(v, f"{sid} {name} {inst}/{r[3]}")  # a headcount or '*', checked even where the row is left out
            if inst not in ids:
                if _kind(v) != "zero":
                    raise fetch.SchemaChanged(f"{sid} {name}: {inst!r} has students in {year} but is not in the records")
                continue
            out[name].append((ids[inst], level.lower(), *r[3 : len(SHEETS[name]) - 1], v))
    return year, out


def _subjects(rows: list[tuple], sid: str) -> tuple[dict, dict, dict, dict]:
    """The CIP rows -> subjects, residencies, fields and their counts."""
    titles: dict = {}
    cells: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(Count)))   # code -> university -> level
    fields: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(Count)))  # series -> university -> level
    malformed: dict = defaultdict(Counter)
    left_out: dict = {s: Counter() for s in NOT_SUBJECTS}
    for uid, level, code, en, fr, v in rows:
        code, kind = str(code).strip(), _kind(v)
        series = _cip_series(code)
        key = "residents" if series in RESIDENCY else level
        if series not in NOT_SUBJECTS:
            fields[series][uid][key].add(v, f"{sid} CIP {uid}/{code}")
        if not CODE.fullmatch(code):
            malformed[code][kind] += 1
            continue
        pair = (clean(en or ""), clean(fr or ""))
        if not all(pair) or titles.setdefault(code, pair) != pair:
            raise fetch.SchemaChanged(f"{sid} CIP: expected one English and one French title for {code}, found {titles.get(code)} and {pair}")
        if series in NOT_SUBJECTS:
            left_out[series][kind] += 1
            continue
        cells[code][uid][key].add(v, f"{sid} CIP {uid}/{code}")

    def entries(by_univ: dict, series: str) -> list[dict]:
        keys = ("residents",) if series in RESIDENCY else tuple(x.lower() for x in LEVELS)
        out = [{"id": uid, **{k: _cell(by_univ[uid].get(k)) for k in keys}} for uid in sorted(by_univ)]
        return [r for r in out if any(r[k] for k in keys)]

    found: dict = {"subjects": {}, "residencies": {}}
    hidden: dict = {"subjects": [], "residencies": []}
    for code in sorted(cells):
        series, kind = code[:2], "residencies" if code[:2] in RESIDENCY else "subjects"
        listed = entries(cells[code], series)
        n = sum(any(c.n for c in levels.values()) for levels in cells[code].values())
        if n:
            found[kind][code] = {"en": titles[code][0], "fr": titles[code][1], "series": series, "n_universities": n, "rows": listed}
        elif listed:
            hidden[kind].append(code)
    by_kind = Counter(_kind(r[-1]) for r in rows)
    subjects = found["subjects"].values()
    counts = {
        "cip_rows": {"total": len(rows), **{k: by_kind[k] for k in ("published", "suppressed", "zero")}},
        "cip_codes_published": len({str(r[2]).strip() for r in rows if _kind(r[-1]) == "published"}),
        "subjects": len(subjects),
        "subjects_undergraduate": sum(any((r["undergraduate"] or {}).get("n") for r in s["rows"]) for s in subjects),
        "subjects_two_or_more": sum(s["n_universities"] > 1 for s in subjects),
        "subjects_one": sum(s["n_universities"] == 1 for s in subjects),
        "subjects_all_suppressed": hidden["subjects"],
        "residencies": len(found["residencies"]),
        "residencies_all_suppressed": hidden["residencies"],
        "series_left_out": {s: {k: c[k] for k in ("published", "suppressed", "zero")} for s, c in left_out.items()},
        "malformed_codes": {code: {k: c[k] for k in ("published", "suppressed", "zero")} for code, c in sorted(malformed.items())},
    }
    field_rows = {s: entries(fields[s], s) for s in sorted(fields)}
    return found["subjects"], found["residencies"], {s: r for s, r in field_rows.items() if r}, counts


def _programs(rows: list[tuple], sid: str) -> tuple[dict, list[dict], dict]:
    """The Program rows -> {university: {"programs", "programs_suppressed"}}, the college partnerships, and their counts."""
    merged: dict = defaultdict(Count)
    n_rows: Counter = Counter()
    names = defaultdict(set)
    for uid, level, raw, v in rows:
        name = clean(raw)
        names[uid].add(name)
        merged[uid, level, name].add(v, f"{sid} Program {uid}/{name}")
        n_rows[uid, level, name] += 1
    out: dict = defaultdict(lambda: {"programs": [], "programs_suppressed": []})
    partnerships, excluded = [], Counter()
    for (uid, level, name), c in merged.items():
        if not c.seen():
            continue
        if name in NOT_PROGRAMS.get(uid, ()):
            excluded["published" if c.n else "suppressed"] += 1
            continue
        if not c.n:
            out[uid]["programs_suppressed"].append({"name": name, "level": level})
            continue
        # only rows that cleaning made identical can mix a count with a suppressed one
        at_least = {"note": "at_least"} if c.suppressed else {}
        out[uid]["programs"].append({"name": name, "level": level, "n": c.n, **at_least})
        colleges = PARTNERSHIPS.get((uid, name), [])
        for college in [colleges] if isinstance(colleges, str) else colleges:
            partnerships.append({"university": uid, "college": college, "program": name, "level": level, "n": c.n, **at_least})
    for p in out.values():
        p["programs"].sort(key=lambda x: (-x["n"], x["name"], x["level"]))
        p["programs_suppressed"].sort(key=lambda x: (x["name"], x["level"]))
    partnerships.sort(key=lambda x: (x["university"], x["college"], x["program"]))
    by_kind = Counter(_kind(r[-1]) for r in rows)
    counts = {
        "program_rows": {"total": len(rows), **{k: by_kind[k] for k in ("published", "suppressed", "zero")}},
        "programs": sum(len(p["programs"]) for p in out.values()),
        "programs_suppressed": sum(len(p["programs_suppressed"]) for p in out.values()),
        "not_programs": {k: excluded[k] for k in ("published", "suppressed")},
        "names_merged": sum(n - 1 for n in n_rows.values()),
        "not_programs_gone": [f"{u}: {n}" for u, ns in sorted(NOT_PROGRAMS.items()) for n in sorted(ns - names[u])],
        "partnerships": len(partnerships),
        "partnerships_gone": [f"{u}: {n}" for u, n in sorted(PARTNERSHIPS) if n not in names[u]],
    }
    return out, partnerships, counts


def _by_univ(rows: list[tuple], where: str, groups: dict, keep=lambda level, group: True) -> dict:
    """{university: {mapped group: Count}}; a group the module doesn't know stops the build."""
    out: dict = defaultdict(lambda: defaultdict(Count))
    for uid, level, g, v in rows:
        g = str(g).strip()
        if g not in groups:
            raise fetch.SchemaChanged(f"{where}: unexpected group {g!r}")
        if keep(level, g):
            out[uid][groups[g]].add(v, f"{where} {uid}/{g}")
    return out


def parse(rows: dict[str, list[tuple]], ids: dict[str, str], sid: str) -> dict:
    """rows: {sheet: its rows}; ids: the Ministry's university name -> the site's id."""
    year, now = _latest(rows, ids, sid)
    subjects, residencies, fields, counts = _subjects(now["CIP"], sid)
    programs, partnerships, program_counts = _programs(now["Program"], sid)

    if any(r[1] != "undergraduate" for r in now["Study Year"]):
        raise fetch.SchemaChanged(f"{sid} Study Year: expected undergraduates only")
    years = _by_univ(now["Study Year"], f"{sid} Study Year", {y: y for y in STUDY_YEARS})
    ages = _by_univ(now["Age"], f"{sid} Age", {**dict.fromkeys(AGES_UNDER_25, "under_25"), **dict.fromkeys(AGES_25_PLUS, "25_plus")},
                    keep=lambda level, g: level == "undergraduate")
    creds = _by_univ(now["Credential"], f"{sid} Credential", {c: c for c in CREDENTIALS})
    status: dict = defaultdict(lambda: defaultdict(Count))
    for uid, level, origin, v in now["Status"]:
        status[uid][level].add(v, f"{sid} Status {uid}/{origin}")

    univs = sorted(ids.values())
    undergrads = {u: status[u]["undergraduate"] for u in univs}
    everyone = {u: _total(status[u].values()) for u in univs}
    all_undergrads, all_students = _total(undergrads.values()), _total(everyone.values())
    on_year_1 = _total(years[u]["1"] for u in univs)
    on_25 = _total(ages[u]["25_plus"] for u in univs)
    on_creds = {c: _total(creds[u][c] for u in univs) for c in CREDENTIALS}
    universities = {}
    for u in univs:
        held = [{"key": key, "label": c, **_share(creds[u][c], everyone[u], on_creds[c], all_students)}
                for c, key in CREDENTIALS.items() if creds[u][c].seen()]
        universities[u] = {
            **programs[u],
            "first_year": _share(years[u]["1"], undergrads[u], on_year_1, all_undergrads),
            "age_25_plus": _share(ages[u]["25_plus"], undergrads[u], on_25, all_undergrads),
            "credentials": sorted(held, key=lambda x: -(x["n"] or 0)),
        }
    return {"year": year, "source_id": sid, "subjects": subjects, "residencies": residencies, "fields": fields,
            "universities": universities, "partnerships": partnerships, "counts": {**counts, **program_counts}}


def build(institutions: list[dict], log=print) -> dict:
    ids = {i["mcu_name"]: i["id"] for i in institutions if i["type"] == "university"}
    data = parse(load(), ids, sources.UNIV_ENROL_RESOURCE["id"])
    colleges = {i["id"] for i in institutions if i["type"] == "college"}
    unknown = {p["college"] for p in data["partnerships"]} - colleges
    if unknown:
        raise fetch.SchemaChanged(f"pipeline/ps_subjects.py PARTNERSHIPS: no college in the records has the id {sorted(unknown)}")
    c = data["counts"]
    log(f"  university subjects {data['year']}: {c['subjects']} subjects, {c['residencies']} residencies, {c['programs']} program names")
    return data


def write(out_dir, data: dict) -> None:
    (out_dir / "university-subjects.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def report_lines(data: dict) -> list[str]:
    c = data["counts"]

    def kinds(k: dict) -> str:
        return f"{k['published']} published, {k['suppressed']} suppressed, {k['zero']} zero"

    L = ["## University subjects and program names", "",
         f"- Year {data['year']}. Subject rows: {c['cip_rows']['total']} ({kinds(c['cip_rows'])}); program rows: {c['program_rows']['total']} ({kinds(c['program_rows'])})",
         f"- Subjects: **{c['subjects']}** ({c['subjects_two_or_more']} at two or more universities); left out because every count is suppressed: {len(c['subjects_all_suppressed'])}",
         f"- Residencies (series 60 and 61): {c['residencies']}; left out because every count is suppressed: {len(c['residencies_all_suppressed'])}",
         *(f"- Series {s}, not a subject: {kinds(k)}" for s, k in c["series_left_out"].items()),
         f"- Program names: {c['programs']} published, {c['programs_suppressed']} suppressed; left out as not a program: "
         f"{c['not_programs']['published']} published, {c['not_programs']['suppressed']} suppressed; added up because cleaning made them identical: {c['names_merged']}",
         f"- Programs that name a college: {c['partnerships']}", ""]
    if c["malformed_codes"]:
        L += ["Codes not in NN.NNNN form (skipped as subjects, counted in their field):", ""]
        L += [f"- `{code}`: {kinds(k)}" for code, k in c["malformed_codes"].items()] + [""]
    for key, what in (("not_programs_gone", "NOT_PROGRAMS"), ("partnerships_gone", "PARTNERSHIPS")):
        if c[key]:
            L += [f"Names in pipeline/ps_subjects.py {what} that are no longer in the file:", ""] + [f"- {x}" for x in c[key]] + [""]
    return L
