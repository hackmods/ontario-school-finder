# Brief: read each Ontario public university's own graduation-rate (KPI) page

Not run yet. Written 2026-12-10 for the audit's item G1. Run it with a researcher and then a second reader (two
different people or two separate sessions), once a year, in the autumn, after universities update their pages.

You are collecting, for **Ontario School Finder** (a free site that helps families understand Ontario schools,
colleges and universities), the **graduation rate each public university publishes on its own site**. The Ministry of
Colleges and Universities requires universities to publish graduation rates, employment rates and government loan
default rates, but Ontario's only open file of university graduation rates stopped in 2018-19 and is under Ontario.ca's
terms of use, not an open licence. So the rate has to be read, by a person, from each university's own page. Accuracy
beats coverage: "the page refuses automated reading" or "I could not find a graduation rate" are fine, useful answers.

`SCRATCH` = a working folder outside the repo (the researcher writes there; a person reviews and merges).

Do not edit anything in the repo. Read for context only: [research.md](research.md) (its rules apply here: read the
page before using it, never rely on a search snippet) and [../post-secondary.md](../post-secondary.md) (what the
records file holds, and the rule that nothing is ranked).

## Input

The 23 universities in `site/post-secondary/institutions.json` (`type: "university"`): `id`, `name` and `website`.
Start from the website's search box ("graduation rate", "key performance indicators", "KPI", "institutional data",
"facts and figures", "taux de diplomation"). Typical places: "Institutional Research", "Data and reports", "Quick
facts", "Accountability", "Key Performance Indicators".

## What to record

The **graduation rate**: the share of **full-time, first-time students in a first-entry undergraduate program who
started in a given fall and finished within seven years** (the Ministry's definition: a 7-year rate). Take the
**latest cohort the page gives**. Record only that one figure per university.

- Use the number as the page prints it (a percent). Do not average, round, convert from a fraction, or combine rows.
  If the page gives separate rates for several programs or campuses and no all-students rate, record nothing for that
  university and say why in `doubts`.
- If the page gives a 6-year rate and not a 7-year one, record it with `years: 6` only when it names the number of
  years; if it does not say how many years, leave it out.
- The `cohort` is the fall year the students **started** (a 2016 entering cohort graduating within 7 years is
  `"2016"`), not the year the page was published. If the page labels the rate by the graduating year or the reporting
  year only, work out the entering year only when the page says so itself; otherwise leave it out and put it in
  `doubts`.
- A rate shown only as a chart image, a PDF you cannot read as text, or a dashboard that needs script to show its
  numbers: record it in `blocked`, do not transcribe a chart by eye.

Rules:
- Read the page before using it (WebFetch; for PDFs `curl -sL -A "Mozilla/5.0" -o <SCRATCH\tmp\file.pdf> <url>` then
  read it). At most ~6 page reads per university.
- **Never work around a wall.** If the site refuses automated reading (403, Cloudflare, CAPTCHA, a login, a page that
  only loads by script), stop for that university and record it in `blocked`. brocku.ca (403) and uottawa.ca were
  noted in `docs/HANDOFF.md` as refusing automated reading: a person reads those two by hand (the owner's item J5).
- The URL must be `https://`, return 200 (`curl -sL -o /dev/null -w "%{http_code}" -A "Mozilla/5.0" "<url>"`), and be
  the page that shows the figure (the final URL after redirects), not the university's home page.
- Today's date: run `date +%F`. `read` is that date.
- On Windows never pipe a script into `python -` or `python3 -` (it hangs). Use `node -e` or a script file.

## Output

One file per university, even when nothing was found: `SCRATCH\ps-kpi\<id>.json`, UTF-8, 2-space indent:

```json
{
  "id": "carleton-university",
  "outcome": "found | none_published | blocked",
  "kpi_page": {
    "url": "https://.../key-performance-indicators",
    "read": "2026-12-10",
    "cohort": "2016",
    "rate": 70.9,
    "years": 7,
    "read_by": "<your name or session id>",
    "checked_by": null
  },
  "quote": "<the sentence or table row the number came from, copied exactly>",
  "searched": ["<urls you read, and the search terms you used>"],
  "blocked": [],
  "doubts": []
}
```

- `kpi_page` only for `found`. `checked_by` is always `null` from the researcher: only the second reader fills it in.
- `none_published`: you searched (say how in `searched`) and the site gives no all-students graduation rate.
- Validate each file parses: `node -e "JSON.parse(require('fs').readFileSync(process.argv[1],'utf8'))" <file>`.

## Report back (under 20 lines)

Per university, one line: outcome, rate and cohort, blocked, and the most important doubt. Do not paste the files.

## The second reader

A different person (or a separate session that has not seen the first reader's notes) opens **only the `url`** and the
`quote`, finds the figure on the live page, and confirms: the number, the cohort (the entering fall), the "within 7
years" wording and "full-time students". If all four match, set `checked_by` to their name. If anything differs,
leave `checked_by` null and write what differs in `doubts`: a record with no second reader is never shown.

## After the readers (the person merging)

1. Copy each confirmed `kpi_page` object into the university's record in `site/post-secondary/institutions.json`.
2. `python -m pipeline.build` (the build checks the url, the date, the cohort year, a rate from 0 to 100, and that
   `checked_by` is a different person from `read_by`), then `python site/generate.py`.
3. The university's page then shows: "Graduation rate: X% of full-time students who started in fall {year}
   graduated within 7 years", linked to the page, with the date read and "graduates of {cohort}, published by the
   university" beside it. Nothing is shown beside it for comparison: there is no open provincial figure.
4. Update the date in `docs/post-secondary.md` ("Yearly refresh") and `docs/HANDOFF.md`.
