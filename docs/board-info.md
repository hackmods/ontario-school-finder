# Board information (`site/board-info/`)

Practical, sourced information families need to act: how to register, which school serves an address,
program entry (French Immersion), asking for another school, transportation rules, special education,
accessibility, newcomer support, board plans and how to take part. It is collected **by hand** from each
board's own pages, summarised in plain words, and inherited by every school page of that board.

One file per board: `site/board-info/<board number>.json` (e.g. `B66150.json`), plus `_meta.json` (the
refresh rules). A board with no file shows "Not yet collected for this board" and a link to the board, never a
guess. Coverage and the boards that couldn't be collected are listed in [HANDOFF.md](HANDOFF.md).

## Rules

- **Read the page before you write the record.** Every `url` must be a page or document you fetched and
  read on the board's own site (or its transportation consortium). Search-engine snippets don't count.
- **Summarise, don't copy.** A few plain sentences in `summary`; no long quotations of policy text.
- **Say what kind of fact it is** (`kind`):
  - `rule`: a published rule that applies to everyone it describes (walk distances, entry grade);
  - `process`: how to ask, where the answer is decided case by case (registration, out-of-area requests);
  - `decision`: approved by the board (with `decided`);
  - `proposal`: a recommendation not yet decided; `projection`: figures from a plan that include forecasts;
    `plan`: a board plan as a whole;
  - `not_found`: we looked and the board doesn't publish it. Say so; don't leave a gap that reads as "no".
- **Never claim a school has space**, never automate a sign-in or eligibility system, never collect family
  information. Link to official forms instead of recreating them.
- **Keep board, school and province apart.** Board plans (accommodation, achievement) are board-wide; a
  record for one school goes under `schools.<bsid>`; an approved decision naming schools goes in `decisions`.
- **Match schools by hand**, by name and city checked against the grade range, and say how in `match`
  (decisions) or the `school_programs._about` note. Don't use fuzzy matching on its own.
- **Programs a board lists itself** (`school_programs`: `french-immersion`, `extended-french`, `ap`, `ib`) are
  shown next to the official list (the Ministry's FSL list, the College Board's AP Course Ledger, the IB Schools
  of Ontario list). When they disagree (DSBN lists Bridgeview as an Immersion school; the Ministry's preliminary
  list doesn't), the page shows both and says "Sources differ". For AP, a school listed only for AP Prep or AP
  exam self-study is left out. Which boards publish AP and IB lists: [program-sources.md](program-sources.md).
- **Programs in the building** that no open dataset covers go in `school_programs` too: `special-ed-class` (a
  board's special education classes, by school, usually from its Special Education Plan) and `board-before-after`
  (before- and after-school programs the board runs itself, not licensed child care). Each school's entry is an
  object: `{"name": "<as the board lists it> (<city>)", "classes": [{"type": "gifted", "label": "<board's wording>"}]}`
  or `{"name": ..., "options": ["before", "after"]}`; the list may carry `source_date` (the plan's school year).
  They show on the school page in "Board programs in this building", with the board as the source and the date
  checked, and say that entry to a special education class is decided by the board through its IPRC. They are never
  program badges or "Sources differ" notes; special education classes are never a search filter or Compare row, while a
  board-run before/after program counts in the before/after filter and Compare row next to licensed sites. A school
  missing from a list is never shown as "none".
  Which boards publish them: [special-ed-sources.md](special-ed-sources.md); brief:
  [special-ed-classes.md](board-info-briefs/special-ed-classes.md).

## Fields

| field | meaning |
|---|---|
| `id` | stable key, unique across the file |
| `topic` | `registration`, `address_lookup`, `program`, `transfer`, `transportation`, `special_education`, `seac`, `accessibility`, `newcomer`, `planning`, `achievement_plan`, `involvement`, `concerns` |
| `kind` | see above |
| `applies` | levels it applies to: `elementary`, `secondary` |
| `program` | for program records: only shown to schools that offer the program (`french-immersion`) |
| `lifecycle` | `dates` (registration windows, deadlines), `rules`, `plans`, `contacts`: how fast it goes stale |
| `title`, `url` | the board's own page or document |
| `summary` | plain words |
| `facts` | structured facts used on pages: `entry_grades` (grade codes `JK`, `K` = senior kindergarten, `1` to `12`; list every entry point, e.g. early and middle Immersion), `walk_km` (the board's own grade groups and distances), `capacity_otg`, `enrolment`, `projected` |
| `related` | further official links |
| `source_date` | the date the document gives itself (e.g. "Latest review September 8, 2026") |
| `verified` | the day you read it (ISO date) |

`refresh_days` sets when a record is flagged "may be out of date: check the board's page" on the site:
90 days for `dates`, 180 for `contacts`, 365 for `rules` and `plans`.

## Refreshing

1. For each record, open its `url` (and `related` links). If it still says the same, update `verified`.
2. If it changed, rewrite `summary`/`facts` from the page, and update `verified` and `source_date`.
3. Each winter, check the French Immersion pages for the next registration window (both Niagara boards
   register for Grade 1 Immersion in January).
4. Run `pytest pipeline/tests/test_family.py` (schema, dates, every named school exists) and rebuild.

A quick reachability check of every link: `node -e` or `curl -s -o /dev/null -w "%{http_code}"` over the
URLs; every one returned 200 on 2026-11-26.

## A board file

```json
{ "board": "B66150", "name": "District School Board of Niagara", "short": "DSB Niagara", "checked": "2026-11-26",
  "records": [ ... ],
  "schools": { "<bsid>": { "records": [ ... ] } },
  "decisions": [ { ..., "decided": "2026-06-16", "schools": ["<bsid>"], "match": "how names were matched" } ],
  "school_programs": [ { "program": "french-immersion", "title": "...", "url": "...", "verified": "...", "schools": { "<bsid>": "name on the list (city)" } } ] }
```

Every record id in a file starts with the same prefix (`dsbn-`), unique to the board. `schools`, `decisions`
and `school_programs` are optional, and every school they name must belong to the board (the tests check).
District school boards need at least one record for each of the 13 topics (`not_found` when the board doesn't
publish it); school authorities (hospital and treatment-centre schools, isolate boards, provincial schools) only
what applies to them.

**A site that blocks automated reading** (Cloudflare challenge, 403) is not a board that publishes nothing: leave
that board without a file rather than write `not_found` records, and list it in HANDOFF.md for a person to read.

## Adding a board

Copy one board's file to `site/board-info/<board number>.json`, change `board`, `name`, `short` and the id prefix, then read that board's pages for each topic. Start with registration, the address
lookup, program entry, out-of-area requests and transportation (the "Attendance and registration" panel),
then special education, SEAC, accessibility, newcomer support, plans and involvement. Never guess: use
`not_found` when you looked and the board doesn't publish it.

**French:** each record's French summary lives in `site/board-info/fr/<board>.json` (`{"<record id>": {"summary":
"…"}}`, brief: [translate-fr.md](board-info-briefs/translate-fr.md)); capacity records' French is generated into
`site/board-info/fr/capacity/`. A record with no French shows its English summary on French pages, so translate
new or changed records when you add them.

## Coverage (2026-11-26)

64 of Ontario's 72 district school boards (English and French, public and Catholic) plus the school authorities
listed in [HANDOFF.md](HANDOFF.md), about 1,000 records. Each board was researched from its own pages, then a second
pass re-read the pages behind every program, transportation, registration, dated and `not_found` record and
corrected what didn't match.

**Not collected: the site refuses automated reading** (Cloudflare or another bot filter on every page). These need
a person reading in a browser, or the board's own data: Toronto DSB, Toronto Catholic DSB, Peel DSB, Dufferin-Peel
Catholic DSB, Ottawa-Carleton DSB, Peterborough Victoria Northumberland and Clarington Catholic DSB, Rainbow DSB
and CSDC de l'Est ontarien. Never work around a bot filter (no faked browser headers, no scraped tokens).

`"unchecked": true` on a `not_found` record means we couldn't read the page (a bot filter, a list that loads by
script, a sign-in): the site shows "Couldn't check: ask the board" instead of "Not published". Use it whenever the
honest answer is "we couldn't read it", never a plain `not_found`.

## Refreshing many boards with researchers

The 2026-11-26 collection used one researcher per two boards and a separate verifier, with these briefs:
[research](board-info-briefs/research.md) and [verify](board-info-briefs/verify.md).

1. `node scripts/board-info-input.mjs <board> <folder>` writes a board's input file (schools, numbers, Ministry
   French flags) for the researcher to match program lists against.
2. Researchers write `<board>.json` in a working folder outside the repo; verifiers write findings with fixes.
3. Review every finding yourself, apply the ones that hold, and copy the file into `site/board-info/` without its
   `notes`.
4. `pytest pipeline/tests/test_family.py` (schema, one id prefix per board, every topic for district boards, named
   schools belong to the board) and `node scripts/check-board-links.mjs` (every link; lists pages that refuse
   automated checks so you can open them in a browser).

## Key dates, school council and the board-sent badge (step 10, 2026-12-10)

- **key_dates** in a board file: { school_year, items[], not_found[] }. Each item has id, kind (kindergarten_registration, french_immersion_intake, course_selection, first_day, last_day, pa_days), optional levels, a plain summary, url, read (date), and second_reader / second_read. The French summary goes in fr/<board>.json under the item id. **An item shows only when second_reader is filled in.** Shown as Checked {date} with a link; older than 90 days it is marked out of date.
- **school_council**: { title, url, read, second_reader }, same rule. The page adds one line citing O. Reg. 612/00 (Ontario law, legal-material).
- **source_kind: "board"** on a record marks a fact the board itself sent us; the page shows a Sent by the board badge. The CSV template boards fill in is /static/files/board-information-template.csv.
- Pilot boards: DSB Niagara (B66150) and Niagara Catholic (B67156). Nothing is second-read yet.
