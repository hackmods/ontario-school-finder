# Handoff: what is open, what is due, how to release

Updated December 24, 2026. Read this first. Standards and workflows: [PLAYBOOK.md](PLAYBOOK.md). Why things are the way
they are: [DECISIONS.md](DECISIONS.md). Traps: [LESSONS.md](LESSONS.md). Older notes, release by release:
[history/handoff-2026.md](history/handoff-2026.md). Every item of the December backlog and what became of it:
[plans/backlog-2026-12-23.md](plans/backlog-2026-12-23.md).

## Release, and go back

1. `caprover list` should show `captain-01`. If not, the owner signs in: `caprover login -u https://captain.behind7proxies.com -n captain-01`.
2. Check that nothing else is deploying to that server: it is short of memory.
3. From the main folder, on `main`, level with GitHub: `bash scripts/publish.sh` (about half an hour; `INDEXNOW=all` after a
   data refresh). It ends with "Published", or "NOT PUBLISHED" when the live `build.json` doesn't change.
4. Update `OSF_BUILT` in the `captain-01-tools` recovery script, by pull request.

**If a release is bad:** `bash scripts/rollback.sh` lists the last three releases kept on this machine, and
`bash scripts/rollback.sh <date>` puts one back in about five minutes, without a rebuild. `DRY=1` checks the archive only.
Releases before December 23, 2026 weren't kept.

**What checks what.** GitHub runs the tests that need no built data on every pull request (`.github/workflows/checks.yml`,
about 900 Python tests, French coverage, file syntax). The full check (`./check.sh`: data, all pages, browser tests) runs on
the owner's machine before a release. The repository is public with no licence (all rights reserved).

**Is the site up?** GitHub's job asks every 30 minutes but really runs every 4 to 7 hours, because GitHub delays scheduled
jobs. It emails the owner when it fails. For notice within about 10 minutes, the owner can set up
`scripts/uptime-notify.ps1` (commands at its top), or use an outside monitor, which needs an account. Scheduled jobs stop after 60 days without a commit; GitHub
sends a notice and one click restarts them.

## Waiting for a person

| What | Why a person | Where |
|---|---|---|
| Ontario's own pages on homeschooling, vaccines, school meals and finishing high school as an adult. The guide links to them and repeats nothing | ontario.ca refused automated reading on December 24 | `links` in `site/common-questions.json` |
| Eleven boards: kindergarten and French Immersion dates, calendars, who can enrol, support offices. Huron Perth: who can enrol | Their sites turn automated readers away | [Sheet and list](boards-to-read.md) |
| Humber, George Brown, Confederation, Canadore: program statuses, dates, links. Brock, Laurentian, Nipissing, McMaster, Ottawa: undergraduate lists. Brock and Ottawa: graduation rates. Canadore: its KPI page | The same | [Playbook 8 and 9](PLAYBOOK.md#8-undergraduate-program-lists), [KPI brief](board-info-briefs/ps-kpi-pages.md) |
| Send the permission emails and log the replies | They go out in the owner's name | [Drafts](outreach.md), [boundaries letter](attendance-boundaries.md), [First Nations notices](first-nation-outreach.md) |
| Review the French: home, school and board pages first, then the guides | Every string is machine translated. Agents compared all 4,600 with the English on December 23 and fixed 93, but no French speaker has read them | `site/i18n/fr/`, `site/board-info/fr/` |
| Try the site with a screen reader, on a real iPhone, and on paper | Nobody has. Update `/accessibility/` afterwards | |
| Read `/terms/`, `/privacy/`, `/accessibility/` and `/for-organizations/` | They speak for the owner | |
| Confirm that high school students apply through ontariocolleges.ca and OUAC, as each institution page says | Both sites refuse automated reading | `site/templates/postsecondary.html` |
| Compare "What changed in 2026" (student aid, tuition) with Ontario's [February 2026 release](https://news.ontario.ca/en/release/1007034/ontario-investing-64-billion-to-support-postsecondary-sectors-long-term-success-and-sustainability) | The page shows its text only in a browser | `site/templates/_costs.html` |
| Read CMHC's licence before using its rent figures | A legal reading | [permissions.md](permissions.md) |
| How long the server keeps its logs and which country it is in, for the privacy page | Only the owner knows | `site/templates/privacy.html` |
| Social preview picture (GitHub, Settings, General), `ontarioschoolfinder.com`, Bing's "Request indexing" | Account settings | `site/static/img/og.png` |

**Questions only the publisher can answer** (drafts for the first three are in [outreach.md](outreach.md)): whether the university headcount is full-time only; what study
year code "99" means; school numbers in the class-size file; whether four Ottawa nursing rows are Algonquin partnerships;
which Pope Francis school Niagara Catholic's 9:10 to 2:00 bell time belongs to; whether DSBN still has an out-of-area procedure.

**Owner decisions:** Indigenous Institutes on the map (their addresses need reading first), private career colleges, one page
for every school in the City of Toronto.

## Due by date

| When | What | How |
|---|---|---|
| Monthly (GitHub opens an issue on the 1st) | College program statuses | [Playbook 9](PLAYBOOK.md#9-monthly-program-statuses) |
| January, and August | Board dates, who can enrol, supervision. Application deadlines before January 15 and again before offers | [Playbook 10](PLAYBOOK.md), `site/board-dates.json`, `site/board-admission.json`, `site/board-supervision.json` |
| February, and November | AP Course Ledger | [Brief](board-info-briefs/ap-ledger.md) |
| Spring | College and university enrolment (the build stops until the records match) | [post-secondary.md](post-secondary.md) |
| June, and December | Statistics Canada address register | `NAR_RESOURCE` in `pipeline/sources.py`; steps in the [history](history/handoff-2026.md#address-search-2026-12-15) |
| Mid-June 2027 | Seven Indigenous Institute home pages lapse | `site/post-secondary/` |
| Summer | Boundary layers named by school year; the transitions file | `BOUNDARY_LAYERS`, `TRANSITIONS_RESOURCES` |
| September | Key dates and bell times; tuition members (`scripts/ps_statcan_members.py`); next year's application dates; undergraduate lists | [Playbook](PLAYBOOK.md) |
| When Ontario posts them | Final 2025-26 enrolment files (drop `release="preliminary"`), 2026-27 SHSM list, a new EQAO year | `node scripts/newer-data.mjs` lists what is newer |
| April 1, 2027 | St. Lawrence and Fleming plan to merge, if approved. Five campuses are `announced` as closing | `site/post-secondary/institutions.json` |
| August | The 30 pages behind `/guides/common-questions/` (homeschooling, tutoring, summer school, vaccines). TVO ILC's pause on registrations sooner: change or delete `paused` | Two readers, then `site/common-questions.json` |
| Yearly | Schools without a working website link; private school list and links | `node scripts/find-school-websites.mjs`, `python -m pipeline.private` |

## Open engineering items

- **44 of 695 schools in covered boards have no official area.** Most are holding or dual areas, left out on purpose;
  `pipeline/report.md` names them. Ottawa Catholic, the Windsor boards and CS Viamonde have public layers that look old:
  confirm with the board first.
- **University program names with an unclear meaning** are kept as published (Queen's "Special Law", Lakehead "SS.*").
- **College search links** can break when a college redesigns. Boréal, Fanshawe and Sault disallow theirs in `robots.txt`.
- **Some program statuses fit no approval.** `python -m pipeline.college_status` lists them; they show on the college's page only.
- **Lambton** gives start months without a year. Write a reader when it adds one.
- **On a very slow phone, a tap in the "On this page" bar can stop short.** With the processor slowed 8 times at 375 px, tapping
  "Institutional data" on `/university/mcmaster-university/` stopped about 460 px above that section and lit another tab. If
  `phone-fold.js` arrives after someone has scrolled, the page also shortens under them. Seen December 24, 2026; both are older
  than pull request 138. Start with `land()` in `lib.js` and the end of `phone-fold.js`.
- **The server's memory** is the short resource, not its disk. See the `captain-01-tools` notes before adding anything to it.

## Looked at, and not worth doing now

- **Search failures as statistics:** needs analytics, and the site promises none.
- **Lead in drinking water, school capacity, child care compliance:** no open data. Dropped or linked instead.
- **Achievement plans' charts:** linked, not transcribed: error-prone and of little use.
- **A filter for special education classes:** the board decides placement, so a filter would suggest a choice families don't have.
- **Grade filters on postal-area pages and the map, badges in search suggestions:** search already does both.
- **A rebuild of the data from a clean download before every release:** Statistics Canada refuses repeated full downloads (429).
  `--refresh` asks only for what changed.
- **S2, S4, S5, S9 of the December 14 status check:** their descriptions were never saved, so building them would be a guess.
