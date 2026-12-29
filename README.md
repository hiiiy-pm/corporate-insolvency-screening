# Exception budgets and reassignment in fixed-capacity corporate insolvency screening

**Yongye Huang and Zhining Wang**

This repository accompanies the manuscript by Huang and Wang. It provides the screening algorithms, grouped data, verification routines and reference results for decisions under separate approval and reassignment limits.

**To inspect the numbers without installing software**, download [the editable results workbook](Results/Reported_Tables.xlsx). It contains Tables 1–6 and S2, S3, S6, S8, S10, S11, S13, S15–S19. The six worksheets group the results by question. Each table identifies the relevant inputs in the [data collection](Data/Research_Data.json). The workbook is a reference output. The code reads the JSON independently.

**To reproduce the comparisons**, start in the directory that contains this README. The public files support verification from grouped evidence. Rebuilding the linked firm and employee histories requires the original sources.

## Reproduce the article tables

Use Python 3.10 or later. This command needs only the standard library.

```sh
python Code/Reproduce.py --tables-only --output Tables
```

Open `Tables/Tables.md` to read the comparisons or `Tables/Tables.json` to analyze them. Both files contain the six article tables and twelve appendix tables. Each table identifies its inputs. The run verifies data integrity, checks the resource limits and bills for 5,520 decisions across 184 screens, and reconciles the results with 480 policy totals. It also uses `Coincidence` to check agreement on the covered outcomes in Second.

Compare these entries with the reference workbook.

- **Table 4 on Reassignment.** All twelve reported minimum move counts meet the rounded rational lower bounds. The row for V at 693 approvals has a minimum of 1,261 moves.
- **Table 6 on Outcomes.** On Archive, Floor and Reopen each cover 1,034 openings, including 929 warnings more than 30 days ahead. Floor uses 19,890 moves and Reopen uses 19,898.
- **Table S18 on Outcomes.** On Second, the recorded rules each issue 88 early warnings. The ceilings for the lower order, both endpoints and unrestricted choice are 89, 90 and 92. The ceilings are retrospective bounds conditional on the recorded outcomes.

## Draw all figures or run additional checks

Use a virtual environment if desired. Install the packages once. The programs then run offline. The reference environment used Python 3.12.10 and the versions recorded in [requirements.txt](Code/requirements.txt).

```sh
python -m pip install -r Code/requirements.txt
python Code/Reproduce.py --output Reproduced
```

This writes both table files and 16 vector PDFs in `Reproduced/Figures`. Use a new or empty output directory on each run. An existing nonempty directory is protected. The renderer uses Arial when available, with Liberation Sans and DejaVu Sans as fallbacks. Other font or library versions can change spacing and PDF metadata.

To include the independent integer programs, conditional coverage checks, tie calculations and priority ceilings, run the following command. The extended checks take more time. Their diagnostics appear in the terminal. Keep assertions enabled by running Python without `-O`.

```sh
python Code/Reproduce.py --full --output Extended
```

For a single task run `python Code/Screening.py` with any combination of `--milp`, `--orders` and `--consensus`, or use `python Code/Figures.py --output Plots` for figures alone. The tables-only command never invokes a solver or fits a forecast.

## Files

| File | Role |
| --- | --- |
| [Reproduce.py](Code/Reproduce.py) | Reads the collection, validates totals, assembles the tables and calls the requested programs. |
| [Screening.py](Code/Screening.py) | Implements forecast fitting, resource allocation, reassignment, admission and priority rules. Includes checks of the reported bounds and reduced optimization instances. |
| [Figures.py](Code/Figures.py) | Renders the nine article figures and seven appendix figures from the released values and design specifications. |
| [Research_Data.json](Data/Research_Data.json) | Contains the 175 named datasets, cohort labels and 23 shares for Figure S1. |
| [Reported_Tables.xlsx](Results/Reported_Tables.xlsx) | Provides the reported comparisons in an editable workbook, including the underlying dataset names. |
| [requirements.txt](Code/requirements.txt) | Specifies third-party packages for the figures, decision rules and extended checks. |

Keep the `Code` and `Data` folders together. If a journal download puts all files in one directory, keep the Python files, requirements and JSON together and omit `Code/` from each command. The reader locates the data relative to the programs, independent of the working directory. No other files are required to run these commands.

## Trace the results

| Tables or figures | Inputs and operations |
| --- | --- |
| 1–3, S2 | Combine the cohort definitions with `Rankings`, `Targets` and `Resampling`. Check the approval bracket and the change in recall. The strict column uses zero discretion. The other implemented comparisons in Table 3 use the ten-percent budget. |
| 4–5, S3 | Read `Frontier`. Subtract the cap times the slope from the intercept using exact fractions. Round up and take the maximum with the direct requirement. Compare this lower bound with the supplied feasible move count. Compute net openings as gains less losses. |
| 6, S6, S8, S16 | Group `Issued` by cohort and policy, join the limits from `Scope` and compare with `ScopeTotals`. The scenario bill is 300 pence per approval plus 190 per move. The tariff is an assumption. |
| S10–S11 | Read fitted weights from `Estimates` and `Timing`. Compute the residual weight and changes in reported squared errors. |
| S13, S15, S17 | Recover gross gains from `ScopeProof`, sum `Warnings` across Legacy and Seasoned and recount `ChangedCases` strictly beyond each lead threshold. |
| S18–S19 | Sum the conditional ceilings in `OrderLimits` by cohort and compare the two conditional values in `CommonPrice`. Recompute the supporting bonus intervals from all pairwise intersections using rational arithmetic. |
| Figures 1–9 and S1–S7 | See the numbered functions in `Figures.py` and Table S24 in the online appendix. Figure 1 is schematic. Figure S1 uses stored probabilities. The integer calculation is in `Screening.tie_law`. |

The remaining appendix tables provide definitions, worked examples, source and timing information, or additional comparisons. The table command reconstructs the 18 tables listed above. Sections S1 and S10 of the online appendix give the broader evidence map.

## Read the data

The UTF-8 JSON contains 295,304 records across its 175 named datasets. These are grouped inputs, counts, contrasts and certificates. A firm may contribute to more than one dataset. Display the full catalogue, field names and notes with `python Code/Reproduce.py --catalog`.

In each dataset the values in each `records` array follow `fields` in order. `count` gives the number of records. `derived`, where present, describes arithmetic identities. Dates used for joins are string keys. Preserve the capitalization of field names and the order of records. Rational coefficients stored as text can be read with Python's `fractions.Fraction`. A JSON null denotes a missing or inapplicable value. For example, admission of the focal firm at zero admissions is infeasible.

To inspect a comparison interactively, start Python in the `Code` folder.

```python
from Screening import load_data, rows

data = load_data()
for row in rows(data, "ScopeTotals"):
    if row["Sample"] == "Archive" and row["Policy"] in ("Floor", "Reopen"):
        print(row["Policy"], row["Moves"], row["Events"], row["Early"])
```

The reader checks SHA-256 against the release value in `Screening.py` after normalizing CRLF to LF. Keep the supplied data unchanged. Use separate inputs for new applications.

## Scope and source records

The release supports reconstruction from grouped evidence. The reported fitted scores, resampling intervals, original support coefficients and reduced instances enter as inputs. For H, the grade and score counts suffice to reconstruct the frontier. For conditional objectives, verification begins with the reduced certificates. The observed workload comparisons apply to the specified samples and prices.

To protect firm and worker identities, the linked histories are excluded. Independent construction of the original cohorts, record linkage, fitting on the original observations and generation of the initial certificates require the source records and the selection rules in the article and Sections S2–S5. For new data, Section S10.1 specifies the training, evaluation and decision fields accepted by `fit_grades`, `graded_screen`, `screen_entry` and `screen_priorities`.

Primary sources include [BODACC notices](https://www.data.gouv.fr/datasets/bodacc), the [historical bulletin files](https://echanges.dila.gouv.fr/OPENDATA/BODACC/FluxHistorique/), [French financial statements](https://www.data.gouv.fr/datasets/donnees-financieres-detaillees-des-entreprises-format-parquet), [US Courts Table F-5A](https://www.uscourts.gov/data-table-numbers/f-5a), and the bank event logs from [2012](https://doi.org/10.4121/uuid:3926db30-f712-4394-aebc-75976070e91f) and [2017](https://doi.org/10.4121/uuid:5f3067df-f10b-45da-b98b-86ae4c7a310b). Consult the article for release dates and the online appendix for eligibility, timing, handoff definitions and secondary applications.

## Citation and version

Huang, Y., & Wang, Z. (2026). *Replication code and data for Exception budgets and reassignment in fixed-capacity corporate insolvency screening* (Version 1.0.0). GitHub. [Repository](https://github.com/hiiiy-pm/corporate-insolvency-screening)

The [citation metadata](CITATION.cff) identify both authors and the package version. When citing a specific analysis, include the commit identifier of the copy used. The manuscript identifies its corresponding revision in the data reference.
