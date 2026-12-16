"""The National Address Register extract (pipeline/addresses.py): Ontario only, each address joined to its building's
point, the footprint's point preferred, addresses without a point left out."""
import zipfile

from pipeline import addresses, sources

ADDR_COLS = ["LOC_GUID", "ADDR_GUID", "APT_NO_LABEL", "CIVIC_NO", "CIVIC_NO_SUFFIX", "OFFICIAL_STREET_NAME", "OFFICIAL_STREET_TYPE",
             "OFFICIAL_STREET_DIR", "PROV_CODE", "CSD_ENG_NAME", "CSD_FRE_NAME", "CSD_TYPE_ENG_CODE", "CSD_TYPE_FRE_CODE", "MAIL_STREET_NAME",
             "MAIL_STREET_TYPE", "MAIL_STREET_DIR", "MAIL_MUN_NAME", "MAIL_PROV_ABVN", "MAIL_POSTAL_CODE", "BG_DLS_LSD", "BG_DLS_QTR",
             "BG_DLS_SCTN", "BG_DLS_TWNSHP", "BG_DLS_RNG", "BG_DLS_MRD", "BG_X", "BG_Y", "BF_REPPOINT_X", "BF_REPPOINT_Y", "BU_N_CIVIC_ADD", "BU_USE"]
LOC_COLS = ["LOC_GUID", "CSD_CODE", "FED_CODE", "FED_ENG_NAME", "FED_FRE_NAME", "ER_CODE", "ER_ENG_NAME", "ER_FRE_NAME",
            "BG_LATITUDE", "BG_LONGITUDE", "BF_REPPOINT_LATITUDE", "BF_REPPOINT_LONGITUDE"]


def _csv(cols, rows):
    return "﻿" + ",".join(cols) + "\n" + "".join(",".join(r.get(c, "") for c in cols) + "\n" for r in rows)


def _zip(path):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("Locations/Location_35_part_1.csv", _csv(LOC_COLS, [
            {"LOC_GUID": "a", "BG_LATITUDE": "44.1", "BG_LONGITUDE": "-76.1", "BF_REPPOINT_LATITUDE": "44.2299", "BF_REPPOINT_LONGITUDE": "-76.4803"},
            {"LOC_GUID": "b", "BG_LATITUDE": "43.65", "BG_LONGITUDE": "-79.38"},
            {"LOC_GUID": "c"},  # no point at all
        ]))
        z.writestr("Locations/Location_24.csv", _csv(LOC_COLS, [{"LOC_GUID": "q", "BG_LATITUDE": "45.5", "BG_LONGITUDE": "-73.5"}]))
        z.writestr("Addresses/Address_35_part_1.csv", _csv(ADDR_COLS, [
            {"LOC_GUID": "a", "CIVIC_NO": "216", "OFFICIAL_STREET_NAME": "Ontario", "OFFICIAL_STREET_TYPE": "ST", "PROV_CODE": "35",
             "CSD_ENG_NAME": "Kingston", "MAIL_MUN_NAME": "KINGSTON", "MAIL_POSTAL_CODE": "K7L2Z3"},
            {"LOC_GUID": "a", "APT_NO_LABEL": "4", "CIVIC_NO": "216", "OFFICIAL_STREET_NAME": "Ontario", "OFFICIAL_STREET_TYPE": "ST",
             "PROV_CODE": "35", "CSD_ENG_NAME": "Kingston", "MAIL_MUN_NAME": "KINGSTON", "MAIL_POSTAL_CODE": "K7L2Z3"},
            {"LOC_GUID": "b", "CIVIC_NO": "100", "OFFICIAL_STREET_NAME": "Queen", "OFFICIAL_STREET_TYPE": "ST", "OFFICIAL_STREET_DIR": "W",
             "PROV_CODE": "35", "CSD_ENG_NAME": "Toronto", "MAIL_MUN_NAME": "TORONTO", "MAIL_POSTAL_CODE": "M5H2N1"},
            {"LOC_GUID": "c", "CIVIC_NO": "1", "OFFICIAL_STREET_NAME": "Nowhere", "PROV_CODE": "35"},
        ]))
        z.writestr("Addresses/Address_24.csv", _csv(ADDR_COLS, [{"LOC_GUID": "q", "CIVIC_NO": "1", "OFFICIAL_STREET_NAME": "Principale", "PROV_CODE": "24"}]))


def test_extract_joins_ontario_addresses_to_building_points(tmp_path):
    z = tmp_path / "nar.zip"
    _zip(z)
    out = tmp_path / "ontario.tsv"
    stats = addresses.extract(z, out, log=lambda *_: None)
    lines = out.read_text(encoding="utf-8").splitlines()
    assert lines[0].split("\t") == addresses.COLUMNS
    rows = [dict(zip(addresses.COLUMNS, x.split("\t"))) for x in lines[1:]]
    assert stats == {"locations": 3, "located": 2, "addresses": 4, "written": 3, "no_point": 1}
    # the footprint's representative point wins over the building geometry's centre
    assert rows[0] == {"civic": "216", "sfx": "", "street": "Ontario", "type": "ST", "dir": "", "csd": "Kingston", "mun": "KINGSTON",
                       "postal": "K7L2Z3", "lat": "44.229900", "lon": "-76.480300"}
    assert len(rows) == 3  # each apartment is a row; the index keeps one per building
    assert rows[2]["lat"] == "43.650000" and rows[2]["dir"] == "W"
    assert all(r["street"] != "Principale" for r in rows)  # Quebec's file is not read


def test_release_is_registered_with_its_licence():
    res = {r["id"]: r for r in sources.all_resources()}[sources.NAR_RESOURCE["id"]]
    assert res["dataset"] == "nar"
    assert sources.DATASETS["nar"]["licence"] == sources.STATCAN
    assert sources.DATASETS["nar"]["status"] == "used"
    assert res["url"].endswith(f"/{res['release']}.zip")
