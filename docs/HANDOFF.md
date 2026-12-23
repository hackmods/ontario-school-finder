# Handoff: open items and lessons

Start with [PLAYBOOK.md](PLAYBOOK.md): the standards, the sources already wired, the two-reader workflow for hand-read
facts, the calculations this site makes, the traps that cost time, and the scripts worth knowing.

**Latest postsecondary release** · [December 18 handoff and maintenance queue](plans/postsecondary-handoff-2026-12-18.md). The nine audit 3 pull requests went live on December 19 (see [Audit 3](#audit-3-december-18-2026)). [Audit 4](#audit-4-december-21-2026), [audit 5](#audit-5-december-21-2026) and the intake finder went live on December 22 (#109 to #128).

### Publishing from the main checkout

1. `caprover list` should show `captain-01`; if not, `caprover login -u https://captain.behind7proxies.com -n captain-01`
   (asks for the CapRover password; the CLI sign-in expires after a while).
2. `bash scripts/publish.sh` (rebuilds with `CONTACT_EMAIL` from your environment, checks counts, deploys).
3. Check `https://ontarioschoolfinder.ca/build.json` shows the new build time and `/fr/` loads. `caprover deploy`
   can exit 0 after deploying nothing (an expired sign-in, a refused upload), so always check `build.json`.

The publisher packages the site with xz. The December 18 deployment archive was about 153 MB. An earlier 316 MB gzip archive was rejected with HTTP 413. The repo is **public** with no licence (all rights
reserved). There is no GitHub Actions CI: `./check.sh` on your own machine is the definition of done (last verified December 21, 2026). The browser suite also runs against production:
`BASE_URL=https://ontarioschoolfinder.ca npx playwright test`.

## Audit 5 (December 21, 2026)

The [audit of the school side](plans/audit-5-school-side-2026-12-21.md) has five steps.

**Step 1, corrections.** Open items:
- **The owner can set up** the PC uptime notice: the commands are at the top of `scripts/uptime-notify.ps1`.
- `node scripts/find-school-websites.mjs` lists schools still without a working website link. Rerun it yearly, and after the Ministry updates its list.
- **A person to read:** ten boards refuse automated reading (named in the audit). Their schools keep the Ministry's link.

**Step 3, data refresh.** Enrolment by grade and French enrolment now include 2025-26 (preliminary), child care is from October 2026 and the private school list from December 2026. Next time:
- `node scripts/newer-data.mjs` lists Ontario files newer than the ones used here.
- When the final 2025-26 files come out, change the address, drop `release="preliminary"` in `pipeline/sources.py`, and rebuild.
- When total enrolment for 2025-26 comes out, point `FSL_SHARE_RESOURCE` at that year.
- Statistics Canada answers a full download with "too many requests" (429). Keep the main folder's `pipeline/cache/raw` when starting in a new folder, with its `manifest.json` entries.

**Step 4, phone length.** `tests/e2e/phone-pages.spec.js` holds the long pages to 10,000 px, and a full school page to 11,000. A new long list needs `data-phone-limit`; a new long section needs `data-fold` (`phone-fold.js` explains both). `scripts/sample-build.py` builds a few pages in about a minute to look at a change; never publish its result.

**Step 5, coverage.** `site/board-dates.json` has registration, French Immersion and calendar dates and support offices for 64 boards, read twice on December 21. Open items:
- **Reread it in January,** when more boards post kindergarten dates, and each August for the new school year. PLAYBOOK section 10 has the steps.
- **A person to read:** eleven boards refuse automated reading ([sheet and list](boards-to-read.md)). Their pages say what the site doesn't have and link to the board.
- **Supervision:** Near North was added (two readers, December 21), so 4 of the 8 boards show it. Peel, Dufferin-Peel Catholic, Ottawa-Carleton and Toronto still need a person: the sheet has a line for it.

**Step 2, search.** `tests/e2e/school-search.spec.js` holds the searches the audit saw fail. A word that should mean something (a program, a level, a kind of board) goes in `SAYS` in `school-query.js`; a question with a page of its own goes in `search-topics.js`. Add the search to the test too.

## Audit 4 (December 21, 2026)

The [audit and its decisions](plans/audit-4-postsecondary-2026-12-21.md) cover colleges and universities in seven steps.

**Step 1, corrections.** Open items:
- **A person to read:** Ontario's [February 2026 release](https://news.ontario.ca/en/release/1007034/ontario-investing-64-billion-to-support-postsecondary-sectors-long-term-success-and-sustainability) on tuition and OSAP renders only in a browser. Compare it with "What changed in 2026" (`site/templates/_costs.html`).
- **A person to read:** Confederation's site refuses automated reading (403). The 2027 note on Dryden, Lake of the Woods and Rainy River District rests on Academica's August 27, 2026 summary. Reports disagree about Red Lake, which this site doesn't list.
- **A person to read:** Canadore's Parry Sound page shows a browser challenge. Its status rests on the college's release as reprinted by Education News Canada.
- Five campuses are `announced`. When a source says one has closed, change it to `ended`. Centennial's library already calls the Story Arts Centre "now closed".
- Fleming and St. Lawrence are reported to be merging in 2027. Not checked by two readers, so nothing on the site says so.

**Step 2, search.** `tests/e2e/ps-search.spec.js` holds the searches the audit saw fail. When a visitor reports a word that finds nothing, add it to `SAME` in `ps-query.js` and to that test. A new career page needs an entry in `SEARCH_WORDS` (`site/ps_paths.py`); the build stops without one.

**Step 3, safeguards.** Open items:
- **The owner reads** `/terms/`, `/privacy/` and `/accessibility/`, which went live on December 22.
- GitHub emails the owner when an uptime check fails. Scheduled jobs stop after 60 days without a commit to the repository; GitHub sends a notice and one click restarts them.
- No one has tested the site with a screen reader. When someone does, update `/accessibility/`.

**Step 4, layout.** To fold a new long section on phones, add `data-fold` to it, `data-phone-limit="12"` to a list, or `data-phone-closed` to an open `details`.

**Step 5, undergraduate lists.** 18 universities, 1,513 programs, in `site/post-secondary/degree-programs/`. Open items:
- **The owner sends** the permission emails (drafts 9 to 11 in [outreach.md](outreach.md)).
- **A person to read:** Brock, Laurentian, Nipissing, McMaster and Ottawa. Copy the program names, credentials and links from each university's own list, twice, then merge them ([Playbook, section 8](PLAYBOOK.md#8-undergraduate-program-lists)).
- 235 programs show no credential because the readers didn't agree on one (Carleton 88, Queen's 74, Western 31). A person can settle these from each program's page.
- Reread every list each fall, when universities publish next year's programs.

**Intake finder (December 22).** `/postsecondary/intakes/` searches every college status by start date, and lists all 47 schools with what the site has or why it has nothing. `tests/e2e/intake-finder.spec.js` holds 144 French subjects to what their English words find: when one fails, add it to `SAME` in `ps-query.js`. When a college gets a status file, take it out of `NO_STATUS` in `site/ps_intakes.py`.

**Step 6, college statuses.** Nine colleges, read monthly ([Playbook, section 9](PLAYBOOK.md#9-monthly-program-statuses)). Open items:
- **The owner can ask** Seneca, La Cité and Centennial for permission or a readable list. Drafts 9 to 11 in [outreach.md](outreach.md) cover the wording.
- When Lambton adds a year to its start months, write a reader for its program pages.
- `python -m pipeline.college_status` prints the programs that fit no approval. Many are the college's co-op or fast-track versions of one approval. They show on the college's profile only.

**Step 7, coverage.** Twelve occupations, ten hand-checked career pages, 95 dates at 22 institutions. Open items:
- **A person to read** (the site refuses automated reading or turns AI readers away): Humber, Confederation, Canadore, George Brown, Algoma, Brock, Laurentian and Nipissing for dates, teaching language and support links; Mohawk's international fees page asks for a password.
- **No confirmed date** at 25 institutions. Many print "February 1" with no year. Reread them in September, when next year's dates come out.
- **Dates only one reader found, so not shown:** Fleming's and Boréal's February 1, Georgian's May 1, Fanshawe's April 1 for advanced standing, St. Lawrence's June 28 and July 28 for documents, and Trent's nursing dates. Algonquin's 2028 health assessment dates contradict each other.
- **No teaching language yet:** Algonquin, Conestoga, Durham, Fanshawe, Fleming, Mohawk, Niagara, Ontario Tech and Windsor don't state one where the readers looked.
- **Watch St. Lawrence and Fleming:** St. Lawrence says the two plan to merge on April 1, 2027, if approved.
- **Police:** the chiefs' association still says recruits need postsecondary education, but the Act accepts a secondary school diploma. The page follows the Act.

## Audit 3 (December 18, 2026)

The [plan](plans/audit-3-plan-2026-12-18.md) records what the audit got wrong, the owner's decisions and every item's place.

**Release.** #104 (page width and section menu) and #96 to #103 merged on December 19, 2026, ending at `7b6bc31`, and shipped as build `2026-12-19T02:47:21` with 26,162 pages. On that merge, 912 Python tests and 552 browser tests passed, with the counts, French and methodology checks. The two slow link checks are off by default. On the live site, 37 pages and five stylesheets and scripts matched the tested build byte for byte.

**Second release, the same day.** #105 merged as `0d914c8` and shipped as build `2026-12-19T11:09:13`, also 26,162 pages. On that merge, 915 Python tests and 564 browser tests passed, with the counts, French and methodology checks. Tables and charts were realigned (see "Figures sit under their headings" in [DECISIONS](DECISIONS.md)). The map's SHSM note, the glossary and the guidance list now link to the SHSM guide, and the glossary's field of study entry links to the subject directory. On the live site, 55 pages and five stylesheets and scripts matched the tested build byte for byte.

**Third release, the same day.** #106 and #107 merged, ending at `49b7450`, and shipped together as build `2026-12-19T13:42:36`, 26,162 pages. On the build from `main`, 917 Python tests and 585 browser tests passed, with the counts, French and methodology checks. On the live site, 55 pages and 5 stylesheets and scripts matched byte for byte, and 76 browser tests passed. It holds the two fixes below.

**The map's filters.** The level and program buttons and the area choices on `/map/` did nothing until `site/static/js/explore.js` loaded, so a very early press was lost (it failed the SHSM link test once on the live French map). `theme.js` now remembers the last button pressed in each `data-early` group, and `explore.js` presses it again once it runs; it also reads the chosen area instead of assuming none. `tests/e2e/map-early.spec.js` holds the script back to check this.

**The same gap on board, guide, home and search pages.** The level buttons and sortable headings on board pages, the program buttons and headings on the AP and IB guide, the headings on the French Immersion guide, "Use my location" on the home and search pages, the home page's example searches, and the phone menu button on every page now count when pressed early. On French pages every script waits for `i18n-fr.js`, so the gap there can last past the browser's load event: that lost a tap in the release check of #106. On `/search/` the location waits for the page's own search, whose results would otherwise replace it. Mark a group of buttons, or a lone button, `data-early` and call `earlyPress` (in `lib.js`) once they work. The SHSM guides and the college and university list hide their controls until their script is ready, so they don't need it. `tests/e2e/early-presses.spec.js` holds the scripts back to check this.

**Stage 1, corrections.** Open items:
- Read street addresses for the Indigenous Institutes before giving them pins.
- Kenjgewin Teg and Seven Generations refused automated reading, so a person must confirm their home pages. The other seven homepage readings lapse in mid-June 2027, and the names then link to the list page.

**Stage 2, SHSM.** Open items:
- The list is for 2025-26. Update it when the Ministry posts 2026-27, and check whether the two unmatched schools are in the school list by then.
- The "red seal" detail in the map's SHSM note needs a person to read the Ministry's page, because ontario.ca refuses automated reading.
- The map credit says "Data from" in English on French pages. That text comes from the map provider with its tiles, not from this site.
- When the Ministry adds or renames a sector, add its code to `pipeline/shsm_sectors.py` and its French name to `site/i18n/fr/`.

**Stage 3, university data.** Open items:
- Ask the University of Ottawa or Algonquin College whether the four nursing rows (Woodroffe, Pembroke, RPN - Woodroffe and Bridging Path. ALG OTT) are Algonquin partnerships. They aren't labelled as such now.
- Some program names are kept though their meaning is unclear: Queen's "Special Graduate Studies" and "Special Law", McMaster "Transition Student-…", Lakehead "SS.*", Ottawa "SpGrd-…" and Waterloo "… Post Degree".
- When two schools share a building, `in_school_building` in `pipeline/build.py` loops over a set, so the school that a child care centre links to on a postal-area page can change between runs (seen in K8P, L9T, N0G and N0H). Sorting the set would fix it. This predates the audit.
- `site/post-secondary/identity-ledger.json` is at revision 2. Only Brescia's campus record changed.
- The workbook's study year code "99" isn't explained in its notes. Those students count as undergraduates in the year 1 share but not as year 1 (Western 1,057, Toronto Metropolitan 660, McMaster 494). Ask the Ministry what the code means.

**Stage 3, subject directory.** Open items:
- "UTSC" and "UTM" need a sourced alias before search can use them. Glendon and Ridgetown aren't search names, because the records don't list them as affiliated colleges.

**Stage 5, approval pages.** Open items:
- Six colleges have no search link. George Brown and Humber refuse automated reading, Confederation has no working address, and Boréal, Fanshawe and Sault disallow the search address in `robots.txt`.
- Search links can break when a college redesigns its site. Recheck them with the other postsecondary links.
- College search links keep the words "bilingual" (20 titles) and "core" (4 titles), which may make a college's own search find nothing. A person should try a few.
- A person should try a few La Cité searches, starting with Business Administration. Its Ministry title in French is a narrow one about small business, so that search may find nothing.

**Stage 3, university profiles.** Open items:
- University profiles are 20% to 25% taller on a phone than before (Toronto: 17,090 to 20,663 px).
- The French wording of the university pages hasn't been reviewed by a person.

**Stage 4, comparison and directory cards.** Open items:
- The French wording of the compare rows and the directory cards hasn't been reviewed by a person.
- The Publications Ontario reply about OSAP figures also covers the OSAP rows on the compare page.

## Postsecondary releases · December 18, 2026

[PR #93](https://github.com/hackmods/ontario-school-finder/pull/93) merged at `397dfea`. The live build stamp matched `2026-12-18T10:23:06` and 25,454 pages. Both languages passed checks on six live routes each. At 320 × 568, the comparison picker kept the next choice and program label visible. Adding a third item, removing one, clearing the list and switching modes worked. Four served JS and CSS assets matched the release.

[PR #94](https://github.com/hackmods/ontario-school-finder/pull/94) merged at `48e35bb` and shipped as `2026-12-18T16:35:43` with 25,576 pages. The merged build passed 782 Python tests and five subtests, 458 browser tests and all 3,517 translation checks. Two optional external-link checks were skipped. Production verification covered 32 routes and nine matching file hashes. See the [release record](plans/postsecondary-handoff-2026-12-18.md) for the export audit and refresh schedule.

- [Pathways](ps-pathways.md) and [labour](ps-labour.md) document the evidence, publication boundaries and refresh owners. Maintain the career-college archive separately from current registration and seek institute feedback before expanding coverage.
- [Research](postsecondary-research.md) documents each measure and its export rights. The next comparable Ministry release can activate approval changes. Independently verify the period, denominator and permission for any new finance or application data.
- [Partner feeds](partner-feeds.md) covers private storage, validation, approval, expiry and removal. The four synthetic examples produced zero public rows. Obtain written terms and a reviewed sample before activation. ONTransfer and the Ontario Colleges portal still need a human link check.
- Human checks still open include reviewing French wording and assistive-technology behaviour with human readers. The responsive checks include desktop numeric alignment and narrow screens. See [French research tables](../evidence/ps-research-fr-1280.png) and [mobile archive search](../evidence/ps-archive-390.png).

## Postsecondary comparison (2026-12-17)

The final Tier 3 planning feature is the [comparison page](../site/templates/ps-compare.html). Test `?institutions=niagara-college,algonquin-college` and `?approvals=approval-003514,approval-001012` on both language routes. Keep the seven-element program index rows in sync with `ps-compare.js` and `programs.js`. Review source, period, cohort and sector definitions before adding a new measure. Run `tests/e2e/ps-comparison.spec.js` together with shortlist, alignment and guidance report tests. Screen-reader review, physical printing and French editorial review remain human checks.

The Tier 3E cached-data check passed 735 Python tests and 434 browser tests, with the two optional slow external-link checks skipped. The build produced 25,454 pages and 174 indexed browse pages per language. All 137 published graduate results and their provincial references matched in English and French. Three long program titles fit at 320–2560 px and rendered in Letter-size PDFs.

PRs #90 and #91 merged in that order. For phone regressions check both languages at 320 px, including the first choice, Show more, the second choice, and the filtered directory jump. Measure the text of every option against the space inside its select. Page width alone misses clipped native fields. The #92 review build passed 735 Python and 436 browser tests using the verified data. Only the two optional external-link tests were skipped.

## Student services and international applicants (2026-12-17)

Tier 3C merged in #89 at `bb80310`. Tier 3D adds the [student resource inventory](../site/post-secondary/student-resources.json). The directory keeps all 47 institutions visible. We checked 300 institution and topic pairs covering 255 distinct pages and 11 shared resources. The initial review covers 38 institutions with at least one campus service link, 35 with international admissions and 33 with international fee resources, including 19 earlier fee records. Only two links explicitly support French services. Do not infer service language from a French website.

**A person to read.** No new support destinations could be checked for Cambrian (429), Canadore (client challenge), Confederation, George Brown, Humber, Algoma, Brock or Nipissing (403), or NOSM (connection failure). The earlier manual confirmations at Canadore and Humber cover general admissions only. Review those nine first. Keep links to general admissions and the institution available as fallbacks.

**Partial checks.** Niagara blocked Indigenous services, selected accommodations pages and CICE. Toronto blocked its homepage and Ottawa blocked its new-student page (403). York had connection failures for its international, online and accessibility sites. The accessibility links we verified there refer to Glendon. Check the scope of individual campuses and applicant groups before using these links. Guelph international fees, Windsor Indigenous services and Laurier assistive technology returned no substantive page. Find replacements for broken URLs at Université de l’Ontario français (international fees), Ottawa (accommodations), Carleton (counselling), Trent (international fees) and York (Glendon counselling). These failed destinations were excluded.

The Tier 3D cached-data build passed 733 Python tests and 423 browser tests with two optional external-link checks skipped. Both languages matched the resource inventory and published enrolment values on all 47 profiles. The build generated 25,452 pages, including 173 indexed browse pages per language.

Refresh using [the two-reader process](PLAYBOOK.md) and run `pipeline/tests/test_student_resources.py` and `tests/e2e/student-resources.spec.js`.

## Costs and aid planner (2026-12-17)

The bilingual [planner](../site/templates/ps-costs.html) accepts a public institution ID for the fee picker. Keep amounts in the current document only. Do not add them to saved choices, URLs, telemetry or application reports. Check the OSAP estimator year on rollover and verify both language destinations for aid links. Run `tests/e2e/budget.spec.js` for arithmetic, layout, validation and privacy checks. The [plan](plans/postsecondary-explorer-2026-12-15.md) records the subsequent phases.

The cached-data `check.sh` run passed 718 Python tests and 417 browser tests, with the two optional external-link checks skipped. The build produced 25,448 pages with 171 indexed browse pages per language. All 47 profile links selected the matching fee resources in both languages.

## Production verification (2026-12-17)

PRs #87 and #88 shipped from `main` at `4ad4ab0` via `scripts/publish.sh`. The public build matched `2026-12-17T06:54:29` with 25,446 pages. English and French checks passed for the home page, intakes, field 11, the three Niagara service reminders, coverage, shortlist and both manually reviewed admissions links. The live alignment tests passed at all five widths. This release predates the Tier 3C planner.

## University discovery and planning review (2026-12-16)

The [Tier 3A and 3B review](plans/postsecondary-3ab-review-2026-12-16.md) includes the follow-up results. Direct admissions links now cover 47 institutions. Two independent readers confirmed Confederation, George Brown and La Cité. Automated reads met a challenge at Canadore and an HTTP 403 at Humber. A human checked the two official destinations on December 16. Repeat that manual check if a refresh is blocked. No program facts came from those blocked pages.

The September 2027 pilot uses `site/post-secondary/intakes.json`. Review Niagara’s domestic availability and Waterloo’s application notice again before updating the dated status. Two independent readings must cover the exact offering, requirements and term. Never extend the review date automatically. Keep the same ID for a correction and give a new intake a new ID. A missing ID makes a previously saved choice unavailable and removable. Keep the links to the institution and official sources working when the status ages out.

Run `pipeline/tests/test_intakes.py`, `pipeline/tests/test_application_dates.py` and `tests/e2e/intakes.spec.js` after edits. Refresh the fixed example dates, intake IDs and expected scopes when the pilot changes. The coverage table, calendar and report all use the same events. Check deadlines for OCAD U, York, Queen’s, TMU and McMaster alongside the sources below.

Keep field counts in sync with the profile, including lower bounds. Run `tests/e2e/ps-alignment.spec.js` alongside the discovery, calendar and guidance report tests after editing profiles, numeric typography, filters or translations. Human review remains open for French wording, screen readers and physical print.

## Guidance and application dates (2026-12-16)

Tier 3B adds [application dates](../site/post-secondary/application-dates.json) to the postsecondary hub and the local shortlist.

- Recheck each admissions cycle with two readers before adding dates. Start from the [OUAC undergraduate guide](https://www.ouac.on.ca/guide/undergrad-dates/), [OCAS dates for fall 2027](https://www.ocas.ca/support/high-school-partners/important-dates-fall-2027), [Niagara College](https://www.niagaracollege.ca/enrolmentservices/dates/) and Waterloo’s [deadlines](https://uwaterloo.ca/future-students/admissions/deadlines) and [timeline](https://uwaterloo.ca/future-students/admissions/timelines). The public Ontario Colleges date page presented a browser challenge. We used the official OCAS cycle page and [application process](https://help.ocas.ca/docs/application-process). The central fall dates do not apply to the Niagara winter and spring rows.
- Review before January applications and again before offer confirmations. Check for corrections to official dates. Keep a stable event ID for corrections and use a new ID for a new cycle. Insufficient evidence means removing the event and leaving the official link available. The build and browser omit elapsed days in Toronto. Downloaded calendar files are snapshots and will not update themselves.
- The guidance links in `site/templates/_guidance-pathways.html` were separately reviewed on December 16. Some Ontario pages were available through the official search results only. Check the French redirects at the next review. ONTransfer’s language switch on the detailed guide returned a missing page. Retain the existing bilingual entry point.
- Run `python -m pytest pipeline/tests/test_application_dates.py`. Rebuild the site and run the `application-dates`, `guidance-pathways` and `guidance-report` Playwright specs. Move the fixed example dates to the newly reviewed cycle when replacing its ledger.

## University discovery (2026-12-16)

- Tier 3A adds bilingual field discovery and a separate non-degree list.
- Before a refresh, check Ontario’s [non-degree dataset](https://data.ontario.ca/dataset/ontario-publicly-assisted-university-non-degree-program-classifications). Verify the new file ID and publication date in `pipeline/sources.py`, and review any new university and DLI pairs in `pipeline/university_non_degree.py`. Rerun the pipeline before generating the site. The selected list cannot establish program delivery.
- The two readings on December 16 agreed on all 23 university resources and on admissions at Brock and uOttawa. Recheck year-specific URLs such as Algoma at rollover. For a person to read, Queen’s and uOttawa’s formal calendars challenged automated access, Brock’s catalogue returned 403 and Waterloo’s catalogue requires JavaScript. We use the public undergraduate directories for Queen’s and uOttawa and calendar landing pages for Brock and Waterloo. Hearst’s student resources link to the annuaire, Laurentian provides its calendar archive and OCAD its course catalogue.
- Link to the [Quality Council’s approval database](https://oucqa.ca/program-approvals-menu/program-approvals/) until permission to republish individual decisions and a reliable record key are confirmed.

## Address search (2026-12-15)

Street addresses and full postal codes are placed in the browser from Statistics Canada's National Address Register
(why and how: DECISIONS.md, "Address search from the National Address Register").

- **Files:** `pipeline/addresses.py` downloads the release zip (1.7 GB) into `pipeline/cache/nar/` and writes
  `ontario-<release>.tsv` (410 MB); `pipeline.build` runs it, and `--clean` keeps that folder. Then
  `node scripts/address-index.mjs` builds `site/addresses/` (git-ignored, 69 MB), which `site/generate.py` copies to
  `/data/addresses/`. check.sh and publish.sh run the script; it rebuilds only when the extract or the matching code
  (`site/static/js/address.js`) changed, and refuses to replace the index if it places too few schools' own addresses.
- **In a worktree:** link the main checkout's folder instead of downloading again:
  `cmd /c mklink /J pipeline\cache\nar ..\..\..\pipeline\cache\nar`.
- **A new release (June and December):** the download links are on the product page
  (https://www150.statcan.gc.ca/n1/pub/46-26-0002/462600022022001-eng.htm, behind a browser check; the zip itself
  downloads without one). Change `NAR_RESOURCE` in `pipeline/sources.py` (id, year, release, url, note) and the note's
  French in `site/i18n/fr/address-search.json`, run `python -m pipeline.addresses` and
  `node scripts/address-index.mjs`, and read the school check it prints against the June 2026 figures in DECISIONS.md.
  Delete the old zip and TSV (2 GB).
- **If the index is missing,** the site still works: address search falls back to the NRCan geolocation service,
  as it did before, and generate.py prints a note.

## Postsecondary explorer (2026-12-15)

Start at `/postsecondary/` or `/fr/postsecondary/`. The [roadmap](plans/postsecondary-explorer-2026-12-15.md) keeps Tiers 3–6 separate. See the [maintenance notes](post-secondary.md#monthly-program-review) before changing the approval or campus inventory.

- The November 2026 list has 4,544 credit approvals plus 15 non-credit rows. Niagara’s APS 01123 and 01197 are distinct approvals for Practical Nursing. Ministry code 41407 also matches Nursing Assistant at Niagara. Test both exact and shared codes. Verify source labels in both languages.
- The reviewed campus list has 129 pins for 173 eligible locations. The [pipeline report](../pipeline/report.md) separates 35 missing addresses from nine unplaced addresses. Keep the geocoding thresholds. A postal-area estimate on a school page is never a map pin or evidence of delivery.
- There are 64 verified fee resources for 45 of 47 institutions. Humber’s general page was indexed but unavailable for direct verification. Canadore’s program-specific fee tables do not establish a general fee resource. Keep website and aid links and recheck the two with independent readers.
- A fresh download hit a Statistics Canada HTTP 429 at table 37-10-0003. The recovery used six SHA-256 verified files from the earlier successful run for the remaining tuition and apprenticeship sources. Preserve their retrieval dates. Do not override a blocked request or report a fully fresh build.
- Before any authorized publication, check keyboard and screen-reader use, print on paper, and ask students, families, guidance staff and a researcher to try the tasks in the plan. Keep the previous static bundle, source manifest and ledger revision together for rollback. A local check does not prove the live upload.

## French Immersion guide review (2026-12-15)

The [entry-grade guide](https://ontarioschoolfinder.ca/guides/french-immersion-by-board/) is a board lookup. The [AP and IB guide](https://ontarioschoolfinder.ca/guides/ap-ib-schools/) is the closest design example. The EQAO and comparison articles also use the narrow reading layout, which works better for continuous prose.

On the live English page, 44 boards share a four-column table. At 1440 px wide it uses about 725 px. At 390 px the table measures 470 px in a 356 px container. The reader has to scroll sideways to read sources and dates. There is no board filter.

PR 80 adds section links, a board-name filter and grade chips from the source records, a wide desktop table and labelled rows on phones. It preserves board links, multiple entry grades, verification dates, original section hashes and separate groups for missing and unread records. The shared search box now has a single outline. Run `npx playwright test tests/e2e/fi-guide.spec.js` to check both languages, including no-script use. The initial coverage counts are 44 boards with entry grades, including 13 with several, 20 without published grades and seven awaiting review. Refreshes compute the counts from source data.

## Colleges and universities (2026-12-08)

A list of Ontario's public colleges and universities, one page each, campuses on city and postal-area pages and the
Map, and the nearest campuses on every high school page. Method and yearly refresh:
[post-secondary.md](post-secondary.md); decisions: [DECISIONS.md](DECISIONS.md#colleges-and-universities-2026-12-08).

- **For a person to confirm:** the language of instruction is set only where a page we read states it (Boréal,
  Hearst and Université de l'Ontario français: French; Laurentian: bilingual; 13 universities English since
  2026-12-09, York's Glendon campus bilingual). Still null because no page we could read states it: La Cité and the
  University of Ottawa (uottawa.ca refused automated reading), Brock (403), Algoma, Nipissing, Western, Windsor
  (only Windsor Law states it) and **Ontario Tech** (its pages only speak of applicants' earlier schooling "where the
  language of instruction ... was English"). Set `language` and `language_source` in
  `site/post-secondary/institutions.json` when a person finds the sentence; the colleges are still all null.
- **For a person to ask the Ministry:** whether the university enrolment file's "fall term headcount" is full-time
  only (it matches Statistics Canada's full-time count; see DECISIONS, audit 2026-12-09). If so, say "full-time" in
  the "Students, fall" label and the yearly chart for universities, as the campus table already does.
- **Audit of 2026-12-09** (Ontario Tech page; decisions in
  [DECISIONS.md](DECISIONS.md#colleges-and-universities-audit-2026-12-09)): done in this pass; ready next steps
  are CRA charity returns (T3010) for universities, Ontario Research Fund awards, and the K-12 items the audit lists
  (see DECISIONS). Each source has a probe in `scripts/` (`ps_t3010.py`, `ps_orf.py`); the refresh tools are listed in
  [post-secondary.md](post-secondary.md#tools-for-reprocessing-scripts-read-only-unless-said). The research-fund file
  calls Humber "Humber Polytechnic", a name the records don't hold yet (add it to `aliases` with a source).
- **For a person to confirm in a browser:** each institution page says "Ontario high school students apply to
  colleges through ontariocolleges.ca and to universities through the Ontario Universities' Application Centre
  (OUAC)". ontariocolleges.ca (a bot challenge), ouac.on.ca and ontario.ca's OSAP page (403) all refuse automated
  reading, so the sentence rests on general knowledge, not a page read on 2026-12-08. Since 2026-12-14 the college
  sentence also says the program list is the Ministry's list of approved programs, not ontariocolleges.ca's listings
  (P1), and the university sentence says no university programs are listed.
- **Each spring** the enrolment files gain a year and the build stops until the records match (steps in
  post-secondary.md). Campuses with no pin are listed in `pipeline/report.md`.
- **OSAP default rates** have no licence stated (owner-approved 2026-12-08): recheck osap.gov.on.ca for terms each year.
- **"After high school" guide** (`/guides/after-high-school/`): Ontario's open "Transitions to postsecondary
  education" figures (`pipeline/transitions.py`, `site/data/transitions.json`), the paths, and questions to ask a
  school. Each summer the Ministry adds a Grade 9 class: update `TRANSITIONS_RESOURCES` in `pipeline/sources.py`
  (the file names carry the month). **For a person to confirm in a browser:** its "Applying and paying" paragraph
  names ontariocolleges.ca, OUAC and OSAP, which refuse automated reading (as above); its dual credit, co-op and
  OYAP line only asks questions and states nothing about them.

## College programs (2026-12-10, step 4 of 11 in plans/audit-2026-12-10.md)

Programs section on each college page (`#programs`), field mix ("What the programs cover", share of approved programs),
the program search page `/colleges-universities/programs/`, and "See programs at ..." on high school pages. Decisions:
[DECISIONS.md](DECISIONS.md#site-wide-audit-step-4-college-programs-2026-12-10); refresh: post-secondary.md step 6b.

- **Open:** the French strings are machine translated (`site/i18n/fr/college-programs.json`, `js-programs.json`).
- **Open:** "Nearest" measures from the browser's location only; nearest to a chosen high school is not built. The region
  filter is the college (a program row has no campus).
- **Open (spec F4):** no program-standards link-outs (ontario.ca refuses automated reading) and no OSAP join (the by-program
  sheets have no MTCU code); nothing for a person unless OSAP starts publishing codes.
- **Open:** earnings by field (G2) at the 2-digit CIP level could sit in the field-mix card once its source is chosen.

## Child care and EarlyON in the building (2026-12-08, PR #47)

`pipeline/build.in_school_building` places a licensed child care site or EarlyON centre in a school when it has the
same postal code and street number, or the same street number, street and city (`parse.street_key`,
`parse.place_key`). Build of 2026-12-09: 3,147 schools with child care in the building (361 more than the
postal-code rule alone), 2,931 with licensed before/after care (from the Ministry's program options), 424 with an
EarlyON centre. Rules: [DECISIONS.md](DECISIONS.md).

- **Check a sample after any change to the matcher or a new child care file:**
  `.venv/Scripts/python scripts/in_building_spot_check.py` prints random street-rule matches to read by eye (all 20
  were real on 2026-12-08; most carry the school's name).
- EarlyON inside First Nation community buildings is not matched (community data isn't matched on this site).
- The French for the new wording is machine-translated like the rest; a person should read a live school page.
- **Ideas not built**: bell times, feeder schools, lunch and recess times, the secondary timetable model. Research
  and effort: [bell-times.md](bell-times.md).

## Special education classes and board-run before/after school (2026-12-08)

Collected for 22 boards (319 schools) and 7 boards (112 schools); every board's outcome is in
[special-ed-sources.md](special-ed-sources.md), the brief in
[board-info-briefs/special-ed-classes.md](board-info-briefs/special-ed-classes.md). Open:

- **Needs a person in a browser** (sites refuse automated reading): Toronto DSB, Toronto Catholic, Peel, Dufferin-Peel
  Catholic, Ottawa-Carleton DSB (its Extended Day Program is board-run: the biggest gap), Rainbow, Peterborough Victoria
  Northumberland and Clarington Catholic, CSDC de l'Est ontarien, Waterloo Region (before/after page); script-loaded
  lists at Keewatin-Patricia, Huron-Superior Catholic and Upper Canada DSB; St Clair Catholic's plan is a scanned PDF.
- **Re-check each fall**: plans are posted for the new school year between June and December; classes move. Lists
  are flagged "may be out of date" a year after `verified`.
- Windsor-Essex Catholic's site (wecdsb.ca) served a parked-domain page for every URL on 2026-12-08: check its links.
- Done since: board pages list their schools by kind of class (#48), and board-run before/after programs count in
  the before/after filter and Compare row next to licensed sites (#53, index flag `bab`). Special education classes
  stay out of filters and Compare unless families ask (placement is the board's decision, so a filter could suggest a
  choice that isn't theirs).

## AP and IB tags (2026-12-03)

Schools carry Advanced Placement (AP) and International Baccalaureate (IB) badges, cards, map and search filters,
Compare rows and a guide (`/guides/ap-ib-schools/`). Why and how: [DECISIONS.md](DECISIONS.md#ap-and-ib-tags-2026-12-03).
Which boards publish their own lists: [program-sources.md](program-sources.md).

Maintenance:

- **AP Course Ledger: re-read each November, and again in February.** It has no public download, so it is read
  in a browser like a person would: step by step in
  [board-info-briefs/ap-ledger.md](board-info-briefs/ap-ledger.md) (works for a person or an agent in the built-in
  browser pane). `node scripts/ap-ledger-snapshot.mjs` turns that reading into
  `pipeline/programs/ap-ledger-<school year>.json` (it reproduces the 2026-27 file exactly). Then set the year in
  `AP_RESOURCE` (`pipeline/sources.py`), `AP_YEAR` in `site/family.py` and in `site/static/js/lib.js` (a test
  checks they agree). The Ledger fills in through the year (on 2026-12-03, 71 of 156 schools had last year's
  courses not yet renewed), so the February read is the fuller one. If the site starts refusing automated reading
  or asks for a sign-in, stop: never work around it.
- **IB Schools of Ontario** is fetched on every rebuild. If its table's columns change, the build stops with
  `SchemaChanged` rather than guessing.
- **Unmatched rows**: `pipeline/report.md` "## Programs" lists any AP or IB row that matched no school or two.
  `python scripts/program_match_dry_run.py ap` shows the same before a rebuild (`-v` lists every match). Fix each
  in `pipeline/programs/overrides.json` (`"<ap|ib>|<name>|<city>": "<school number>"`, `"private:<number>"` or
  `null` to set it aside), with the reason under the same key in its `_why` object.
- **Boards' own AP/IB lists** live in `site/board-info/<board>.json` `school_programs` and are rechecked with the
  November board-info pass: brief [board-info-briefs/program-lists.md](board-info-briefs/program-lists.md), merged
  with `node scripts/merge-program-lists.mjs`, table for [program-sources.md](program-sources.md) from
  `node scripts/program-sources-rows.mjs`.

## Added 2026-11-28 (plan: [plans/reach-boards-experience.md](plans/reach-boards-experience.md))

Student experience redesign, city and town pages, structured data, IndexNow, board tables with CSV, schools like
this one, print summary, three guides, For school boards, What's new and a private school directory. Decisions are
in [DECISIONS.md](DECISIONS.md#reach-board-tools-and-the-private-school-directory-2026-11-28).

Maintenance these add:

- **What's new** is a hand-kept file, `site/whats-new.json`. Add an entry when data or pages change; French for a
  new entry goes in a fragment under `site/i18n/fr/` keyed by the English text.
- **Private schools**: `python -m pipeline.private` rebuilds `site/private-schools.json` (committed) from the
  Ministry's monthly list. Update `PRIVATE_RESOURCE` in `pipeline/private.py` for a new month. Addresses are
  placed with the Natural Resources Canada geolocator (`pipeline/geocoding.py`, shared with the provincial
  schools' fallback and the campuses: every answer is read, and one places a school only when it is the street
  address itself, on the street asked, inside the school's postal area), cached in `pipeline/cache/geocode.json`;
  the service sometimes answers HTTP 500 for a while, and those addresses are simply asked again on the next run,
  so run it twice if the printed count of service errors is not zero. After a change to the placing rules,
  `python -m pipeline.private --replace` places the committed list again without reading a new one. Then check the websites:
  `node scripts/check-school-links.mjs <out.json> --private` and rebuild `site/private-links.json` from the
  result (`scripts/private-links.mjs <out.json>`).
- **Guides held back**: boundaries, and who can attend Catholic and French-language
  schools need a person to read the Ministry pages listed in [research-2026-11-28.md](research-2026-11-28.md)
  (ontario.ca refuses automated reading; never work around that).
- **Share pictures**: every school, board and city page has its own preview picture (about 6,500 files, 93 MB).
  `site/generate.py` decides the text and writes `site/dist/static/og/manifest.json`; `node scripts/share-cards.mjs`
  draws the cards with the test browser, shrinks them to 32-colour PNGs with `scripts/shrink_cards.py` (needs
  Pillow: `pip install -r requirements.txt`) and keeps them in `pipeline/cache/og/`, so only cards whose text
  changed are drawn again (a full redraw takes about two minutes). `check.sh` and `scripts/publish.sh` run it, and
  `scripts/check_counts.py` fails if a card is missing. The design is the HTML in `share-cards.mjs`; changing it
  redraws everything. The pictures do not compress, so they add their full size to the upload: watch the size of
  `site.tar.xz` (the server refused 316 MB).
- **Deploys**: `scripts/publish.sh` now fails loudly if the live site never shows the new build, and pings
  IndexNow afterwards (`INDEXNOW=off` to skip, `INDEXNOW=all` after a data refresh).
- **The built site** is about 15,800 pages with the private school pages.

## Google Search Console (2026-11-29)

- `/sitemap.xml` is a **sitemap index** pointing at 12 sitemaps in `/sitemaps/`: one per kind of page
  (`pages`, `schools`, `boards`, `areas`, `cities`, `private-schools`) and language (`-en`, `-fr`). In Search
  Console → Pages, the filter at the top ("All submitted pages" → a sitemap) shows how each kind of page is doing,
  so you can see whether, say, the French pages or the private school pages are the ones left out. Submit
  `https://ontarioschoolfinder.ca/sitemap.xml` once; Google reads the 12 from it.
- `robots.txt` keeps `/compare/?…`, `/corrections/?…` and `/search/?…` (and the `/fr/` ones) out of the crawl, and
  the school page links to them carry `rel="nofollow"`. Every school page linked to its own pre-filled correction
  form and a Compare with its nearby schools: about 19,000 addresses that only repeated `/corrections/` and
  `/compare/`. Google listed them under *Alternate page with proper canonical tag* and spent the new site's crawl
  on them. Those rows now move to *Blocked by robots.txt*, which is fine and expected.
- Expected rows that need nothing: *Page with redirect* (http://, www and the behind7proxies address all redirect
  to the https apex, and `/school/123` redirects to `/school/123/`). *Discovered/Crawled - currently not indexed*
  is Google pacing a days-old domain with ~31,500 pages and few links in. It shrinks as Google trusts the site,
  and links from boards, parent councils and local news help most.

## Bing Webmaster Tools (2026-12-03)

- URL Inspection on the home page said *Discovered but not crawled* (discovered 2026-11-28, the day of the first
  IndexNow send), with *Crawl allowed*, *Indexing allowed* and *Page fetch* all **No** and no markup found. Those
  "No"s are what Bing shows for any address it has not fetched yet; they are not a block. Checked the same day
  with Bingbot's user agent: home page, `robots.txt` and `sitemap.xml` answer 200, `robots.txt` allows everything
  except the query-string copies above, no `noindex` meta tag or `X-Robots-Tag` header, JSON-LD and Open Graph tags
  are in the page, the IndexNow key file is live and Bing's IndexNow endpoint accepted the home page (HTTP 200).
- What moves it along, in Bing Webmaster Tools: **URL Inspection → Live URL** on the home page (Bing fetches it
  now; if that fails, the error says what Bingbot hit), then **Request indexing**; **Sitemaps → Submit sitemap**
  with `https://ontarioschoolfinder.ca/sitemap.xml`; **Configuration → Crawl control** left at the default (not
  "minimal"); **Configuration → Block URLs** empty. Bing is slower than Google with a new domain and few links in.
- The server log's last field names the crawler (`bingbot`, `googlebot`, …, `-` for people), so
  `caprover api … /user/apps/appData/ontario-schools/logs` shows whether Bingbot has reached the site. The log still
  keeps no user agents, referrers or query strings.

## Site-wide audit of 2026-12-10 (all 11 steps merged, #58 to #68)

Plan: [plans/site-audit-2026-12.md](plans/site-audit-2026-12.md) (11 PRs, one per step; the audit itself is
[plans/audit-2026-12-10.md](plans/audit-2026-12-10.md)). Licence rules and the permission log:
[permissions.md](permissions.md). The owner's own items
(J1-J10: the .com domain, permission emails, pages that refuse automated reading, the French review) are listed
with what each one unblocks in the plan's "Waiting for the owner" table.

### Step 10 (parent and administrator features): second readers and owner items

1. **Key dates, the DSBN school council link and Niagara Catholic bell times: second-read 2026-12-10** (a separate
   agent re-read every item against the board's own page, .ics file or PDF: 13 of 13 items and 59 of 59 bell-time rows
   match; the bell-time row-order doubt was a text-extraction artifact). They now show on the two boards' pages. Not
   found and shown nowhere: DSBN course selection dates; Niagara Catholic kindergarten (its page still says 2025-2026),
   course selection and secondary first and last days. Re-read each September: the dates change every year.
2. **Two older lines the second reader could not match** (live since #47/#48, not changed here): Niagara Catholic's
   French Immersion record says the 2026-27 intake "ran January 12 to 30", but the page now gives only "mid-January
   through early February"; DSBN's "Every school has a parent-led school council" is a little stronger than the board's
   page (Ontario's regulation does require one per school). Owner: reword or confirm.
3. **Pope Francis Centre** (Niagara Catholic bell times, 9:10 to 2:00) matches no single Ministry school: the list has
   an elementary and a secondary Pope Francis in Thorold. Left out until the board says which.
4. **D9 (role email for boards)** DONE 2026-12-14: the site shows hello@ontarioschoolfinder.ca (About, Corrections, EN
   and FR). Cloudflare Email Routing forwards every address at the domain (catch-all) to the owner; DMARC is
   report-only (`p=none`). Since 2026-12-16 reports go both to Cloudflare DMARC Management (Email → DMARC
   Management in the dashboard) and to dmarc@ontarioschoolfinder.ca, which forwards like every other address. The
   site still sends no email itself. Testing the forward: send from an account other than the owner's own. Gmail
   hides a forwarded copy of a message you sent yourself, so a self-test looks like a failure when it is not (the
   Cloudflare Email Routing activity log shows "Forwarded").
5. **Pages that refused automated reading:** only the StatCan LIM-AT dictionary page (www12.statcan.gc.ca, 403 security check). The glossary uses site wording; owner to confirm the definition against the page by hand. The ontario.ca e-Laws page for O. Reg. 612/00 was not fetched; it is cited by name without a link.
6. **French** for the new strings and board summaries is machine translation, unreviewed (J-item: French review).

## Status check of 2026-12-14 (polish pass)

Done in this pass: P1, P9, D1-D11, M1, M3, M4 and the layout items R1-R6, plus R7 on 2026-12-15 (details in DECISIONS). Still open, each
needing a source this site may read or an owner decision:

1. **S3 (boards under provincial supervision): 4 of 8 shown, 4 need a person (Near North added December 21).** Done 2026-12-15 with two readers on
   the boards' own sites (`site/board-supervision.json`): Toronto Catholic, Thames Valley and York Catholic. The other
   five refused both readers, so nothing is shown for them yet. Toronto DSB (403, tdsb.on.ca/boardroom/trustees), Peel DSB
   (403, peelschools.org/ministry-directives; note that its 2020-2023 supervision ended), Dufferin-Peel CDSB (403,
   dpcdsb.org news post "dpcdsb-placed-under-supervision-by-minister-of-education"), Ottawa-Carleton DSB (403,
   ocdsb.ca/about-us/connect-with-ocdsb/supervisor-updates-temp) and Near North DSB (connection refused,
   nearnorthschools.ca/board/board-of-trustees-2/). A person opens each page in a browser and records the status, the
   start date as printed and a short quote; a second person checks; then add the record (shape in the file's `_about`).
2. **S1 (lead in drinking water): dropped by the owner on 2026-12-15.** No open dataset has school results, and the
   site says nothing about lead, so nothing shown is wrong without it (DECISIONS). Don't build it unless an open
   dataset appears.
3. **M5 (Indigenous Institutes on the map)** waits for J7 (owner) and a list that may be read. The Map page shows a
   disabled row for them meanwhile.
4. **N1, M3/M5 follow-ups, S2, S4, S5, S9** from the status check's suggested order: not started, because their specs
   are missing. The status check names them only by id (N1 "program pages"; S2, S4, S5 and S9 new sources), and audit 2
   §7 and the source-gaps list that define them are not in the repository. Add both under `docs/plans/`; until then any
   version of these would be a guess.
5. **Place spellings** DONE 2026-12-15 for five: St. Jacobs, St. George, St. Davids, St. Clements and St. Anns now show
   with the period, each from its official record in Natural Resources Canada's Canadian Geographical Names Database
   (record ids and dates in `site/place-overrides.json`). St Pauls is left as the Ministry spells it: the official
   Perth County name is "St. Pauls Station", a different name, not a spelling. Owner: change it only if you want that.
6. **"City of Toronto (all)" view [DECIDE]:** one page listing every school whose municipality is the City of Toronto
   (820) would help some families, but it is a new kind of page and its name is a boundary claim. Today each place links
   the others instead.
7. **French** for this pass (and the supervision note) is machine translation, unreviewed (J-item: French review).
8. **French decimals** DONE 2026-12-15: French pages write every figure with a decimal comma ("96,4 %", "24,1",
   "1,7 km"), and check.sh fails if one has a point again (`scripts/check-fr-numbers.mjs`). Details in DECISIONS.

## Open items for the owner

Every email waiting to be sent, with drafts and where to log each reply: [outreach.md](outreach.md).

1. **Ask the 7 boards for permission to show their boundaries.** They are live, labelled as shown
   pending permission. Letter and reply log: [attendance-boundaries.md](attendance-boundaries.md).
   If a board says no, take it down the same day (steps in that file).
2. **FSA check threshold.** Postal code vs. postal-area outline agree for about 95.5% of schools; the
   brief asked for 98%. Accept the calibrated floor or change it ([DECISIONS.md](DECISIONS.md)).
3. **Social preview image**: upload `site/static/img/og.png` in GitHub → Settings → General (web only,
   no API), so links to the repo show the brand instead of a generic card.
4. **Watch the new inbox**: corrections can now arrive as GitHub issues (the *Data correction* form,
   label `data`) as well as email, and security reports through GitHub's private vulnerability reporting.
5. **First Nation schools: send the launch notices** after deploying, from your own address
   ([first-nation-outreach.md](first-nation-outreach.md)), and ask Poplar Hill Education Authority, through the
   teacher, whether to list Ahgwahbuush Memorial School. Take-down, correction and add steps:
   [first-nation.md](first-nation.md).

## Done on 2026-11-26 (for reference)

- Repo made public after a secret scan of every blob in all commits and PR refs (clean). Secret
  scanning, push protection, private vulnerability reporting, Dependabot alerts and security updates
  are on. What is public anyway: the owner's name (on `/about/`), the commit author emails (can't be
  changed without rewriting history), and the server's host name and IP (already in DNS).
- `www` and the CapRover address now go straight to `https://ontarioschoolfinder.ca` in one hop: the
  site's nginx redirects them, and CapRover's own redirect setting (which went to `http://` first) is off.
- Home map follows the search box; school names on every map; corrections through the GitHub issue
  form; every script, data file and the map library are versioned so deploys reach visitors at once;
  MapLibre 6.4.1 (critical XSS fix).
- Full audit of the live site: 33 pages (every page type) at phone, tablet and desktop widths plus dark
  mode, 1,104 internal links, colour contrast, data spot-checks against the source files, headers,
  sitemap and robots. Clean on errors, links, overflow, labels, alt text, contrast (lowest 4.67:1)
  and data. Fixed:
  - 31 Ministry names that repeat a phrase ("Glenwood School School"), now shown once;
  - board pages downloading every board's area (1.7 MB), now only their own (3–30 KB);
  - `/favicon.ico` missing;
  - school descriptions over 160 characters, and long titles;
  - the Data page heading skipping a level;
  - phone polish: the breadcrumb wrapping, the compare search box and the compare tray text cut off,
    and "elementary" in lowercase on Compare;
  - search ignoring letters typed before its script loaded (Compare, slow connections), found by
    running the browser suite against production.

## Family pass (PR #24, 2026-11-26)

What changed and why is in [DECISIONS.md](DECISIONS.md#family-pass-2026-11-26-pr-24). Maintenance:

- **Board information** ([board-info.md](board-info.md)): one file per board in `site/board-info/`, 64 of 72
  district boards plus school authorities, hand-collected and dated 2026-11-26. Registration windows go stale
  fastest (most boards open French Immersion and kindergarten registration between November and February), so
  re-read every board's `program` and `registration` records each November. Records older than their
  `refresh_days` show "may be out of date" on the site, so by late February 2027 the `dates` records will flag
  themselves. Researcher and verifier briefs plus `scripts/board-info-input.mjs` and
  `scripts/check-board-links.mjs` make a refresh repeatable.
- **Board websites**: the Ministry's contact list had dead, parked or hijacked board website links (Bloorview's
  now redirects to an unrelated blog). `sources.BOARD_WEBSITE_FIXES` replaces those, with the reason; drop an
  entry once the Ministry fixes its list. School websites from the same list were not checked.
- **School website links**: the Ministry's list had 773 school links that no longer work (2026-11-26: 717 dead, 52 on GECDSB's old domain that is now parked, 4 hijacked to unrelated sites such as a games-download page). `site/school-links.json` lists them and the site hides those links and says why. Recheck yearly: `node scripts/check-school-links.mjs <out.json>` sorts every link (links a site refuses to answer for scripts are never treated as broken); review anything new by hand before adding it, especially "elsewhere" results, which can be a school's own new site.
- **EQAO questionnaire**: add next year's four ZIPs and field-definition workbooks to
  `sources.EQAO_SQ_RESOURCES` and move the current year into `sources.EQAO_SQ_HISTORY` (its definitions workbook
  is named by the spring: `G36_2026` = 2025-26). Earlier years show only for questions whose wording and answers
  match the latest year exactly (`build.questionnaire_history`; the report lists what was left out and why). The
  loader stops if a latest-year question's wording disappears; check the questionnaire before changing
  `loaders.SQ_ITEMS`.
- **Refreshing the data**: `python -m pipeline.build --refresh` keeps downloaded files and re-downloads only
  those whose publisher changed them (ETag / Last-Modified); `--clean` (what `./check.sh` runs) downloads
  everything again.
- **EQAO eras**: `pipeline/eras.py` holds the 2021-22 break and EQAO's statements. If EQAO ever announces
  another break, add it there; charts, summaries, Compare and the CSV all follow.
- **Class-size ambiguity**: 92 elementary schools share a name with another school in their board, so the Ministry's
  class lists can't be split between them (listed in `pipeline/report.md`). Only the Ministry adding school
  numbers to the class lists would fix this; ask them through the dataset's contact if worth it.

### Backlog status (updated 2026-11-26, PR #26)

1. **Board records for every board: done for 64 of 72 district boards** and the school authorities that publish
   anything (see [board-info.md](board-info.md#coverage-2026-11-26)); about 3,450 of 4,945 schools. **Blocked:**
   Toronto DSB, Toronto Catholic, Peel, Dufferin-Peel Catholic, Ottawa-Carleton, Peterborough Victoria
   Northumberland and Clarington Catholic, Rainbow and CSDC de l'Est ontarien (about 1,480 schools), plus
   John McGivney Children's Centre: their sites refuse automated reading. They need a person reading in a browser
   (the research brief works for a person too), or the boards' permission for a data feed. Never get around a bot
   filter.
2. **DSBN out-of-area procedure**: policy G-23 (elementary to secondary transfers) is still listed by search
   engines, but its policy-site URL returns 404 and DSBN's current policy list (41 policies, rechecked
   2026-11-26) no longer includes it or any transfer policy. Only a 2022 PDF of the old policy survives; don't
   present it as current. No elementary out-of-area procedure is published either. Ask DSBN's planning
   department and record the answer's source.
3. **Questionnaire history: done.** 2022-23 to 2024-25 shown under each school's latest figure where EQAO's
   wording and answers match (they do for every question; "Feel prepared" wasn't asked in 2022-23). 2021-22 left
   out. Ontario-wide figures are steady across the years, so EQAO's method didn't change.
4. **Board achievement plans: linked, not transcribed.** Every collected board has an `achievement_plan`
   record linking its plan; the Ministry's official board figures are already on each board page. Transcribing
   infographic charts would add little and is error-prone.
5. **School-level capacity: not available as data.** The Ministry's capacity dataset (SFIS) is still "under
   review" with no files (checked 2026-11-26). Each board's long-term plan is linked from its `planning` record,
   and [capacity-sources.md](capacity-sources.md) lists where 33 boards publish a per-school capacity table.
   **Transcribed by hand for 26 boards (1,853 schools, 2026-11-27)**, each row rechecked by a second reader; the
   rest of that list is next (PDF extraction misaligns the tables, so read them by hand).
6. **Child care**: blocked. The provincial compliance dataset is still "under review" with no files (rechecked
   2026-11-26); pages link to Ontario's licensed child care search instead.
7. **Conditional downloads: done** (`python -m pipeline.build --refresh`).
8. **French interface: done as a machine translation (2026-11-27).** Every page is built twice, English at `/…`
   and French at `/fr/…`, with an EN/FR switch in the header, the phone menu and the footer. Every French page
   says it was machine-translated and not reviewed, and that English is the reference. Open: a person who reads
   French should review `site/i18n/fr/*.json` and `site/board-info/fr/` (start with the home, school and board
   pages); a build lists any English string still without French in `site/i18n/missing-fr.txt`. How it works:
   [i18n-brief.md](i18n-brief.md).

Reviewed and not worth doing now (2026-11-26):
- **Grade filter on postal-area pages**: a postal-area page lists schools inside the area's outline plus a
  few just outside, while search matches the postal code, so a link to search shows a different list. Search
  already has the grade filter.
- **Grade filter on the Map page**: the level chips cover the common case; search has the grade filter.
- **Badges in the home search suggestions**: too little room. Search results, board lists, postal-area
  lists, map popups and each school's nearby list show them.

## Open engineering items

- **Phones, second round** (found in the #46 sweep at 390px): a school page is about 25,000px tall and a
  board page about 34,000px; they need a jump menu or collapsed sections. Compare's inputs are about 20px tall
  (under the 44px tap size). Nothing in #46 was tried on a real iPhone (Chromium touch emulation only).
- **Boundary layers are named by school year** (for example `Boundaries_Elementary_2026`,
  `2025_2026_...`, `YEAR='2025-2026'`). Each summer, look for each board's new layer, update its
  `url` / `where` in `pipeline/sources.BOUNDARY_LAYERS`, then rebuild (see the cache lesson below).
  Dufferin-Peel's layer is still 2023-24, so its newest schools (St. Sofia, St. Carlo Acutis,
  St. Oscar Romero) have no official area yet.
- **Schools in covered boards still without an official area**: 44 of 695 (651 have one). Almost all
  are holding, development and dual-attendance areas, left out on purpose. Hamilton-Wentworth's
  Dalewood, Westview Middle and Norwood Park aren't in its published layer at all (checked); they need
  a newer layer from the board. `pipeline/report.md` lists every unmatched area.
- **More boards**: Ottawa Catholic SB, the Windsor boards and CS Viamonde have public layers that look
  old or unclear. Confirm with the board before adding. Boards with locator pages only are linked from
  `site/locators.json` (47 boards).
- **Yearly data**: add next year's EQAO Open Data file to `sources.EQAO_OPEN_RESOURCES` (with a
  `label`); the Ministry school file wins once it covers that year. Suspensions stop at 2021-22 and
  nutrition sites are from 2017. Pages say so; recheck the Data Catalogue for newer files.
- **Board service area (#6)** is still "under review" with no files. When it appears, it can replace
  the approximate board areas.
- **Dependabot** now opens PRs for vulnerable packages. `maplibre-gl` needs `npm run vendor` and the
  `LIB` path change (see "Map library" below); the Playwright and font packages only affect tests and
  vendored fonts.
- **A full `./check.sh` from a clean download cache** wasn't run this session (it re-downloads every
  source); run it before the next data refresh.

## Lessons (traps that cost time)

### Data and pipeline
- **Read a layer's fields before filtering on them.** Dufferin-Peel's `Program` column lists the
  programs a school *offers*; every row is still that school's own regular area. Filtering
  `Program='N/A'` silently dropped 56 schools. Check that rows don't overlap before you treat them as
  separate areas.
- **Boards name schools differently from the Ministry.** `pipeline/boundaries.py` expands shorthand
  (P.S., CES, CSS, CVI, DHS, St., Mt.), joins initials ("N.A." = "N A"), and ignores generic words
  (including "Separate"). Same-named schools in one board need the layer's `split` field. A
  junior/senior pair on one site (Frank Panabaker North/South) shares one area. "Holding Area at X"
  name-matches X, so a name match must sit within about 3 km of its area. Unmatched areas go to the report; never guess.
- **The raw download cache is keyed by source id, not URL.** `python -m pipeline.build` reuses
  `pipeline/cache/raw/<id>.<ext>` even after you change a layer's `url` or `where`. Delete that file
  and its entry in `pipeline/cache/manifest.json` (or run `./check.sh`, which starts from a clean cache).
- **ArcGIS layers**: query with `outSR=4326&f=geojson`; the layer's own edit date is
  `editingInfo.lastEditDate` from `<layer>?f=json`. Ask the FSA mirror for `maxAllowableOffset`, or
  it sends about 167 MB.
- **Keep map data light**: simplify in metres (EPSG:3347) relative to each area's size. Official
  areas are about 1.4 KB per school page; the province-wide layers are 129 KB + 45 KB gzipped and load only when chosen.
- **New files under `site/data` must be added to the generator's copy list** (`boards-context.json`
  was missing from `site/dist` once). Guard template number formats against `None`.
- **Don't scrape what blocks scripts**: the StatCan download site and the Ministry SIF app both wall
  automated clients. Use the APIs and files noted in DECISIONS.md.

### Map library (MapLibre)
- Since 6.x MapLibre ships ES modules (no more `maplibre-gl-csp.js`). `scripts/vendor.mjs` copies them
  into `site/static/vendor/maplibre/<version>/`, and the library loads its shared chunk and worker from
  that same folder. The version-named folder is what stops a browser from mixing two versions.
- To upgrade: `npm i -D -E maplibre-gl@<version>`, then `npm run vendor` (it removes the old folder),
  then set `LIB` in `site/static/js/maps.js` to the new folder. `site/generate.py` stops the build if
  `LIB` and the vendored folder disagree.
- Modules need a JavaScript content type. nginx gets `mjs` from the Dockerfile `types`, and local tests
  serve the site with `scripts/serve.py`. Python's own `http.server` sends `.mjs` as text/plain, so
  the map silently doesn't load.

### Tooling on Windows
- Shell edits (`node -e`, heredocs, `sed`) strip `\` and `$`: regexes and template literals came out broken
  four times. Use a real file editor for those. On 2026-12-08 `\b` in a `compare.js` regex was saved as a backspace
  character, so Compare said "None listed" everywhere while every test passed; in Git Bash,
  `grep -l "$(printf '[\001-\010]')" site/static/js/*.js` finds such characters (`grep -P` doesn't work there).
- Never pipe Python into `python -` from a heredoc: it hangs. Write a script file, and run it with `PYTHONPATH=.`
  from the repo root if it imports `pipeline`.
- Worktrees: copy `site/data` and `pipeline/cache` in, use the main checkout's `.venv` by absolute path, and run
  `npm ci` in the worktree (a few seconds). Don't junction `node_modules` to the main checkout:
  `git worktree remove --force` can empty a junction's target. If one exists, run `cmd //c rmdir <worktree>\node_modules`
  first, and move the shell out of the folder, or the delete fails with "Permission denied".
- The desktop app's browser preview reads `~/Projects/.claude/launch.json`, not the worktree's: add a temporary entry
  there (with `cwd` set to the worktree) and remove it afterwards.
- Playwright against another port: `BASE_URL=http://127.0.0.1:<port> npx playwright test`.

### Git and PRs
- Squash-merging a PR and deleting its branch auto-closes any PR stacked on that branch. Retarget the
  stacked PR to `main` first.
- `git cherry-pick -X theirs` silently dropped a template global once. After any replay, diff the
  shared lines by hand.

### Deploying
- There is no staging. Deploy only what is level with `origin/main`. A stale checkout would roll production back.
- **Several sessions share the main checkout (2026-12-09).** One session's `publish.sh` packed `site/dist` while
  another's `generate.py` was rewriting it (publish stopped at a missing `build.json`, nothing shipped); a second try
  was refused with "app is currently in a building process" because a third session was deploying a newer main. So:
  - before deploying, look for other `generate.py`, `check.sh`, `publish.sh` or `pipeline.build` processes and for
    new merges to `origin/main`;
  - deploy from a clean detached worktree at `origin/main` (copy `pipeline/cache`, `npm ci`, run the main checkout's
    `.venv` by absolute path, then the steps in `scripts/publish.sh`), not from a checkout others build in;
  - after a deploy, if `build.json` shows a time that isn't yours, diff a few live JS/CSS files against your
    `site/dist` (strip `\r` first) to see whose build is live, and never redeploy an older main over a newer one.
- **Caching (fixed 2026-11-26).** Before this, only each page's entry script had a `?v=`. The modules it
  imports (`./lib.js`, `./search.js`) and the data it fetched were cached for an hour, and the map
  library for 30 days, so after a deploy returning visitors could run new pages on old code or data.
  Now:
  - every script shares one version (a hash of all scripts plus the vendored map library);
  - `generate.py`'s `version_scripts` writes it into every import and vendor URL;
  - `/data/` fetches go through `lib.js`'s `dataUrl()` with the page's `<html data-v>`;
  - nginx keeps anything with `?v=` for a year and rechecks pages on every visit (`no-cache`, a 304 when unchanged).
  New code that fetches `/data/` or adds a script must keep this: the Playwright test
  "every script, map library, data and picture request is versioned" fails otherwise.
- Test the real nginx config locally before changing it: run `nginx:1.27-alpine` in Docker with
  `deploy/nginx.conf`, `deploy/security-headers.conf` and `site/dist` mounted (and an empty
  `default.conf`), then `nginx -t`, `curl -I` the headers, and run Playwright against it.
- `CONTACT_EMAIL` is a Windows *user* environment variable. A shell started before it was set doesn't
  see it, and the agent's Git Bash didn't. Without it, the site silently ships with no contact address. Read it with
  `powershell -NoProfile -c "[Environment]::GetEnvironmentVariable('CONTACT_EMAIL','User')"` and pass
  it to `site/generate.py` (or use `scripts/publish.sh`).
- Before building in the main checkout, copy any new raw cache files from your worktree
  (`pipeline/cache/raw/bdy-*` for boundaries) or let the pipeline download them.
- After `./deploy.sh ontario-schools` the old container answers for about 20 seconds. Check
  `/build.json` again before calling it a failure.
- The build rewrites `pipeline/report.md` (timestamps). Restore it afterwards so the main checkout stays clean.

### UI
- The header overflowed at 921–1000 px after the logo change. Below 1080 px the search box becomes a
  nav icon; below 820 px the nav becomes a menu.
- "Use my location" error 1 means the OS, browser or in-app browser blocked it as often as a real
  "no". The message offers the postal-code search instead.
- Long chart series are drawn twice (phone and wide); exactly one is visible, picked by chart width.

## Earnings and period badges (2026-12-10, audit step 6)

- Built: StatCan earnings tables as source `statcan_earnings`, earnings block on college and university pages,
  credential ladder in the After high school guide, period badges (I8 test), `kpi_page` record mechanism.
- Owner items: (1) OUGS site needs a form POST plus session, not read; (2) J5: KPI pages for brocku.ca and uottawa.ca
  are for a person to read (brief in docs/board-info-briefs/ps-kpi-pages.md); (3) done 2026-12-18: a second reader
  confirmed the college credential pairing; (4) OSAP publishes no date for its default rates; (5) plan docs on feat/audit-licences, status rows 6 and 7
  here may conflict on merge.

## Costs and the index (2026-12-10, audit step 7)

- Built: `pipeline/ps_tuition.py` (source `statcan_tuition`, `site/data/tuition.json`), "What it costs" (`#costs`) on every
  college and university page, tuition on the After high school guide, optional fee-page fields in `institutions.json`,
  index search box, filter chips and Near me. Tests: `pipeline/tests/test_ps_tuition.py`, the fee tests in
  `test_postsecondary.py`, `tests/e2e/ps-costs.spec.js`.
- Fee pages: 35 of 47 are filled, read by one agent and checked by a second on 2026-12-10, so they show. Seneca's domestic link is
  its ancillary-fee page (no tuition page was reachable); Niagara's only link is international; Georgian, Sault and St. Clair
  link a fee-schedule PDF that will need a new URL each year. **A person to read (sites refuse automated reading or have no
  general fee page):** Canadore, Conestoga, Confederation, George Brown, Humber, La Cité (bot walls or 403), Brock, Nipissing,
  uOttawa (403/402), Fleming and Lambton (program pages only), and U of T (campus pages only, no tri-campus page). Also the
  international pages for Mohawk (redirects to an apply page) and Trent (404).
- Owner items: (1) the 12 fee pages above, then a second reader; links appear only after that; (2) the "What changed in 2026" box (J4) and rent
  (G4, J6) are not built and have no placeholder; (3) a region filter on the index is deferred: there is no sourced region for
  an institution; (4) only 4 of 47 institutions have a sourced `language`, so the French chip is short until the rest are read;
  (5) the 2026/2027 tuition figures are preliminary: re-run `scripts/ps_statcan_members.py` each September.

## Enrolment trends and partner campuses (2026-12-10, audit step 8)

- Built: `campus_split`, `_campus_kpi_problems` and `_campus_kpi_view` in `pipeline/postsecondary.py`; `site/templates/_ps_trends.html`
  (macros), `site/static/js/ps-trends.js`, `charts.stacked_bar_chart`; each institution in `post-secondary.json` now has a `split`
  and each campus a `kpi` (null). Tests: the split and KPI tests in `pipeline/tests/test_postsecondary.py`, `tests/e2e/ps-trends.spec.js`.
- **Partner-campus KPIs (G5): 8 campuses at 5 colleges filled, read by one agent and checked by a second on 2026-12-10** (Cambrian
  York and Brampton, Georgian at ILAC, Loyalist in Toronto, Sault Brampton and Toronto, St. Clair's ACE Acumen Toronto and
  Mississauga). **Open for a person:** Canadore (the results page does not load for automated reading), Fanshawe and Humber
  (403; Humber's pages say it has no public-private partnership, so check whether IGS belongs in the list at all); Northern's
  Pures page exists but its table only renders in a browser; Niagara has a PCPP graduate page
  (https://www.niagaracollege.ca/pair/kpi-graduate-survey-nct/) not yet read. Algonquin, Fleming, Lambton, Mohawk and Sheridan
  publish college-wide figures only. St. Lawrence prints "Alpha College of Business & Technology" and "Canadian College", which
  do not match the Ministry's campus name ("Alpha International Academy"): a person to confirm before filling.
- Colleges with at least one year that is total only (Canadore, Northern, Georgian, St. Clair, Sault, Cambrian, Fleming, Humber, Mohawk, Sheridan) show
  the stacked chart where the file allows and "total only" elsewhere; the cause is a suppressed or non-adding campus count in the Ministry's file or
  a campus the records don't list. Not guessed.
- The Statistics Canada context line was fetched and confirmed (The Daily, 2026-10-01); nothing omitted.

## Guides (2026-12-10, audit step 9)

- Built: `pipeline/ps_apprenticeship.py` (source `statcan_rais`, tables 37-10-0219-01 and 37-10-0220-01, `site/data/apprenticeships.json`),
  "Apprenticeships in Ontario, 2024" (`#apprenticeships`) on the After high school guide, an ONTransfer link on every college and
  university page and the guide, a jump list on the guide. Tests: `pipeline/tests/test_ps_apprenticeship.py`,
  `tests/e2e/guides-step9.spec.js`.
- Open: (1) re-run the build each December when Statistics Canada releases the next RAIS year (the build stops if the two tables
  disagree on the year; update `year` in `STATCAN_RAIS_RESOURCES`); (2) the tables give no Red Seal split, so none is shown; (3) ONTransfer's
  licence is unchecked: link only; (4) H3 (Applying) and H5 (K-12 family guides) still wait for a person to read ontario.ca (J5, J10).
