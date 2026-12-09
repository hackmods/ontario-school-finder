# Brief: special education classes and board-run before/after-school programs, by school

Used on 2026-12-08 for all 72 district school boards (six researchers in parallel, twelve boards each), then a
second reader rechecking every row. What each board published: [special-ed-sources.md](../special-ed-sources.md).

You are collecting, for **Ontario School Finder** (a free site that helps families understand Ontario schools), the
programs a school board itself says run **inside a particular school building** that no open dataset covers:

- **(a) Special education classes** (the board's "congregated", "self-contained", "intensive support" or "special
  education class" placements): which schools host a class, and what kind (gifted, autism, developmental disability
  and so on). Boards publish these in their **Special Education Plan** (every board must post one; look for a section
  like "Special Education Placements Provided by the Board", "Range of placements", "Class locations", "Programmes
  et services : emplacements des classes"), or on a "special education classes by location" page.
- **(b) Before- and after-school programs the board runs itself**, listed by school (for example the Ottawa-Carleton
  DSB's Extended Day Program). Programs run by licensed child care operators are already on the site from the
  Ministry's licensed child care list, so a board page that lists the *operator* at each school is noted, not
  collected (outcome `third_party_list`).

Accuracy beats coverage: "the board doesn't publish a list by school" is a fine, useful answer. Entry to a special
education class is decided by the board (through an Identification, Placement and Review Committee, IPRC), never by
the family choosing a school; the site says so, so you only record where classes are, never who can attend.

`SCRATCH` = a working folder outside the repo, given to you. Do not edit anything in the repo. Read for context:
[research.md](research.md) (its rules apply) and [program-lists.md](program-lists.md) (the same matching rules).

## Input

For each board you are given, `SCRATCH\boards-in\<board>.json` (made with `node scripts/board-info-input.mjs` after a
pipeline build) has the board's website and every school with its number (`bsid`), name, city, level and grades, plus
`existing_records`: the board's `special_education`, `program` and `seac` records already on the site. Those usually
link the board's Special Education Plan or special education page: start there. `board_info_file: false` means the
site has no records for that board because its website refused automated reading last time: make one check (below)
and stop if it still does.

## What to look for

1. The board's **current Special Education Plan** (2025-26 or 2026-27; older is out of date: say so) and any page
   listing special education classes by school. Use the board's site search for "special education plan",
   "congregated", "class locations", "intensive support", "gifted"; French boards: "plan de l'enfance en difficulté",
   "classes distinctes", "classe d'appui", "douance".
2. Board-run before/after-school programs listed by school: "Extended Day Program", "before and after school
   program", "board-operated", "programme de jour prolongé", "service de garde". Note a page that lists licensed
   operators per school as `third_party_list`.

Rules:
- Read the page before using it (WebFetch; for PDFs `curl -sL -A "Mozilla/5.0" -o SCRATCH\tmp\<board>-<name>.pdf <url>`
  then `pdftotext -layout <pdf> <txt>` and read or grep the text). Search-result snippets are never sources.
- At most ~10 page or file reads per board. If the site refuses automated reading (403, Cloudflare or CAPTCHA page,
  a list that only loads by script), stop for that board and record it under `blocked`. **Never work around a wall**
  (no faked browser headers beyond the plain `Mozilla/5.0` above, no scraped tokens, no other mirrors of the page).
- Collect rows (`school_programs`) only from a **clean per-school list**: each school named, each class's kind given,
  for the current or last school year. A plan that only says "classes are located across the board", gives counts by
  area, or names regions instead of schools is `board_wide_only`: record the source, collect nothing.
- Leave out: Section 23 / care, treatment, custody and correctional programs (often off-site and not a school's own
  class), provincial and demonstration schools, home instruction, and programs the board marks as closing or starting
  in a later year (say so in `doubts`). A board's whole "special education school" (a school that is only special
  education) counts: the school is the list entry.
- **Match each listed school to exactly one school in the input by name and city, checked against level and grades**
  (a Grade 4-8 gifted class must sit in a school whose grades include 4-8). If a name could be two schools, or none,
  leave it out and add it to `unmatched_list_names`. No fuzzy guessing. A Grade 7-12 school the Ministry lists as two
  records (Grades 7-8 and 9-12): put the class under the record whose grades it covers, both when it spans both.
  A list naming a closed school is out of date: say so in `doubts` rather than mapping the name to another school.
- Class kinds (`type`), with the board's own wording kept in `label` (include grades if the list gives them):
  `gifted`, `autism`, `intellectual` (developmental disability, mild intellectual disability, life skills),
  `learning` (learning disability), `behaviour`, `language` (language, communication, speech), `deaf-hh` (deaf or hard
  of hearing), `vision` (blind or low vision), `physical` (physical disability, medical needs), `multiple` (multiple
  exceptionalities), `general` (a class the board names without one exceptionality, e.g. "Intensive Support
  Program", "Learning Centre"). French wording stays French in `label`.
- Before/after `options`: `before`, `after`, or both, as the list says; `[]` when it doesn't say which.
- The page URL must be `https://` and return 200 with `curl -sL -o /dev/null -w "%{http_code}" -A "Mozilla/5.0" "<url>"`
  (final URL after redirects). Git Bash's curl fails cepeo.on.ca with a certificate-chain error (not a wall);
  `C:/Windows/System32/curl.exe` reads it.
- On Windows never pipe a script into `python -` or `python3 -` (it hangs). Use `node -e` or a script file.
- Today's date: `date +%F`.

## Output

One file per board, even when nothing was found: `SCRATCH\out\<board>.json`, UTF-8, 2-space indent:

```json
{
  "board": "B66150",
  "short": "DSB Niagara",
  "special_ed": { "outcome": "listed | board_wide_only | not_found | unreadable | blocked",
                  "title": "<document's own title>", "url": "<page or PDF>", "source_date": "2026-27",
                  "notes": "<one or two sentences: where in the document, how it is laid out>" },
  "before_after": { "outcome": "listed | third_party_list | not_found | blocked",
                    "title": "...", "url": "...", "source_date": "...", "notes": "..." },
  "school_programs": [
    { "program": "special-ed-class", "title": "<document's own title>", "url": "<page or PDF>",
      "source_date": "2026-27", "verified": "YYYY-MM-DD",
      "schools": { "<bsid>": { "name": "<name as the board lists it> (<city>)",
                               "classes": [ { "type": "gifted", "label": "Gifted, Grades 4-8" } ] } } },
    { "program": "board-before-after", "title": "...", "url": "...", "source_date": "...", "verified": "YYYY-MM-DD",
      "schools": { "<bsid>": { "name": "<name> (<city>)", "options": ["before", "after"] } } }
  ],
  "searched": ["<urls you read, and the search terms you used>"],
  "unmatched_list_names": [],
  "blocked": [],
  "doubts": []
}
```

- `unreadable`: the board posts the document but it can't be read here (a scanned PDF with no text, a list behind a
  sign-in); say what in `notes`.
- `title`/`url`/`source_date` in `special_ed` and `before_after` are the best source you found even when it has no
  per-school list (e.g. the Special Education Plan that only describes classes board-wide). Omit them for `not_found`
  and `blocked`. `source_date` is the school year or date the document gives itself.
- `school_programs` only for `listed`. For a PDF, give the PDF's URL and put the page number in `notes`.

Validate each file parses: `node -e "JSON.parse(require('fs').readFileSync(process.argv[1],'utf8'))" <file>`.

## Report back (under 20 lines)

Per board, one line: special_ed outcome (schools matched / names on the list), before_after outcome, blocked, and the
most important doubt. Do not paste the files.

## Second reader (every row)

A different reader, given the same input and the researcher's file, re-reads every source and checks **every row**:
the school number is the school the board names (name, city, grades), each class kind and label matches the
document, nothing on the list was skipped without a reason, and every `not_found`, `board_wide_only` and `blocked`
is right (search once more). Write `SCRATCH\verify\<board>.json`:

```json
{ "board": "B66150", "rows_checked": 31, "ok": 29,
  "fixes": [ { "bsid": "123456", "program": "special-ed-class", "problem": "...", "fix": "remove | <corrected value>" } ],
  "missing": [ { "name_on_list": "...", "proposed_bsid": "...", "why": "..." } ],
  "outcome_changes": [ { "part": "special_ed", "from": "not_found", "to": "listed", "url": "...", "why": "..." } ] }
```

## After both readers (the person merging)

1. Review every fix and missing row against the document yourself; apply the ones that hold in the researcher's file.
2. `node scripts/merge-program-lists.mjs SCRATCH\out --programs special-ed-class,board-before-after --dry`, then
   without `--dry`. It replaces a list with the same program and url and checks every school number belongs to the
   board.
3. `node scripts/special-ed-sources-rows.mjs SCRATCH\out` prints the table for
   [special-ed-sources.md](../special-ed-sources.md).
4. `pytest -q pipeline/tests/test_family.py`, then rebuild the site.
