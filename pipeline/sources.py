"""Source registry.

Every number the site shows carries a ``source_id`` that points at one resource below.
Each resource records its URL, licence and school year; the retrieval date is added at
download time (see ``fetch.py``). If a URL or a file's columns change, the loaders fail
with a clear "expected vs found" message instead of guessing.
"""
from __future__ import annotations

OGL_ON = ("Open Government Licence – Ontario", "https://www.ontario.ca/page/open-government-licence-ontario")
STATCAN = ("Statistics Canada Open Licence", "https://www.statcan.gc.ca/en/reference/licence")
OGL_CA = ("Open Government Licence – Canada", "https://open.canada.ca/en/open-government-licence-canada")
KINGS_PRINTER = ("Reproduced under the King's Printer for Ontario's permission (© King's Printer for Ontario, 2019; not an official version)",
                 "https://www.ontario.ca/page/copyright-information")
# ontario.ca's copyright terms: materials may be reproduced for non-commercial purposes, unchanged, with credit and the
# Crown copyright acknowledged (docs/permissions.md). Not an open licence.
CROWN_ON_NC = ("© King's Printer for Ontario. Reproduced for non-commercial use, unchanged, under ontario.ca's copyright terms (not an open licence)",
               "https://www.ontario.ca/page/copyright-information")

# What a source's terms let us do. Public availability alone is not permission to republish.
LICENCE_STATUS = {
    "open": "Open licence",
    "no-licence-stated": "Published openly by the government, no licence stated",
    "pending-permission": "No licence stated: shown while we ask the publisher for permission, removed on request",
    "link-only": "Linked, not copied (no licence to republish)",
    "facts-only": "Facts from a public list, no licence stated: only which schools offer the program is copied",
    "unavailable": "Not available to download",
    # Crown material that is not open data (audit of 2026-12-10, docs/permissions.md). Figures are shown as published, with
    # the credit line, never in a download labelled with an open licence (pipeline/tests/test_output.py, I7).
    "crown-ontario-nc": "© King’s Printer for Ontario: reproduced for non-commercial use, as published",
    "crown-canada-nc": "© Government of Canada: reproduced for non-commercial use, as published",
    "legal-material": "Ontario law: reproduced accurately, © King’s Printer for Ontario",
    "licensed-agreement": "Used under the publisher’s licence agreement",
    "permission-granted": "Used with the publisher’s written permission (docs/permissions.md)",
}

# statuses whose figures never go in a download labelled with an open licence
NON_COMMERCIAL = {"crown-ontario-nc", "crown-canada-nc", "licensed-agreement"}

DATA_ON = "https://data.ontario.ca/dataset/"

# ---------------------------------------------------------------------------
# Source datasets (the numbers in the brief's table are kept as `brief_no`).
# ---------------------------------------------------------------------------
DATASETS: dict[str, dict] = {
    "sif": {
        "brief_no": 1,
        "title": "School information and student demographics",
        "publisher": "Ontario Ministry of Education",
        "landing": DATA_ON + "school-information-and-student-demographics",
        "ckan_id": "school-information-and-student-demographics",
        "licence": OGL_ON,
        "used_for": "School list, board, address, grades, coordinates, EQAO results (Grade 3, 6, 9, OSSLT) for every year published, student-population context.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly; the newest year is labelled preliminary at first",
    },
    "contact": {
        "brief_no": 2,
        "title": "Ontario public school contact information",
        "publisher": "Ontario Ministry of Education",
        "landing": DATA_ON + "ontario-public-school-contact-information",
        "ckan_id": "ontario-public-school-contact-information",
        "licence": OGL_ON,
        "used_for": "Current phone, email, website and open status; date each school opened.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Monthly",
    },
    "eqao_repo": {
        "brief_no": 3,
        "title": "EQAO Open Data: achievement results",
        "publisher": "Education Quality and Accountability Office (EQAO)",
        "landing": "https://www.eqao.com/about-eqao/open-data/",
        # EQAO's IP Use Policy: data assets may be used under the OGL-Ontario and must be cited "Used under licence".
        "licence": ("Open Government Licence – Ontario (used under licence)", "https://www.ontario.ca/page/open-government-licence-ontario"),
        "used_for": "School results for years the Ministry's school file does not have yet (2025-26), with the level 1–4 split and participation. "
                    "Checked against the Ministry's 2024-25 file: the same percentages for every school.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly, each autumn",
    },
    "sbpr": {
        "brief_no": 4,
        "title": "School board achievements and progress",
        "publisher": "Ontario Ministry of Education",
        "landing": DATA_ON + "school-board-achievements-and-progress",
        "ckan_id": "school-board-achievements-and-progress",
        "licence": OGL_ON,
        "used_for": "Official board-level Grade 6 reading, Grade 10 OSSLT, credit accumulation and graduation rates.",
        "status": "used",
        "licence_status": "open",
        "cadence": "About twice a year",
    },
    "enrol": {
        "brief_no": 5,
        "title": "Ontario public schools enrolment",
        "publisher": "Ontario Ministry of Education",
        "landing": DATA_ON + "ontario-public-schools-enrolment",
        "ckan_id": "ontario-public-schools-enrolment",
        "licence": OGL_ON,
        "used_for": "Enrolment trend for every school, 2011-12 to 2024-25.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly",
    },
    "board_area": {
        "brief_no": 6,
        "title": "Board service area",
        "publisher": "Ontario Ministry of Education",
        "landing": DATA_ON + "board-service-area",
        "ckan_id": "board-service-area",
        "licence": ("Licence not specified (dataset under review)", DATA_ON + "board-service-area"),
        "used_for": "Skipped: the dataset is listed as \"under review\" with no files to download. Approximate board areas are drawn from school locations instead.",
        "status": "skipped",
        "licence_status": "unavailable",
        "cadence": "Under review",
    },
    "fsa_boundary": {
        "brief_no": 7,
        "title": "2021 Census Forward Sortation Area boundary file (cartographic)",
        "publisher": "Statistics Canada",
        "landing": "https://www12.statcan.gc.ca/census-recensement/2021/geo/sip-pis/boundary-limites/index2021-eng.cfm?year=21",
        "licence": STATCAN,
        "used_for": "Postal-area (FSA) outlines, the Ontario outline, and the FSA check for every school.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Every census (five years)",
    },
    "csd_boundary": {
        "brief_no": 8,
        "title": "2021 Census subdivision boundary file",
        "publisher": "Statistics Canada",
        "landing": "https://www12.statcan.gc.ca/census-recensement/2021/geo/sip-pis/boundary-limites/index2021-eng.cfm?year=21",
        "licence": STATCAN,
        "used_for": "Not needed: it was only for joining the board service areas (#6), which are unavailable.",
        "status": "skipped",
        "licence_status": "open",
        "cadence": "Every census (five years)",
    },
    "census": {
        "brief_no": 9,
        "title": "Census Profile, 2021 Census of Population — forward sortation areas",
        "publisher": "Statistics Canada",
        "landing": "https://www12.statcan.gc.ca/census-recensement/2021/dp-pd/prof/index.cfm?Lang=E",
        "licence": STATCAN,
        "used_for": "Area context on postal-area pages: population, children 0–14, families with children, household income, children in low income, languages, and the highest certificate, diploma or degree of adults aged 25 to 64 (long-form sample).",
        "status": "used",
        "licence_status": "open",
        "cadence": "Every census (five years)",
    },
    "childcare": {
        "brief_no": 10,
        "title": "Licensed child care facilities in Ontario",
        "publisher": "Ontario Ministry of Education",
        "landing": DATA_ON + "licensed-child-care-facilities-in-ontario",
        "ckan_id": "licensed-child-care-facilities-in-ontario",
        "licence": OGL_ON,
        "used_for": "Licensed child care in each school's building (same postal code and street number, or the same street number, street and city) and in each postal area.",
        "status": "used",
        "licence_status": "open",
        "cadence": "A few times a year",
    },
    "enrol_grade": {
        "brief_no": 12,
        "title": "School enrolment by grade",
        "publisher": "Ontario Ministry of Education",
        "landing": DATA_ON + "school-enrolment-by-grade",
        "ckan_id": "school-enrolment-by-grade",
        "licence": OGL_ON,
        "used_for": "Added for parents: how many students are in each grade at each school, 2017-18 to 2025-26 (2025-26 is preliminary).",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly",
    },
    "class_size": {
        "brief_no": 13,
        "title": "Elementary class size",
        "publisher": "Ontario Ministry of Education",
        "landing": DATA_ON + "elementary-class-size",
        "ckan_id": "elementary-class-size",
        "licence": OGL_ON,
        "used_for": "Added for parents: class sizes at each elementary school, 2007-08 to 2025-26 (primary classes every year; all classes from 2014-15).",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly",
    },
    "fsl": {
        "brief_no": 14,
        "title": "Public schools offering French as a Second Language (FSL) programs",
        "publisher": "Ontario Ministry of Education",
        "landing": DATA_ON + "public-schools-offering-french-as-a-second-language-fsl-programs",
        "ckan_id": "public-schools-offering-french-as-a-second-language-fsl-programs",
        "licence": OGL_ON,
        "used_for": "Added for parents: which English-language schools offer Core French, Extended French and French Immersion (2024-25, preliminary).",
        "status": "used",
        "licence_status": "open",
        "cadence": "Irregular; the current list is a preliminary 2024-25 list",
    },
    "shsm": {
        "brief_no": 15,
        "title": "Specialist High Skills Major (SHSM) program list",
        "publisher": "Ontario Ministry of Education",
        "landing": DATA_ON + "specialist-high-skills-major-shsm-program-list",
        "ckan_id": "specialist-high-skills-major-shsm-program-list",
        "licence": OGL_ON,
        "used_for": "Added for parents: which high schools offer which Specialist High Skills Major sectors, and for how many years (2025-26).",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly",
    },
    "suspensions": {
        "brief_no": 16,
        "title": "Suspension rates and expulsion rates by school board",
        "publisher": "Ontario Ministry of Education",
        "landing": DATA_ON + "suspension-rates-by-school-board",
        "ckan_id": "suspension-rates-by-school-board",
        "licence": OGL_ON,
        "used_for": "Added for parents: share of each board's students suspended (and expelled) each year, 2007-08 to 2021-22, next to Ontario. The latest year the Ministry has published.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly in the past; nothing newer than 2021-22 has been published",
    },
    "board_finance": {
        "brief_no": 17,
        "title": "School board financial reports (financial statements)",
        "publisher": "Ontario Ministry of Education",
        "landing": DATA_ON + "school-board-financial-reports-estimates-revised-estimates-and-financial-statements",
        "ckan_id": "school-board-financial-reports-estimates-revised-estimates-and-financial-statements",
        "licence": ("Licence not specified on the Ontario Data Catalogue (published openly by the Ministry)", DATA_ON + "school-board-financial-reports-estimates-revised-estimates-and-financial-statements"),
        "used_for": "Added for parents: what each board spent per student in 2024-25 (actual spending from its financial statements), split into classroom instruction, buildings, transportation, administration and other.",
        "status": "used",
        "licence_status": "no-licence-stated",
        "cadence": "Yearly",
    },
    "fsl_enrol": {
        "brief_no": 18,
        "title": "French as a Second Language enrolment",
        "publisher": "Ontario Ministry of Education",
        "landing": DATA_ON + "french-as-a-second-language-enrolment",
        "ckan_id": "french-as-a-second-language-enrolment",
        "licence": OGL_ON,
        "used_for": "Added for parents: how many of each English-language board's students are in Core French, Extended French and French Immersion (2025-26, preliminary).",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly",
    },
    "earlyon": {
        "brief_no": 19,
        "title": "EarlyON Child and Family Centre locations",
        "publisher": "Ontario Ministry of Education",
        "landing": DATA_ON + "earlyon-child-and-family-centre-locations",
        "ckan_id": "earlyon-child-and-family-centre-locations",
        "licence": OGL_ON,
        "used_for": "Added for parents: free EarlyON programs for children up to age 6 in the school building (matched by street address, like child care) and in each postal area (November 2026 list).",
        "status": "used",
        "licence_status": "open",
        "cadence": "A few times a year",
    },
    "nutrition": {
        "brief_no": 20,
        "title": "Student Nutrition Program sites",
        "publisher": "Ontario Ministry of Children, Community and Social Services",
        "landing": DATA_ON + "ministry-of-children-and-youth-services-student-nutrition-program-sites",
        "ckan_id": "ministry-of-children-and-youth-services-student-nutrition-program-sites",
        "licence": OGL_ON,
        "used_for": "Added for parents: whether a school was listed as offering breakfast, lunch or a snack. The Ministry's list is from December 2017, so pages say so and ask families to check with the school.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Not updated since December 2017",
        "historical": True,
    },
    "eqao_sq": {
        "brief_no": 21,
        "title": "EQAO Open Data: student questionnaire results",
        "publisher": "Education Quality and Accountability Office (EQAO)",
        "landing": "https://www.eqao.com/about-eqao/open-data/",
        "licence": ("Open Government Licence – Ontario (used under licence)", "https://www.ontario.ca/page/open-government-licence-ontario"),
        "used_for": "Added for parents: what students who wrote each EQAO assessment said about a few things (liking to read, liking math, feeling prepared, keeping at it), for the school, its whole board and Ontario. Latest year only.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly, each autumn",
    },
    "private_list": {
        "brief_no": 22,
        "title": "Private school contact information",
        "publisher": "Ontario Ministry of Education",
        "landing": DATA_ON + "private-school-contact-information",
        "ckan_id": "private-school-contact-information",
        "licence": OGL_ON,
        "used_for": "The private school directory, and First Nation schools that grant Ontario diploma credits (the Ministry marks them \"First Nation\"): school number, name, address, level, diploma credits and program type.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Monthly",
    },
    "reserves": {
        "brief_no": 23,
        "title": "Aboriginal Lands of Canada Legislative Boundaries (reserves)",
        "publisher": "Natural Resources Canada",
        "landing": "https://open.canada.ca/data/en/dataset/522b07b9-78e2-4819-b736-ad9208eb1067",
        "licence": OGL_CA,
        "used_for": "The outline of each First Nation community with a school on this site, shown on school pages and the map, and the point inside it used for distances when a school has no agreed map pin.",
        "status": "used",
        "licence_status": "open",
        "cadence": "As reserves change (checked each build)",
    },
    "reg_261_19": {
        "brief_no": 24,
        "title": "Ontario Regulation 261/19 (Reciprocal Education Approach), Table 1",
        "publisher": "Government of Ontario (e-Laws)",
        "landing": "https://www.ontario.ca/laws/regulation/190261",
        "licence": KINGS_PRINTER,
        "used_for": "The First Nation schools a student can attend under the Reciprocal Education Approach, with the community each is listed for. Transcribed by hand (e-Laws refuses automated reading); not an official version.",
        "status": "used",
        "licence_status": "legal-material",
        "cadence": "When the regulation is amended",
    },
    "ap_ledger": {
        "brief_no": 25,
        "title": "AP Course Ledger (authorized Advanced Placement courses)",
        "publisher": "College Board",
        "landing": "https://apcourseaudit.inflexion.org/ledger/",
        "licence": ("No licence stated: a public search of authorized courses. Only which Ontario schools offer which AP courses is copied, read in a browser", "https://apcourseaudit.inflexion.org/ledger/"),
        "used_for": "Added for parents: which schools (public, Catholic, French-language and private) have College Board-authorized Advanced Placement courses this school year, and which courses.",
        "status": "used",
        "licence_status": "facts-only",
        "cadence": "Through the school year as schools renew their courses; read here each November and again in February",
    },
    "ibso": {
        "brief_no": 26,
        "title": "IB Schools of Ontario member schools",
        "publisher": "IB Schools of Ontario",
        "landing": "https://www.ibschoolsofontario.ca/schools/",
        "licence": ("No licence stated: the association's public member list. Only which schools offer which IB programmes is copied", "https://www.ibschoolsofontario.ca/schools/"),
        "used_for": "Added for parents: which schools offer International Baccalaureate programmes (Primary Years, Middle Years, Diploma, Career-related). Membership-based, so an IB school that is not a member is missing.",
        "status": "used",
        "licence_status": "facts-only",
        "cadence": "Whenever the association updates its list; read on each rebuild",
    },
    # ---- after high school (pipeline/transitions.py): figures for the "After high school" guide only ----
    "transitions": {
        "brief_no": 35,
        "title": "Transitions to postsecondary education",
        "publisher": "Ontario Ministry of Colleges and Universities",
        "landing": DATA_ON + "transitions-to-postsecondary-education",
        "ckan_id": "transitions-to-postsecondary-education",
        "licence": OGL_ON,
        "used_for": "The \"After high school\" guide: of the students who started Grade 9 in an Ontario publicly funded school each year, the share who entered college, university, an apprenticeship or other postsecondary education within 7 years, for Ontario and its five regions. Never shown for a school or board.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly, each summer",
    },
    # ---- colleges and universities (pipeline/postsecondary.py): listed apart, never in a school figure ----
    "college_enrol": {
        "brief_no": 27,
        "title": "College enrolment",
        "publisher": "Ontario Ministry of Colleges and Universities",
        "landing": DATA_ON + "college-enrolment",
        "ckan_id": "college-enrolment",
        "licence": OGL_ON,
        "used_for": "Added for families: each public college's campuses as the Ministry names them, full-time fall headcount by campus, and domestic and international students each year since 2012-13.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly, each spring",
    },
    "univ_enrol": {
        "brief_no": 28,
        "title": "University enrolment",
        "publisher": "Ontario Ministry of Colleges and Universities",
        "landing": DATA_ON + "university-enrolment",
        "ckan_id": "university-enrolment",
        "licence": OGL_ON,
        "used_for": "Added for families: each public university's campuses (and affiliated colleges) as the Ministry names them, headcount by campus, and domestic and international students each year since 2012-13.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly, each spring",
    },
    "college_kpi": {
        "brief_no": 29,
        "title": "College graduate outcomes survey (Key Performance Indicators)",
        "publisher": "Ontario Ministry of Colleges and Universities",
        "landing": DATA_ON + "college-graduate-outcomes-survey",
        "ckan_id": "college-graduate-outcomes-survey",
        "licence": OGL_ON,
        "used_for": "Added for families: each college's graduate employment rate six months after graduation, graduate satisfaction and employer satisfaction, next to all Ontario colleges, 2015-16 to 2022-23.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly in the past; the 2022-23 reporting year is the latest published",
    },
    "college_grad_rate": {
        "brief_no": 30,
        "title": "College graduation rate",
        "publisher": "Ontario Ministry of Colleges and Universities",
        "landing": DATA_ON + "college-graduate-rate",
        "ckan_id": "college-graduate-rate",
        "licence": OGL_ON,
        "used_for": "Added for families: each college's graduation rate (students who finished their program), next to all Ontario colleges, 2015-16 to 2022-23.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly in the past; the 2022-23 reporting year is the latest published",
    },
    "ougs": {
        "brief_no": 31,
        "title": "Ontario university graduate survey",
        "publisher": "Ontario Ministry of Colleges and Universities",
        "landing": DATA_ON + "ontario-university-graduate-survey",
        "ckan_id": "ontario-university-graduate-survey",
        "licence": OGL_ON,
        "used_for": "Added for families: the share of each university's graduates employed six months and two years after graduating, next to all Ontario universities, graduating years 2010 to 2020; and, for all of Ontario, the shares in school and in work related to their program two years after graduating.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly in the past; the 2022-23 survey (2020 graduates) is the latest published",
    },
    "osap_default": {
        "brief_no": 32,
        "title": "OSAP default rates and Repayment Assistance Plan usage rates",
        "publisher": "Ontario Ministry of Colleges and Universities (OSAP)",
        "landing": "https://osap.gov.on.ca/OSAPPortal/en/PlanYourEducation/ChooseaCareerSchoolProgram/POCONT1_096897",
        "licence": CROWN_ON_NC,
        "used_for": "Added for families: the share of each college's and university's former OSAP borrowers in default on their student loans, and the share who used the Repayment Assistance Plan, next to the rates for all Ontario colleges or universities (2021 to 2023), and the 2023 rates by program (colleges) or program area (universities).",
        "status": "used",
        "licence_status": "crown-ontario-nc",
        "cadence": "Yearly",
    },
    "bps_energy": {
        "brief_no": 33,
        "title": "Energy use and greenhouse gas emissions for the Broader Public Sector",
        "publisher": "Ontario Ministry of Energy and Mines",
        "landing": DATA_ON + "energy-use-and-greenhouse-gas-emissions-for-the-broader-public-sector",
        "ckan_id": "energy-use-and-greenhouse-gas-emissions-for-the-broader-public-sector",
        "licence": OGL_ON,
        "used_for": "Street addresses of college and university campuses that the institution's own pages did not give: each campus names the building row it uses, and the build checks the row is still there.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly",
    },
    "ps_pages": {
        "brief_no": 34,
        "title": "Colleges' and universities' own web pages",
        "publisher": "Each college and university",
        "landing": "https://github.com/hackmods/ontario-school-finder/blob/main/site/post-secondary/institutions.json",
        "licence": ("No licence stated: facts read from each institution's own pages (campus addresses, language of instruction, a campus that closed), with the page and the date read", "https://github.com/hackmods/ontario-school-finder/blob/main/site/post-secondary/institutions.json"),
        "used_for": "Campus street addresses, the language of instruction where the institution states it, and campuses that closed or paused. A second reader re-read each page; nothing else is copied.",
        "status": "used",
        "licence_status": "facts-only",
        "cadence": "Checked by hand each year",
    },
    "statcan_psis_enrol": {
        "brief_no": 36,
        "title": "Postsecondary enrolments by institution (PSIS)",
        "publisher": "Statistics Canada",
        "landing": "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710027701",
        "licence": STATCAN,
        "used_for": "Added for families: full-time and part-time program enrolments at each public college and university, next to all Ontario colleges or universities (the Ministry's files count headcount without that split).",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly, each November",
    },
    "statcan_psis_grads": {
        "brief_no": 37,
        "title": "Postsecondary graduates by institution (PSIS)",
        "publisher": "Statistics Canada",
        "landing": "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710023301",
        "licence": STATCAN,
        "used_for": "Added for families: credentials each college and university awarded in a year, by level (certificate, diploma, bachelor's, master's, doctoral) and by STEM and BHASE grouping, next to all Ontario colleges or universities.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly, each November",
    },
    "statcan_ucass": {
        "brief_no": 38,
        "title": "Full-time teaching staff at Canadian universities (FT-UCASS)",
        "publisher": "Statistics Canada",
        "landing": "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710010801",
        "licence": STATCAN,
        "used_for": "Added for families: each university's full-time teaching staff by rank and their median salary, and full-time program enrolments per full-time teaching staff member (with the enrolment table), next to all Ontario universities.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly, each November",
    },
    "sma_university": {
        "brief_no": 39,
        "title": "College and University Strategic Mandate Agreements: historical data, targets and results",
        "publisher": "Ontario Ministry of Colleges and Universities",
        "landing": DATA_ON + "college-and-university-strategic-mandate-agreements-historical-data-targets-and-results",
        "ckan_id": "college-and-university-strategic-mandate-agreements-historical-data-targets-and-results",
        "licence": ("Ontario.ca terms of use (not an open licence)", "https://www.ontario.ca/page/terms-use"),
        "used_for": "Skipped: the only per-university graduation rates (2016-17 to 2018-19, posted May 2021 and not updated) are published under Ontario.ca's terms of use, not the Open Government Licence, and its earnings and experiential-learning metrics have no values. University pages link to it instead of copying it.",
        "status": "skipped",
        "licence_status": "crown-ontario-nc",  # the catalogue record's licence is "ontario.ca-tou" (CKAN package_show, 2026-12-10)
        "cadence": "Not updated since May 2021",
    },
    "college_programs": {
        "brief_no": 40,
        "title": "Ontario public college programs: postsecondary field of study table",
        "publisher": "Ontario Ministry of Colleges and Universities",
        "landing": DATA_ON + "ontario-public-college-programs-postsecondary-field-of-study-table",
        "ckan_id": "ontario-public-college-programs-postsecondary-field-of-study-table",
        "licence": OGL_ON,
        "used_for": "Added for families: the programs each public college is approved to offer, with the Ministry's program code, credential and field of study (CIP), in English and French. It says what a college is approved to offer, not what it is offering this year or how many students are in it.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Updated by the Ministry from time to time; the sheet is named for the month of the list",
    },
    "univ_non_degree": {
        "brief_no": 46,
        "title": "Ontario publicly assisted university non-degree program classifications",
        "publisher": "Ontario Ministry of Colleges and Universities",
        "landing": DATA_ON + "ontario-publicly-assisted-university-non-degree-program-classifications",
        "ckan_id": "ontario-publicly-assisted-university-non-degree-program-classifications",
        "licence": OGL_ON,
        "used_for": "University-identified non-degree programs and their CIP Canada 2021 classifications.",
        "status": "used",
        "licence_status": "open",
        "cadence": "As required",
    },
    "statcan_cip": {
        "brief_no": 41,
        "title": "Classification of Instructional Programs (CIP) Canada 2021, Version 1.0: classification structure",
        "publisher": "Statistics Canada",
        "landing": "https://www.statcan.gc.ca/en/subjects/standard/cip/2021/index",
        "licence": STATCAN,
        "used_for": "Added for families: the official English and French titles of the two-digit CIP series (fields of study), which name the groups in a college's list of approved programs. Only the titles are used.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Statistics Canada revises the classification every few years; this is the 2021 version",
    },
    "statcan_earnings": {
        "brief_no": 42,
        "title": "Median employment income of postsecondary graduates, by educational qualification and field of study (Education and Labour Market Longitudinal Platform)",
        "publisher": "Statistics Canada",
        "landing": "https://www150.statcan.gc.ca/n1/pub/37-20-0001/372000012026001-eng.htm",
        "licence": STATCAN,
        "used_for": "Added for families: what graduates earned two and ten years after graduating, for Ontario as a whole, by credential and by field of study (CIP series). It describes all Ontario graduates in a field, never one institution's.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly, each June",
    },
    "statcan_tuition": {
        "brief_no": 43,
        "title": "Tuition and Living Accommodation Costs: average tuition fees for degree programs, Ontario",
        "publisher": "Statistics Canada",
        "landing": "https://www150.statcan.gc.ca/n1/en/catalogue/37-10-0003-01",
        "licence": STATCAN,
        "used_for": "Added for families: the average tuition fee for Ontario degree programs (Canadian and international students, undergraduate and graduate), as Statistics Canada publishes it. Degree programs only (most college programs are diplomas and certificates), before financial aid, and an Ontario average, never an institution's fee.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly, each September",
    },
    "statcan_rais": {
        "brief_no": 44,
        "title": "Registered Apprenticeship Information System (RAIS): apprenticeship registrations and certifications by major trade group, Ontario",
        "publisher": "Statistics Canada",
        "landing": "https://www150.statcan.gc.ca/n1/en/catalogue/37-10-0219-01",
        "licence": STATCAN,
        "used_for": "Added for families: how many apprenticeship registrations and certifications Ontario recorded in the latest year, in total and by major trade group, on the After high school guide. Counts of records, not people; the trade groups are Statistics Canada's own grouping of occupations, not the list of trades Skilled Trades Ontario names.",
        "status": "used",
        "licence_status": "open",
        "cadence": "Yearly, each December",
    },
    "nar": {
        "brief_no": 45,
        "title": "National Address Register: Ontario civic addresses",
        "publisher": "Statistics Canada",
        "landing": "https://www150.statcan.gc.ca/n1/en/catalogue/46260002",
        "licence": STATCAN,
        "used_for": "Added for families: address search. Every Ontario civic address with a point for its building, so a typed street address or postal code is placed in the browser without sending it anywhere. Natural Resources Canada's Geolocation Service is asked only for what the register can't place (street corners, very new streets).",
        "status": "used",
        "licence_status": "open",
        "cadence": "Twice a year (June and December)",
    },
    "attendance": {
        "brief_no": 11,
        "title": "Board-published attendance boundaries",
        "publisher": "Individual school boards",
        "landing": "",
        "licence": ("No licence stated: public map layers on each board's own map service. Shown while the site asks each board for permission; removed on request", ""),
        "used_for": "Official attendance areas for seven boards that publish them as public map layers (Waterloo Region DSB, Hamilton-Wentworth DSB, Simcoe County DSB, Grand Erie DSB, Dufferin-Peel CDSB, Kawartha Pine Ridge DSB, Halton CDSB), labelled with the board and the layer's last-edit date. Not used: layers whose terms forbid reuse (Halton DSB's is staff-only; Lennox and Addington and Grey County forbid redistribution) and consultants' copies.",
        "status": "used",
        "licence_status": "pending-permission",
        "cadence": "Each board's own schedule, usually before each school year",
    },
}

SIF_URL = "https://data.ontario.ca/dataset/d85f68c5-fcb0-4b4d-aec5-3047db47dcd5/resource/{}/download/{}"
ENR_URL = "https://data.ontario.ca/dataset/d89271cf-c5b7-4537-9d8b-5905766d93c6/resource/{}/download/{}"

# Columns that changed name in 2021-22 when Grade 9 math was de-streamed.
G9_STREAMED = "streamed"
G9_DESTREAMED = "destreamed"

# year = school year of the file; eqao_year = school year of the EQAO results inside it
# (None when the file only repeats an earlier year's results — EQAO did not run during
# the pandemic in 2019-20 and 2020-21).
SIF_RESOURCES = [
    dict(id="sif-2024-25", year="2024-25", eqao_year="2024-25", g9=G9_DESTREAMED, release="preliminary", note="Ministry label: \"Preliminary 2024-2025\" (OnSIS preliminary as of July 17, 2026)",
         url=SIF_URL.format("f75540ed-59eb-49ab-ac43-976d563b3a65", "new_sif_data_2024_25_final_en_oct_2026.xlsx")),
    dict(id="sif-2023-24", year="2023-24", eqao_year="2023-24", g9=G9_DESTREAMED, context_numeric="fraction", release="preliminary", note="Ministry label: \"Preliminary 2023-2024\"; percentages stored as 0-1 numbers",
         url=SIF_URL.format("f381e1de-3aa8-4ae9-826a-20009a6f4a01", "new_sif_data_table_2023_24prelim_en_january2026.xlsx")),
    dict(id="sif-2022-23", year="2022-23", context_numeric="whole", eqao_year="2022-23", g9=G9_DESTREAMED, note="",
         url=SIF_URL.format("f95fc955-b1f0-4a2e-9b7f-cfa6eda37e0b", "sif_data_table_2022_2023_en.xlsx")),
    dict(id="sif-2021-22", year="2021-22", context_numeric="whole", eqao_year="2021-22", g9=G9_DESTREAMED, note="",
         url=SIF_URL.format("e0e90bd5-d662-401a-a6d2-60d69ac89d14", "sif_data_table_2021_2022_en.xlsx")),
    dict(id="sif-2020-21", year="2020-21", context_numeric="whole", eqao_year=None, g9=G9_STREAMED, note="Sheet repeats 2018-19 EQAO results (no EQAO assessments during the pandemic)",
         url=SIF_URL.format("600ab128-f50f-43a4-b4d4-97c39bb270b6", "sif_data_table_2020_2021_en.xlsx"), sheet_must_contain="EQAO1819"),
    dict(id="sif-2019-20", year="2019-20", context_numeric="whole", eqao_year=None, g9=G9_STREAMED, note="Sheet repeats 2018-19 EQAO results (no EQAO assessments during the pandemic)",
         url=SIF_URL.format("602a5186-67f5-4faf-94f3-7c61ffc4719a", "sif_data_table_2019_2020_en.xlsx"), sheet_must_contain="EQAO1819"),
    dict(id="sif-2018-19", year="2018-19", context_numeric="whole", eqao_year="2018-19", g9=G9_STREAMED, note="",
         url=SIF_URL.format("bbbac037-b1c9-4b32-8f67-4fed1dfcac06", "sif_data_table_2018_2019_en.xlsx"), sheet_must_contain="EQAO1819"),
    dict(id="sif-2017-18", year="2017-18", context_numeric="whole", eqao_year="2017-18", g9=G9_STREAMED, note="",
         url=SIF_URL.format("3d8e7824-d033-4ca5-a5de-aa0dbec99002", "sif_data_table_2017_2018_en.xlsx"), sheet_must_contain="EQAO1718"),
    # Older file, no longer listed on the dataset page but still published on files.ontario.ca.
    # Its student-context columns differ (and use decimals), so only school details + EQAO are read.
    dict(id="sif-2015-16", year="2015-16", eqao_year="2016-17", g9=G9_STREAMED, eqao_only=True, sheet_must_contain="EQAO1617",
         note="Archived 2015-16 file; carries 2016-17 EQAO results (sheet SIF_1516Data_EQAO1617_EN)",
         url="https://files.ontario.ca/opendata/sif_data_table_2015_2016_en.xlsx"),
]

CONTACT_RESOURCE = dict(
    id="contact-2026-11", year="November 2026",
    url="https://data.ontario.ca/dataset/fb3a7c18-90af-453e-bc0a-a76ecc471862/resource/f3a8c2a3-09d9-4715-9044-d8a0189f572c/download/public_school_contact_list_november2026_en.txt",
    note="Publicly funded schools, November 2026",
)

SBPR_URL = "https://data.ontario.ca/en/dataset/71244894-f3e1-4be0-a69a-9bdc4eb45ac1/resource/{}/download/{}"
SBPR_RESOURCES = [
    dict(id="sbpr-2026-11", year="2025-26", eqao_year="2025-26", credits_year="2024-25", grad_year="2024-25",
         url=SBPR_URL.format("53f3c491-98dc-44b6-9ed2-6a9e0d5f310a", "updated_sbpr_data_table_en_nov2026.xlsx"),
         note="November 2026 release: EQAO 2025-26, credit accumulation 2024-25, graduation rates 2024-25"),
    dict(id="sbpr-2026-05", year="2024-25", eqao_year="2024-25", credits_year="2024-25", grad_year="2023-24",
         url=SBPR_URL.format("9d81dc27-32ef-4864-94b5-f09950d00c72", "updated_sbpr_data_table_en_may2026.xlsx"),
         note="May 2026 release: EQAO 2024-25, credit accumulation 2024-25, graduation rates 2023-24"),
]

ENROL_RESOURCES = [
    dict(id="enrol-2024-25", year="2024-25", url=ENR_URL.format("5205b284-8f9d-4d97-8e3f-fb5391d0911d", "enrolment_by_school_2425_en.txt")),
    dict(id="enrol-2023-24", year="2023-24", url=ENR_URL.format("d490d94c-a2f2-49a9-8cae-19f4c4342611", "enrolment_supp_en_2023-2024.txt")),
    dict(id="enrol-2022-23", year="2022-23", url=ENR_URL.format("63d5fd29-ece6-4ea3-b4b5-13951c0c209f", "enrolment_supp_en_2022-2023.txt")),
    dict(id="enrol-2021-22", year="2021-22", url=ENR_URL.format("6beacf63-55c0-4f1c-9759-f611f642e6f3", "enrolment_by_school_2122_en_supp.txt")),
    dict(id="enrol-2020-21", year="2020-21", url=ENR_URL.format("c328c012-9b25-4668-b6ad-f8327fbe6806", "en_public_schools_enrolment_2020-21.txt")),
    dict(id="enrol-2019-20", year="2019-20", url=ENR_URL.format("8cf44c8a-5feb-4af1-82c9-fc2524b84fff", "enrolment_supp_en_2019-2020.txt")),
    dict(id="enrol-2018-19", year="2018-19", url=ENR_URL.format("fec01aff-e961-4258-a38a-a84b5d9e7505", "enrol_by_sch_1819_en.txt")),
    dict(id="enrol-2017-18", year="2017-18", url="https://files.ontario.ca/opendata/enrol_by_schl_1718_en.txt"),
    dict(id="enrol-2016-17", year="2016-17", url="https://files.ontario.ca/opendata/enrl_byschen_0.txt"),
    dict(id="enrol-2015-16", year="2015-16", url="https://files.ontario.ca/opendata/enrl_byschen.txt"),
    dict(id="enrol-2014-15", year="2014-15", url="https://files.ontario.ca/opendata/enrl_by_schen.txt"),
    dict(id="enrol-2013-14", year="2013-14", url="https://files.ontario.ca/opendata/enrolment_by_school_2013-14_en.txt"),
    dict(id="enrol-2012-13", year="2012-13", url="https://files.ontario.ca/opendata/enrolment_by_school_2012-2013_en.txt"),
    dict(id="enrol-2011-12", year="2011-12", url="https://files.ontario.ca/opendata/enrolment_by_school_2011-2012_en_2.txt"),
]

CHILDCARE_RESOURCE = dict(
    id="childcare-2026-10", year="October 31, 2026",
    url="https://data.ontario.ca/dataset/7efd8b4b-cc63-4337-a551-c940a346605b/resource/876d6b6a-784f-4d79-85f1-f0433e7e5e58/download/child_care_facilities_open_data_oct_2026.xlsx",
    note="Snapshot of licensed child care centres and home child care agencies as of October 31, 2026",
)

# Statistics Canada's www12 download site sits behind a browser check that automated
# clients cannot pass. We try the official file first and, when it is blocked, read the
# same 2021 cartographic boundary file from Esri Canada's open republication of it
# (published under the Statistics Canada Open Licence). We never bypass the check.
# National Address Register release (scripts/address-index.mjs builds the search index from it). A new release:
# change release, year and url, then run python -m pipeline.addresses and node scripts/address-index.mjs.
NAR_RESOURCE = dict(
    id="nar-2026-06", year="June 2026", release="202606",
    url="https://www150.statcan.gc.ca/n1/pub/46-26-0002/2022001/202606.zip",
    note="Ontario addresses (province code 35) and the point of each building, from the June 2026 release",
)

FSA_RESOURCE = dict(
    id="fsa-boundary-2021", year="2021 Census",
    url="https://www12.statcan.gc.ca/census-recensement/2021/geo/sip-pis/boundary-limites/files-fichiers/lfsa000b21a_e.zip",
    mirror="https://services.arcgis.com/wjcPoefzjpzCgffS/arcgis/rest/services/Forward_Sortation_Area_(FSA)_Boundaries_2021/FeatureServer/0",
    mirror_landing="https://www.arcgis.com/home/item.html?id=aa8cbc1d6c0e47c7b08613d72c0c95b3",
    note="Statistics Canada 2021 cartographic FSA boundaries (lfsa000b21a_e)",
)

CENSUS_RESOURCE = dict(
    id="census-2021-fsa", year="2021 Census",
    url="https://api.statcan.gc.ca/census-recensement/profile/sdmx/rest/dataflow/STC_CP/DF_FSA/1.0",
    api="https://api.statcan.gc.ca/census-recensement/profile/sdmx/rest/data/STC_CP,DF_FSA,1.0/",
    note="Census Profile 2021 by forward sortation area, via Statistics Canada's Census Profile SDMX API",
)

# Census Profile characteristic ids (CL_CHARACTERISTIC, DF_FSA) and the statistic we read.
# statistic 1 = counts, 4 = rates/percentages.
CENSUS_FIELDS = [
    # key, characteristic id, statistic, label, unit
    ("population", "1", "1", "Population, 2021", "count"),
    ("land_area_km2", "7", "1", "Land area (square kilometres)", "number"),
    ("density_per_km2", "6", "1", "Population density per square kilometre", "number"),
    ("children_0_14", "9", "1", "Children aged 0 to 14", "count"),
    ("children_0_14_pct", "9", "4", "Share of the population aged 0 to 14", "pct"),
    ("age_0_4", "10", "1", "Children aged 0 to 4", "count"),
    ("age_5_9", "11", "1", "Children aged 5 to 9", "count"),
    ("age_10_14", "12", "1", "Children aged 10 to 14", "count"),
    ("households", "100", "1", "Private households", "count"),
    ("couple_hh_children_pct", "103", "4", "Households that are couples with children", "pct"),
    ("one_parent_hh_pct", "105", "4", "Households that are one-parent families", "pct"),
    ("median_household_income", "229", "1", "Median total income of households in 2020", "dollars"),
    ("low_income_0_17_pct", "332", "4", "Children 0–17 in low income (LIM-AT, 2020)", "pct"),
    ("lang_english_only_pct", "370", "4", "Know English only (official languages)", "pct"),
    ("lang_french_only_pct", "371", "4", "Know French only", "pct"),
    ("lang_both_pct", "372", "4", "Know both English and French", "pct"),
    ("lang_neither_pct", "373", "4", "Know neither English nor French", "pct"),
    ("home_english_pct", "724", "4", "Speak English most often at home", "pct"),
    ("home_french_pct", "725", "4", "Speak French most often at home", "pct"),
    ("home_other_pct", "726", "4", "Speak a non-official language most often at home", "pct"),
    # Highest certificate, diploma or degree, adults aged 25 to 64 (25% sample). The six rows that are not
    # "any postsecondary" add up to 100%.
    ("edu_none_pct", "2015", "4", "Adults 25–64: no certificate, diploma or degree", "pct"),
    ("edu_high_school_pct", "2016", "4", "Adults 25–64: high school diploma is the highest", "pct"),
    ("edu_postsecondary_pct", "2017", "4", "Adults 25–64: any postsecondary certificate, diploma or degree", "pct"),
    ("edu_trades_pct", "2019", "4", "Adults 25–64: apprenticeship or trades certificate", "pct"),
    ("edu_college_pct", "2022", "4", "Adults 25–64: college or other non-university diploma", "pct"),
    ("edu_univ_below_ba_pct", "2023", "4", "Adults 25–64: university certificate below a bachelor’s degree", "pct"),
    ("edu_bachelor_plus_pct", "2024", "4", "Adults 25–64: bachelor’s degree or higher", "pct"),
]

# Statistics Canada's own English name for every characteristic id above (codelist CL_CHARACTERISTIC). The loader
# stops if an id now means something else, instead of showing a different figure under our label.
CENSUS_CODELIST = "https://api.statcan.gc.ca/census-recensement/profile/sdmx/rest/codelist/STC_CP/CL_CHARACTERISTIC"
CENSUS_NAMES = {
    "1": "Population, 2021", "6": "Population density per square kilometre", "7": "Land area in square kilometres",
    "9": "0 to 14 years", "10": "0 to 4 years", "11": "5 to 9 years", "12": "10 to 14 years",
    "100": "Total - Household type - 100% data", "103": "With children", "105": "One-parent-family households",
    "229": "Median total income of household in 2020 ($)", "332": "0 to 17 years (%)",
    "370": "English only", "371": "French only", "372": "English and French", "373": "Neither English nor French",
    "724": "English", "725": "French", "726": "Non-official languages",
    "2015": "No certificate, diploma or degree",
    "2016": "High (secondary) school diploma or equivalency certificate",
    "2017": "Postsecondary certificate, diploma or degree",
    "2019": "Apprenticeship or trades certificate or diploma",
    "2022": "College, CEGEP or other non-university certificate or diploma",
    "2023": "University certificate or diploma below bachelor level",
    "2024": "Bachelor's degree or higher",
}

# Links that explain codes and terms (cited on /methodology/).
REFERENCES = [
    ("EQAO: explanation of terms used in results (N/R, N/D, W)", "https://www.eqao.com/explanation-of-terms/"),
    ("Ontario: Find an elementary or secondary school (School Information Finder)", "https://www.ontario.ca/page/find-your-school"),
    ("OpenStreetMap copyright and licence", "https://www.openstreetmap.org/copyright"),
    ("OpenFreeMap (map tiles)", "https://openfreemap.org/"),
    ("Natural Resources Canada Geolocation Service (address search)", "https://natural-resources.canada.ca/maps-tools-publications/satellite-elevation-air-photos/geolocation-service"),
]


def all_resources() -> list[dict]:
    """Every downloadable resource with its dataset key attached."""
    out = []
    for r in SIF_RESOURCES:
        out.append({**r, "dataset": "sif"})
    out.append({**CONTACT_RESOURCE, "dataset": "contact"})
    for r in SBPR_RESOURCES:
        out.append({**r, "dataset": "sbpr"})
    for r in ENROL_RESOURCES:
        out.append({**r, "dataset": "enrol"})
    out.append({**CHILDCARE_RESOURCE, "dataset": "childcare"})
    for r in ENROL_GRADE_RESOURCES:
        out.append({**r, "dataset": "enrol_grade"})
    for r in CLASS_SIZE_RESOURCES:
        out.append({**r, "dataset": "class_size"})
    for r in EQAO_OPEN_RESOURCES:
        out.append({**r, "dataset": "eqao_repo"})
    for r in EQAO_SQ_RESOURCES + EQAO_SQ_HISTORY:
        out.append({**r, "dataset": "eqao_sq"})
    out.append({**FSL_RESOURCE, "dataset": "fsl"})
    out.append({**SHSM_RESOURCE, "dataset": "shsm"})
    out.append({**SUSPENSION_RESOURCE, "dataset": "suspensions"})
    out.append({**EXPULSION_RESOURCE, "dataset": "suspensions"})
    out.append({**FINANCE_RESOURCE, "dataset": "board_finance"})
    out.append({**FSL_ENROL_RESOURCE, "dataset": "fsl_enrol"})
    out.append({**FSL_SHARE_RESOURCE, "dataset": "fsl_enrol"})
    out.append({**EARLYON_RESOURCE, "dataset": "earlyon"})
    out.append({**NUTRITION_RESOURCE, "dataset": "nutrition"})
    out.append({**AP_RESOURCE, "dataset": "ap_ledger"})
    out.append({**IBSO_RESOURCE, "dataset": "ibso"})
    for r in BOUNDARY_LAYERS:
        out.append({**r, "dataset": "attendance"})
    out.append({**FSA_RESOURCE, "dataset": "fsa_boundary"})
    out.append({**NAR_RESOURCE, "dataset": "nar"})
    out.append({**CENSUS_RESOURCE, "dataset": "census"})
    out.append({**PRIVATE_RESOURCE, "dataset": "private_list"})
    out.append({**RESERVES_RESOURCE, "dataset": "reserves"})
    out.append({**REGULATION_RESOURCE, "dataset": "reg_261_19"})
    for r in TRANSITIONS_RESOURCES:
        out.append({**r, "dataset": "transitions"})
    out.append({**COLLEGE_ENROL_RESOURCE, "dataset": "college_enrol"})
    out.append({**UNIV_ENROL_RESOURCE, "dataset": "univ_enrol"})
    for r in COLLEGE_KPI_RESOURCES:
        out.append({**r, "dataset": "college_kpi"})
    out.append({**COLLEGE_GRAD_RESOURCE, "dataset": "college_grad_rate"})
    out.append({**OUGS_RESOURCE, "dataset": "ougs"})
    for r in OSAP_RESOURCES + OSAP_PROGRAM_RESOURCES:
        out.append({**r, "dataset": "osap_default"})
    for r in STATCAN_PS_RESOURCES:
        out.append({**r, "dataset": {"enrol": "statcan_psis_enrol", "grads": "statcan_psis_grads", "ucass": "statcan_ucass"}[r["key"]]})
    for r in STATCAN_EARNINGS_RESOURCES:
        out.append({**r, "dataset": "statcan_earnings"})
    for r in STATCAN_TUITION_RESOURCES:
        out.append({**r, "dataset": "statcan_tuition"})
    for r in STATCAN_RAIS_RESOURCES:
        out.append({**r, "dataset": "statcan_rais"})
    out.append({**COLLEGE_PROGRAMS_RESOURCE, "dataset": "college_programs"})
    out.append({**UNIV_NON_DEGREE_RESOURCE, "dataset": "univ_non_degree"})
    out.append({**CIP_TITLES_RESOURCE, "dataset": "statcan_cip"})
    out.append({**BPS_ENERGY_RESOURCE, "dataset": "bps_energy"})
    out.append({**PS_PAGES_RESOURCE, "dataset": "ps_pages"})
    return out


EGR_URL = "https://data.ontario.ca/dataset/502b8125-e48b-443a-b463-a5b76eda8c25/resource/{}/download/{}"
ENROL_GRADE_RESOURCES = [
    dict(id="egrade-2025-26", year="2025-26", release="preliminary", url=EGR_URL.format("958776b5-b174-4e38-87cf-f459ca75543e", "enrolment_by_grade_2025-2026_en.txt")),
    dict(id="egrade-2024-25", year="2024-25", url=EGR_URL.format("9b8f3fb2-5008-4f04-9857-5e0e35feff60", "enrolment_by_grade_2024-2025_en.txt")),
    dict(id="egrade-2023-24", year="2023-24", url=EGR_URL.format("aa4bae0d-95b0-4d13-b7ee-20bdca16f432", "enrol_by_grade_en.txt")),
    dict(id="egrade-2022-23", year="2022-23", url=EGR_URL.format("5771f96b-0c04-4f87-8c18-a2258a163cdf", "enrol_grade_en.txt")),
    dict(id="egrade-2021-22", year="2021-22", url=EGR_URL.format("948c3dc9-f3a0-4cfa-a70a-e2fb779b09dc", "enrol_grade_2122_en.txt")),
    dict(id="egrade-2020-21", year="2020-21", url=EGR_URL.format("7b5d32cf-4f67-43c7-9aef-c435c5158d29", "en_school_enrolment_by_grade_2020-2021.txt")),
    dict(id="egrade-2019-20", year="2019-20", url=EGR_URL.format("0e44519d-0d49-426b-87cb-a209afeb21d0", "enrol_grade_en_1920.txt")),
    dict(id="egrade-2018-19", year="2018-19", fmt="xlsx", url=EGR_URL.format("daf0e0e2-2fb0-41a3-b8db-d80a9f77d4b5", "pubschenrolgr1819en_supp.xlsx")),
    dict(id="egrade-2017-18", year="2017-18", fmt="xlsx", url=EGR_URL.format("3db3bb6a-7dff-4015-9534-e78a19425feb", "pubschenrolgr1718en_supp.xlsx")),
]

CS_URL = "https://data.ontario.ca/dataset/c43b5632-599b-43d1-86b5-2439f3d68c93/resource/{}/download/{}"
CLASS_SIZE_RESOURCES = [
    dict(id="classsize-2007-23", year="2007-08 to 2022-23", url=CS_URL.format("95db507f-ccae-4711-836f-f5571fcea753", "2007-08_to_2022-23_class_size_data_june_15.xlsx"),
         note="One sheet per school year; before 2014-15 only primary (JK to Grade 3) classes are listed"),
    dict(id="classsize-2023-24", year="2023-24", url=CS_URL.format("41110399-2d30-43f3-8967-e8e55185aa6a", "elementary_class_size_open_data_suppressed_2023-24_fr.xlsx")),
    dict(id="classsize-2024-25", year="2024-25", url=CS_URL.format("abc5d307-ecfb-482f-b74f-f1703d2af039", "2024-25_elementary_class_size_open_data_v.1_engfr.xlsx")),
    dict(id="classsize-2025-26", year="2025-26", url=CS_URL.format("6f67ef06-a420-47cb-bf6b-2621adc2ffb0", "2025-26_elementary_class_sizes_open_data1.xlsx")),
]

FSL_RESOURCE = dict(
    id="fsl-2024-25", year="2024-25", release="preliminary",
    url="https://data.ontario.ca/dataset/0743f4d3-64bb-4b76-b9fc-51743c7a7f46/resource/3b211d55-85b6-4f35-ac54-58e2d2452372/download/schools_offering_fsl_2425_en.txt",
    note="Preliminary 2024-25 list (the catalogue labels the files 2023-2024); English-language school boards only",
)
SHSM_RESOURCE = dict(
    id="shsm-2025-26", year="2025-26",
    url="https://data.ontario.ca/dataset/8ee79eb8-9e2c-4fb0-a2a5-51f54f2f383f/resource/e2336170-94cb-475f-8ada-0a0250dc258a/download/shsm_2025-26_program_list_en.csv",
)

# EQAO's own open data (one ZIP per assessment and school year). Only years the Ministry's SIF
# file does not cover yet are used; where both exist the SIF value is kept (they agree: 2024-25
# matched for every school). ``member`` is the CSV inside the ZIP.
EQAO_OD_URL = "https://www.eqao.com/wp-content/uploads/2026/10/{}-2025-2026-Achievement-Results.zip"
EQAO_OPEN_RESOURCES = [
    dict(id="eqao-g3-2025-26", year="2025-26", label="Grade 3, 2025-26", kind="g36", grade="3", url=EQAO_OD_URL.format("Grade-3"), member="G3_2026_1.csv"),
    dict(id="eqao-g6-2025-26", year="2025-26", label="Grade 6, 2025-26", kind="g36", grade="6", url=EQAO_OD_URL.format("Grade-6"), member="G6_2026_1.csv"),
    dict(id="eqao-g9-2025-26", year="2025-26", label="Grade 9, 2025-26", kind="g9", grade="9", url=EQAO_OD_URL.format("Grade-9"), member="G9_2026.csv"),
    dict(id="eqao-osslt-2025-26", year="2025-26", label="OSSLT, 2025-26", kind="osslt", grade="10", url=EQAO_OD_URL.format("OSSLT"), member="G10_2026_FTE.csv",
         note="First-time eligible students; % successful among those who wrote"),
]

# EQAO student questionnaire results: one ZIP per assessment and year, several CSVs inside that each
# carry part of the questionnaire, plus EQAO's field-definitions workbook (the source of each question's
# exact wording, checked every run). Latest year only for now; earlier years exist back to 2021-22.
EQAO_SQ_RESOURCES = [
    dict(id="eqao-sq-g3-2025-26", year="2025-26", label="Grade 3 questionnaire, 2025-26", kind="g36", grade="3",
         url="https://www.eqao.com/wp-content/uploads/2026/10/Grade-3-2025-2026-Student-Questionnaire-Results.zip",
         definitions="https://www.eqao.com/wp-content/uploads/2026/10/G36_2026_Aggregate_Field_Definitions.xlsx"),
    dict(id="eqao-sq-g6-2025-26", year="2025-26", label="Grade 6 questionnaire, 2025-26", kind="g36", grade="6",
         url="https://www.eqao.com/wp-content/uploads/2026/10/Grade-6-2025-2026-Student-Questionnaire-Results.zip",
         definitions="https://www.eqao.com/wp-content/uploads/2026/10/G36_2026_Aggregate_Field_Definitions.xlsx"),
    dict(id="eqao-sq-g9-2025-26", year="2025-26", label="Grade 9 questionnaire, 2025-26", kind="g9", grade="9",
         url="https://www.eqao.com/wp-content/uploads/2026/10/Grade-9-2025-2026-Student-Questionnaire-Results.zip",
         definitions="https://www.eqao.com/wp-content/uploads/2026/10/G9_2026_Aggregate_Field_Definitions.xlsx"),
    dict(id="eqao-sq-osslt-2025-26", year="2025-26", label="OSSLT questionnaire, 2025-26", kind="osslt", grade="10",
         url="https://www.eqao.com/wp-content/uploads/2026/10/OSSLT-2025-2026-Student-Questionnaire-Results.zip",
         definitions="https://www.eqao.com/wp-content/uploads/2025/06/G10_2026_Aggregate_Field_Definitions.xlsx",
         note="First-time eligible students"),
]

# Earlier questionnaire years, shown beside the latest only for questions EQAO asked with the same wording and
# the same answers (checked every run against each year's field definitions). Definition workbooks are named by
# the spring of the school year (G36_2025 = 2024-25). 2021-22 is left out: EQAO says that year's CSVs don't match
# its own published results.
EQAO_SQ_HISTORY = []
for _y, _up, _defs_up in (("2024-25", "2025/11", "2025/11"), ("2023-24", "2025/06", "2025/06"), ("2022-23", "2025/06", "2025/06")):
    _a, _b = _y.split("-")
    _span, _spring = f"{_a}-20{_b}", f"20{_b}"
    for _kind, _grade, _zip, _defs in (("g36", "3", "Grade-3", "G36"), ("g36", "6", "Grade-6", "G36"), ("g9", "9", "Grade-9", "G9"),
                                       ("osslt", "10", "OSSLT", "G10")):
        _label = "OSSLT" if _kind == "osslt" else f"Grade {_grade}"
        EQAO_SQ_HISTORY.append(dict(
            id=f"eqao-sq-{'osslt' if _kind == 'osslt' else 'g' + _grade}-{_y}", year=_y, label=f"{_label} questionnaire, {_y}", kind=_kind, grade=_grade,
            url=f"https://www.eqao.com/wp-content/uploads/{_up}/{_zip}-{_span}-Student-Questionnaire-Results.zip",
            definitions=f"https://www.eqao.com/wp-content/uploads/{_defs_up}/{_defs}_{_spring}_Aggregate_Field_Definitions.xlsx",
            history=True, **({"note": "First-time eligible students"} if _kind == "osslt" else {})))

SUSPENSION_RESOURCE = dict(
    id="suspensions-2007-22", year="2007-08 to 2021-22", label="suspensions, 2007-08 to 2021-22",
    url="https://data.ontario.ca/dataset/1f711bda-8953-46df-a09f-a66035a01717/resource/c26c7fe8-f59e-44f7-ad6a-6f6400b6fe8e/download/enbrd_suspensions_0708-2122.xlsx",
)
EXPULSION_RESOURCE = dict(
    id="expulsions-2007-22", year="2007-08 to 2021-22", label="expulsions, 2007-08 to 2021-22",
    url="https://data.ontario.ca/dataset/2d2c39a7-9318-4db1-8555-a5d105e48619/resource/50549b35-0e39-4853-8842-d55b3cbbecba/download/enbrd_expulsions_0708_2022.xlsx",
)
FINANCE_RESOURCE = dict(
    id="efis-fs-2024-25", year="2024-25",
    url="https://data.ontario.ca/dataset/f9393864-17ae-43f4-a0e1-062fddc6c99c/resource/42f81bd6-20d3-4b20-a09c-c8ed8043c3e7/download/efis_2024-25_financial_statements_-_board_submitted.csv",
    note="Financial statements as submitted by boards; spending per student = expenses / day-school average daily enrolment",
)
FSL_ENROL_RESOURCE = dict(
    id="fsl-enrol-2025-26", year="2025-26", release="preliminary",
    url="https://data.ontario.ca/dataset/5d00661a-b662-4027-a61a-1a6969f16598/resource/0012e28c-50ea-4a07-b30c-6c21f5e50269/download/fsl_enrolment_by_board_2025-2026_en.txt",
)
# The share of a board's students in Immersion needs the board's total enrolment, which comes out months later, so the
# share is worked out from the latest year that has both. When ENROL_RESOURCES[0] catches up, point this at that year.
FSL_SHARE_RESOURCE = dict(
    id="fsl-enrol-2024-25", year="2024-25",
    url="https://data.ontario.ca/dataset/5d00661a-b662-4027-a61a-1a6969f16598/resource/4496a569-ae43-4c05-aebe-bb40c5ffc61e/download/fsl_enrolment_by_board_2024-2025_en.txt",
)
EARLYON_RESOURCE = dict(
    id="earlyon-2026-11", year="November 2026",
    url="https://data.ontario.ca/dataset/70611b4f-807a-4a28-b227-d0ff75986c26/resource/77660aeb-f583-4814-9a0c-72756b78f5c0/download/locationlist_-_en_-_prod_-_nov_5th_2026_-_open_data_extract.xlsx",
)
# Advanced Placement: the College Board's AP Course Ledger, Canada > Ontario, read in a browser (the Ledger is a
# search page with no public download) into a committed snapshot. Refresh each November for the new school year.
AP_RESOURCE = dict(
    id="ap-ledger-2026-27", year="2026-27", local="pipeline/programs/ap-ledger-2026-27.json",
    url="https://apcourseaudit.inflexion.org/ledger/",
    note="Only the authorized AP courses for the school year are used.",
)
# International Baccalaureate: the IB Schools of Ontario member table (one HTML table with DP/MYP/PYP/CP flags).
IBSO_RESOURCE = dict(
    id="ibso-schools", label="member list",
    url="https://www.ibschoolsofontario.ca/schools/",
    note="Membership-based: an IB World School that is not a member is not listed",
)

NUTRITION_RESOURCE = dict(
    id="nutrition-2017-12", year="December 2017",
    url="https://files.ontario.ca/opendata/dataset_snp_siteinfo_csv_20171206.csv",
)

# The Ministry's private school list (also read by pipeline/private.py for the private school directory).
PRIVATE_RESOURCE = dict(
    id="private-contact-2026-12", label="December 2026",
    url="https://data.ontario.ca/dataset/7a049187-cf29-4ffe-9028-235b95c61fa3/resource/6545c5ec-a5ce-411c-8ad5-d66363da8891/download/private_school_contact_information_eng28.xlsx",
    landing=DATA_ON + "private-school-contact-information",
    title="Private school contact information",
    publisher="Ontario Ministry of Education",
)
# Natural Resources Canada's reserve outlines (ArcGIS REST; one query: the layer returns at most 500 features).
RESERVES_RESOURCE = dict(
    id="nrcan-reserves-on", label="Ontario reserves",
    url="https://proxyinternet.nrcan-rncan.gc.ca/arcgis/rest/services/CLSS-SATC/CLSS_Administrative_Boundaries/MapServer/0",
    where="jurisdiction='ON'", max_records=500, min_records=150,
    note="Canada Lands Survey System administrative boundaries, Ontario reserves (adminAreaId, names, outlines)",
)
# Table 1 of O. Reg. 261/19, transcribed by hand to site/first-nation/reg-261-19.json (read date kept there).
REGULATION_RESOURCE = dict(
    id="reg-261-19-table-1", label="read December 3, 2026",
    url="https://www.ontario.ca/laws/regulation/190261", retrieved="2026-12-03",
    note="Hand transcription of Table 1 (e-Laws currency date November 27, 2026; last amendment O. Reg. 194/25). Not an official version.",
)

# ---- colleges and universities (pipeline/postsecondary.py) ----
_TRANSITIONS = "https://data.ontario.ca/dataset/66561997-d844-454d-bb0c-dbca0a8af7aa/resource/"
TRANSITIONS_RESOURCES = [
    dict(id="transitions-provincial-2026", year="Grade 9 cohorts 2010-11 to 2016-17", label="Ontario",
         url=_TRANSITIONS + "d3f40ea8-0823-4c58-8bed-46aa4585b832/download/open_data_-_prov_-_english_-_july_2026.txt",
         note="Rounded to the nearest 5; counts under 10 suppressed."),
    dict(id="transitions-regional-2026", year="Grade 9 cohorts 2010-11 to 2016-17", label="by region",
         url=_TRANSITIONS + "f650b325-3eab-4349-80cb-8983ecd42a02/download/open_data_-_reg_-_english_-_july_2026.txt",
         note="The Ministry of Education's five regions. Rounded to the nearest 5; counts under 10 suppressed."),
]
COLLEGE_ENROL_RESOURCE = dict(
    id="college-enrol-2024-25", year="2012-13 to 2024-25", published="2026-03", label="headcount, 2012-13 to 2024-25",
    url="https://data.ontario.ca/dataset/e9634682-b9dc-46a6-99b4-e17c86e00190/resource/07fdeefd-fe44-4df8-bd7d-5419a79f90ec/download/college_enrolment_headcount_2024-25.xlsx",
    note="Full-time fall headcount. Counts below 10 are suppressed ('*') and shown as not published.",
)
UNIV_ENROL_RESOURCE = dict(
    id="univ-enrol-2024-25", year="2012-13 to 2024-25", published="2026-03", label="headcount, 2012-13 to 2024-25",
    url="https://data.ontario.ca/dataset/45ccffe6-4ef7-4e21-8206-ef430faf6092/resource/59b71ef5-e837-4dc7-a7f4-e4921815871c/download/university_enrolment_headcount_2024-25.xlsx",
    note="Headcount, undergraduate and graduate. Small counts are suppressed ('*') and shown as not published.",
)
KPI_URL = "https://files.ontario.ca/mcu_2/mcu-caat-kpi-data-2022-23-{}-en-2024-02-22.csv"
COLLEGE_KPI_RESOURCES = [
    dict(id="college-kpi-employment", label="graduate employment rate, 2015-16 to 2022-23", year="2015-16 to 2022-23", published="2024-02", url=KPI_URL.format("grad-employment-rate-table-2"), measure="employment"),
    dict(id="college-kpi-grad-satisfaction", label="graduate satisfaction, 2015-16 to 2022-23", year="2015-16 to 2022-23", published="2024-02", url=KPI_URL.format("graduate-satisfaction-table-3"), measure="graduate_satisfaction"),
    dict(id="college-kpi-employer-satisfaction", label="employer satisfaction, 2015-16 to 2022-23", year="2015-16 to 2022-23", published="2024-02", url=KPI_URL.format("employer-satisfaction-table-4"), measure="employer_satisfaction"),
]
COLLEGE_GRAD_RESOURCE = dict(
    id="college-kpi-graduation", label="graduation rate, 2015-16 to 2022-23", year="2015-16 to 2022-23", published="2024-02", url=KPI_URL.format("graduation-rate-table-5"), measure="graduation",
)
OUGS_RESOURCE = dict(
    id="ougs-2022-23", year="2022-23 survey", published="2024-12", label="2022-23 survey, graduates of 2010 to 2020",
    url="https://data.ontario.ca/dataset/c8835c55-47ad-46b7-ab82-2e64e05679ed/resource/34514ae3-927c-4510-a727-f18c4177f3d8/download/ontario_university_graduate_survey_en.xlsx",
    note="Where 10 or fewer graduates answered, the Ministry shows 'x'; shown here as not published.",
)
OSAP_URL = "https://osap.gov.on.ca/native/{}"
# By institution, one workbook per sector and year (the latest year first: pipeline/postsecondary.py shows it, and the
# earlier years as a trend). Names change between years (UOIT, Ryerson); each spelling is in institutions.json
# (names.osap and osap_also). The 2021 page links the Open Government Licence – Ontario; 2022 and 2023 state none.
OSAP_RESOURCES = [
    dict(id="osap-default-2023-colleges", year="2023", saved="2025-04", type="college", label="2023, colleges", url=OSAP_URL.format("POCONT1_096684"), sheet="Colleges by Institution"),
    dict(id="osap-default-2023-universities", year="2023", saved="2025-04", type="university", label="2023, universities", url=OSAP_URL.format("POCONT1_096685"), sheet="Universities by Institution"),
    dict(id="osap-default-2022-colleges", year="2022", type="college", label="2022, colleges", url=OSAP_URL.format("POCONT1_086430"), sheet="Colleges by Institution"),
    dict(id="osap-default-2022-universities", year="2022", type="university", label="2022, universities", url=OSAP_URL.format("POCONT1_086428"), sheet="Universities by Institution"),
    dict(id="osap-default-2021-colleges", year="2021", type="college", label="2021, colleges", url=OSAP_URL.format("POCONT1_075904"), sheet="Colleges by Institution",
         note="The 2021 page links the Open Government Licence – Ontario.", licence=OGL_ON, licence_status="open"),
    dict(id="osap-default-2021-universities", year="2021", type="university", label="2021, universities", url=OSAP_URL.format("POCONT1_075902"), sheet="Universities by Institution",
         note="The 2021 page links the Open Government Licence – Ontario.", licence=OGL_ON, licence_status="open"),
]
# By program (colleges) or program area (universities) within each institution (latest year only)
OSAP_PROGRAM_RESOURCES = [
    dict(id="osap-default-2023-colleges-programs", year="2023", saved="2025-04", type="college", label="2023, colleges by program", url=OSAP_URL.format("POCONT1_096680"), sheet="Colleges by Program"),
    dict(id="osap-default-2023-universities-programs", year="2023", saved="2025-04", type="university", label="2023, universities by program", url=OSAP_URL.format("POCONT1_096681"), sheet="Universities by Program"),
]
# The Ministry's list of approved college programs (pipeline/college_programs.py). The file is found through the CKAN
# API (the package and resource ids stay put when the Ministry renames the file); "url" is only the last one seen and
# is replaced by the resolved one when the file is read. "year" is the month the sheet is named for, set when it is read.
COLLEGE_PROGRAMS_RESOURCE = dict(
    id="college-programs", year=None, ckan_package="7219841a-892c-4cbd-ad01-1c702af7cfc6",
    ckan_resource="85feae9f-47d7-4ea4-8e30-445c401d7378",
    url="https://data.ontario.ca/dataset/7219841a-892c-4cbd-ad01-1c702af7cfc6/resource/85feae9f-47d7-4ea4-8e30-445c401d7378/download/ontario_public_college_programs_postsecondary_field_of_study_table_november.xlsx",
    note="A list of programs the Ministry has approved; one sheet, named for the month of the list.",
)
UNIV_NON_DEGREE_RESOURCE = dict(
    id="univ-non-degree-2025-05",
    label="May 2025",
    published="2025-05-15",
    url="https://data.ontario.ca/dataset/75e3cbbf-bee2-45f9-b8f3-8466b14072c9/resource/4d3b2c2f-5a17-452f-bd8c-eefce5c5ee18/download/ontario_publicly-assisted_university_non-degree_program_classifications_may_15_2025.xlsx",
)

# Statistics Canada's CIP Canada 2021 classification structure (pipeline/cip_titles.py): the English file; the French one
# (url_fr) is read with it and recorded in the manifest as "<id>-fr".
CIP_TITLES_RESOURCE = dict(
    id="statcan-cip-2021", year="2021",
    url="https://www.statcan.gc.ca/en/statistical-programs/document/cip-cpe-2021-structure-v1-eng.csv",
    url_fr="https://www.statcan.gc.ca/fr/programmes-statistiques/document/cip-cpe-2021-structure-v1-fra.csv",
    note="Only the titles of the two-digit series are used, in English and French.",
)
BPS_ENERGY_RESOURCE = dict(
    id="bps-energy-2024", year="2024",
    url="https://data.ontario.ca/dataset/5e976319-9769-4f77-aab9-d170e0131efe/resource/b6b569cf-5d3a-4b96-9972-ea428c316278/download/2024_final_data_set.xlsx",
    note="Only the street address of named college and university buildings is used.",
)
PS_PAGES_RESOURCE = dict(
    id="ps-records", label="read December 8, 2026", local="site/post-secondary/institutions.json",
    url="https://github.com/hackmods/ontario-school-finder/blob/main/site/post-secondary/institutions.json", retrieved="2026-12-08",
    note="Each campus address names the page it was read on and the date; a second reader re-read each page.",
)

# Statistics Canada tables for colleges and universities (pipeline/ps_statcan.py), read from the "download selected
# data" CSV filtered to Ontario institutions. Member ids are Statistics Canada's own (from each table's metadata,
# getCubeMetadata); they differ between tables (Hearst is 260 in one, 261 in another). The build checks each
# institution's label, so a change of id or name stops it.
STATCAN_DL = ("https://www150.statcan.gc.ca/t1/tbl1/en/dtl!downloadDbLoadingData-nonTraduit.action?pid={pid}&latestN={n}"
              "&startDate=&endDate=&csvLocale=en&selectedMembers={members}&checkedLevels=")


def statcan_url(pid: str, members: list[list[int]], latest_n: int) -> str:
    import json as _json
    from urllib.parse import quote as _quote
    return STATCAN_DL.format(pid=pid, n=latest_n, members=_quote(_json.dumps(members, separators=(",", ":"))))


_PSIS_ON = [125] + list(range(126, 147)) + list(range(147, 175))  # Ontario, then its universities and colleges
STATCAN_PS_RESOURCES = [
    dict(id="statcan-37100277", key="enrol", pid="3710027701", year="2024/2025", label="table 37-10-0277-01, Ontario institutions",
         url=statcan_url("3710027701", [_PSIS_ON + [259, 260], [1], [1], [1], [1, 2, 3], [1, 2, 3], [1], [1]], 1),
         landing="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710027701",
         dims=["Field of study", "Program type", "Credential type", "Institution type", "Registration status", "Status of student in Canada", "Gender"],
         label_dim=0, ontario=125,
         note="Fall program enrolments by registration status. A person in two programs counts twice. Counts are randomly rounded to a multiple of 3."),
    dict(id="statcan-37100233", key="grads", pid="3710023301", year="2024", label="table 37-10-0233-01, Ontario institutions",
         url=statcan_url("3710023301", [_PSIS_ON + [260, 261], [1, 3, 4, 5, 6, 7], [1, 2, 3], list(range(1, 15)), [1], [1]], 1),
         landing="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710023301",
         dims=["International Standard Classification of Education (ISCED)", "Institution type", "Classification of Instructional Programs, STEM and BHASE groupings", "Status of student in Canada", "Gender"],
         label_dim=0, ontario=125,
         note="Credentials awarded in the calendar year, by level and by STEM and BHASE grouping. Counts are randomly rounded to a multiple of 3."),
    dict(id="statcan-37100108", key="ucass", pid="3710010801", year="2024/2025 and 2025/2026", label="table 37-10-0108-01, Ontario universities",
         url=statcan_url("3710010801", [[1], list(range(35, 60)), [2, 5, 8, 9, 10, 11], [1, 4]], 2),
         landing="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710010801",
         dims=["Institution", "Rank", "Statistics"], label_dim=1, ontario=None,
         note="Full-time teaching staff by rank and their median salary. Universities with a medical school are read 'including medical and dental'."),
]


# Statistics Canada's Education and Labour Market Longitudinal Platform (pipeline/ps_earnings.py): median employment income of
# graduates, Ontario, by educational qualification and field of study (CIP Canada 2021 two-digit series, from the "alternative
# primary groupings" variant, which carries the series under each primary grouping). Read from the filtered CSV like the tables
# above. Member ids are Statistics Canada's own (getCubeMetadata, read 2026-12-10); the build checks the label of every cell it
# reads against the names below, so a moved id or a renamed member stops it instead of showing another figure under our label.
EARNINGS_QUALS = {
    2: 'Career, technical or professional training short credential',
    1: 'Total, educational qualification',
    3: 'Career, technical or professional training certificate',
    4: 'Career, technical or professional training diploma',
    5: 'Post career, technical or professional training program certificate',
    6: 'Undergraduate certificate',
    7: 'Undergraduate degree',
    8: 'Post-baccalaureate non-graduate diploma',
    9: 'Professional degree',
    10: "Master's diploma",
    11: "Master's degree",
    12: 'Doctoral degree',
    13: 'Other educational qualifications',
}
# CIP series (two digits) -> (member id of the field of study, its name in the table)
EARNINGS_FIELDS = {
    '01': (48, 'Agricultural and veterinary sciences/services/operations and related fields'),
    '03': (49, 'Natural resources and conservation'),
    '04': (40, 'Architecture and related services'),
    '05': (17, 'Area, ethnic, cultural, gender, and group studies'),
    '09': (18, 'Communication, journalism and related programs'),
    '10': (5, 'Communications technologies/technicians and support services'),
    '11': (35, 'Computer and information sciences and support services'),
    '12': (57, 'Culinary, entertainment, and personal services'),
    '13': (3, 'Education'),
    '14': (41, 'Engineering'),
    '15': (42, 'Engineering/engineering-related technologies/technicians'),
    '16': (8, 'Indigenous and foreign languages, literatures, and linguistics'),
    '19': (19, 'Family and consumer sciences/human sciences'),
    '22': (20, 'Legal professions and studies'),
    '23': (9, 'English language and literature/letters'),
    '24': (10, 'Liberal arts and sciences, general studies and humanities'),
    '25': (36, 'Library science'),
    '26': (29, 'Biological and biomedical sciences'),
    '27': (37, 'Mathematics and statistics'),
    '28': (58, 'Military science, leadership and operational art'),
    '31': (52, 'Parks, recreation, leisure, fitness, and kinesiology'),
    '38': (12, 'Philosophy and religious studies'),
    '39': (13, 'Theology and religious vocations'),
    '40': (32, 'Physical sciences'),
    '41': (33, 'Science technologies/technicians'),
    '42': (22, 'Psychology'),
    '43': (60, 'Security and protective services'),
    '44': (26, 'Public administration and social service professions'),
    '45': (23, 'Social sciences'),
    '46': (44, 'Construction trades'),
    '47': (45, 'Mechanic and repair technologies/technicians'),
    '48': (46, 'Precision production'),
    '49': (61, 'Transportation and materials moving'),
    '50': (6, 'Visual and performing arts'),
    '51': (53, 'Health professions and related programs'),
    '52': (27, 'Business, management, marketing and related support services'),
    '54': (14, 'History'),
    '55': (15, 'French language and literature/letters'),
    '60': (54, 'Health professions residency/fellowship programs'),
    '61': (55, 'Medical residency/fellowship programs'),
}
EARNINGS_DIMS = ["Educational qualification", "Field of study", "Gender", "Age group", "Status of student in Canada",
                 "Characteristics after graduation", "Graduate statistics"]
# the one population shown: all genders, ages 15 to 64, Canadian and international students; graduates reporting employment income
EARNINGS_CELL = dict(gender=(1, "Total, gender"), age=(1, "15 to 64 years"), status=(1, "Canadian and international students"),
                     characteristic=(4, "Graduates reporting employment income"), number=(1, "Number of graduates"), median=(2, "Median employment income"))
_EARN_MEMBERS = [[7], list(range(1, 14)), list(range(1, 65)), [1], [1], [1], [4], [1, 2]]  # Ontario; every qualification and field
STATCAN_EARNINGS_RESOURCES = [
    dict(id="statcan-37100281", key="two", pid="3710028101", years_after=2, published="2026-06", year="graduating classes 2010 to 2022", label="table 37-10-0281-01, Ontario, two years after graduation",
         url=statcan_url("3710028101", _EARN_MEMBERS, 1), landing="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710028101",
         note="Median employment income of graduates reporting employment income two years after graduating, Ontario, in 2024 constant dollars (rounded to the nearest $100). Only the latest graduating class is read."),
    dict(id="statcan-37100285", key="ten", pid="3710028501", years_after=10, published="2026-06", year="graduating classes 2010 to 2014", label="table 37-10-0285-01, Ontario, ten years after graduation",
         url=statcan_url("3710028501", _EARN_MEMBERS, 1), landing="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710028501",
         note="The same measure ten years after graduating (the latest graduating class with a ten-year figure is 2014), in 2024 constant dollars. Only the latest graduating class is read."),
]

# Statistics Canada's Tuition and Living Accommodation Costs survey (pipeline/ps_tuition.py): the average tuition fee for degree programs,
# Ontario, in current dollars, for the latest academic year (the 2026/2027 fees are preliminary). Table 37-10-0045-01 gives the four
# overall averages (Canadian and international, undergraduate and graduate); tables 37-10-0003 to -0006 give the same four by field of
# study, and the "Total, field of study" row of each must equal the matching level (the build stops when it doesn't). The averages are
# weighted by 2023/24 enrolment, cover degree programs only, and are before financial aid and tax credits (Statistics Canada's table
# notes, read 2026-12-10). Member ids are Statistics Canada's own (getCubeMetadata, read 2026-12-10); the build checks the name of
# every member it reads, so a moved id or a renamed member stops it instead of showing another figure under our label.
TUITION_LEVELS = {1: "Canadian undergraduate", 2: "Canadian graduate", 3: "International undergraduate", 4: "International graduate"}
_TUITION_FIELDS_UG = {
    1: "Education", 2: "Visual and performing arts, and communications technologies", 3: "Humanities",
    4: "Social and behavioural sciences, and legal studies", 5: "Law", 6: "Business, management and public administration",
    7: "Physical and life sciences and technologies", 8: "Mathematics, computer and information sciences", 9: "Engineering",
    10: "Architecture", 11: "Agriculture, natural resources and conservation", 12: "Dentistry", 13: "Medicine", 14: "Nursing",
    15: "Pharmacy", 16: "Veterinary medicine", 17: "Other health, parks, recreation and fitness",
    18: "Personal, protective and transportation services", 19: "Total, field of study", 20: "Optometry", 21: "Other, field of study",
}
_TUITION_FIELDS_GRAD = {
    1: "Education", 2: "Visual and performing arts, and communications technologies", 3: "Humanities",
    4: "Social and behavioural sciences, and legal studies", 5: "Law", 6: "Business, management and public administration",
    7: "Executive MBA", 8: "Regular MBA", 9: "Physical and life sciences and technologies", 10: "Mathematics, computer and information sciences",
    11: "Engineering", 12: "Architecture", 13: "Agriculture, natural resources and conservation", 14: "Dentistry", 15: "Medicine",
    16: "Nursing", 17: "Pharmacy", 18: "Veterinary medicine", 19: "Other health, parks, recreation and fitness",
    20: "Personal, protective and transportation services", 21: "Total, field of study", 22: "Optometry", 23: "Other, field of study",
}
TUITION_PRELIMINARY = "2026/2027"  # Statistics Canada's footnote: "Data for 2026/2027 are preliminary." (read 2026-12-10)
_TUITION_NOTE = ("Average tuition fee for degree programs in Ontario, in current dollars, weighted by 2023/24 enrolment, before financial aid and tax credits; the graduate averages leave out "
                 "regular and executive MBA programs. Only the latest academic year is read.")
STATCAN_TUITION_RESOURCES = [
    dict(id="statcan-37100045", key="levels", level=None, pid="3710004501", year="2026/2027", published="2026-09", label="table 37-10-0045-01, Ontario, by level of study",
         url=statcan_url("3710004501", [[7], [1, 2, 3, 4]], 1), landing="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710004501",
         dims=["Level of study"], members=TUITION_LEVELS, total=None, note=_TUITION_NOTE),
    dict(id="statcan-37100003", key="can_ug", level=1, pid="3710000301", year="2026/2027", published="2026-09", label="table 37-10-0003-01, Ontario, Canadian undergraduate, by field of study",
         url=statcan_url("3710000301", [[7], list(range(1, 22))], 1), landing="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710000301",
         dims=["Field of study"], members=_TUITION_FIELDS_UG, total=19, note=_TUITION_NOTE),
    dict(id="statcan-37100004", key="can_grad", level=2, pid="3710000401", year="2026/2027", published="2026-09", label="table 37-10-0004-01, Ontario, Canadian graduate, by field of study",
         url=statcan_url("3710000401", [[7], list(range(1, 24))], 1), landing="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710000401",
         dims=["Field of study"], members=_TUITION_FIELDS_GRAD, total=21, note=_TUITION_NOTE),
    dict(id="statcan-37100005", key="intl_ug", level=3, pid="3710000501", year="2026/2027", published="2026-09", label="table 37-10-0005-01, Ontario, international undergraduate, by field of study",
         url=statcan_url("3710000501", [[7], list(range(1, 22))], 1), landing="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710000501",
         dims=["Field of study"], members=_TUITION_FIELDS_UG, total=19, note=_TUITION_NOTE),
    dict(id="statcan-37100006", key="intl_grad", level=4, pid="3710000601", year="2026/2027", published="2026-09", label="table 37-10-0006-01, Ontario, international graduate, by field of study",
         url=statcan_url("3710000601", [[7], list(range(1, 24))], 1), landing="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710000601",
         dims=["Field of study"], members=_TUITION_FIELDS_GRAD, total=21, note=_TUITION_NOTE),
]

# Statistics Canada's Registered Apprenticeship Information System (pipeline/ps_apprenticeship.py): apprenticeship registrations (table
# 37-10-0219-01) and certifications granted (37-10-0220-01) in Ontario, both sexes, all ages, by major trade group, for the latest
# calendar year. The trade groups are a special grouping created by Statistics Canada from the 2021 National Occupational Classification
# (the tables' footnote 5); the tables do not split Red Seal from other trades. A figure counts records, not individuals (footnote 3),
# and is randomly rounded (base 3), so the groups may not add to the total (footnote 4). Member ids are Statistics Canada's own
# (getCubeMetadata, read 2026-12-10); the build checks the name of every member it reads.
RAIS_TRADES = {
    1: "Total major trade groups", 2: "Automotive service", 3: "Carpenters", 4: "Early childhood educators and assistants",
    5: "Community and social service workers", 6: "Electricians", 7: "Electronics and instrumentation", 8: "Exterior finishing",
    9: "Food service", 10: "Hairstylists and estheticians", 11: "Heavy duty equipment mechanics", 12: "Heavy equipment and crane operators",
    13: "Interior finishing", 14: "Landscape and horticulture technicians and specialists", 15: "Machinists", 16: "Metal workers (other)",
    17: "Millwrights", 18: "Oil and gas well drillers, servicers, testers and related workers", 19: "Plumbers, pipefitters and steamfitters",
    20: "Refrigeration and air conditioning mechanics", 21: "Sheet metal workers", 22: "User support technicians", 23: "Welders",
    24: "Stationary engineers and power plant operators", 25: "Construction workers (other)", 26: "Other major trade groups",
}
STATCAN_RAIS_RESOURCES = [
    dict(id="statcan-37100219", key="registrations", pid="3710021901", year="2024", published="2025-12", label="table 37-10-0219-01, Ontario, registrations by major trade group",
         url=statcan_url("3710021901", [[7], [1], [1], list(range(1, 27)), [1], [1]], 1), landing="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710021901",
         dims=["Age groups", "Sex", "Major trade groups", "Registration status", "Statistics"], trade_dim=2, members=RAIS_TRADES,
         fixed=["Total age groups", "Both sexes", None, "Total registration status", "Number of apprenticeship registrations"],
         note="Apprenticeship registrations (records, not people) in Ontario in the latest calendar year: those already registered at the start of the year, new registrations and reinstatements. Only the latest year is read."),
    dict(id="statcan-37100220", key="certifications", pid="3710022001", year="2024", published="2025-12", label="table 37-10-0220-01, Ontario, certifications by major trade group",
         url=statcan_url("3710022001", [[7], [1], [1], list(range(1, 27)), [1]], 1), landing="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710022001",
         dims=["Age groups", "Sex", "Major trade groups", "Statistics"], trade_dim=2, members=RAIS_TRADES,
         fixed=["Total age groups", "Both sexes", None, "Number of apprenticeship certifications granted"],
         note="Apprenticeship certifications granted (records, not people) in Ontario in the latest calendar year. Only the latest year is read."),
]

# Board columns of the EFIS financial-statement file, by name -> Ministry board number.
# Checked by hand 2026-11-26 (65 names match the Ministry list exactly; the rest are abbreviations).
# A new or renamed column stops the pipeline instead of dropping a board silently.
EFIS_BOARDS = {
    "DSB Ontario North East": "B28002", "Algoma DSB": "B28010", "Rainbow DSB": "B28029", "Near North DSB": "B28037",
    "Keewatin-Patricia DSB": "B28045", "Rainy River DSB": "B28053", "Lakehead DSB": "B28061", "Superior-Greenstone DSB": "B28070",
    "Bluewater DSB": "B66001", "Avon Maitland DSB": "B66010", "Greater Essex County DSB": "B66028", "Lambton Kent DSB": "B66036",
    "Thames Valley DSB": "B66044", "Toronto DSB": "B66052", "Durham DSB": "B66060", "Kawartha Pine Ridge DSB": "B66079",
    "Trillium Lakelands DSB": "B66087", "York Region DSB": "B66095", "Simcoe County DSB": "B66109", "Upper Grand DSB": "B66117",
    "Peel DSB": "B66125", "Halton DSB": "B66133", "Hamilton-Wentworth DSB": "B66141", "DSB of Niagara": "B66150",
    "Grand Erie DSB": "B66168", "Waterloo Region DSB": "B66176", "Ottawa-Carleton DSB": "B66184", "Upper Canada DSB": "B66192",
    "Limestone DSB": "B66206", "Renfrew County DSB": "B66214", "Hastings & Prince Edward DSB": "B66222",
    "Northeastern Catholic DSB": "B29009", "Nipissing-Parry Sound Cath DSB": "B29017", "Huron-Superior Catholic DSB": "B29025",
    "Sudbury Catholic DSB": "B29033", "Northwest Catholic DSB": "B29041", "Kenora Catholic DSB": "B29050",
    "Thunder Bay Catholic DSB": "B29068", "Superior North Catholic DSB": "B29076", "Bruce-Grey Catholic DSB": "B67008",
    "Huron-Perth Catholic DSB": "B67016", "Windsor-Essex Catholic DSB": "B67024", "London Dist. Catholic School": "B67032",
    "St. Clair Catholic DSB": "B67040", "Toronto Catholic DSB": "B67059", "PVNC Catholic DSB": "B67067", "York Catholic DSB": "B67075",
    "Dufferin-Peel Catholic DSB": "B67083", "Simcoe Muskoka Catholic DSB": "B67091", "Durham Catholic DSB": "B67105",
    "Halton Catholic DSB": "B67113", "Hamilton-Wentworth Cath DSB": "B67121", "Wellington Catholic DSB": "B67130",
    "Waterloo Catholic DSB": "B67148", "Niagara Catholic DSB": "B67156", "Brant Haldimand Norfolk CDSB": "B67164",
    "Cath DSB of Eastern Ontario": "B67172", "Ottawa Catholic DSB": "B67180", "Renfrew County Catholic DSB": "B67199",
    "Algonquin & Lakeshore Cath DSB": "B67202", "CSP du Nord-Est de l'Ontario": "B28100", "CSP du Grand Nord de l'Ontario": "B28118",
    "Conseil scolaire Viamonde": "B66303", "CEP de l'Est de l'Ontario": "B66311", "CSD cath. des Grandes Rivières": "B29106",
    "CSD catholique Franco-Nord": "B29114", "CSD cath. du Nouvel-Ontario": "B29122", "CSD cath. des Aurores boréales": "B29130",
    "CSC Providence": "B67300", "CSC MonAvenir": "B67318", "CSD cath. Centre-Est de l'Ont.": "B67334", "CSD cath. de l'Est ontarien": "B67326",
}

# Official attendance boundaries (brief #11): public ArcGIS layers on each board's own account.
# No licence is stated on any of them; the owner publishes them while asking each board for
# permission (docs/attendance-boundaries.md). To take a board down, delete its entries here.
# where: ArcGIS SQL filter; name_field: the school name; dissolve: build areas by another field;
# split: keep same-named areas apart by this field (Dufferin-Peel has two "St. Joseph CES");
# Dufferin-Peel's Program field lists programs a school offers, not separate areas, so it isn't filtered;
# skip: regex patterns for area names that aren't schools.
# effective: the school year the layer says it is for (from its name or filter), kept apart from the GIS
# last-edit date; None when the layer doesn't say (effective_note records what its name does say).
BOUNDARY_LAYERS = [
    dict(id="bdy-wrdsb-elem", effective=None, effective_note='layer named 2026', board="B66176", level="elementary", label="Waterloo Region DSB, elementary", name_field="NAME",
         url="https://services1.arcgis.com/xKY66Gy3crN5ZX2F/arcgis/rest/services/Boundaries_Elementary_2026/FeatureServer/0"),
    dict(id="bdy-wrdsb-sec", effective=None, effective_note='layer named 2026', board="B66176", level="secondary", label="Waterloo Region DSB, secondary", name_field="NAME",
         url="https://services1.arcgis.com/xKY66Gy3crN5ZX2F/arcgis/rest/services/Boundaries_Secondary_2026/FeatureServer/0"),
    dict(id="bdy-hwdsb-elem", effective='2025-26', board="B66141", level="elementary", label="Hamilton-Wentworth DSB, elementary", name_field="SchoolName",
         url="https://services3.arcgis.com/xa1UBgwOXoenQ2Ob/arcgis/rest/services/2025_2026_School_Locations_and_Boundaries_WFL1/FeatureServer/0"),
    dict(id="bdy-hwdsb-sec", effective=None, effective_note='layer named 2025', board="B66141", level="secondary", label="Hamilton-Wentworth DSB, secondary", name_field="SchoolName",
         url="https://services3.arcgis.com/xa1UBgwOXoenQ2Ob/arcgis/rest/services/2025_HWDSB_Secondary_Boundaries/FeatureServer/0"),
    dict(id="bdy-scdsb-elem", effective='2025-26', board="B66109", level="elementary", label="Simcoe County DSB, elementary", name_field="SCHOOL_NAM",
         url="https://services.arcgis.com/gV678DkT4msvdr0P/arcgis/rest/services/2025_2026_Elementary_Attendance_Areas/FeatureServer/0"),
    dict(id="bdy-scdsb-sec", effective='2025-26', board="B66109", level="secondary", label="Simcoe County DSB, secondary", name_field="SCHOOL_NAM",
         url="https://services.arcgis.com/gV678DkT4msvdr0P/arcgis/rest/services/2025_2026_Secondary_Attendance_Areas/FeatureServer/0"),
    dict(id="bdy-gedsb-elem", effective=None, effective_note='layer named 2025', board="B66168", level="elementary", label="Grand Erie DSB, elementary", name_field="NAME",
         url="https://services8.arcgis.com/XcIMWbWgADdwHqBM/arcgis/rest/services/Elementary_Boundaries_2025_/FeatureServer/0"),
    dict(id="bdy-gedsb-sec", effective='2025-26', board="B66168", level="secondary", label="Grand Erie DSB, secondary", name_field="NAME",
         url="https://services8.arcgis.com/XcIMWbWgADdwHqBM/arcgis/rest/services/SecondaryBoundaries2025_26/FeatureServer/0"),
    dict(id="bdy-dpcdsb-elem", effective='2023-24', board="B67083", level="elementary", label="Dufferin-Peel CDSB, elementary", name_field="School_Nam",
         where="Panel='Elementary'", split="Code",
         url="https://services5.arcgis.com/OTdNpvC9YulsqUyQ/arcgis/rest/services/School_Locator_Boundaries_2023_2024_NEW/FeatureServer/0"),
    dict(id="bdy-dpcdsb-sec", effective='2023-24', board="B67083", level="secondary", label="Dufferin-Peel CDSB, secondary", name_field="School_Nam",
         where="Panel='Secondary'", split="Code",
         url="https://services5.arcgis.com/OTdNpvC9YulsqUyQ/arcgis/rest/services/School_Locator_Boundaries_2023_2024_NEW/FeatureServer/0"),
    dict(id="bdy-kprdsb-elem", effective=None, effective_note='layer named July 22', board="B66079", level="elementary", label="Kawartha Pine Ridge DSB, elementary", name_field="Name",
         skip=[r"^KPRDSB Area"],
         url="https://services5.arcgis.com/zWVGGWdq5YnrBtnA/arcgis/rest/services/School_Boundary_July_22/FeatureServer/0"),
    dict(id="bdy-kprdsb-sec", effective=None, effective_note='layer named July 22', board="B66079", level="secondary", label="Kawartha Pine Ridge DSB, secondary", name_field="Name", dissolve="Highschool",
         skip=[r"^KPRDSB Area"],
         url="https://services5.arcgis.com/zWVGGWdq5YnrBtnA/arcgis/rest/services/School_Boundary_July_22/FeatureServer/0"),
    dict(id="bdy-hcdsb-elem", effective='2025-26', board="B67113", level="elementary", label="Halton CDSB, elementary (2025-2026)", name_field="SCH_NAM",
         where="YEAR='2025-2026'",
         url="https://services1.arcgis.com/Z2ZyXpStrYRDJ1cf/arcgis/rest/services/Elementary_Regular_Track_Boundary/FeatureServer/0"),
]


# Board websites from the Ministry's contact list that no longer lead to the board, replaced by the board's own
# current site. Only for links checked as broken (dead domain, parked domain, or a redirect to an unrelated site);
# each new address was checked too. Recheck yearly: drop an entry once the Ministry's list is corrected.
BOARD_WEBSITE_FIXES = {
    "B67032": ("https://www.ldcsb.ca", "ldcsb.on.ca no longer resolves; the board's site is ldcsb.ca (checked 2026-12-21)"),
    "B66044": ("https://www.tvdsb.ca", "www.tvdsb.on.ca no longer answers; the board's site is tvdsb.ca (checked 2026-12-21)"),
    "B28037": ("https://www.nearnorthschools.ca", "the Ministry's http:// address no longer answers; the https:// one does (checked 2026-12-21)"),
    "B80012": ("https://bloorviewschool.ca", "www.bloorviewschool.ca now redirects to an unrelated blog (checked 2026-11-26)"),
    "B28118": ("https://grandnord.ca", "cspgno.ca no longer resolves; the board's site is grandnord.ca (checked 2026-11-26)"),
    "B29106": ("https://cscdgr.education", "cscdgr.on.ca is a parked domain; the board's site is cscdgr.education (checked 2026-11-26)"),
    "B29033": ("https://www.sudburycatholicschools.ca", "scdsb.edu.on.ca no longer resolves (checked 2026-11-26)"),
    "B66214": ("https://www.rcdsb.on.ca", "renfrew.edu.on.ca returns an error; the board's site is rcdsb.on.ca (checked 2026-11-26)"),
    "B74900": ("https://www.ilc.org", "the Ministry's list gives no website for the Independent Learning Centre (checked 2026-11-26)"),
}
