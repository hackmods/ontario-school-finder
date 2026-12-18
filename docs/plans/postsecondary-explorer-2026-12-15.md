# Ontario School Finder | Postsecondary implementation plan

**Approved roadmap • 15 December 2026 • Implementation scope is Tiers 0–2**
Based on the supplied 28-section audit and [repository revision 4118f25](https://github.com/hackmods/ontario-school-finder/tree/4118f25). Counts below describe the local generated data. They are reconciliation examples, never fixed production constants.

## 1. Recommendation

Fund the first three tiers together. Release corrections first, then deliver one complete task. A student can start on the home page, find Practical Nursing at Niagara, distinguish the certificate and diploma approvals, check the college's current intake and fees, and print a sourced shortlist. The same task must work in French. Browsing, identifying an approval and following official links must work without JavaScript.

Keep OntarioSchoolFinder.ca, the current Python pipeline, Jinja static pages, small browser modules and existing school journeys. Build common data relationships at generation time. A public database server, accounts, a new frontend framework and a second website have no role in the first release.

### Roadmap at a glance

| Tier | Deliverable | Needs | Planning range |
|---|---|---|---|
| 0 | Correct figures, links and campus presentation. Establish evidence and regression baselines | Existing data | 3–5 days |
| 1 | Postsecondary entry point, navigable profiles, permanent identities and versioned data | Baseline from 0 | 5–8 days |
| 2 | College approval pages, field and credential browsing, search, local saving and print | 1 | 10–15 days |
| 3 | Student planning tools, university discovery, application dates, services, optional comparison | 1–2, source reviews | 10–18 days |
| 4 | Careers, trades and education pathways, separate sector pilots | 1–2, validated sources, sector decisions | 15–25 days for pilots |
| 5 | Provincial dashboard and institutional research tools | 0–2, comparable observations | 12–20 days for first dashboard |
| 6 | Verified offerings, admissions, transfers and deeper partner integrations | 1, written terms, samples and refresh commitments | Estimate per feed after sample |

**Estimate assumptions.** One experienced engineer, existing development setup, occasional independent data and French reviewers, five working days per week. Ranges are person-days including automated tests, documentation and review fixes. Tiers 0–2 total 18–28 days, roughly four to six working weeks. Re-estimate after the identity audit and a timed sample build. External wait time, province-wide hand verification, partner negotiations and later expansions are excluded. These estimates are proposals, not commitments.

**Dependencies.** Start the permission register with Tier 0. Navigation and data identity can proceed in parallel after the baseline. After Tier 2, student tools, career pilots and analytics can ship independently. Earlier authorized feeds can enter a private validation run as soon as Tier 1 exists. Do not delay the first public release for any feed, comparison decision or remaining map pin.

## 2. What the audit gets right and what changes the plan

| Audit issue | Finding and implementation consequence |
|---|---|
| Visibility | The home page has a chip and the footer has a directory link. Promote the journey into primary navigation and the main home actions. Preserve existing directory URLs. |
| Inventory | The November 2026 file contains 4,559 rows across 24 colleges. The public finder includes 4,544 credit approvals and excludes 15 non-credit rows. There are also 23 public university profiles. Count approvals separately from current deliveries and distinct titles. |
| Program identity | The 4,559 institution + APS pairs are unique in this snapshot. APS alone has only 666 distinct values. Seven credit approvals lack a Ministry code. Keep leading zeros. Validate identity across future snapshots before reusing IDs. |
| Program discovery | The browser finder already filters colleges and credentials and searches fields. Without JavaScript it sends readers to college lists. Its compact rows omit the approval identity. Add real links, static browse pages and code lookup. Retain existing search links. |
| Language and fees | Ottawa language is empty. [uOttawa explicitly names both languages of instruction](https://www.uottawa.ca/faculty-education/academic-resources/language-requirements). Niagara currently has only an international fee link. Add its [tuition page](https://www.niagaracollege.ca/enrolmentservices/fees/) and [calculator](https://www.niagaracollege.ca/enrolmentservices/fees/calculator/) after the project's second-reader check. Institution language does not establish delivery language for every program. |
| Enrolment | The profile infers full-time coverage from a numerical match within 1% and calls campus figures full-time. The [college](https://data.ontario.ca/dataset/college-enrolment) and [university](https://data.ontario.ca/dataset/university-enrolment) catalogues describe fall headcounts. [Statistics Canada explains that PSIS counts program enrolments](https://www23.statcan.gc.ca/imdb-bmdi/pub/5017-eng.htm). Retire the inference. Check file notes for any narrower scope and show the source definition beside each figure. |
| Campus history | There are 200 records, 194 marked open, 179 open records of map-eligible kinds, 135 pins. Of the 44 gaps, 35 have no address and nine have an address without a pin. The existing generator already filters non-open sites on key discovery surfaces. Validate stale status evidence and separate history on profiles. |
| Cost and program wording | The college overview already mentions approvals, but the “Not published openly” section still implies a program list is absent. Clarify that intakes, delivery and admission rules remain unverified. Put official fees first. Move degree averages into labelled context. |
| Comparison | [The current project explicitly excludes postsecondary Compare](https://github.com/hackmods/ontario-school-finder/blob/4118f25/docs/post-secondary.md). The owner approved a separate neutral view in Tier 3. Keep the shortlist useful on its own. |
| Data readiness | [Ontario’s standards resource](https://data.ontario.ca/dataset/college-program-standards/resource/062322a1-1672-4baa-9d65-c988ff390db9) lists King's Printer for Ontario and three fields including Ministry code. Reclassify it for terms review. Do not assume an open licence or full learning outcomes. |

The audit's scores are opinions. Record task completion, failure cases, accessibility and build timings before setting improvement claims. This review inspected the repository, generated data and selected publisher pages. It did not re-audit every live page, resource or institution.

## 3. Delivery backlog and release gates

### Tier 0 • Correct the information people act on

**0A — Definitions.** Inventory every place that renders counts, including profiles, tables, charts, CSV, methodology, nearby widgets and French strings. Record source, reporting period, population, unit, scope, denominator, rounding, suppression and whether a value was calculated. Remove the 1% rule from public copy. Keep proximity tests only as drift diagnostics. Only display FTE, annual, funded or unfunded counts when expressly published.

**0B — Public facts.** Verify Ottawa and Niagara with independent readers. Give each resource its own purpose, URL and review dates. Check the remaining 46 institutions for each missing resource type. Surface available links independently. For colleges, start with institutional costs and aid, keep Ontario degree averages collapsed and never substitute them for a tuition quote. Correct stale explanations across the directory, profiles, guide, methodology and downloads.

**0C — Campus rules.** Share a tested predicate for open public discovery. Preserve narrower rules for “nearest school campus” where partners and affiliates are excluded. Review partner sites marked open against dated evidence. Separate ended, paused and closing locations in history. Retain historical enrolments and counted-with references. Keep unplaced campuses in text. Start verification with Conestoga Doon and St. Clair South, then other open locations. Never relax exact address checks to hit a target.

**Exit.** Niagara 2024–25 shows a Ministry count of 15,298 and PSIS total of 15,537 with definitions. Seneca shows 27,323 and 31,911. Preserve the published total even where rounded components differ. A closed-campus fixture disappears from map, city, postal area, search and distance results but remains in history. Every address gap has a reason. No corrected fact ships without source and reviewer evidence.

### Tier 1 • Navigation and the common data model

**1A — Home and hub.** Add a prominent Postsecondary link on desktop and mobile beside the school journey. Introduce `/postsecondary/` with direct actions for programs, institutions, fields and After high school, plus a data link. Keep `/colleges-universities/`, its programs search, institution URLs and guide links. Start with two main home choices. Add Careers when a real pathway is available. Avoid dead navigation.

**1B — Student-first profiles.** Lead with overview, programs, campuses, admissions, fees and aid, student support, outcomes, institutional data and sources. Use stable linked headings with optional progressive disclosure. Preserve old hashes, browser history, printing and readable no-script HTML. Show the reporting period, publisher date when known, and date checked separately. Hide empty actions. Put the analytics lower while keeping direct links for researchers.

**1C — Identity and evidence.** Define the following as related records validated in Python and emitted as static projections. Extend the existing source registry, records and reporting machinery. Only create records when there is evidence.

| Record | Key and rules |
|---|---|
| Institution and campus | Preserve institution slug and source aliases. Assign durable campus IDs with an alias history. Keep status, dates, source, kind, location and counted-with references separate. Migrate index-based references with a parity test. |
| Academic program and approval | Assign an immutable internal ID. Match on institution + source + APS as a candidate. Track snapshot, title, credential, CIP version/code, nullable Ministry code and approval evidence. Allow multiple approvals and avoid grouping on title. |
| Offering and intake | Separate institution evidence for program, campus or online scope, delivery, language, applicant group, term, status and validity dates. Attach admission rules, fees and placement details only at their supported scope. Unknown, unavailable, suspended and closed are distinct. |
| Field, credential, standard, career | Preserve original credential and normalized key. Version CIP and NOC. Allow many-to-many standard and occupation links with relationship type, evidence and review dates. Keep regulated approval separate. |
| Metric and source version | Key observations by entity, metric, source version, period, geography, cohort, unit and population. Store value or missing reason, lower-bound flag and calculation. Register publisher, retrieval date, licence, permitted uses, refresh interval, checksum and import outcome. |

**Exit.** Reordering rows and changing names preserve IDs and links. Reused source codes, contradictory changes and ambiguous joins stop affected publication pending review. A program absent from one snapshot is “last listed”, never automatically closed. Unchanged inputs generate identical IDs. No program offering is created from approval or campus proximity.

### Tier 2 • Program Explorer and the first major release

**2A — Static routes.** Use `/colleges-universities/programs/{approval-id}/`, `/postsecondary/fields/{cip-version}/{family}/` and `/postsecondary/credentials/{key}/` plus French equivalents. Build browse indexes and linked results by college, field and credential, with static pagination where needed. Avoid pages for every filter combination. Each detail shows the source title, college, credential, codes, field, list date, official next step, related approvals and evidence. Put “Approved • current intake unverified” next to the primary action. Send users to official resources without fabricating program URLs.

**2B — Find and return.** Extend the compact search index with stable IDs and code dictionaries. Retain existing queries, back navigation, language switching and nearest-college behaviour. Add exact APS, Ministry and CIP lookup, then title, college, field and credential filters. Explain that distance is to a college campus. Never imply a program runs there. Results must link to a single approval. Do not offer intake, admissions, co-op, cost, language or delivery filters until the relevant population has measured coverage and unknowns are visible.

**2C — Save and print.** Give institutions and approvals a separate versioned browser store. Reuse the school shortlist interaction while leaving its data, limits and Compare actions untouched. Provide remove, clear, print, reviewed source links and a graceful storage-disabled state. A retired item shows its last known record. Never put a person's coordinates, financial inputs or notes into a share URL.

**2D — Publish safely.** Pilot Niagara, a French-language college, a missing-code row and a multi-campus institution. Generate all credit approvals only after verifying IDs, redirects for renamed routes, canonical URLs, language alternates, page titles and sitemap partitions. A current full build would add 9,088 detail pages to 16,016 existing pages, before browse pages. Time generation, check disk and deployment size, and lazily load search assets only on relevant pages.

**Exit.** All 4,544 current credit rows have one detail page per language, seven missing-code records remain discoverable, 15 non-credit rows stay outside discovery, and 36 CIP families and six credentials reconcile. Use computed counts on refresh. Niagara Practical Nursing APS `01123` (certificate) and `01197` (diploma) have distinct URLs and saved entries despite sharing CIP `51.3901`. No current-delivery or professional-qualification claim appears. A no-script visitor can reach both pages from the home page.

### Tier 3 • Planning tools and university discovery

| Work package | Scope | Release test |
|---|---|---|
| 3A University discovery | Start with existing historic university field data, official calendar and admissions links. Add non-degree classifications and dated approval records where permitted. Distinguish “studied here in year”, “approved on date” and “institution confirms intake”. | Each badge cites its own evidence. A historical field never becomes an application result. Coverage is visible for every university. |
| 3B Guidance and application dates | Add cycle, applicant group, institution, date type, timezone, source and review date. Offer print and calendar download. Link SHSM, OYAP, dual credit, PLAR and transfer resources from school and guide pages. | Prior dates retire at rollover. Equal consideration is distinguished from a final deadline. Reports show sources, open questions and dates for each saved item. |
| 3C Costs and aid | Browser-only home versus away scenarios. Compute tuition + mandatory fees + monthly expenses × months + one-time expenses. Show grants separately and loans as financing. Include housing, supplies, transport, food, support and links to OSAP and grants. | Blank amounts mark a partial estimate. Explicit zero is valid. Changing months recalculates only monthly costs. No sensitive values leave the tab or persist by default. |
| 3D Supports and international students | Verify accessibility, accommodations, housing, assistive technology, counselling, Indigenous and French services, transition and CICE links. Show international fees and admissions, historical enrolment and official IRCC links. | Unchecked services have unknown coverage. No accessibility scores or eligibility decisions. No permit outcome is inferred from a CIP or institution. |
| 3E Conditional comparison | Under the approved policy, build a separate user-selected view for up to three institutions or three approvals. Use selection order, compatible rows, print and shareable public IDs. First allow descriptive facts, then aligned outcomes within sector. | Incompatible metrics are omitted or explained. No metric sorting, colour winners, scores or K–12 mixing. Keep school Compare independent. |

### Tier 4 • Careers, trades and additional sectors

**4A — Careers pilot.** Start with nursing and one trade such as electrician. Let a student start at an occupation, follow evidenced links to fields and credentials, see institutions, and leave for the relevant professional or training authority. Distinguish observed education–occupation associations, a regulator’s recognition, and general exploration suggestions. Each relationship has a source, direction, period, geography and review status. Editorial suggestions cannot prove qualification.

**4B — Labour data.** Show wage range, unit, geography, reference period and NOC edition. Separate national projections, Ontario outlooks and historical graduate earnings. Use explicit crosswalks for changed NOC editions. Withhold ambiguous mappings and display the available national context when no regional observation exists. Never attach a wage to a specific approval as an expected outcome.

**4C — Apprenticeships.** Build trade pages from validated classifications and history. Add registrations, completions, Red Seal context, official entry and OYAP resources. Keep the provider locator gated on actual licensed trade-by-campus evidence. Test that a trade can exist with no named provider.

**4D — Additional sectors.** With J7 approved for these two sectors, pilot Indigenous Institutes with distinct classification, names and institute-reviewed links. Treat the in-demand program list as a subset. Allow community input and corrections before broader descriptions. Keep career colleges in a separate directory with verified current registration and correctly matched historic KPI cohorts. Add adult learning and microcredentials through a distinct credential category, official links first. Never change the public-college denominator.

**Exit.** Every pilot path has supporting evidence in both directions or an explicit boundary. An ambiguous mapping, expired registration or unavailable provider cannot produce an active recommendation. A reviewer can reproduce the wage geography and projection horizon. Expansion requires a documented refresh owner and coverage report for each sector.

### Tier 5 • Ontario dashboard and institutional research

1. **Provincial overview.** Start with Ontario and sector trends, then one institution beside its matching provincial series. Use existing Ministry histories, domestic and international splits, partner-campus data, PSIS credentials, graduate surveys, college KPIs, OSAP and earnings. Show filters only when supported by the selected measure.
2. **Program landscape.** Show approval mix by credential, field and institution, institutions by region, and separately sourced historical student counts. Use cybersecurity as a pilot query. State whether geography describes the institution, campus or verified delivery. Add additions, changes and last-seen records once two comparable snapshots exist.
3. **Research downloads.** Publish dictionary, source version, filters, period, units, numerator, denominator, missing reasons and licence-aware CSV exports. Separate public display rights from download rights. Provide accessible tables behind charts. Benchmarking between selected institutions follows the comparison decision.
4. **Later finance and demand.** Begin with sector context. Verify fiscal year, consolidation, accounting basis and matched enrolment denominators before institutional series. Distinguish applications, applicants, confirmations and enrolments. Avoid risk scores, invented tuition dependency or inferred FTE.

**Exit.** Reconcile each chart against a source fixture and a CSV sample. Never sum minimums into exact totals, average institution percentages into a provincial rate, reveal suppressed cells by differencing, or merge incompatible survey cohorts. Replaying an unchanged snapshot produces no false changes.

### Tier 6 • Verified delivery and partner integrations

Use separate agreements for each provider. Prioritize a single college's structured sample, then a university, then transfer and lifelong learning partners. Request stable IDs, sample rows, program and campus references, language, eligible audience, intake windows, current status, valid-through date, admission and tuition context, update cadence, contact, removal process and explicit display, archive and export permissions.

Run each feed in isolation before public use. Validate the full snapshot, compare to prior data, reconcile every ambiguous match, and obtain provider review of a sample. Pilot one approval with two campuses or terms, different domestic and international status, a correction and an expired record. Never propagate one intake’s status to all offerings. A feed that goes stale loses its current badge and availability filter eligibility. Keep its official link and older evidence where permitted. Rehearse revocation and removal before rollout.

Transfer records require direction, originating and receiving programs, conditions, applicable dates and the receiving institution's official decision link. A pathway cannot promise credit or admission. Keep links to external catalogues wherever permission, currency or coverage is insufficient.

## 4. Source acquisition register

Numbers refer to the supplied audit's §22. This table assigns every candidate a next action. A candidate enters production only after checking the actual resource, terms, schema, permitted outputs and maintenance cost. This is an engineering triage, not a legal determination.

| Audit IDs | Source and decision | Earliest use |
|---|---|---|
| 1 | [College standards](https://data.ontario.ca/dataset/college-program-standards). Link now. Review terms before reuse. Test Ministry code as text and report zero, one and multiple matches. Check credential conflicts and French equivalence. | 2 |
| 2, 3, 14 | [University non-degree inventory](https://data.ontario.ca/en/dataset/ontario-publicly-assisted-university-non-degree-program-classifications), [PSIS detailed enrolment](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710027701), [Quality Council](https://oucqa.ca/program-approvals-menu/program-approvals/). Validate identifiers and usable dimensions. The Council covers new degree approvals from September 2011. Link pending reuse review. | 3A |
| 4, 5, 6 | [ESDC wages](https://open.canada.ca/data/dataset/adad580f-76b0-4502-bd05-20c125de9116), [COPS](https://open.canada.ca/data/en/dataset/e80851b8-de68-43bd-a85c-c72e1b3a3890), [education and occupations analysis](https://www150.statcan.gc.ca/n1/daily-quotidien/251016/dq251016b-eng.htm). Find the underlying data table for the article. Validate NOC versions and regional levels separately. | 4A–B |
| 7 | [Apprenticeships](https://data.ontario.ca/en/dataset/apprenticeships). Validate year, trade and cohort dimensions. The [provider catalogue](https://data.ontario.ca/dataset/list-of-approved-apprenticeship-training-delivery-agencies-tda) currently says data under review. | 4C |
| 8, 17 | [Indigenous Institute program subset](https://data.ontario.ca/dataset/indigenous-institute-programs-for-in-demand-careers), official directory and institute sites. Verify recognized names separately from program coverage. | 4D |
| 9, 18 | [Career college outcomes](https://data.ontario.ca/en/dataset/private-career-colleges-pcc-key-performance-indicators) and registry. Resolve registration identity, campus and date before linking cohorts. | 4D |
| 10, 15, 23, 28 | OSAP debt, CMHC, Learn and Stay, institution fees. Use official links and user inputs first. Review rent permissions and geography. Historical debt stays out of forecasts. | 0B, 3C |
| 11, 26, 27 | Statistics Canada college finance, FAO and audited statements. Find underlying tables and normalization rules before import. | 5 |
| 12, 13, 16 | CUDO, COU multi-year and OUAC statistics. Link first, confirm reuse, granular definitions and download rights. Review OUAC deadlines separately from application statistics. | 3B, 5–6 |
| 19, 20 | Nursing regulator and Accreditation Canada. Review current official program-specific evidence, campus and applicable dates. | 4A |
| 21, 22 | IRCC institution and field resources. Keep official links and avoid automated immigration conclusions. | 3D |
| 24, 25, 34 | Transition Resource Guide, SCWI and regional teams. Verify official support links first. Accept dated regional offerings only with authority. | 3B–D, 6 |
| 29, 30, 35 | Academic calendars, OCAS and institution feeds. Link first. Require permission and a refresh contract before structured delivery, admissions or demand import. | 3A, 6 |
| 31, 32, 33 | ONTransfer, Micro-credential Portal, eCampusOntario Courses. Deep-link where supported. Negotiate transfer and continuing education feeds separately. | 3B, 4D, 6 |

**Additional dependencies.** Record CIP and NOC editions, Ontario labour-market references, qualifications, Skilled Trades Ontario, official application calendars, OUInfo, OSAP, and institutional service links in the same registry. No scraping of blocked services or outreach without authorization.

## 5. Implementation sequence for the first release

| Review unit | Primary implementation area | Demonstration required |
|---|---|---|
| 1. Definitions | `pipeline/postsecondary.py`, `pipeline/ps_statcan.py`, `site/templates/postsecondary.html`, methodology, translations and tests | Niagara and Seneca with distinct labels, lower bounds and publisher totals |
| 2. Links and campuses | `site/post-secondary/institutions.json`, validators, campus projections and fee UI | Ottawa, Niagara, a retired partner and a missing pin |
| 3. Hub and navigation | `site/generate.py`, home, base, directory, profile templates and responsive styles | K–12 still easy to reach, old links resolve, all new actions work in French |
| 4. Identities and snapshots | `pipeline/college_programs.py`, `pipeline/sources.py`, version manifest, alias ledger and change report | Reorder, rename, conflicting reuse, missing Ministry code and disappearance fixtures |
| 5. Pages and browse indexes | Generator, new templates, `scripts/check_counts.py`, sitemap and redirect generation | No-script traversal, two Niagara records, language alternates, full count and size report |
| 6. Search and shortlist | `site/static/js/programs.js`, program index, new postsecondary store and print view | Exact-code lookup, saved-item isolation, failed storage, stale ID and printable source links |
| 7. Release evidence | Coverage report, methodology, `docs/post-secondary.md`, `docs/DECISIONS.md`, `docs/HANDOFF.md`, `site/whats-new.json` | Full clean run, accessibility checklist, before/after data and rollback rehearsal |

Each unit owns its translations, tests and corresponding documentation. Units 3 and 4 can proceed independently. Unit 5 needs both. Add search links only once their targets exist. Keep the final evidence pass small. Review as a series of focused commits in one draft PR so generator, data and translations ship together.

**Checkout note.** During this review main matched origin at 4118f25 and GitHub showed no open PR. Earlier postsecondary worktree tips were already in main. The ui-pass worktree had uncommitted changes to postsecondary screenshots. Coordinate that evidence before regenerating or replacing shared captures. Leave other worktrees intact.
## 6. Verification and operation

**Gates for every release.** Exercise duplicate keys, source-code reuse, missing Ministry codes, schema drift, suppression, unknowns, changes in rounding, status expiry, conflicting mappings and stale identifiers. Reconcile the visible counts, export and chart sample back to source. Verify zero broken internal links, missing translations, orphaned current detail pages or unplanned K–12 data changes.

Test English and French at 375, 768, 1280, 1920 and 2560 px. Target WCAG 2.2 AA. Include keyboard and screen-reader review, focus order, status announcements, zoom, contrast, table and map alternatives, blocked storage, JavaScript disabled, printing, language switching and long labels. Compare build time, deployment size and compressed search assets to baseline. Reject a new program download on unrelated school pages.

Test with a student, family member, guidance counsellor and researcher. Ask each to complete a real task. Mistaking an approval for an available seat or an average for a personal quote blocks release of that wording. Record results manually without site analytics.

From the repository root in Git Bash, after coordinating screenshot changes, run the following checks during implementation.

```bash
.venv/Scripts/python -m pytest -q pipeline/tests/test_college_programs.py pipeline/tests/test_postsecondary.py pipeline/tests/test_ps_more.py
SKIP_PIPELINE=1 ./check.sh
./check.sh
```

Extend Playwright alongside post-secondary.spec.js and ps-costs.spec.js. The clean gate includes the pipeline, tests, page counts, translations, browser tests, screenshots and methodology. This plan does not claim implementation tests passed.

**Operations.** Have the data maintainer review the college inventory monthly, annual data on publisher schedules, dates before and during each cycle and feeds by contract. A second reader checks manual facts. The release owner reviews coverage, corrections and changes. Publish verified, missing, stale and suppressed counts with defined denominators. Fail candidate builds on unexpected schema changes. Retain the last verified static artifact and manifest. Use a scheduled expiry build independent of the importer and prepare a link-only fallback for time-sensitive claims. Revert the matched artifact on regression, preserve old URLs and verify the build ID and both language journeys after authorized publication.

## 7. Decisions and audit coverage

On 15 December 2026 the owner approved all three recommendations.

1. Tier 3E may compare institutions or approvals selected by the visitor. No rankings, grades, default winners or mixed school comparisons. This supersedes the prior blanket exclusion for that future view.
2. Tier 4D may add Indigenous Institutes and career colleges as separate directories with separate reporting rules. J7 is resolved for these sectors only.
3. Pursue authorized data feeds in Tier 6. Link to official information until terms, scope and freshness are confirmed. No external messages are part of this implementation.

Track permissions separately for storage, display and redistribution. Keep unknowns explicit. Exclude accounts, tracking, rankings, automatic eligibility decisions and application processing.

**Audit priorities** 1 → 1A. 2 → 2A. 3 → 1C and 6. 4 → 3E. 5 → source 1. 6 → 2A–B. 7 → 4B. 8 → 5. 9 → 3A. 10 → 4D. 11 → 5. 12 → 4C. 13 → 3C. 14 → 2C and 3B. 15 → 6.

## 8. Implementation and release evidence

[PR #80](https://github.com/hackmods/ontario-school-finder/pull/80) shipped Tiers 0–2. This table records that initial snapshot. See the [December 18 handoff](postsecondary-handoff-2026-12-18.md) for the latest release and follow-ups. The [English hub](../../evidence/ps-hub-1280.png) and [French diploma page](../../evidence/ps-approval-fr-390.png) show the two main entry points. Publication and external outreach remain separate.

| Check | Result on this candidate |
|---|---|
| Ministry and PSIS | For 2024–25, Niagara has 15,298 Ministry students and 15,537 PSIS enrolments. Seneca has 27,323 and 31,911. The two sources have different units. The internal evidence file records 2,147 observations. |
| Institutional links | 64 fee resources across 45 institutions, including the Niagara tuition page and calculator. Direct second-reader verification remains open at Humber and Canadore. Ottawa's sources confirm both teaching languages at institution level. |
| Campus history | Six partner sites moved out of current results. Previously 135 pins for 179 eligible locations, now 129 for 173. The 35 missing addresses and nine unplaced addresses remain explicit. Doon and St. Clair South stay unpinned under the current verification rules. |
| Approval identity | Revision 1 contains 4,559 approval identities and 200 campus identities. The inventory checker reconciled each credit record to one English and one French page, including seven without Ministry codes. The two Niagara Nursing records use `approval-003525` and `approval-003574`. |
| Discovery | 36 field families and six credential groups. 130 indexed hub and browse pages per language plus a non-indexed shortlist. Checks covered unique page titles, canonical URLs, language alternates, internal links, pagination, college profile links, search indexes and sitemap partitions. |
| Browser state | Keyboard saving, multiple selections, language changes, browser history, removal, clearing, unavailable storage, blocked downloads and stale entries passed. With scripts off, both Nursing records were reachable in both languages. Chromium rendered both print versions with the three selections and six links. |
| Regression | 658 Python tests in the final unit run. The rebuilt-data `SKIP_PIPELINE=1 ./check.sh` run passed in 1,005 seconds, including 340 browser passes with the two optional external-link tests skipped, 11 required screenshots and the source audit. All 2,764 strings had French entries and all 12,682 French pages passed number formatting. The final internal credential and grouping projection was checked separately against a byte-identical public CSV and matching public fields. |
| Build | 25,366 pages, up from the audit baseline of 16,016. Generation took 491 seconds. 38,077 files totalled 2,669,717,062 bytes. The local pre-polish tar.xz was 136.2 MiB with deployment compression and passed its XZ integrity test. This measurement precedes the final shared search-field styling adjustment. |
| Search payload | With the same current data, projecting the old row format gave 52,269 bytes compressed. The added identifiers and codes bring the index to 93,176 bytes. The separate 133,477-byte compressed shortlist index loads only on the saved list. School visits loaded neither. |

**Refresh exception.** A separate clean-cache run confirmed the Ministry list and campus counts. Statistics Canada returned HTTP 429 at 37-10-0003. The successful 231-second pipeline rebuild retained six previously downloaded, SHA-256-checked Statistics Canada files with their existing retrieval dates. No fully fresh run is claimed.

**Release review.** A simulated removal retained the same two language URLs, last-listed text, saved identity and noindex while excluding the approval from the active sitemap. Restoring an unchanged approval recovers its ID in the ledger tests. Before release, repeat the manual tasks in §6 with students, family, guidance and research users. Native screen-reader use, physical printing, French editorial sign-off and live-host rollback still require human or deployment verification. No later-tier feed, availability claim or comparison was enabled.

## Tier 3A implementation · December 16, 2026

`/postsecondary/universities/` and its French counterpart cover 23 public universities, 36 fields and 471 university and field pairs with positive reported enrolment in 2024–25. Each university has an official academic link, an admissions link and its coverage status. The two independent readers confirmed the new links. The separate `non-degree/` list has 29 dated classification records across six institutions. All 29 six-digit codes and both field labels matched CIP Canada 2021. Unpublished counts, zeroes and unknown fields are excluded from discovery. A missing entry cannot establish absence.

The source for degree decisions remains the Quality Council’s own search pending reuse permission. No current intake is asserted. Tier 3B follows below.

## Tier 3B implementation · December 16, 2026

The bilingual calendar at `/postsecondary/dates/` and its French equivalent cover the 2027–28 cycle. The ledger includes 20 reviewed dates with 17 still upcoming on December 16. The Ontario application services cover fall 2027. Niagara College also supplies competitive-program dates for January and May 2028. Waterloo supplies first-year application, document and confirmation dates. The remaining institutions link to their own admissions pages or official websites. There is no province-wide Group B deadline or complete program-by-program intake inventory.

The shortlist supports saved college and university fields, programs and institutions. Reports include source links, review dates, questions and conditional reminders. The user can print a subset or download deduplicated calendar entries. Both the build and cached pages retire dates after the Toronto calendar day. Official links work without scripts.

Secondary and combined school pages and After high school link to SHSM, OYAP, dual credit, mature-student PLAR and ONTransfer.

## Tier 3C implementation · December 17, 2026

The English and French `/postsecondary/costs/` worksheets compare one study period at home and away. One shared month count affects living expenses only. The cost after grants excludes borrowing. Savings, support and loans reduce the balance left to cover. Blanks flag partial results and invalid entries suppress the affected estimate. The planner uses no stored amounts or institutional averages. Profile links select the fee resource for that institution.

## Tier 3D implementation · December 17, 2026

The bilingual `/postsecondary/supports/` and `/postsecondary/international/` directories filter by name, institution type and verified topic. Profiles expose the same resources at `#student-support` and `#international`. The coverage table counts checked links by topic. Unknown coverage retains the institution website, with follow-up destinations in [HANDOFF](../HANDOFF.md).

The international directory uses the Ministry’s historical counts, including suppression and lower bounds. It links to the official designated institution, study permit and post-graduation work permit field pages in each language. No permit prediction, DLI matching or applicant assessment is performed.

## Tier 3E implementation · December 17, 2026

`/postsecondary/compare/` and its French counterpart accept up to three institutions or three active approvals. Entries keep the visitor’s order. The link stores only the public IDs in the active selection. The shortlist filter reads this browser’s saved choices. The school comparison and school shortlist stay separate.

Institution comparisons show location, available language information and links for admissions, fees and student services. Within a sector, comparable college indicators or university survey results appear with the matched Ontario reference and period. Mixed sectors show descriptive rows only. Approval comparisons retain the college, credential, field, APS and classification codes with the dated Ministry source and a reminder to verify delivery.

## Tiers 4–6 implementation · December 18, 2026

[PR #94](https://github.com/hackmods/ontario-school-finder/pull/94) shipped at `48e35bb` and added 61 indexed routes per language. The [production handoff](postsecondary-handoff-2026-12-18.md) records the final checks and maintenance queue. The public-college inventory stays separate from other sectors.

- **4A–4C.** Nursing and electrical pathways link to six matching approvals, the relevant authorities, observed field-to-job associations, [wages, outlooks and apprenticeship history](../ps-labour.md). The trade provider locator needs licensed campus-level evidence.
- **4D.** The [sector pilot](../ps-pathways.md) covers the nine Indigenous Institutes, Ontario’s selected program subset, an archival campus search for career colleges, and links to adult learning and microcredentials. Current registration and campus outcomes await a dated, matched registry. Institute feedback remains open.
- **5.** [Research](../postsecondary-research.md) adds provincial tables, 47 institution pages, the program landscape, a cybersecurity example, graduate earnings and a dictionary. It exports only permitted rows. Approval changes require a second comparable snapshot. Finance and application demand remain official source links while definitions and reuse terms are reviewed.
- **6.** The [partner feed process](../partner-feeds.md) validates separate agreements, snapshots, reviewer evidence, corrections, freshness and revocation. The public guide works without any approved feed. All four pilot classes used synthetic data and published zero records.

**Next operational steps.** Secure written terms and a sample from one college, rehearse acceptance and withdrawal in isolation, then establish the daily refresh and removal process before enabling public data. In parallel, confirm the career-college registration source, seek institute review, and recheck blocked catalogue links. No provider contact or sign-off has occurred.
