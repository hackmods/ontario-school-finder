# Tier 6 provider integrations

This is a private acceptance pipeline with a bilingual public entry point at `/postsecondary/partner-pathways/`. It is ready for an authorized sample from one college, followed by a university, transfer provider and continuing education provider. There are no signed agreements, private accepted snapshots or confirmed partner feed records in this repository.

The date-sensitive records on the public page supplement official provider links. Application status is scoped to a particular institution, provider program ID, exact campus or online delivery, applicant group and start date. Transfer credit requires an assessment by the receiving institution.

## Agreement and pilot process

Maintain agreement, delivery and review files in private storage outside tracked files. Under the project, use `.partner-private/candidates/` for candidate JSON and `.partner-private/accepted/` for the accepted bundles. The private root survives clean pipeline rebuilds. A release checkout requires a deliberate copy of only its approved private records, including revocation tombstones. These directories must be protected by the operator and excluded from any public archive or version control. No automatic collection from portal pages occurs.

1. Obtain written terms with separate storage, public display, archive and redistribution permissions. Confirm the responsible contact, removal process, provider class, covered institutions, effective dates and refresh cadence. Record the actual terms using an internal contract reference. Scope renegotiation is an agreement change.
2. Ask the provider for a full structured snapshot, with no applicant-level or personal data. Compare against the college approval IDs and the current campus identity registry in `site/data`. University programs and non-credit learning retain a provider-specific program ID with a provider review and official institution link. They have no inferred approval or CIP assignment.
3. Run the private candidate validator and inspect the complete diff. Resolve ambiguous IDs with the provider before producing a corrected snapshot. A change to an applicant group, program, campus or term requires a new stable row identity. Corrections to status or conditions retain the identity. Full snapshot omissions are removals.
4. Obtain the provider's review of a sample and have a separate local reviewer validate the complete candidate, reconciliation, actual agreement and review evidence. The review file binds the exact candidate and agreement with a SHA-256 digest. Named reviewer fields and reference IDs are internal operator attestations. Actual signed terms and authorizations must be available to the operator.
5. Accept only the reviewed current candidate into private storage. Run the normal build and release check and inspect both languages. An empty snapshot is allowed for complete withdrawals. The static release uses the current public projection only. Without JavaScript, the route offers the public catalogues and institution directories. All feed records, including archived links, require a browser date check against agreement expiry. The page checks again every 30 seconds, on visibility changes, on history restoration, when filtering and before printing.
6. Re-run the status command regularly and build at least daily while any current feeds exist. The operator owns provider-specific cadence and release scheduling. Even on an older static page, current details and open-only filtering disappear in an Ontario-time browser after the reviewed evidence expires. Rebuild and deploy promptly when a feed expires or is revoked to remove archived public markup and HTML that has lost permission. Check that copies of deployment archives and source snapshots are removed according to the agreement.

## Commands

Run from the repository root using the existing Python environment.

```powershell
.venv/Scripts/python.exe -m pipeline.partner_feeds check .partner-private/candidates/agreement.json .partner-private/candidates/snapshot.json
.venv/Scripts/python.exe -m pipeline.partner_feeds accept .partner-private/candidates/agreement.json .partner-private/candidates/snapshot.json .partner-private/candidates/review.json
.venv/Scripts/python.exe -m pipeline.partner_feeds status
.venv/Scripts/python.exe -m pipeline.partner_feeds pilot
.venv/Scripts/python.exe -m pipeline.partner_feeds export
.venv/Scripts/python.exe -m pipeline.partner_feeds revoke provider-id "Written permission withdrawn"
```

The default output directory is the ignored `.partner-private/accepted/`. Each accepted file contains a single provider's agreement, complete current snapshot, review, historic identity hashes and snapshot checksums. The CLI restricts output directories to the ignored private root. The `check` action emits the candidate digest and added, changed, unchanged and removed row IDs. The `accept` action verifies permissions, agreement period, digest, named distinct reviewers, sample IDs and dates before atomically replacing the bundle. The provider-specific write lock prevents competing accept and revoke operations. If the operator process terminates unexpectedly, verify no provider mutation remains in progress before removing its stale lock. `status` reports public current and archived record counts. `export` emits JSON only for approved providers with explicit display **and** export permissions. No public download is automatically generated. Run the pilot command to validate the fictional examples and their correction report without accepting or publishing any data.

Revocation replaces an accepted file with a provider ID, date and reason. The next build removes its records. A new contract following revocation requires a new provider ID. The operator must also remove all privately retained candidate and deployment copies covered by a removal request. Never roll back a site artifact that reintroduces revoked fields.

## Accepted schema (version 1)

| Document | Fields |
|---|---|
| Agreement | schema_version, provider, kind (college, university, transfer, lifelong), institutions (stable IDs), contract_ref, contact, removal, effective, expires, cadence_days, permissions (storage, display, archive, export), synthetic, source_domains (explicit HTTPS source hosts) |
| Snapshot | schema_version, provider, snapshot_id, as_of, rows (complete provider snapshot) |
| Review | digest from check, provider_reviewer, provider_review_ref, provider_reviewed, local_reviewer, local_review_ref, local_reviewed, sample_ids and approved (Boolean attesting actual evidence) |
| Common row | id, valid_from, valid_through, official_url |
| Program reference | institution, program_id (unchanged provider code as text), approval (current college credit approval ID or null), title (en and fr) |
| Offering or learning row | program (reference), campus (stable campus ID or null for online or unspecified delivery), delivery, language, audience, starts, applications_from, applications_until, status, admission (en and fr), tuition (en and fr) |
| Directional transfer row | origin and receiving (program references), conditions (en and fr), decision_url (receiving institution's HTTPS domain) |

Use ISO dates and strict field names. A provider may explicitly record unknown status, delivery, language or tuition context. College credit records require a matching approval. The importer uses exact IDs and official HTTPS domains. A transfer or lifelong learning partner can supply source links on an authorized partner domain. Receiving institution decision links must still belong to the receiving institution. It never infers equivalence from the name of a program. Transfer routes cannot guarantee credit, admission or standing.

Stale rows lose their current and availability flags. Public detail is removed at rebuild and archived links and names survive only within an active agreement that permits archive and display. Any agreement expiration removes the full record at the next build. A row removed from a new snapshot is no longer projected, even if archival permission was given. A previously accepted record whose approval or campus is removed from the current public catalogue is also withheld. A reviewed transfer or offering must still resolve to current identities on every build. Agreement-private contact information and review references never appear in the public projection.

`pipeline/tests/fixtures/partners/synthetic.json` documents sample shapes for all four provider classes and a college correction. It uses reserved **.invalid** domains, fictional institution IDs and synthetic markers. The acceptance CLI cannot enable these files and the public loader suppresses any synthetic record. Focused tests exercise the synthetic values in temporary storage only.

## Remaining provider work

The operational gates require the actual providers' written terms, first structured sample, independent provider review, schema maintenance commitments and a removal rehearsal before activation. No external messages or agreement sign-offs have taken place.

The public guide uses the existing links to ONTransfer and the Ontario Colleges portal. Automated verification could not reach ONTransfer or inspect the Ontario Colleges challenge on December 18, 2026. They remain official link-only destinations, pending a human recheck. The public English and French OUInfo landing pages and Ontario Micro-credentials Portal were accessible on December 18, 2026. The [eCampusOntario Courses Portal](https://learnonline.ecampusontario.ca/) was independently confirmed by the implementation reader and integration reviewer on December 18, 2026. Its official link supports online learning exploration pending feed agreements.
