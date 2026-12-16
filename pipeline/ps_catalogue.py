"""Internal evidence projection. Approvals alone never establish delivery or qualification."""
from datetime import date
from urllib.parse import urlsplit


def _unique(rows, key):
    indexed = {row[key]: row for row in rows}
    if len(indexed) != len(rows) or not all(indexed):
        raise ValueError(f"Missing or duplicate {key}")
    return indexed


def _evidence(row):
    link = urlsplit(row["url"])
    if link.scheme != "https" or not link.hostname or not row["publisher"]:
        raise ValueError("Expected a named publisher and official evidence URL")
    return date.fromisoformat(row["reviewed"])


def validate_links(owners, campuses, offerings, intakes, relationships):
    """No public availability badges. Validate evidence separately at each level."""
    offered = _unique(offerings, "offering_id")
    _unique(intakes, "intake_id")
    for row in offerings:
        if owners.get(row["approval_id"]) != row["institution_id"] or not row["institution_id"]:
            raise ValueError("Offering must reference its own institution's approval")
        campus = row["campus_id"]
        if campus is None:
            if row["delivery"] != "online":
                raise ValueError("Physical delivery requires a campus")
        elif campuses.get(campus) != row["institution_id"]:
            raise ValueError("Campus belongs to another institution or is unknown")
        if row["delivery"] not in {"online", "in-person", "hybrid", "unknown"} or not row["language"]:
            raise ValueError("Specify delivery and language, using unknown if necessary")
    for row in intakes:
        if row["offering_id"] not in offered or not row["term"] or not row["applicant_group"]:
            raise ValueError("Intake requires an offering, term and applicant group")
        parent = offered[row["offering_id"]]
        if not parent["valid_from"] <= row["valid_from"] <= row["valid_to"] <= parent["valid_to"]:
            raise ValueError("Intake outside offering validity")
    for row in (*offerings, *intakes):
        reviewed = _evidence(row)
        if row["status"] not in {"unknown", "unavailable", "suspended", "open", "closed"}:
            raise ValueError("Unknown status value")
        if max(reviewed, date.fromisoformat(row["valid_from"])) > date.fromisoformat(row["valid_to"]):
            raise ValueError("Invalid evidence period")
    seen = set()
    for row in relationships:
        _evidence(row)
        key = tuple(row[k] for k in ("approval_id", "scheme", "edition", "code", "relationship", "url"))
        if not all(key) or key in seen or key[0] not in owners:
            raise ValueError("Invalid or duplicate relationship")
        if key[4] not in {"NOC": {"association", "exploration"}, "standard": {"aligned"},
                           "regulator": {"recognized"}}.get(key[1], set()):
            raise ValueError("Relationship does not match its authority")
        seen.add(key)


def academic_programs(programs, owners, associations):
    """Use one provisional identity per approval until the college documents a shared program.

    An association names a permanent anchor approval and a second approval of the same
    college. Both public approval URLs survive grouping. A title or shared CIP is never proof.
    """
    anchors = {}
    for item in associations:
        _evidence(item)
        key, anchor = item["approval_id"], item["anchor_id"]
        if key in anchors or key == anchor or key not in owners or owners[key] != owners.get(anchor):
            raise ValueError("Ambiguous academic program association")
        anchors[key] = anchor
    if set(anchors) & set(anchors.values()):
        raise ValueError("A program anchor cannot itself point to another approval")
    groups = {}
    for rows in programs["colleges"].values():
        for row in rows:
            if row["non_credit"]:
                continue
            key = row["approval_id"]
            program_id = "program-" + anchors.get(key, key).removeprefix("approval-")
            group = groups.setdefault(program_id, dict(institution_id=owners[key], approvals=[]))
            group["approvals"].append(key)
    for group in groups.values():
        group["approvals"].sort()
    return groups


def build(institutions, programs, sources, manifest, *, offerings=(), intakes=(), relationships=(), associations=()):
    """Join the public projections by permanent identifiers, without title matching."""
    version = programs["identity_snapshot"]["source"]["cip_version"]
    if version != "2021":
        raise ValueError("Review the field titles and routes before changing CIP edition")
    campuses = {c["campus_id"]: i["id"] for i in institutions for c in i["campuses"]}
    owners = {p["approval_id"]: i for i, rows in programs["colleges"].items() for p in rows if not p["non_credit"]}
    validate_links(owners, campuses, offerings, intakes, relationships)
    groups = academic_programs(programs, owners, associations)
    versions, metrics, resources = {}, [], []
    seen = set()

    def register(sid):
        src = sources[sid]
        checksum = manifest[sid]["sha256"]
        if not checksum or not src["downloaded"] or src["licence_status"] != "open":
            raise ValueError(f"Review the evidence and licence for {sid}")
        versions[sid] = {k: src[k] for k in ("publisher", "url", "licence", "licence_url", "retrieved", "published", "note")}
        versions[sid].update(sha256=checksum, outcome="validated", uses=["display", "download"],
                             review="monthly" if sid == programs["source"]["id"] else "annual")
        return checksum

    register(programs["source"]["id"])
    register(programs["source"]["cip_titles_source"])

    def observe(entity, sid, year, cohort, population, unit, value, note):
        key = (entity, "enrolment", sid, versions[sid]["sha256"], year, "ON", cohort, population, unit)
        if key in seen or (value is None) != (note not in (None, "at_least")):
            raise ValueError(f"Ambiguous enrolment observation {key}")
        seen.add(key)
        metrics.append(dict(entity=entity, metric="enrolment", source=sid, period=year, geography="ON",
                            cohort=cohort, population=population, unit=unit, value=value,
                            missing=note if value is None else None, lower_bound=note == "at_least",
                            calculation="published" if unit == "program_enrolments" else "sum_visible_cells"))

    for inst in institutions:
        if fees := inst.get("fees"):
            for key, purpose in (("url", "fees"), ("intl_url", "international"), ("calculator_url", "calculator")):
                if fees.get(key):
                    resources.append(dict(institution=inst["id"], purpose=purpose, url=fees[key],
                                          read=fees["read"], checked_on=fees["checked_on"]))
        sid = inst["enrolment_source"]
        register(sid)
        population = "full_time_fall" if inst["type"] == "college" else "fall"
        for row in inst["trend"]:
            for cohort in ("total", "domestic", "international"):
                cell = row[cohort]
                observe(inst["id"], sid, row["year"], cohort, population, "headcount", cell["n"], cell["note"])
        for campus in inst["campuses"]:
            cell = campus["headcount"]
            observe(campus["campus_id"], sid, inst["latest"]["year"], "total", population, "headcount", cell["n"], cell["note"])
        if psis := inst.get("psis_enrol"):
            register(psis["source_id"])
            for cohort in ("total", "full_time", "part_time"):
                observe(inst["id"], psis["source_id"], psis["year"], cohort, "fall", "program_enrolments",
                        psis[cohort], psis[cohort + "_why"])
    return dict(schema_version=1, approval_revision=programs["identity_snapshot"]["revision"],
                sources=versions, observations=metrics, fee_resources=resources,
                academic_programs=groups, associations=associations, offerings=offerings,
                intakes=intakes, relationships=relationships)
