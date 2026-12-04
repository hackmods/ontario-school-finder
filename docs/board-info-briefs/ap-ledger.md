# Brief: read the College Board AP Course Ledger for Ontario (each November, and again in February)

The AP tags come from the College Board's AP Course Ledger (https://apcourseaudit.inflexion.org/ledger/): every
school with an authorized AP course. It has no download for the public and no reuse licence, so it is **read in a
browser, like a person would**, and only the facts are kept: which school has which authorized course. First read:
2026-12-03 (156 Ontario schools, about 25 minutes of reading). Why it works this way:
[DECISIONS.md](../DECISIONS.md#ap-and-ib-tags-2026-12-03).

`SCRATCH` = a working folder outside the repo. The Ledger fills in through the school year (on 2026-12-03, 71 of
156 schools had last year's courses not yet renewed), so the February read is the fuller one.

## Rules for whoever reads it (a person, or an agent in the built-in browser pane)

- Only open pages and read their visible text (in the built-in browser: `navigate` and `get_page_text`, several at
  a time with `browser_batch`). Never call the site's API, read or fetch its scripts, or run JavaScript that makes
  requests. Never download anything.
- Keep a gentle pace: about 6 school pages per batch.
- If the site shows a CAPTCHA, a sign-in, a block or a rate limit, or errors again and again, **stop** and report
  exactly what happened. Never work around it. The tags then stay at the last snapshot, which is dated on every page.
- Decline optional cookies.

## Step 1: the list of Ontario schools -> `SCRATCH\ap-list.txt`

On the Ledger page choose Country = Canada and State/Province = ON (and the current school year if it asks), and
search. (On 2026-12-03 the results page was `https://apcourseaudit.inflexion.org/ledger/search?country=CA&state=ON&year=20`.)
Results come 20 to a page; read every page. Write one line per school:

```
AI code | school name | address | City, Ontario [postal code]
826403 | Abbey Park High School | 1455 Glen Abbey Gate | Oakville, Ontario
112853 | Example Online School | In Person and Online Provider | 123 Main St | Toronto, Ontario M5V 1A1
```

Keep the AI code as six digits (leading zeros). If the result says "In Person and Online Provider" or "Online
Provider", put it right after the name, as above.

## Step 2: each school's courses -> `SCRATCH\ap-courses.json`

For each AI code open `https://apcourseaudit.inflexion.org/ledger/school/ai/<AI code>`. Its "Authorized AP Courses"
table has a column for last school year and one for this school year (on 2026-12-03: "2025 - 2026" and
"2026 - 2027"), each saying e.g. "1 Authorized course" or nothing. Record, with the subject names exactly as shown
("Calculus BC", "Seminar", "Research"):

```json
{ "826032": { "courses_this_year": ["Computer Science A", "English Language and Composition", "World History: Modern"],
              "courses_last_year_only": [], "pre_ap": [], "note": "" } }
```

- `courses_this_year`: authorized for this school year.
- `courses_last_year_only`: authorized last year, not (yet) this year.
- `pre_ap`: Pre-AP courses if a Pre-AP section is shown (kept for reference; Pre-AP is not tagged).
- `note`: anything unusual (an empty table, different year columns, a page error), else "".

Write the file every few batches so partial work survives. Check: every AI code in `ap-list.txt` has an entry.

## Step 3: build the snapshot and switch the site to it

```
node scripts/ap-ledger-snapshot.mjs SCRATCH\ap-list.txt SCRATCH\ap-courses.json --year 2027-28 --read 2027-11-15
```

It writes `pipeline/programs/ap-ledger-<year>.json` and stops if a line can't be read or a school has no course
entry. Then:

1. Set the year in `AP_RESOURCE` (`pipeline/sources.py`: `id`, `year`, `local`), `AP_YEAR` in `site/family.py` and
   `AP_YEAR` in `site/static/js/lib.js`. `pipeline/tests/test_family.py` checks the three agree. For a February
   re-read of the same school year, only the snapshot file and its read date change.
2. `python scripts/program_match_dry_run.py ap` lists every row that matched no school or two. Settle each in
   `pipeline/programs/overrides.json` (a school number, `"private:<number>"`, or `null` to set it aside), with the
   reason under the same key in `_why`. Add `-v` to check every match by eye; new schools on the list deserve a look.
3. Rebuild (`python -m pipeline.build`), read "## Programs" in `pipeline/report.md`, run `./check.sh`, and add a
   `site/whats-new.json` entry. The source note names the year and the school count, so give it a French entry in
   `site/i18n/fr/programs-ap-ib.json` (the build lists it in `site/i18n/missing-fr.txt`). Delete the previous year's snapshot once nothing points at it.
