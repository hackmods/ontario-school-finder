# Ontario School Finder

A free, fast, ad-free website where parents can find Ontario's publicly funded schools by name, city, postal code or street address, and see each school's public results **in context** — next to its board and the province, over several years — with a link to every original source. It also covers First Nation schools, private schools, and Ontario's public colleges and universities, each listed apart.

- No accounts, ads, tracking cookies or analytics. Address search runs in your browser, on files built from Statistics Canada's National Address Register. The only third-party requests are map tiles (OpenFreeMap) and, only for an address or postal code those files can't place, the Government of Canada's geolocation service.
- Your shortlists stay in your own browser.
- No rankings and no single score. Withheld or missing values are labelled, never shown as 0.
- Every page is pre-generated static HTML, so it is fast, cheap to host, shareable, and the core facts work without JavaScript.

**Live at [ontarioschoolfinder.ca](https://ontarioschoolfinder.ca).** Not affiliated with EQAO, the Ministry of Education or any school board.

![Ontario School Finder home page: the menu, the search box and a map of southern Ontario with a dot for each school](evidence/brand-home-1280-light.png)

What's on it (counts from the December 19, 2026 build, 26,162 pages in all):

**Schools**

- **A page for every publicly funded school** (4,945): EQAO results since 2016-17 next to the board and Ontario medians, enrolment since 2011-12, students by grade, class sizes, French, AP, IB and SHSM programs, student context, child care and EarlyON nearby, the nearest schools and campuses, and its attendance area (the board's official boundary where one is published, otherwise a clearly labelled estimate).
- **First Nation schools** (75), with pages of their own. Ontario publishes no results for them, so none are shown or estimated.
- **A private school directory** (1,593), kept apart and never compared.
- **Board pages** (84) with official board results, spending per student and other context, plus **city and town pages** (715) and **postal-area pages** (522) with census figures.
- **Compare** up to six schools on every measure, with a share link, CSV download and print layout, and a **shortlist** saved only in your browser.
- **A province-wide map** with filters and labelled area layers, and **search** by name, city, postal code, street address or your location (never stored or sent).
- **Guides**: EQAO results, comparing schools without rankings, French Immersion entry by board, AP and IB schools, SHSM sectors, and what comes after high school.

**Colleges and universities**

- **A page for each public college** (24) **and public university** (23): campuses, enrolment, graduate outcomes and OSAP loan default rates. Nine Indigenous Institutes are listed too.
- **Approved college programs** and **university subjects**, searchable by name or field. "Approved" is never shown as "offered".
- **Planning tools**: application dates, a costs and aid planner, a comparison, a postsecondary shortlist with a guidance report to print, and pages on careers, trades and transfer.

**The whole site**

- **How it works** (`/methodology/`) lists every source with its licence, retrieval date and how each number is built. There is also a glossary, data downloads and a What's new page.
- **In English and French**: every page also exists at `/fr/…`, with an EN/FR switch. The French is a machine
  translation, labelled as unreviewed on every page; English is the reference. Translations live in
  `site/i18n/fr/*.json` (interface) and `site/board-info/fr/` (board records); see [docs/i18n-brief.md](docs/i18n-brief.md).

## How it fits together

```
pipeline/   Python: download the public datasets, validate every column, clean, join, build map layers
            -> site/data/*.json + site/data/geo/*.geojson + pipeline/report.md
site/       Python page generator (Jinja templates) + vanilla JS/CSS + self-hosted MapLibre GL
            -> site/dist/ (one page per school, board, city, postal area, college and university, in both languages)
tests/e2e/  Playwright tests and evidence screenshots
deploy/     nginx config (strict CSP, caching, gzip) for the Docker image
check.sh    the definition of done: clean rebuild + every test + screenshots
```

### Data sources

The main sources. `/methodology/` on the site lists every file, with its licence and the date it was retrieved.

| # | Source | Used for | Licence |
|---|--------|----------|---------|
| 1 | Ontario *School information and student demographics* (9 files: 2015-16, 2017-18 to 2024-25) | school list, coordinates, EQAO results 2016-17 to 2024-25, student context | OGL – Ontario |
| 2 | Ontario *public school contact information* (Nov 2026) | phone, email, website, open status, opening date | OGL – Ontario |
| 3 | EQAO *Open Data* achievement results (2025-26) | school results for the year the Ministry's school file doesn't have yet | OGL – Ontario (used under licence) |
| 4 | Ontario *School board achievements and progress* (May + Nov 2026 releases) | official board results, credits, graduation | OGL – Ontario |
| 5 | Ontario *public schools enrolment* (2011-12 to 2024-25) | enrolment trend | OGL – Ontario |
| 7 | Statistics Canada 2021 FSA boundary file | postal-area outlines | Statistics Canada Open Licence |
| 9 | Statistics Canada 2021 Census Profile by FSA (Census Profile API) | area context | Statistics Canada Open Licence |
| 10 | Ontario *Licensed child care facilities* (Sept 2026) | child care at each school's address and in each area | OGL – Ontario |
| 11 | Attendance boundaries from 7 boards' own public map layers (Waterloo Region DSB, Hamilton-Wentworth DSB, Simcoe County DSB, Grand Erie DSB, Dufferin-Peel CDSB, Kawartha Pine Ridge DSB, Halton CDSB) | official attendance area on school pages and the Map | **No licence stated**: shown while we ask each board for permission, removed on request ([docs/attendance-boundaries.md](docs/attendance-boundaries.md)) |
| 12 | Ontario *School enrolment by grade* (2017-18 to 2024-25) | students in each grade | OGL – Ontario |
| 13 | Ontario *Elementary class size* (2007-08 to 2025-26) | class sizes per school, 19 years | OGL – Ontario |
| 14 | Ontario *Public schools offering French as a Second Language programs* (2024-25) | Core, Extended French and Immersion per school | OGL – Ontario |
| 15 | Ontario *Specialist High Skills Major program list* (2025-26) | SHSM sectors per high school | OGL – Ontario |
| 16 | Ontario *Suspension and expulsion rates by school board* (to 2021-22) | board context | OGL – Ontario |
| 17 | Ontario *School board financial reports* (2024-25 financial statements) | spending per student by board | Licence not specified (owner chose to use it) |
| 18 | Ontario *French as a Second Language enrolment* (2024-25) | FSL enrolment by board | OGL – Ontario |
| 19 | Ontario *EarlyON Child and Family Centre locations* (Nov 2026) | EarlyON programs by postal area | OGL – Ontario |
| 20 | Ontario *Student Nutrition Program sites* (Dec 2017) | shown as **historically listed; current availability unverified** | OGL – Ontario |
| 21 | EQAO *Open Data* student questionnaire results (2025-26, with 2022-23 to 2024-25 where the question is unchanged: Grades 3, 6, 9, OSSLT) | "Student experience": a few questions per grade, school vs whole board vs Ontario, earlier years beside it | OGL – Ontario (used under licence) |
| 22 | Ontario *Private school contact information* (Nov 2026) | a private school directory kept apart from publicly funded schools: name, address, level, diploma credits; never compared | OGL – Ontario |
| 23 | Natural Resources Canada *Aboriginal Lands of Canada Legislative Boundaries* (reserves) | the outline of each First Nation community with a school on this site, and the point used for distances when a school has no agreed pin | OGL – Canada |
| 24 | Ontario Regulation 261/19 (Reciprocal Education Approach), Table 1 | the First Nation schools a student can attend under the Reciprocal Education Approach, transcribed by hand | Reproduced under the King’s Printer for Ontario’s permission; not an official version |
| 25 | College Board *AP Course Ledger* (2026-27, read in a browser 2026-12-03) | which schools have authorized Advanced Placement courses, and which courses; a dated snapshot in [pipeline/programs/](pipeline/programs) | **No licence stated**: only the facts (which school, which course) are copied |
| 26 | *IB Schools of Ontario* member list | which schools offer International Baccalaureate programmes (Primary Years, Middle Years, Diploma, Career-related) | **No licence stated**: only the facts are copied |
| — | Statistics Canada *National Address Register* (June 2026, Ontario) | address and postal code search in the browser | Statistics Canada Open Licence |
| — | Ontario *Transitions to postsecondary education* (2026) | what students do after high school, by region | OGL – Ontario |
| — | Ontario *College enrolment* and *University enrolment* (2012-13 to 2024-25) | enrolment at each college and university | OGL – Ontario |
| — | Ontario college *Key Performance Indicators* (2015-16 to 2022-23) and *Ontario university graduate survey* (2022-23) | graduate outcomes | OGL – Ontario |
| — | Ontario *OSAP default rates* (2021 to 2023) | loan default rates by institution and program | OGL – Ontario for 2021; later files reproduced under the King's Printer for Ontario's non-commercial terms |
| — | Ontario *public college programs* (Nov 2026) and *university non-degree program classifications* (May 2025) | which programs each institution is approved to offer | OGL – Ontario |
| — | Statistics Canada postsecondary tables: enrolment, graduates, teaching staff, tuition, graduate earnings and apprenticeship, plus the program classification (CIP 2021) | college, university and trades context | Statistics Canada Open Licence |
| — | Ontario *broader public sector energy use* (2024) | some campus addresses | OGL – Ontario |
| — | Colleges' and universities' own pages, read by hand ([docs/post-secondary.md](docs/post-secondary.md)) | campuses, contacts, dates and services | **No licence stated**: only facts are copied, each with its page and date read |
| — | Hand-checked board pages: 64 of 72 district school boards plus 11 of 12 school authorities ([site/board-info/](site/board-info), [docs/board-info.md](docs/board-info.md)) | registration, address lookup, Immersion entry, boards' own AP and IB lists ([docs/program-sources.md](docs/program-sources.md)), transfers, transportation rules, special education, accessibility, plans, involvement | Linked and summarised, not copied |

EQAO results are split into two eras that are never joined: EQAO started new trend lines in 2021-22, so charts, "change since" sentences and Compare use 2021-22 onward, and 2016-17 to 2018-19 are listed separately ([pipeline/eras.py](pipeline/eras.py)).

Skipped: #6 *Board service area* (listed as "under review" with no files) and #8 census subdivisions (only needed for #6). Details and retrieval dates are on `/methodology/` and in `pipeline/report.md`.

## Branding

Field Guide is the selected trillium logo. All three retro designs, editable SVG masters, previews and complete web assets are preserved in [branding/](branding/README.md). Use `npm run brand -- --brand field-guide` (or `civic-trillium` / `common-bloom`) to select and regenerate the artwork, then rebuild the site before publishing.

## Run it

Requirements: Python 3.11+ (tested on 3.14), Node (tested on 24; it builds the address search files and share pictures as well as running the tests), Git Bash on Windows. The first run downloads a 1.7 GB address file.

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt     # .venv/bin/pip on macOS/Linux
npm install                                        # Playwright
npx playwright install chromium                    # the browser the tests and share pictures use
./check.sh                                         # full clean rebuild + tests + screenshots
```

Quicker loops:

```bash
.venv/Scripts/python -m pipeline.build        # reuse downloaded files in pipeline/cache
.venv/Scripts/python site/generate.py         # rebuild pages only
SKIP_PIPELINE=1 ./check.sh                    # tests + screenshots on the current data (allow 25 minutes)
.venv/Scripts/python scripts/serve.py 8078    # preview site/dist (serves .mjs modules correctly)
SLOW=1 npx playwright test tests/e2e/links.slow.spec.js   # check external source links
```

Generator settings (environment variables): `SITE_URL`, `CONTACT_EMAIL`, `CORRECTIONS_URL` (default: this repo's Data correction issue form), `REPO_URL` (footer link), `OPERATOR`, `SUPPORT_URL` (optional tip-jar link on /about/#support; default Buy Me a Coffee, `off` hides it).
The public contact address is never committed: set `CONTACT_EMAIL` in your own environment (once, e.g. as a Windows user variable)
so every rebuild includes it. To rebuild pages and deploy in one step: `bash scripts/publish.sh`.

## Deploy

The site is a folder of static files. It is served by nginx in a small Docker image on CapRover:

```bash
./check.sh                      # the definition of done; there is no CI
bash scripts/publish.sh         # run from main: rebuilds, checks the counts, deploys, waits for the live site to show the new build
```

Live at **https://ontarioschoolfinder.ca** (CapRover app `ontario-schools`, also reachable at ontario-schools.behind7proxies.com). DNS is on Cloudflare: apex and `www` are A records to the CapRover server, **DNS only** (not proxied) so CapRover can issue Let's Encrypt certificates. There is no wildcard record, and a CAA record limits certificates to Let's Encrypt (plus the authorities Cloudflare adds for its own edge certificate). CapRover's own "Force HTTPS" and "redirect domain" settings must stay **off** for the app: the site's nginx sends http, `www` and the behind7proxies address to the https apex in one 301, and CapRover's versions add a temporary 302 through `http://`. If they are turned back on, re-run the script below. To (re)attach the domain, enable HTTPS, redirect `www` and the behind7proxies address to the apex, rebuild canonical URLs and deploy:

```bash
scripts/connect-domain.sh            # defaults: ontarioschoolfinder.ca ontario-schools
```

It also works on any static host (GitHub Pages, Cloudflare Pages) by publishing `site/dist`; copy the headers from `deploy/security-headers.conf`.

## Updating the data

Run the pipeline again. It re-downloads every source, checks every column it reads, and **stops with an expected-vs-found message if a file changes** instead of guessing. New yearly files are added in `pipeline/sources.py` (one line each).

## Documentation

There is no wiki: everything is in [docs/](docs), so it changes with the code.

- [PLAYBOOK](docs/PLAYBOOK.md): standards, sources already wired, calculations and useful scripts. Start here.
- [HANDOFF](docs/HANDOFF.md): how to release and go back, what is open, and what is due when. Read it before changing the pipeline or deploying.
- [LESSONS](docs/LESSONS.md): traps that cost time.
- [DECISIONS](docs/DECISIONS.md): where this build departs from the original brief ([idea.md](docs/idea.md)), and why.
- [Colleges and universities](docs/post-secondary.md), [First Nation schools](docs/first-nation.md), [board records](docs/board-info.md), [attendance boundaries](docs/attendance-boundaries.md) and [permissions](docs/permissions.md).

## Corrections, issues and security

- Spotted a wrong number or a school in the wrong place? Use the **Report a correction** link on any school page, or open a
  [data correction issue](../../issues/new/choose). See [CONTRIBUTING.md](CONTRIBUTING.md).
- Found a security problem? Please report it privately: see [SECURITY.md](SECURITY.md).

## Copyright and reuse

© 2026 Ryan Morris. All rights reserved. The code is public so anyone can see how every number is built, but it is
**not** released under an open-source licence: please ask before copying or reusing it.

The data belongs to its publishers and keeps their licences (listed in the table above and on `/methodology/`): mostly the
Open Government Licence – Ontario and the Statistics Canada Open Licence. The generated data files (`site/data/`) and the
downloaded sources (`pipeline/cache/`) are not stored in this repository; the pipeline fetches them from the original
publishers. School boards' attendance boundaries are shown on the site with each board's credit and are not redistributed here.
