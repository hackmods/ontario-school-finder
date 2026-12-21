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

## Colleges' and universities' own websites (read December 21, 2026)

The undergraduate program lists and the college program statuses come from each school's own website. This is what each
site's terms said on the day a reader checked them.

**What the site keeps:** the program's name, its credential, its address, the date, and (for colleges) the status. These
are facts. Descriptions, requirements, averages, fees and admission codes are never copied.

**The owner's decision (December 21, 2026):** list these facts now, including for schools whose terms ask for written
permission, and send the permission emails afterward (drafts in [outreach.md](outreach.md)). This carries some risk, so
there is a switch.

**The switch:** `site/post-secondary/publishing.json` sets each school to `list` or `link`. Change one word to `link`, build
and publish: every row from that school leaves the pages, the search and the saved data, and a link stays. Do this the
same day a school asks. `pipeline/tests/test_degree_programs.py` proves it works.

**Never used for these lists:** ontariocolleges.ca, OUInfo, OUAC, the Quality Council's list and CUDO. They stay links.

| School | Terms | What they say |
|---|---|---|
| Algoma University | [Written permission](https://algomau.ca/privacy/notice-of-website-privacy/) | The site is for personal, non-commercial use, and reproducing or even linking to it needs prior written permission. |
| Algonquin College | Copyright line only | No terms-of-use page is linked from the home page; only a footer copyright line and a privacy statement with no reuse rule. |
| Brock University | Not readable by script | robots.txt returned 403 with a browser challenge page, so nothing else was requested. |
| Cambrian College | Copyright line only | No terms-of-use page is linked from the home page; only a footer copyright line. |
| Canadore College | Not readable by script | The home page returned a JavaScript client challenge to the automated request, so nothing further was read. |
| Carleton University | Copyright line only | The home page footer carries a copyright line linking to library copyright guidance, and no website reuse terms were found. |
| Centennial College | [Personal or non-commercial use](https://www.centennialcollege.ca/legal/) | Printing and copying are allowed for non-commercial, internal or personal use; other copying needs prior written consent, and scraping, data-mining and linking without written permission are prohibited. |
| Collège Boréal | Copyright line only | No terms-of-use page is linked; only a footer copyright line and a privacy policy with no reuse rule. |
| Conestoga College | [Personal or non-commercial use](https://www.conestogac.on.ca/website-terms-of-use) | Use beyond your own personal, non-commercial purposes needs prior written permission. |
| Confederation College | Not readable by script | The home page answered 403, so no terms page was looked for. |
| Durham College | [Written permission](https://durhamcollege.ca/about/governance/information-access-and-privacy) | No text, image, audio, video or logo may be copied or re-transmitted without express written permission. |
| Fanshawe College | [Copyright line only](https://www.fanshawec.ca/site-policies) | The Site Policies page covers external links and privacy with no reuse rule; the only copyright statement seen is a page metadata tag. |
| Fleming College | Copyright line only | No terms-of-use page is linked; only a footer copyright line and a privacy statement with no reuse rule. |
| George Brown College | Not readable by script | robots.txt and the home page both answered 403. |
| Georgian College | Copyright line only | No terms-of-use page is linked; only a footer copyright line and a privacy policy with no reuse rule. |
| Humber College | Not readable by script | robots.txt and the home page both answered 403. |
| La Cité collégiale | Copyright line only | No website terms-of-use page is linked (the directives listed are internal college policies, not opened individually); only a footer copyright line. |
| Lakehead University | Copyright line only | Only a footer rights line and a digital privacy statement were found, with no website terms of use. |
| Lambton College | Copyright line only | No website terms-of-use page is linked (the college copyright policy 4000-6-7 was not opened); only a footer copyright line. |
| Laurentian University | Not readable by script | robots.txt returned 403 with an Incapsula bot block, so nothing else was requested. |
| Loyalist College | [Copyright line only](https://loyalistcollege.com/about/privacy-legal-and-edi-data/) | The website terms give only a copyright contact and require written permission for trademarks, with no rule on reusing content. |
| McMaster University | None found | The home page showed no terms, copyright or legal link and no copyright line in its HTML. |
| Mohawk College | [Written permission](https://www.mohawkcollege.ca/about-mohawk/leadership-and-administration/policies/privacy-and-legal-statements) | No logo, image, media file or text may be copied or re-transmitted without express written permission. |
| Niagara College | [Written permission](https://www.niagaracollege.ca/disclaimer/) | Content may not be copied, reproduced, transmitted or used for other purposes without the written permission of the college. |
| Nipissing University | [Written permission](https://www.nipissingu.ca/about/vice-president-finance-and-administration/marketing-and-communications/copyright) | The copyright page warns that unauthorized copying may infringe and directs permission requests to the marketing office. |
| Northern College | [Copyright line only](https://www.northerncollege.ca/terms/) | The terms page holds accuracy and link disclaimers and disclosure notices with no reuse rule; page metadata says all rights reserved. |
| NOSM University | None found | The home page showed no terms, copyright or legal link and no copyright line in its HTML. |
| OCAD University | Copyright line only | Only a footer copyright line was found, with no website terms of use. |
| Ontario Tech University | [Personal or non-commercial use](https://ontariotechu.ca/terms-of-use.php) | Copies are limited to private, non-commercial use, and any other reproduction or republishing needs prior written permission. |
| Queen’s University | Copyright line only | Only an unlinked footer copyright line was found, with no website terms of use. |
| Sault College | [Copyright line only](https://www.saultcollege.ca/legal) | The legal page covers accuracy, privacy and third-party links with no reuse rule. |
| Seneca Polytechnic | Copyright line only | No terms-of-use page is linked; only a footer copyright line and a privacy notice with no reuse rule. |
| Sheridan College | [Written permission](https://www.sheridancollege.ca/privacy-legal) | Reproduction in any form needs prior written consent, and use beyond personal, non-commercial purposes needs written permission. |
| St. Clair College | Copyright line only | No terms-of-use page is linked; only a footer copyright line beside privacy and social media policies (PDFs, not opened). |
| St. Lawrence College | [Personal or non-commercial use](https://www.stlawrencecollege.ca/terms-of-service) | Only personal, non-commercial use is allowed, and republishing or making derivative works needs explicit permission. |
| Toronto Metropolitan University | [Written permission](https://www.torontomu.ca/terms-conditions/) | Reproducing any part needs prior written consent, and use beyond personal, non-commercial purposes needs written permission. |
| Trent University | Copyright line only | Only a footer copyright line and privacy pages were found, with no website terms of use. |
| Université de Hearst | Copyright line only | Only a footer all-rights-reserved line and a privacy policy were found. |
| Université de l’Ontario français | [Personal or non-commercial use](https://uontario.ca/legal) | Content may be viewed, printed or downloaded for your own educational, non-commercial use; other copying or distribution needs explicit permission. |
| University of Guelph | [Copyright line only](https://www.uoguelph.ca/web/terms/) | The website terms restrict use of the crest and identifier but state no rule on reusing page content. |
| University of Ottawa | None found | The home page footer links privacy and accessibility only, with no terms page or copyright line. |
| University of Toronto | None found | The home page footer links privacy and accessibility only, with no terms page or copyright line. |
| University of Waterloo | [Written permission](https://uwaterloo.ca/copyright) | Non-commercial links that credit Waterloo are permitted, but any other use needs a request to the maintainer or the Secretary of the University. |
| University of Windsor | [Copyright line only](https://www.uwindsor.ca/394207/terms-and-conditions) | The terms page covers privacy, submissions and liability and states no copyright or reuse rule for site content. |
| Western University | [Personal or non-commercial use](https://www.uwo.ca/terms-of-use.html) | One personal, non-commercial copy is allowed; any other copying or reuse needs express prior written permission. |
| Wilfrid Laurier University | Copyright line only | Only a footer copyright line was found, with no website terms of use. |
| York University | [Written permission](https://www.yorku.ca/about/privacy-legal/) | Reproducing any part needs prior written consent, and use beyond personal, non-commercial purposes needs written permission. |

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
