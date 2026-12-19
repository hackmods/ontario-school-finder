"""Every loader validates its columns and fails with an expected-vs-found message when they change."""
import openpyxl
import pytest

from pipeline import config, fetch, loaders, sources
from pipeline.fetch import SchemaChanged


@pytest.fixture
def raw_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RAW", tmp_path / "raw")
    monkeypatch.setattr(config, "MANIFEST", tmp_path / "manifest.json")
    (tmp_path / "raw").mkdir()
    return tmp_path / "raw"


def write_xlsx(path, header, rows, title="Sheet1"):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = title
    ws.append(header)
    for r in rows:
        ws.append(r)
    wb.save(path)


def sif_res(**kw):
    return {"id": "sif-test", "year": "2024-25", "eqao_year": "2024-25", "g9": sources.G9_DESTREAMED, "url": "https://example.invalid/x.xlsx", **kw}


def sif_row(header, **vals):
    row = []
    for h in header:
        if h in vals:
            row.append(vals[h])
        elif h.startswith("Percentage"):
            row.append("50%")
        else:
            row.append("x")
    return row


def test_require_columns_message_lists_expected_and_found():
    with pytest.raises(SchemaChanged) as e:
        loaders.require_columns("demo", ["A", "B"], ["A", "C"])
    msg = str(e.value)
    assert "expected" in msg and "found" in msg and "missing" in msg and "C" in msg


def test_sif_loader_reads_a_good_file(raw_dir):
    header = loaders.sif_expected_columns(sources.G9_DESTREAMED)
    row = sif_row(header, **{"School Number": "019186", "School Name": "Test PS", "Enrolment": "295", "Latitude": 46.5, "Longitude": -84.3,
                             "Percentage of Grade 3 Students Achieving the Provincial Standard in Reading": "SP"})
    write_xlsx(raw_dir / "sif-test.xlsx", header, [row])
    out = loaders.load_sif(sif_res())
    rec = out["rows"]["019186"]
    assert rec["eqao"]["g3-reading"] == (None, "SP")
    assert rec["eqao"]["g3-writing"] == (50, None)
    assert rec["enrolment"] == (295, None)


def test_sif_loader_fails_when_a_column_is_renamed(raw_dir):
    header = loaders.sif_expected_columns(sources.G9_DESTREAMED)
    header = [h.replace("Percentage of Grade 6 Students Achieving the Provincial Standard in Reading", "Grade 6 Reading %") for h in header]
    write_xlsx(raw_dir / "sif-test.xlsx", header, [sif_row(header, **{"School Number": "019186"})])
    with pytest.raises(SchemaChanged) as e:
        loaders.load_sif(sif_res())
    assert "Grade 6 Students Achieving the Provincial Standard in Reading" in str(e.value)


def test_sif_loader_rejects_unexpected_values(raw_dir):
    header = loaders.sif_expected_columns(sources.G9_DESTREAMED)
    row = sif_row(header, **{"School Number": "019186", "Enrolment": "295",
                             "Percentage of Grade 3 Students Achieving the Provincial Standard in Reading": "about half"})
    write_xlsx(raw_dir / "sif-test.xlsx", header, [row])
    with pytest.raises(Exception) as e:
        loaders.load_sif(sif_res())
    assert "about half" in str(e.value)


def test_enrolment_loader_needs_exact_columns(raw_dir):
    (raw_dir / "enrol-test.txt").write_text("Board Number|Board Name|School Number|School Name|School Level|School Type|School Language|Students\nB1|X|019186|Y|Elementary|Public|English|155\n", encoding="utf-8")
    with pytest.raises(SchemaChanged):
        loaders.load_enrolment({"id": "enrol-test", "year": "2024-25", "url": "https://example.invalid"})


def test_enrolment_loader_handles_codes_commas_and_totals(raw_dir):
    body = "Board Number|Board Name|School Number|School Name|School Level|School Type|School Language|Enrolment\n" \
           "B1|X|019186|A|Elementary|Public|English|1,336\nB1|X|019187|B|Elementary|Public|English|<10\nB1|X||Total|||| 2,003,237\n"
    (raw_dir / "enrol-test.txt").write_text(body, encoding="utf-8")
    out = loaders.load_enrolment({"id": "enrol-test", "year": "2024-25", "url": "https://example.invalid"})
    assert out["rows"]["019186"] == (1336, None)
    assert out["rows"]["019187"] == (None, "<10")
    assert len(out["rows"]) == 2


def test_contact_loader_validates(raw_dir):
    (raw_dir / "contact-2026-11.txt").write_text("Region|Board Number|School Number\nX|B1|019186\n", encoding="utf-8")
    with pytest.raises(SchemaChanged):
        loaders.load_contact(sources.CONTACT_RESOURCE)


def test_sbpr_loader_validates(raw_dir):
    write_xlsx(raw_dir / "sbpr-test.xlsx", ["Board Number", "Board Name", "Board Language", "Board Type", "Region", "City", "Reading"], [["B1", "X", "English", "Public", "R", "C", 0.5]])
    with pytest.raises(SchemaChanged):
        loaders.load_sbpr({**sources.SBPR_RESOURCES[0], "id": "sbpr-test"})


def test_childcare_loader_validates(raw_dir):
    write_xlsx(raw_dir / "childcare-test.xlsx", ["Licensee Name", "Postal Code"], [["X", "L2S 3A1"]])
    with pytest.raises(SchemaChanged):
        loaders.load_childcare({**sources.CHILDCARE_RESOURCE, "id": "childcare-test"})


def test_download_refuses_html_instead_of_xlsx(monkeypatch, raw_dir):
    class R:
        status_code = 200
        headers = {"content-type": "text/html"}
        content = b"<html>Security Check</html>"

    monkeypatch.setattr(fetch.session(), "get", lambda *a, **k: R())
    with pytest.raises(fetch.SourceUnavailable):
        fetch.download("x", "https://example.invalid/file.xlsx", expect="xlsx")


def test_download_reports_404_as_changed_url(monkeypatch, raw_dir):
    class R:
        status_code = 404
        headers = {}
        content = b""

    monkeypatch.setattr(fetch.session(), "get", lambda *a, **k: R())
    with pytest.raises(fetch.SourceUnavailable) as e:
        fetch.download("y", "https://example.invalid/gone.xlsx", expect="xlsx")
    assert "URL has changed" in str(e.value)


FSL_HEAD = "Board Number|Board Name|Board Email|School Number|School Name|FSL Core|FSL Extended|FSL Immersion|School City|School Phone Number|School Email|School Type|School Level\n"


def test_fsl_loader_reads_flags_and_pads_school_numbers(raw_dir):
    (raw_dir / "fsl-test.txt").write_text(FSL_HEAD + "B28010|Algoma DSB||19186|Anna McCrea|YES|NO|YES|SSM|1|a@b|Public|Elementary\n", encoding="utf-8-sig")
    out = loaders.load_fsl({"id": "fsl-test", "url": "https://example.invalid"})
    assert out["rows"]["019186"] == {"core": True, "extended": False, "immersion": True}
    assert out["stats"]["immersion_yes"] == 1


def test_fsl_loader_rejects_values_other_than_yes_or_no(raw_dir):
    (raw_dir / "fsl-test.txt").write_text(FSL_HEAD + "B1|X||019186|Y|YES|MAYBE|NO|C|1|a@b|Public|Elementary\n", encoding="utf-8")
    with pytest.raises(SchemaChanged):
        loaders.load_fsl({"id": "fsl-test", "url": "https://example.invalid"})


def test_fsl_loader_fails_when_a_flag_column_is_renamed(raw_dir):
    (raw_dir / "fsl-test.txt").write_text(FSL_HEAD.replace("FSL Immersion", "French Immersion") + "B1|X||019186|Y|YES|NO|NO|C|1|a@b|Public|Elementary\n", encoding="utf-8")
    with pytest.raises(SchemaChanged):
        loaders.load_fsl({"id": "fsl-test", "url": "https://example.invalid"})


def test_shsm_loader_groups_sectors_by_school(raw_dir):
    body = ("﻿Board_Name,Sector,School_Name,MIDENT,City,Language,Age_of_Program_in_25-26\n"
            "Algoma DSB,Transportation,Central Algoma SS,891347,Johnson ,English,3\n"
            "Algoma DSB,Construction,Elliot Lake SS,908010,Elliot Lake ,English,16\n"
            "Algoma DSB,Environment,Elliot Lake SS,908010,Elliot Lake ,English,4\n")
    (raw_dir / "shsm-test.csv").write_bytes(body.encode("utf-8"))
    out = loaders.load_shsm({"id": "shsm-test", "url": "https://example.invalid"})
    assert [p["sector"] for p in out["rows"]["908010"]] == ["Construction", "Environment"]
    assert out["rows"]["908010"][0]["years"] == 16
    assert out["stats"]["programs"] == 3 and out["stats"]["schools"] == 2


def test_shsm_loader_needs_the_program_age_column(raw_dir):
    (raw_dir / "shsm-test.csv").write_text("Board_Name,Sector,School_Name,MIDENT,City,Language\nA,B,C,123456,D,English\n", encoding="utf-8")
    with pytest.raises(SchemaChanged):
        loaders.load_shsm({"id": "shsm-test", "url": "https://example.invalid"})

    (raw_dir / "shsm-test.csv").write_text("Board_Name,Sector,School_Name,MIDENT,Language,Age_of_Program_in_25-26\nA,B,C,123456,English,2\n", encoding="utf-8")
    with pytest.raises(SchemaChanged, match="City"):
        loaders.load_shsm({"id": "shsm-test", "url": "https://example.invalid"})


def test_shsm_summary_keeps_schools_the_school_list_leaves_out(raw_dir):
    (raw_dir / "shsm-test.csv").write_text(
        "Board_Name,Sector,School_Name,MIDENT,City,Language,Age_of_Program_in_25-26\n"
        "York CDSB,Sports,Known HS,111111,Aurora,English,3\n"
        "York CDSB,Health and Wellness,New HS,222222,Whitchurch-Stouffville ,English,1\n"
        "Split DSB,Sports,First SS,333333,A,English,3\n"
        "Split DSB,Sports,Second SS,444444,B,English,3\n"
        "Split DSB,Sports,Third SS,555555,C,English,3\n", encoding="utf-8")
    res = {"id": "shsm-test", "year": "2025-26", "url": "https://example.invalid"}
    out = loaders.shsm_summary(res, loaders.load_shsm(res), {"111111": "B1", "333333": "B2", "444444": "B3"})
    assert (out["year"], out["source_id"], out["rows"], out["schools"]) == ("2025-26", "shsm-test", 5, 5)
    assert out["unmatched"] == [
        {"number": "222222", "name": "New HS", "city": "Whitchurch-Stouffville", "board": "York CDSB", "board_number": "B1",
         "sectors": [{"sector": "Health and Wellness", "years": 1, "language": "English"}]},
        # its board's name covers two board numbers, so none is guessed
        {"number": "555555", "name": "Third SS", "city": "C", "board": "Split DSB", "board_number": None,
         "sectors": [{"sector": "Sports", "years": 3, "language": "English"}]},
    ]


def _ap_snapshot(tmp_path, monkeypatch, rows, year="2026-27"):
    import json as _json
    monkeypatch.setattr(config, "ROOT", tmp_path)
    (tmp_path / "ap.json").write_text(_json.dumps({"source": {"school_year": year, "retrieved": "2026-12-03", "note": "test"}, "rows": rows}), encoding="utf-8")
    return {"id": "ap-test", "year": "2026-27", "local": "ap.json", "url": "https://example.invalid"}


AP_ROW = {"ai": "826327", "name": "Bishop Reding", "address": "1120 Main St E", "city": "Milton", "postal": "L9T 6H7", "delivery": "in person"}


def test_ap_loader_reads_courses_and_infers_capstone_only_from_both_seminar_and_research(raw_dir, tmp_path, monkeypatch):
    res = _ap_snapshot(tmp_path, monkeypatch, [
        {**AP_ROW, "courses": ["Seminar", "Research", "Statistics"], "last_year_only": ["Biology", "Statistics"]},
        {**AP_ROW, "ai": "1", "name": "Seminar only", "courses": ["Seminar"]},
        {**AP_ROW, "ai": "2", "name": "Nothing this year", "courses": []},
    ])
    out = loaders.load_ap_ledger(res)
    first, second = out["rows"]
    assert first["capstone"] is True and second["capstone"] is False
    assert first["last_year_only"] == ["Biology"]  # a course still authorized this year is not "last year only"
    assert first["postal"] == "L9T6H7" and first["level"] == "secondary"
    assert out["stats"] == {"ledger_rows": 3, "courses": 4, "no_course_this_year": 1, "schools": 2}
    # the snapshot's own read date is the retrieval date, not the build's
    assert fetch.manifest_entry("ap-test")["retrieved"] == "2026-12-03"


def test_ap_loader_refuses_a_snapshot_for_another_school_year_or_with_missing_fields(raw_dir, tmp_path, monkeypatch):
    with pytest.raises(SchemaChanged):
        loaders.load_ap_ledger(_ap_snapshot(tmp_path, monkeypatch, [{**AP_ROW, "courses": ["Biology"]}], year="2025-26"))
    with pytest.raises(SchemaChanged):
        loaders.load_ap_ledger(_ap_snapshot(tmp_path, monkeypatch, [{k: v for k, v in AP_ROW.items() if k != "city"} | {"courses": ["Biology"]}]))
    with pytest.raises(SchemaChanged):
        loaders.load_ap_ledger(_ap_snapshot(tmp_path, monkeypatch, [{**AP_ROW, "delivery": "by mail", "courses": ["Biology"]}]))


IBSO_PAGE = """<html><body><table id="tablepress-1" class="tablepress tablepress-id-1"><thead>
<tr class="row-1"><th class="column-1">School Name</th><th>DP</th><th>MYP</th><th>PYP</th><th>CP</th><th>Address</th><th>Phone</th></tr></thead><tbody>
<tr><td>Ancaster High School</td><td>1</td><td>0</td><td>0</td><td>0</td><td>374 Jerseyville Rd. W., Ancaster, ON L9G 3K8</td><td>905</td></tr>
<tr><td>Glenwood</td><td>0</td><td>0</td><td>1</td><td>0</td><td>1601 Norfolk St, Windsor, Ontario N9E 1H6</td><td>519</td></tr>
<tr><td>Lynn-Rose &amp; Co</td><td>0</td><td>1</td><td>1</td><td>0</td><td>7215 Millcreek Dr., Mississauga, ON L5N 3R3</td><td>905</td></tr>
</tbody></table></body></html>"""


def test_ibso_loader_reads_programmes_address_and_the_level_a_row_is_for(raw_dir):
    (raw_dir / "ibso-test.html").write_text(IBSO_PAGE, encoding="utf-8")
    out = loaders.load_ibso({"id": "ibso-test", "url": "https://example.invalid"})
    a, g, l = out["rows"]
    assert a == {"name": "Ancaster High School", "address": "374 Jerseyville Rd. W.", "city": "Ancaster", "postal": "L9G3K8",
                 "programmes": ["DP"], "level": "secondary"}
    assert g["programmes"] == ["PYP"] and g["level"] == "elementary" and g["city"] == "Windsor"
    assert l["name"] == "Lynn-Rose & Co" and l["programmes"] == ["PYP", "MYP"] and l["level"] is None
    assert out["stats"]["members"] == 3 and out["stats"]["PYP"] == 2


def test_ibso_loader_fails_when_a_column_is_renamed_or_a_flag_is_not_0_or_1(raw_dir):
    (raw_dir / "ibso-test.html").write_text(IBSO_PAGE.replace(">MYP<", ">Middle Years<"), encoding="utf-8")
    with pytest.raises(SchemaChanged):
        loaders.load_ibso({"id": "ibso-test", "url": "https://example.invalid"})
    (raw_dir / "ibso-test.html").write_text(IBSO_PAGE.replace("<td>1</td><td>0</td><td>0</td><td>0</td>", "<td>yes</td><td>0</td><td>0</td><td>0</td>"), encoding="utf-8")
    with pytest.raises(SchemaChanged):
        loaders.load_ibso({"id": "ibso-test", "url": "https://example.invalid"})


def _eqao_zip(raw_dir, name, member, header, rows):
    import io as _io
    import zipfile as _zf
    buf = _io.BytesIO()
    with _zf.ZipFile(buf, "w") as z:
        z.writestr(member, "﻿" + ",".join(header) + "\n" + "\n".join(",".join(r) for r in rows) + "\n")
    (raw_dir / f"{name}.zip").write_bytes(buf.getvalue())


G9_HEAD = ["OrgType", "Language", "BoardMident", "SchoolMident", "SchoolName", "Suppressed", "pctFullyParticipating",
           "pctOverallM_L4", "pctOverallM_L3", "pctOverallM_L2", "pctOverallM_L1", "pctOverallM_L34"]


def test_eqao_open_loader_pads_ids_keeps_codes_and_reads_levels(raw_dir):
    _eqao_zip(raw_dir, "eqao-test", "x/G9_2026.csv", G9_HEAD, [
        ["P", "en", "", "", "", "0", "95%", "10%", "50%", "30%", "10%", "60%"],
        ["S", "en", "66052", "12345", "A", "0", "96%", "12%", "50%", "37%", "<1 %", "62%"],
        ["S", "fr", "66311", "67890", "B", "1", "N/R", "N/R", "N/R", "N/R", "N/R", "N/R"],
        ["S", "fr", "66311", "67891", "C", "1", "S. R.", "S. R.", "S. R.", "S. R.", "S. R.", "S. R."],
    ])
    out = loaders.load_eqao_open({"id": "eqao-test", "kind": "g9", "grade": "9", "member": "G9_2026.csv", "url": "https://example.invalid"})
    a = out["rows"]["012345"]
    assert a["board"] == "B66052" and a["language"] == "English"
    assert a["results"]["g9-math"]["v"] == 62
    assert a["results"]["g9-math"]["levels"] == [12, 50, 37, "<1"]
    assert a["results"]["g9-math"]["participation"] == 96
    assert out["rows"]["067890"]["results"]["g9-math"] == {"v": None, "code": "N/R", "levels": None, "participation": None}
    assert out["rows"]["067891"]["results"]["g9-math"]["code"] == "N/R"  # French form S. R. means N/R
    assert "P" not in str(out["rows"].keys())


def test_eqao_open_loader_fails_when_the_standard_column_is_renamed(raw_dir):
    _eqao_zip(raw_dir, "eqao-test", "x/G9_2026.csv", [h.replace("pctOverallM_L34", "pctM_L34") for h in G9_HEAD], [])
    with pytest.raises(SchemaChanged):
        loaders.load_eqao_open({"id": "eqao-test", "kind": "g9", "grade": "9", "member": "G9_2026.csv", "url": "https://example.invalid"})
