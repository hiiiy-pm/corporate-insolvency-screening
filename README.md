# Exception budgets and timely reassignment in corporate insolvency screening

Yongye Huang, Xiaoyi Fan and Zhining Wang

This directory reproduces the article from grouped research records. The analysis uses integer grade profiles, policy counts, decision certificates, observed timing summaries and simulated release mechanisms. The public GitHub commit cited in the paper identifies the baseline. The files here also cover the later samples and the extensions to shared staffing and paired coverage.

## Run in a clean environment

Use 64-bit CPython 3.12 with assertions enabled. The reference run used Windows and Python 3.12.10. From the directory containing this README, activate a new virtual environment, then run

~~~text
python -m pip install -r requirements.txt
python -m pip check
python Reproduce.py --full --output Check
~~~

The output directory must be new. The driver validates checksums, copies the supplied evidence to a working directory and performs 24 steps. Keep the inputs intact. The full audit includes the extended solver checks, two independent algorithms for the probability bounds and an exhaustive check of small release problems. Omitting --full skips the older extended checks. Installation requires package access. Once installed, the standard analysis runs offline. Environment.txt contains the exact package versions from the verification run. The figures use Arial when available. Fonts and PDF metadata can vary across machines.

## Read the results

* Check/checks.json contains the exit status and elapsed time for each stage. Individual transcripts are in Check/logs. Check/OriginalChecks reconstructs the earlier release. Its workbook and table numbering refer only to that release.
* Check/Evidence/Bilateral/ArticleRelease.csv reconstructs Table 1. Filter share to 90 once. History contains 184 screens, including Later. April refers to a separate 14-group intake. The column both counts common rulings. The two exclusive columns are necessary for interpreting equal totals. Do not add the Later rows to History.
* Check/Evidence/Bilateral/ArticlePolicies.csv and ArticleTriggers.csv give Tables 2 and 3. The input-order assignment in Table 1 and the archived Minimum rule in Table 2 can select different equal-grade firms. They have the same grade objective and turnover.
* Check/Evidence/Bilateral/ArticleTie.csv and ArticleTieMass.csv give the exact conditional distribution of paired coverage under a common random order within screen, cell and grade. These are distributions of tie resolutions.
* Check/Evidence/Bilateral/ChannelSummary.csv gives the separate and shared staff calculations. Fixed and reselected costs on the common feasible set exclude screens on which one strategy misses the deadline. The last column gives the sum for all feasible reselected screens. A missing cost indicates infeasibility.
* Check/BilateralScenarios.csv contains the 2,592 paired release distributions. Check/Source contains all 27 vector figures. Results_Index.md maps figures and tables to their inputs. DataMap.csv lists every grouped CSV with its columns, row count and role.
* The independent intake uses IntakeGrades.csv for the 14 integer grade profiles. IntakeAudit.py recovers their decisions over all four capacities and three waits, without names or individual outcomes. ChannelPaired.csv supplies the linked outcomes in grouped form. ChannelBlocks.csv stores the multiplicities of the exchange groups used for the common-order calculations.

## What can be verified

The default inputs include the 175-dataset baseline, certificates, held-out grouped counts, benchmark records and machine-readable sources for the figures. Reproduce.py verifies the published results from these inputs. It reads the measured benchmark times and does not replace those times. For a fresh timing experiment use the procedure in Evidence/README.md on a disposable copy. The analysis codes in Evidence/Controlled describe upstream data processing. See Inputs.md for the source records, data requirements and dates that are needed to repeat the controlled record linkage.

The file SHA256SUMS.txt covers the research files, commands and documentation in this package. The baseline's own name and table numbers are retained under Evidence/Original to preserve its provenance. The article and online appendix are supplied separately.
