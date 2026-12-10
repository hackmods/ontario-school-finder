"""What students study and who they are, from the university enrolment file the site already reads (Ontario Ministry
of Colleges and Universities, Open Government Licence – Ontario).

The workbook has more sheets than the campus and domestic/international ones pipeline/postsecondary.py uses. For the
latest year, for each university and for all Ontario universities together:

- study level: undergraduate and graduate (Status sheet);
- field of study: headcount by CIP series (the first two digits of the 6-digit CIP code in the CIP sheet), named with
  Statistics Canada's CIP Canada 2021 series titles in English and French (CIP_SERIES below);
- gender (Gender sheet) and mother tongue (English, French, other; Tongue sheet);
- the countries of citizenship with the most students other than Canada (Country sheet).

The Ministry suppresses counts under 10 ('*'): a suppressed cell adds nothing and marks the total "at least", as
pipeline/postsecondary.py does; a share is never worked out from a count that is entirely suppressed. Nothing here is
sorted across institutions: each list is one university's own, beside the share for all Ontario universities.
"""
from __future__ import annotations

from collections import defaultdict

from . import fetch, sources
from .postsecondary import Count, _sheet_rows, _workbook, year_label

SHEETS = {
    "Status": ["Institution", "Fiscal Year", "Study Level", "Immigration Status", "HEADCOUNT"],
    "CIP": ["Institution", "Fiscal Year", "Study Level", "CIP", "CIP(e) title", "CIP(f) titre", "HEADCOUNT"],
    "Gender": ["Institution", "Fiscal Year", "Study Level", "Gender Group", "HEADCOUNT"],
    "Tongue": ["Institution", "Fiscal Year", "Study Level", "Mother Tongue Group", "HEADCOUNT"],
    "Country": ["Institution", "Fiscal Year", "Study Level", "Country of Citizenship", "Country of Citizenship Fr", "HEADCOUNT"],
}
LEVELS = ("Undergraduate", "Graduate")
GENDERS = {"Female": "women", "Male": "men", "N/A or Another": "another"}
TONGUES = {"English": "english", "French": "french", "Other": "other"}
TOP_COUNTRIES = 5

# CIP Canada 2021 series (two-digit) titles, English and French, as Statistics Canada names them in table 37-10-0277-01's
# "Field of study" dimension (getCubeMetadata, read 2026-12-09). A series in the Ministry's file that is missing here
# stops the build, so a new series gets its official title rather than a guess.
CIP_SERIES = {
    "01": ("Agricultural and veterinary sciences/services/operations and related fields", "Sciences/services/opérations agricoles et vétérinaires et domaines connexes"),
    "03": ("Natural resources and conservation", "Ressources naturelles et conservation"),
    "04": ("Architecture and related services", "Architecture et services connexes"),
    "05": ("Area, ethnic, cultural, gender, and group studies", "Études régionales, ethniques, culturelles, des sexes et des groupes"),
    "09": ("Communication, journalism and related programs", "Communications, journalisme et programmes connexes"),
    "10": ("Communications technologies/technicians and support services", "Technologies/techniciens des communications et services de soutien"),
    "11": ("Computer and information sciences and support services", "Informatique, sciences de l'information et services de soutien"),
    "12": ("Culinary, entertainment, and personal services", "Services culinaires, de divertissement, et personnels"),
    "13": ("Education", "Éducation"),
    "14": ("Engineering", "Génie"),
    "15": ("Engineering/engineering-related technologies/technicians", "Technologies/techniciens en génie/liés au génie"),
    "16": ("Indigenous and foreign languages, literatures, and linguistics", "Linguistique, langues et littératures autochtones et étrangères"),
    "19": ("Family and consumer sciences/human sciences", "Sciences de la famille et de la consommation/sciences humaines"),
    "22": ("Legal professions and studies", "Droit, professions connexes et études du droit"),
    "23": ("English language and literature/letters", "Langue et littérature/lettres anglaises"),
    "24": ("Liberal arts and sciences, general studies and humanities", "Arts libéraux et sciences, études générales et lettres et sciences humaines"),
    "25": ("Library science", "Bibliothéconomie"),
    "26": ("Biological and biomedical sciences", "Sciences biologiques et biomédicales"),
    "27": ("Mathematics and statistics", "Mathématiques et statistique"),
    "30": ("Multidisciplinary/interdisciplinary studies", "Études multidisciplinaires/interdisciplinaires"),
    "31": ("Parks, recreation, leisure, fitness, and kinesiology", "Parcs, récréologie, loisirs, conditionnement physique, et kinésiologie"),
    "36": ("Leisure and recreational activities and non-commercial vehicle operation (not for credit)", "Activités de loisirs et récréatives et conduite de véhicules non commerciaux (sans crédit)"),
    "38": ("Philosophy and religious studies", "Philosophie et études religieuses"),
    "39": ("Theology and religious vocations", "Théologie et vocations religieuses"),
    "40": ("Physical sciences", "Sciences physiques"),
    "41": ("Science technologies/technicians", "Sciences - technologies/techniciens"),
    "42": ("Psychology", "Psychologie"),
    "43": ("Security and protective services", "Sécurité et services de protection"),
    "44": ("Public administration and social service professions", "Administration publique et professions en services sociaux"),
    "45": ("Social sciences", "Sciences sociales"),
    "49": ("Transportation and materials moving", "Transport de personnes et de matériel"),
    "50": ("Visual and performing arts", "Arts visuels et arts d'interprétation"),
    "51": ("Health professions and related programs", "Professions dans le domaine de la santé et programmes connexes"),
    "52": ("Business, management, marketing and related support services", "Commerce, gestion, marketing et services de soutien connexes"),
    "53": ("High school/secondary diploma and certificate programs", "Programmes menant à l'obtention d'un certificat ou d'un diplôme d'études secondaires"),
    "54": ("History", "Histoire"),
    "55": ("French language and literature/letters (CAN)", "Langue et littérature/lettres françaises (CAN)"),
    "60": ("Health professions residency/fellowship programs", "Programmes de résidence/fellowship des professions de la santé"),
    "61": ("Medical residency/fellowship programs", "Programmes de résidence/fellowship en médecine"),
    # the Ministry's own 89.999x codes (program not reported, not applicable): not a CIP series; shown last as not reported
    "89": ("Field not reported", "Domaine non déclaré"),
}


def _counts(rows, key_col: int, where: str, keep=None) -> dict:
    """rows -> {inst: {year: {key: Count}}}; keep(key) -> mapped key or None to drop."""
    out: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(Count)))
    for r in rows:
        inst, year = str(r[0]).strip(), year_label(r[1])
        k = str(r[key_col]).strip()
        k = keep(k) if keep else k
        if k is None:
            continue
        out[inst][year][k].add(r[-1], f"{where} {inst}/{k}/{year}")
    return out


def _cip_series(code: str) -> str:
    s = code.strip()[:2]
    if s not in CIP_SERIES:
        raise fetch.SchemaChanged(f"univ-enrol CIP: series {s!r} (from {code!r}) has no CIP Canada 2021 title in pipeline/ps_detail.py CIP_SERIES; add it")
    return s


def load() -> dict:
    """The university enrolment workbook's detail sheets -> {"level"|"cip"|"gender"|"tongue"|"country": {inst: {year: {key: Count}}}, "latest": year}."""
    res = sources.UNIV_ENROL_RESOURCE
    wb = _workbook(fetch.download(res["id"], res["url"], expect="xlsx"))
    rows = {name: _sheet_rows(wb, name, res["id"], head) for name, head in SHEETS.items()}
    wb.close()
    for r in rows["Status"] + rows["Gender"] + rows["Tongue"]:
        if str(r[2]).strip() not in LEVELS:
            raise fetch.SchemaChanged(f"{res['id']}: expected study level {LEVELS}, found {r[2]!r}")
    out = {
        "level": _counts(rows["Status"], 2, "Status"),
        "cip": _counts(rows["CIP"], 3, "CIP", keep=_cip_series),
        "gender": _counts(rows["Gender"], 3, "Gender", keep=lambda g: GENDERS.get(g) or _unknown("Gender", g)),
        "tongue": _counts(rows["Tongue"], 3, "Tongue", keep=lambda g: TONGUES.get(g) or _unknown("Tongue", g)),
        "country": _counts([r[:4] + (r[5],) for r in rows["Country"]], 3, "Country"),
        "country_fr": {str(r[3]).strip(): str(r[4] or r[3]).strip() for r in rows["Country"]},
        "source_id": res["id"],
    }
    years = sorted({y for i in out["level"].values() for y in i})
    out["latest"] = years[-1]
    return out


SMALL = {"of", "and", "the", "de", "du", "des", "la", "le", "les", "et", "d'", "l'"}


def country_name(s: str) -> str:
    """'UNITED STATES OF AMERICA' -> 'United States of America'; 'ÉTATS-UNIS D'AMÉRIQUE' -> 'États-Unis d'Amérique'."""
    def cap(w: str) -> str:
        for pre in ("d'", "l'"):
            if w.startswith(pre) and len(w) > 2:
                return pre + cap(w[2:])
        return "-".join(p[:1].upper() + p[1:] for p in w.split("-"))

    words = str(s).strip().lower().replace("’", "'").split()
    return " ".join(w if (i and w in SMALL) else cap(w) for i, w in enumerate(words))


def _unknown(sheet, v):
    raise fetch.SchemaChanged(f"univ-enrol {sheet}: unexpected group {v!r}")


def _sum(parts: dict) -> Count:
    t = Count()
    for c in parts.values():
        t.n += c.n
        t.suppressed += c.suppressed
    return t


def _shares(parts: dict, keys=None) -> dict:
    """{key: {"n", "note", "pct"}}: pct of the known total (None where the part is entirely suppressed)."""
    total = sum(c.n for c in parts.values())
    out = {}
    for k in keys or parts:
        c = parts.get(k) or Count()
        o = c.out()
        o["pct"] = round(100 * c.n / total, 1) if total and o["n"] is not None else None
        out[k] = o
    return out


def _ontario(d: dict, year: str, insts: list[str]) -> dict:
    agg: dict = defaultdict(Count)
    for i in insts:
        for k, c in (d.get(i, {}).get(year) or {}).items():
            agg[k].n += c.n
            agg[k].suppressed += c.suppressed
    return agg


def view(det: dict, name: str | None, insts: list[str]) -> dict | None:
    """One university's detail for the latest year, each part beside all Ontario universities (insts: the Ministry
    names of every university in the records)."""
    if not name:
        return None
    y = det["latest"]
    mine = {k: (det[k].get(name, {}).get(y) or {}) for k in ("level", "cip", "gender", "tongue", "country")}
    if not mine["level"]:
        return None
    # study level: the Status sheet's domestic and international rows, already summed within each level by load()
    on = {k: _ontario(det[k], y, insts) for k in ("level", "cip", "gender", "tongue")}
    fields = _shares(mine["cip"])
    on_fields = _shares(on["cip"])
    field_rows = [{"code": k, "en": CIP_SERIES[k][0], "fr": CIP_SERIES[k][1], **v, "ontario_pct": (on_fields.get(k) or {}).get("pct")}
                  for k, v in fields.items()]
    # largest first within this one university (never across universities); suppressed-only series last
    field_rows.sort(key=lambda r: (r["code"] == "89", r["n"] is None, -(r["n"] or 0), r["code"]))
    countries = [(k, c) for k, c in mine["country"].items() if k.upper() != "CANADA" and c.n]
    countries.sort(key=lambda kc: (-kc[1].n, kc[0]))
    intl_known = sum(c.n for k, c in mine["country"].items() if k.upper() != "CANADA")
    return {
        "year": y,
        "levels": _shares(mine["level"], LEVELS),
        "levels_ontario": {k: v["pct"] for k, v in _shares(on["level"], LEVELS).items()},
        "fields": field_rows,
        "gender": _shares(mine["gender"], list(GENDERS.values())),
        "gender_ontario": {k: v["pct"] for k, v in _shares(on["gender"], list(GENDERS.values())).items()},
        "tongue": _shares(mine["tongue"], list(TONGUES.values())),
        "tongue_ontario": {k: v["pct"] for k, v in _shares(on["tongue"], list(TONGUES.values())).items()},
        "countries": [{"en": country_name(k), "fr": country_name(det["country_fr"].get(k, k)), "n": c.n}
                      for k, c in countries[:TOP_COUNTRIES]],
        "countries_known": intl_known,
        "source_id": det["source_id"],
    }
