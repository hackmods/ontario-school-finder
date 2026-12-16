"""The college program list (pipeline/college_programs.py): the build stops when the Ministry's file changes shape,
every college code in the file is one the records know, credentials are normalised, and non-credit rows are flagged."""
from __future__ import annotations

import json
from pathlib import Path

import openpyxl
import pytest

from pipeline import college_programs as cp, cip_titles, fetch, postsecondary

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "site" / "data" / "college-programs.json"

CODES = {"ALGO", "BORE", "CAMB", "CANA", "CENT", "CONF", "CONS", "DURH", "FANS", "GEOR", "GRBR", "HUMB", "LACI", "LAMB", "LOYT",
         "MOHA", "NIAG", "NORT", "SAUL", "SENE", "SHER", "SLAW", "SSFL", "STCL"}


TITLES = {k: {"en": f"Field {k}", "fr": f"Domaine {k}"} for k in ("51", "52", "19")}
TITLES["52"] = {"en": "Business, management, marketing and related support services", "fr": "Commerce, gestion, marketing et services de soutien connexes"}


def _row(college="NIAG", mtcu="50405", cred="Ontario College Advanced Diploma ", cip="52.0305", aps="04001", title="Accounting"):
    return [college, mtcu, "Business Administration - Accounting", "Administration des affaires", aps, title, cred, "Diplôme d'études", cip,
            "Accounting", "Comptabilité", "BHASE"]


def _wb(rows, headers=None, sheets=("November_2026",)):
    wb = openpyxl.Workbook()
    for i, name in enumerate(sheets):
        ws = wb.active if i == 0 else wb.create_sheet()
        ws.title = name
        ws.append(headers or cp.HEADERS)
        for r in rows:
            ws.append(r)
    return wb


def test_the_twelve_headers_are_checked_in_order():
    bad = list(cp.HEADERS)
    bad[0], bad[1] = bad[1], bad[0]
    with pytest.raises(fetch.SchemaChanged, match="columns changed"):
        cp.parse(_wb([_row()], headers=bad), "t")
    with pytest.raises(fetch.SchemaChanged):
        cp.parse(_wb([_row()], headers=cp.HEADERS + ["Extra"]), "t")


def test_exactly_one_sheet_named_for_a_month_is_expected():
    with pytest.raises(fetch.SchemaChanged, match="exactly one sheet"):
        cp.parse(_wb([_row()], sheets=("November_2026", "Other")), "t")
    with pytest.raises(fetch.SchemaChanged, match="month and year"):
        cp.parse(_wb([_row()], sheets=("Sheet1",)), "t")
    year, rows = cp.parse(_wb([_row()]), "t")
    assert year == "November 2026" and len(rows) == 1


def test_cells_are_stripped_and_credential_labels_normalised():
    _, rows = cp.parse(_wb([_row(cred="Ontario College Advanced Diploma "), _row(cred="Ontario College Diploma"),
                            _row(cred="Baccalaureate Degree"), _row(cred="Masters Degree")]), "t")
    assert rows[0]["credential_original"] == "Ontario College Advanced Diploma"
    assert [r["credential"] for r in rows] == ["Advanced Diploma", "Diploma", "Bachelor's degree (Baccalaureate)", "Master's degree"]
    assert set(rows[0]) >= {"mtcu", "aps_title", "credential_fr", "cip", "stem_bhase", "non_credit"}
    assert cp.CREDENTIAL_ORDER == ["Certificate", "Diploma", "Advanced Diploma", "Graduate Certificate",
                                   "Bachelor's degree (Baccalaureate)", "Master's degree"]


def test_an_unknown_credential_stops_the_build():
    with pytest.raises(fetch.SchemaChanged, match="credential"):
        cp.parse(_wb([_row(cred="Ontario College Doctorate")]), "t")


def test_a_cip_code_stored_as_a_number_keeps_its_shape_and_a_bad_one_stops():
    _, rows = cp.parse(_wb([_row(cip=15.1501), _row(cip=4.0901)]), "t")
    assert [r["cip"] for r in rows] == ["15.1501", "04.0901"]
    with pytest.raises(fetch.SchemaChanged, match="CIP"):
        cp.parse(_wb([_row(cip="5203")]), "t")


def test_non_credit_rows_are_kept_and_flagged_and_a_credit_program_without_a_code_is_not():
    nc = ["ALGO", "NA", "Not Available or Not Applicable", "Indisponible", "00093", "Basic training", "Not Available or Not Applicable",
          "Indisponible", "32.0101", "Basic skills, general (not for credit)", "Compétences de base", "BHASE"]
    uncoded = _row(mtcu="NA", cred="Ontario College Graduate Certificate")
    uncoded[2] = "Not Available or Not Applicable"
    _, rows = cp.parse(_wb([nc, uncoded, _row()]), "t")
    assert [r["non_credit"] for r in rows] == [True, False, False]
    assert rows[0]["mtcu"] is None and rows[1]["mtcu"] is None and rows[1]["mtcu_title"] is None
    assert rows[2]["mtcu"] == "50405"


def test_every_college_code_is_mapped_in_the_records_and_unknown_codes_stop_the_build():
    records = postsecondary.load_records()
    codes = cp.code_map(records)
    assert set(codes) == CODES and len(set(codes.values())) == 24
    colleges = {i["id"] for i in records["institutions"] if i["type"] == "college"}
    assert set(codes.values()) == colleges
    _, rows = cp.parse(_wb([_row(college=c) for c in sorted(CODES)]), "t")
    data = cp.assemble("November 2026", rows, records, {"id": "college-programs"}, TITLES)
    assert set(data["colleges"]) == colleges
    _, bad = cp.parse(_wb([_row(college=c) for c in sorted(CODES)] + [_row(college="ZZZZ")]), "t")
    with pytest.raises(fetch.SchemaChanged, match="ZZZZ"):
        cp.assemble("November 2026", bad, records, {"id": "college-programs"}, TITLES)
    _, few = cp.parse(_wb([_row(college=c) for c in sorted(CODES - {"LACI"})]), "t")
    with pytest.raises(fetch.SchemaChanged, match="la-cite-collegiale"):
        cp.assemble("November 2026", few, records, {"id": "college-programs"}, TITLES)


def test_a_missing_or_repeated_pfos_in_the_records_stops_the_build():
    records = json.loads(json.dumps(postsecondary.load_records()))
    colleges = [i for i in records["institutions"] if i["type"] == "college"]
    colleges[1]["names"]["pfos"] = colleges[0]["names"]["pfos"]
    with pytest.raises(fetch.SchemaChanged, match="both"):
        cp.code_map(records)
    del colleges[1]["names"]["pfos"]
    with pytest.raises(fetch.SchemaChanged, match="names.pfos"):
        cp.code_map(records)


def test_field_mix_counts_credit_programs_only_by_two_digit_family():
    records = postsecondary.load_records()
    rows = [_row(college=c) for c in sorted(CODES)] + [_row(cip="52.0201"), _row(cip="51.0000"),
                                                       ["NIAG", "NA", "NA", "NA", "00093", "Basic", "Not Available or Not Applicable", "x", "32.0101", "Basic", "x", "BHASE"]]
    _, parsed = cp.parse(_wb(rows), "t")
    data = cp.assemble("November 2026", parsed, records, {"id": "college-programs"}, TITLES)
    assert data["cip_families"]["niagara-college"] == {"51": 1, "52": 2}


def test_every_family_in_the_list_needs_an_official_cip_title_or_the_build_stops():
    records = postsecondary.load_records()
    base = [_row(college=c) for c in sorted(CODES)]
    # a credit program in a family with no CIP Canada 2021 title stops the build; a non-credit one is not shown and does not
    _, parsed = cp.parse(_wb(base + [_row(cip="99.0101")]), "t")
    with pytest.raises(fetch.SchemaChanged, match=r"\['99'\] have no CIP Canada 2021 title"):
        cp.assemble("November 2026", parsed, records, {"id": "college-programs"}, TITLES)
    nc = ["NIAG", "NA", "NA", "NA", "00093", "Basic", "Not Available or Not Applicable", "x", "99.0101", "Basic", "x", "BHASE"]
    _, parsed = cp.parse(_wb(base + [nc]), "t")
    data = cp.assemble("November 2026", parsed, records, {"id": "college-programs"}, TITLES)
    assert data["cip_titles"] == {"52": TITLES["52"]}


# ---------------- Statistics Canada's CIP series titles (pipeline/cip_titles.py) ----------------
EN_CSV = ("\ufeffLevel,Hierarchical structure,Code,Parent,Class title,Superscript,Class definition\n"
          '1,Series,01.,,Agricultural and veterinary sciences,,"This series comprises, among others."\n'
          '2,Subseries,01.00,01.,"Agriculture, general",,x\n'
          "1,Series,46.,,Construction trades,,y\n")
FR_CSV = ("\ufeffNiveau,Structure hiérarchique,Code,Parent,Titres de classes,Supérieurs,Définitions de la classe\n"
          "1,Série,01.,,Sciences agricoles et vétérinaires,,a\n"
          "1,Série,46.,,Métiers de la construction,,b\n")


def test_cip_series_titles_come_from_level_one_rows_in_both_languages():
    en, fr = cip_titles.parse(EN_CSV, "en", "t"), cip_titles.parse(FR_CSV, "fr", "t")
    assert en == {"01": "Agricultural and veterinary sciences", "46": "Construction trades"}
    assert cip_titles.series(en, fr)["46"] == {"en": "Construction trades", "fr": "Métiers de la construction"}


def test_cip_header_gate_and_mismatched_series_stop_the_build():
    with pytest.raises(fetch.SchemaChanged, match="columns changed"):
        cip_titles.parse(EN_CSV.replace("Class title", "Title"), "en", "t")
    with pytest.raises(fetch.SchemaChanged, match="different series"):
        cip_titles.series({"01": "a", "46": "b"}, {"01": "a"})
    with pytest.raises(fetch.SchemaChanged, match="expected a series"):
        cip_titles.parse(EN_CSV.replace("Construction trades", ""), "en", "t")


# ---------------- the built data ----------------
needs_build = pytest.mark.skipif(not OUT.exists(), reason="site/data/college-programs.json not built")


@needs_build
def test_built_data_has_programs_for_every_college_and_no_empty_titles():
    d = json.loads(OUT.read_text(encoding="utf-8"))
    assert d["source"]["year"] and d["source"]["retrieved"] and d["source"]["id"] == "college-programs"
    assert len(d["colleges"]) == 24 and set(d["cip_families"]) == set(d["colleges"])
    for iid, progs in d["colleges"].items():
        assert progs, iid
        for p in progs:
            assert p["aps_title"] and p["cip_title"] and p["credential"], (iid, p)
            if not p["non_credit"]:
                assert p["credential"] in cp.CREDENTIAL_ORDER and p["mtcu"] != "NA", (iid, p)
        assert sum(d["cip_families"][iid].values()) == sum(1 for p in progs if not p["non_credit"])
    assert {k for f in d["cip_families"].values() for k in f} == set(d["cip_titles"])
    assert all(v["en"] and v["fr"] for v in d["cip_titles"].values())


def test_numeric_identifiers_keep_five_digits():
    _, rows = cp.parse(_wb([_row(aps=1123, mtcu=405)]), "t")
    assert (rows[0]["aps"], rows[0]["mtcu"]) == ("01123", "00405")
    with pytest.raises(fetch.SchemaChanged, match="invalid numeric APS"):
        cp.parse(_wb([_row(aps=12.5)]), "t")
