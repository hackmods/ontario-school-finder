# Colleges and universities (`site/post-secondary/`)

Ontario's 24 public colleges and 23 public universities have a list of their own (`/colleges-universities/`) and one
page each (`/college/<id>/`, `/university/<id>/`), apart from schools. City and postal-area pages list the campuses
there, the Map can show them (off until ticked), the search box suggests them in their own group, and every high
school page (provincial and First Nation) names the nearest college campus and the nearest university campus.
Why and what the owner decided: [DECISIONS.md](DECISIONS.md#colleges-and-universities-2026-12-08).

## Rules

- **Listed apart, never ranked.** School Compare stays separate. The separate [postsecondary comparison](../site/templates/ps-compare.html) follows the [2026-12-15 decision](DECISIONS.md#postsecondary-discovery-2026-12-15). Each comparable figure is shown
  beside the figure for all Ontario colleges or all Ontario universities, from the same file.
- **Never in a school figure.** Institutions are not in `schools-index.json`, medians, similar schools,
  nearest-school areas, board areas or school Compare. The nearest campuses live in `post-secondary.json` (`near`), not in
  the school files, so `scripts/diff_provincial.py` stays clean.
- **Nearest campuses on school pages** include open main and branch campuses, excluding partners and affiliates. The map and program search can use other open, mapped physical sites. A campus is measured to its pin. One with no pin yet is measured
  to a point inside its town postal area (`town_points`) and the page says "about": otherwise a St. Catharines
  high school was told its nearest university was in Hamilton, because Brock's own address can't be placed. A
  rural postal area (second character 0) is too large to stand in, so a campus there with no pin is left out.
- **Each name from its own file.** `names` holds each file's exact spelling (`mcu`, `kpi`, `ougs`, `osap`,
  `psis`, `ucass`; colleges also `pfos`, the College code in the Ministry's program list, pipeline/college_programs.py); `osap_also` holds earlier OSAP spellings (UOIT, Ryerson). A row that matches nothing stops
  the build. A legal name or former name is shown only with its source (`legal_name_source`, `aliases_source`).
- **No copied programs from ontariocolleges.ca or OUInfo.** Their terms forbid reuse or they refuse automated reading, so
  each page links to the institution's own pages, ontariocolleges.ca or OUAC, and OSAP. The one program list is the
  Ministry's own open file of approved college programs (Open Government Licence – Ontario): "approved", never
  "offered", with no program-level link to ontariocolleges.ca, and the field mix is a share of programs, not students.
- **Suppressed is null, never 0.** The Ministry suppresses counts under 10 (`*`); a total with some suppressed parts
  is shown as "at least". KPI `*` and OUGS `x` become null with a reason.
- **Never guess an address.** An address comes from the institution's own page (URL and date read) or a named
  building in the broader public sector energy file, and a second reader re-read it. A pin needs the Natural
  Resources Canada geolocator to answer with the street address itself (same number, street name, type, direction
  and city: `same_street` in `pipeline/geocoding.py`, which the school geocoders use too) inside the campus's own postal area or within 1.5 km of it (a big campus's postal code
  often belongs to the area next door: Laurentian's P3E, St. Lawrence Kingston's K7L). Every answer is read, not
  just the first, and an error answer is never cached (`pipeline/cache/geocode-campuses.json`). Otherwise the
  campus is listed with no pin, and `pipeline/report.md` says why.

## Where everything lives

| What | Where |
|---|---|
| Hand-kept records: names in every file, language, website, admissions page, each campus's kind, status, address and source | `site/post-secondary/institutions.json` |
| Sources (`college_enrol` … `ps_pages`, briefs 27–34; Statistics Canada 36–38; SMA, skipped, 39; college programs 40; CIP titles 41) | `pipeline/sources.py` (`COLLEGE_ENROL_RESOURCE` … `PS_PAGES_RESOURCE`, `OSAP_RESOURCES`, `OSAP_PROGRAM_RESOURCES`, `STATCAN_PS_RESOURCES`) |
| What students study (university enrolment file's CIP, Status, Gender, Tongue and Country sheets) | `pipeline/ps_detail.py` |
| Statistics Canada tables (full-time/part-time, credentials awarded, teaching staff) | `pipeline/ps_statcan.py` |
| Statistics Canada earnings of graduates, 2 and 10 years after (37-10-0281-01, -0285-01) | `pipeline/ps_earnings.py` (refresh each June; `ps_statcan_members.py` checks its member ids) |
| Loaders, checks, geocoding, nearest campuses, outputs | `pipeline/postsecondary.py`, called from `pipeline/build.py`; address matching in `pipeline/geocoding.py` |
| Built data | `site/data/post-secondary.json`, `site/data/geo/post-secondary.geojson`, `site/data/downloads/colleges-universities.csv` |
| Pages | `site/generate.py` (`load_postsecondary`, `ps_page`, `ps_index`, `ps_near_view`), `site/templates/postsecondary*.html`, sections in `city.html`, `fsa.html`, `school.html`, `school-fn.html` |
| Map and search | `addCampuses` in `site/static/js/maps.js`, `drawCampuses` in `explore.js`, `searchPostSecondary` in `search.js` (`/data/post-secondary-index.json`) |
| Report | `pipeline/report.md`, "## Colleges and universities" (campuses with no pin, and why) |
| College programs: the Ministry's approved list (F2-F6): loader, field titles, the Programs section on college pages, the search page | `pipeline/college_programs.py` (`site/data/college-programs.json`, `downloads/college-programs.csv`); official CIP series titles `pipeline/cip_titles.py` (source `statcan-cip-2021`, Statistics Canada's classification CSVs); `ps_programs_view`, `ps_programs_index`, `ps_programs_page` in `site/generate.py`; `#programs` in `postsecondary.html`; `postsecondary-programs.html`, `static/js/programs.js`, `/data/college-programs-index.json` (written by generate.py, versioned `?v=`); French `site/i18n/fr/college-programs.json`, `js-programs.json` |
| "After high school" guide: Ontario's transitions file (brief 35) | `pipeline/transitions.py`, `site/data/transitions.json`, `transitions_view` in `site/generate.py`, `site/templates/guide-after-high-school.html` |
| Tests | `pipeline/tests/test_postsecondary.py`, `pipeline/tests/test_ps_more.py`, `pipeline/tests/test_transitions.py`, `tests/e2e/post-secondary.spec.js` |

### The records file

Each institution: `id` (the page slug), `type` (`college` or `university`), the display `name`, `legal_name`,
`name_fr`, and `names`: how each file spells it (`mcu` = the Ministry's enrolment files, `kpi` = the KPI tables,
`ougs` = the graduate survey, `osap` = the default-rate workbook). `language` is `English`, `French`, `bilingual` or
null (not stated on a page we read), with `language_source`.

Each campus: `mcu` is the Ministry's campus label, exactly; `kind` is one of `main`, `campus`, `partner` (a campus run
with a private college, with `partner_name`), `at-other-institution`, `online`, `outside-ontario` or `unclear`;
`mcu: null` is a teaching location the Ministry doesn't list apart: it needs `counted_with` (the Ministry label of the
campus whose count includes it), an address and a source, and may carry a `note` (faculties there) with
`note_source`. A campus may have its own `language` with `language_source` (Glendon). `affiliated` marks a federated or affiliated college; `status` is `open`, `ended`, `paused` or `closing`, and
anything but `open` needs `status_source`. `source` is `{url, read}` or `{energy: {organization, property}}`.

`ignore` lists rows in a figures file that are not one of these institutions (with the reason): for example the
Royal Military College in the OSAP workbook.

## What the build checks (it stops on any of these)

- A college or university, or a campus, appears in the latest enrolment year and not in the records, or the other
  way round.
- A name in a KPI, OUGS or OSAP file matches no record and isn't in `ignore`.
- A column or table title in any file changed (`SchemaChanged`, "expected … found …").
- An energy-file building no longer gives the recorded address.
- An address, language or status has no dated source, or a date in the future.
- A Statistics Canada table's columns change, an institution's `names.psis`/`names.ucass` is not in it, or an
  Ontario institution in it is in neither the records nor `ignore.statcan`; a CIP series has no official title.

## Monthly program review

From the repo root, activate the project environment. Check the Ministry list once a month and repeat the identity review after editing a campus name, address, relationship, source or status.

1. Run `python -m pipeline.ps_identity refresh --refresh-source` for a publisher update or `python -m pipeline.ps_identity refresh` for cached inputs. This previews changes without altering the tracked ledger. An explicit candidate can be read with `--programs path/to/candidate.json`.
2. Review additions, changes, returns and last-listed records against the source and the previous Git version of `site/post-secondary/identity-ledger.json`. A college + source + APS key is a candidate. Ministry codes and titles are unsuitable as unique identifiers. Leading zeros matter. Reordering has no effect. Conflicting evidence stops publication.
3. For an ambiguity, supply `--decisions path/to/decisions.json`. Each object in `approvals` needs `college_id`, `source_id`, `aps` and a reason. Each object in `campuses` needs `institution_id`, `name` and a reason. Use action `keep` with an existing `id` only for a verified continuation, or action `new` for a distinct record. The ledger preserves aliases, previous checksums and the last-listed revision. Record review evidence in the PR.
4. Rerun the preview against the same cached data with `--write` once reviewed. Never initialize over an existing ledger. Commit the reviewed ledger with the input changes. Run `python -m pipeline.build` and `SKIP_PIPELINE=1 ./check.sh`, then the clean check when downloads are available. Never manufacture a new snapshot for a failed fetch.
5. Check `/postsecondary/coverage/`, the downloadable CSV files and the English and French profile, search, detail and print paths. `scripts/check_program_pages.py` verifies the source inventory against both languages, alternate links, pagination, titles, sitemap partitions and compact indexes. Previous slugs remain valid. A rename preserves its URL. Last-listed details are excluded from search and sitemaps.

### Data and browser contracts

- `pipeline/ps_discovery.py` defines the shared eligibility rule. The school proximity record names a permanent campus ID. A counted-with campus points at its parent by ID as well as by name. Historical campus headcounts stay on profiles.
- `site/data/college-programs.json` retains the normalized and source credential, approval ID, source list month, full CIP, snapshot revision, changes and coverage. The public CSV retains non-credit rows with a credit flag. Only credit approvals enter the finder. The official [Ontario standards directory](https://www.ontario.ca/page/college-program-standards) is link-only pending reuse review.
- `pipeline/ps_catalogue.py` writes `site/data/post-secondary-evidence.json` for maintainers. It records publisher versions and licences, checksums, permitted outputs, fee purposes and review dates, and enrolment observations. Its academic program groups begin with an individual approval and accept multiple approvals only with evidence of a shared identity. The optional offering, intake and classification relationships are empty without a reviewed source. The [partner guide and private feed process](partner-feeds.md) are separate. No real partner records were active at the December 18 release.
- Ministry headcounts sum visible source cells. Suppressed components make an observed sum a lower bound. Fully suppressed, counted-with and unpublished values have separate reasons. The college workbook specifies full-time fall students. University figures are fall headcounts. PSIS counts fall program enrolments, and its independently rounded published totals are preserved.
- `site/post-secondary/program-search.json` holds each college's own program search, checked by two readers. `site/ps_program_search.py` validates it, cleans the program title and encodes it. `{q}` can follow `?` or `#`. `words: "fr"` searches with the French title. A college that isn't in the file shows its website link alone.
- `site/ps_earnings_view.py` is the one place that profiles and approval pages read graduate earnings from.
- The hub, field and credential lists, paged results and approval records are static HTML. Search loads the compact index on demand. The postsecondary shortlist uses `osf-ps-saved-v1` and stores only item keys and fallback labels. Its bilingual index loads on the shortlist page. Browser geolocation stays in memory. A blocked store disables persistence while browsing and official links remain usable.

## Yearly refresh

1. **Enrolment (each spring).** The Ministry adds a year to the college and university enrolment files on
   data.ontario.ca. Update the resource URLs and ids in `pipeline/sources.py`, run `python -m pipeline.build`, and
   fix each problem it lists: a new campus needs a record (kind, status, and an address with its source if it has
   a building), a campus with no students in the new year needs `status` and `status_source`.
2. **College KPIs and graduation rate** (`KPI_URL`, `COLLEGE_GRAD_RESOURCE`): new files are dated in the file name.
3. **Ontario University Graduate Survey** (`OUGS_RESOURCE`).
4. **OSAP default rates** (`OSAP_RESOURCES`), published on osap.gov.on.ca each year with no licence stated. They are
   shown with the owner's approval of 2026-12-08; recheck the page for a licence or terms each year.
4b. **Statistics Canada** (`STATCAN_PS_RESOURCES`, each November): run `python scripts/ps_statcan_members.py`
   first. It reads each table's current metadata and says whether a new period is out, whether member ids moved
   (they differ between tables: Hearst is 260 in 37-10-0277 and 261 in 37-10-0233), and whether an Ontario
   institution is new; it prints the member list to paste into `sources.py`. Then
   `python scripts/ps_clear_cache.py statcan` (the filtered download asks for "the latest year", so the cached copy
   has to go) and rebuild. Update each resource's `year`.
4c. **OSAP** adds a year each spring: put the new year first in `OSAP_RESOURCES` and move
   `OSAP_PROGRAM_RESOURCES` to it; add any new spelling to `osap_also`. The by-program sheets have held French
   program names as UTF-8 read as code page 850; `python scripts/ps_inspect.py chars` shows each damaged name and
   its repair, and "CAN'T REPAIR" there means the build will stop on it (extend `_CP850_BOX` in
   `pipeline/postsecondary.py` only after reading the original).
5. **Energy file** (`BPS_ENERGY_RESOURCE`): a new reporting year may rename buildings; the build says which.
6. **Transitions to postsecondary education** (`TRANSITIONS_RESOURCES`, each summer): the Ministry adds a Grade 9
   class; the file names carry the month. The build stops if a column, a measure or a region changes.
6b. **College programs** (`COLLEGE_PROGRAMS_RESOURCE`, the Ministry adds a new sheet each month it republishes; the
   build reads it through the CKAN API): the sheet is named for the month (`November_2026`) and that month is
   printed on every college page. The build stops if the sheet, the twelve headers, a College code (`names.pfos`),
   a credential label or a CIP series' official title (`CIP_TITLES_RESOURCE`: its two CSV files, English and French) changes. Check `python scripts/ps_inspect.py sources`
   and clear the cache with `ps_clear_cache.py` if a new file does not arrive.
7. **Addresses**: re-read each `{url, read}` source once a year (a researcher and a second reader, as in
   [board-info-briefs](board-info-briefs/)), and update `read` and `verified`.

## Tools for reprocessing (`scripts/`, read-only unless said)

| Script | Use it to |
|---|---|
| `ps_statcan_members.py [--fresh] [--all]` | check the three Statistics Canada tables against their metadata before a refresh; exit code 1 when `sources.py` needs new member ids |
| `ps_clear_cache.py statcan|osap|enrolment|kpi|ougs|energy|all [--dry-run]` | delete those cached downloads (only those) so the next build reads the publisher's current file |
| `ps_inspect.py sources` | list every post-secondary source, its cached file and URL |
| `ps_inspect.py sheets FILE [-n N] [--grep TEXT]` | dump a workbook's sheets (opens the OSAP files openpyxl refuses), e.g. when the build says a column changed |
| `ps_inspect.py chars [FILE ...]` | show damaged characters in the OSAP sheets and what the build's repair makes of them |
| `ps_inspect.py inst ID [--json]` | print one institution's built record (names, campuses, each block with its Ontario figure) |
| `ps_orf.py [--inst ID] [--unmatched]` | probe: Ontario Research Fund awards by lead institution (OGL – Ontario), matched to the records |
| `ps_t3010.py [--release 2025|2024|all] [--bn BN]` | probe: universities' CRA charity returns (OGL – Canada), with the plausibility flags a source would need |

The probes download into `pipeline/cache/explore/`, which the build never reads, and `ps_inspect.name_index()`
matches a new file's institution names against every name the records hold (display, legal, aliases, each
file's spelling). After any refresh: `python -m pipeline.build`, `python site/generate.py`, then
`python -m pytest pipeline/tests/test_postsecondary.py pipeline/tests/test_ps_more.py` (the built-data gates
need the fresh build).

## Separate sectors and remaining coverage

The [December 18 handoff](plans/postsecondary-handoff-2026-12-18.md) records the release and next reviews. Keep these populations separate from the 47 public colleges and universities.

- **Indigenous Institutes** have a [directory](https://ontarioschoolfinder.ca/postsecondary/other-pathways/indigenous-institutes/) with nine institutions and a selected program list. Six Nations Polytechnic stays outside the public-college OSAP population.
- **Career colleges** have a [2023 archive](https://ontarioschoolfinder.ca/postsecondary/other-pathways/career-colleges/). A dated registration match is still needed for current status and campus results.

Remaining gaps include the following sites and institutions.

- **School boards' adult and continuing education** sites.
- **Dominican University College** had no 2024-25 enrolment and is set aside (`ignore`).

Additional sectors still need a scope decision, appropriate terminology and supporting evidence.
