# Emails waiting to be sent

Every item where the site waits on an answer from someone outside it, in one place. As of 2026-12-21 **none has
been sent**.

**Who sends.** The owner sends each message from their own address, after reading it. Agents draft; they never send
outreach (the same rule as [first-nation-outreach.md](first-nation-outreach.md)). Replies sent to
hello@ontarioschoolfinder.ca reach the owner (Cloudflare Email Routing forwards the whole domain).

**When a reply arrives.** Log it where the item says (date, who, what it allows), record what changes in
[DECISIONS.md](DECISIONS.md), and strike the item here.

## The list

| # | To | Ask | What the answer unblocks | Draft | Log the reply in |
|---|---|---|---|---|---|
| 1 | Seven boards: Waterloo Region DSB, Hamilton-Wentworth DSB, Simcoe County DSB, Grand Erie DSB, Dufferin-Peel CDSB, Kawartha Pine Ridge DSB, Halton CDSB (planning or communications) | Permission to show their attendance boundaries | Keeping them live: they have been shown "pending permission" since 2026-11-26. A "no" means taking that board down the same day | [attendance-boundaries.md](attendance-boundaries.md#asking-a-board-for-permission) | Its permission log, then `pipeline/sources.py` |
| 2 | First Nations and education authorities: 41 operators, plus 25 schools contacted directly because who runs them isn't confirmed | Launch notice: how the school is listed, and that anything can be corrected or taken down on request | The owner's decision 1A (list, notify at launch, change or remove on request) | [first-nation-outreach.md](first-nation-outreach.md#draft-launch-notice) | Its reply and correction log |
| 3 | Poplar Hill Education Authority, through the teacher who asked | Whether to list Ahgwahbuush Memorial School | Listing it: a hand-found school stays off the site until a yes | Ask in the teacher's words; the launch notice's terms apply | [first-nation-outreach.md](first-nation-outreach.md#hand-found-schools-not-listed-until-a-yes) |
| 4 | Publications Ontario, copyright@ontario.ca (owner item J2) | Whether a free, ad-free site with a donation link is non-commercial use, and whether showing OSAP default rates beside the Ontario rate counts as "no changes" | Relying on ontario.ca's non-commercial terms (`crown-ontario-nc`) long term | [permissions.md](permissions.md#draft-email-to-publications-ontario-owner-item-j2-send-from-your-own-address) | [permissions.md](permissions.md#questions-sent-and-replies) |
| 5 | Council of Ontario Universities (J9) | Permission to show two CUDO figures: admission averages and graduation rates | CUDO figures on university pages. CUDO is "all rights reserved", so the site shows none today | [Below](#5-council-of-ontario-universities-cudo) | [permissions.md](permissions.md#questions-sent-and-replies), status `permission-granted` |
| 6 | Ministry of Education, through the Elementary class size dataset's contact on data.ontario.ca (J9) | Add the Ministry school number to each row | Class sizes for 92 schools that show none, and missing years at 14 more: each shares its name with another school in its board, so its classes can't be told apart | [Below](#6-ministry-of-education-class-size-file) | [DECISIONS.md](DECISIONS.md) and [HANDOFF.md](HANDOFF.md) |
| 7 | Ministry of Colleges and Universities, through the University enrolment dataset's contact on data.ontario.ca | Whether "fall term headcount" counts full-time students only | Saying "full-time" on university pages, as the campus table already does | [Below](#7-ministry-of-colleges-and-universities-university-enrolment) | [DECISIONS.md](DECISIONS.md) |
| 8 | Niagara Catholic DSB | Which school the "Pope Francis Centre" bell times belong to; confirm the 2026-27 French Immersion intake dates | Showing those bell times; rewording or keeping one board record | [Below](#8-niagara-catholic-dsb) | `site/board-info/` record for the board, and [HANDOFF.md](HANDOFF.md) |
| 9 | Schools whose website terms ask for permission. Written permission: Algoma, Durham, Mohawk, Niagara, Nipissing, Sheridan, Toronto Metropolitan, Waterloo, York. Personal or non-commercial use: Centennial, Conestoga, Ontario Tech, St. Lawrence, Université de l'Ontario français, Western (the web or communications office) | Permission to keep listing program names, credentials, links and (colleges) statuses | Relying on it. The facts are shown now, by the owner's decision of 2026-12-21. A "no" means setting that school to `link` in `site/post-secondary/publishing.json` and publishing the same day | [Below](#9-colleges-and-universities-program-lists) | [permissions.md](permissions.md#questions-sent-and-replies) |
| 10 | Schools whose sites refuse automated reading: Brock, Laurentian, Nipissing, Canadore, Confederation, George Brown, Humber | A program list by file or email, or an address a script may read | Their programs and statuses. They are links today | [Below](#10-schools-whose-sites-refuse-automated-reading) | [permissions.md](permissions.md#questions-sent-and-replies) |
| 11 | OCAS (ontariocolleges.ca), OUAC (OUInfo) and the Ontario Universities Council on Quality Assurance | Whether a free site may use their program data, and on what terms | One complete, current source for college openings and approved degrees. All three stay links until then | [Below](#11-ocas-ouac-and-the-quality-council) | [permissions.md](permissions.md#questions-sent-and-replies), status `permission-granted` |
| 12 | The eleven boards in [boards-to-read.md](boards-to-read.md), whose sites refuse automated reading (communications or planning) | Registration and calendar dates and the support office's contact, by reply, or an address a script may read | Dates and support offices on those boards' pages and in the kindergarten guide | [Below](#12-boards-whose-sites-refuse-automated-reading) | [boards-to-read.md](boards-to-read.md) |

**Later, when that work starts (no draft yet):**

- **Two student transportation consortia:** a sample email asking whether they can share school bell times as data
  (the pilot in [bell-times.md](bell-times.md#suggested-shape-and-effort)).
- **Link requests:** boards, school councils, libraries, newcomer agencies, local news and parent groups (the owner's
  item 3 in [plans/reach-boards-experience.md](plans/reach-boards-experience.md#only-the-owner-can-do)).

**Not emails, for reference** (a person reads a page or reviews text; details in [HANDOFF.md](HANDOFF.md)): the five
boards' supervision pages that refused automated reading (S3); the pages behind J4, J5 and J10; the CMHC licence (J6);
the language of instruction at La Cité, the University of Ottawa and others; a French reader for the machine
translation (J8).

## Drafts

Each is a starting point: read it, change anything, and send it from your own address. Replace `[name]`.

### 5. Council of Ontario Universities: CUDO

> Subject: Permission to show two CUDO figures on Ontario School Finder
>
> Hello,
>
> I run Ontario School Finder (https://ontarioschoolfinder.ca), a free, ad-free website that helps families find
> and compare Ontario schools, colleges and universities. It does not rank schools or institutions.
>
> Each public university has a page on the site. We would like to show two figures from Common University Data
> Ontario on those pages: the average entering grade and the graduation rate, exactly as published, credited to the
> university and CUDO, with a link to the CUDO page.
>
> CUDO's pages say all rights are reserved, so the site shows neither today. Would the Council allow this? If so,
> please tell us any conditions: the wording of the credit, which years, or a link you would like.
>
> Thank you,
> [name]

### 6. Ministry of Education: class size file

> Subject: Elementary class size dataset: school numbers for schools that share a name
>
> Hello,
>
> Ontario School Finder (https://ontarioschoolfinder.ca) is a free, ad-free website for families. It shows the
> Elementary class size dataset on each elementary school's page, credited to the Ministry under the Open Government
> Licence – Ontario.
>
> The class lists name each school by its board and school name. In 92 cases, two schools in the same board share a
> name, so their classes can't be told apart, and those schools show no class sizes on the site. Another 14 are
> missing some years for the same reason.
>
> Could a future release include the Ministry school number on each row? That would match every school's classes
> exactly.
>
> Thank you,
> [name]

### 7. Ministry of Colleges and Universities: university enrolment

> Subject: University enrolment dataset: is "fall term headcount" full-time only?
>
> Hello,
>
> Ontario School Finder (https://ontarioschoolfinder.ca) is a free, ad-free website for families. It shows the
> University enrolment dataset on each public university's page, credited to the Ministry under the Open Government
> Licence – Ontario.
>
> The dataset's fall term headcount matches Statistics Canada's full-time count for the universities we compared.
> Does it count full-time students only? If it does, we will label it "full-time" so families read it correctly.
>
> Thank you,
> [name]

### 8. Niagara Catholic DSB

> Subject: Two questions about Niagara Catholic information on Ontario School Finder
>
> Hello,
>
> Ontario School Finder (https://ontarioschoolfinder.ca) is a free, ad-free website for families. It shows Niagara
> Catholic's bell times and program dates from the board's own pages, with a link to each one.
>
> 1. The bell-time list gives times for "Pope Francis Centre" (9:10 to 2:00). The Ministry's school list has Pope
>    Francis Catholic Elementary School and Pope Francis Catholic Secondary School, both in Thorold. Which school or
>    program do those times belong to?
> 2. We recorded the 2026-27 French Immersion intake as January 12 to 30. The board's page now says mid-January
>    through early February. Which dates were right?
>
> Thank you,
> [name]

### 9. Colleges and universities: program lists

> Subject: How Ontario School Finder lists [school]'s programs
>
> Hello,
>
> I run Ontario School Finder (https://ontarioschoolfinder.ca), a free, ad-free website that helps families find
> and compare Ontario schools, colleges and universities. It does not rank them.
>
> The page about [school] lists the names and credentials of its programs[, and whether each was open, waitlisted or
> suspended], as your website showed them on the date printed beside the list. Every program links to your own page. We
> don't copy descriptions, requirements, averages or fees.
>
> Your website's terms ask for permission before content is reused, so I'd like to ask for it. Please tell me if you
> want a credit line, a different link or any correction. If you'd rather we didn't list them, reply and I'll replace the
> list with a link to your site the same day.
>
> Page: [address]
>
> Thank you,
> [name]

### 10. Schools whose sites refuse automated reading

> Subject: Adding [school]'s programs to Ontario School Finder
>
> Hello,
>
> I run Ontario School Finder (https://ontarioschoolfinder.ca), a free, ad-free website that helps families find
> and compare Ontario schools, colleges and universities.
>
> For most schools it lists program names with a link to each program's page. Your website doesn't allow automated
> reading, and we respect that, so your page has only a link to your program list.
>
> If you'd like your programs listed, could you send a file with each program's name, credential and web address, or
> tell me an address a script may read? Once a year is enough.
>
> Thank you,
> [name]

### 11. OCAS, OUAC and the Quality Council

> Subject: Using your program information on a free public website
>
> Hello,
>
> I run Ontario School Finder (https://ontarioschoolfinder.ca), a free, ad-free website that helps families find
> and compare Ontario schools, colleges and universities. It does not rank them.
>
> Today it only links to [ontariocolleges.ca / OUInfo / your list of approved programs]. Students would be better served
> if we could show [which college programs are open, waitlisted or suspended for each start / each undergraduate program's
> name and university / each approved degree program], with a credit and a link to your page for every one.
>
> Do you offer this information as a file or a data feed, and may a free site use it? If so, please tell me the terms:
> the credit you want, how often it may be refreshed, and anything we must not show.
>
> Thank you,
> [name]

### 12. Boards whose sites refuse automated reading

> Subject: Registration dates for families on Ontario School Finder
>
> Hello,
>
> I run Ontario School Finder (https://ontarioschoolfinder.ca), a free, ad-free website that helps families find
> Ontario schools. It does not rank schools.
>
> Each board has a page with its registration dates and a link to the board's own page. Your website doesn't allow
> automated reading, and we respect that, so yours has no dates yet. Could you send us, or point us to:
>
> - when kindergarten and French Immersion registration open for September 2027
> - your 2026-27 school year calendar
> - the phone number and email of your Student and Family Support Office
>
> If you publish these as a file or a calendar feed we may read, that works too. Each date on the site shows where it
> came from and when we checked it.
>
> Thank you,
> [name]
