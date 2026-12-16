import pytest

from pipeline import postsecondary, ps_catalogue, ps_discovery


def test_nearest_uses_permanent_ids_even_when_history_moves():
    school = dict(bsid="s", lat=43, lon=-79, level="secondary")
    main = dict(campus_id="a", status="open", kind="main", affiliated=False, pin=True, lat=43, lon=-78)
    old = dict(main, campus_id="b", status="ended", lon=-79)
    partner = dict(main, campus_id="c", kind="partner", lon=-79)
    for order in [[main, old, partner], [old, partner, main]]:
        record = dict(id="i", type="college", campuses=order)
        result = postsecondary.nearest([school], [record])
        assert result["s"]["c"][:2] == ["i", "a"]
        assert {c["campus_id"] for c in order if ps_discovery.mapped(c)} == {"a", "c"}


def test_review_dates_and_readers():
    today = "2026-12-15"
    src = dict(url="https://example.ca/", read="2026-12-14", checked_on=today, read_by="a", checked_by="b")
    assert postsecondary._source_ok(src, today) is None
    assert postsecondary._source_ok(dict(src, checked_by=" A "), today)
    assert postsecondary._source_ok(dict(src, checked_on="2026-12-13"), today)
    assert postsecondary._fees_problems({"fees_" + k: v for k, v in dict(src, checked_on="2026-12-13").items()}, today)


def test_observations_keep_suppression_and_published_totals_separate():
    cell = dict(n=17, note="at_least")
    hidden = dict(n=None, note="suppressed")
    latest = dict(year="2024-25", total=cell, domestic=cell, international=hidden)
    psis = dict(source_id="psis", year="2024/2025", total=21, total_why=None, full_time=15, full_time_why=None,
                part_time=3, part_time_why=None)
    inst = dict(id="i", type="college", campuses=[dict(campus_id="c", headcount=hidden)], trend=[latest],
                latest=latest, enrolment_source="mcu", psis_enrol=psis)
    programs = dict(identity_snapshot=dict(source=dict(cip_version="2021"), revision=1),
                    colleges={"i": [dict(approval_id="a", non_credit=False)]},
                    source=dict(id="list", cip_titles_source="cip"))
    sources = {k: dict(downloaded=True, licence_status="open", publisher="p", url="https://example.ca",
                       licence="open", licence_url="https://example.ca", retrieved="2026-12-15",
                       published=None, note="notes") for k in ["mcu", "psis", "list", "cip"]}
    manifest = {k: dict(sha256="a" * 64) for k in sources}
    data = ps_catalogue.build([inst], programs, sources, manifest)
    assert not data["offerings"] and not data["intakes"] and not data["relationships"]
    totals = [r for r in data["observations"] if r["cohort"] == "total"]
    assert [r["value"] for r in totals] == [17, None, 21]
    assert totals[0]["lower_bound"] and totals[1]["missing"] == "suppressed"
    assert totals[2]["unit"] == "program_enrolments" and totals[2]["calculation"] == "published"
    with pytest.raises(ValueError, match="Ambiguous"):
        ps_catalogue.build([dict(inst, trend=[latest, latest])], programs, sources, manifest)


def test_delivery_evidence_stays_with_its_campus_term_and_authority():
    proof = dict(publisher="College", reviewed="2026-12-01", url="https://example.ca/program")
    evidence = dict(proof, valid_from="2026-12-01", valid_to="2027-01-31", status="open", offering_id="o")
    offered = dict(evidence, institution_id="i", approval_id="a", campus_id="c", delivery="hybrid", language="fr")
    intake = dict(evidence, intake_id="t", applicant_group="domestic", term="winter", status="suspended")
    career = dict(proof, approval_id="a", scheme="NOC", edition="2021", code="12345", relationship="association")

    def check(o=offered, t=intake, links=(career,)):
        ps_catalogue.validate_links({"a": "i"}, {"c": "i", "other": "j"}, [o], [t], links)

    check()
    check(dict(offered, campus_id=None, delivery="online"), dict(intake, status="unknown"))
    for o in [dict(offered, campus_id="other"), dict(offered, campus_id=None), dict(offered, url=""),
              dict(offered, institution_id="j")]:
        with pytest.raises(ValueError):
            check(o=o)
    with pytest.raises(ValueError):
        check(t=dict(intake, valid_to="2027-02-10"))
    with pytest.raises(ValueError):
        check(links=(dict(career, relationship="recognized"),))
    with pytest.raises(ValueError):
        check(links=(career, career))


def test_program_associations_require_same_college_and_direct_proof():
    owners = {"approval-1": "A", "approval-2": "A", "approval-3": "B"}
    programs = dict(colleges={"A": [dict(approval_id=k, aps_title="Nursing", non_credit=False)
                                   for k in ("approval-1", "approval-2")]})
    assert len(ps_catalogue.academic_programs(programs, owners, [])) == 2
    link = dict(publisher="College", url="https://example.ca", reviewed="2026-12-01",
                approval_id="approval-2", anchor_id="approval-1")
    assert ps_catalogue.academic_programs(programs, owners, [link])["program-1"]["approvals"] == ["approval-1", "approval-2"]
    for other in [dict(link, anchor_id="approval-3"), dict(link, url=""), dict(link, anchor_id="approval-2")]:
        with pytest.raises(ValueError):
            ps_catalogue.academic_programs(programs, owners, [other])
