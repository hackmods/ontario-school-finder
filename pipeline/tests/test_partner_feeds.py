"""Validate the separate feeds using only explicitly synthetic fixtures."""
from copy import deepcopy
from datetime import date
from pathlib import Path

import pytest

from pipeline.partner_feeds import (
    PartnerError, accept, changes, identity_hash, project, provider_lock, public_records,
    read, review_payload, revoke, snapshot_hash, validate_snapshot, write_atomic,
)


DATA = Path(__file__).with_name("fixtures") / "partners" / "synthetic.json"
TODAY = date(2026, 12, 18)


@pytest.fixture
def sample():
    return read(DATA)


def review(agreement, snapshot, today=TODAY):
    return {"digest": review_payload(agreement, snapshot), "provider_reviewer": "fixture provider",
            "provider_review_ref": "fixture provider review", "provider_reviewed": today.isoformat(),
            "local_reviewer": "fixture reader", "local_review_ref": "fixture local review",
            "local_reviewed": today.isoformat(), "sample_ids": [r["id"] for r in snapshot["rows"]],
            "approved": True}


def bundle(sample, index=0):
    item = sample["bundles"][index]
    agreement, snapshot = item["agreement"], item["snapshot"]
    # Exercise the permitted projection branch only in ephemeral unit tests.
    agreement["synthetic"] = False
    return agreement, snapshot, review(agreement, snapshot)


def sources(sample):
    return sample["institutions"], sample["colleges"]


def test_all_four_provider_classes_validate_and_synthetic_cannot_publish(sample, tmp_path):
    for item in sample["bundles"]:
        a, s = item["agreement"], item["snapshot"]
        validate_snapshot(a, s, *sources(sample))
        item["review"] = review(a, s)
        item["ledger"] = {row["id"]: identity_hash(a["kind"], row) for row in s["rows"]}
        item["snapshots"] = {s["snapshot_id"]: snapshot_hash(s)}
        assert project(item, *sources(sample), TODAY) == []
        with pytest.raises(PartnerError, match="synthetic"):
            accept(a, s, item["review"], *sources(sample), tmp_path, TODAY)
        write_atomic(tmp_path / (a["provider"] + ".json"), item)
    assert public_records(*sources(sample), directory=tmp_path, today=TODAY) == {
        "offerings": [], "transfers": [], "learning": []}


def test_current_availability_stays_tied_to_campus_and_audience(sample):
    a, s, r = bundle(sample)
    rows = project({"agreement": a, "snapshot": s, "review": r}, *sources(sample), TODAY)
    current = {row["id"]: row for row in rows}
    assert current["001"]["available"] is True
    assert current["002"]["status"] == "closed" and not current["002"]["available"]
    assert current["003"]["status"] == "waitlisted" and not current["003"]["available"]
    assert current["004"]["current"] is False and not current["004"]["available"]
    assert not {"admission", "status", "tuition"} & current["004"].keys()
    assert current["001"]["program"]["program_id"] == "001"
    assert all("contact" not in row and "provider_reviewer" not in row for row in rows)


def test_correction_removal_replay_and_revocation(sample, tmp_path):
    a, s, r = bundle(sample)
    assert accept(a, s, r, *sources(sample), tmp_path, TODAY)["added"] == ["001", "002", "003", "004"]
    assert accept(a, s, r, *sources(sample), tmp_path, TODAY)["changed"] == []
    corrected = sample["corrected"]
    next_day = date(2026, 12, 19)
    result = accept(a, corrected, review(a, corrected, next_day), *sources(sample), tmp_path, next_day)
    assert result["changed"] == ["001"] and result["removed"] == ["004"]
    rows = public_records(*sources(sample), directory=tmp_path, today=next_day)["offerings"]
    assert {r["id"] for r in rows} == {"001", "002", "003"}
    assert not any(r["available"] for r in rows)
    revoke(tmp_path, a["provider"], "fixture permission withdrawn", next_day)
    assert "snapshot" not in read(tmp_path / (a["provider"] + ".json"))
    assert not public_records(*sources(sample), directory=tmp_path, today=next_day)["offerings"]
    with pytest.raises(PartnerError, match="revoked"):
        accept(a, corrected, review(a, corrected, next_day), *sources(sample), tmp_path, next_day)


def test_expiry_and_permission_gates(sample, tmp_path):
    a, s, _ = bundle(sample)
    a["cadence_days"] = 2
    a["permissions"]["archive"] = False
    accept(a, s, review(a, s), *sources(sample), tmp_path, TODAY)
    assert len(public_records(*sources(sample), directory=tmp_path, today=TODAY)["offerings"]) == 3
    assert not public_records(*sources(sample), directory=tmp_path, today=TODAY, exporting=True)["offerings"]
    assert not public_records(*sources(sample), directory=tmp_path, today=date(2026, 12, 21))["offerings"]
    a["permissions"].update(archive=True, export=True)
    accept(a, s, review(a, s), *sources(sample), tmp_path, TODAY)
    older = public_records(*sources(sample), directory=tmp_path, today=date(2026, 12, 21), exporting=True)["offerings"]
    assert len(older) == 4 and all(not r["current"] and "status" not in r for r in older)
    assert not public_records(*sources(sample), directory=tmp_path, today=date(2028, 1, 2))["offerings"]


@pytest.mark.parametrize("update, message", [
    ({"campus": "invented"}, "campus"), ({"official_url": "https://college.example.invalid.evil.test/"}, "domain"),
    ({"audience": "invented"}, "audience"), ({"valid_from": "2027-02-01"}, "period"),
    ({"applications_until": "2028-01-01"}, "window"), ({"admission": {"en": "English"}}, "fields"),
])
def test_invalid_row_rejected(sample, update, message):
    a, s, _ = bundle(sample)
    s["rows"][0].update(update)
    with pytest.raises(PartnerError, match=message):
        validate_snapshot(a, s, *sources(sample))


def test_ambiguous_approval_overlap_and_stable_ids(sample):
    a, s, _ = bundle(sample)
    duplicate = deepcopy(s["rows"][0])
    duplicate["id"] = "005"
    s["rows"].append(duplicate)
    with pytest.raises(PartnerError, match="duplicate"):
        validate_snapshot(a, s, *sources(sample))
    s["rows"].pop()
    s["rows"][0]["audience"] = "all"
    with pytest.raises(PartnerError, match="overlapping"):
        validate_snapshot(a, s, *sources(sample))
    s["rows"][0]["audience"] = "domestic"
    duplicate = deepcopy(sample["colleges"]["fixture-college"][0])
    sample["colleges"]["fixture-college"].append(duplicate)
    with pytest.raises(PartnerError, match="approval"):
        validate_snapshot(a, s, *sources(sample))
    candidate = deepcopy(s)
    candidate["snapshot_id"] = "new"
    candidate["rows"][0]["campus"] = "campus-fixture-b"
    with pytest.raises(PartnerError, match="changed scope"):
        changes(a["kind"], s, candidate)


def test_review_digest_independent_people_and_transfer_decision(sample, tmp_path):
    a, s, r = bundle(sample, 2)
    s["rows"][0]["conditions"]["en"] = "Altered fixture"
    with pytest.raises(PartnerError, match="complete candidate"):
        accept(a, s, r, *sources(sample), tmp_path, TODAY)
    r = review(a, s)
    r["local_reviewer"] = r["provider_reviewer"].upper()
    with pytest.raises(PartnerError, match="independent"):
        accept(a, s, r, *sources(sample), tmp_path, TODAY)
    s["rows"][0]["decision_url"] = s["rows"][0]["official_url"]
    with pytest.raises(PartnerError, match="receiving decision"):
        validate_snapshot(a, s, *sources(sample))


def test_stable_identity_is_retained_across_removal(sample, tmp_path):
    a, s, r = bundle(sample)
    accept(a, s, r, *sources(sample), tmp_path, TODAY)
    corrected = sample["corrected"]
    next_day = date(2026, 12, 19)
    accept(a, corrected, review(a, corrected, next_day), *sources(sample), tmp_path, next_day)
    reappear = deepcopy(corrected)
    reappear["snapshot_id"] = "fixture-3"
    row = deepcopy(s["rows"][3])
    row["id"] = "different"
    reappear["rows"].append(row)
    with pytest.raises(PartnerError, match="historical stable ID"):
        accept(a, reappear, review(a, reappear, next_day), *sources(sample), tmp_path, next_day)



def test_overlap_and_ambiguous_program_mapping(sample):
    a, s, _ = bundle(sample, 2)
    row = deepcopy(s["rows"][0])
    row["id"] = "another"
    row["valid_from"] = "2026-12-02"
    s["rows"].append(row)
    with pytest.raises(PartnerError, match="overlapping transfer periods"):
        validate_snapshot(a, s, *sources(sample))

    a, s, _ = bundle(sample)
    sample["colleges"]["fixture-college"].append({"approval_id": "second", "non_credit": False})
    s["rows"][1]["program"]["approval"] = "second"
    with pytest.raises(PartnerError, match="multiple approvals"):
        validate_snapshot(a, s, *sources(sample))


def test_concurrent_mutations_and_untampered_snapshot(sample, tmp_path):
    a, s, r = bundle(sample)
    with provider_lock(tmp_path, a["provider"]):
        with pytest.raises(PartnerError, match="write already in progress"):
            accept(a, s, r, *sources(sample), tmp_path, TODAY)
    accept(a, s, r, *sources(sample), tmp_path, TODAY)
    path = tmp_path / (a["provider"] + ".json")
    saved = read(path)
    saved["ledger"]["001"] = "0" * 64
    write_atomic(path, saved)
    with pytest.raises(PartnerError, match="invalid current identity ledger"):
        public_records(*sources(sample), directory=tmp_path, today=TODAY)

def test_catalogue_changes_withhold_only_affected_rows(sample, tmp_path):
    a, s, r = bundle(sample)
    accept(a, s, r, *sources(sample), tmp_path, TODAY)
    sample["institutions"]["fixture-college"]["campuses"][1]["status"] = "ended"
    rows = public_records(*sources(sample), directory=tmp_path, today=TODAY)["offerings"]
    assert {row["id"] for row in rows} == {"001", "002"}
    sample["colleges"]["fixture-college"].clear()
    assert not public_records(*sources(sample), directory=tmp_path, today=TODAY)["offerings"]

def test_public_template_renders_live_and_archive_shapes(sample):
    from jinja2 import ChoiceLoader, DictLoader, Environment, FileSystemLoader, select_autoescape

    template_dir = DATA.parents[4] / "site" / "templates"
    env = Environment(loader=ChoiceLoader([
        DictLoader({"base.html": "{% block head %}{% endblock %}{% block main %}{% endblock %}{% block scripts %}{% endblock %}",
                    "_ps-trail.html": ""}),
        FileSystemLoader(template_dir),
    ]), autoescape=select_autoescape())
    env.globals.update(asset=lambda x: x, u=lambda x: x,
                       _=lambda text, **kwargs: text.format(**kwargs))
    env.filters["long_date"] = str
    rows = {"offerings": [], "transfers": [], "learning": []}
    for index, category in [(0, "offerings"), (2, "transfers"), (3, "learning")]:
        a, s, r = bundle(sample, index)
        projected = project({"agreement": a, "snapshot": s, "review": review(a, s)}, *sources(sample), TODAY)
        if category == "transfers":
            archived = deepcopy(s)
            archived["rows"][0]["valid_through"] = "2026-12-17"
            projected += project({"agreement": a, "snapshot": archived, "review": review(a, archived)},
                                 *sources(sample), TODAY)
        for row in projected:
            for key in (["origin", "receiving"] if category == "transfers" else ["program"]):
                row[key].update(institution_name="Fixture institution", institution_path="/fixture/")
            row["campus_name"] = "Fixture campus"
        rows[category].extend(projected)
    for lang in ("en", "fr"):
        result = env.get_template("ps-partner-pathways.html").render(
            lang=lang, heading="Test", intro="Test", records=rows)
        assert "data-partner-row" in result
        assert "data-partner-open hidden" in result
        assert "data-current=\"no\"" in result
        assert "fixture provider review" not in result
        assert "Applicable from 2026-12-01 through 2027-01-01" in result
        if lang == "en":
            assert result.count("Ask the receiving institution for a decision.") == 1
