from datetime import date
import pytest
from pipeline import career_paths as cp

TODAY = date(2026, 12, 18)


def test_authority_and_institute_inventory():
    links = cp.evidence("sector", cp.SECTOR, TODAY)
    assert len([k for k in links if k[1] == "institute"]) == 9
    assert ("kenjgewin", "homepage") not in links
    assert cp.evidence("career", cp.CAREER, TODAY)["niagara-college", "diploma"]["current"]


def test_independent_checks_and_ownership():
    rows = list(cp.evidence("career", cp.CAREER, TODAY).values())
    for patch in (dict(checked_by="FIRST READER"), dict(checked_on="2027-01-01"),
                  dict(url="https://cno.org.example.org/")):
        with pytest.raises(ValueError):
            cp.reviewed([dict(rows[0], **patch), *rows[1:]], cp.CAREER, TODAY)
    for invalid in (rows[:-1], rows + rows[:1]):
        with pytest.raises(ValueError):
            cp.reviewed(invalid, cp.CAREER, TODAY)


def test_no_recommendation_for_ambiguous_retired_wrong_credential_or_stale():
    p = dict(college_id="niagara-college", cip="51.3901", credential="Diploma",
             aps_title="Practical Nursing", non_credit=False)
    src = cp.evidence("career", cp.CAREER, TODAY)
    cert = dict(p, credential="Certificate")
    assert cp.selections([cert, p], src)["nursing"][0]["program"] == p
    for rows in ([cert], [p, p], [dict(p, non_credit=True)], [dict(p, cip="51.3801")]):
        assert not cp.selections(rows, src)["nursing"]
    expired = cp.evidence("career", cp.CAREER, date(2027, 7, 1))
    assert not cp.selections([p], expired)["nursing"]
