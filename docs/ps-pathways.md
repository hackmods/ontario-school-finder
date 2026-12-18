# Careers and additional sectors

The postsecondary data maintainer owns the source refresh. A second reader verifies hand-read facts independently before publication. The editorial maintainer reviews corrections, requests from institutes, terminology and official links before each release.

## Coverage on December 18, 2026

| Route under /postsecondary/ | Coverage | Next review |
| --- | --- | --- |
| careers/practical-nursing/ | Three examples from Algonquin, Durham and Niagara. The [CNO directory](https://cno.org/become-a-nurse/approved-nursing-programs/practical-nursing-pn-programs?l=en-ca) lists diplomas by college. | Recheck the listing with each approval refresh and within 180 days. Confirm a specific intake with the institution. |
| careers/electrician/ | Three electrical techniques certificates at the same colleges. They illustrate a field. [Skilled Trades Ontario](https://www.skilledtradesontario.ca/trade-information/electrician-construction-and-maintenance/) defines the 309A route. | Recheck the trade and French directory within 180 days. Require licensed trade and campus evidence before adding providers. |
| labour/ and trades/ | Two NOC 2021 occupations, 11 Ontario economic regions and six years of apprenticeship records. | Follow [the labour refresh guide](ps-labour.md) each December and on publication of a new edition. |
| other-pathways/indigenous-institutes/ | Nine [IAESC directory](https://iaesc.ca/community/indigenous-institutes/) names, seven verified direct links and 37 entries in the March 2026 program subset. | Check Ontario's file quarterly. Review direct links within 180 days. Kenjgewin Teg and Seven Generations use the directory pending direct verification. |
| other-pathways/career-colleges/ | Searchable 2023 archive of 485 campus IDs under 354 legal college IDs. Six provincial figures from the workbook's survey population row. | Check annually for the next KPI workbook. Verify each current registration separately through [PARIS](https://www.pcc.tcu.gov.on.ca/PARISSearchWeb/search.xhtml). |
| other-pathways/ | Adult learning guidance and the [Ontario Micro-credentials Portal](https://microlearnontario.ca/). | Review official destinations at least every 180 days. Keep credentials and admissions terms separate. |

The institute directory includes a correction link. The names and links were checked against public sources. No institute has signed off on a description. Seek input before expanding editorial coverage.

The current registration download was unavailable during review. Retain the historical labels and withhold campus outcomes until an authorized, dated registration file can be reconciled by legal institution, campus, program, operating period and survey cohort. Renaming, moves, expiry, duplicate IDs and unmatched campuses require review. Neither sector contributes to the public-college denominator.

## Evidence and rebuild

1. Two readers separately record the ID, kind, exact URL, read date, verdict and supporting evidence. Each compares the claim against the page. Resolve differences before merging. Keep reading notes outside versioned files. The reviewed URLs and dates are in `site/post-secondary/*-sources.json`.
2. For the [Statistics Canada study](https://www150.statcan.gc.ca/n1/pub/36-28-0001/2024007/article/00001-eng.htm), check tables A.1 and A.2. Use workers aged 25–34 in Canada during May 2–8, 2021 with a Canadian college or CEGEP credential of at least one year. Read from field to occupation. For 51.3901 → 32101 the shares were 60.0% for men and 61.1% for women. For 46.0302 → 72200 the share was 49.8% for men. The absent row for women stays unpublished. Review the constants and source fixture together when changing this historical study.
3. Run the merge for each evidence set with the actual review date. The commands below use the pilot filenames. Inspect the changes before committing. Only uniquely matched current credit records get forward and reverse links. A changed credential, ambiguous title or stale review removes the example at the next build.
4. Fetch the two downloads at `PROGRAMS` and `REPORT` in [the extractor](../pipeline/sector_history.py). Check their licences and release dates on the Ontario catalogue. Confirm the header and survey population. Record the actual retrieval date, regenerate, compare hashes and reconcile the count and rates to the publisher. A new release requires a review of the pinned source IDs, dates and tests.

```sh
node scripts/two-reader-merge.mjs career-sources pipeline/cache/careers-first.json pipeline/cache/careers-second.json --date 2026-12-18
node scripts/two-reader-merge.mjs observed-sources pipeline/cache/observed-first.json pipeline/cache/observed-second.json --date 2026-12-18
node scripts/two-reader-merge.mjs sector-sources pipeline/cache/sector-first.json pipeline/cache/sector-second.json --date 2026-12-18
python -m pipeline.sector_history pipeline/cache/institutes-pilot.csv pipeline/cache/pcc-2023.xlsx --retrieved 2026-12-18
python -m pytest -q pipeline/tests/test_career_paths.py pipeline/tests/test_sector_history.py
```

Run the normal site check after refreshing. Inspect the career pages, linked approvals, campus lookup and French translations. The reviewed career examples expire on rebuild, so schedule the refresh before June 16, 2027 for the pilot records.
