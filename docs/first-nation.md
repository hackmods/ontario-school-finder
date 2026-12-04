# First Nation schools (`site/first-nation/`)

First Nation schools are a **fifth system** on the site, beside the four publicly funded ones (English public,
English Catholic, French public, French Catholic). They have the same kind of page, the same place in search, maps,
city and postal-area lists, nearby lists and Compare, and their own colour (`--c-fn`, #a3264b) and label
("First Nation"). They are run by a First Nation, its education authority or the federal government, and funded
mainly by the federal government, not by Ontario's Ministry of Education.

This file is the method: what the rules are, where everything lives, how the records were built on 2026-12-03, and
how to refresh, correct, take down or add a school. Plan: PR hackmods/ontario-school-finder#44. Launch notices and
the reply log: [first-nation-outreach.md](first-nation-outreach.md). Map pins: [first-nation/pins.md](first-nation/pins.md).

## Why it exists

A teacher pointed out that her old school, Ahgwahbuush Memorial School (Poplar Hill Education Authority), wasn't on
the site, and that remote First Nation schools often don't write EQAO. Looking into it showed something worse. 53
First Nation schools were already on the site, taken from the Ministry's private school list, where a school that
grants Ontario diploma credits is registered with the condition "First Nation". Their pages said "Private school …
not publicly funded", gave private-school advice and kept them out of search, and most had no map location. The
owner asked that First Nation schools be on par with public schools, "so they don't feel second class".

## The owner's decisions (2026-12-03)

| | decision | what it means in practice |
|---|---|---|
| 1A | Consent | List every school a government list names, now. Notify each First Nation or education authority at launch, then change or remove on request. A **hand-found** school (on no government list, like Ahgwahbuush) is added **only after a yes**. No reply means not listed. |
| 2A | Full peers | A fifth system, not a section of the private directory, not a footnote. |
| 3C | Results | Never take EQAO or any other results. Link to reports a First Nation or authority publishes itself. Offer a way to send results (`/for-first-nations/#send-results`). |
| 4B | Location | A map pin only where two independent readers agree. Until then, show the community boundary. |
| 2A, revised 2026-12-04 | Off by default in search | The owner asked that First Nation schools be left out of search results by default, like private schools. Search, the header suggestions, "near me" and the Map leave them out until a visitor asks (a "Show them" note with the count, `?fn=1`, the First Nation chip, or the Map's First Nation box). School pages, city and board lists, Compare and `/first-nation-schools/` are unchanged. |
| 5C | Launch | No review round before launch. A page for First Nations and education authorities (`/for-first-nations/`) invites corrections. |

The owner also ruled out: pulling, inferring or estimating results; census figures about a community; ranking
anything; listing a hand-found school before its authority says yes; a pin from a geocoder guess or a community
centre point; copying 211 or any other unlicensed directory text; sending outreach (drafts only); changing provincial
numbers.

## Rules

- **Never "private", never second class.** The school page (`site/templates/school-fn.html`) says who runs it and how
  it's funded in plain words. It is in every list a provincial school is in, except that search and the Map leave First Nation schools out until a visitor asks for them (decision 2A, revised 2026-12-04).
- **Results belong to the community.** Never shown, never estimated, never borrowed from somewhere else: EQAO
  results, enrolment, class sizes, student or census figures, medians. First Nation schools are never in a provincial
  median, a "schools like this one" list, a nearest-school area or a board area. Missing figures carry the coverage
  reason `held_by_community` ("Held by the community" in Compare), never a blank that reads as zero. The page links
  to OCAP® (First Nations Information Governance Centre) and to `/for-first-nations/#send-results`.
- **Read the page before you write the record.** Every fact needs a source the researcher fetched and read: the
  school's, First Nation's or education authority's own pages, Government of Canada or Ontario pages, or news.
  Search-engine snippets don't count.
- **Directories and job boards are leads only.** 211, Teach for Canada, Canpages, Indeed, Glassdoor, Yellow Pages and
  the rest in `LEAD_HOSTS` (`pipeline/first_nation.py`) can point you to a source, but are never one; the build stops
  if a record cites one. A fact that rests only on a lead stays `null` and the page says "not confirmed yet" or
  "grades not listed". Copy no directory text.
- **Name the school the way the community writes it.** The Ministry's and the regulation's spellings go in
  `aliases`, so search finds every form.
- **Summarise, don't guess.** Level, grades or operator with no confirming source stay `null` (level shows as
  "unconfirmed" and the school is listed under both levels). Doubts go in the record's `notes`. Notes are for
  maintainers and never shown.
- **A pin needs two readers** within 150 m (`PIN_AGREE_M`). See "Map location" below.
- **Outreach is drafts only.** The owner sends every message from their own address. No agent sends outreach.
- **Take-downs happen the same day,** no reason needed (steps below).

## Where things are

| file | what |
|---|---|
| `site/first-nation/schools.json` | the records: one per school, plus `stays_private`, `regulation_unmatched`, `withdrawn` |
| `site/first-nation/reg-261-19.json` | hand transcription of O. Reg. 261/19 Table 1, with read date, amendment, currency and the King's Printer notice |
| `pipeline/first_nation.py` | checks the records against the public lists (`validate`), places each school, builds the records, the community map layer, nearby lists and the report section |
| `pipeline/build.py` | adds the First Nation records to `schools` after the provincial ones; index `a` (other names, community, sites) and `pk: "c"` (no pin) |
| `pipeline/private.py` | leaves First Nation schools (listed or withdrawn) out of `site/private-schools.json` |
| `pipeline/sources.py` | `PRIVATE_RESOURCE`, `RESERVES_RESOURCE` and the regulation, with licences |
| `site/generate.py` | `fn_view`, `first_nation_page`, `first_nation_pages`, `fn_questions`; writes `dist/redirects.map` |
| `site/templates/school-fn.html` | the school page |
| `site/templates/first-nation-schools.html`, `for-first-nations.html` | the list and the page for First Nations and authorities |
| `site/static/js/first-nation.js`, `maps.js` (`addCommunities`) | the community outlines map layer |
| `site/i18n/fr/first-nation.json` | French for every new string |
| `docs/first-nation/pins.md` | readers, agreed pins, single-reader finds, schools placed by postal area |
| `docs/first-nation-outreach.md` | who to notify (from each operator's own site), drafts, reply and correction log |
| `pipeline/tests/test_first_nation.py`, `tests/e2e/first-nation.spec.js` | tests (below) |
| `scripts/diff_provincial.py` | proves provincial outputs didn't change |

## Sources

| source | used for | licence | how it's read |
|---|---|---|---|
| Ministry of Education, private school contact information (data.ontario.ca) | which schools; Ministry number, address, diploma credits, program type, level | Open Government Licence – Ontario | downloaded by the pipeline; rows with "School Special Conditions Type" = "First Nation" |
| Ontario Regulation 261/19, Table 1 (Reciprocal Education Approach) | which schools; the community each serves | King's Printer for Ontario permission to reproduce, marked "not an official version" | **by hand**: e-Laws refuses automated reading, so a person reads it in a browser and transcribes it |
| Natural Resources Canada, Canada Lands Survey System administrative boundaries (ArcGIS REST, layer 0, `jurisdiction='ON'`) | the reserve outline for each community | Open Government Licence – Canada | downloaded as GeoJSON; the pipeline stops if 500 or more come back (the server's page size) |
| Statistics Canada 2021 FSA boundaries (already in the pipeline) | placing a school in a town that has no agreed pin | Statistics Canada Open Licence | existing loader |
| OpenStreetMap; NRCan Geolocation Service | map pin readers | ODbL (credited on maps); Open Government Licence – Canada | Overpass and Nominatim; geolocator exact-address answers only |
| Each school's, First Nation's or authority's own pages; Government of Canada and Ontario pages; news | every other fact | each fact links its page and the date it was read | by hand |
| Licensed child care list (already in the pipeline) | child care with the same postal code as the school | as for provincial schools | existing loader |

The federal "First Nations Location" dataset isn't needed: the regulation and the schools' own pages give community
names, and NRCan gives the outlines.

## How the records were built (2026-12-03)

1. **Account for every listed school.**
   - The Ministry's list flags 53 schools "First Nation".
   - Table 1 has 77 items (one revoked, plus 43.1).
   - Matched by hand, they make 75 schools:
     - 52 with a Ministry number;
     - 23 on the regulation only, given permanent ids `F00001`–`F00023`;
     - 63 in the regulation.
   - Keewaytinook Internet High School alone covers 14 items, one per community site.
   - Cat Lake Christian School stays in the private directory (`stays_private`): no public source shows a First
     Nation or its authority runs it.
   - Name variants to watch: Mundo Peetabeck/Peetabeck, Pic River High School/Biigtigong Nishnaabeg, Lydia Lois Beardy
     Memorial/John George Martin Memorial (both Wunnumin Lake), Vezina Secondary/Vezina.
2. **Ids.**
   - A school with a Ministry number keeps it as its id; none collide with the 4,945 provincial numbers.
   - A school without one gets `F` plus five digits, never reused. The next free id is **F00024**.
3. **Research, then a second reader.**
   - One researcher agent per batch of schools, briefed with the rules above, filled each record from sources it read.
   - A verifier agent re-read every source and checked each fact against it.
   - Doubts and conflicts went into `notes`.
   - A final pass cleared any value that rested only on a lead. On 2026-12-03 that cleared three grade ranges
     (Bimose, John George Martin, Simon Jacob). It also moved prose out of `community` for ten town schools (for
     example "serves about 24 remote First Nations"), so no page shows an unconfirmed count.
   - Search a record's `notes` for "211", "infer", "assum" and "lead" before trusting a value.
4. **Level.**
   - The Ministry's level where there is one.
   - For a regulation-only school, its name ("Elementary") or its own page ("Elementary Student Registration").
   - Otherwise `null` (Wasauksing Kinomaugewgamik).
5. **Communities.**
   - Each on-reserve school gets the NRCan `adminAreaId` of its reserve(s) in `reserve_ids`, matched by name and
     checked by hand.
   - A school in a town (Thunder Bay, Sioux Lookout, Kenora, Fort Frances, Brantford, North Bay) has none.
6. **Pins**: see below.
7. **Operators.**
   - From the operator's own site, with `kind` one of `first-nation`, `education-authority`, `federal`, `other`.
   - 24 are `null` (not confirmed; 25 on 2026-12-03 before the link check below): the page says "Not confirmed yet".

Result on 2026-12-03:
- 75 schools in 53 communities on the map.
- 3 pins; 59 placed inside their community; 13 placed by postal area.
- 47 with grades not confirmed, 25 with operator not confirmed, 51 with a website.

## Record fields (`schools[]`)

| field | meaning |
|---|---|
| `id` | Ministry number, or `F` + 5 digits |
| `name`, `aliases` | as the community writes it; other spellings (Ministry and regulation names are added at build time) |
| `ministry_number`, `regulation_items` | the lists that name it |
| `community`, `reserve_ids` | the First Nation community's name (a name only, no prose); NRCan reserve ids |
| `operator` | `{name, url, kind}` or `null` |
| `level`, `grades`, `label` | `elementary`/`secondary`/`both`/`null`; e.g. `JK-8` or `null`; `adult`, `online`, `education-body`, `preschool`, `alternative` or `null` |
| `address`, `city`, `postal_code`, `phone`, `website` | as the school publishes them (the report lists where they differ from the Ministry's) |
| `sites` | community sites of a school that teaches in several (KiHS) |
| `pin` | `{lat, lon, readers: [{by, lat, lon, source}, …2], agree_m, checked}` or `null` |
| `reports` | `{title, url}` reports the First Nation or authority publishes itself |
| `sources` | `{url, what, verified}`: every fact's page, what it supports, the day it was read |
| `notes` | for maintainers; never shown |

Top level: `stays_private` (`{ministry_number, name, reason, url, verified}`), `regulation_unmatched`
(`{item, reason}`), `withdrawn` (`{ministry_number or id, date}`), `verified`.

## What the build checks (it stops with "expected …, found …")

`first_nation.validate` stops the pipeline when:
- a Ministry "First Nation" row is in none of `schools`, `stays_private` or `withdrawn`;
- a Ministry number in the records is gone from the Ministry's list (closed or renumbered);
- a regulation item is neither matched nor in `regulation_unmatched`, or a matched item is gone from Table 1;
- an id is duplicated or badly formed, or a level, label or operator kind is outside the fixed lists;
- a reserve id is missing from NRCan's Ontario reserves;
- a pin has fewer than 2 readers, readers more than 150 m apart, a pin outside Ontario, or a bad `checked` date;
- a school has no way to be placed (no pin, no reserve, no postal code);
- a source has no URL, no `what` or no date, or is a directory or job board;
- a date is later than today.

## Map location

- **Pin**: two independent readers within 150 m.
  - OpenStreetMap counts as **one** reader, however many features match.
  - The NRCan geolocator counts only for an exact street-address answer (qualifier POSITION or ADDRESS), never a
    place name or community centre.
  - A school, First Nation or authority confirming the spot, or a published map link, is also a reader.
  - Most schools on reserves have no civic address the geolocator knows, so their second reader will usually be
    the community itself.
- **No pin yet, school on a reserve**: the reference point is `representative_point()` of the reserve outline(s).
  The page shows the outline (NRCan), no pin, and says distances are "from the community".
- **No pin yet, school in a town**: the reference point is a point inside the school's postal area (FSA). The page
  shows the postal area and says distances are "from the postal area".
- In the data, `point_kind` is `school`, `community` or `postal`. Index and map points carry `pk: "c"` unless
  pinned, and every map skips `pk: "c"` when drawing pins. Results lists show "≈" before those distances.
- The community layer `site/data/geo/first-nation-communities.geojson` holds only reserves linked to a school. Each
  feature has the English and French names and the school ids; clicking it lists them.

## On the site

- `/school/<id>/` (`school-fn.html`) has these sections:
  - **Header**: who runs it and the funding line.
  - **Attendance**: who can attend, and the Reciprocal Education Approach.
  - **Overview**: map, outline and location note.
  - **Programs**: diploma credits. Language and culture are "not collected yet".
  - **Results**: "Results belong to the community", and reports the authority publishes.
  - **Supports**.
  - **Nearby**: child care with the same postal code, EarlyON, and nearby schools of any system, with distances
    saying where they're measured from.
  - **Questions to ask**.
  - **Sources**: every page with its date, the pin readers, and the King's Printer notice.
- `/first-nation-schools/`: list with filter (name, community, city, operator), map of communities.
- `/for-first-nations/`: what we show and why, sources, correct (`#correct`), take down (`#remove`), add
  (`#add`), send results (`#send-results`), cite. Linked from every First Nation page and the footer.
- Counts everywhere read "<provincial> + <N> First Nation", never one total. `scripts/check_counts.py` checks both.
  City pages count First Nation schools apart from "publicly funded" ones.
- Compare:
  - "First Nation school" as the type, and "Not part of a school board".
  - "Held by the community" for missing figures.
  - No area census figures.
- Old `/private-school/<n>/` addresses answer **301** to `/school/<n>/`, in both languages, with and without the
  final slash. `site/generate.py` writes `dist/redirects.map`. The Dockerfile moves it to
  `/etc/nginx/redirects.map`, `deploy/nginx.conf` reads it with `map $uri $moved`, and `scripts/serve.py` does the
  same for tests.
- Methodology `#first-nation` explains all of this to the public.

## Checks

- `pytest -q pipeline/tests`. `test_first_nation.py` covers:
  - records: ids, URLs, dates, no lead sources, two-reader pins, every school placeable, `validate` catching what it
    should, take-downs;
  - built data: a system of its own, nothing borrowed or zero, never in provincial figures.
- `python scripts/diff_provincial.py <old site/data> site/data` compares provincial outputs between two builds:
  - provincial school files are identical, except nearby lists, which may only gain First Nation schools;
  - postal-area lists may only gain First Nation schools;
  - boards, context, geo layers and meta are identical.
  - On 2026-12-03 it printed "4945 provincial schools compared, 75 First Nation schools added / provincial data
    unchanged".
- `tests/e2e/first-nation.spec.js` covers:
  - EN and FR pages, never "private";
  - outline or postal area;
  - search by name and community, Compare, the map layer toggle, the list, `/for-first-nations/`;
  - the 301s, 390 px layout.
  - It also saves `evidence/fn-school-390.png`, `fn-school-1280.png` and `fn-list-1280.png`, which `check.sh`
    requires.
- `node scripts/i18n-coverage.mjs` must report 0 without French.
- `SLOW=1 npx playwright test tests/e2e/links.slow.spec.js -g "First Nation"` opens every link in the records
  (websites, operators, sources, pin readers). It fails only on a page that's gone (404, 410, no answer). Pages
  that block scripts (403, 202, 429, or answer browsers only) are listed as notes to check by hand. Run it after
  every research pass and before launching new records.

### Link check, 2026-12-03 (after launch prep, before the first deploy)

12 of 125 links didn't answer a script. In a browser:
- **Gone**: a news story cited for "who runs" the five Six Nations federal schools; the Six Nations council's page
  on Kawenni:io/Gaweni:yo (its old website is gone); the KiHS Weagamow page, the only source for North Caribou Lake
  First Nation High School; `fortalbany.ca` (no site at all), the only source for Peetabeck Academy; a second copy
  of the Wunnumin Lake news story.
- **Moved**: NRCan's Geolocation Service page (pin readers, methodology, school pages).
- **Fine in a browser**: Batchewana, Bimose and Kiizhik (block scripts), TBnewsWatch (blocks automated readers),
  `www.7generations.org` (the address without `www.` drops the connection, so the operator link now uses `www.`).

Replacements, each read in a browser:
- ISC's 2023 committee appearance page: seven federal schools remain, five at Six Nations and one at Mohawks of
  the Bay of Quinte. It now backs the five Six Nations federal schools and Quinte Mohawk School.
- ISC's 2025 Question Period note: Kawenni:io/Gaweni:yo is an elementary and secondary immersion school on the
  reserve. ISC calls it band-operated, but the operator stays `null` because operators come from the operator's own
  site.
- Lac des Mille Lacs First Nation's own 2019 communique: it opened its school in the former Hyde Park School in
  Thunder Bay. I.R. Churchill now shows the First Nation as its operator.

North Caribou Lake and Peetabeck now rest on the Ministry's list alone.

## Refreshing

- **New Ministry private school list**:
  1. Update `PRIVATE_RESOURCE` in `pipeline/sources.py` and run the pipeline.
  2. A newly flagged "First Nation" row stops the build. Research it and add a record: it's on a government list,
     so under 1A it is listed now and its authority notified. Or add it to `stays_private` with a reason.
  3. A Ministry number that disappears stops the build too. Check whether the school closed or was renumbered.
  4. Then run `python -m pipeline.private` to rebuild the private directory without First Nation schools.
- **Regulation amended**: e-Laws shows the currency date and last amendment.
  1. Read Table 1 in a browser and update the items, `read`, `currency_date` and `last_amendment` in
     `reg-261-19.json`.
  2. An unmatched new item stops the build.
- **NRCan outlines** download with every clean build. A reserve id that disappears stops the build.
- **Records**: re-read each record's sources once a year.
  - Update `sources[].verified` and the top-level `verified`.
  - Fix what changed.
  - Open every `website` and source link again: a page that moved gets its new address, and a page that's gone
    takes its fact with it.
  - The report's "Where a record differs from the Ministry's list" table shows what to recheck.
- **Pins**: when a second reader turns up (often the community confirming the spot), add the pin with both readers,
  `agree_m` and `checked`, and move the school's row in `pins.md` to "Agreed".

## Requests from a First Nation or education authority

Log every request and what was done in [first-nation-outreach.md](first-nation-outreach.md), then rebuild, run
the checks and deploy.

- **Correct a fact**:
  1. Change the record.
  2. Add a source: the page that shows the right fact; or, for a correction given in writing, the authority's
     own site as `url`, with `what` saying "confirmed in writing by <authority>, <date>".
  3. Update `verified`.
- **Take part of a page down** (a phone number, the website, the location): set that field to `null`.
  - A school still needs one way to be placed (pin, reserve or postal code) for distances.
  - If the community wants no map at all, take the whole school down instead.
- **Take a school down** (same day, no reason needed):
  1. Delete its record from `schools`.
  2. Add `{"ministry_number": "<n>", "date": "<today>"}` (or `{"id": "F000nn", …}`) to `withdrawn`.
  3. If it's in the regulation, add `{"item": "<n>", "reason": "taken down at the community's request"}` to
     `regulation_unmatched` for each of its items.
  4. Rebuild and deploy. The page disappears from search and the sitemap. The private directory never picks the
     school back up (`pipeline/private.py` skips withdrawn numbers). The report shows a count only, no name.
- **Add a hand-found school** (only after a yes, logged with its date):
  1. Give it the next `F` id, with `regulation_items: []`.
  2. Fill it from the authority's own pages and what the authority sent.
  3. Add the authority as a source.
  - Ahgwahbuush Memorial School (Poplar Hill Education Authority, JK-8) is the first candidate, through the
    teacher's introduction.
- **Results or reports sent by an authority**: not built yet.
  - When the first arrives, show it exactly as sent, labelled "shared by <authority>, <date>".
  - Never rank it or put it in a median, and take it down the same day if asked.
  - Until then, add a report the authority publishes itself to `reports`.

## Open items (2026-12-03)

- The owner sends the launch notices after deploying ([first-nation-outreach.md](first-nation-outreach.md)).
- Ahgwahbuush: ask Poplar Hill Education Authority, through the teacher, whether to list it.
- 72 schools without a pin, 24 operators not confirmed, 47 grade ranges not confirmed: each gets better as
  communities reply.
- Later: education authority pages; showing results an authority sends; language and culture programs; where
  students go for high school; Indigenous education information on provincial board pages.

## Lessons

- **e-Laws refuses automated reading.** The regulation has to be read in a browser and transcribed. The
  reproduction notice must stay with it.
- **fnigc.ca answers 403 to scripts** (OCAP® link). It works in a browser; keep the link.
- The Reciprocal Education Approach page is `https://www.ontario.ca/page/reciprocal-education-approach`; the
  `/document/…` address 404s.
- **Two OpenStreetMap finds aren't two readers.** Research agents tend to report several OSM features, or OSM plus
  Nominatim, as agreement. They are one source.
- **Research agents cite pages they never read.** A `what` that says "seen in search" or "returned 404" means the
  page wasn't read, so it isn't a source. Five such links reached the records and were only caught by the link
  check. Run the link check before trusting a research pass.
- **Community websites move or vanish** (sixnations.ca relaunched; fortalbany.ca lapsed). Prefer government pages
  (ISC, Ontario) for who runs a school when the community's own page is gone, but set `operator` only from the
  operator's own site.
- **Research agents fill gaps from 211 and job boards** even when told not to cite them. The value ends up in the
  record while the source list stays clean. Read `notes` for lead words before trusting grades, level or operator.
- **Free text drifts into fields.** `community` collected "serves about 24 First Nations" and "located in Thunder
  Bay". Keep fields to names and move explanations to `notes`.
- **A new system touches every count.** City pages first counted First Nation schools as "publicly funded", and
  totals, glance tables and level filters all assumed four systems and two levels. Search for `SYSTEM_ORDER`,
  `LEVELS` and `level_code` usages when adding anything like this again, and run `scripts/diff_provincial.py`.
- Board-shaped tests (`test_every_board_with_regular_schools_has_an_area`) must skip `first-nation` as they skip
  `other`: these schools have no board.
