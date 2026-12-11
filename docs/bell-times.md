# Bell times and other school-level data families ask for (research, 2026-12-08)

A visitor asked for each school's bell times. **Pilot built 2026-12-10 (step 10):** Niagara Catholic only, in site/bell-times/B67156.json, hidden until a second reader fills checked_by (see below). This note records what was found, so the work can
start without redoing the research. Sources were read on 2026-12-08.

## Where bell times are published

Ontario has no provincial dataset of bell times: each board sets its own.

- **Full lists, one per board (easy).** Waterloo Catholic and Niagara Catholic each publish a 2026-27 PDF with start
  and end times for every school:
  - [Waterloo Catholic bell times 2026-27 (PDF)](https://www.wcdsb.ca/wp-content/uploads/sites/36/2026/07/Bell-Times-2026-2027.pdf)
  - [Niagara Catholic school bell times 2026-27 (PDF)](https://docushare.ncdsb.com/dsweb/Get/Document-2178462/School%20Bell%20Times%202026-2027.pdf)

  One person transcribes and a second checks, the same way as capacity ([capacity-sources.md](capacity-sources.md)).
- **Changes only (partial).**
  - Toronto Catholic lists only the schools whose times change in 2026-27, about a quarter of its elementary schools:
    [TCDSB 2026-27 bell-time adjustments](https://www.tcdsb.org/article/3020997).
  - Toronto public last posted a list of 129 changed schools in 2020:
    [TDSB school start and end times](https://tdsb.on.ca/EarlyYears/Kindergarten/Transportation/School-Start-and-End-Times).
- **On each school's own site (hard).** TDSB has about 580 schools, and many post hours on their own page, for example
  [a "School Hours" page](https://schoolweb.tdsb.on.ca/brock/About-Us/School-Hours). Addresses and layouts differ, so
  a scraper would be fragile. Peel, York and Ottawa public are probably the same (not checked).
- **Untested shortcut: the transportation consortia.** The Ministry's routing standards require each regional
  consortium to hold current bell times for every school it buses
  ([2026-27 routing standards, SB09 attachment (PDF)](https://efis.fma.csc.gov.on.ca/faab/Memos/SB2025/SB09_%20Attach_EN_1.pdf)).
  About 30 consortia cover the province, often 2 to 4 boards each. One email could cover a region; whether they
  share it is unknown. Good first asks: Toronto Student Transportation Group (TSTG) and Ottawa's OSTA. The owner
  sends these, not an agent.

## What makes it harder than capacity

- **Times change every year.** Boards move them to save on buses (TCDSB 2026, TDSB 2020; OSTA in Ottawa is
  reviewing: [CBC](https://www.cbc.ca/news/canada/ottawa/changing-school-start-and-end-time-could-address-school-bus-issues-report-says-1.7287830)).
  Every entry needs its school year and a checked date, and a yearly refresh.
- **One time per school is not always enough.** Kindergarten, regular and French Immersion classes, or the two parts
  of a JK-12 building, can run on different times. The record must allow several start/end pairs with a label.
- **Gaps must look like gaps.** A school with no collected time says "not collected, see the school's site" with a
  link, never a blank and never "none".

## Suggested shape and effort

- About a day: a `bell_times` field in the per-board records under `site/board-info/` (as `school_programs` is), shown
  on school pages and in Compare; collection instructions in `docs/board-info-briefs/`; the first boards that post
  full lists.
- Then about one batch per 10 boards, like capacity. Boards that post times school by school are the slow part:
  consortia data or a per-board scraper would speed them up.
- Pilot: the full-list boards above, plus a sample email to two consortia.

## Other data families would use (not on the site yet)

- **Feeder schools** (which elementary schools lead to which high school). Most boards publish family-of-schools
  lists or pathway tables; they change rarely and parents ask about them constantly. Worth more per hour of work
  than bell times.
- **Lunch and recess times, and the secondary timetable model** (semesters, quadmesters or other). These are on the
  same pages as bell times, so collect them in the same pass.

Already on the site, so not part of this: child care, EarlyON and before/after care in the building, board-listed
special education classes, SHSM, AP, IB, French Immersion and Extended French (see [DECISIONS.md](DECISIONS.md)).

## Pilot: Niagara Catholic (2026-12-10)

- File: site/bell-times/B67156.json. 58 schools matched to Ministry school numbers; each has start, end, the name as the board lists it, and a match_note where the match relied on a suffix such as (NF) or (GR). Source: the board PDF above, read 2026-12-10. checked_by and checked_on are empty on purpose.
- **The generator shows nothing from a board file until checked_by is filled in** (family.BellTimes). Then the school page shows a Bell times row with the source and read date; a school the list does not name says so.
- **Second reader, please:** open the PDF and compare every row. One known question: the PDF text order and its on-page layout disagree by one row near the middle of the list; the transcription follows the stored text order and the file's reader_notes give the evidence. Also settle the unmatched row (Pope Francis Centre, 09:10 to 14:00): the Ministry list has an elementary and a secondary Pope Francis school in Thorold.
- Waterloo Catholic is the next board with a full list; use the same file shape.
