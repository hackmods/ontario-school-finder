# Postsecondary research (Tier 5)

Research pages use the validated postsecondary snapshots already published on the site. The English and French versions contain the same observations. Static tables and downloads work independently of JavaScript. The on-page filters show and hide complete measures, and never calculate a new population in the browser.

## Routes

- `/postsecondary/research/` presents Ontario and sector enrolment histories, published provincial references for graduate employment, graduate satisfaction, OSAP and Statistics Canada enrolments and graduates, plus Ontario income by qualification.
- `/postsecondary/research/institutions/<institution-id>/` presents institution histories alongside matching sector references where available. Historical campus splits are available for colleges where the Ministry reports all the components.
- `/postsecondary/research/landscape/` counts active credit-bearing college approvals by credential, CIP 2021 family and institution. Institutions are also counted by their listed main-campus city and postal-prefix region. The postal grouping is the same as the site's Areas directory. Geography describes main campus location and does not establish where a program runs.
- `/postsecondary/research/cybersecurity/` lists the current CIP 2021 11.1003 approvals with stable approval IDs and routes back to details. There is no granular university enrolment match for this field.
- `/postsecondary/research/earnings/` provides historical Ontario median employment income by source educational qualification, CIP 2021 field family, and two or ten years after graduation.
- `/postsecondary/research/dictionary/` explains the CSV fields and status codes. It links to publisher finance and applications pages for external follow-up.

## Data definitions and safeguards

The Ministry college headcount series covers full-time students in the fall. The university headcount, PSIS program enrolments, PSIS graduate records and OUGS use separate populations. Summaries are shown side by side with the published sector reference in the same source and observation. We never average institution rates to estimate a province-wide rate. Source rows and retrieval dates are shown by each measure.

The Ministry institution count aggregates use exact observations for the full set of institutions in the sector. If an institution has a missing or lower-bound value, that aggregate is unavailable. When a count is incomplete, neither origin aggregate is shown. This avoids constructing an origin total by differencing. Lower bounds in the public institution source retain their original marker. A real zero stays zero.

Partner-campus counts appear only when the source's campus split reconciles. The years on these records are historical. The current operating status of a campus and the campus of delivery for an approval are separate records.

PSIS graduate levels with unavailable counts are blank. Historical earnings are the publisher's median, in constant 2024 dollars, for Ontario graduates reporting employment income, excluding full-time students that year. The sample count is kept distinct from a rate denominator. These earnings describe Ontario graduates, separately from any specific institution's outcomes.

The Ministry approval mix includes the current credit approval population only. The identity change section, when available, counts all records tracked in the ledger, including non-credit records. The reviewed ledger must have two different source periods and the same source identity and CIP edition. The initial revision establishes the baseline, and a replay preserves the existing revision without generating an additional observation. The current snapshot provides no second comparable period yet.

## Download policy and format

Every table with available open-licence rows has a same-origin CSV under `/data/downloads/postsecondary-research/{language}/...`. The URL scope matches the measure and institution. These are generated during the static site build. Each download includes the schema version, measure, sector, geography, institution ID, period, cohort, population, category, unit, value, Ontario reference, missing reason, reported numerator, denominator or sample count when supplied, source ID, publisher URL, release/version, retrieval date, licence and licence link. An empty number represents unavailable data. For a lower bound, the published number is retained with `at_least` in `missing_reason`.

Source rights are checked row by row. The 2021 OSAP record can be downloaded because its source is open. Noncommercial Crown OSAP values for 2022 and 2023 remain visible with publisher credit but are excluded from the downloadable data. Main-campus city and postal region summaries use facts-only sources and remain display-only. We include a licence notice alongside mixed-permission sections. Download URLs use the same-origin data location served by nginx and do not require inline scripts, blob URLs or new CSP allowances.

## Verification and refresh

The institution and program datasets are the source fixtures for `pipeline/tests/test_ps_research.py` and `tests/e2e/ps-research.spec.js`. The tests check lower-bound/missing handling, duplicate IDs, contradictory provincial references, approval replays, licences and the actual CSV route. The browser checks cover both languages at 375, 768, 1280, 1920 and 2560 px, validate the program landscape/field query against the fixture, and exercise the filters and no-JavaScript download.

Refresh with the existing Ministry and StatCan importers and identity ledger. The generator automatically recomputes the projections from the refreshed files. Confirm source definitions and export permission after any source change. The data maintainer must check finance files against their fiscal year, consolidation and accounting basis before using them to build institution measures. Application demand needs separate definitions for submissions, applicants, confirmations and enrolments, and an approved reuse agreement where required.

Context sources checked December 18, 2026. Finance and application figures are link-only pending those validation gates.

- [Statistics Canada college revenue](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710002801)
- [Statistics Canada college expenditure](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710002901)
- [Financial Accountability Office sector spending trends](https://fao-on.org/en/report/governmentspendingtrends/)
- [Ontario Universities' Application Centre application statistics](https://www.ouac.on.ca/statistics/)
