# When do price-supported assignments suffice for timely corporate insolvency screening?

Yongye Huang, Xiaoyi Fan and Zhining Wang

This research supplement contains grouped evidence, the simulation, numerical certificates and the later screenings, release experiments and matched solver trials. The [Original](Original/) directory contains the baseline code, data and reference tables. Run commands from the Evidence directory in a fresh working copy.

## Limits and certification

For S42 run Limits/Disclosure.py, Limits/Retention.py, Limits/EqualWork.py and Limits/Reserve.py after S41. They rebuild 18 CSVs, including the data for Figures S30, S31 and S36. See Limits/README.md for the disclosure and storage conventions.

For S41 run Limits/Protected.py, Limits/EdgeBench.py, Limits/Portfolio.py and Limits/Screen.py after S40. They write six, four, eight and two CSV files respectively. Limits/Pair.py draws Figures S28 and S29. At the package root CheckSeparation.py uses independent calculations.

After the S39 sequence run Limits/Classify.py, Limits/Matched.py and Limits/Euclid.py for S40. Their 17 CSV outputs feed the comparisons and Figures S25 and S26. From the package root, run python CheckFrontiers.py and python CheckComparisons.py for separate verification. See Limits/README.md for the input contracts.


S39 uses Limits/Compact.py, Limits/Selector.py and Limits/Guard.py, in that order after Limits/Tariff.py. These rebuild compact, selectors and guard. The figure script Pair.py uses their outputs for Figure S24, panel B of Figure S27 and panel A of Figure S29. Run CheckExtensions.py separately in the package root. These tests use grouped inputs or generated integer examples.

For S38 run Limits/Neighborhood.py, Limits/TransferProof.py and Limits/Tariff.py after the S37 scripts. These scripts generate the neighborhood, sharing and tariff directories under Limits. Use the root driver for a clean replay. CheckTransfer.py audits the results independently.

The four S37 calculations are Limits/Choices.py, Inherited.py, Joint.py and Charges.py. They compare the operating alternatives, audit the inherited records and compute optimal information costs. Run the root driver to generate dependencies in order. Run CheckLimits.py from the package root for independent checks. See Limits/README.md for assumptions and units.

Use Limits/README.md for Table 3, cost and release experiments, the constructed instances and replays on population Y. The timing experiment in Release uses separate stopping rules and clocks. Render.py builds all 59 figures after both series.

## Release, revision capacity and paired timing

For the supported full command, use the README one level above this directory. Individual steps below use a working copy of Evidence with the adjacent Source folder writable. Keep the original timing CSVs to reproduce the published comparisons. With Python 3.12 and the dependencies below, run from Evidence

~~~text
python Bilateral/Rescue.py
python Bilateral/Dual.py --detail all_scenarios.csv
python Bilateral/Deletion.py
python Bilateral/Transfer.py
python Bilateral/CapacityAudit.py
python Bilateral/CheckRelease.py
python Bilateral/IntakeAudit.py
python Bilateral/ArticleTables.py
python Comparisons/CapacityAudit.py
python Comparisons/ScreenAudit.py
python Comparisons/CostAudit.py
python Comparisons/CheckOptima.py
python Comparisons/Summaries.py
python Comparisons/Runtime.py
python Comparisons/PriceCheck.py
python Release/Run.py
python Render.py
~~~

Rescue.py builds all 184 profiles from PrimaryGroups, TargetGrades and IntakeScores and reproduces 2,208 resource tests plus 1,500 small direct enumerations. LeadFit.csv gives empirical survival counts conditional on a timely opening inside and outside the schedule, through October 2024. Capacity.csv contains the frozen and reoptimized minimal extra approval requirements for prompt issue. The lag column indexes an alternative in which waiting is allowed. The immediate values repeat for each of the three waits. Take just one lag for prompt totals. Share is the percentage of the benchmark revision load that can clear immediately.

FieldCost.csv holds 360 additional scenario outcomes over 16 later historical screens and 14 April vintage groups. The immediate columns use an explicitly fixed grade tie order. ResourceTies.csv reports the sensitivity when equal scores at the optimal turnover can be resolved in either direction. This is a separate operational experiment from the pre-linkage list comparison. It uses known historical outcomes only to evaluate selections and compute tie extrema. All operational constraints and grade decay are hypothetical. No measured approval history is assumed.

Dual.py recomputes the 2,592 distributions and 576 endpoint checks. Its optional detail export is not required by other scripts. Cases, GapBounds and DualMC give selected examples, LP checks and independently sampled paths. Deletion.py runs the nine designs and 1,080 additional LP endpoint checks. Uniform audit means a uniformly permuted sequence. Activity in RepeatClock.csv concerns two successive actions within an application. Observed=1 restricts to pairs with both endpoints recorded. Transfer.py checks the historical counts, the holdout comparisons, the conditional transfer calculation and the multicategory scores. CheckRelease.py verifies the numerical headlines, including objective consistency in the two interleaved runs.

VintageFlow and VintageCheck describe exclusions and screens. In Vintage.csv sum within one policy only. PrimaryPairs.csv contains five policies. AllPairs.csv and DailyPairs.csv reuse outcomes across comparisons. Look at both the specified Closed versus Reopen test and the number of distinct underlying warnings. The checksums in Seal.json are local records of the original run, not public preregistration. Keep them separate from checksums generated by a new controlled run. RepeatPipeline, RepeatRace and RepeatScale are reruns. Timing varies by computer, software and concurrent load. Source files for the race and operational tests are in Extension and Controlled.

### Controlled regeneration

The grouped package excludes firm records, individual outcomes and decision masks. Use a private copy of the complete Evidence directory. Follow [Controlled/README.md](Controlled/README.md) for the monthly screens and [Controlled/Extension/README.md](Controlled/Extension/README.md) for the 26 April and 12 October intakes. Controlled/Historical.py and Controlled/Calibrate.py take the prepared archive, historical panel root, Evidence directory and Bilateral output directory. Controlled/PairedLog.py takes the 2012 and 2017 4TU XES gzip files in that order.

For the 28 April 2026 study, set PANEL_ROOT to the prepared Evidence/Controlled directory, HISTORY to the historical panel root and GROUPED to the absolute path of the working Evidence/Bilateral directory. Add Evidence/Original/Code to PYTHONPATH. Under PANEL_ROOT, keep the 18 monthly training and decision panels in panels_month and the six April and six October intake panels in Extension/panels_month. The late court notices are in court.parquet.

From Evidence/Controlled/Vintage, run Panels.py and then Decide.py. SealMonth.json is generated next to the private panels. Copy its dictionary to the working Bilateral/Seal.json, adding diagnostics as the SHA-256 hex digest of the working Checks.md bytes and diagnostic_utc as the local UTC time of the check. Do not overwrite the archival seal. Run Join.py, then FieldCost.py for the secondary resource comparisons. Changing the Parquet libraries can change file checksums. No firm-level data should be placed in the distribution directory.

Render.py rebuilds 59 vector PDFs using the archived plotting routines and the Decision, Comparisons, Release and Limits modules. The article contains 11 figures and the supplements contain 48. See ../Results_Index.md.


## Historical comparisons

The checks below use Extension. Run from Evidence in a fresh copy. Install the package-level requirements file before these steps. The simulations were run with Python 3.12, NumPy, SciPy and pandas. Numerical checks require assertions. Public commands do not fetch or process identifiable records.

~~~text
python Extension/review.py
python Extension/extra.py
python Extension/math_probe.py
python Extension/Heterogeneity.py
python Extension/Observed.py
python Extension/Performance.py
python Comparisons/CapacityAudit.py
python Comparisons/ScreenAudit.py
python Comparisons/CostAudit.py
python Comparisons/CheckOptima.py
python Comparisons/Summaries.py
python Comparisons/Runtime.py
python Comparisons/PriceCheck.py
python Release/Run.py
python Render.py
~~~

* The first check compares held counts with paired masks aggregated by screen in history_checks.csv. It reconstructs the dated differences, omission tests and mean bounds, and independently checks the release recursion by Fourier inversion. Files times.csv and medians33.csv describe the earlier timing series only. Extra checks compare integer input signatures and solve the sharp bounds independently. The small-instance tests in math_probe.py use enumerated feasible sets.
* Heterogeneity.py produces Hetero.csv (1,080 paired distributions summarized by their moments and signs), Envelope.csv (180 probability boxes), NormalMass.csv, NormalRates.csv and IndependentMC.csv. The delta parameter subtracts from .20 for smaller workloads and adds to .20 for larger ones. Shared = 1 uses a single uniform variate on a date. All rates are scenario inputs. The average is over 72 proposals, including those that would revert to fallback in a stressed state. The deadline sweep uses the original lists without refitting.
* CourtLag.csv counts first eligible publications within 60 days by judgment year, month, weekday and lag. Observed.py uses the earlier year to forecast the later year and checks same-day pairs in Pairs2012.csv and Pairs2017.csv. The task logs measure time to first start. These checks do not supply French supervisor approval times.
* LaterFlow.csv gives exclusions, including the empty repeat intake R. Lock.json contains local checksums, not an external registration. A is the April 26 test. O is the October 12 intake. The tests freeze a total of 360 lists before outcome linkage. In Later.csv select sample = all for the primary analysis. Other filters out members of the scheduled October test after the fact. Available and hit use the strict lead requirement, whereas events and covered allow any positive lead. LaterPairs.csv gives the changed positions and gains and losses. LaterFlex.csv gives the exploratory resource grid, with tier and price as in Update/Flex.csv. Count the 27 settings after aggregating each intake over six groups. Repeated settings reuse the same outcomes.
* Interleaved.csv is the timing source for the earlier solver comparison and Appendix S18. The 396 trials cover four methods, 33 distinct integer problems and three blocks. A status of 0 certifies optimality, 1 is an early stop and 9 a cutoff. Performance.py charges 15 seconds for every uncertified trial. The peak column in BySolver.csv gives the maximum observed peak working set in MiB. Pipeline.csv supplies the repeated full fits in Figure G.2. ScaleRepeat.csv contains the repeated pooled searches.
* The 59 vector figures are generated from numerical records by Render.py.

To check the eight unmatched optima from the recorded trials, install OR-Tools and run the audit in a fresh copy. Repeating the timed trials overwrites Interleaved.csv and may change the subset without a completed comparator. Use a separate working copy for new timings.

~~~text
python -m pip install ortools==9.15.6755
python Extension/Audit33.py
python Extension/Race33.py --run
python Extension/Performance.py
~~~

## Earlier grouped calculations


Use Python 3.12. Install the packages in ../requirements.txt. The historical table reconstruction works with the standard library. Keep Python assertions enabled. A complete archive check can take several minutes.

```text
python -m pip install -r ../requirements.txt
python Original/Code/Reproduce.py --full --output OriginalChecks
python Replay.py
python proof/verify.py
python Validation/Check.py
python Validation/Opportunity.py
python Update/Delay.py
python Update/Verify.py
python Comparisons/CapacityAudit.py
python Comparisons/ScreenAudit.py
python Comparisons/CostAudit.py
python Comparisons/CheckOptima.py
python Comparisons/Summaries.py
python Comparisons/Runtime.py
python Comparisons/PriceCheck.py
python Release/Run.py
python Render.py
```

Choose a new output directory for each OriginalChecks run. OriginalChecks uses the table numbers in the baseline workbook. Render.py creates the article figures in the adjacent Source directory. To rerun the 24 pooled searches, use a copy of the folder and run `python Validation/Scale.py`. This writes new timings and uses up to two worker processes. Do not expect wall times to match on a different machine.

| Research question | Evidence and reproduction |
| --- | --- |
| Historical policy performance | Original/Data/Research_Data.json, Policy_totals.csv and Calendar.csv cover 184 screens on 31 dates. Results_Index.md in the package root lists the tables. |
| Disruption scenarios | Replay.py constructs Scenarios.csv, Probability_mass.csv, Delay_response.csv, Capacity_only.csv and Monte_Carlo.csv. The 108 settings have three contrasts per setting. Eighteen checks use 100,000 paths each. |
| Exclusion and perturbation | See proof/README.md. The verifier independently checks the lower and upper certificates for 14 radii. Feasible_example.csv is the corrected 30-firm example. Sensitivity.csv contains conservative bounds. |
| Delayed publication | Validation/VisibilityCounts.csv contains grouped first rulings by date, lead and publication delay. VisibilityScores.csv reports three models. Relink.csv covers the 126 historical amendment screens. Mature.csv covers the last 24. |
| Workflow data | Validation/BPI2012 and BPI2017 contain daily aggregates and duration histograms. WorkflowProtocol.md and WorkflowAddendum.md distinguish the original measurement check from the exploratory second release. |
| Later calendar test | Validation/Protocol.md, Freeze.json, NewDate.csv, NewPairs.csv and NewLeads.csv contain the local design, decision hashes and outcome counts. OpportunityCells.csv permits recomputation of individual and joint reach. The main readout covers days 31–60 with publication through 26 December 2026. |
| Timing and feasibility | Validation/Benchmarks.csv stores all 36 full runs. BenchmarkAlignment.csv checks 180 earlier lists. Scaling.csv records 24 additional two-stage runs. The Scale input tables count profiles by cell, decision weights and reference indicators. They contain no corporate identifier or outcome. |
| Unequal delays | Update/Tails.csv records counts with lead strictly greater than 30 plus each delay. Matched.csv gives paired list differences. Normal.csv, Conditional.csv, RandomDelay.csv and Risk.csv cover deterministic and stochastic delays. ChecksMC.csv contains 20 checks of 100,000 paths. The break-even probability is a conditional scenario, not an estimate of a release delay. |
| Three monthly intakes | Update/Design.md and SealMonth.json record the design and local lock. MonthlyFlow.csv, MonthlyGrades.csv, MonthlyDecisions.csv, MonthlyScores.csv and MonthlyPairs.csv describe 18 screens with 30 policies each. Month 8, 9 or 10 is the screening month. The first eligible opening must be on days 1–60 and published by day 77. Only days 31–60 count towards timely coverage. |
| Earlier comparison retained for reproduction | Update/bench_input includes grouped cell, grade, value and multiplicity profiles plus spec.json. Suffix a denotes the regular cap, b the floor. Jitter perturbs the a values. Solvers.csv and SolversCP.csv report the 432 trials. Audit.csv covers the eight problems without a completed alternative. RepeatPipeline.csv and RepeatScale.csv store repeat measurements of the full runs and the pooled tests. |

## Exploratory sensitivity

These calculations followed the main test. Update/Ties.csv checks one-seat alternatives to Closed on the historical screens. Use the found indicator before reading fields for the second solve. For found = 0 the two entry counts refer to the recorded list and the zero comparison fields are placeholders. No alternative was evaluated on those rows. A successful comparison holds the first-stage objective and turnover fixed. The test does not enumerate larger exchanges.

Update/Flex.csv reports 18 screens per setting. The pct field gives the share of firms considered for review. The approval cap d at tier 0, 1 or 2 is the minimum, the rounded-down midpoint or the direct-repair count. Price 0, 1 or 2 multiplies the move charge at that share for both final searches. Each share has its own set of 24 proposals. The 10 percent, tier 0, price 1 row for each screen is the locked reference. The other settings are exploratory and use the same firms and observed rulings. Extension/Additional.py combines these contrasts with the two further tests in Figure S11. Controlled/README.md describes refits. All records count screens or grouped profiles.

## Archived solver runs for the earlier design

Install OR-Tools for CP-SAT only. Run in a fresh copy, from Evidence. Allow several minutes for the 432 trials. Use a machine with at least four available workers to reproduce the run arrangement. Recorded timings depend on processor, concurrent load, library builds and the operating system.

~~~text
python -m pip install ortools==9.15.6755
python Update/Audit.py
python Update/Race.py --run
python Update/Race.py --cp
~~~

Audit.py recomputes Audit.csv from the archived runs. It uses the same bounding argument as Core and a separate CP-SAT process for the remaining strict-improvement problem. The two timing commands write Rerun.csv and RerunCP.csv separately. Status 0 indicates an optimal completion, 1 an early stop without a solution in the recorded CP-SAT trials, and 9 the external 15-second cutoff. An empty field indicates an unreported quantity. Input loading and imports are outside the timed interval. Net value and move counts together determine the integer objective. A tie does not establish equality of individual decisions. For the reference environment we used Python 3.12, SciPy 1.18.1 and OR-Tools 9.15.6755. The package requirements in ../requirements.txt include the original solver dependencies.

The monthly analysis uses a separate local lock after the original October analysis. The intakes exclude firms used in the earlier evaluation, the October extension and, by checked disjointness, the corresponding training data. The clock is retrospective. The three months may share shocks. Verify.py checks grouped totals, grading certificates, program fingerprints, delays, solver outputs and repeat records. Screening histories and masks are required to check the corresponding individual assignments and disjointness.

## External inputs and limits

The dated shard checksums are in Controlled/ArchiveIndex.csv. Resolve the listed basenames within the authorized archive and give the corresponding relative paths in PANEL_ROOT/Index.csv. The French sources are the [BODACC dataset](https://www.data.gouv.fr/datasets/bodacc) and [DILA archives](https://echanges.dila.gouv.fr/OPENDATA/BODACC/). The extension records the XML checksums in Validation/registry.csv and Validation/court.csv. Linked French histories, identifiers and case-level workflow records are excluded to limit reidentification. The public files support grouped checks. Re-estimating the forecasts, reconstructing a company history and verifying the overlap of firms require the original panels. Controlled/README.md explains the separation.

The workflow logs are the [BPI Challenge 2012](https://doi.org/10.4121/uuid:3926db30-f712-4394-aebc-75976070e91f) and [BPI Challenge 2017](https://doi.org/10.4121/uuid:5f3067df-f10b-45da-b98b-86ae4c7a310b) releases by B. van Dongen. Obtain the original compressed XES files from 4TU.ResearchData. Pass the corresponding file, Delay_response.csv and the release year to Validation/Workflow.py. The 2017 schedules had no missed starts by 24 hours in the selected periods, so no transition matrix was estimable. The 2012 analysis concerns waiting in Dutch applications. Neither release measures French staffing.

The October screen is a retrospective time extension with a local pre-linkage lock. It has shorter follow-up than the historical exercise. A full six-month assessment requires reporting through 10 June 2027. Timing data describe the recorded machine and execution conditions. The stored results are for research use.

For the two release corollaries, the complete numerical frontier, additional dates and matched timing tests see Release/README.md. Release/tables/ConstructionTime.csv gives the earlier three-trial comparison. Table 3 uses Limits/search/SearchTimes.csv with nine trials per screen.
