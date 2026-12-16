"""Postsecondary identity matches and publication checks."""
from copy import deepcopy
import json

import pytest

from pipeline import ps_identity


def _programs(*, year="November 2026"):
    shared = {"cip": "51.3901", "aps_title": "Practical Nursing", "non_credit": False}
    return {
        "source": {"id": "college-programs", "year": year},
        "colleges": {
            "niagara": [
                {**shared, "aps": "01123", "credential": "Certificate", "mtcu": "00104"},
                {**shared, "aps": "01197", "credential": "Diploma", "mtcu": None},
                {**shared, "aps": "01198", "credential": "Non-credit", "mtcu": None, "non_credit": True},
            ],
            "other": [{**shared, "aps": "01123", "credential": "Certificate", "mtcu": "00104"}],
        },
    }


def _institutions():
    return [{
        "id": "niagara", "type": "college",
        "campuses": [
            {"name": "Welland", "mcu": "Welland Campus", "kind": "main", "address": "100 Niagara College Blvd",
             "city": "Welland", "status": "open"},
            {"name": "Skills Centre", "mcu": None, "kind": "site", "address": "1 Test Road",
             "city": "Welland", "status": "open", "counted_with": "Welland Campus"},
        ],
    }, {"id": "other", "type": "college", "campuses": []}]


def _reconcile(institutions, programs, ledger=None, **kwargs):
    return ps_identity.reconcile(institutions, programs, ledger, **kwargs)


def test_reorder_keeps_ids_and_checksum(tmp_path):
    institutions = _institutions()
    programs = _programs()
    ledger, approval_ids, campus_ids = _reconcile(institutions, programs)
    programs["colleges"]["niagara"].reverse()
    institutions[0]["campuses"].reverse()
    # The generated projection already resolves accounted-for campuses to a display label.
    institutions[0]["campuses"][0]["counted_with"] = "Welland"
    reread, reordered_approval_ids, reordered_campus_ids = _reconcile(institutions, programs, ledger)
    assert reread is ledger
    assert reordered_approval_ids == approval_ids
    assert reordered_campus_ids == campus_ids
    assert len(set(approval_ids.values())) == 4

    path = tmp_path / "identity-ledger.json"
    ps_identity._write(path, ledger)
    before = path.read_bytes()
    assert not ps_identity.enrich(institutions, programs, ledger_path=path)
    assert path.read_bytes() == before
    niagara = programs["colleges"]["niagara"]
    assert all("approval_id" in row for row in niagara)
    assert next(row for row in niagara if row["aps"] == "01123")["mtcu"] == "00104"
    assert next(row for row in niagara if row["aps"] == "01197")["mtcu"] is None
    skills, welland = institutions[0]["campuses"]
    assert skills["counted_with_campus_id"] == welland["campus_id"]
    assert programs["identity_snapshot"]["changes"]["approvals"]["added"] == 4


def test_approval_and_campus_rename_keep_ids(tmp_path):
    institutions = _institutions()
    programs = _programs()
    ledger, approval_ids, campus_ids = _reconcile(institutions, programs)
    programs["colleges"]["niagara"][0]["aps_title"] = "Practical Nursing Studies"
    institutions[0]["campuses"][0]["name"] = "Welland Campus and Learning Centre"
    path = tmp_path / "identity-ledger.json"
    ps_identity._write(path, ledger)
    with pytest.raises(ps_identity.IdentityError, match="Unreviewed"):
        ps_identity.enrich(institutions, programs, ledger_path=path)
    assert "approval_id" not in programs["colleges"]["niagara"][0]
    assert "campus_id" not in institutions[0]["campuses"][0]

    reviewed, renamed_approvals, renamed_campuses = _reconcile(institutions, programs, ledger)
    campus_id = campus_ids["niagara", "Welland"]
    assert renamed_approvals == approval_ids
    assert renamed_campuses["niagara", "Welland Campus and Learning Centre"] == campus_id
    assert ("name", "welland") in reviewed["campuses"][campus_id]["aliases"]
    assert reviewed["snapshots"][-1]["previous_checksums"] == ledger["snapshots"][-1]["checksums"]
    assert reviewed["snapshots"][-1]["checksums"] != ledger["snapshots"][-1]["checksums"]


def test_reused_aps_requires_review_and_can_create_new_identity(tmp_path):
    institutions = _institutions()
    programs = _programs()
    ledger, ids, _ = _reconcile(institutions, programs)
    original = ids["niagara", "college-programs", "01123"]
    programs["source"]["year"] = "December 2026"
    row = programs["colleges"]["niagara"][0]
    row.update(aps_title="Business Administration", credential="Diploma", mtcu="00308", cip="52.0201")
    with pytest.raises(ps_identity.IdentityError, match="Contradictory approval evidence"):
        _reconcile(institutions, programs, ledger)
    decisions = {"approvals": [{"college_id": "niagara", "source_id": "college-programs", "aps": "01123",
                                "action": "new", "reason": "Publisher confirmed that the APS code was reissued."}]}
    refreshed, _, _ = _reconcile(institutions, programs, ledger, decisions=decisions)
    path = tmp_path / "identity-ledger.json"
    ps_identity._write(path, refreshed)
    [last_listed] = ps_identity.enrich(institutions, programs, ledger_path=path)
    assert row["approval_id"] != original
    assert last_listed["approval_id"] == original
    assert last_listed["last_listed"] == "November 2026"
    assert last_listed["aps_title"] == "Practical Nursing"
    assert last_listed["mtcu"] == "00104"
    assert last_listed["source"] == "college-programs"
    assert "status" not in last_listed
    assert refreshed["snapshots"][-1]["reviews"] == decisions


def test_disappearance_keeps_history_and_exact_return_uses_existing_id(tmp_path):
    institutions = _institutions()
    programs = _programs()
    ledger, ids, _ = _reconcile(institutions, programs)
    candidate = _programs(year="December 2026")
    del candidate["colleges"]["niagara"][1:]
    ledger, _, _ = _reconcile(institutions, candidate, ledger)
    path = tmp_path / "identity-ledger.json"
    ps_identity._write(path, ledger)
    [last_listed] = ps_identity.enrich(institutions, candidate, ledger_path=path)
    assert last_listed["approval_id"] == ids["niagara", "college-programs", "01197"]
    assert last_listed["mtcu"] is None
    assert last_listed["last_listed"] == "November 2026"
    assert len(ledger["snapshots"][-1]["changes"]["approvals"]["last_listed"]) == 2

    returning = _programs(year="January 2027")
    refreshed, returned_ids, _ = _reconcile(institutions, returning, ledger)
    assert returned_ids == ids
    assert len(refreshed["snapshots"][-1]["changes"]["approvals"]["returned"]) == 2
    assert refreshed["snapshots"][-1]["checksums"]["approvals"] == ledger["snapshots"][0]["checksums"]["approvals"]


def test_duplicate_approval_candidate_stops_publication():
    programs = _programs()
    programs["colleges"]["niagara"].append(deepcopy(programs["colleges"]["niagara"][0]))
    with pytest.raises(ps_identity.IdentityError, match="Duplicate approval key"):
        _reconcile(_institutions(), programs)


def test_conflicting_campus_aliases_stop_until_reviewed(tmp_path):
    institutions = _institutions()
    programs = _programs()
    ledger, _, campus_ids = _reconcile(institutions, programs)
    campuses = institutions[0]["campuses"]
    campuses[1]["address"] = campuses[0]["address"]
    with pytest.raises(ps_identity.IdentityError, match="Conflicting or ambiguous campus aliases"):
        _reconcile(institutions, programs, ledger)
    skills_id = campus_ids["niagara", "Skills Centre"]
    decisions = {"campuses": [{"institution_id": "niagara", "name": "Skills Centre", "action": "keep",
                               "id": skills_id, "reason": "The official directory confirms that the centre moved."}]}
    refreshed, _, _ = _reconcile(institutions, programs, ledger, decisions=decisions)
    path = tmp_path / "identity-ledger.json"
    ps_identity._write(path, refreshed)
    assert ps_identity.enrich(institutions, programs, ledger_path=path) == []
    assert campuses[1]["campus_id"] == skills_id


def test_ledger_checksum_mismatch_stops_publication(tmp_path):
    institutions = _institutions()
    programs = _programs()
    ledger, _, _ = _reconcile(institutions, programs)
    ledger["snapshots"][-1]["checksums"]["campuses"] = "bad hash"
    path = tmp_path / "identity-ledger.json"
    path.write_text(json.dumps(ledger), encoding="utf-8")
    with pytest.raises(ps_identity.IdentityError, match="checksums do not match"):
        ps_identity.enrich(institutions, programs, ledger_path=path)
