# Audit 5: the rest of the site (December 21, 2026)

Audit 4 covered colleges and universities. This one covers everything else: school search, the map, school, board,
city and postal-code pages, private and First Nation schools, compare, the shortlist, the guides and the site's
upkeep. It was a read-only audit of the finished build. The owner then asked for all of it to be built.

## What it found, and where it's fixed

| # | Finding | Step |
|---|---|---|
| 1 | "None" shown as the board of First Nation schools whose operator isn't confirmed | 1 |
| 2 | Four dead links on board pages | 1 |
| 3 | 973 schools without a working website link; 773 have a dead one in the Ministry's list | 1, 5 |
| 4 | The map stays empty with no message when the school list can't load; the shortlist and corrections form too | 1 |
| 5 | Private schools with the same name have the same page title | 1 |
| 6 | Uptime alerts depend on GitHub's schedule, which starts late | 1 |
| 7 | Search fails on full board names, a program with a city, "GTA", "near me", phone and school numbers, and misspellings | 2 |
| 8 | Questions such as "bus", "EQAO" or "register" find nothing, though the site has pages for them | 2 |
| 9 | Newer data is out: enrolment by grade and French enrolment 2025-26, October child care, December private schools | 3 |
| 10 | Phone pages up to 78,000 px long (Toronto's city page), against a target of 10,000 | 4 |
| 11 | Registration and calendar dates for two boards only, weeks before kindergarten registration opens | 5 |
| 12 | Few board pages mention the Student and Family Support Office, open since September 1, 2026 | 5 |

## Corrections to the audit's own figures

- It said 18 of 84 board pages don't mention a support office. The right count was 36: 27 of the 75 boards read, and the 9 not read.
- It said GitHub's uptime check had never run on its schedule. Its first scheduled run came at 10:51 pm on December 21. It failed, correctly: the site was down.
- Eleven boards were marked as refusing automated reading because our reader cut robots.txt rules short at a `*`. They allow it, and two readers have now read them.

## What only a person can do

- **Read ten boards** whose websites refuse automated reading: Toronto, Peel, Ottawa-Carleton, Rainbow, Toronto Catholic, Dufferin-Peel Catholic, Peterborough Victoria Northumberland and Clarington Catholic, Renfrew County Catholic, CSDC de l'Est ontarien and MonAvenir. Providence turns AI readers away too.
- Send the permission emails in [outreach.md](../outreach.md), review the French, and try the site with a screen reader.
- Confirm which boards are under supervision. Ontario's page refuses automated reading.
