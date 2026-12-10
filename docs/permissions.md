# Permissions and non-open terms: what each source lets the site do

Sources under an open licence (Open Government Licence – Ontario or – Canada, Statistics Canada Open Licence, EQAO's
open data terms) need nothing here. This file is for the rest: Crown material reproduced under the publisher's
general copyright terms, legal material, licence agreements, and any written permission the site receives. The
`licence_status` values are in `pipeline/sources.py` (`LICENCE_STATUS`); the methodology page counts them.

**Not legal advice.** This reads each publisher's own terms as they stood on 10 December 2026. The written replies
logged below are what to rely on; until one arrives, the site uses the most careful reading.

## Statuses

| Status | What the terms allow | How the site uses it |
|---|---|---|
| `crown-ontario-nc` | ontario.ca: reproduce for **non-commercial** purposes, with **no changes** to the content, credit given and Crown copyright acknowledged. Commercial use needs a licence from the King's Printer (except legal materials and anything under the OGL). | Figures shown exactly as published; anything derived says "calculated by this site from …"; a credit line where they appear; never in a download (the build stops: `download_licences` in `site/generate.py`, test I7 in `pipeline/tests/test_output.py`). French pages translate the site's own words, never the quoted material. |
| `crown-canada-nc` | canada.ca: reproduce for non-commercial purposes, with due care for accuracy, the full title and author, and (for some departments) a statement that the copy isn't affiliated with or endorsed by the Government of Canada. | Same as above, plus that statement. No source uses it yet (the IRCC list of designated learning institutions would). |
| `legal-material` | Ontario statutes and regulations may be reproduced by anyone, without permission or charge, if reproduced accurately. | O. Reg. 261/19, Table 1 (First Nation schools): transcribed by hand, credited "© King's Printer for Ontario, 2019", marked as not an official version. |
| `licensed-agreement` | Whatever the publisher's agreement says, read in full first. | None yet. CMHC rental figures wait for owner item J6 (read the CMHC data licence agreement). |
| `permission-granted` | What the publisher agreed to in writing, logged below. | None yet. CUDO/COU, OCAS and ONCAT would go here if they ever agree. |

## Sources with these statuses (December 2026)

| Source | Status | Why |
|---|---|---|
| OSAP default rates and Repayment Assistance Plan usage rates, 2022 and 2023 (`osap-default-2022-*`, `osap-default-2023-*`) | `crown-ontario-nc` | Published on osap.gov.on.ca with no licence named, so ontario.ca's copyright terms apply. The 2021 files link the OGL and stay `open`. The "default or the plan, either one" rate is OSAP's own column (`combined`), not calculated here. |
| College and University Strategic Mandate Agreements: historical data, targets and results | `crown-ontario-nc` (linked, not used) | Its catalogue record names "Ontario.ca Terms of Use" (`license_id: ontario.ca-tou`, read through the data.ontario.ca CKAN API on 2026-12-10), not the permissive Ontario Open Data Terms of Use v1.0. |
| Ontario Regulation 261/19, Table 1 | `legal-material` | A regulation. |

## Questions sent and replies

| To | Asked (date, by whom) | Question | Reply (date, who, what it allows) |
|---|---|---|---|
| Publications Ontario, copyright@ontario.ca | not yet sent (owner item J2) | See the draft below | |

### Draft email to Publications Ontario (owner item J2: send from your own address)

> Subject: Non-commercial reproduction of OSAP default rates on a free public website
>
> Hello,
>
> I run Ontario School Finder (https://ontarioschoolfinder.ca), a free website that helps families find and
> compare Ontario schools, colleges and universities. It has no advertising, sells nothing and has no paid
> features. There is one optional "buy me a coffee" link for anyone who wants to help with hosting costs;
> it changes nothing on the site.
>
> The site shows OSAP's published default rates and Repayment Assistance Plan usage rates (2022 and 2023) on
> each college and university page, exactly as published, credited "© King's Printer for Ontario", with a link
> to the OSAP page.
>
> Two questions about ontario.ca's copyright terms:
>
> 1. Does a free, ad-free site with an optional donation link count as non-commercial use?
> 2. Each institution's rate is shown beside the published Ontario-wide rate, with a table of the years. Does showing
>    published figures this way count as "no changes to the original content"?
>
> Thank you,
> [name]

When a reply arrives: paste the date, sender and the part that answers each question into the table above, and
record what changes (if anything) in `docs/DECISIONS.md`.
