# Row-level reproduction

These programs require restricted records. Use a private copy of the full Evidence directory and run the following steps from Evidence/Controlled. The grouped checks run without these records.

Put the 19 registry and 18 court extracts under inputs/ as listed in Index.csv. The file names, roles and source checksums identify the historical shards. The registry schema uses sid, pub, kind, cap, act and change. The court schema uses sid, pub, judge, nature and corp. Sources and filters are described in Online Appendices S2–S4 and S14. Place the 2026 archives under raw/ using issues 70 through 194 for both RCS series and 239 through 249 for PCL. Use official archived copies if the current-year directory has rotated. XML checksums are in the Validation folder. Do not use new court rows to select a list.

1. Copy ../Original/Code/Screening.py and ../Validation/Protocol.md into this working directory. Supply training and historical material in panels/83 through panels/87, with a data directory under each. Panels 83 and 84 contain the first 58 input screens. Panel 85 covers Legacy and Seasoned, 86 Recent and Second, and 87 Third and Frequent. Each of the latter three contains train{cohort}10.parquet, eval{cohort}10.parquet and inputs_{key}.parquet. The prior 24 masks are lists_{key}.parquet and extra_{key}.parquet in panel 86 for the first four cohorts and 87 for the remaining two. The challengers are policy_{key}.parquet in panel 87. Use the original October training years, data types, sort order, tie fields and published feature definitions.
2. Run Prepare.py prepare. Run batch.py 2025 and batch.py 2026 separately. Three processes may run at once. Bench.py also accepts any conforming pair of panels as separate positional arguments followed by the year and a private output prefix. It writes a timing record and a row-level mask file. The three repetitions have distinct prefixes. Collect.py combines their timing records.
3. Run Seal.py once. It records the first repetition before any new court linkage. Its local clock and binary hashes are machine-specific. The released Validation/Freeze.json documents the original run. The extraction manifest uses relative paths. Recreating a lock does not reproduce its timestamp.
4. Run Prepare.py link, then Retest.py, then Score.py. Retest.py rechecks the original amendment screens and constructs the publication-lag histogram needed for scoring. To rebuild the grouped reach inputs, copy ../Validation/Opportunity.py into the working directory and run it with the argument prepare after Collect.py. Only grouped outputs belong in a public release.
5. For the monthly tests, keep ../Update/Design.md and use the historical panels and the October lock above. In Controlled, run Panels.py, then Decide.py. The second program stores masks and a local fingerprint record in panels_month. Only then run LinkMonth.py. A separate query checks the event links. The release includes MonthlyFlow.csv, MonthlyDecisions.csv, MonthlyGrades.csv, MonthlyPairs.csv, MonthlyScores.csv and SealMonth.json. The held-out panels, masks and other files remain private.
6. Intervals.py uses the historical event_{key}.parquet files in panels 85–87 alongside the original masks. The two grouped exports are Tails.csv and Matched.csv. Profiles.py uses the frozen October 2025 and 2026 panels and their first decision files to reconstruct bench_input. Repeat.py repeats the full fitting exercise and creates a separate copy of the pooled inputs to repeat the scale runs. Preserve the Validation and Original folders at the same level as Controlled. Start each repetition in a clean private copy. All public timing runs on fixed profiles are described in the parent README.

Use the original archive or keep line endings intact when reproducing local file fingerprints. The recorded locks carry no third-party certification.

The source masks, panel files and raw archives are not shipped. No published file includes a directory of personal identifiers or a lookup between a corporate identifier and a decision. The score window and the previously evaluated horizons are different.

## Post-analysis sensitivity checks

Run Tied.py with the same historical inputs as Intervals.py plus the grade s and bounds_{key}.parquet in panel 87 (columns Low and High, in input order). The code proposes one equal-value, equal-turnover exchange per eligible screen before reading the outcomes. It checks second-stage solutions against the archived lists.

After the locked monthly exercise, in a fresh working copy run Flex.py, then ScoreFlex.py. The scripts require the supplied Screening.py and Alternate.py. The first script makes temporary source copies in flex to vary the rounded seat count consistently. It reruns the proposal stage at each share, then the two allocation stages at each cap and price. It checks the locked allocation for the original setting before outcomes are used in ScoreFlex.py. The exercises are exploratory, and their design followed the original monthly results. The public exports are Ties.csv and Flex.csv. Never include the working subdirectories, private masks or input panels.

## Study records

The archived SHA-256 values in the following records identify the linked study files.

| Record under Evidence | Files used in the study |
| --- | --- |
| Update/SealMonth.json | [Monthly screening protocol](https://github.com/hiiiy-pm/corporate-insolvency-screening/blob/a540f30d2ea3e115b1524d9d9f77ff8d66d96e89/Evidence/Update/Design.md) |
| Extension/Lock.json | [26 April and 12 October protocol](https://github.com/hiiiy-pm/corporate-insolvency-screening/blob/a540f30d2ea3e115b1524d9d9f77ff8d66d96e89/Evidence/Controlled/Extension/Design.md) |
| Bilateral/Seal.json | [28 April protocol](https://github.com/hiiiy-pm/corporate-insolvency-screening/blob/a540f30d2ea3e115b1524d9d9f77ff8d66d96e89/Evidence/Controlled/Vintage/Design.md) and [panel construction](https://github.com/hiiiy-pm/corporate-insolvency-screening/blob/a540f30d2ea3e115b1524d9d9f77ff8d66d96e89/Evidence/Controlled/Vintage/Panels.py) |

[SHA256SUMS.txt](../../SHA256SUMS.txt) covers the distributed copies, which use descriptive study names and input paths.
