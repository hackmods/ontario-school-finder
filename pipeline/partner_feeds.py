"""Private provider import, acceptance and public projection (Tier 6)."""
from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

from . import config
from .application_dates import TORONTO

DIRECTORY = config.PIPELINE / "cache" / "partners"
CLASSES = {"college": "offerings", "university": "offerings",
           "transfer": "transfers", "lifelong": "learning"}
AUDIENCES = {"domestic", "international", "all"}
STATUSES = {"open", "closed", "waitlisted", "suspended", "unknown"}


class PartnerError(ValueError):
    """A private feed or its authorization needs review."""


def require(condition, message):
    if not condition:
        raise PartnerError(message)


def keys(value, fields, name):
    require(isinstance(value, dict) and set(value) == set(fields.split()),
            f"{name}: unexpected or missing fields")


def identifier(value, name):
    require(isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,99}", value),
            f"{name}: expected a stable text ID")
    return value


def nonempty(value, name):
    require(isinstance(value, str) and bool(value.strip()) and len(value) <= 4000,
            f"{name}: expected nonempty text")
    return value


def bilingual(value, name):
    keys(value, "en fr", name)
    for language in ("en", "fr"):
        nonempty(value[language], name)


def day(value, name):
    try:
        result = date.fromisoformat(value)
    except (TypeError, ValueError) as error:
        raise PartnerError(f"{name}: invalid ISO date") from error
    require(value == result.isoformat(), f"{name}: use YYYY-MM-DD")
    return result


def today_date():
    return datetime.now(TORONTO).date()


def official_url(value, domains, name):
    parts = urlsplit(nonempty(value, name))
    require(parts.scheme == "https" and parts.hostname and parts.username is None
            and parts.password is None and parts.port in {None, 443}
            and any(parts.hostname == host or parts.hostname.endswith("." + host) for host in domains),
            f"{name}: expected an authorized HTTPS domain")


def domain(inst):
    return urlsplit(inst["website"]).hostname.removeprefix("www.")


def validate_agreement(agreement, institutions):
    keys(agreement, "schema_version provider kind institutions contract_ref contact removal "
                    "effective expires cadence_days permissions synthetic", "agreement")
    require(agreement["schema_version"] == 1, "agreement: unsupported schema")
    identifier(agreement["provider"], "provider")
    require(agreement["kind"] in CLASSES, "agreement: unsupported provider class")
    owners = agreement["institutions"]
    require(isinstance(owners, list) and owners and len(set(owners)) == len(owners)
            and all(owner in institutions for owner in owners), "agreement: invalid institution scope")
    if agreement["kind"] in {"college", "university"}:
        require(len(owners) == 1 and institutions[owners[0]]["type"] == agreement["kind"],
                "agreement: expected one institution in the matching sector")
    for field in ("contract_ref", "contact", "removal"):
        nonempty(agreement[field], field)
    require(day(agreement["effective"], "effective") <= day(agreement["expires"], "expires"),
            "agreement: invalid period")
    require(type(agreement["cadence_days"]) is int and 1 <= agreement["cadence_days"] <= 365,
            "agreement: invalid update cadence")
    require(type(agreement["synthetic"]) is bool, "agreement: label synthetic state")
    keys(agreement["permissions"], "storage display archive export", "permissions")
    require(all(type(v) is bool for v in agreement["permissions"].values()),
            "agreement: explicit Boolean permissions required")
    require(agreement["permissions"]["storage"], "agreement: storage permission required")


def validate_program(program, institutions, colleges, scope, *, credit=True):
    keys(program, "institution program_id approval title", "program")
    owner = program["institution"]
    require(owner in scope and owner in institutions, "program: outside agreement scope")
    identifier(program["program_id"], "provider program")
    bilingual(program["title"], "program title")
    approval = program["approval"]
    if institutions[owner]["type"] == "college" and credit:
        require(approval is not None, "program: current college approval required")
    if approval is not None:
        identifier(approval, "college approval")
        matches = [p for p in colleges.get(owner, []) if p["approval_id"] == approval and not p["non_credit"]]
        require(institutions[owner]["type"] == "college" and len(matches) == 1,
                "program: missing or ambiguous college approval")


def validate_row(row, agreement, institutions, colleges):
    kind = agreement["kind"]
    common = "id valid_from valid_through official_url"
    if kind == "transfer":
        keys(row, common + " origin receiving conditions decision_url", "transfer")
        for side in ("origin", "receiving"):
            validate_program(row[side], institutions, colleges, agreement["institutions"])
        require(program_identity(row["origin"]) != program_identity(row["receiving"]),
                "transfer: origin and receiving must differ")
        owner = row["receiving"]["institution"]
        bilingual(row["conditions"], "transfer conditions")
        official_url(row["decision_url"], [domain(institutions[owner])], "receiving decision")
        official_url(row["official_url"], [domain(institutions[item]) for item in agreement["institutions"]],
                     "transfer official URL")
    else:
        keys(row, common + " program campus delivery language audience starts applications_from "
                         "applications_until status admission tuition", "offering")
        validate_program(row["program"], institutions, colleges, agreement["institutions"], credit=kind != "lifelong")
        owner = row["program"]["institution"]
        bilingual(row["admission"], "admission")
        bilingual(row["tuition"], "tuition context")
        require(row["delivery"] in {"in-person", "online", "hybrid", "unknown"}, "offering: unsupported delivery")
        require(row["language"] in {"en", "fr", "bilingual", "other", "unknown"}, "offering: unsupported language")
        require(row["audience"] in AUDIENCES and row["status"] in STATUSES,
                "offering: unsupported audience or status")
        if row["campus"] is not None:
            matches = [c for c in institutions[owner]["campuses"] if c.get("campus_id") == row["campus"]
                       and c.get("status") == "open"]
            require(len(matches) == 1, "offering: missing or ambiguous open campus")
        else:
            require(row["delivery"] in {"online", "unknown"}, "offering: campus required for campus delivery")
        starts = day(row["starts"], "term start")
        opening = day(row["applications_from"], "application start")
        closing = day(row["applications_until"], "application end")
        require(opening <= closing <= starts, "offering: invalid application window")
        official_url(row["official_url"], [domain(institutions[owner])], "offering official URL")
    identifier(row["id"], "row")
    require(day(row["valid_from"], "valid from") <= day(row["valid_through"], "valid through"),
            "row: invalid evidence period")


def program_identity(program):
    return program["institution"], program["program_id"], program["approval"]


def identity(kind, row):
    if kind == "transfer":
        return ("transfer", program_identity(row["origin"]), program_identity(row["receiving"]), row["valid_from"])
    return (kind, program_identity(row["program"]), row["campus"], row["starts"], row["audience"])


def validate_snapshot(agreement, snapshot, institutions, colleges):
    validate_agreement(agreement, institutions)
    keys(snapshot, "schema_version provider snapshot_id as_of rows", "snapshot")
    require(snapshot["schema_version"] == 1 and snapshot["provider"] == agreement["provider"],
            "snapshot: provider or schema mismatch")
    identifier(snapshot["snapshot_id"], "snapshot")
    seen_date = day(snapshot["as_of"], "snapshot date")
    require(day(agreement["effective"], "effective") <= seen_date <= day(agreement["expires"], "expires"),
            "snapshot: outside agreement period")
    require(isinstance(snapshot["rows"], list), "snapshot: expected full row list")
    seen_ids, seen_identities = set(), set()
    for row in snapshot["rows"]:
        validate_row(row, agreement, institutions, colleges)
        item = identity(agreement["kind"], row)
        require(row["id"] not in seen_ids and item not in seen_identities, "snapshot: duplicate ID or scope")
        seen_ids.add(row["id"])
        seen_identities.add(item)
    if agreement["kind"] != "transfer":
        for item in seen_identities:
            if item[-1] == "all":
                require(item[:-1] + ("domestic",) not in seen_identities
                        and item[:-1] + ("international",) not in seen_identities,
                        "snapshot: overlapping applicant scopes")


def changes(kind, previous, candidate):
    old = {row["id"]: row for row in previous["rows"]} if previous else {}
    new = {row["id"]: row for row in candidate["rows"]}
    if previous:
        require(day(candidate["as_of"], "date") >= day(previous["as_of"], "date"),
                "snapshot: cannot replace a newer snapshot")
        if previous["snapshot_id"] == candidate["snapshot_id"]:
            require(previous == candidate, "snapshot: reused snapshot ID")
    for item in old.keys() & new.keys():
        require(identity(kind, old[item]) == identity(kind, new[item]),
                f"snapshot: stable ID changed scope ({item}); retire old ID and assign new ID")
    old_keys = {identity(kind, row): item for item, row in old.items()}
    for item, row in new.items():
        require(old_keys.get(identity(kind, row), item) == item, "snapshot: same relationship changed stable ID")
    return {"added": sorted(new.keys() - old.keys()), "removed": sorted(old.keys() - new.keys()),
            "changed": sorted(item for item in old.keys() & new.keys() if old[item] != new[item]),
            "unchanged": sorted(item for item in old.keys() & new.keys() if old[item] == new[item])}


def review_payload(agreement, snapshot):
    value = json.dumps({"agreement": agreement, "snapshot": snapshot}, ensure_ascii=False,
                       sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(value).hexdigest()


def validate_review(agreement, snapshot, review, today):
    keys(review, "digest provider_reviewer provider_review_ref provider_reviewed local_reviewer "
                 "local_review_ref local_reviewed sample_ids approved", "review")
    require(review["digest"] == review_payload(agreement, snapshot) and review["approved"] is True,
            "review: acceptance must match complete candidate and agreement")
    for field in ("provider_reviewer", "provider_review_ref", "local_reviewer", "local_review_ref"):
        nonempty(review[field], field)
    require(review["provider_reviewer"].strip().casefold() != review["local_reviewer"].strip().casefold(),
            "review: independent provider and local reviewers required")
    snapshot_date = day(snapshot["as_of"], "snapshot date")
    for field in ("provider_reviewed", "local_reviewed"):
        require(snapshot_date <= day(review[field], field) <= today, "review: invalid review date")
    samples = review["sample_ids"]
    require(isinstance(samples, list) and len(set(samples)) == len(samples)
            and set(samples) <= {r["id"] for r in snapshot["rows"]}
            and (bool(samples) or not snapshot["rows"]), "review: actual candidate sample required")


def project(bundle, institutions, colleges, today, *, exporting=False):
    agreement, snapshot, review = (bundle[k] for k in ("agreement", "snapshot", "review"))
    validate_snapshot(agreement, snapshot, institutions, colleges)
    validate_review(agreement, snapshot, review, today)
    perms = agreement["permissions"]
    if (agreement["synthetic"] or not perms["display"] or (exporting and not perms["export"])
            or not day(agreement["effective"], "effective") <= today <= day(agreement["expires"], "expires")):
        return []
    fresh_until = day(snapshot["as_of"], "snapshot date") + timedelta(days=agreement["cadence_days"])
    records = []
    for row in snapshot["rows"]:
        start = day(row["valid_from"], "valid from")
        end = min(day(row["valid_through"], "valid through"), fresh_until,
                  day(agreement["expires"], "expires"))
        if agreement["kind"] != "transfer":
            end = min(end, day(row["starts"], "term start"))
        if today < start:
            continue
        current = today <= end
        if current:
            visible = dict(row)
        elif perms["archive"]:
            visible = {key: row[key] for key in ("id", "official_url") +
                       (("origin", "receiving", "decision_url") if agreement["kind"] == "transfer" else ("program",))}
        else:
            continue
        visible.update(provider=agreement["provider"], checked=snapshot["as_of"],
                       current=current, effective_through=end.isoformat(),
                       archive_allowed=perms["archive"], agreement_expires=agreement["expires"])
        visible["available"] = bool(current and agreement["kind"] != "transfer" and row["status"] == "open"
                                    and day(row["applications_from"], "application start") <= today
                                    <= day(row["applications_until"], "application end"))
        records.append(visible)
    return records


def read(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f"{path.name}: duplicate JSON key {key}")
            result[key] = value
        return result
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def write_atomic(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
            temporary = Path(file.name)
            json.dump(value, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temporary.replace(path)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def accepted_path(directory, provider):
    identifier(provider, "provider")
    return directory / (provider + ".json")


def identity_hash(kind, row):
    return sha256(json.dumps(identity(kind, row), separators=(",", ":")).encode("utf-8")).hexdigest()


def accept(agreement, snapshot, review, institutions, colleges, directory, today):
    validate_snapshot(agreement, snapshot, institutions, colleges)
    validate_review(agreement, snapshot, review, today)
    require(not agreement["synthetic"], "synthetic snapshots cannot be accepted")
    require(agreement["permissions"]["display"], "agreement: display permission required")
    require(day(agreement["effective"], "effective") <= today <= day(agreement["expires"], "expires"),
            "agreement: no current authorization")
    require(today <= day(snapshot["as_of"], "snapshot date") + timedelta(days=agreement["cadence_days"]),
            "snapshot: too old to accept")
    path = accepted_path(directory, agreement["provider"])
    prior = read(path) if path.exists() else {}
    require("revoked" not in prior, "provider revoked; use a new agreement and provider ID")
    if prior:
        require(prior["agreement"]["kind"] == agreement["kind"], "provider class changed")
    report = changes(agreement["kind"], prior.get("snapshot"), snapshot)
    ledger = dict(prior.get("ledger", {}))
    by_scope = {scope: item for item, scope in ledger.items()}
    for row in snapshot["rows"]:
        item, scope = row["id"], identity_hash(agreement["kind"], row)
        require(ledger.get(item, scope) == scope and by_scope.get(scope, item) == item,
                f"snapshot: historical stable ID or scope conflict ({item})")
        ledger[item] = scope
    write_atomic(path, {"agreement": agreement, "snapshot": snapshot, "review": review, "ledger": ledger})
    return report


def revoke(directory, provider, reason, today):
    path = accepted_path(directory, provider)
    require(path.exists(), "provider does not exist")
    nonempty(reason, "revocation reason")
    write_atomic(path, {"revoked": today.isoformat(), "reason": reason, "provider": provider})


def public_records(institutions, colleges, *, today=None, directory=None, exporting=False):
    directory = Path(directory or DIRECTORY)
    today = today or today_date()
    result = {category: [] for category in CLASSES.values()}
    for path in sorted(directory.glob("*.json")):
        bundle = read(path)
        if "revoked" in bundle:
            continue
        keys(bundle, "agreement snapshot review ledger", "accepted bundle")
        agreement = bundle["agreement"]
        require(path == accepted_path(directory, agreement["provider"]), "provider filename mismatch")
        records = project(bundle, institutions, colleges, today, exporting=exporting)
        result[CLASSES[agreement["kind"]]].extend(records)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DIRECTORY)
    parser.add_argument("--data", type=Path, default=config.OUT)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "accept"):
        command = commands.add_parser(name)
        command.add_argument("agreement", type=Path)
        command.add_argument("snapshot", type=Path)
        if name == "accept":
            command.add_argument("review", type=Path)
    remove = commands.add_parser("revoke")
    remove.add_argument("provider")
    remove.add_argument("reason")
    commands.add_parser("status")
    commands.add_parser("export")
    args = parser.parse_args(argv)
    try:
        require(args.directory.resolve().is_relative_to((config.PIPELINE / "cache").resolve()),
                "private directory must be inside ignored pipeline/cache")
        today = today_date()
        if args.command == "revoke":
            revoke(args.directory, args.provider, args.reason, today)
            return 0
        institutions = {i["id"]: i for i in read(args.data / "post-secondary.json")["institutions"]}
        colleges = read(args.data / "college-programs.json")["colleges"]
        if args.command in ("check", "accept"):
            agreement, snapshot = read(args.agreement), read(args.snapshot)
            validate_snapshot(agreement, snapshot, institutions, colleges)
            if args.command == "accept":
                report = accept(agreement, snapshot, read(args.review), institutions, colleges, args.directory, today)
            else:
                path = accepted_path(args.directory, agreement["provider"])
                prior = read(path) if path.exists() else {}
                require("revoked" not in prior, "provider has been revoked")
                report = changes(agreement["kind"], prior.get("snapshot"), snapshot)
            result = {"digest": review_payload(agreement, snapshot), "changes": report}
        elif args.command == "status":
            current = public_records(institutions, colleges, directory=args.directory, today=today)
            result = {category: {"current": sum(r["current"] for r in rows),
                                 "archived": sum(not r["current"] for r in rows)}
                      for category, rows in current.items()}
        else:
            result = public_records(institutions, colleges, directory=args.directory, today=today, exporting=True)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.exit(1, f"Partner feed rejected: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
