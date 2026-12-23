# Playbook: how work gets done here

The short, practical companion to `DECISIONS.md` (why) and `HANDOFF.md` (what is open). Read this before adding data,
a page or a test, so the next session does not rebuild what already exists. Update it when you learn something the hard
way. Written after the December 2026 site audit (plan: `plans/site-audit-2026-12.md`).

## 1. Standards every change keeps

- **No rankings, ever.** Lists are A to Z or by distance; a figure sits beside the board, Ontario or all-colleges figure.
- **Every number is sourced and dated.** A source row in `pipeline/sources.py` (licence, URL, retrieved date) or, for a
  hand-read fact, `{url, read, read_by}` on the record. `/methodology/` lists every source a page uses.
- **Missing is null, never 0.** Statistics Canada symbols `x`, `..`, `...`, `F` become `None` with the reason
  (`ps_statcan.SYMBOLS`); a page says "not published" or "Statistics Canada does not publish this figure".
- **Inference is labelled.** Anything this site works out (a share, a pairing, a match) says "Calculated by this site
  from …". Never infer from names (language from French titles, a campus from a similar name).
- **A schema change stops the build** (`fetch.SchemaChanged`): check columns, member ids, units and years, never
  read a cell by its label alone.
- **Two readers for every hand-collected fact.** See §3.
- **French for every English string**, keyed by the exact English text in `site/i18n/fr/<topic>.json`. Changing an
  English sentence changes its key: move the French with it.
- **A `site/whats-new.json` entry** when data or pages change; a dated section in `DECISIONS.md`; `HANDOFF.md` updated.
- **`./check.sh` is the definition of done**; deploy only with `scripts/publish.sh`, then check `/build.json`.
- **Sites that refuse automated reading are a person's job.** No other user agents, caches or archives: record
  "a person to read" in HANDOFF with the reason (403, bot wall, page that renders only in a browser).

## 2. Layout and look

- **No dead space, no sideways scroll.** Measure every new block at 375, 768, 1280, 1920 and 2560 px, in English and
  French (French labels run 15-30% longer). The header is measured from 821 to 2560 px (`tests/e2e/long-pages-2.spec.js`).
- **Tables:** put every data table in `.table-wrap` and it gets the house style (frame, tinted sentence-case headings that
  wrap, banding, tight cells in a narrow card). Use `table.mini` for small inline tables that should stay light, `th.n` /
  `td.n` for amounts, `<a class="ref">` for a source code, and `stack-table` + `data-label` when row labels are long.
- **Long sentences need a measure.** From 900 px, repeated items sit as cards in a grid
  (`repeat(auto-fit, minmax(260px, 1fr))`) rather than 1,300 px lines (`.ps-earn`).
- **Reuse the components:** `.card`, `.note`, `.chips`/`.chip`, `.badge` (`.badge-wrap` when a label can be long),
  `.period` badges, `details.doc-sec` / `.sec-fold` folds with a +/− marker, `.row-link` with `.t` / `.s` lines,
  `data-table` + "Show the numbers". Tokens: `--r-2`, `--shadow-1`, `--surface`, `--line`, `--ink-2`.
- **`hidden` always wins (since 2026-12-14).** `app.css` has `[hidden]:not([hidden="until-found"]) { display: none
  !important }` near the top, so a rule like `.head-actions { display: flex }` can no longer show an element that has
  the `hidden` attribute (that was D8: "Compare these" on an empty shortlist). To show something, remove the attribute.
- **Short grids balance their rows.** A grid of 5, 6 or 9 cards caps itself at three columns with `--cols-max` (see
  `.charts` and `.tiles`), so it never leaves one card alone on its last row. A new card grid should do the same, and
  `tests/e2e/polish-2026-12.spec.js` measures it at 1280, 1920 and 2560 px.
- **`lang` is `en-CA` / `fr-CA`:** select with `:lang(fr)`, never `[lang="fr"]`.
- **Progressive enhancement:** controls that need JavaScript start `hidden` and are shown by the script; without it the
  plain list or table still works.

## 3. The two-reader workflow (hand-collected facts)

1. **First reader** collects into a scratch JSON: URL on the institution's or board's own domain, the value exactly as
   printed, a short quote (under 15 words) as evidence, the read date. Refusals are recorded, not worked around.
2. **Second reader** fetches every URL independently and writes its own readings (not a diff), with a verdict per item:
   confirmed, corrected, unverifiable.
3. **Merge only confirmed items** with `node scripts/two-reader-merge.mjs` (see the script's header), which writes
   `read_by` "agent (first reader, DATE)" and `checked_by` "agent (second reader, DATE)" and keeps the file's formatting.
4. The build validates the shape (`_fees_problems`, `_campus_kpi_problems`, `_kpi_page_problems` in
   `pipeline/postsecondary.py`; `second_reader` in board-info; `checked_by` in bell times) and **shows a fact only when
   the checker differs from the reader.**
5. Everything not confirmed goes to HANDOFF by name, with the reason.

For university links, pass the two same-day readings to `node scripts/two-reader-merge.mjs university-links first.json second.json --date YYYY-MM-DD`. Both files must identify each URL, institution ID, kind (`calendar` or `admissions`), read date, evidence and confirmed verdict. Set `resource` on the first reading to distinguish a program directory (`programs`), archive (`archive`), course catalogue (`courses`) or resource page (`resources`) from a calendar. Record any manual follow-up in HANDOFF.

For student resources, run `node scripts/two-reader-merge.mjs student-resources first.json second.json --date YYYY-MM-DD` with two complete independent readings. The command replaces the snapshot. Review the diff before committing to catch accidental omissions. Each reader records `id`, `kind`, `url`, `read`, a short `evidence` phrase and a confirmed `verdict`. Only include rows with matching confirmations. Keep failed destinations in HANDOFF. Use `common` for shared bilingual guidance. [The build validator](../pipeline/student_resources.py) defines the topics and checks ownership, dates and reviewer independence. Keep earlier international fee links in their original inventory.

Field shapes in use: board info `key_dates[].second_reader` and `school_council.second_reader`; bell times
`checked_by` + `checked_on`; institutions `fees_url`, `fees_intl_url`, `fees_read`, `fees_read_by`, `fees_checked_by`,
`fees_checked_on`; partner campus `kpi: {url, read, read_by, checked_by, checked_on, period, employment_rate,
satisfaction_rate, graduation_rate}`; university `kpi_page`; board supervision (`site/board-supervision.json`)
`status, url, quote, since, since_url, denominational, read, read_by, checked_by, checked_on`.

## 4. Sources already wired (do not re-research)

| What | Source | Where in code | Notes |
|---|---|---|---|
| College / university enrolment by campus, status | Ministry of Colleges and Universities enrolment files (OGL-ON) | `pipeline/postsecondary.py` | No campus × origin cut: never make one |
| College KPIs, OUGS, OSAP default | Ministry files | `pipeline/postsecondary.py` | KPI latest is 2022-23 |
| PSIS enrolment / graduates, FT-UCASS staff | StatCan 37-10-0277-01, 37-10-0233-01, 37-10-0108-01 | `pipeline/ps_statcan.py` | Filtered "download selected data" CSV |
| Earnings by field, 2 and 10 years after | StatCan 37-10-0281-01, 37-10-0285-01 | `pipeline/ps_earnings.py` | CIP 2-digit families; always "not this institution's" |
| Tuition averages | StatCan 37-10-0045-01 (by level), 37-10-0003/-0004/-0005/-0006-01 (by field) | `pipeline/ps_tuition.py` | Degree programs only; 2026/2027 preliminary; totals must equal levels |
| Apprenticeship registrations, certifications | StatCan RAIS 37-10-0219-01, 37-10-0220-01 | `pipeline/ps_apprenticeship.py` | Records, not people; random rounding; no Red Seal split; 37-10-0023/-0024/-0079 are archived |
| College approved programs | Ministry program list | `pipeline/postsecondary.py`, `scripts/merge-program-lists.mjs` | "Approved is not offered" |
| Fee pages | each institution's own site, two readers | `institutions.json` | 35 of 47 (2026-12-10) |
| Partner-campus KPIs | each college's own KPI page, two readers | `institutions.json` campus `kpi` | 8 campuses at 5 colleges (2026-12-10) |
| Credit transfer | ONTransfer (ONCAT) | `postsecondary.html`, guide | Link only; licence unchecked |
| Skilled trades | Skilled Trades Ontario trade directory | guide | Link only |
| OSAP aid estimator | https://osap.gov.on.ca/AidEstimator2627Web/ | `_costs.html` | Link only; the URL carries the year |
| International enrolment context | StatCan The Daily, 2026-10-01 (dq261001a) | `_ps_trends.html` | Paraphrased with a link |

Link-only, never copied: ontariocolleges.ca, OUAC, CUDO, ONTransfer, Job Bank (see plan §G12). Waiting on the owner:
CMHC rent (licence, J6), OUGS form-only site (J5).

Refresh calendar: each September re-run `scripts/ps_statcan_members.py` (tuition flips from preliminary; new earnings
cohorts); each December update `year` in `STATCAN_RAIS_RESOURCES` when the next RAIS year is out (the build stops if the
two tables disagree). `ps_statcan_members.py` does not check the RAIS tables yet.

**Adding a Statistics Canada table:** confirm the id and dimensions with `getCubeMetadata` first (archived tables keep
their pages), copy `ps_tuition.py` or `ps_apprenticeship.py`, pick each cell by member id and check the member's name,
add a fixture pytest (changed columns → `SchemaChanged`; `x`/`..`/`F` → `None` with the reason), and give the source a
`brief_no` no other branch uses (`grep brief_no pipeline/sources.py` on every open branch).

## 5. Calculations this site makes (and labels)

- **Partner-campus share** = partner-campus students ÷ all students, latest year, only when that year's campus rows add
  up to the Status total; sentence shown above 25% (`PARTNER_SHARE_PCT`). Niagara College 2024-25: 5,142 of 15,298 = 34%.
- **Earnings pairing**: credential → StatCan qualification (certificate 3, diploma and advanced diploma 4, graduate
  certificate 5, bachelor's 7, master's 11), confirmed by a second reader on 2026-12-18; only the advanced diploma is an
  inference. A college profile shows its three largest CIP families with a published figure, each in the category that most
  of its programs there belong to (a tie goes to the lower one). Labelled as this site's own matching.
- **Tuition check**: each by-field table's "Total, field of study" must equal the matching level in 37-10-0045-01, or the
  build stops.
- **Municipality groups** (`site/cities.py`, `municipality_groups`): places whose schools give the same municipality in
  the Ministry's list, within 60 km of the place with the most schools; the group is named only when all rows agree on
  the name (or share one stem, as Hamilton's two spellings do). A note box shows when the group has at least 20 schools
  and its main place has no more than 85% of them. Not a boundary: the note says so.
- **Place spelling** (`display.learn_places`): when the Ministry's list spells one place several ways, every page uses
  the spelling with the most periods, then the most accents, then the most rows. It never adds a period the list
  never uses.
- **Search map view** (`search-page.js`, `mainCluster`): results within three times the 80th-percentile distance from
  the median point, and at least 30 km, are "in view"; the rest (a quarter of the results or fewer) are one button away.
- **Distances** are straight lines ("as the crow flies") to the nearest campus with a confirmed address; a campus with no
  pin is measured to its postal area and marked "about".

## 6. Lessons learnt (traps that cost time)

**Shell and Windows**
- Bash heredocs strip backslashes: a regex like `/^https:\/\//` becomes `/^https:///` and breaks a spec. Write such
  files with an editor tool, or fix the regex lines afterwards and re-read them.
- Never pipe a script into `python -` on Windows (it hangs at 100% CPU). Write a file, or use `node -e`.
- `robocopy` exit code 1 means "files copied", not failure.
- Python's `http.server` serves `.js`/`.mjs` as `text/plain` on Windows, so module scripts (maps, charts) never run.
  Use `scripts/serve.py PORT site/dist`, which `check.sh` uses.
- Git worktrees: copy `node_modules`, `site/data` and `pipeline/cache` in (robocopy) rather than junctioning them;
  `git worktree remove --force` empties junction targets. Set `PY=` to the main checkout's venv python.
- `JSON.stringify` reformats a hand-kept JSON file; check that a parse-and-stringify round-trips to the same text first
  (`institutions.json` uses one-space indent), otherwise edit in place.

**Jinja**
- A dict key named `items` (or `keys`, `values`) resolves to the dict's method: name it `rows`.
- An imported macro with the same name as a context variable shadows it (`key_dates` → empty cards on 75 board pages):
  give macros a `_card` / verb name.
- A string only appears in `missing-fr.txt` if a page renders it: a block hidden behind empty data has no French until
  the data arrives. Run `node scripts/i18n-coverage.mjs`, which reads the templates, not the pages.

**Playwright**
- `toContainText` reads text inside a closed `<details>`; `toBeVisible` needs it open (click the summary first).
- `javaScriptEnabled: false` does not render `<noscript>` text: assert on the HTML instead.
- Measuring widths in an iframe includes a ~15 px scrollbar; `document.documentElement.clientWidth` is the real width.
- `ECONNREFUSED` mid-run is the local server dying, not a page bug: re-run the failing spec against a fresh
  `scripts/serve.py` before chasing it.
- `check.sh` rewrites `evidence/*.png`; commit them when the page changed on purpose, restore them otherwise.

**Styling**
- `thead th` is `nowrap` site-wide, and a rule like `.x th.n { white-space: nowrap }` outranks `.x thead th`: limit
  nowrap to `td.n` (amounts) and let headings wrap, or French headings push a table past a phone column.
- A table wider than its box scrolls inside `.table-wrap`, so a page-level "no sideways scroll" test passes anyway.
  Measure `table.scrollWidth` against its parent at 375 px with the folds open (`tests/e2e/guides-step9.spec.js`).
  Many-column year or region tables scroll by design; a two- or three-column table must fit.
- Long row labels (trade or field names): add `stack-table` and `data-label` on each `td` so rows become blocks
  under 640 px. A "not published" reason goes in `<span class="cell-note">` so it wraps inside a number column.
- An empty corner cell (`<td></td>` in a `thead`) looks unstyled beside the headings: give it a real `th`.
- Give a new table or block its own class. Reusing a class another page's test selects (`.ps-ladder`) breaks that
  test in strict mode, or quietly restyles both.

**Data**
- A record field that is null everywhere hides its own bugs (no French, untested display). Test the display from a
  fixture, and re-run the gate the day real values arrive.
- When a worker builds and another agent researches in parallel, agree the field shape in both briefs up front.
- Stacked branches that each add a dated section to `DECISIONS.md`, `HANDOFF.md`, `whats-new.json` and a plan row
  conflict on every rebase: keep both sides, newest What's new entry first, and rewrite the plan rows by hand.

## 7. Scripts worth knowing

| Script | Use |
|---|---|
| `scripts/serve.py PORT DIR` | Serve `site/dist` with correct MIME types |
| `scripts/i18n-coverage.mjs` | Strings in templates, scripts and Python with no French (also run by `check.sh`) |
| `scripts/two-reader-merge.mjs` | Merge second-read fee links or campus KPIs into `institutions.json` |
| `scripts/ps_statcan_members.py` | Check Statistics Canada member ids and names before a refresh |
| `scripts/ps_inspect.py`, `ps_clear_cache.py` | Look inside, or clear, the post-secondary download cache |
| `scripts/check_counts.py` | Page counts match records (run by `check.sh`) |
| `scripts/check-school-links.mjs`, `check-board-links.mjs` | Source links still answer |
| `scripts/read-page.mjs URL` | Read one page the polite way: robots.txt first (AI readers named in it count), and it stops at a refusal |
| `scripts/find-school-websites.mjs` | Yearly: look on board sites for schools whose link in the Ministry's list is dead or missing |
| `scripts/newer-data.mjs` | List Ontario files newer than the ones this site uses |
| `scripts/uptime-notify.ps1` | Optional pop-up on the owner's PC when the site is down (set-up at its top) |
| `scripts/program_match_dry_run.py` | Try a program-matching change before building |
| `scripts/rollback.sh [date]` | List the releases kept on this machine, or put one back live. `DRY=1` checks the archive only |
| `scripts/sample-build.py` | A small site in about three minutes, for looking at pages. Never publish it |

## 8. Undergraduate program lists

Each university has one file in `site/post-secondary/degree-programs/`. A school whose list couldn't be read twice has a `reason` and no programs, and the site links to its list instead.

1. Two readers each write one JSON file per university from its own website, without seeing the other's: `{"id", "list_url", "status": "complete", "programs": [{"name", "credential", "url", "lang"}]}`. Obey robots.txt, wait 2 seconds between requests, and stop at a refusal.
2. `node scripts/merge-degree-lists.mjs <first> <second> <resolved.json> --show` prints every difference. Settle each with a third look at the page and record it in `resolved.json` with a `why`. The script's header explains the keys.
3. Run it again with `--write`. It writes only when nothing is left to settle.
4. `pytest pipeline/tests/test_degree_programs.py` checks the shape, the hosts and the removal switch. Then open five random programs per university.

**Saved programs follow the name.** Keep a name as it was unless the university changed it: a new spelling tells everyone who saved the program that it's no longer listed. The merge prints the names that leave each list. Check them before you commit.

**When a school asks to be removed**, change its word to `link` in `site/post-secondary/publishing.json`, rebuild and publish, then record it in [permissions.md](permissions.md).

## 9. Monthly program statuses

GitHub opens an issue when the oldest status is more than 35 days old. On your own computer:

1. `node scripts/read-college-status.mjs` reads the colleges that publish statuses (about 10 minutes, because it waits between requests). It writes one file per college in `site/post-secondary/college-status/`.
2. A college that says **STOPPED** keeps its last file and its last date. The usual reasons: a word it hasn't seen (add it to `WORDS` only when the college explains it, or to that college's `skip`), or a page that changed shape (fix that college's entry). If a site refuses, a person reads it. Don't try another way in. Run one college again with its id.
3. `python -m pipeline.college_status` lists what matched an approval and what didn't. Nothing is matched by guesswork, so a long list is normal.
4. Check five programs against the colleges' pages, and look at `git diff --stat`: a college that lost half its rows needs a look first.
5. A college with its first file comes out of `NO_STATUS` in `site/ps_intakes.py`, and one that stops publishing goes back in with its reason. The build stops when a college has neither. A campus shown as a bare code needs its name in that college's `campus` list in the reader.
6. Reread the two reviewed intakes in `site/post-secondary/intakes.json` with two readers, then run `./check.sh` and publish. After a school data refresh too, publish with `INDEXNOW=all`, so search engines reread every page.

A college that asks to be removed: change it to `link` in `site/post-secondary/publishing.json`.

## 10. Board dates and support offices

`site/board-dates.json` holds what boards post about kindergarten and French Immersion registration, the school year
calendar and their Student and Family Support Office.

1. Two readers read each board's own pages with `node scripts/read-page.mjs URL`, each writing its own findings.
2. Keep what both found. Open the board's page again for anything they disagree on, and leave out what stays unclear.
3. Change `read`, and `school_year` or `registration_year` when the year turns. `site/board_dates.py` checks the shape and stops the build on a mistake.
4. A board whose site refuses is a person's job: leave it out and name it in HANDOFF.
