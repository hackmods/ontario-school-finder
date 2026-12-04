# Brief: find Ontario school boards' own lists of Advanced Placement (AP) and International Baccalaureate (IB) schools

Used on 2026-12-03 for the 35 boards with a records file and at least one AP or IB school (three researchers in
parallel: English public, English Catholic, French-language boards). Re-check with the November board-info pass.

You are collecting, for **Ontario School Finder** (a free site that helps families understand Ontario schools), each
school board's *own published list* of which of its schools run Advanced Placement (AP) courses or an
International Baccalaureate (IB) programme. The site already tags schools from two provincial lists (the College
Board's AP Course Ledger and the IB Schools of Ontario member list); a board's own list is a second source, shown
next to them. Accuracy beats coverage: "the board doesn't publish a list" is a fine, useful answer.

`SCRATCH` = a working folder outside the repo (researchers write there; a person reviews and merges).

Do not edit anything in the repo. Read for context only: [research.md](research.md), section
"Board program lists (`school_programs`)": its rules apply here. What each board published last time:
[program-sources.md](../program-sources.md).

## Input

For each board you are given, `SCRATCH\boards-in\<board>.json` (made with
`node scripts/board-info-input.mjs <board> SCRATCH\boards-in` after a pipeline build) has the board's website and
every school with its number (`bsid`), name, city, level, grades, and two comparison fields: `ap_ledger_courses`
(authorized AP courses on the College Board's Ledger, 0 = not on it) and `ib_programmes` (on the IB Schools of
Ontario list, [] = not on it).

## What to look for

On the board's own site (use its search box for "Advanced Placement", "AP", "International Baccalaureate", "IB";
French boards: "Baccalauréat International", "BI", "IB", "Placement avancé"), a page or PDF that **names the
schools** offering AP or IB. Typical places: "Specialized programs", "Secondary programs", "Programs of choice",
"Specialized schools", "Programmes spécialisés". A board page that describes AP in general without naming schools is
not a list. A school's own website saying it offers AP is not a board list either: leave it out (you may note it).

Rules:
- Read the page before using it (WebFetch; for PDFs `curl -sL -A "Mozilla/5.0" -o <SCRATCH\tmp\file.pdf> <url>`
  then read it). Search-result snippets are not sources.
- At most ~8 page reads per board. If the site refuses automated reading (403, Cloudflare/CAPTCHA, a list that
  only loads by script), stop for that board and record it in `blocked`. Never work around a wall.
- `ap`: list only schools the board says teach AP courses (usually Grades 11-12). A school listed only for "AP
  Prep" / "Pre-AP" (Grades 9-10) or only AP exam self-study is NOT an AP school: leave it out and name it in
  `doubts`. A program the board marks as starting in a later year is left out until it starts. `ib`: schools the
  board says run an IB programme (Diploma, Middle Years, Primary Years, Career-related); a "pre-IB" Grade 9-10
  stream at a Diploma school counts as that school. Elementary PYP/MYP schools count for IB; a school the board
  marks as an IB "candidate" for the Primary Years is left out.
- Match each listed school to exactly one school in the input file by name **and** city, checked against level
  and grades. If a name could match two schools, or none, leave it out and put it in `unmatched_list_names`.
  One exception: a Grade 7-12 school the Ministry lists as two records (Grades 7-8 and 9-12) gets both numbers
  when the board's page says its IB Middle Years programme (PEI / PÉI) starts in Grade 7.
  No fuzzy guessing. A page that names a closed school is out of date: say so in `doubts` rather than mapping the
  name to another school.
- Disagreement with the Ledger/IBSO comparison fields is fine and useful: do not "fix" either. Do report it.
- The page URL must be `https://` and return 200 with
  `curl -sL -o /dev/null -w "%{http_code}" -A "Mozilla/5.0" "<url>"`. Use the final URL after redirects. (Git
  Bash's curl fails cepeo.on.ca with a certificate-chain error, not a wall; Windows' own curl reads it.)
- On Windows never pipe a script into `python -` or `python3 -` (it hangs). Use `node -e` or a script file.
- Today's date: run `date +%F`.

## Output

One file per board you were given, even when nothing was found: `SCRATCH\program-lists\<board>.json`, UTF-8,
2-space indent:

```json
{
  "board": "B66133",
  "short": "Halton DSB",
  "outcome": "listed | none_published | blocked",
  "school_programs": [
    { "program": "ap", "title": "<page's own title>", "url": "<page>", "verified": "YYYY-MM-DD",
      "schools": { "<bsid>": "<name as the board lists it> (<city>)" } }
  ],
  "searched": ["<urls you read, and the board search terms you used>"],
  "unmatched_list_names": [],
  "blocked": [],
  "doubts": [],
  "differs_from_official": ["<bsid> <name>: board lists AP, not on the Ledger", "..."]
}
```

- `school_programs`: only for `listed`; one entry per program per page (ap and ib separately; if one page lists
  both, two entries with the same url). Omit the key otherwise. If the list is for a later school year, say so
  in `title` (e.g. "Secondary School Programs at a Glance (2027-2028 school year)").
- `none_published`: you searched (say how in `searched`) and the board names no AP/IB schools.
- `differs_from_official`: every listed school whose input shows `ap_ledger_courses: 0` (for ap) or
  `ib_programmes: []` (for ib), and every school with Ledger courses or IBSO programmes that the board's list
  leaves out (only when the board's list claims to be complete for that program).

Validate each file parses: `node -e "JSON.parse(require('fs').readFileSync(process.argv[1],'utf8'))" <file>`.

## Report back (under 20 lines)

Per board, one line: outcome, AP schools matched/listed, IB schools matched/listed, blocked, and the most
important doubt or disagreement. Do not paste the files.

## After the researchers (the person merging)

1. Spot-check each list against the board's page. Trim by hand in the researcher's file anything the rules above
   leave out, or leave the board out with `--skip`.
2. `node scripts/merge-program-lists.mjs SCRATCH\program-lists --dry`, then without `--dry`. It replaces a list with
   the same program and url, and checks every school number belongs to that board.
3. `node scripts/program-sources-rows.mjs SCRATCH\program-lists` prints the table for
   [program-sources.md](../program-sources.md); update its counts and notes, and add the boards with no records file.
4. `pytest -q pipeline/tests/test_family.py` (board file rules), then rebuild the site.
