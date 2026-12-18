# Tier 4 labour and apprenticeship pilot

The two public routes are `/postsecondary/labour/` and `/postsecondary/trades/` in both languages. The pilot shows the NOC 2021 unit groups 32101 and 72200. The 309A construction and maintenance electrician pathway links to the relevant official trade authority. No trade-by-campus provider is verified.

## Labour sources and refresh

All three Employment and Social Development Canada files carry the Open Government Licence – Canada. The extracts include SHA-256 checksums, exact download URLs, reference periods and release dates in `site/post-secondary/labour.json`.

| File | Observations | Geography |
|---|---|---|
| [Wages](https://open.canada.ca/data/en/dataset/adad580f-76b0-4502-bd05-20c125de9116) released November 18, 2026 | 2024–25 hourly low, median and high | Canada, Ontario and 11 economic regions |
| [Three-year outlook](https://open.canada.ca/data/en/dataset/b0e112e9-cf53-4e79-8838-23cd98debe5b) released December 8, 2025 | 2025–27 published qualitative outlook rating | Ontario and 11 economic regions |
| [COPS](https://open.canada.ca/data/en/dataset/e80851b8-de68-43bd-a85c-c72e1b3a3890) released November 8, 2026 | 2026–35 opening and seeker projections, 2025 employment, labour market condition | Canada |

The refresh owner is the data maintainer. Review wages and outlooks every December and COPS when a new edition is published. Confirm NOC edition, exact occupation titles, economic region identities, observation period, source release and licence. The command rejects unexpected shape or dates. A missing London wage range remains null with the dual-language source comment; the outlook is independently available. If a future release changes NOC editions, use an explicitly published concordance to document unambiguous mappings before any historical combination. This pilot uses one edition throughout, with no cross-edition joins.

Download the files at the exact `sources.*.download` URLs in the snapshot. In Git Bash or PowerShell, invoke the following command with your downloaded paths.

```sh
python -m pipeline.ps_labour --wages pipeline/cache/tier4-labour/wages2026.csv --cops pipeline/cache/tier4-labour/cops2026.csv --outlook pipeline/cache/tier4-labour/outlook.xlsx --retrieved 2026-12-18
```

The occupation code 72200 is broader than Ontario trade 309A. No occupation wages are attached to program graduates, and COPS projections are national. Historical graduate earnings remain independently sourced and linked to the existing after-high-school guide.

## Apprenticeship source and refresh

`pipeline/ps_labour_trades.py` validates 2020–25 trade-group histories from the StatCan RAIS registrations and certifications tables [37-10-0219-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710021901) and [37-10-0220-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710022001), using the existing dimension/member and source validators. The 2024 Ontario total reconciles with the previous generated guide (121,659 registrations and 8,499 certifications). The 2025 release reports 122,346 and 7,854 respectively. Registrations count all records during the year, and certifications count records granted. These series are neither students nor a completion cohort. Values are randomly rounded to multiples of three. The groups do not distinguish Red Seal status, and the electricians group does not identify 309A alone. The source is licensed under the Statistics Canada Open Licence.

Export six calendar years using the selected Ontario dimensions from `pipeline/sources.py`, replacing `latestN=1` with `latestN=6` in both download URLs. The data maintainer verifies the actual year set each December and updates it in the parser for the next release, then runs:

```sh
python -m pipeline.ps_labour_trades --registrations pipeline/cache/tier4-labour/registrations.csv --certifications pipeline/cache/tier4-labour/certifications.csv --retrieved 2026-12-18
```

The result is `site/post-secondary/labour-apprenticeships.json`. Both source tables must have identical year coverage and all 26 group IDs. The legacy apprenticeship guide still reads its pipeline-generated latest-year file, so it can show a previous source period until the next full pipeline refresh. The new route labels its source period explicitly.

Two independent readers checked the [Skilled Trades Ontario 309A page](https://www.skilledtradesontario.ca/trade-information/electrician-construction-and-maintenance/) and [French trade directory](https://www.skilledtradesontario.ca/fr/renseignements-sur-les-metiers/) on December 18, 2026. Both confirmed the trade pathway and certification reference. The English trade page confirms compulsory status and the Red Seal Construction Electrician title. Confirm current requirements with STO. Ontario's provider catalogue is under review, so there is no provider locator or school recommendation. Reuse the existing Ontario youth apprenticeship program guidance link.

## Checks

```sh
python -m pytest -q pipeline/tests/test_ps_labour.py
node scripts/i18n-coverage.mjs
npx playwright test tests/e2e/ps-labour.spec.js
```

The two public page routes include every pilot observation and the full 26-group history with native expand/collapse controls. No client-side download is needed to browse.
