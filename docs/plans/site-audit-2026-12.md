# Plan: site-wide audit and colleges/universities (December 2026)

**Brief:** [audit-2026-12-10.md](audit-2026-12-10.md) (the audit spec, kept unchanged as the source of truth).
**Started:** 10 December 2026, from main `2c7e075`.
**Rules kept throughout:** the spec's section 0 (no rankings, sourced and dated figures, suppressed is null, no
inference, hand-collected facts need a second reader, never work around a site that refuses automated reading,
honest licence status, the build stops on schema changes, French for every string, What's new entries,
`./check.sh` as the definition of done).

This file maps every item in the brief to a pull request, says what was decided where the brief left a choice,
and lists what waits for the owner. Update the status column as PRs land.

## Pull requests (one per step, in this order)

| PR | Step | Items | Status |
|---|---|---|---|
| 1 | Layout and source boxes | A1 (steps 1–3), A2, A3, A4, A5, A6, A7, A8, A9, A12, B1, B2, B5; tests I1–I5 | PR #58 (draft) |
| 2 | Data fixes | C1, C3 (wording), C4, C5, C6, C9; test I6 | PR #60 (draft, stacked on #58) |
| 3 | Licence system | E2, E4 (About text), E5, E6; `docs/permissions.md`; test I7 | PR #61 (draft, stacked on #60) |
| 4 | College programs: data and college pages | F1, F2, F3, F4, F5; test I10 | PR #59 (draft; with step 5) |
| 5 | College program search | F6 and the high school bridge; test I9 | in PR #59 |
| 6 | Earnings and data age | G2, G7, G1 (KPI page brief and record fields; the reading itself is a researcher + second reader job); test I8 | built, draft PR (feat/audit-earnings) |
| 7 | Costs | G3 (StatCan tuition averages, fee page fields), H1, H2; the "What changed in 2026" box waits for J4, rent (G4) for J6 | built, draft PR (feat/audit-costs) |
| 8 | Trends and partner campuses | G5, G6 (split chart and table built; partner KPI field built, data waits for a two-reader research pass) | built, uncommitted (feat/audit-trends) |
| 9 | Guides | H4, G8, G9; H3 and H5 stay held for a person (J5, J10) | planned |
| 10 | Parent and administrator features | D1–D7, D10, D11, C7, C8 (D8 is step 11; D9 is a HANDOFF item) | draft PR, stacked on #61 (feat/audit-families) |
| 11 | Long pages and wide screens | A1 step 4, A10, A11, A13, A14, B3, B4 | part 1 #62 (B3, B4, A13, A14); part 2 (A1 step 4, A10, A11, D8) stacked on #63 |

Each PR ends with `./check.sh` (and the post-secondary pytest files for 4–9), a dated section in
`docs/DECISIONS.md`, open items in `docs/HANDOFF.md`, and a `site/whats-new.json` entry (with French) when pages
or data change. Deploys go through `scripts/publish.sh` from a checkout level with `origin/main`, then
`build.json` is checked.

## Choices made where the brief left one

- **A1.** Steps 1–3 now (shorter labels, wrap at 1,200 px and up, fade edges and arrow buttons when the strip
  still overflows). The left-rail table of contents (step 4) goes with A10 in PR 11, because both change the
  wide-screen grid.
- **A11 and D8** are the same change on school pages ("About the students" in a `<details>`); done once, in PR 11.
- **B1.** The Sources section becomes a `<details>` that opens itself when the address points inside it, so every
  `#src-…` link keeps landing on a visible row.
- **C2 (Student Nutrition Program card).** Waits for the owner (J7). Recommendation: move it into a closed
  "Older information" box rather than remove it, since that keeps it on the page without leading with it.
- **C5.** The program-school rule is the one DECISIONS already uses for nearest-school areas (106 schools). No new
  inference: the label says "most likely" wherever the school page already does.
- **E2.** OSAP figures get `crown-ontario-nc`. Downloads labelled OGL never carry a `crown-*` or
  `licensed-agreement` field (test I7).
- **F4.** A join to OSAP by program is made only if the OSAP sheets carry the MTCU code; a name-only match is
  inference and is not made. Program standards are linked, not copied.
- **G2.** Province-level figures are labelled "All Ontario graduates in this field, not this institution's".

## Waiting for the owner ([HUMAN], from the brief's section J)

| ID | What | Blocks |
|---|---|---|
| J1 | Register or fix `ontarioschoolfinder.com`, redirect to `.ca` | nothing in code |
| J2 | Email Publications Ontario about non-commercial use and charts | relying on `crown-ontario-nc` long term |
| J3 | ~~Read the SMA dataset's catalogue record~~ done through the CKAN API on 2026-12-10: Ontario.ca Terms of Use | E3 (step 3) |
| J4 | Read the ontario.ca release on 2026 tuition and OSAP changes, send the URL | "What changed in 2026" box (G3, H2) |
| J5 | Read KPI pages that refuse automated reading; ontariocolleges.ca and OUAC dates | parts of G1, H3 |
| J6 | Read the CMHC licence agreement in full | G4 rent |
| J7 | Decide on Indigenous Institutes, private career colleges, the nutrition card | G11, C2 |
| J8 | French review of school-page strings | nothing in code |
| J9 | Ask the Ministry about school numbers in the class-size file; ask COU about CUDO | nothing in code |
| J10 | Read the ontario.ca kindergarten and Education Act pages | H5 guides |
