"""Review durable campus and college-approval identities before publishing a snapshot.

Preview with python -m pipeline.ps_identity refresh --programs candidate.json.
Use --refresh-source to check the Ministry source instead of a candidate file.
Supply --write after reviewing the report. To resolve conflicting evidence,
supply --decisions with a JSON object containing approvals and/or campuses lists.
Each decision needs a reason and action ("keep" with the existing id, or "new").
Key an approval decision on college_id, source_id and aps. Key a campus
decision on institution_id and name. Codes are always text.
"""
from __future__ import annotations

import argparse
import calendar
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unicodedata

from . import config, fetch


LEDGER = config.ROOT / "site" / "post-secondary" / "identity-ledger.json"
INSTITUTIONS = LEDGER.with_name("institutions.json")
SCHEMA_VERSION = 1
CIP_VERSION = "2021"
APPROVAL_FIELDS = (
    "aps", "aps_title", "credential", "credential_fr", "cip", "cip_title", "cip_title_fr",
    "mtcu", "mtcu_title", "mtcu_title_fr", "stem_bhase", "non_credit",
)
CAMPUS_FIELDS = (
    "name", "mcu", "kind", "partner_name", "affiliated", "address", "city", "postal_code",
    "status", "status_source", "source",
)
CHANGE_NAMES = ("added", "changed", "returned", "last_listed")


class IdentityError(fetch.SchemaChanged):
    """The postsecondary identities or snapshot need a maintainer's review."""


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _checksum(value) -> str:
    return sha256(_json(value).encode("utf-8")).hexdigest()


def _read(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise IdentityError(f"Cannot read {path}: {error}") from error


def _text(value, where: str) -> str:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise IdentityError(f"{where} must be nonempty text, found {value!r}")
    return value


def _period(label: str) -> str:
    month, _, year = label.partition(" ")
    months = list(calendar.month_name)[1:]
    if month not in months or len(year) != 4 or not year.isascii() or not year.isdecimal():
        raise IdentityError(f"Expected a list period like 'November 2026', found {label!r}")
    return f"{year}-{months.index(month) + 1:02}"


def _approval_rows(programs: dict) -> tuple[dict, dict]:
    source = programs["source"]
    source_id = _text(source.get("id"), "Approval source ID")
    listed = _text(source.get("year"), "Approval list period")
    cip_version = _text(source.get("cip_version", CIP_VERSION), "Approval CIP version")
    evidence = {"id": source_id, "listed": listed, "period": _period(listed), "cip_version": cip_version,
                "title": source.get("title"), "url": source.get("url")}
    records = {}
    for college_id, rows in programs["colleges"].items():
        for row in rows:
            aps = _text(row.get("aps"), f"{college_id} APS code")
            where = f"{college_id} APS {aps}"
            if row.get("mtcu") is not None:
                _text(row["mtcu"], f"{where} Ministry code")
            for name in ("aps_title", "credential", "cip"):
                _text(row.get(name), f"{where} {name}")
            if not isinstance(row.get("non_credit"), bool):
                raise IdentityError(f"{where} must state whether the approval is non-credit")
            key = (college_id, source_id, aps)
            if key in records:
                raise IdentityError(f"Duplicate approval key {key!r}")
            records[key] = {"college_id": college_id, "source_id": source_id, "cip_version": cip_version,
                            "row": {field: row.get(field) for field in APPROVAL_FIELDS}}
    return evidence, records


def _approval_conflict(old: dict, new: dict, active: bool) -> bool:
    before, after = old["row"], new["row"]
    grounded = all(before[k] == after[k] for k in ("credential", "cip", "non_credit"))
    same_ministry = before["mtcu"] == after["mtcu"]
    ministry_conflict = before["mtcu"] and after["mtcu"] and not same_ministry
    weak_rename = before["aps_title"] != after["aps_title"] and not (before["mtcu"] and same_ministry)
    changed_after_gap = not active and before != after
    return bool(not grounded or ministry_conflict or weak_rename or changed_after_gap
                or old["cip_version"] != new["cip_version"])


def _normalize(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _campus_aliases(row: dict) -> tuple[tuple[str, str], ...]:
    aliases = [(key, _normalize(row[key])) for key in ("name", "mcu") if row.get(key)]
    if row.get("address") and row.get("city"):
        aliases.append(("location", _normalize(row["address"]) + " | " + _normalize(row["city"])))
    return tuple(aliases)


def _campus_rows(institutions: list[dict]) -> tuple[dict, dict]:
    records = {}
    counted_with = {}
    institution_ids = set()
    for inst in institutions:
        iid = _text(inst.get("id"), "Institution ID")
        if iid in institution_ids:
            raise IdentityError(f"Duplicate institution ID {iid!r}")
        institution_ids.add(iid)
        labels = defaultdict(set)
        for campus in inst["campuses"]:
            name = _text(campus.get("name"), f"{iid} campus name")
            key = (iid, name)
            if key in records:
                raise IdentityError(f"Duplicate campus name {name!r} at {iid}")
            records[key] = {"institution_id": iid, "row": {field: campus.get(field) for field in CAMPUS_FIELDS}}
            for label in (name, campus.get("mcu")):
                if label:
                    labels[label].add(key)
        for campus in inst["campuses"]:
            target = campus.get("counted_with")
            if not target:
                continue
            key = (iid, campus["name"])
            matches = labels[target]
            if len(matches) != 1 or key in matches:
                raise IdentityError(f"Ambiguous counted-with campus {target!r} for {key!r}")
            counted_with[key] = next(iter(matches))
    return records, counted_with


def _match_campus(key: tuple, record: dict, by_alias: dict, existing: dict) -> str | None:
    row = record["row"]
    alias_sets = [by_alias[(key[0], alias)] for alias in _campus_aliases(row) if (key[0], alias) in by_alias]
    if not alias_sets:
        return None
    matches = set.intersection(*alias_sets)
    if len(matches) != 1:
        raise IdentityError(f"Conflicting or ambiguous campus aliases for {key!r}: {sorted(set.union(*alias_sets))}")
    match = next(iter(matches))
    old = existing[match]["row"]
    old_location = dict(_campus_aliases(old)).get("location")
    new_location = dict(_campus_aliases(row)).get("location")
    stable_mcu = old.get("mcu") and row.get("mcu") and _normalize(old["mcu"]) == _normalize(row["mcu"])
    stable_name = _normalize(old["name"]) == _normalize(row["name"])
    if ((old_location and new_location and old_location != new_location and not (stable_mcu and stable_name))
            or old.get("partner_name") != row.get("partner_name")):
        raise IdentityError(f"Contradictory campus identity evidence for {key!r} and {match}")
    return match


def _decision_map(decisions: dict, group: str, fields: tuple[str, ...]) -> dict:
    result = {}
    for decision in decisions.get(group, []):
        key = tuple(_text(decision.get(field), f"{group} review {field}") for field in fields)
        _text(decision.get("reason"), f"{group} review reason for {key!r}")
        if key in result or decision.get("action") not in {"keep", "new"}:
            raise IdentityError(f"Invalid or repeated {group} review decision for {key!r}")
        result[key] = decision
    return result


def _reviewed_match(key: tuple, decision: dict, existing: dict) -> str | None:
    if decision["action"] == "new":
        return None
    selected = decision.get("id")
    if selected not in existing:
        raise IdentityError(f"Unknown identity {selected!r} in review decision for {key!r}")
    record = existing[selected]
    if record.get("institution_id", record.get("college_id")) != key[0]:
        raise IdentityError(f"Review decision for {key!r} cannot move an identity between institutions")
    if "source_id" in record and record["source_id"] != key[1]:
        raise IdentityError(f"Review decision for {key!r} cannot move an identity between sources")
    return selected


def _reconcile_group(records: dict, existing: dict, revision: int, prefix: str, match, decisions: dict) -> tuple:
    assignments = {}
    proposed = dict(existing)
    changes = {name: [] for name in CHANGE_NAMES}
    claimed = set()
    next_number = max((int(id.removeprefix(prefix)) for id in existing), default=0) + 1
    for key, record in sorted(records.items()):
        reviewed = decisions.pop(key, None)
        id = _reviewed_match(key, reviewed, existing) if reviewed else match(key, record)
        before = existing.get(id)
        if id is None:
            id = f"{prefix}{next_number:06d}"
            next_number += 1
        if id in claimed:
            raise IdentityError(f"More than one current record matches {id}, including {key!r}")
        claimed.add(id)
        assignments[key] = id
        first_revision = before["first_revision"] if before else revision
        saved = {**record, "first_revision": first_revision, "last_revision": None}
        aliases = _campus_aliases(record["row"]) if prefix == "campus-" else (key,)
        saved["aliases"] = sorted(set(map(tuple, before["aliases"] if before else [])) | set(aliases))
        if not before:
            changes["added"].append(id)
        else:
            if before["last_revision"] is not None:
                changes["returned"].append(id)
            if any(before.get(field) != value for field, value in record.items()):
                changes["changed"].append(id)
        proposed[id] = saved
    if decisions:
        raise IdentityError(f"Unused review decisions: {sorted(decisions)}")
    changes["last_listed"] = sorted(id for id, entry in existing.items() if entry["last_revision"] is None and id not in claimed)
    for id in changes["last_listed"]:
        proposed[id] = {**existing[id], "last_revision": revision - 1}
    return proposed, assignments, changes


def _projection_checksum(records: dict, ids, fields: tuple[str, ...]) -> str:
    return _checksum({id: {field: records[id][field] for field in fields} for id in sorted(ids)})


def reconcile(institutions: list[dict], programs: dict, ledger: dict | None = None, *, decisions: dict | None = None) -> tuple:
    """Return a candidate ledger and current approval/campus assignments without editing inputs."""
    if ledger is not None and ledger.get("schema_version") != SCHEMA_VERSION:
        raise IdentityError("Unsupported postsecondary identity ledger schema")
    ledger = ledger or {"snapshots": [], "approvals": {}, "campuses": {}}
    decisions = decisions or {}
    if set(decisions) - {"approvals", "campuses"}:
        raise IdentityError("Review file supports approvals and campuses decisions")
    approval_reviews = _decision_map(decisions, "approvals", ("college_id", "source_id", "aps"))
    campus_reviews = _decision_map(decisions, "campuses", ("institution_id", "name"))
    snapshots = ledger["snapshots"]
    previous = snapshots[-1] if snapshots else None
    revision = previous["revision"] + 1 if previous else 1
    evidence, approval_rows = _approval_rows(programs)
    if previous and evidence["period"] < previous["source"]["period"]:
        raise IdentityError(f"Cannot replace {previous['source']['listed']} with an older program snapshot ({evidence['listed']})")
    if previous and evidence["id"] != previous["source"]["id"]:
        raise IdentityError(f"Approval source changed from {previous['source']['id']!r} to {evidence['id']!r}")
    campus_rows, counted_with = _campus_rows(institutions)
    colleges = {institution["id"] for institution in institutions if institution.get("type") == "college"}
    known_approvals = {record["college_id"] for record in ledger["approvals"].values()} | {key[0] for key in approval_rows}
    if missing_colleges := known_approvals - colleges:
        raise IdentityError(f"Approval records cannot be joined to college profiles: {sorted(missing_colleges)}")
    approval_aliases = defaultdict(list)
    for id, approval in ledger["approvals"].items():
        for alias in approval["aliases"]:
            approval_aliases[tuple(alias)].append(id)
    campus_aliases = defaultdict(set)
    current_campus_names = {}
    for id, campus in ledger["campuses"].items():
        for alias in campus["aliases"]:
            campus_aliases[(campus["institution_id"], tuple(alias))].add(id)
        if campus["last_revision"] is None:
            current_campus_names[(campus["institution_id"], campus["row"]["name"])] = id

    def match_approval(key: tuple, record: dict) -> str | None:
        candidates = approval_aliases[key]
        if not candidates:
            return None
        active = [id for id in candidates if ledger["approvals"][id]["last_revision"] is None]
        choices = active or candidates
        if len(choices) != 1:
            raise IdentityError(f"Ambiguous approval code reuse for {key!r}: {sorted(choices)}")
        id = choices[0]
        if _approval_conflict(ledger["approvals"][id], record, bool(active)):
            raise IdentityError(f"Contradictory approval evidence for {key!r} and {id}. Review APS reuse or a source correction.")
        return id

    approvals, approval_ids, approval_changes = _reconcile_group(
        approval_rows, ledger["approvals"], revision, "approval-", match_approval, approval_reviews,
    )
    def match_campus(key: tuple, record: dict) -> str | None:
        id = current_campus_names.get(key)
        if id:
            previous_row = ledger["campuses"][id]["row"]
            row = record["row"]
            if _campus_aliases(row) == _campus_aliases(previous_row) and row["partner_name"] == previous_row["partner_name"]:
                # An unchanged reviewed identity can replay even when a retired record shares its aliases.
                return id
        return _match_campus(key, record, campus_aliases, ledger["campuses"])

    campuses, campus_ids, campus_changes = _reconcile_group(
        campus_rows, ledger["campuses"], revision, "campus-", match_campus, campus_reviews,
    )
    for key, id in campus_ids.items():
        target_id = campus_ids[counted_with[key]] if key in counted_with else None
        campuses[id]["counted_with_campus_id"] = target_id
        before = ledger["campuses"].get(id)
        if before and before.get("counted_with_campus_id") != target_id and id not in campus_changes["changed"]:
            campus_changes["changed"].append(id)
    checksums = {
        "approvals": _projection_checksum(approvals, approval_ids.values(), ("college_id", "source_id", "cip_version", "row")),
        "campuses": _projection_checksum(campuses, campus_ids.values(), ("institution_id", "row", "counted_with_campus_id")),
    }
    if previous and evidence == previous["source"] and not decisions and not any(approval_changes.values()) and not any(campus_changes.values()):
        if checksums != previous["checksums"]:
            raise IdentityError("Reviewed postsecondary projection checksums do not match the ledger")
        return ledger, approval_ids, campus_ids
    snapshot = {"revision": revision, "source": evidence, "checksums": checksums,
                "previous_checksums": previous["checksums"] if previous else None,
                "changes": {"approvals": approval_changes, "campuses": campus_changes},
                "reviews": decisions}
    return {"schema_version": SCHEMA_VERSION, "snapshots": [*snapshots, snapshot],
            "approvals": approvals, "campuses": campuses}, approval_ids, campus_ids


def enrich(institutions: list[dict], programs: dict, *, ledger_path: Path = LEDGER) -> list[dict]:
    """Attach stable IDs and snapshot metadata. Return last-listed credit approvals."""
    ledger = _read(ledger_path)
    candidate, approval_ids, campus_ids = reconcile(institutions, programs, ledger)
    if candidate is not ledger:
        raise IdentityError("Unreviewed postsecondary inputs. Preview an identity refresh with python -m pipeline.ps_identity refresh.")
    snapshots = {snapshot["revision"]: snapshot for snapshot in ledger["snapshots"]}
    latest = ledger["snapshots"][-1]
    for college_id, rows in programs["colleges"].items():
        for row in rows:
            row["approval_id"] = approval_ids[(college_id, latest["source"]["id"], row["aps"])]
    for inst in institutions:
        for campus in inst["campuses"]:
            campus_id = campus["campus_id"] = campus_ids[(inst["id"], campus["name"])]
            target = ledger["campuses"][campus_id]["counted_with_campus_id"]
            if target:
                campus["counted_with_campus_id"] = target
    programs["identity_snapshot"] = {
        "schema_version": SCHEMA_VERSION, "revision": latest["revision"], "source": latest["source"],
        "checksums": latest["checksums"], "previous_checksums": latest["previous_checksums"],
        "changes": {group: {name: len(ids) for name, ids in changes.items()} for group, changes in latest["changes"].items()},
    }
    retired = []
    for id, approval in sorted(ledger["approvals"].items()):
        if approval["last_revision"] is None or approval["row"]["non_credit"]:
            continue
        source = snapshots[approval["last_revision"]]["source"]
        retired.append({**approval["row"], "approval_id": id, "college_id": approval["college_id"],
                        "source": source["id"], "last_listed": source["listed"], "cip_version": approval["cip_version"]})
    return retired


def _write(path: Path, ledger: dict) -> None:
    # Pack individual records on one line to keep the identity evidence visible in Git diffs.
    metadata = {key: value for key, value in ledger.items() if key not in {"approvals", "campuses"}}
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
    try:
        with temporary.open("w", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(metadata, indent=2, ensure_ascii=False).removesuffix("\n}"))
            for group in ("campuses", "approvals"):
                file.write(f",\n  {json.dumps(group)}: {{\n")
                lines = [f"    {json.dumps(key)}: {_json(value)}" for key, value in sorted(ledger[group].items())]
                file.write(",\n".join(lines))
                file.write("\n  }")
            file.write("\n}\n")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["refresh"])
    parser.add_argument("--institutions", type=Path, default=INSTITUTIONS)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--programs", type=Path, help="An explicit candidate projection. Otherwise build from the cached source.")
    inputs.add_argument("--refresh-source", action="store_true", help="Check the publisher for a newer source file")
    parser.add_argument("--ledger", type=Path, default=LEDGER)
    parser.add_argument("--decisions", type=Path, help="A JSON file of reviewed identity corrections or replacements")
    parser.add_argument("--initialize", action="store_true", help="Create the first ledger when it does not exist")
    parser.add_argument("--write", action="store_true", help="Accept the candidate ledger after reviewing the report")
    args = parser.parse_args()
    try:
        if args.ledger.exists() == args.initialize:
            raise IdentityError("Use --initialize only for the first identity snapshot")
        ledger = None if args.initialize else _read(args.ledger)
        institutions = _read(args.institutions)["institutions"]
        if args.programs:
            programs = _read(args.programs)
        else:
            from . import college_programs
            fetch.REVALIDATE = args.refresh_source
            programs = college_programs.build()
        candidate, _, _ = reconcile(institutions, programs, ledger, decisions=_read(args.decisions) if args.decisions else None)
        if candidate is ledger:
            print("Identity snapshot unchanged")
        else:
            snapshot = candidate["snapshots"][-1]
            print(json.dumps(snapshot, indent=2, ensure_ascii=True))
            if args.write:
                _write(args.ledger, candidate)
    except IdentityError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
