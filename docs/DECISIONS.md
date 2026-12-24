# Decisions and departures from the brief

The brief ([idea.md](idea.md)) was treated as a strong starting point. These are the places this build differs, and why.

## Maps: MapLibre GL + OpenFreeMap instead of Leaflet + raster tiles
- **Why:** OpenFreeMap serves OpenStreetMap-based vector tiles with no key, no account and no usage caps, which fits a free public service better than the volunteer-run `tile.openstreetmap.org` (whose policy discourages heavy use). Vector tiles also look sharper and let school dots, postal areas and nearest-school areas sit on a quiet basemap.
- MapLibre is self-hosted (the CSP build, so no `blob:` script workers), lazy-loaded only when a map scrolls into view, and is the only front-end library. Tiles are the only third-party requests.

## Comparisons are medians of schools, plus official board figures where they exist
- The open data has no student-weighted board or provincial EQAO percentages for every assessment and year. Rather than invent them, each chart shows the **median school** in the board and in Ontario (same language), computed from the same Ministry file and labelled as such, with the number of schools.
- Where the Ministry publishes an **official** board figure (Grade 6 reading and the OSSLT in *School board achievements and progress*), it is shown separately and labelled "official".
- Data contract field names follow that honesty: `board_median` / `province_median` instead of `board_pct` / `province_pct`.

## Multi-year trends come from source #1, not the EQAO repository
- The Ministry publishes one *School information* file per year. Eight years (2017-18 to 2024-25) give six years of EQAO results without touching the EQAO repository (#3), whose republishing terms are still Phase 2.
- 2019-20 and 2020-21 files repeat 2018-19 results (no assessments during the pandemic); they are used for school details only. Grade 9 academic/applied (to 2018-19) and de-streamed Grade 9 math (2021-22 on) are never joined into one line.

## Board service areas (#6) are unavailable, so board areas are approximate
- The dataset is "under review" with no files. Approximate board areas are built by merging each board's nearest-school (Voronoi) cells within its system. They are labelled "Approximate school board area" and explained on the map, the board page and `/methodology/`. The census subdivision file (#8) was only needed for #6, so it is not downloaded.

## Statistics Canada's download site blocks automated clients
- `www12.statcan.gc.ca` serves a browser check to scripts. We don't bypass it. The census profile comes from Statistics Canada's own Census Profile API (`api.statcan.gc.ca`), and FSA outlines from Esri Canada's open republication of the same 2021 file (Statistics Canada Open Licence). The pipeline still tries the official URL first and records which one it used.

## Wrong source coordinates are corrected, visibly
- About 1 in 50 schools sat outside the postal area of their own postal code; dozens were more than 5 km away (for example a Kitchener school placed in Woodstock). When a school is more than 1 km outside its postal area, the pipeline looks up its street address with the Natural Resources Canada Geolocation Service and moves it **only if** that address lands inside the right postal area. Moved schools are listed in the report and say so on their page.
- A point can also be inside the right postal area and still be well away from the school (4 Ross Street, Smiths Falls, sat 1.7 km off). On 2026-12-15 every school's address was matched against Statistics Canada's National Address Register with the site's own address search (`node scripts/school-point-check.mjs`): 72 exact matches were more than 1 km from the Ministry's point. Each was asked of the Natural Resources Canada geolocator (one request every 2 seconds, the public street address only). The 39 where the geolocator placed the same address within 300 m of the register are recorded in `pipeline/school-points.json` and moved to the register's building point; their pages say so. The other 33 stay where the Ministry put them: two sources must agree before a school moves. A fix lapses, and the report says to drop it, when the Ministry's address changes or its point comes back within 300 m.

## The FSA check threshold
- The brief asked for postal-code FSA = polygon FSA for at least 98% of schools. The measured agreement is lower (see `pipeline/report.md`): schools within a few hundred metres of a boundary, rural schools that use a post-office postal code, new postal areas created since 2021, and a few postal-code errors in the source. The test therefore uses a calibrated floor (`FSA_MATCH_FLOOR` in `pipeline/tests/test_output.py`) that still catches real bugs, and every mismatch is listed in the report. **This is a known departure for the owner to accept or change.**

## Longer history and more measures (added after the first release)
- **EQAO 2016-17**: the Ministry's 2015-16 school file (sheet `SIF_1516Data_EQAO1617_EN`) is no longer listed on the dataset page but is still published on files.ontario.ca. Only its school details and EQAO columns are read (its student-context columns use different definitions). Its French-language rows use `S. R.` and `A/D`, the French forms of N/R and N/D. EQAO results now cover 2016-17 to 2024-25. Earlier school files were not found (the Internet Archive was offline when checked).
- **Class sizes, 2007-08 to 2025-26** from the Ministry's *Elementary class size* class lists. The lists name schools rather than numbering them, so classes are matched to schools by board and school name (including every name a school used since 2015-16); ambiguous or unmatched names are skipped and counted in the report. Before 2014-15 only primary classes were listed, so long trends use Grades 1–3 classes; averages are computed by this site and labelled as such.
- **Students by grade, 2017-18 to 2024-25** from *School enrolment by grade*.
- **Compare** now takes up to six schools and shows every published measure (EQAO for every year with the change over the period, enrolment, grades, class sizes, student context, area census, child care, nearby), with a share link, CSV download and print layout.

## Official attendance boundaries are shown before permission (#11)
- The brief allows official boundaries only under an open licence or with written permission. No Ontario board licenses them, but 7 boards publish current public map layers with no licence stated. On 2026-11-26 the owner chose to show those now and ask for permission after. Each is labelled "Official boundary from <board>, <month year>", credited, and described on `/methodology/` as shown while we ask and removed on request. Layers whose terms forbid reuse (Halton DSB, Lennox and Addington County, Grey County) and consultants' copies are not used. Status, permission log and the take-down steps: [attendance-boundaries.md](attendance-boundaries.md).

## Board finance is used without a stated licence (#17)
- The Ontario Data Catalogue lists the board financial statements with no licence. The owner chose to use them (spending per student by board), with the source and that fact on `/methodology/`.

## Child care
- The licensed child care file has addresses but no coordinates. Instead of geocoding 6,000 sites, the site shows child care **at the school's own address** (same postal code and street number — about 2,800 schools have one) and a count and list for the school's postal area.
- **In the building (2026-12-08).** A site counts as at the school when it has the same postal code and street number, **or** the same street number, street name and city (street words in one spelling: Street/St, North/N). Child care in a school often carries its own postal code, so the second rule finds 361 more schools (3,147 in all, December 2026 build). Both rules need the street number, so a centre elsewhere on the same street never matches; two schools sharing a building both show the site. The same match puts **EarlyON centres** in the building (424 schools). Licensed sites whose program options include before or after school are flagged as **before- and after-school care**; board-run programs that aren't licensed aren't in the file, so pages say to ask the school. Search and the Map filter on all three.
- **Board programs in the building (2026-12-08).** Special education classes and before- and after-school programs a
  board runs itself have no open dataset, so they are collected by hand from each board's own Special Education Plan
  or program page ([special-ed-sources.md](special-ed-sources.md)), one reader plus a second reader rechecking every
  row. They show in a separate card ("Board programs in this building") and on board pages. Special education classes
  are never program badges, search filters or Compare rows: a family can choose a school for French Immersion, but a
  child is *placed* in a special education class by the board's IPRC, so the page says that each time, with the board
  named as the source and the date checked. A board-run before/after program is care a family does choose, so it
  counts in the existing before/after filter (search, Map), the Compare row and the child care figure next to licensed
  sites (most board-run programs are on the licensed list too; 2 of 102 checked were not). A school missing from a board's list is never shown as having none (lists change every year), and boards
  that only describe classes board-wide get nothing on school pages. Treatment programs, support centres where
  pupils stay in a regular class, and Section 23 programs are left out.

## Extras added for parents
- Address search (placed in the browser from the National Address Register since 2026-12-15; the NRCan Geolocation Service only for what the register can't place, on explicit search only, rate-limited) and "Use my location" (never stored or sent).
- Student-context table with board and Ontario medians, enrolment back to 2011-12, nearest schools of the same level, board pages with official indicators, a province-wide map with filters, an installable web app manifest, light/dark themes, and CSV downloads with a `source_id` on every row.

## Hosting
- CapRover (Docker + nginx) instead of GitHub/Cloudflare Pages, because that is where the owner's other sites run. Public address: **ontarioschoolfinder.ca** (canonical URLs, sitemap and share links use it; `www` and `ontario-schools.behind7proxies.com` redirect to it once `scripts/connect-domain.sh` has run). The site is still a plain static folder and can move to any static host.
- The build context is one archive: CapRover's builder timed out ingesting ~16,000 loose files. Since 2026-11-27 it is
  `site.tar.xz`, not `.tar.gz`: with the French pages the gzip archive (316 MB) was refused by CapRover's upload
  limit (413), while xz finds the templates repeated across pages (55 MB). The Dockerfile unpacks it in a first stage
  with the image's own `xzcat`, so it doesn't rely on the build server having xz.

## Family pass (2026-11-26, PR #24)

### EQAO results are split at 2021-22 and never joined
- EQAO moved every assessment online in 2021-22, changed the test design (and, in mathematics, set new standards for the 2020 curriculum), began reporting fully participating students only, and **set new trendlines** that year; it gives 2018-19 results "only as reference points". The site used to draw one line from 2016-17 and say things like "Down 14 points since 2016-17".
- Now `pipeline/eras.py` assigns every row an era (`current` from 2021-22, `paper` before; Grade 9 academic/applied always `paper`). Charts, summary sentences, board medians and Compare's change row use the current era only; earlier results are in a separate "Earlier results (a different test, not comparable)" table. `eqao.csv` has an `era` column. The official numbers are unchanged.
- Summaries say a change compares **a different group of students**, not the same children's progress.

### Student experience from EQAO's questionnaire, latest year only
- EQAO publishes student questionnaire answers per school, board and province (counts and percentages, N/R when fewer than 10 students). We show a handful of questions (liking reading or math, seeing themselves as good at it, keeping at something difficult, feeling prepared for next year, working in a group), with EQAO's **exact wording read from its field-definitions workbook** each run; a reworded or removed question stops the pipeline.
- Denominator: EQAO's own (all fully participating students, including those who skipped the question), checked equal to the sum of answer counts for every school and board. Grades 3/6 use EQAO's published "Yes, I agree" percentage; Grade 9 and the OSSLT have five answers, so "agreed" = somewhat + strongly agree, counted from EQAO's numbers and labelled as such.
- Board and Ontario columns are EQAO's student-weighted figures, not medians of schools. Home-language and home-technology questions are left out (they describe families). One year only, so no trend can be misread; earlier years can be added where question wording and scale are unchanged.

### Class sizes: say why they're missing
- The Ministry's class lists name schools without numbers. When two schools with elementary grades in one board share a name (92 schools, e.g. both DSBN "Prince Philip Public School"s; a 9-12 school number is never a candidate for elementary classes, which resolved its 7-8 twin), a row can't be split, so neither school gets class sizes. Before, this showed as an empty section. Now every school has `class_size_status` (`reported`, `match_unresolved` with the other school, `not_listed`, `not_applicable`) and the page explains it. We don't split rows by grade mix or enrolment: that would be inference.

### Nearest-school areas only for neighbourhood schools
- Not drawn for 106 English-language elementary schools the Ministry lists as offering French Immersion but neither Core nor Extended French (Core French is required in Grades 4-8 of the regular English program, so these are Immersion schools families choose; DSBN confirms Prince Philip is one). Their pages explain why. Special-purpose schools were already left out.

### Licence status is computed and honest
- Each dataset has a `licence_status`: open, published without a licence (board finance), shown pending permission (board boundary layers), link-only, or unavailable. The methodology summary counts these instead of saying "all on open licences". Being publicly accessible isn't treated as permission.
- Files record the period they describe (`year`), any `release` status (preliminary), and a `historical` flag (the 2017 nutrition list), separately from the retrieval date. Boundary layers record the school year they say they are for (`effective`) apart from the GIS last-edit date.

### "Opened" is not a building's age
- 2,438 of 4,945 schools have the contact list's date 1969-09-01, its earliest date. Pages say "Open at this school number since 1969 or earlier" and explain it.

### Board information is collected by hand, board by board
- Registration, program entry, transfers, transportation, special education, accessibility, plans and involvement come from each board's own pages, summarised and dated in `site/board-info.json` (rules in `docs/board-info.md`). Started with DSB Niagara and Niagara Catholic; other boards show "Not yet collected" with a link. Records say whether something is a published rule, a case-by-case process, an approved decision, a proposal or a forecast. A board's own program list is shown next to the Ministry's and disagreements are visible ("Sources differ").
- Capacity: only the plan's own figures, labelled (on-the-ground capacity excludes portables; it is building space, not open seats). Portable counts weren't published in a form we could read reliably, so they're left out.

### Things deliberately not done
- No ordering of search results by EQAO or any outcome. Sort is best match, A to Z, or nearest (straight line).
- No runtime AI: "Questions to ask" are built from page facts by fixed rules.
- ~~No French-language interface yet~~: replaced on 2026-11-27, see "French version" below.

## French version (2026-11-27)

The owner asked for French "as best as you can, because it's better than nothing". So:
- **Whole site, not a partial toggle.** Every page, script and board record has French; a build fails no test when
  a string is missing but falls back to English and lists it in `site/i18n/missing-fr.txt` (0 at release).
- **Machine translation, labelled.** Every French page carries a notice that the French was machine-translated and
  not reviewed, links the same page in English, and says English is the reference. School, board and document
  names, numbers and codes stay as published. A glossary (`site/i18n/glossary-fr.md`) keeps Ontario's terms
  (OQRE, conseil scolaire, immersion en français, capacité réelle) the same everywhere.
- **Separate URLs** (`/fr/…`), with `hreflang` links and both languages in the sitemap, so search engines and
  shared links keep the language. Data files (`/data/…`) are shared; CSV downloads stay in English.
- **The switch** is two plain links (EN / FR) with `lang`, `hreflang` and `aria-current`, at least 44 px tall on
  touch screens, going to the same page in the other language. Modelled on UnionOps' language toggle.
- **Numbers follow the language**: 1 234, 45 %, 1 234 $ in French, so a French reader never reads "1,234" as a
  decimal.
- Cost: the built site grows from about 1.1 GB to 1.8 GB (school pages dominate).

## Every board's records, questionnaire history, refreshes (2026-11-26, PR #26)

- Board records moved to one file per board (`site/board-info/<board>.json`) so boards are added and refreshed
  on their own. Researchers (two boards each) wrote 62 more boards' files from the boards' own pages; a separate
  verifier re-read the pages behind every program, transportation, registration, dated and not-found record, and
  every finding was reviewed by hand before it was applied. Program lists are matched by hand to school numbers.
- Boards whose sites refuse automated reading are left uncollected ("not yet collected" with a link), never
  filled with "not published", and nothing was done to get past a bot filter. Where a single page couldn't be
  read, the record says "Couldn't check: ask the board" (`unchecked`), not "Not published".
- Walking-distance tables show the distance only; boards word the threshold differently ("more than" vs "or
  more"), so the summary carries each board's wording. A 0 km kindergarten distance is written as "eligible at
  any distance within the boundary", not as a table row.
- French Immersion entry can be several grades (early and middle Immersion) or kindergarten; Compare and the
  questions to ask list every entry point.
- Broken board websites from the Ministry's list (a dead domain, a parked domain, one redirecting to an
  unrelated blog) are replaced in `sources.BOARD_WEBSITE_FIXES`, each with its reason.
- EQAO questionnaire: earlier years (2022-23 to 2024-25) are shown only where the question's wording and answers
  are identical to the latest year's, checked every run; each year is a different group of students. 2021-22 is
  left out, as EQAO says its files differ from its results.
- `pipeline.build --refresh` asks each publisher whether its file changed (ETag / Last-Modified) instead of
  downloading everything again; an error or a block page never replaces good data.
- Not done, with reasons in HANDOFF.md: school capacity (no open data), achievement-plan figures (linked
  instead), child-care inspections (dataset still under review), a French interface (needs a reviewed
  translation), DSBN's out-of-area rule (needs DSBN).

## Reach, board tools and the private school directory (2026-11-28)

Plan and status: [plans/reach-boards-experience.md](plans/reach-boards-experience.md). Research behind it:
[research-2026-11-28.md](research-2026-11-28.md).

- **Student experience** is one line per question with marks on a 0-100 track (owner chose tracks over bars).
  Wording, each year and every answer sit behind a tap; nothing was removed.
- **City and town pages** group schools by the city in their mailing address, because that is the name families
  search by (Scarborough, Wallaceburg). Spellings that differ only in punctuation are one place. A page lists
  schools whose *address* is there and says an address is not an attendance boundary.
- **Schools like this one** (`site/similar.py`): same level and language, closest on enrolment and the Ministry's
  student-population measures. Results are never an input, the list is A to Z, no score is shown, and a school
  with too little published or no close match gets no list. It is a starting point for a fair comparison.
- **Board tables** open A to Z and can be sorted by any column; missing figures always sort last. They are a tool
  for board staff, not a ranking, and the page says so. "Space in the board's buildings" states how many
  schools it covers and that capacity is the board plan's figure, not open seats.
- **Guides**: only what rests on sources that were read. EQAO's wording is paraphrased. Three guides that need
  Ministry pages (which refuse automated reading) wait for a person to confirm each statement.
- **Private schools are a directory, kept apart** (owner: add them if worth it). The Ministry publishes a list
  (name, address, level, diploma credits) but no results, enrolment or class sizes, and private schools don't
  have to write the Grade 3, 6 and 9 assessments. So: a plain page each, their own labelled section on city and
  postal-area pages, their own index. They are not in the search index, Compare, medians or any figure, and every
  page says the Ministry doesn't fund, license, accredit or oversee them. Principal names, emails and fax numbers
  in the list are not shown. Websites are shown only if a check finds them working. Addresses are placed on the map only when one of the geocoder's answers is the street address itself (not the middle of the street or a named place nearby), on the street asked (same house number, street name, type and direction), and inside the school's own postal area; otherwise there is no map point. The first live version (2026-11-28) accepted 210 approximate answers; they were removed the next day. Until 2026-12-09 only the geocoder's first answer was read and its street was not checked: 61 private school pins came from an answer on a street the address doesn't name, at least 27 of them plainly another street or house number in the right postal area ("314 Ninth Street West" at 314 8th Street West). Reading every answer put 11 of them on their own street and placed 18 schools that had no pin; the other 50 have no pin now, and pipeline/report.md says why for each (pipeline/geocoding.py). Some of those 50 are probably in the right place under a misspelt address ("Southline Avernue"); a pin still needs the geocoder to confirm the street. Provincial schools placed by the geocoder were all on their own street.
- **Closures, building condition, approved capital projects**: no provincial open data, so nothing is shown and
  nothing is implied. Capacity stays what each board's own plan says.
- **IndexNow**: `scripts/publish.sh` waits for the live site to show the new build, then tells IndexNow engines
  about new pages. The key is public by design.
- **Share pictures** (owner asked, 2026-11-28): a school, board or city link shows its own name in the preview.
  The card carries a name and where it is (town, board, grades), never a result: a number in a preview reads as
  a score and goes stale. Schools use one picture for both languages (the text is the same); boards and cities
  have one per language. Private school pages, guides and the rest keep the site-wide picture. There is no
  server to draw on demand, so the cards are files, kept small (32 colours, about 15 KB each).

## AP and IB tags (2026-12-03)

A teacher at an English Catholic board asked for Advanced Placement tags ("a huge selling point"), noting that AP
results are not published the same way everywhere. Owner chose AP, IB, a guide page and boards' own lists.

- **Offering, never results.** A tag says a school has the program. No AP or IB exam result is shown: the College
  Board and the IB publish none by Ontario school, and boards report theirs differently. Every AP card says so.
- **AP comes from the College Board's AP Course Ledger**, the only list that covers every system (public,
  Catholic, French-language, private). It has no download for the public and no reuse licence, so it is read in a
  browser like a person would (Canada, Ontario; every result page, every school's course list) and only the facts
  are kept: which school has which authorized course, this year and last. Stored as a dated snapshot,
  `pipeline/programs/ap-ledger-<year>.json`. Licence status `facts-only`.
- **IB comes from the IB Schools of Ontario member table** (programme flags and street addresses). ibo.org refuses
  automated reading, so it is not used. CECCE and CEPEO belong to IB Schools of Ontario as whole boards, so their
  individual IB schools are not on that list; their own lists (if published) fill the gap.
- **Matching is by street address first** (civic number plus street name, then postal code), then name in the same
  city, because both lists write school names their own way ("St." / "Saint", "CSS" / "Catholic Secondary School",
  French abbreviations). A row that matches two schools or none is reported in `pipeline/report.md`, never guessed,
  and fixed by hand in `pipeline/programs/overrides.json` with a reason. A secondary program never lands on an
  elementary-only school.
- **Courses not yet renewed are shown apart.** The Ledger fills in through the school year (on 2026-12-03, 71 of
  156 Ontario schools had courses authorized last year but not yet for 2026-27). The badge counts this year's
  authorized courses; the school page lists last year's others as "not yet listed for this year: ask the school".
- **Boards' own lists are a second source**, shown the same way as French Immersion: both named, and "Sources
  differ" when only the board lists a school. A school listed only for "AP Prep" (Grades 9-10) or AP exam
  self-study is not an AP school.
- **Grade 7-8 records get the IB Middle Years tag too (owner: for parity).** French-language collèges run
  Grades 7 to 12, and the Ministry lists the Grades 7-8 part under its own number. When the board's page says the
  Middle Years starts in Grade 7, both numbers are listed, so a family looking at the Grade 7-8 record sees what an
  English elementary Middle Years school shows. The IB Schools of Ontario list alone isn't enough: it doesn't say which grades.
- **No tags without a consolidated source.** Gifted, arts, elite athlete, STEM, Indigenous-focused, Montessori and
  Cambridge programs were considered: no province-wide list exists, so they are not tagged.

## First Nation schools, a fifth system (2026-12-03)

Method, rules and how to refresh, correct, take down or add a school: [first-nation.md](first-nation.md).

- **A system of their own, not private schools.** 53 First Nation schools had been listed as private schools ("not
  publicly funded") because the Ministry registers them on its private school list. They are run by First Nations,
  their education authorities or the federal government, and funded mainly by the federal government. They now have
  school pages like any provincial school (owner: "so they don't feel second class"), plus the schools in O. Reg.
  261/19 Table 1: 75 in all.
- **Consent (owner's 1A):** schools on a government list are listed now and each authority is notified at launch;
  a hand-found school is listed only after a yes; anything comes down the same day on request.
- **No results from anywhere (3C):** EQAO has none of these schools, and results belong to the community (OCAP®).
  Nothing is estimated or borrowed; they are never in a median, similar-schools list, nearest-school area or board
  area. Authorities can send results to show as sent.
- **No pin until two readers agree (4B):** otherwise the reserve outline or, in a town, the postal area, with
  distances labelled by where they're measured from. 3 pins on 2026-12-03.
- **Counts are split:** "<provincial> + <N> First Nation" everywhere; provincial numbers didn't change
  (`scripts/diff_provincial.py`).

## Colleges and universities: audit (2026-12-09)

An outside audit of the Ontario Tech page proposed eight workstreams. Each claim was checked against the files and
pages themselves before anything was built (owner's request: implement what checks out).

- **Done.** Ontario Tech's downtown Oshawa location (its own pages, second-read; the Ministry counts its students
  with the North Oshawa location, so it is marked "counted with" and never double-counted). Legal names that differ
  from the brand (UOIT, Western, Queen's, OCAD U, NOSM U), each from the statute or the institution's page, and
  former names in search (UOIT, Ryerson). Language of instruction for 13 more universities, each from a page that
  states it. From files already read: field of study, level, gender, mother tongue and citizenship (university
  enrolment file); Repayment Assistance Plan usage and 2021-2022 years, and rates by program or program area (OSAP; the college sheet's French names arrive as UTF-8 read as code page 850 and are repaired, or the build stops). New, all
  Statistics Canada Open Licence: full-time and part-time students (37-10-0277-01), credentials awarded by level and
  STEM/BHASE (37-10-0233-01), and universities' full-time teaching staff (37-10-0108-01), read as filtered CSVs (the
  full enrolment table is 921 MB). The page now says where university graduation rates are, instead of "no data".
- **Found on the way: the Ministry's university count is full-time.** Its file says "fall term headcount", but at 22
  of 23 universities it is within 1% of Statistics Canada's full-time count (37-10-0277-01) and 7-40% below the
  full-time and part-time total (NOSM is 1.3% off because its Ministry total is a minimum). The campus table already
  said "full-time students"; methodology now says the count tracks the full-time figure, each page notes it where
  the two agree, and a built-data test keeps the claim true. Asking the Ministry would settle the definition.
- **Not done: the audit's claim was wrong or the source isn't open.**
  - *SMA graduation rate, earnings, experiential learning:* the dataset is under Ontario.ca's terms of use, not the
    Open Government Licence; it has graduation rates for 2016-17 to 2018-19 only, and no values for earnings or
    experiential learning. Linked, not copied (same rule as before).
  - *OUGS program-related employment and discipline rows:* the open workbook has them for Ontario as a whole only.
  - *Average OSAP debt by institution:* the open file is by sector only (to 2012-13).
  - *IRCC DLI numbers and PGWP eligibility:* a canada.ca web page under its terms (non-commercial reproduction), no
    open dataset; linked from each page.
  - *Ontario Tech's language of instruction:* none of its pages states it (see HANDOFF).
  - *Facility data from the energy file:* Ontario Tech's buildings are filed under "Durham College & University of
    Ontario Institute of Technology", so per-university floor area would mislead.
  - *Operating and capital grants:* open files stop at 2012-13 and 2015-16.
- **Ready next steps (not in this pass; probes in `scripts/ps_t3010.py` and `scripts/ps_orf.py`).** CRA T3010 charity returns (open, OGL – Canada; every university files one,
  BNs found) need plausibility gates first: Algoma reports receipted gifts of about $259M against $304M revenue,
  UOF's federal and provincial lines look swapped, and Windsor's 2024 and 2025 lines are identical. Ontario Research
  Fund awards (OGL, per project, lead institution). K-12 items from the audit not yet on school pages: secondary
  course enrolment, facility condition, Statistics Canada's Proximity Measures and deprivation index.

## Postsecondary discovery (2026-12-15)

The owner approved the [postsecondary roadmap](plans/postsecondary-explorer-2026-12-15.md). This updates three parts of earlier decisions.

- A later separate view may place up to three visitor-selected institutions or approvals side by side in selection order. Only compatible measures may appear. Keep scores, rankings, suggested winners and mixed school comparisons out. The first release provides saving and printing only.
- Indigenous Institutes and career colleges may have their own directories and reporting populations. Neither changes the public college count. Other new sectors still need a decision.
- Pursue authorized feeds for delivery and admissions when the partners, terms and update process are known. This release involves no external outreach. Link to official resources while data rights or coverage remain uncertain.

For Tiers 0–2 the Ministry workbook establishes an approval at a college. An institution, a campus, an approval and a current intake are different facts. Do not infer program availability, professional recognition, fees or teaching language from a nearby campus or a CIP code. A vanished approval retains its URL and last-listed date. School Compare and the school shortlist remain independent.

## Colleges and universities (2026-12-08)

Method, files and the yearly refresh: [post-secondary.md](post-secondary.md).

- **Worth adding, kept narrow.** Families of high school students ask "where does this lead, and what's near
  us?". Open Ontario data gives an official list of every public college and university and its campuses and a
  few honest figures for each; about 47 institutions, so under 100 new pages in both languages.
- **Who (owner):** publicly assisted colleges and universities only. Indigenous Institutes, private career colleges
  and boards' adult and continuing education are deferred; their public lists exist, so each is a ready next step.
- **Figures (owner): the open files plus OSAP default rates.** Enrolment, college KPIs and graduation rate and the
  Ontario University Graduate Survey are Open Government Licence – Ontario. OSAP's default rates are published with
  no licence stated; they are shown with the owner's approval and labelled "no licence stated", like board finance.
- **Not shown:** program lists (ontariocolleges.ca's terms forbid reuse; OUInfo refuses automated reading),
  tuition, admission averages and university graduation rates (CUDO is "All Rights Reserved"; the Ministry's
  graduation-rate dataset is empty), SMA3 metrics (Ontario.ca terms, frozen at 2021). Each page says what isn't
  published openly.
- **Never ranked, never in a school figure.** A to Z list, each figure beside the Ontario figure from the same file,
  no Compare. The nearest campuses are kept in `post-secondary.json`, not on school records, so no provincial
  number changed (`scripts/diff_provincial.py`).
- **Bridges (owner): all four.** Nearest college and university campus on every high school page (First Nation
  schools too, measured from the same point as their nearby list); adults' highest certificate on postal-area
  pages; a question about dual credit, co-op, OYAP and SHSM sign-up for high schools; an "After high school"
  guide.
- **The "After high school" guide shows Ontario and its five regions only.** The Ministry's open "Transitions to
  postsecondary education" file (Open Government Licence – Ontario) gives, for each Grade 9 class, the share who
  entered university, college, an apprenticeship or other postsecondary education (an OSAP record) within 7
  years. It is never shown for a school or board and never used to compare schools. Statements about
  ontariocolleges.ca, OUAC, OSAP, dual credit and OYAP rest on pages that refuse automated reading, so the guide
  links to them or asks the school, and the one descriptive sentence is held for a person to confirm (HANDOFF).
- **Addresses by hand.** No open file gives campus addresses for every campus. 34 came from named buildings in the
  broader public sector energy file and 112 from institutions' own pages, each re-read by a second reader; 53
  campuses (online, unclear, partner sites with no confirmed building) have none and no pin.

## Site-wide audit, step 1: large screens and source boxes (2026-12-10)

Plan and item list: [plans/site-audit-2026-12.md](plans/site-audit-2026-12.md); the audit itself:
[plans/audit-2026-12-10.md](plans/audit-2026-12-10.md).

- **Section tabs fit or wrap, never hide.** Five school-page tabs got shorter names (Experience, Classes, Similar,
  Plans, Questions; on How it works: Experience, Missing, Students). From 1,200 px the strip wraps instead of
  scrolling with no scrollbar; below that it scrolls with fade edges and arrow buttons that show only while there
  is more past an edge. The left-rail contents list for very wide screens waits for step 11 (with the wider grid).
- **Sources sit in a closed box with a one-line summary** ("Sources: 44 public files from 3 publishers ·
  downloaded …"). Inside: the publisher, licence and download date once per publisher; one line per dataset
  (title, period, short year links such as 11–12); EQAO's grade-by-year files as a small grid. Any link to a row
  (`#src-…`), or an address that already points at one, opens the box first (`revealHash` in `app.js`), so no
  link lands on a hidden row. On the Prince Philip page the box is 385 px closed and 620 px open at 1,920 px
  (it was 1,160–1,227 px); the audit's "about 450 px open" was not reached without dropping the year links,
  which every chart's footnote relies on.
- **The college and university licence heading is short** ("Facts from each institution’s own pages"), with
  the long explanation on a small line under it (`LICENCE_SHORT` in `site/generate.py`).
- **Maps show a spinner, not "Map loads with JavaScript."** The sentence is for browsers with scripts off
  (`@media (scripting: enabled)`); an error message from `maps.js` (`.map-msg`) still shows.
- **Text keeps to about 75 characters a line** in notes and footnotes (the box stays full width), and a distance
  never splits from "km" (a no-break space added to every page at render time), a school year never at its hyphen.
- Checks: `tests/e2e/large-screens.spec.js` (I1–I5) at 1,920 and 2,560 px.

## Site-wide audit, step 2: data fixes (2026-12-10)

- **Postal-area density is calculated, and says so.** Statistics Canada's Census Profile API returns no land area
  or density for FSAs (characteristics 6 and 7 come back empty), which is why every FSA page showed "— per km²".
  The land area comes from the 2021 FSA boundary file's `LANDAREA` field (the Esri mirror of `lfsa000b21a`,
  attributes only, cached as `fsa-landarea-2021.mirror.json`); density is population ÷ that area, labelled
  "calculated by this site" on the page and in the census table. A missing area hides the line instead of
  showing a dash. A non-positive area stops the build (`SchemaChanged`).
- **"Source match unresolved" is now plain words** (92 schools): "Not shown: two schools in this board share
  this name in the Ministry’s class-size file, so their rows can’t be told apart." Nothing is guessed.
- **Program schools are named as such.** The 106 English schools listed with French Immersion but neither Core
  nor Extended French (the rule that already leaves them without a nearest-school area) are "Program school
  (French Immersion), most likely" in Compare, and Schools like this one now matches them only with each other
  (`site/similar.py` groups by level, language and this flag), with a note saying so.
- **Two board figures, two names.** "Median school in the board" (the middle school among the board's schools
  with a result) and "All students in the board (official)" (the board's own result, counting every student),
  explained once under the chart legend. The paper-era table and chart titles use the same name.
- **"In the Ministry’s list since"** replaces "Open at this school number since", and the year shows only when
  the date is after 1969-09-01. About half of all schools carry that earliest date, which tells families
  nothing; it now reads as no date, in Compare too (the row's note says a blank can mean 1969).
- **Names typed in capitals.** 26 private school names on the Ministry's list are in capitals. They are shown in
  title case (`site/display.py`), keeping short words that are likely acronyms (CLSF, CLCI, ILAC, GEN) and
  leaving one-word names (ADRABA, CVS, OVS, TFS) alone because we can't tell; the school's page says how the
  list spells it. Place names the source spells differently from the place itself are in
  `site/place-overrides.json`, each with a reason (Niagara-on-the-Lake; "Huron Park, Ontario"). Display only:
  data files and downloads keep the source's text.
- **Phone fix to step 1.** The Sources box spilled 2 px past a 390 px screen (its grid column took the width of
  the widest row); the column is now `minmax(0, 1fr)`. A state badge inside a note may wrap, since the class-size
  one is now a short sentence.
- Checks: `tests/e2e/data-fixes.spec.js` (I6 and one check per fix), `pipeline/tests/test_display.py`.

## Site-wide audit, step 3: licences (2026-12-10)

Full rules and the permission log: [permissions.md](permissions.md).

- **New licence statuses** (`LICENCE_STATUS` in `pipeline/sources.py`): `crown-ontario-nc`, `crown-canada-nc`,
  `legal-material`, `licensed-agreement`, `permission-granted`. A file can carry its own licence, over its dataset's.
- **OSAP rates are Crown material for non-commercial use**, not "no licence stated, used with the owner's approval":
  ontario.ca's copyright terms let anyone reproduce them for non-commercial purposes, unchanged and credited. The 2021
  files link the OGL and stay open. The "default or the plan, either one" rate was checked: it is OSAP's own published
  column, not calculated here, so it needs no "calculated by this site" label. The credit line reads "© King's
  Printer for Ontario" without a year, because the files don't state their publication year and the site doesn't
  guess one.
- **No non-commercial figure in a download.** None was there; now the generator refuses to build if a crown-* or
  licensed-agreement source reaches a CSV (`download_licences`), a test checks the same (I7), and the Data page says
  what each file is made from.
- **SMA dataset (E3, owner item J3 done):** its catalogue record names "Ontario.ca Terms of Use" (`ontario.ca-tou`,
  read through the data.ontario.ca CKAN API, not a page that refuses automated reading), not the permissive Ontario
  Open Data Terms of Use v1.0. It stays linked, not used, now marked `crown-ontario-nc`.
- **O. Reg. 261/19** is `legal-material` (it was marked open).
- **The site says it is non-commercial** on About. Whether a free site with an optional donation link counts as
  non-commercial, and whether showing a figure beside the Ontario figure is "no change", is the email to Publications
  Ontario drafted in permissions.md (owner item J2). **Not a lawyer:** this reads the publishers' terms as of
  10 December 2026; the written reply is what to rely on.
- Checks: `tests/e2e/licences.spec.js`, `test_no_non_commercial_figure_in_an_open_download`.

## Parent and administrator features (2026-12-10, audit step 10)

- **Hand-collected facts stay hidden until a second reader.** Key dates, the school council link and bell times are data files with the second_reader / checked_by field empty; the generator shows them only once it is filled. Pytest covers the gate (test_families_tools.py). The first set (DSBN and Niagara Catholic key dates, the DSBN school council link, Niagara Catholic bell times) was second-read on 2026-12-10 by a separate agent against the boards' own pages, .ics files and PDF (13 of 13 items, 59 of 59 rows) and now shows.
- **Postal code search.** A full code (A1A 1A1, any case) offers Search near; only after the click is the typed code sent to the NRCan geolocator already disclosed on About. The service puts a postal code at the centre of its postal area, so the page says distances are approximate. Board-published areas are tested in the browser against /data/official-areas.json (rounded to 5 decimals, about 1 MB); the card is marked approximate for a postal code and keeps the pending-permission wording. Sort is distance only.
- **No rankings anywhere in the new pages.** Shortlist is in the order added (or A to Z), Compare empty state lists near schools by distance, similar schools reuse the page's own peer list (three or more).
- **Glossary wording is the site's own.** Definitions were taken from existing pages, nothing invented. The StatCan LIM-AT dictionary page refused automated reading (403 security check), so it was not used and not worked around. Abbreviations are linked by a post-process of the rendered school page (first plain-text mention only), so catalogue strings and French stay untouched.
- **Header.** Boards, Cities, Areas and Guides moved under one Browse menu (a details element, works without JavaScript). Compare stays a top-level link.
- **Corrections.** The form builds a mailto in the browser with a structured body (English field names so one inbox reads alike); GitHub stays an option. Nothing is stored.
- **Shortlist and viewed schools** live in localStorage only (osf-shortlist up to 50, osf-viewed up to 8). About lists them.
- **Tests changed because wording changed:** see the PR body.

## Site-wide audit, step 11 (part 1): How it works, notes, wide tables (2026-12-10)

- **How it works is one closed section per topic** (Principles stays open). Each section is a `<details>` with the
  heading in its summary and the old anchor on the box, so the tab strip and any `#eqao`-style link open it
  (`revealHash` in `app.js`); without JavaScript a reader opens it by hand. At 1,920 px the page went from 21,067 px
  to about 5,300 px closed (about 15,900 px with everything open); the audit's target was under 9,000.
- **Sources and licences are cards grouped by licence status**, one closed box per status with the "At a glance"
  counts as chips that link to each box (no script needed). Each card keeps its `#dataset-<key>` anchor; the long
  description and file list sit behind "Details".
- **EQAO's own statements** are a bulleted list, not a run of links in a sentence.
- **The private and First Nation notes** are three labelled lines (What's here / What's not / Why). The private
  note's AP and IB paragraph became a link inside "What's here" (the AP/IB guide already has the private list).
  Heights at 1,920 px: 325 → 224 px and 250 → under 240 px.
- **Student-experience rows** get a wider label column once the card is 540 px or wider (A13), and an opened
  "Show the numbers" table on a college or university page takes the full row (A14).
- **Still to do in step 11** (after step 10, which edits the same school and board templates): the wider grid and
  left-rail contents list from 1,800 px (A1 step 4, A10), one list instead of two on board pages and the collapsed
  school-page sections (A11, D8).
- Checks: `tests/e2e/long-pages.spec.js`.


## Site-wide audit, step 11 (part 2): school and board pages, very wide screens (2026-12-10)

- **School pages: About the students, Learning supports and Plans are closed `<details>`** with a one-line summary
  each; the box keeps the section's id, so the tab strip and `#students`-style links open it (`revealHash`). About the
  students leads with its caveat in the summary ("context, not a measure of quality"), so the special education,
  gifted and low-income figures are one click away rather than the first thing on the screen (D8). Prince Philip at
  1,920 px: 12,442 → about 10,200 px.
- **Board pages list their schools once.** The A to Z list stays; the sortable table, its CSV and the board-staff
  note sit behind "Show the table" (`details#table`, so the tab and old `#table` links open it). The "Space in the
  board's buildings" summary stays visible.
- **From 1,760 px the tab strip becomes a contents rail** in the left margin (fixed, right-aligned to the content,
  active section marked), and data pages (school, board, Compare, How it works, colleges and universities) widen to
  `min(1,480 px, 100vw − 440 px)` (every page since 2026-12-19, see "One page width" below) so the rail always has
  220 px (A1 step 4, A10). Prose keeps its measure. Chosen over 1,600 px because at 1,600 the margin beside a
  1,320 px page is 140 px, too narrow for the labels.
- Checks: `tests/e2e/long-pages-2.spec.js` (rail clear of content and unclipped at 1,760, 1,920 and 2,560 px; folded
  sections open from links; table box opens from its tab).

## One page width, and the section menu stops above the footer (2026-12-19)

- **Every page, its header and its footer share one column.** Since step 11 of the site-wide audit, five kinds of page
  grew to 1,480 px from a 1,760 px window while the others stayed at 1,320 px. The header and footer use the same
  column, so the logo and footer moved 80 px between pages. `--wrap` is now set once, in `:root`: 1,320 px, growing to
  1,480 px. Chosen over 1,320 px everywhere because school, board and comparison tables use the room. Running text
  keeps its own limit, so lines don't get longer.
- **Nothing else may move the column.** The scrollbar always shows, because pages too short to scroll sat about 7 px
  to the right. The "page not found" page keeps the side margins it had lost. The map still fills the window; its
  header and footer use the column.
- **The section menu ends with the page.** It was fixed to the window, so it lay over the footer. It now sits in a
  column as tall as the page's content and sticks inside it.
- Checks: `tests/e2e/large-screens.spec.js` (one column on every kind of page, in both languages, with a real
  scrollbar; `--wrap` set once) and `tests/e2e/long-pages-2.spec.js` (the menu and the footer).

## Figures sit under their headings (2026-12-19)
- City pages showed the counts left of "Elementary" and "Secondary": the rule that right-aligns them named `.glance`, a class no page has. A measurement of 4,980 tables found the same kind of fault in five more places: walking distances and data coverage (small tables), tuition, sortable tables, the job projection condition, and rows that stack on a phone.
- **Sortable headings:** the button fills its cell and takes the cells' own side padding from `--cell-l` and `--cell-r`, which are set beside each padding rule. Change them together. The sort arrow sits beside the label, so sorting doesn't lift one heading above the others.
- **Stacked rows on a phone:** the row has the side padding and its cells have none, every line is left-aligned, and rows aren't banded, because the band would stripe the cells. A new stacked table needs its class added to that one rule.
- **Charts:** opening "Show the numbers" widens the card, so the chart stops at 680 px. Before, its labels grew to 32 px and the last one ran past the card.
- `tests/e2e/ui-tables.spec.js` measures the text in 11 kinds of page, in both languages and at two widths. A check of `text-align` alone would have missed the padding faults.

## Site-wide audit, step 4: college programs (2026-12-10)

Plan: [plans/audit-2026-12-10.md](plans/audit-2026-12-10.md) §F (F3, F5, F6 and the bridge). Data half (F2) landed
earlier: `pipeline/college_programs.py`, `site/data/college-programs.json`.

- **Approved is not offered.** The Ministry's file lists what each college may offer. It has no campus, intake,
  delivery or student count, so each college page and the search page say so, in fixed wording ("Programs the
  Ministry has approved for this college (list of November 2026). Check the college's own site for current intakes,
  campus, delivery and admission requirements."), and link the college's own site. Nothing is said to be "offered".
- **The seven programs with MTCU code NA are kept.** They are real credit programs the Ministry has not given a
  code yet; only rows with no credential (basic skills, non-credit) are left out of every student-facing list.
  Nothing is joined on the missing code.
- **No join to OSAP by program (spec F4).** The OSAP by-program sheets carry program names, not MTCU codes, so a
  join would be a match on names: inference. Not built. Program standards link-outs (ontario.ca refuses automated
  reading) are not built either.
- **No program-level links to ontariocolleges.ca.** Its terms forbid reuse. The Programs section links only the
  college's own website (a test asserts no `ontariocolleges.ca` link inside it).
- **Field mix is a share of approved programs, never of students.** Counts and percent of the college's approved
  credit programs by 2-digit CIP family, listed A to Z by family title (never by size, so it can't read as a
  ranking). The official series titles are Statistics Canada's CIP Canada 2021, Version 1.0 classification structure
  (the CSV files on statcan.gc.ca, English and French, Statistics Canada Open Licence), a source of its own
  (`statcan-cip-2021`, `pipeline/cip_titles.py`); no title is inferred from the programs. The Ministry's file uses
  series (46 Construction trades, 47 Mechanic and repair technologies, 48 Precision production, 21, 28) that the
  table-metadata titles already in `ps_detail.CIP_SERIES` (universities) do not have, so the college block reads
  the classification file instead. A series in the program list with no official title stops the build (the first
  build did stop, on 21, 28, 46, 47 and 48). The page links both sources (`#src-college-programs`, `#src-statcan-cip-2021`).
- **Program search: region filter is by college.** A program row has no campus, so filtering by city or region
  would imply where it is taught. The filter is the college (24 of them); credential is the other filter.
  Sorts: A to Z and Nearest only (a test asserts the option list exactly). Nearest measures a straight line from
  the browser's own location (never stored or sent) to the college's closest campus pin; a college with no
  pin yet comes last. "Nearest to a chosen high school" is not built.
- **Programs show in each credential group, collapsed.** A `<details>` per credential with a count in its summary;
  the first is open. The titles stay in the page for search engines and Ctrl-F.
- **French:** credential and field labels use the Ministry's French columns; the program title (APS Title) is English
  only and shown as published. Strings are machine translated and unreviewed.

## Site-wide audit, step 6: earnings and period badges (2026-12-10)

- **G2 table: StatCan 37-10-0281-01 (2 years after) and 37-10-0285-01 (10 years after).** They carry the CIP series
  (the 2-digit field families the college program list already uses), so a college's three largest families join
  without inference on names, and each gives the latest graduating class at its follow-up (2022 and 2014). The STEM/BHASE
  tables don't join to the program list. Ontario, all genders, ages 15-64, Canadian and international students,
  graduates reporting employment income, median, 2024 constant dollars.
- **Always labelled "All Ontario graduates in this field, not this institution's".** One line per family, three per
  page. A suppressed cell (x, .., F) shows "Statistics Canada does not publish this figure", never a guess.
- **Credential pairing for colleges is this site's inference** (certificate to 3, diploma and advanced diploma to 4,
  graduate certificate to 5, bachelor's to 7, master's to 11), so the block says "Calculated by this site" and the
  pairing is a HANDOFF item for a second reader. Universities use qualification 7 (undergraduate degree).
- **Period badge on every outcome figure** ("graduates of {year}, published {month year}"), tested (I8) by a
  `data-outcome` attribute. OUGS adds "graduated during the pandemic" for the 2020/2021 classes. OSAP states no
  publication date, so its badge says that and gives the date the file was saved. College enrolment has no 2025-26 on CKAN.
- **G1: graduation rate only from a record with a second reader** (`kpi_page`, checked_by different from read_by).
  None exist yet. The OUGS site answers a plain request but needs a JSF form POST and a session to reach data: not
  scraped, recorded as an owner item. Brief: docs/board-info-briefs/ps-kpi-pages.md.

## Site-wide audit, step 7: costs and the colleges and universities index (2026-12-10)

Plan: [plans/audit-2026-12-10.md](plans/audit-2026-12-10.md) §G3, H1, H2. Rent (G4) and the "What changed in 2026" box wait for the
owner (J4, J6) and have no placeholder on any page.

- **G3 tuition: Ontario averages only, never mapped onto an institution.** `pipeline/ps_tuition.py` reads Statistics Canada's
  Tuition and Living Accommodation Costs tables for Ontario, latest academic year, current dollars as published: 37-10-0045-01
  (the four overall averages) and 37-10-0003-01 to -0006-01 (the same four by field of study). Checked in each table's
  getCubeMetadata: dimensions are Geography and Field of study (or Level of study) only; the by-field tables carry no
  program-level or institution-level cut. The "Total, field of study" row of each by-field table must equal the matching level
  in -0045 (the build stops, `SchemaChanged`, when they disagree), every member's name is checked, and the unit must be current
  dollars. Suppressed or unpublished cells are None with the reason (Medicine, graduate, is one), never 0.
- **Always "Ontario average, degree programs, {year}".** The 2026/2027 figures are Statistics Canada's own "preliminary"
  (table footnote), weighted with 2023/24 enrolment, before financial aid and tax credits, and the graduate averages leave out
  regular and executive MBA programs: all said on the page. `sources.TUITION_PRELIMINARY` names the preliminary year, so the
  label drops by itself when the table moves on; `scripts/ps_statcan_members.py` now checks the tuition tables too.
- **Colleges get one plain sentence**: these averages are for degree programs, most college programs are diplomas and
  certificates, so the college's own fee page is the place to check. No tuition field is matched to a college's programs
  (that would be inference). The by-field table (undergraduate, Canadian and international) is on the After high school guide
  only, in Statistics Canada's order and never by amount, inside a collapsed table.
- **Fee page links (H1): 35 of 47 filled and second-read on 2026-12-10; the other 12 wait for a person (HANDOFF).** `fees_url`, `fees_intl_url`, `fees_read`, `fees_read_by`,
  `fees_checked_by`, `fees_checked_on` in `site/post-secondary/institutions.json`, validated on every build. `fees_read_by` is
  an addition to the planned fields: "checked by someone other than the reader" needs to know the reader. The page shows the
  link only when `fees_checked_by` is set and differs from `fees_read_by`; nothing (no empty card) otherwise. The OSAP aid
  estimator (https://osap.gov.on.ca/AidEstimator2627Web/) is a link only, labelled the Ontario government's estimate for 2026-27.
- **H2 index.** Program search box (a plain GET form to the programs page, `?q=`, which already read it; works without
  JavaScript). Filter chips use `filter.js`: All / Colleges / Universities, and "In French or bilingual", from the sourced
  `language` field only (4 of 47 institutions have one: the rest are "not stated", not guessed). **No region filter**: no
  sourced region exists for an institution; deferred. "Near me" sorts each list (colleges, universities) by the straight line
  from the browser's own location (this tab only, never stored or sent) to the institution's closest campus pin; an
  institution with no pin yet comes last. Sorts: A to Z and nearest only. Chips and Near me appear only with JavaScript; the A to Z
  list is unchanged without it.

## Site-wide audit, step 8: enrolment trends and partner campuses (2026-12-10)

Plan: [plans/audit-2026-12-10.md](plans/audit-2026-12-10.md) §G5, G6.

- **G6 split uses only the Campus sheet, and only one split.** The Ministry's enrolment file has a headcount per campus and year
  (Campus sheet) and, separately, per student origin (Status sheet: Domestic, International). It has **no campus-by-origin cut**,
  so none is made. The "All students" view stacks own campuses, partner campuses (campus `kind` partner in `institutions.json`)
  and, where needed, "other sites"; the Domestic and International views show the whole college from the Status sheet, with a
  line saying why.
- **"Other sites".** Older years name campuses that the records don't list (closed or renamed, such as Niagara's Niagara Falls
  Campus to 2017-18). They are counted apart and labelled, never guessed to be own or partner.
- **Total only when the detail isn't usable.** A year with no campus rows, a suppressed campus count, or campus rows that don't add up
  to the Status total gets the total only (a dash in the table and an outlined bar), and the page says so. The share sentence uses
  the latest year only if it is fully split.
- **Share sentence** ("In {year}, {pct} of {name}'s students were at partner campuses run with private colleges.") appears when
  partner campuses are more than 25% (exactly 25% does not count), computed in `pipeline/postsecondary.py` (`campus_split`) and
  labelled "Calculated by this site from the Ministry's enrolment file".
- **Colleges with no partner campus keep the single chart and table.** Universities are unchanged: their Campus sheet has no partner concept.
- **Context line** (every college page): Statistics Canada, The Daily, 1 October 2026 ("Canadian postsecondary enrolments and
  graduates, 2024/2025"), fetched and confirmed: Ontario recorded the largest declines in international enrolments at both
  colleges and universities. The page says it is Ontario-wide, not this college, and links the release.
- **G5 partner-campus KPIs: 8 campuses at 5 colleges filled and second-read on 2026-12-10; the rest are owner items (HANDOFF).** Optional `kpi` on a partner campus in `institutions.json`
  (`url, read, read_by, checked_by, checked_on, period, employment_rate, satisfaction_rate, graduation_rate`), validated on every
  build (`_campus_kpi_problems`, same rules as fees: URL, dates not in the future, read_by required, checked_by different from
  read_by, checked_on with checked_by; rates 0 to 100 or null). A campus record shows the line only once a second reader has
  checked it; a null rate reads "not published". All fields are absent today. Tested from a fixture, not real data.

## Site-wide audit, step 9: guides (2026-12-10)

Plan: [plans/audit-2026-12-10.md](plans/audit-2026-12-10.md) §G8, G9, H4. H3 (Applying guide) and H5 (K-12 family guides) stay held for a
person to read ontario.ca (J5, J10); nothing was built for them.

- **G8 apprenticeships: Statistics Canada RAIS, Ontario only, latest calendar year.** `pipeline/ps_apprenticeship.py` reads two current
  tables, verified with getCubeMetadata on 2026-12-10: 37-10-0219-01 (registrations by age group, major trade group, sex and registration
  status; read at Ontario, total age groups, both sexes, total registration status, "Number of apprenticeship registrations") and
  37-10-0220-01 (certifications granted by age group, major trade group and sex; same cut, "Number of apprenticeship certifications
  granted"). Both end at 2024 and were released 2025-12-11. The older tables the plan named are archived (37-10-0023, -0024 end in 2020;
  37-10-0079 in 2007) and are not used; neither is Ontario's 2013 apprenticeship open file. Ontario 2024: 121,659 registrations and
  8,499 certifications granted, across 25 major trade groups. Cells are read by coordinate, each member's name is checked against
  `sources.RAIS_TRADES`, every fixed filter label (Ontario, all ages, both sexes, total registration status) is checked, the unit
  must be Number, and the two tables must describe the same year; anything else is `SchemaChanged`. A suppressed or unpublished cell is
  None with its reason (Oil and gas well drillers, certifications, is "not available" for Ontario), never 0.
- **What the page says about the figures.** They count records, not people (table footnote 3), are randomly rounded so groups may not add
  to the total (footnote 4), and the "major trade groups" are Statistics Canada's own grouping from the 2021 National Occupational
  Classification (footnote 5): not the trade list of Skilled Trades Ontario and not Red Seal. **No Red Seal / non-Red Seal split is
  shown: these two tables do not carry one**, and the page says so rather than inferring it. Groups are in Statistics Canada's order,
  never by size; the by-trade table is inside a collapsed `<details>`. The trade list is linked, not copied:
  https://www.skilledtradesontario.ca/about-trades/trades-information/ (read 2026-12-10: a searchable directory of 144 trades).
- **G9 transfer pathways: link only.** A "Can I transfer later? ONTransfer" chip in the "How to apply" card of every college and
  university page, and a short "Can I transfer later?" section on the guide, both pointing to https://www.ontransfer.ca/ (read 2026-12-10:
  ONCAT's site, "ONTransfer: Home Page"). Its licence was not checked, so nothing from it is copied.
- **H4 the guide.** Order is now paths, how many go on, in high school, campuses near a school, earnings by credential (step 6),
  apprenticeships (new), tuition averages (step 7), applying and paying, transfer, sources. The earnings ladder and cost box were
  already complete and coherent, so they were not rewritten or duplicated; a one-line "On this page" jump list at the top ties the
  sections together. Statistics Canada is the licence (Open Licence) of all three; sources are listed with their published month.
- **New source key `statcan_rais`** (brief 44) with `STATCAN_RAIS_RESOURCES`; French names of the trade groups are Statistics Canada's own
  (`site/i18n/fr/apprenticeships.json`).

## Playbook, and missing French fails the gate (2026-12-10)

- **docs/PLAYBOOK.md** collects what the December 2026 audit learnt: the standards every change keeps, the sources already
  wired (tables, ids, licences, refresh dates), the two-reader workflow and its field shapes, the calculations this site
  makes and how they are labelled, the traps that cost time, and the scripts worth knowing. Keep it current: a lesson
  learnt the hard way goes there in the same PR.
- **scripts/two-reader-merge.mjs** merges second-read fee links or partner-campus KPIs into `institutions.json`, with
  reader and checker names and dates, refusing a campus name that does not match exactly and any write that would
  reformat the file. It reproduces the audit's two merges exactly.
- **check.sh now fails on missing French**: `scripts/i18n-coverage.mjs` (strings in templates, scripts and Python) and a
  non-empty `site/i18n/missing-fr.txt` (strings a page fell back to English for). Before, both were read by hand and
  three fee-link strings slipped through because no page rendered them until the data arrived.

## UI pass: one table style, labelled search filters (2026-12-10)

- **Tables follow the board table.** A framed white box (`.table-wrap`), a tinted heading row in sentence case that
  wraps, bold row headings, light banding and a hover that tracks the row. Small capitals that never wrapped were the
  main cause of tables wider than their card: at 1440 px, 6 of 11 tables on a school page and 6 of 10 on a college page
  hid their last column; now none do from 1280 to 2560 px, in English and French (`tests/e2e/ui-tables.spec.js`).
- **A table adapts to its card, not the window**: `.table-wrap` is a size container, and a table in a box narrower than
  600 px tightens its cells (EQAO charts sit three across, college charts two). Many-column year and region tables still
  scroll sideways on a phone, as before, with the fade that shows there is more.
- Source codes in tables ("sif-2021-22") never split and are set smaller; licence notes in the sources table wrap.
- The survey's small answer tables (`table.mini`) stay light, without a frame or banding.
- **Search filters show their labels** (Level, Language, System, Programs) beside each row of chips on a computer and
  above it on a phone. The chip group keeps the label as its accessible name; the visible copy is `aria-hidden`.
- Not done here, because draft #58 and #64 already do it: the home page's number strip leaving an empty block at 1440 px,
  and years such as "2021-22" breaking at the hyphen in row headings.
- **Fixes found when both audit stacks met (merging #58–#70 into main).** The combined check failed in nine browser
  tests, none of which either stack failed alone:
  - The College programs download (#59) had no licence line, which #61 requires. It is declared open in
    `DOWNLOAD_EXTRA` (the Ministry list is under the Open Government Licence – Ontario).
  - Board indicator labels such as "cohort 2019-2020" broke at the hyphen. `nobreak_years` now also takes a four-digit end
    year and is applied to them.
  - EQAO tables in the three-column cards from 1,800 px (#64) were up to 64 px wider than their card. The widest cell
    was a source pill that never wraps ("eqao-g3-2025-26"). In a table narrower than 440 px a pill may now wrap after its
    prefix. The new `id_years` filter keeps the year in one piece, because Chrome will break inside "2021-22".
  - The UI pass had moved the chart size switch from 460 px to 600 px by mistake, so a 360-wide chart was drawn at 1.5×
    in a 600 px card. It is back at 460 px.
- **Flush after the merge (phones).** A sweep of 18 page types at five widths, in English and French, found two more
  places where the stacks met badly:
  - On a phone, opening Sources on a college or university page pushed the page 16 px wide. A long label such as
    "table 37-10-0281-01, Ontario, two years after graduation" was kept on one line; it now wraps at its spaces below
    640 px.
  - Years in three tables (college enrolment by year, paper-era EQAO on school and board pages) and the "Students,
    fall 2024-25" heading broke at the hyphen. They now use the `yr` class and `nobreak_years`.
  - The year helpers now match only 19xx/20xx years, so StatCan table numbers keep their plain hyphens.
  - Checked by the phone test in `tests/e2e/ui-tables.spec.js`.
  - Not changed: wide tables still scroll inside their box on a phone (by design), and dates in running text may
    still wrap.
- **Phone menus (2026-12-11, owner: "glitchy and broken").** A phone audit of 18 page types found three faults on
  every page type that has them:
  - The menu opened after scrolling down showed only a grey screen. `html.menu-open body { overflow: hidden }` (#46)
    made `<body>` a scroll container, so the sticky header, and the menu hanging from it, stuck to `<body>` and went
    back to the top of the page. Only the root is locked now, which still holds the page still. Real taps keep the
    page where it was. Focus moves back to the button without scrolling (`preventScroll`).
  - On board and city pages, the "On this page" bar sat 76 px low, over the first cards. #58 made
    `.subnav.is-static` `position: relative` (for its arrows), and the sticky `top` then shifted it; it is `top: auto`
    now.
  - On How it works, `revealHash` centred a section it had just opened. A section taller than half the screen now
    scrolls to its start, so the heading lands under the header and bar (`scroll-padding-top`).
  - Checked by `tests/e2e/phone-menus.spec.js`. iPhone Safari is a person's check: older versions ignore a
    root-only scroll lock, so the page may move behind the menu there, but the menu itself now always shows.

## Status check of 2026-12-14: polish pass

The status check (owner's file "Ontario School Finder status check 2026-12-14") found nothing from 2026-12-11 live and
listed new findings D1-D11. Its audit 2 and source-gaps specs were not in the repository or on this machine, so the
R-items were found again by measuring the live site at 390, 768 and 1920 px.

- **Places (D5, D6).** The Ministry's list gives the old city as a school's city for most of the City of Toronto
  (Scarborough 149 schools, North York 128, Etobicoke 68, ...), and likewise for Ottawa, Hamilton, Greater Sudbury and
  other merged municipalities. Pages stay one per place (a family types "Scarborough"), and each now links the others
  in its group (rules in PLAYBOOK §5). The 60 km guard keeps out rows whose municipality column is wrong: Gores
  Landing, Cobourg and Baltimore say "Hamilton, City of" (they are in Hamilton Township), and Gogama and Foleyet say
  Greater Sudbury. Spelling follows the list's own fullest form (St. Catharines, Sault Ste. Marie, Orléans); places the
  list spells only without periods (St Jacobs, St George, St Davids, St Clements, St Anns, St Pauls) stay as they are,
  because statcan.gc.ca refuses automated reading and nothing else is a source (HANDOFF).
- **Program names (P9).** "Business And Management" becomes "Business and Management": joining words are lowered only
  where the Ministry's list capitalised them in mid-title, never the first word or one after a colon, dash or bracket.
  199 of 4,559 titles change. French titles from Boréal and La Cité are the list's own; nothing is translated.
- **Map (M1, M3, M4).** Every school system starts ticked, First Nation schools included, as the owner asked for in
  "first-class, never second class" (memory and docs/first-nation.md). Colleges and universities have a box each;
  universities are filled dots and colleges rings, and a campus shows its name on hover. Indigenous Institutes have a
  disabled row ("Not listed on this site yet."): listing them waits for the owner's J7 decision and a source this site
  may read.
- **College program wording (P1, D11).** The program list is the Ministry's list of approved programs, not
  ontariocolleges.ca's listings, and the page now says so beside the apply link. On French pages a line says program
  names are in the college's own language (most are English).
- **Compare (D2, D3).** Equal school columns (`table-layout: fixed`); EQAO charts
  two to a row on a wide screen, one per row for four or more schools; under each chart the table shows the latest year
  (and any earlier year that holds a school's own latest result), with a button for the rest. Print and the CSV keep
  every year. The three view options are remembered in `localStorage` ("osf-compare-opts").
  The label column takes a share of the row that shrinks as schools are added (38% for two, 22% for six), and the change row is explained once in the section
  intro. With three schools at 1920 px the page went from 16,196 px to 12,462 px (10,818 with "Only rows that differ").
- **Postal-area pages (D9).** `site/staticmap.py` draws the area's outline and its schools as an SVG at build time. It
  fills the map box until the interactive map is ready and stays when scripts are off. From 1,440 px the school list
  sits beside the map, which stays in view. The map box is the standard size (at most 520 px), not the tall one.
- **Search map (D10).** The map opens on the main group of results (PLAYBOOK §5); far matches are one button away.
- **Glossary (D4).** 37 terms in three groups, A to Z in each language, every definition in the site's existing words
  with its place in "from". The earlier "Credential types" text was not on any page; it is now the Ministry list's
  level names and the StatCan source note. Not added because the site has no wording for them: OSSC, community
  involvement hours, full-day kindergarten, ESL/ELD. New terms leave `abbr` empty so school pages keep at most six
  dotted links. The index at the top uses a short `chip` label for long terms ("AP and IB"), sorted as it reads,
  with the full term as its tooltip; the index went from 780 px to 380 px tall at 1440 px.
- **Layout (R1-R6).** Grids of 5, 6 or 9 cards cap at three columns (EQAO charts 3 + 3, not 4 + 2; similar schools
  3 + 2, not 4 + 1); the facts list caps at four columns with dense packing (not 5 + 1); key dates are capped at 72ch;
  a city's At a glance column takes two fifths of the row beside the map instead of a fixed 380 px; French field names
  break after a slash or hyphenate, never mid-word. `[hidden]` now wins over every `display` rule (D8's cause).

## S3: boards under provincial supervision (2026-12-15)

- **Why it matters:** while a board is under supervision, an appointed Supervisor makes the decisions trustees normally
  make (Catholic boards: except denominational matters), so the usual "contact your trustee" route is wrong there.
- **Where:** `site/board-supervision.json`, not board-info. Five of the eight boards have no board-info file, and
  a board-info file marks a board as collected. York Catholic's "Ministry Supervision" card moved out of board-info
  into this file, so all boards under supervision read the same.
- **Source:** each board's own site, two readers (PLAYBOOK §3); never ontario.ca. A record shows only when
  `checked_by` differs from `read_by`; "supervision ended" is kept but not shown. Thames Valley's page gives no start
  date; both readers found "effective April 23, 2025" in the board's own 2025-26 budget document, linked as `since_url`.
- **Display:** a badge at the top of the board page, a note above its figures, and a note under the facts on every
  school page of that board. The note says who decides, and asks families to check the board's page before contacting a
  trustee. No supervisor is named.
- **Not shown:** Toronto DSB, Peel DSB, Dufferin-Peel CDSB, Ottawa-Carleton DSB and Near North DSB refused both
  readers (403 or connection refused). Refusals are recorded, not worked around (HANDOFF).
- **S1 (lead in drinking water):** not built, then dropped by the owner on 2026-12-15 (below).

## R7: university panels (2026-12-15)

- The status check named R7 only as a "2+1 pair". Measuring every page type at 1920 px for a 3-item row that wraps
  2 + 1 found it on university pages: OSAP default rate, teaching staff and "Not published openly" in a two-column
  grid, with the third panel alone under a row that was 300 px emptier on the right. The long OSAP card now takes the
  left column across two rows, and the two short panels stack on the right (Brock at 1440 px: 829 px tall instead of
  about 1,130). With an OSAP table open, OSAP still takes the full row and the two short panels sit side by side below.
  Colleges have two panels and are unchanged.

## Place spellings from the official names database (2026-12-15)

- The status check left six places the Ministry's list spells only without a period. Statistics Canada's census
  pages refuse scripts (403), but the federal list of official names does not: Natural Resources Canada's Canadian
  Geographical Names Database (public API at geogratis.gc.ca, each record also at
  geonames.nrcan.gc.ca/search-place-names/unique?id=...). It is the authority for official place names in Canada,
  which the census also follows.
- Five are official with a period: St. Jacobs (FECGS), St. George (FDSZF), St. Davids (FAYIX), St. Clements (FECFA)
  and St. Anns (FECED). Each school is within 0.3 km of its place, except Gainsborough Central (3.7 km from St. Anns,
  its mailing place). Each is in `site/place-overrides.json` with the record id, the decision date and the date read.
  Display only: the data files and downloads keep the Ministry's spelling.
- St Pauls is left alone. The Perth County place is officially "St. Pauls Station"; the only "St. Pauls" is in Simcoe
  County. Changing the name, not just the spelling, is the owner's call.
- One reader is enough here: the value is a single field from a government database queried by id, not text read off a
  page, and the test checks each override cites its record.

## Flush of S3, R7 and place spellings (2026-12-15)

- **R7 where OSAP has no figures.** Université de Hearst and Université de l'Ontario français have only a one-line
  OSAP message and a one-line staff message. Spanning the OSAP panel there left about 480 px of empty space under it,
  so the rule now spans whichever panel is long: the OSAP card when it has figures, otherwise the "Not published
  openly" list on the right. The grid's rows are `auto 1fr`, so the spanning panel's extra height goes to the second
  row and the two short panels sit together (Hearst: 8 px apart instead of 130; Algoma: 8 instead of 50).
- **Where the notice comes from.** How it works (board information) and the page for school boards now say that a
  supervision notice is read from the board's own page by two readers and comes off once the end is confirmed. Boards
  are the ones who will see it end first.
- Checked and left alone: no page tells families to contact a trustee, so the note contradicts nothing; the board
  page's Sources list covers downloaded files only, and the note cites its page and read date inline like every other
  hand-read board fact; the school page's print view hides all notes by design (one page), while the board page prints
  it; the search index and cities index already show the new spellings (the cities index sorts ignoring the period).

## French decimals (2026-12-15)

- The flush found "96.4 %" on 74 of 84 French board pages. An inventory of French page text showed it was wider:
  class sizes on every French school page, rates on board and postal-area pages, college and university charts.
- Four causes, each fixed where it starts:
  1. `_()` filled its parameters with `str.format`, so a decimal kept its point. It now writes floats through
     `i18n.num()`; whole numbers (years, counts) and text are left as they are.
  2. The line chart (EQAO, class sizes, suspensions) printed raw values in its tooltips, end labels and axis ticks.
     They now go through `num()`; class-size charts keep one decimal (`digits=1`), so a series reads 19.5, 19.0, 19.3.
  3. The results summary sentences pre-formatted values with `f"{v:g}"`; now `num()`.
  4. Templates printed raw floats (`{{ v }}{{ pc }}`, `(v|string ~ "%")`). Now `|num`, `|num(1)` for class sizes
     and distances (as the board table already did), and `pct()` for rates. The `num` filter treats an undefined
     value as empty, the way plain output does.
- 36 schools placed by address carried an English sentence from the pipeline ("The Ministry's coordinates for this
  school were 1.7 km outside its postal area…"), shown untranslated on French pages. The pipeline now also keeps the
  distance (`coord_off_km`), the generator reads it from older notes, and the page says the sentence through `_()`.
- English: chart tooltips drop a meaningless ".0" ("74.0%" becomes "74%", like the figures on the page); class
  sizes and distances keep one decimal as before. Checked by diffing the visible text of 11 English pages.
- Left as they are: names, addresses and board policy numbers from sources ("Policy 108.0", "Campus Kids 2.0",
  "48.1 Hill Street", "Version 1.0"). Chart units stay "%" without the French space: axis labels have 28 px. Tables
  and figure tiles use the spaced "96,4 %".
- The boards' official results table had two more French faults, on 62 of 84 boards. It wrote "91%": `_("%")` is
  never looked up, because `Lang.get` skips text with no letters, so the catalogue's " %" was never used; it now
  uses `pc` like every other table. And it wrote "1 points": changes now go through `i18n.pts()`, which follows
  each language's plural ("1 pt", "3 pts"; "1 point", "1,5 point", "3 points", French taking the singular below 2).
  English "1 pts" becomes "1 pt".
- `scripts/check-fr-numbers.mjs`, run by check.sh, reads every French page and fails if a figure the site prints
  (numeric table cells, figure tiles, chart labels and tooltips, badges, distances) has a decimal point, or if a
  percent in a table cell, figure tile or big figure has no space before it.

## S1 dropped, and one list of emails to send (2026-12-15)

- **S1 (lead in drinking water) is dropped** (owner, 2026-12-15). The Ontario Data Catalogue has no dataset of
  school lead-testing results; they are on ontario.ca pages, which this site doesn't read automatically, or on each
  board's own site. The site says nothing about lead today, so nothing it shows is wrong without it, unlike S3, where
  the trustee advice was wrong for supervised boards. Reconsider only if an open dataset appears.
- **Emails in one place:** `docs/outreach.md` lists every message the site is waiting to send: who it goes to, what
  it asks, what the answer unblocks, the draft and where to log the reply. Drafts already in `attendance-boundaries.md`,
  `first-nation-outreach.md` and `permissions.md` stay there and are linked; new drafts (COU, the two Ministry dataset
  contacts, Niagara Catholic) are in the file. The owner sends each one; agents only draft.

## Address search from the National Address Register (2026-12-15)

- **Why:** people type their home address, and the NRCan Geolocation Service, asked from the browser, got common forms
  wrong: "4-71 Main St W" came back as 4 Main St W (another building), "216 Ontario St, Kingston" as the centre of
  Kingston, and a full postal code only as the centre of its postal area (its FSA). It also allows no suggestions while
  typing (the site sends at most one request every two seconds).
- **What:** Statistics Canada's National Address Register (Statistics Canada Open Licence, released twice a year) lists
  every civic address with a point for its building. `pipeline/addresses.py` downloads the release (1.7 GB, kept in
  `pipeline/cache/nar/`, which `--clean` keeps) and writes Ontario's 6.2 million addresses with a point; 
  `scripts/address-index.mjs` turns them into 2,900 static files (69 MB, 14 MB compressed) under `/data/addresses/`:
  street names by their first two letters, house numbers a few thousand to a file, each postal code's point. The
  browser loads only the files it needs (about 120 KB for one search) and matches there with
  `site/static/js/address.js`, the same module the build uses, so both normalise "St."/"Street"/"Saint" the same way.
- **Privacy got better, not worse:** what is typed is never sent; the server sees a request for a file named by two
  letters. The geolocation service is still asked for street corners (the register has none) and for anything the
  register can't place, as before, on explicit search only. /about/#privacy and /methodology/ say so.
- **Grouping:** one street per name, type, direction, municipality and mailing town: Ottawa has several unrelated Main
  Streets (Richmond, Metcalfe…), which one municipality-wide street would have merged. A mailing town with fewer than 3
  addresses on a street joins the street's main part. Labels read "Yonge St, Toronto (North York)", and a label
  always finds its own street again (tested).
- **A number not in the register** is placed between its neighbours on the same side of the street; when they are
  more than 100 numbers or 1 km apart (rural roads) it is "placed only roughly" and gets no "Your area school" card.
  A full postal code is placed at the building nearest the middle of its addresses; a rural one (second character 0)
  is marked approximate.
- **Checked by the build:** every school's own address is placed with the browser's code. June 2026 release: 3,406
  exact, 550 between numbers, 682 approximate, 45 several streets, 252 not found of 4,935; 96.1% of exact matches are
  within 500 m of the school's point. The script refuses to replace the index below 85% placed or 90% near. Checking
  the far ones against NRCan showed the *school's* point is wrong in the cases checked (4 Ross St, Smiths Falls: 1.7 km;
  323 Augustus St, Cornwall: 1.4 km), not the register.
- **Not done:** street corners (no register data), French street names given in French form ("rue Principale" is
  stored as "Principale St", which the matcher handles, but "Main St E" for "rue Principale Est" in Hawkesbury is a
  translation it can't know).

## University discovery (2026-12-16)

- Each two-digit field lists universities alphabetically when Ontario reports positive enrolment in that field. We preserve the year, omit withheld, zero and unknown-field rows, and include published lower bounds. The profiles retain their original tables and suppression notes. Counting historical fields does not measure quality or current offerings.
- The Ministry’s May 15, 2025 non-degree workbook covers a selection of programs. Match the exact institution name and DLI pair, then identify a record by university and local ID. Keep the original title, both CIP labels and the source date. The program website column contains inconsistent values and has no role in verification. No campus, admission period or immigration decision is inferred.
- We keep the Ministry series used on profiles for consistency. A second series of Statistics Canada program enrolments would mix counting units. The Quality Council is linked for dated decisions. We have no open redistribution grant for its records or a current intake feed.

## Guidance and application dates (2026-12-16)

- The calendar combines application services and selected institutional milestones. The applicant group, start term, date type, cycle and named publisher travel with each date. A later university-specific date cannot extend an OUAC Group A deadline. A typical offer confirmation date does not replace an applicant’s own offer.
- Records are manually reviewed facts. The release ledger stores each source once per cycle with its two readers and dates. Ontario’s dates use local calendar days. All-day iCalendar entries avoid assigning invented submission times. Official pages remain accessible when scripts fail or no verified dates remain. Previously downloaded files remain local snapshots.
- The shortlist reuses the existing local storage key. Each saved field has a sector and code. It can receive general dates only. Institutions and approvals can also receive their own institution’s reminders, labelled with the applicable group. Unavailable and retired entries receive no active date. Report selections stay in memory. Printing and calendar downloads happen locally.
- Guidance resources are separate from a school's reported offerings. The presence of a resource link on a school page establishes neither delivery nor eligibility.

## University field counts and date scope (2026-12-16)

- Use the same fall enrolment row on subject cards and university profiles. In this release 174 of 471 published positive counts are lower bounds. Keep the qualifier attached to the number, the year and the Ministry source. No counts decide display order.
- University and Ontario shares have explicit numeric headings. The bar and label share a row header so narrow cards can move the bar below the label without separating either value from its heading. Adjacent college plots and program bars line up independently of label wrapping.
- A selected institution with only service dates gets an explicit notice. Label admissions links and homepage fallbacks separately. The guidance report reuses the calendar’s own notes so a printed reminder retains the same exceptions as its source event.
- See the [Tier 3A and 3B review](plans/postsecondary-3ab-review-2026-12-16.md) for coverage, release checks and the proposed program and intake data.

## Application planning follow-up (2026-12-17)

- A historical subject can be saved with its university. It retains the admissions link and service reminders. Subject history alone cannot select a program deadline. A distinct intake selection requires its own reviewed record. The application code and Ministry approval ID serve different purposes. The program pilot is separate from the full approval inventory.
- A publisher’s dated availability statement is shown for less than seven Toronto calendar days after review. This is a display limit chosen for this pilot. The official link remains available. A university-wide application window cannot establish seats in a specific program. Never infer teaching mode, language or eligibility from an address or the program name.
- Saved intakes filter by institution, term and reviewed audience. Niagara’s diploma excludes competitive-program dates. Waterloo Computer Science excludes Engineering dates and preserves the conditional OUAC Group A reminder. The browser treats elapsed terms as unavailable. Older saved keys continue to work.
- Print each event once, with the affected choices, publisher link, scope, review date and any published cutoff. A separate event on the same day remains distinct. The report date uses Toronto time. The exported calendar keeps all-day dates and includes published times and exceptions in the description.

## Costs and aid planner · 2026-12-17

- Use a shared 1–12 month selector for the two scenarios, initially eight months and editable. This is a worksheet setting. No fee, rent, debt or aid figure is prefilled. Only monthly entries scale with the period.
- Calculate in integer cents. Show subtotals for entered amounts with a partial label until every field is completed, including explicit zeros. Hide invalid totals and hold the comparison until both columns are complete. Compare gross cost before aid so borrowing can never make a program appear cheaper.
- Keep aid and expenses out of URLs, saved choices, exports and storage. Clear the inputs on page exit. Open fee and aid sources in separate tabs so checking them leaves the worksheet intact.
- The picker reuses reviewed institution resources. Two readers checked the English and French OSAP, Ontario Learn and Stay Grant and Canada Student Grants and Loans destinations on 2026-12-17. The worksheet makes no eligibility assessment. Keep the separately dated OSAP estimator in sync with institution profiles.

## Campus services and international applicants · 2026-12-17

- Index one verified resource per institution and topic. A single office may address multiple topics. Count the institution once per topic and never turn a missing link into a statement about quality or availability.
- The directories and profiles share a validated inventory. The international directory and planner also reuse existing checked international fee sources. General admissions remain clearly labelled and do not match the international admissions filter.
- Preserve official enrolment years and suppression. Route visitors to IRCC to check current rules. Never infer a permit outcome from a school, program or classification code.
- Keep the full list and guidance available without scripts. Filters operate on the current page, without saving or transmitting student support interests.

## Postsecondary comparison · 2026-12-17

The visitor chooses institutions or college program approvals and controls column order. No default choices, ranking, scores or sorting by results. A school comparison never reads postsecondary IDs.

- Include a graduate indicator only for institutions in one sector with the same series key, source, year, cohort or survey and Ontario reference. A conflict removes that measure. A missing survey stays labelled if two other surveys align. Suppressed and unavailable figures remain distinct from zero. Exclude individual university graduation pages, partner-campus outcomes and earnings.
- Only compare current approvals. Reuse the program search index on demand and show the college and APS code beside titles that can repeat. An approval implies no current intake or delivery location. Never assign college outcomes to a program.
- Read saved public IDs from the postsecondary shortlist when filtering. Reconstruct names from the current catalogue. Do not persist comparison state to storage. Copy only the active selection to a clean language-specific URL.

### Phone layout review · 2026-12-17

Keep short topic labels in the two directories and full service names on the destination links. Show the filtered count at the controls and offer a direct jump to the list. Comparison choices expand in groups of six in the page flow because a fixed-height picker clipped long titles. Keep the first selection visible by name and bring the controls and table headings into view after the second selection.

## Postsecondary pathways and research · December 18, 2026

- Occupation links use three distinct kinds of evidence. National field-to-job observations, Ontario professional requirements and editorial program suggestions answer different questions. Reverse links require the same unambiguous current approval used on the career page.
- Keep Indigenous Institute records and the career-college archive outside the Ministry public-college totals. An archive ID alone cannot establish registration. Use the province’s own survey-population figure for each sector KPI.
- Show source-specific populations and units beside the research tables. Compare only compatible periods. Empty values keep a reason. Open rows can be downloaded, while restricted sources remain display-only. Check the generated bilingual files during the build.
- Full-width research tables keep multi-digit figures, dates and percentages intact. On narrow screens each cell carries its heading. The regression test measures numeric edges against column headings.
- Provider permissions, audience, campus and term are independent. Keep approval and review material private. Only accepted rows within agreement scope can reach a public page. The application filter additionally checks the Ontario calendar date. Operators must rebuild after changes and withdraw expired publication rights promptly.

## Audit 3 corrections · December 18, 2026

- Indigenous Institutes are a separate group on `/colleges-universities/`, never counted in the 24 colleges or 23 universities. A name links to the institute's own site only while its two readings are current, and otherwise to its entry on the list page. They get pins once their addresses are read. This replaces the December 14 note about a disabled map row.
- The school compare tray never shows on a postsecondary page, so every `page_kind` there must start with `ps-` or `post-secondary`. A browser test checks one page in each route family.
- Approval pages say what the Ministry's record proves ("Approved by the Ministry") and what to ask the college. `scripts/check_program_pages.py` requires that wording in both languages.
- A campus whose own sourced language differs from its institution's is named in the profile header.
- A page doesn't say that every institution publishes something unless someone has read it. Point families to the institution's site instead.

## SHSM guide · December 18, 2026

- `/guides/shsm/` and its 19 sector pages come from the Ministry's SHSM program list. `pipeline/loaders.py` writes the file's totals and unmatched schools to `site/data/shsm.json`.
- Every row of the list appears once. A school that isn't in the Ministry's school list is named without a link, never dropped. It gets a board number only when the other schools under that board name all share one.
- The only orders are A to Z and nearest. The years a program has run are shown, but never sorted or filtered by, so they can't read as a score.
- The pages say a school is on the list for a given school year, never that it offers the program now. The French says "figure dans la liste", not "offre".
- A typed address is placed on this site. It is never sent, stored or added to the page's address. `?board=` is the only filter kept there.
- A sector's address comes from its English name in both languages. Two sectors with the same address stop the build.
- The site doesn't match SHSM sectors to college programs (decision D1 in the plan).

## SHSM links and search · December 19, 2026

- Sector codes live only in `pipeline/shsm_sectors.py`. The pipeline writes them to `schools-index.json` (`ss`) and stops on a sector it doesn't know. A code is never reused for another sector.
- Search filters by one sector at a time (`?sector=`). Nothing sorts or filters by the number of sectors or by years running.
- A sector that none of the results has stays selected and shows 0 schools, so a filter is never hidden. A "nearest" search shows the 60 closest schools; with a sector chosen, it shows the 60 closest schools on that sector's list that the other filters keep.
- A board with no school on the list gets no link and no statement about it.
- The page build stops if `site/data/shsm.json` is missing. It used to skip the guide.

## University subjects and student mix · December 18, 2026

`pipeline/ps_subjects.py` reads the enrolment workbook the site already uses and writes `site/data/university-subjects.json`, latest year only.

- A count says who studied something in that year, never that a program is open.
- `*` means fewer than 10 students. It stays null, and a sum that skips one says "at least". Several hidden counts added together can come to 10 or more, so they read "Count not published", never "fewer than 10". A zero row is dropped.
- Series 60 and 61 are residencies. Their counts have no study level, because the file calls nearly all of them undergraduate. Series 53 (college preparation) and 89 (not reported) are not subjects.
- A code that isn't in the NN.NNNN form is not a subject, but its first two digits still count toward the field.
- Names that mean "no program here" (exchange, visiting, non-degree) are left out by an exact list read from the file, never by a pattern. The eight programs run with a college are an exact list too. A new year's file needs both lists read again.
- Shares (year 1, age 25 and over) divide by the Status sheet's headcount, because each sheet hides its own small cells. Year 1 students are never called an entering class.
- Brescia University College is recorded as ended: Western's history page says it integrated with Western on May 1, 2024. Two readers agreed. The site doesn't say it was dissolved.

## University subject directory · December 19, 2026

- A subject gets a page when at least two universities have a published count. With only one, the list links to that university's profile (`#study`).
- A subject page also names the universities that reported students elsewhere in the field, and says a university that isn't listed may still teach the subject. Universities can report similar programs under different codes: the University of Toronto uses 14.4701 where others use 14.1001.
- The pages say who reported students in a past year, never which programs are open. `scripts/check_program_pages.py` rejects words such as "open" or "available" outside that note.
- Undergraduate and graduate counts stay apart. Residents and fellows have no study level, and aren't all medical: the file includes dental and pharmacy residencies.
- Series 53 (college preparation) has a field page with one total, but no subjects.
- Affiliated colleges can be found by name in search. They rank below schools unless the search also says "college" or "university", because many schools share their names.

## Earnings and search links on approval pages · December 19, 2026

- **Label:** the figure is for all Ontario graduates in that field and credential category, not the college's or the program's. The page says so beside the number.
- **One reader:** profiles and approval pages get a figure from the same function, `site/ps_earnings_view.py`, so they can't disagree. A missing figure says why. No page falls back to another field, another credential or "all fields".
- **Category (corrected):** a college's main category in a field is counted by Statistics Canada's category, not by the Ministry's credential name. Diplomas and advanced diplomas share one category, and counting them apart could let a smaller category win. A tie goes to the lower category. This changed 16 of the 72 figures on college profiles.
- **Pairing:** putting advanced diplomas in the diploma category is the only pairing that is our inference.
- **Search links:** 18 colleges have one, each checked by two readers. The link carries the approval's title without codes, credentials or part-time markers. A college without a link shows its website alone, and the page doesn't say a search is missing.
- **Address rules:** a search link must use https, stay on the college's own domain, hold one `{q}` and carry no tracking. The build stops otherwise.

## University profiles · December 19, 2026

- **Subjects:** undergraduate and graduate subjects are separate lists, largest first. A subject links to a page only when at least two universities published a count for it.
- **Residents and fellows** have their own list, and the page never calls them all medical. The Ministry's file counts nearly all of them as undergraduates (only Western has any under graduate), so the undergraduate, year 1 and age shares include them. The six profiles with residents say so.
- **Hidden study level (corrected):** when one level's count is hidden, the other level shows no share. NOSM University read "100% undergraduate" because its graduate count isn't in the total.
- **Program names** are shown as reported and never translated. They carry a language for screen readers only where the whole university teaches in one language.
- **"At least"** goes with any share whose count skips a hidden cell, Ontario's included. **"About"** replaces it where the university's own total also leaves out a hidden count (NOSM, Nipissing, Hearst), because the share can then be too high or too low. The field, gender and mother-tongue lists say once, under the list, that their shares are approximate.
- **Year 1** is "Undergraduates in year 1 of study", never "entering class" or "new students".
- **Further study and job match** are Ontario-wide results of the graduate survey. The card says they aren't that university's.
- **Programs with a college** are listed only where the program's own name in the Ministry's file names the college.

## Comparing institutions, and directory cards · December 19, 2026

- **Figures section:** the compare page shows students, studies and OSAP figures only when every choice is in the same sector. A row needs at least two choices with the figure, and the same source, period, population and Ontario figure for every choice that has it.
- **Values** come from the same code as the profiles (`site/ps_facts.py`), so a comparison can't differ from a profile. Each figure links to the profile section that explains it.
- **Change in headcount** names its first and last year. It reads "Not published" when the first year's total leaves out a hidden count, because the difference could then be too high or too low.
- **Nothing is ranked.** Rows keep a fixed order, and the choices keep the order the visitor picked.
- **Graduation rates stay on the profiles** (decision D2 in the audit 3 plan). One Ontario figure for very different programs would read as a ranking.
- **OSAP rows** keep the Crown credit beside them and stay out of downloads and copied text.
- **Directory cards** show the same facts in the same order on every card, A to Z, and a missing one reads "Not published". A university's largest subjects are named without counts and leave out residents.

## Postsecondary corrections · December 21, 2026

- **Announced closings:** a campus can now be `announced`: its college has said it is closing, but no page two readers could read says it has closed. It leaves the map and the campus counts, stays on the college's page, and links to the announcement. Use `ended` only when a source says it has closed.
- **A campus still operating** with a planned closing (Confederation, 2027) stays `open` with a note and a `note_source`. A note's source needs two readers.
- **Intake statuses no longer lapse after seven days.** This replaces the December 17 display limit, by the owner's decision. A status always reads "As of {date}" beside a prompt to check with the institution, and goes when its term starts. Never move the date without two new readings.
- **2026 aid and tuition changes:** the 25% cap is on Ontario's part of OSAP only. Some pages say "of your OSAP funding", which is broader than the Laurentian and Trent wording, so the site uses the narrower one. The tuition rule comes from Fanshawe and Waterloo. The Ontario news release renders only in a browser, so no reader could check it.

## College and university search · December 21, 2026

- **One matcher for every list** (`site/static/js/ps-query.js`): the program search, the subject directory, the field list and the main search read a query the same way. It only decides what matches. The order stays A to Z or nearest.
- **Everyday words are a hand-written list** in English and French ("psw", "hvac", "truck driver"). Add a pair when a real search fails. Keep each entry narrow: "law" once found St. Lawrence and "actor" found "factors", so an entry that ends in a space is a whole word, and these words look only at the program's subject, never the college's name.
- **Words of three letters or fewer match whole words**, so "ai" and "ece" stop matching inside other words.
- **Spelling help only when nothing matches**, and the page always says which word it used.
- **A city picks colleges with a campus there**, with a prompt to ask which campus teaches the program. The Ministry's list has no campus for a program.
- The main search loads the program lists only after the school results, so school searches are as fast as before.
- **Career pages are in the main search**, in their own "Careers" group above the programs, from a small list loaded with the program lists. Beside schools they are part of the one "Also matching" line. A career is offered only for its own names and work (`SEARCH_WORDS` in `site/ps_paths.py`) and the shared everyday words. If any program matches a word as typed, a career never "corrects" that word into something else. A search for another licensed job (dentist, social worker, registered nurse: `OTHER_JOBS` in `ps-programs.js`) offers programs only, never a neighbour's career page.

## Safeguards · December 21, 2026

- **Checks run on GitHub, tests stay on your machine.** Three small scheduled jobs watch the live site: links every Monday, uptime every 30 minutes, and the age of the dated statuses on the 1st of each month. They use no secrets and publish nothing. `./check.sh` is still the definition of done.
- **A refused link isn't a broken link.** The checker reports 404 and 410 as gone and lists 401, 403 and 429 apart for a person to open. It obeys the same rule as every reader: it never tries another way in.
- **Accessibility is tested with axe-core** on every kind of page, in both languages, on a phone and a computer. That finds about a third of real barriers, so the accessibility page says what no one has tested yet.
- **Privacy, accessibility and terms are their own pages**, linked in the footer. The terms page describes what the site already does. It isn't legal advice, and the owner reads it before it goes live.

## One postsecondary home · December 21, 2026

- **`/postsecondary/` is the home** of every college and university page: the menu highlights it and the breadcrumbs start there. No address changed.
- **Four starting points, then four groups.** Thirteen equal cards gave no place to begin. The starting points only link to pages that exist; they give no advice that needs a source.
- **"(P-T)" is a label.** The Ministry's list puts it at the front of part-time titles, which made them sort first. The search shows "Part-time" beside the name and sorts by the name. Downloads keep the title as published.
- **Long pages fold on phones only** (`site/static/js/phone-fold.js`): sections open from their heading, long lists show the first few, and tables open on request. Without JavaScript, in print and on wider screens everything shows. A link to something inside opens it. Pages stay under 10,000 px on a phone, and `tests/e2e/ps-layout.spec.js` checks that.

## Undergraduate programs from universities' own lists · December 21, 2026

- **The site now lists undergraduate programs.** This replaces the earlier "no program lists" rule, by the owner's decision. Undergraduate only: bachelor's degrees, plus law, medicine and teaching where the university lists them.
- **Four facts and a date.** Name, credential, the page's address, its language and when it was checked. No descriptions, requirements, codes or logos. The rows stay out of the CSV downloads and get no page of their own.
- **Two readers, separately, for every university.** The merge keeps a program only when both found it at the same address, and a credential only as far as both read it. 235 credentials are blank for that reason, most of them at Carleton and Queen's. The page simply doesn't show one.
- **Restrictive terms: list now, ask after.** The owner decided this on December 21, 2026, as with school board boundaries. [permissions.md](permissions.md) logs each school's terms and [outreach.md](outreach.md) has the emails for the owner to send. Changing a school to `link` in `site/post-secondary/publishing.json` removes its rows from pages, search and saved data.
- **Five universities are links only:** McMaster turns AI readers away; Brock, Laurentian and Nipissing refuse automated reading; Ottawa's full catalogue refused both readers, so its list couldn't be confirmed.
- **"Listed by the university when checked", never "accepting applications".** The areas are this site's own grouping, from words in the name, and say so.

### Saving a university program · December 21, 2026

- **The key is the university and the program's name**: `degree:trent-university/nursing`. The lists have no IDs. Of what they do have, credentials get filled in and addresses move when a site is rebuilt, so a key made from either would break more often. Case, accents, punctuation and "&" don't count.
- **Twelve names repeat within a university** (History at two Laurier faculties). Those keys add `~` and the address, or the credential when the address is shared too. The build stops if two rows still can't be told apart.
- **A program that leaves the list keeps its name on the shortlist**, from the label saved in the browser. The page says it's no longer listed under that name, with the date and the university's list. "Under this name" matters: a renamed program looks the same as one that ended, and nobody checks which.
- **When a name becomes shared, or stops being shared, the shortlist doesn't guess.** It says the list changed and asks the visitor to check which one they saved.
- **`link` in `publishing.json` removes the programs from `ps-saved.json` too.** The shortlist then says this site shows only a link. It never says the program ended. The name in a visitor's own browser stays until they remove it.
- **A saved program that's still listed gets application dates** for its university, as saved institutions do. One that's gone gets none.
- **Saving is on the search only.** Each result has a heart, because "Save to shortlist" 60 times would bury the names. A university's own page links to the search with that university chosen. If the browser blocks storage, the hearts are hidden, since they couldn't work.

## College intake statuses, once a month · December 21, 2026

- **The site shows intake statuses for colleges that publish them.** This replaces the December 18 rule to keep two reviewed intakes only (audit 3, D4), by the owner's decision. Those two keep their fuller records.
- **A dated snapshot that never lapses with age.** Every status says the day it was read and links to the college's page. It goes only when its start month begins.
- **A script reads them, not two people.** One reading a month of about 1,000 pages isn't work for two readers. Instead the script copies only the college's own word, stops at any word or layout it doesn't know, and is tested on saved pages.
- **Matched only when certain.** A status sits on an approval's page only when the college's title and credential fit exactly one approval. Where a college names no credential, the title alone must be unique. Everything else shows only in the college's own list on its profile.
- **Missing means nothing.** A program a college doesn't list is never called closed or suspended. "Not available" (Fleming, Sheridan) is left out because neither college explains it. So are Fleming’s "Start an apprenticeship" and "Internal application required", which say who can apply and not whether a program is open.
- **Full-time only.** Algonquin, Fanshawe and Sheridan list part-time versions apart, sometimes with a different status for the same date. Those rows are left out, because the approvals they'd land on are full-time ones. Where a college lists two versions of a full-time program, both statuses show on one line, with the college's codes when those tell them apart.
- **Canadian applicants' status** is the one kept where a college shows two. Mohawk and St. Clair show one for everyone, and the page says so.
- **Fifteen colleges keep a link.** Cambrian, Boréal, Georgian, Loyalist, Sault and St. Lawrence show no status for Canadian applicants on the pages checked, and Northern shows one for international applicants only. Lambton gives months without a year. Seneca loads its statuses from another company's address and La Cité from Google Sheets, so neither is read. Canadore turns AI readers away, Confederation, George Brown and Humber refuse automated reading, and Centennial's terms forbid scraping.

## More careers, dates and support links · December 21, 2026

- **A career page needs three official facts:** its NOC 2021 code, what Ontario requires to do the work, and which approved programs relate to it. A requirement comes from the law or the regulator, read twice. The page says "related programs", never "programs that qualify you", unless the regulator says so.
- **Application dates come from the institution's own admissions pages** and need two readers who found the same date. A page that says "February 1" with no year gives no date here. Audiences ("Canadian applicants", "International applicants") are shared labels, so the calendar can filter them.
- **A refusal to either reader counts.** George Brown answered one reader and refused the other, so nothing from it is used.
- **A teaching language needs a sentence from the institution** that says what it teaches in. An English test requirement isn't one, so Conestoga still shows none.
- **"Pilot" is gone** from the labour pages: with twelve occupations they are a regular part of the site.

## School side corrections · December 21, 2026

- **A school's website can come from its board.** When the Ministry's list has a dead or empty address, `site/school-websites.json` gives the one found on the board's own site, but only after its page was opened and named the school. The school page says where the link came from. The Ministry's address wins again as soon as it works.
- **No email at an address someone else runs.** When a school's web address now belongs to an unrelated site, an email at that same address is left out too, because a parent's message could reach a stranger. A parked address keeps its email, because its mail service can still work.
- **"First Nation school" stands in for a missing operator.** The site never prints "None" and never guesses who runs a school.
- **When data can't load, the page says so** and points to something that works without it: the map, the shortlist and the corrections form.
- **Private schools with the same name** get their city in the page title, and their number when the city is the same too.
- **One reading of robots.txt** (`scripts/polite.mjs`), with wildcards, Allow lines and rules that name AI readers. A site that refuses is left to a person.
- **Two uptime checks.** GitHub's emails the owner but starts late. `scripts/uptime-notify.ps1` runs on the owner's PC, if they set it up, and pops up a notice within about 10 minutes.

## Data refresh · December 21, 2026

- **Preliminary figures show, and say so,** on the page beside the number. A family choosing a school now is better served by this year's count than last year's.
- **The Immersion share stays on 2024-25** and names its year. It needs a board's total enrolment, which isn't out for 2025-26, and mixing two years would make a wrong percentage.
- **Dates printed for downloads are Ontario's.** A file fetched at 11 pm used to read as the next day's.

## Shorter pages on phones · December 21, 2026

- **Long lists start short and long sections fold, on phones only.** Wider screens, print and browsers without JavaScript get everything, and searching or filtering a list always uses all of it.
- **What a parent came for stays open:** a school's grades, address check, key dates, programs and first two results. Sources, questions to ask, enrolment history and class sizes fold.
- **A full school page may reach 11,000 px.** Getting it under 10,000 would mean folding its results or its dates.
- **Small towns aren't folded:** a city page folds its sections only when it lists more than 60 schools.

## Board dates and support offices · December 21, 2026

- **Facts are stored, not sentences.** `site/board-dates.json` holds dates, phone numbers and page addresses; the site writes the sentence in each language.
- **Two readers for every board.** Where they disagreed, the board's page was opened a third time. A fact that still wasn't clear is left out.
- **A date from the new file replaces an older one of the same kind** in `board-info`. Dates that have passed drop off by themselves.
- **The kindergarten guide lists every board,** including those with no date yet, which link to the board's page. "Not posted when we looked" is never written as "closed".
- **The Student and Family Support Office** is shown as the next step after the school, which is how the boards describe it.

## School search reads everyday words · December 21, 2026

- **Words with a meaning are read first:** a level, grade, program, language or board, then the place or name. The page says how it read them ("From your words, showing…") and links to the same words searched as names only.
- **A name beats a meaning.** When the words as typed are in a school's name, that school comes first. "Schools in Hamilton" means the town; "Hamilton" alone also finds schools elsewhere with Hamilton in their name.
- **Spelling help only when nothing matches,** and the page says what it searched for. A trade such as "plumber" is not a misspelled town.
- **Questions go to the page that answers them** (registration, buses, EQAO, private schools). "Best schools" goes to the guide on comparing schools without rankings. Search never orders schools by results.
- **"GTA" is Toronto, Peel, York, Durham and Halton,** and the page says so.
- **A phone number finds its school** in the browser. What's typed isn't sent anywhere.

## The intake finder · December 22, 2026

- **`/postsecondary/intakes/` lists every status, not two programs.** It uses the college's own program names, so a program that fits no approval is here too. Only one that surely fits an approval can be saved.
- **Start and status must be true of the same line.** "September 2027" and "Open" never match a program that is open only in January. A status with no date (Mohawk) stays in the list for every start, says "Start date not given", and is counted in a note.
- **One result for each page a college has.** Algonquin gives some programs an online page and a campus page with different statuses. Each gets its own result and link, and the program counts once.
- **A credential the college doesn't name** comes from the approval its program surely fits. The rest sit under "Other or not named", and a credential filter says how many it left out.
- **A school's name means that school.** In both program searches a full name lists only that school ("University of Toronto" isn't Guelph for its Toronto campus). A school with no list here gets "This site has no program list for …" and a link, never "nothing matches" or a respelling ("mcmaster" was read as "master"). `schoolNamed` in `ps-query.js` does this. The main results page links the college or university a search names, as the suggestions already did. A town alone ("Ottawa") stays a search for its schools.
- **A link to a place on a page lands there** after a script changes the page's height (`arriving` in `lib.js`). Back and reload keep the reader's place.
- **All 47 schools are on the page.** A college with no statuses shows why, from `NO_STATUS` in `site/ps_intakes.py`. The build stops when a college has neither a file nor a reason.
- **Universities show a count of listed programs, never a status.** A listing doesn't say a program is taking applications.
- **French subject names reach the English lists.** Schools list most programs in English, so `ps-query.js` maps "soudage" or "soins infirmiers" to the English words. A key goes in that table once: a repeated one replaces the first. A word that is also English ("commerce") stays out, because it would widen an English search.
- **The two detailed records stay as examples.** Requirements for every program would be thousands of facts to read twice each year, so the page links to each school instead.
- **The data's version stamp now covers the status and degree files.** Before, a monthly refresh changed no address, so a returning visitor could keep last month's statuses.

## Pages hold still while they load · December 23, 2026

- **Room is held for results that a script draws.** Put `data-wait="results"` on the box, `data-hold` on a form that stays hidden until its script is ready, and call `settled()` (`lib.js`) when the results or an error show. What follows the box shows with the results, or after eight seconds if the script never comes.
- **`theme.js` marks the page before first paint:** `js` when scripts run, and `asked` or `unasked` for whether the address holds a question. Without JavaScript no room is held.
- **The target is a layout shift under 0.05** on a slow connection, at phone and desktop widths. `tests/e2e/steady-pages.spec.js` checks it with every script and data file slowed.
- **Wide tables are measured together, then changed together** (`fadeAll` in `app.js`). Measuring and changing them one at a time made the browser lay out the Toronto board page again for every table, which froze a slow phone for over a second.

## Who can enrol, and other parents' questions · December 23, 2026

- **`site/board-admission.json` holds what each Catholic and French-language board says** about who can enrol, for elementary and high school. Two readers read every page and a third look settled the seven differences. `site/board_admission.py` stops the build when an answer has no text, no page or one reader.
- **The site repeats the board and never decides.** "Not stated" and "we couldn't read this site" are written as exactly that. Eight boards refuse automated reading and wait for a person.
- **The rule shows in the open** on every school and board page it applies to, not inside a folded card. English public boards have no such rule, so they show nothing.
- **`/guides/who-can-enrol/` and `/guides/schools-outside-your-area/`** list every board. The second is built from the `transfer` records already in `site/board-info/`; a board where we found no page is listed as that, never as "not allowed".
- **"Which school is yours?" names the boards we have no map for.** Only seven boards publish areas we can test an address against, so a card with only those read as the full answer. It now lists the board of the nearest school in each system within 40 km.
- **A town's search lists its boards** by number of schools there, because most boards don't have the town in their name.
- **A question's small words count for nothing only when a guide is understood.** "How do I know which school my child goes to" reaches the answer; a school whose name has those words is still found by name.
- **A shortlist link carries its schools after the `#`,** which browsers never send to a site. Opening one shows the list and saves nothing until asked.
- **A list that can't be saved says so** (private windows and some settings block it). The link stays in the address bar, because it is then the only copy. A number in a link that no school has is counted, not shown as a row that leads nowhere.
- **A question the school list can't answer leads to a page that can:** calendars and PA days, a concern at school, school boards, newcomers. They lead to the board list, whose pages hold the dates and contacts. Homeschooling, tutoring, summer school, meals, uniforms and vaccines have [their own guide](#common-questions-and-filter-boxes--december-24-2026).
- **A postal code among other words says where, and the other words say which schools.** A school's name beside a code is still searched as a name. A code nobody can place shows its area's schools.
- **A board matched only by its town must be the one meant.** "Ottawa school board" means the town, so all its boards show, not only the Catholic one that has just the town's name.
  Asked for in French ("french school board toronto", "conseil scolaire de Toronto"), a board whose own name is an English one gives way to the town's French boards, or to all of them when only the words are French.
- **"Application" and "deadline" are read by their neighbours.** Beside a grade, a program or Catholic they mean registering for school; otherwise they lead to the college and university dates.
- **An ordinary word is never respelled.** The spelling help changes a word only when nothing matches it, and it turned "lunch program" into "launch program" and "does" into "doués". `ORDINARY` in `site/static/js/spelling.js` lists words that are right as typed. Add to it when a correction reads as nonsense.
- **Names in use live in one place for each kind, and are for searching only.** School boards: `ALIAS` in `site/static/js/school-query.js`, which the generator also reads for the filter boxes. Colleges and universities: `aliases` in the records when a source gives the name, `IN_USE` in `site/ps_names.py` for everyday short forms ("U of T"). Every search box uses the same lists.
- **Short rows of cards fill their last row.** Three, four and seven cards have their own rules in `app.css`, tested by `tests/e2e/card-rows.spec.js`. A long list (a dozen cards or more) may end part way.

## For organizations, and what every column means · December 23, 2026
- **One list, three uses.** `site/data_dictionary.py` describes every column of every download. It makes `/data/dictionary/` in both languages and `/data/datapackage.json` (Frictionless), and the build stops when a file's header and the list differ. A new or renamed column needs its line there first, and a line on What's new.
- **Values are described as published, not tidied.** EQAO writes "<1" for a blank-answer rate, so `missing_pct` is text. Rows for 2016-17 cite the Ministry's file titled 2015-16 because that file holds those results.
- **No byte-order mark on the bulk files.** Excel would open accents correctly, but programs would read the first column as `\ufeffbsid`. The dictionary explains Data > From Text/CSV instead, which also keeps the first zeros of school numbers.
- **The organizations page promises only what is true:** one person, no contract, no support line, no promise of uptime. The search box is plain HTML, so an organization's own privacy review has nothing of ours to assess, and `frame-ancestors 'none'` stays.
- **The feed is Atom, one per language,** written from `site/whats-new.json`. An entry's id comes from its date and English title, so correcting its text doesn't show it to readers again; changing the title does.
- **`/data/` holds files and pages.** Files have one address for both languages; `/data/` and `/data/dictionary/` are pages with a French version (`_DATA_PAGES` in `site/i18n.py`, `SHARED` in `lib.js`). Until now every French link to the Data page opened the English one.

## Safeguards, supervision and early presses · December 23, 2026
- **Ontario's own list settles supervision.** Four boards' sites refuse automated reading, so their supervision waited for a person. Ontario's [school board oversight](https://www.ontario.ca/page/school-board-oversight) page can be read now (ontario.ca used to refuse), and lists exactly the eight boards. Two readers agree. It replaces "never ontario.ca" in S3: a board's own page still comes first, because it gives the start date and is updated sooner. No start date is shown for the four: Ontario prints only a month for two of them, and page dates for the others aren't start dates.
- **GitHub runs what it can:** the Python tests that need no built data, French coverage and file syntax, on every pull request. The built data isn't in the repository, so the full check stays on the owner's machine.
- **The last three releases are kept** (`releases/`, git-ignored, about 150 MB each), named only once the live site shows them. `scripts/rollback.sh` checks that an archive is whole and holds the release asked for before it sends anything.
- **A press counts even before the script loads.** "Compare" and "Add to shortlist" joined the other `data-early` buttons: on French pages the scripts can finish after the page counts as loaded, and a slow test machine lost the press just as a slow phone would. `html[data-ready]` says the shared script has run, and tests wait for it.
- **HANDOFF holds only what is open.** The old notes are in `docs/history/`, unchanged, and the lessons in `docs/LESSONS.md`.

## Readings: degrees, graduation rates, bell times · December 23, 2026
- **160 university programs gained a degree.** Two readers read each program's page, or the calendar page it links to. Where they differ, only the degree both name is kept. Ten pages one reader couldn't open got a third look. 75 programs still name none: the page doesn't say, or only a testimonial does. Visual Arts at Western stays empty because its BFA covers one of several streams.
- **Graduation rates come from one method only.** Carleton, Waterloo, Windsor and Laurier publish the Ministry's figure (first-year students, seven years). Queen's and Guelph publish the CSRDE figure, which counts a narrower group, so it would look better for no real reason: left out. Older cohorts (Algoma 2007, Lakehead 2008, Laurentian 2013) and Western's six-year "about 86%" are left out too. "Full-time" came out of the sentence, because three of the four don't say it.
- **Waterloo Catholic bell times 2026-27:** both readers agree on all 54 rows. St Don Bosco isn't on the board's list, and its page says so.
- **"UTSC" and "UTM" are search names** on the campus record (`short_name`, with a source), never shown in place of the campus's name.
- **A link that opens a folded list now stays put.** The browser's own smooth scroll added its last step after the site's jump: 2,600 pixels at full speed, 6,000 on a slow phone. `land()` in `lib.js` holds the place until it settles, or until the reader scrolls.

## French compared with the English · December 23, 2026
- Five agents read all 4,600 translated strings against the English and proposed 99 fixes for meaning, official terms and grammar. 93 were applied. Six were turned down: "certificat postdiplôme" (the Ministry's own list says "certificat d'études supérieures" 1,269 times and "postdiplôme" 16), "doué" for "surdoué", and a Statistics Canada category name nobody could check.
- **Terms to keep:** immersion en français, français intensif, présélection, région postale, secteur de fréquentation, droits de scolarité, taux d'obtention du diplôme, diplôme de niveau avancé, préposé aux services de soutien à la personne, SISOn, Centre pour l'enfant et la famille ON y va, and "Notre méthode" for the How it works page.
- A no-break space is put before : ; ! ? and inside « » when the catalogue loads (`site/i18n.py`), so write ordinary spaces in the files.
- Pages still say that no person has reviewed the French, because that is still true.

## Common questions, and filter boxes · December 24, 2026
- **`/guides/common-questions/` says only what two readers found** on 30 official pages. `site/common-questions.json` holds each page, what it says and a few of its words; `site/common_questions.py` stops the build without two readers. The guide's own sentences are in `guide-common.html` and go no further than those facts.
- **A board's rule is named as that board's rule.** There is no province-wide page we could read on uniforms, night school or homeschooling dates, so the guide says "Halton's public board" and "at the two boards we read", never "in Ontario".
- **A page that refuses automated reading is linked, never repeated.** ontario.ca refused on December 24, so its pages on homeschooling, meals, vaccines and finishing high school as an adult are under `links`. School meals therefore says who to ask, and nothing about cost.
- **The CAEC card doesn't say what it leads to.** TVO ILC's own pages differ on college and apprenticeship, so the guide says to check with the college, trade or employer first.
- **Words that are also in school names stay in the search** (`keep` in `school-query.js`): "adult high school Ottawa" shows the school and the guide. "Online nursing" isn't one of these phrases, so programs still answer it.
- **"Home school" has two meanings.** Boards use it for the school an address is given, so it shows both guides; "home school area" shows only the second.
- **A word is put right in two steps** (`mendQuery` in `school-query.js`, used by the suggestions and the results page alike). First the words that say what is asked, each only if it then means something. Then what is left: a place first ("vaccines hamiltn"), unless a school's name is nearer ("eqao markvile" is Markville, not Markdale) or the other words belong to it ("bus st veronca"); else a school's name ("bell times lisgr"). A word of any phrase in `SAYS` is spelled right and never changed: "registration date" had become "dame". Beside a subject of the common questions guide only a name of six letters or more counts ("uniforms brebuf"), because a short word there is usually an ordinary one: "how many vaccines" must never become "how mary vaccines". Everyday words that are one letter from a name go in `ORDINARY` in `spelling.js`.
- **Corrected words are shown as they were typed** (`asTyped()` in `lib.js`): "école d'été Hamiltn" becomes "école d'été Hamilton", not "ecole dete hamilton". After d' or l' the word is put right by itself and the article goes back (`mended()` in `search.js`), so "écoles d'Otawa" finds every Ottawa school.
- **The suggestions count First Nation schools the way the results page does,** so the row never promises schools the page would not show.
- **The suggestions and the results page ask one function for colleges and universities** (`findColleges()` in `search.js`). Each had its own copy, so "mcmaster nursing" found McMaster on the page and nothing in the box. After a correction it is asked again with the words put right. A kind in the words counts: "colleges in Toronto" lists colleges only, "Hamilton university" McMaster.
- **Only a board's own name is put right, never the words beside it** (`boardsIn()` in `school-query.js`). Respelling the whole search turned "port perry durham dsb" into "parry" and lost the school.
- **An ordinary word may still be a slip, but only at the end** of `mendQuery`: when nothing else can be put right and it then makes a whole town ("Barre") or two words side by side in a school's name ("note dame"). "Shorts" and "play therapy" make neither, so they stay.
- **A county is never read as the town of that name.** The town of Perth is in Lanark County and the town of Wellington in Prince Edward County. A region may be ("Thunder Bay region").
- **A shortened list on a phone opens when its filter is in use**, whichever script loads first (`phone-fold.js`, `filter.js`). It used to hide the matches of words typed early: "Showing 1 of 423", and none shown.
- **A question in the plural is about all of them.** "Colleges in Vaughan" has none to show, so it gives the list of every college and university rather than high schools. "Windsor college" shows the ones there first, then the schools.
- **"Peel region" and "Simcoe County" mean that area's public and Catholic boards** (`regionBoards()` in `school-query.js`), and the page names them. With "French", it is the French-language schools in those boards' towns. Where the public board has another name (Wellington County is Upper Grand's), nothing is guessed, because the Catholic board alone would be half an answer.
- **Beside a postal code the other words are put right by themselves,** so "Otawa, ON K1N 6N5" shows the schools near K1N 6N5. The suggestions give a total only when the results page lists the same schools.
- **Slips that begin a school's name** ("high schol" found only St. Scholastica) are listed in `SLIPS`, each only beside the words that show what was meant.
- **A box that filters a list corrects spelling only when nothing matches,** and says what it is showing. A postal code that matches nothing falls back to its first three characters, then two; with a kind of school beside it ("montessori P6A 3M7"), to that kind everywhere. The rule is `respell()` in `spelling.js`, shared by every list.
- **SHSM sectors are found by everyday words** (`WORDS` in `site/shsm.py`). They are for searching only and never shown: the Ministry's names stay as they are.
- **On a phone, "More guides" is a list of titles,** one line each. Ten guides as full cards added about 2,300 px to the end of every guide; the descriptions are on `/guides/`.
- **A pause has its own date.** `paused` on a page in `site/common-questions.json` shows the line about TVO ILC registrations; delete it when they reopen.
- **A subject colleges teach too keeps its programs.** "Nutrition program" and "food program" show the meals guide and the college programs.
