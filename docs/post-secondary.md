# Colleges and universities (`site/post-secondary/`)

Ontario's 24 public colleges and 23 public universities have a list of their own (`/colleges-universities/`) and one
page each (`/college/<id>/`, `/university/<id>/`), apart from schools. City and postal-area pages list the campuses
there, the Map can show them (off until ticked), the search box suggests them in their own group, and every high
school page (provincial and First Nation) names the nearest college campus and the nearest university campus.
Why and what the owner decided: [DECISIONS.md](DECISIONS.md#colleges-and-universities-2026-12-08).

## Rules

- **Listed apart, never ranked.** No sorting by any figure, no league table, no Compare. Each figure is shown
  beside the figure for all Ontario colleges or all Ontario universities, from the same file.
- **Never in a school figure.** Institutions are not in `schools-index.json`, medians, similar schools,
  nearest-school areas, board areas or Compare. The nearest campuses live in `post-secondary.json` (`near`), not in
  the school files, so `scripts/diff_provincial.py` stays clean.
- **Nearest campuses count every open campus.** A campus is measured to its pin. One with no pin yet is measured
  to a point inside its town postal area (`town_points`) and the page says "about": otherwise a St. Catharines
  high school was told its nearest university was in Hamilton, because Brock's own address can't be placed. A
  rural postal area (second character 0) is too large to stand in, so a campus there with no pin is left out.
- **No copied programs.** ontariocolleges.ca's terms forbid reuse and OUInfo refuses automated reading, so each page
  links to the institution's own pages, ontariocolleges.ca or OUAC, and OSAP instead.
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
| Sources (`college_enrol` … `ps_pages`, briefs 27–34) | `pipeline/sources.py` (`COLLEGE_ENROL_RESOURCE` … `PS_PAGES_RESOURCE`) |
| Loaders, checks, geocoding, nearest campuses, outputs | `pipeline/postsecondary.py`, called from `pipeline/build.py`; address matching in `pipeline/geocoding.py` |
| Built data | `site/data/post-secondary.json`, `site/data/geo/post-secondary.geojson`, `site/data/downloads/colleges-universities.csv` |
| Pages | `site/generate.py` (`load_postsecondary`, `ps_page`, `ps_index`, `ps_near_view`), `site/templates/postsecondary*.html`, sections in `city.html`, `fsa.html`, `school.html`, `school-fn.html` |
| Map and search | `addCampuses` in `site/static/js/maps.js`, `drawCampuses` in `explore.js`, `searchPostSecondary` in `search.js` (`/data/post-secondary-index.json`) |
| Report | `pipeline/report.md`, "## Colleges and universities" (campuses with no pin, and why) |
| "After high school" guide: Ontario's transitions file (brief 35) | `pipeline/transitions.py`, `site/data/transitions.json`, `transitions_view` in `site/generate.py`, `site/templates/guide-after-high-school.html` |
| Tests | `pipeline/tests/test_postsecondary.py`, `pipeline/tests/test_transitions.py`, `tests/e2e/post-secondary.spec.js` |

### The records file

Each institution: `id` (the page slug), `type` (`college` or `university`), the display `name`, `legal_name`,
`name_fr`, and `names`: how each file spells it (`mcu` = the Ministry's enrolment files, `kpi` = the KPI tables,
`ougs` = the graduate survey, `osap` = the default-rate workbook). `language` is `English`, `French`, `bilingual` or
null (not stated on a page we read), with `language_source`.

Each campus: `mcu` is the Ministry's campus label, exactly; `kind` is one of `main`, `campus`, `partner` (a campus run
with a private college, with `partner_name`), `at-other-institution`, `online`, `outside-ontario` or `unclear`;
`affiliated` marks a federated or affiliated college; `status` is `open`, `ended`, `paused` or `closing`, and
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

## Yearly refresh

1. **Enrolment (each spring).** The Ministry adds a year to the college and university enrolment files on
   data.ontario.ca. Update the resource URLs and ids in `pipeline/sources.py`, run `python -m pipeline.build`, and
   fix each problem it lists: a new campus needs a record (kind, status, and an address with its source if it has
   a building), a campus with no students in the new year needs `status` and `status_source`.
2. **College KPIs and graduation rate** (`KPI_URL`, `COLLEGE_GRAD_RESOURCE`): new files are dated in the file name.
3. **Ontario University Graduate Survey** (`OUGS_RESOURCE`).
4. **OSAP default rates** (`OSAP_RESOURCES`), published on osap.gov.on.ca each year with no licence stated. They are
   shown with the owner's approval of 2026-12-08; recheck the page for a licence or terms each year.
5. **Energy file** (`BPS_ENERGY_RESOURCE`): a new reporting year may rename buildings; the build says which.
6. **Transitions to postsecondary education** (`TRANSITIONS_RESOURCES`, each summer): the Ministry adds a Grade 9
   class; the file names carry the month. The build stops if a column, a measure or a region changes.
7. **Addresses**: re-read each `{url, read}` source once a year (a researcher and a second reader, as in
   [board-info-briefs](board-info-briefs/)), and update `read` and `verified`.

## Not listed yet (ready next steps)

- **Indigenous Institutes** (Indigenous Institutes Act, 2017; the Indigenous Advanced Education and Skills Council
  lists them). Six Nations Polytechnic is in the OSAP workbook and set aside in `ignore` for now.
- **Private career colleges**: the Ministry's open list of registered private career colleges and their campuses.
- **School boards' adult and continuing education** sites.
- **Dominican University College** had no 2024-25 enrolment and is set aside (`ignore`).

Each needs its own kind of page and wording, and the owner's say, before it is added.
