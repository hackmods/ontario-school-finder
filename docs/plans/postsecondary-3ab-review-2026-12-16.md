# Review of university discovery and application planning

Reviewed December 16, 2026 against [the Tier 3 plan](postsecondary-explorer-2026-12-15.md). The counts below describe the files used in this build. Links to Ontario and the institutions identify the underlying sources. This review did not refresh the source files.

**The most useful next addition is a verified path from a subject to a program accepting applications for a particular term.** A student can already find universities where people studied engineering, check institutional resources and save the subject. The site still cannot tell them which campus is accepting applications or which documents their particular program requires. Until the institution confirms those details, keep the check with admissions visible.

## What the evidence supports

| Student question | What the page can answer | Where it stops |
| --- | --- | --- |
| Where has this subject been studied? | [Ontario university enrolment](https://data.ontario.ca/dataset/university-enrolment) covers 23 universities and 36 discoverable subject groups in fall 2024–25. Of 471 university and field combinations, 297 have a published count and 174 have a lower bound because parts were suppressed. | The total combines undergraduate and graduate students. It cannot tell a high school applicant how many first-year seats are available. Fully suppressed cells, zeroes and unknown subjects stay out of discovery. An absent school may still offer the subject. |
| Can I find the current requirements? | Each university has an admissions link and an academic resource. Eighteen resources are calendars. Queen’s and Ottawa link to program directories, OCAD to courses, Laurentian to an archive and Hearst to student resources. | Keep the resource type and year visible. An archived calendar can describe a previous cohort. A field code can span multiple degrees. |
| What does a non-degree listing mean? | The [May 2025 Ontario classification file](https://data.ontario.ca/dataset/ontario-publicly-assisted-university-non-degree-program-classifications) contains 29 selected records at six universities. Each has its published name, institution, record ID and six-digit CIP 2021 code. | A classification alone cannot establish intake, degree approval or immigration eligibility. Keep [Quality Council decisions](https://oucqa.ca/program-approvals-menu/program-approvals/) linked pending reuse permission and stable identifiers. |
| Which dates apply to me? | The [2027–28 ledger](../../site/post-secondary/application-dates.json) contains 20 reviewed milestones, 17 upcoming on the review date. Six upcoming dates come from [OUAC](https://www.ouac.on.ca/guide/undergrad-dates/) and [OCAS](https://www.ocas.ca/support/high-school-partners/important-dates-fall-2027). The remaining 11 come from [Niagara College](https://www.niagaracollege.ca/enrolmentservices/dates/) and Waterloo’s [deadlines](https://uwaterloo.ca/future-students/admissions/deadlines) and [offer timeline](https://uwaterloo.ca/future-students/admissions/timelines). | Only two of 47 institutions have institution-specific dates. A general date can still appear when a student filters by school. Matching a group, institution or subject does not prove that a particular program is included. |
| What should I bring to guidance? | The local shortlist can print selected choices with source links, scope, conditions, review date and questions. Calendar downloads combine identical event IDs. School pages and the guide link to pathway resources. | A saved subject has no selected institution. A saved approval has no confirmed intake. A link from a school to a pathway establishes no local offering. Downloaded calendars are snapshots. |

## Changes in this review

- Field cards now give a linked count and year. For example, Waterloo engineering shows **at least 8,819 students in 2024–25**. Filtering and alphabetical order are unchanged. Card actions line up when titles or counts wrap.
- University charts label the two percentage columns and use matching right edges. Narrow screens place the bar below the subject. College counts, percentages and bars share consistent positions. Paired outcomes align even when one explanation wraps.
- The dates page flags central-only matches for a selected institution. Each link identifies whether it goes to admissions or a homepage. Calendar dates and headings share a baseline. The guidance report separates dates from milestone details and includes the source’s conditions.

## Recommended order of work

### 1. Close the most consequential coverage gaps

1. **Verify five direct college admissions links.** Canadore, Confederation, George Brown, Humber and La Cité currently use homepages. Check the destination and language with two readers. Preserve the homepage fallback if a person cannot confirm the admissions page.
2. **Give the coverage page an application section.** Derive the cycle, last review, covered intakes and institutions with their own dates from the active ledger. Distinguish central-only, institution-specific and no verified dates. Include an official next step for each. Counts should change with Toronto rollover.
3. **Expand the dates ledger by applicant pathway.** Start with each institution’s official deadline directory. Prioritize Group B, transfer, mature and international applicants, winter and spring starts, and programs requiring portfolios, auditions, interviews or supplementary forms. Confirm each group separately. Record an exact closing time and zone only when the publisher supplies both. Route other cases to the official page.

Acceptance examples include a Group A applicant looking at Waterloo outside Engineering, a Niagara applicant checking a January intake and a Group B applicant with no matching date. The first must still see the earlier applicable OUAC deadline. The second must see the correct term’s document deadline. The third must retain a direct route to verification. Equal consideration, last day to apply, response, deposit and acceptance are separate milestones.

### 2. Pilot a verified program and intake record

Use one college and one university with reviewed dates. Start with Niagara and Waterloo so the same students can test discovery through planning. Publish only the individual records that satisfy the checks below.

| Record | Minimum data to keep | Publication condition |
| --- | --- | --- |
| Program | Stable institution and program IDs, official title, credential and level, application code, subject mapping, canonical program URL | Require an explicit institutional match. Keep an approval ID and an application code separate. |
| Offering | Program ID, campus, delivery mode, language, entry term, full or part time, duration, optional co-op, accepting status and as-of date | Require direct evidence for the term and location. Expired status returns to unknown. A campus pin or historical headcount cannot supply it. |
| Requirements | Applicant pathway, prerequisite courses and alternatives, supplemental materials, required versus recommended status, relevant cycle and exceptions | Link each statement to the institution’s requirements. Distinguish a stated minimum from a historical competitive range. Avoid admission chances and scores. |
| Milestone | Stable event ID, publisher, group, applicable offering or institution, intake, type, local day, optional time and zone, exception text, source URL, reviewed date, two readers | Keep service and institutional deadlines distinct. Reject expired or ambiguous joins. Include scope in web, print and calendar outputs. |
| Costs and supports | Official program fee page, fee year, student category, mandatory charges and contact for accessibility or financial aid | Link first. Leave calculations to Tier 3C and service verification to 3D. A provincial average cannot stand in for a program quote. |

### 3. Make the shortlist useful at the next appointment

- Let a student save a specific field and university together, then a verified intake when one exists. Preserve existing saved items and show a clear fallback when an offering is withdrawn. Keep the list local.
- Group common reminders once in print, identify the affected choices and retain separate equal-day events with distinct sources or conditions. Include a readable source reference on paper and a generated date for each report.
- For regional pathways, add school or board, partner college, school year, eligibility, course or credit, contact and application process only with a current local source. Until then, show the provincial resource and a question for the counsellor.

## Release checks

In the December 16 local preview, all 942 bilingual field cards matched the source year, count, lower-bound status and enrolment link. A separate Chromium check covered 47 profiles in both languages at five widths. All 18,460 visible annual chart labels aligned with their bars across those views. Expanded annual enrolment and university field tables fit their containers. See the [college program bars](../../evidence/ps-fields-1280.png), [French university shares](../../evidence/ps-fields-fr-375.png) and [guidance report](../../evidence/planning-shortlist-1280.png).

The full repository check reused the existing source files and generated 25,444 pages. All 696 pipeline tests, 406 browser tests and the source audit passed. Two optional external link checks were skipped. All 2,932 strings had French entries.

Use the [alignment tests](../../tests/e2e/ps-alignment.spec.js), [field browser](../../tests/e2e/university-discovery.spec.js), [calendar](../../tests/e2e/application-dates.spec.js) and [report](../../tests/e2e/guidance-report.spec.js) in English and French. Measure numeric text edges, spacing, common plot and date positions, and wrapping at 375, 768, 1280, 1920 and 2560 pixels. Recheck the source year and lower bounds after a data refresh. Have a person review the French copy, follow the report with a screen reader and inspect a paper printout before release.

## Follow-up completed December 17, 2026

The original findings above describe the starting point. The implementation adds the following coverage.

| Priority | Result | Limits |
| --- | --- | --- |
| Admissions | All 47 colleges and universities have a direct link. The five previous homepage fallbacks now lead to admissions or application instructions. | Canadore and Humber required human confirmation. |
| Dates | 34 milestones in the ledger, 31 still upcoming on December 17. Five new institutions bring direct coverage to seven. The coverage page shows source, term, cycle, review date and remaining event count. | Forty institutions still rely on service-level reminders and their own admissions pages. An applicant must check exceptions. |
| Program pilot | [Niagara Computer Programming](https://www.niagaracollege.ca/media/program/programming/) and [Waterloo Computer Science](https://uwaterloo.ca/future-students/programs/computer-science) have separate records for September 2027. Both link to requirements, fees, sources and filtered dates. | Niagara’s [domestic listing](https://www.niagaracollege.ca/enrolmentservices/admissions/availability/) identified an open intake at Welland when checked. Waterloo’s [application announcement](https://uwaterloo.ca/future-students/news/applications-open) covers the institution. Confirm program capacity, mode, course load and any unlisted language details directly. |
| Guidance | Save a field at its university, or save a reviewed intake. Print one dated report that connects each reminder with the selected choices. | The shortlist is local to the browser. No eligibility inference or regional pathway offering was added. |

The new sources cover [OCAD U](https://admissions.ocadu.ca/apply/guide-admissions), [York](https://futurestudents.yorku.ca/requirements/deadlines), [Toronto Metropolitan](https://www.torontomu.ca/international/admissions/how-to-apply/program-status-international/), [Queen’s](https://www.queensu.ca/admission/applying/dates-deadlines) and [McMaster Engineering](https://www.eng.mcmaster.ca/supplementary-application/). Group B dates for OCAD U do not apply across Ontario. See [the ledger](../../site/post-secondary/application-dates.json) for exact audiences and the [intake records](../../site/post-secondary/intakes.json) for bilingual requirements and primary sources.

**Follow-up verification.** The pipeline rebuild reused the existing download cache. The subsequent full repository check passed in 909 seconds. It generated 25,446 pages and checked 4,544 current approval records and 170 indexed browse pages per language. All 716 pipeline tests and 410 browser tests passed. Two optional live-link tests were skipped. The methodology and French checks passed. The pilot was checked at all five widths, including [desktop](../../evidence/intakes-1280.png) and [French mobile](../../evidence/intakes-375.png). The print checks used Chromium. Physical printing, native screen-reader testing and editorial sign-off remain human checks.
