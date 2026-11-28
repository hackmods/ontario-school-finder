# Plan (2026-11-28): be found, serve board staff, and a shorter Student experience

Owner asked for a plan covering three things: get more search traffic, add what was missed for parents and for
school board administrators, and fix the Student experience section ("hard to read and takes up a lot of space").

Rules that stay: no ranking of schools, a source for every number, plain language, no tracking, nothing deployed
without the owner's OK, `./check.sh` is the definition of done, every new string gets French (0 missing).

## What was checked (live site, 2026-11-28)

- In place: canonical links, English/French alternates, share image, `robots.txt`, a sitemap of 11,120 pages
  (4,945 schools, 522 postal areas, 84 boards, each in two languages), `School` markup on school pages.
- Not there: a page per city or town, guide pages, breadcrumb / site / dataset markup, a change ping to search
  engines, a search-engine verification tag in the templates (DNS verification can't be seen from the repo).
- Not there for boards: any page aimed at board staff, a school table with a download, enrolment against capacity
  as a roll-up, similar-school comparison, a "what's new" log, how to cite, a print layout for a school page.
- Student experience on `/school/000078/` (Grade 3 + Grade 6, 13 questions): 1,518 px tall on a 1280 px screen and
  4,012 px on a 390 px phone, about 15% of the whole page on a phone. 558 words.

## Order of work

Each line is one PR. A is small and visible, so it goes first. B to D are search. E to H are boards. I is research.

### A. Student experience, shorter and readable

What makes it long and hard to read today (`site/templates/school.html` lines 265-301, `.sq-*` in `app.css`):

1. Every question is written twice: the quoted wording, then a paraphrase with the answers ("Like to read: yes, i
   agree"). The paraphrase also lower-cases "I".
2. "of 22" repeats under every figure although the card header already says "22 students answered".
3. Earlier years stack as a label plus one line per year under every figure: four extra lines per question.
4. Three bare numbers per question with nothing to show at a glance whether the school is above or below.
5. The intro is 80 words of method before any figure, and each card ends with another method paragraph.
6. On a phone each question becomes a block of about 290 px.

New layout:

- One line per question: a short label ("Like to read"), then a 0-100 track with three marks (this school filled,
  whole board and Ontario as outlined ticks), then the school's figure in bold. Board and Ontario figures sit in
  two narrow columns on wide screens and inside the row's expander on phones.
- Earlier years sit inside the row's expander as a small table (year, this school, whole board, Ontario).
- Tapping a row opens the exact question wording, which answers count as agreeing, each earlier year with its
  code, and every answer with counts. This replaces the separate "Every answer" block.
- Students who answered: once, in the card header.
- Intro cut to one sentence ("What students said about themselves in EQAO's questionnaire. Not a measure of the
  school's quality."). The rest moves into one "How to read this" expander at the foot of the section, together
  with the scale note.
- Small groups: when fewer than 30 students answered, one line says that one student is worth about N points, so
  small differences mean little.
- Same component on board pages and the wording check in Compare, so the three stay alike.
- Fix the "i agree" lower-casing.

Target: at most 1,400 px on a 390 px phone and 800 px at 1280 px for the same school, with a Playwright test that
measures it. No figure, code or source link is removed; some move behind a tap. Accessibility: the track is
decoration, the numbers stay as text in a real table, expanders are `details`.

Decided 2026-11-28: marks on a track (owner). Built on `feat/student-experience-compact`.

### B. Search foundations

- Markup: `BreadcrumbList` on school, board, postal-area pages; `WebSite` on home; `Dataset` on `/data/`; fuller
  board organisation markup. A test parses every JSON block.
- Titles and descriptions led by what people type: school name + city + level; "Schools in <place>".
- IndexNow: key file on the site; `scripts/publish.sh` pings changed pages only after `build.json` shows the new
  build.
- Internal links: every school page links to its board, postal area and (after C) its city.

### C. City and town pages

- `/city/<slug>/` and `/fr/city/<slug>/`: schools grouped by level and by the four systems, map, boards serving
  the place, program flags, links to its postal areas. An index at `/cities/`.
- Filtered views as sections with anchors, not extra pages (French Immersion, secondary, Catholic), so thin
  near-duplicate pages are avoided.
- Places with one or two schools still get a page (parents search small towns), with nearby places linked.
- Before building: count the distinct places and the added size of `site/dist`, and tell the owner.

### D. Guides (written, each with sources)

Six pages under `/guides/`: reading EQAO results; registering for kindergarten; French Immersion entry points by
board (from the board records); how boundaries and out-of-area requests work; who can attend Catholic and
French-language schools; why this site doesn't rank schools and how to compare instead. Linked from school pages
where they answer the question on screen.

### E. For school boards, What's new, how to cite

- `/for-school-boards/`: where each figure comes from and how often it is refreshed, how to correct it, how to
  send a boundary file or give or refuse permission, how to send registration and program information directly
  (the route in for the 9 boards whose sites refuse automated reading), takedown, how to cite and link.
- `/whats-new/`: dated log from a hand-kept file; "Data last updated" on school and board pages.
- Footer, About, Corrections and every board page link to both.

### F. Board page tools

- Sortable table of every school in the board: level, grades, enrolment, latest EQAO, class size, capacity and
  percent full where the board's plan gives it. CSV download.
- Enrolment against capacity for the board, saying how many schools the figure covers.

### G. Schools like this one

Five to eight schools of similar size, grades and student context (measures already in "About the students"),
on the school page and as a one-tap Compare. Method on `/methodology/`. A list, never a score or an order of merit.

### H. Print

A print stylesheet so a school page prints as a one or two page summary with sources, for school councils.

### I. Research before promising (no code yet)

- School closures, boundary reviews and new schools: is there open data (Ministry capital announcements, board
  accommodation reviews)? Report what can be sourced.
- Private schools: moved to piece J below (owner: add them if worth it).
- More official boundaries: depends on the permission emails.

### J. Private schools, as a directory only (after C)

What exists (checked 2026-11-28):

- The Ministry's "Private school contact information" list: Open Government Licence, updated 2026-11-02. Name,
  address, grades, and whether the school may grant secondary diploma credits.
- Results: almost none. Private schools don't have to write the Grade 3, 6 or 9 EQAO assessments. EQAO's 2025-26
  open files hold about 6 non-public schools for Grade 3 and about 12 for the Grade 10 literacy test, out of well
  over a thousand private schools. Not enough to show or compare.
- Private school enrolment and inspection datasets are on the catalogue but with no licence stated and last
  touched in 2021-22. Leave them out unless the Ministry confirms the licence.

So private schools can be listed, not measured. Worth doing because parents ask "what else is near me" and the
names are searched, as long as the two kinds are never mixed:

- A plain page per private school: name, address, map, grades, whether it can grant diploma credits, website,
  and a short note that the Ministry does not publish results for private schools and inspects only those that
  grant diploma credits.
- Listed in their own labelled group on city and postal-area pages and as a separate map layer that is off by
  default. Found by search with a "Private" badge.
- Never in Compare, never beside public school figures, no medians. `/about/` wording updated.
- Check the school website links the same way as the public ones before showing them.

## Only the owner can do

1. Verify the site in Google Search Console and Bing Webmaster Tools and submit the sitemap.
2. Email the 7 boards about boundaries (`docs/attendance-boundaries.md`); the new board page gives them a link.
3. Ask for links: boards, school councils, libraries, newcomer agencies, local news, parent groups.
4. Find a French reader to review the translation.
5. Decided 2026-11-28: track marks in A; city pages yes; private schools yes, as a directory only (piece J).

## Status

- [x] A Student experience (#32, live 2026-11-28)
- [x] B Search foundations (#33, live 2026-11-28)
- [x] C City pages (#33, live 2026-11-28)
- [x] D Guides: three built (reading EQAO results, comparing without rankings, French Immersion entry by board).
      Three held until a person confirms the Ministry's wording: kindergarten registration, boundaries and
      out-of-area requests, who can attend Catholic and French-language schools. See
      [../research-2026-11-28.md](../research-2026-11-28.md).
- [x] E For school boards, What's new, how to cite
- [x] F Board tools: sortable tables, CSV per board, space in the board's buildings
- [x] G Schools like this one (4,530 of 4,945 schools have a list)
- [x] H Print: a school page prints as 3 pages (it was 31). One or two would mean dropping more.
- [x] I Research report: [../research-2026-11-28.md](../research-2026-11-28.md). Nothing to build: no provincial
      open data for closures, capacity, building condition or approved projects.
- [x] J Private school directory: pages, own section on city and postal-area pages, index.
      Not done: private schools in site search and as a map layer (both would put them beside public schools
      in shared lists; needs a design decision first).
