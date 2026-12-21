# Audit 4: colleges and universities · December 21, 2026

A review of the live postsecondary section (build `2026-12-19T13:42:36`), with the owner's decisions and the order of work.

## What the audit found

- **Stale facts.** Two admissions links were dead (Fanshawe, Université de l'Ontario français). Closing campuses were shown as open. The pages didn't mention the 2026 changes to OSAP grants and tuition.
- **Search.** The college program search found nothing for "psw", "hvac", "software developer", "nursng", "diploma nursing" or "toronto nursing". "ai" matched 1,152 programs because it matched inside words. `/search/?q=nursing` said no schools match.
- **Safeguards.** No scheduled link or uptime check, no accessibility scan in the tests, and no privacy, accessibility, terms or `security.txt` page. A scan of 33 pages found two repeated faults: a label on the map container and some small links.
- **Layout.** Two postsecondary home pages overlap. The hub opens with 13 equal cards. On a phone, research is about 40,000 px tall, and the directory, supports and Toronto profile about 20,000 px each.
- **Coverage.** Own application dates for 7 of 47 institutions, two careers, four missing fee links, 28 missing international fee links, 29 institutions with no teaching language. No list of university degrees.

**Correction.** The audit named two closing campuses. Reading for step 1 found three more announced closings (Georgian's Orillia and Muskoka, Centennial's Story Arts Centre) and Confederation's plan for 2027.

## Decisions (owner, December 21, 2026)

| Topic | Decision |
|---|---|
| Shipping | Each step is a tested pull request, merged when the full check passes. The owner publishes. |
| Degree list | Undergraduate programs, including law, medicine and teaching where the university lists them |
| College intake statuses | A monthly snapshot that always shows its date and never lapses with age |
| Schools whose terms restrict reuse | List plain facts now (name, credential, link, date), ask permission after, and remove a school on request |

These replace decision D4 in the [audit 3 plan](audit-3-plan-2026-12-18.md) ("keep two intakes") and the earlier choice not to list university programs.

ontariocolleges.ca, OUInfo, OUAC, the Quality Council and CUDO stay link only. Agents draft permission emails and never send them.

## Order of work

1. Corrections
2. Search
3. Safeguards
4. Layout
5. Undergraduate degree list
6. College intake statuses
7. Coverage: application dates, careers, fees, teaching language

Progress is in [HANDOFF](../HANDOFF.md#audit-4-december-21-2026).
