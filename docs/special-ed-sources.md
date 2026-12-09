# Where each board lists special education classes and its own before/after-school programs

A parent asked what programs run in a school's building. Licensed child care and EarlyON come from the Ministry's
open lists (matched by street address, [DECISIONS.md](DECISIONS.md#child-care)), and French programs, SHSM, AP and
IB from provincial lists. Two things families ask about have **no open dataset**:

- **Special education classes** (congregated or self-contained classes: gifted, autism, developmental disability and
  others). Every board must post a Special Education Plan; some name the school that hosts each class.
- **Before- and after-school programs a board runs itself** (for example an "Extended Day Program"). Board-run
  programs don't need a child care licence, so they aren't on the Ministry's list.

This page records, for every district school board, where it publishes these (if it does), read on 2026-12-08 with
the brief [board-info-briefs/special-ed-classes.md](board-info-briefs/special-ed-classes.md): one researcher per
twelve boards, then a second reader rechecking every collected row. Collected lists live in
`site/board-info/<board>.json` `school_programs` (`special-ed-class`, `board-before-after`; fields in
[board-info.md](board-info.md)) and show on school pages under "Board programs in this building", with the board
named as the source, the date checked, and the reminder that **entry to a special education class is decided by the
board, through its Identification, Placement and Review Committee (IPRC)**.

Rules applied:

- Rows only from a **clean per-school list**: each school named, each class's kind given, for the current or last
  school year. A plan that describes classes board-wide, by region or by count is "Board-wide only": the source is
  listed here, nothing is collected.
- Schools matched by hand to one school number by name and city, checked against grades; never fuzzy matching alone.
- Section 23 (care, treatment, custody and correction) programs, provincial and demonstration schools and home
  instruction are left out.
- A board page listing the licensed operator at each school is "Operators listed (licensed)": those sites are
  already on school pages from the Ministry's licensed child care list.
- A school missing from a list is never shown as "no class here": lists change every year, and the page only says
  what the board lists.
- A site that refuses automated reading is "Blocked", never "Not found". This site never works around a bot filter;
  a person at that board (or the board itself, `/for-school-boards/#send`) can send the list.

School authorities (hospital and treatment-centre schools, isolate boards, provincial schools) are not in the table:
each is a single school, and the hospital and provincial schools are themselves special education settings.

<!-- table: node scripts/special-ed-sources-rows.mjs <researcher folder> --collected site/board-info -->
