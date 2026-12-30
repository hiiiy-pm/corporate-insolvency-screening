# When do price-supported assignments suffice for timely corporate insolvency screening?

Yongye Huang, Xiaoyi Fan and Zhining Wang

Reproduce the paper’s tables and figures from the grouped data in this repository. The main run works offline after installation and needs no individual firm records.

## Quick Start

Download or clone the repository. Open a terminal in the folder containing `Reproduce.py` and activate a clean **64-bit Python 3.12** environment. Keep Python assertions enabled and choose an output folder that does not yet exist.

~~~sh
python -m pip install -r requirements.txt
python -m pip check
python Reproduce.py --full --output ../ReproducedResults
~~~

**Check for success.** The full run completes 99 stages. The last lines should include both messages below.

~~~text
Verified 418 grouped and benchmark tables. All 59 figure files present.
Paired cost verification across 57,421 ceilings passed.
~~~

Open `../ReproducedResults/Source/` for the figures or use the [results index](Results_Index.md) to locate a specific table. If a stage fails, open the log named in the error message. For a repeat run, give `--output` a fresh folder name.

## Independent Verification

**Optional.** The 41 checks below run separately from `Reproduce.py --full`. Choose the relevant appendix section and run any command from the repository folder. Each check uses the supplied evidence, so you can run it before or after the main analysis.

<details>
<summary><strong>S36–S40 · Certificates, costs and search · 7 checks</strong></summary>

~~~sh
python CheckCertificates.py
python CheckProposals.py
python CheckLimits.py
python CheckTransfer.py
python CheckExtensions.py
python CheckFrontiers.py
python CheckComparisons.py
~~~

- **S36.** `CheckCertificates.py` verifies the seven-response result in Y. `CheckProposals.py` removes the Reselect proposal across the scarcity allowances.
- **S37.** `CheckLimits.py` recomputes the joint minima and weighted costs, checks the thresholds across binding capacities and verifies the inherited proof records.
- **S38.** `CheckTransfer.py` checks 12,880 weighted optima with a separate interval recursion, covers individual proof and list requirements in 30,664 short cases and tests both fixed charges.
- **S39.** `CheckExtensions.py` enumerates 178,104 cost suffixes at the two allowances and checks the query counterexamples, graded threshold family and minimax ratios.
- **S40.** `CheckFrontiers.py` solves the small backward-proof problems and repeats the search. `CheckComparisons.py` verifies cost, window, residual and handover totals from disaggregated tables.

</details>

<details>
<summary><strong>S41–S46 · Disclosure, retention and price precision · 9 checks</strong></summary>

~~~sh
python CheckSeparation.py
python CheckDisclosure.py
python CheckRetention.py
python CheckMenus.py
python CheckDyadic.py
python CheckFibonacci.py
python CheckPrecision.py
python CheckProbes.py
python CheckAccess.py
~~~

- **S41.** `CheckSeparation.py` verifies the two protected families, neighbouring starts, prior filter, retention choice, local menus and timing summaries.
- **S42.** `CheckDisclosure.py` tests the parameter regions and maximum-score replies. `CheckRetention.py` checks retained information and query costs. `CheckMenus.py` verifies the smallest set of extra assignments under changing prices.
- **S43–S44.** For the lower bounds in Theorems 12 and 13, `CheckDyadic.py` compares disclosures and checks compulsory point pairs. `CheckFibonacci.py` checks the single revision limit and price bands using integer identities and solves a shortest path problem for each tolerance test.
- **S45.** `CheckPrecision.py` compares the costs of prepared menus for the 198 screens. `CheckProbes.py` separately prices the lists returned by successful point queries and measures the effect of providing the list at the stopping budget. It prints the results without creating files. Price tables express amounts in pence.
- **S46.** `CheckAccess.py` prices the adaptive choice, initial archive and alternative proof services. The time to reconstruct protected initial proof trees is unavailable. Communication and storage charges are scenario assumptions.
- **S47.** Secondary comparisons use the same firms. S43–S44 provide mathematical examples. S45–S46 vary the decision conditions on existing samples.

</details>

<details>
<summary><strong>S48–S55 · Reserves, procurement and budget limits · 11 checks</strong></summary>

~~~sh
python CheckPenny.py
python CheckSlots.py
python CheckFair.py
python CheckProcure.py
python CheckPooling.py
python CheckGeometry.py
python CheckGrid.py
python CheckCeilings.py
python CheckFifth.py
python CheckStrip.py
python CheckPortable.py
~~~

The calculations use grouped curves in `Evidence/Release/tables/` and the same starts as the retention study. The paper counts values at ties unless it explicitly asks for the earliest minimizer. Capacity settings, reserve sizes, retention patterns and tariffs are repeated decisions on shared observations. The paths below are relative to `Evidence/Limits/`.

- **S48–S49.** `CheckPenny.py` tests the whole-penny price bound for consecutive positions. `CheckSlots.py` checks losses by interval reachability and enumeration in `slots/Summary.csv` and `slots/Examples.csv`. The reserve comparison uses every real allowance from zero to ten pounds.
- **S50.** `CheckFair.py` uses interval packings to certify the weighted offline minima in `fair/Summary.csv` and `fair/Pairs.csv`. Charge each policy its own queries at each price. The five-candidate results are in `access/`. The eight-candidate comparison includes the rules in S38 and S39.
- **S51.** `CheckProcure.py` enumerates small query sets and recomputes the costs in `procure/Costs.csv` on every eligible edge. Keep these local bills separate from full-window audits. `CheckPooling.py` checks shared purchases across capacities of a single edge. To save the results, run `python CheckPooling.py ../Shared.csv` with a fresh output path.
- **S52.** The appendix provides the numerical constructions for Proposition 2 and Theorem 5 and the eight-slot example for Theorem 8.
- S53. `CheckGeometry.py` rebuilds the clipped hulls, verifies the Pell examples and certifies filtered choices without importing a portfolio solver. `CheckGrid.py` recomputes all 6,006 penny bounds from reverse hulls. The price filter uses the continuous range even in the comparison on the integer grid.
- S54. `CheckCeilings.py` tests two separate samples of windows. `CheckFifth.py` verifies the additional pair suggested by the data and the post hoc construction grid. `CheckStrip.py` compares the endpoint reduction to the released answers and enumerates all paid singles and pairs on the 250 designed intervals. The 19-pair limit applies only within one rounded edge, with two places, the stated rates and the original supplemented menu. Save the scaling output with `python CheckStrip.py > ../StripResults.txt`.
- S55. `CheckPortable.py` recomputes procurement costs, including partial proof reuse and the narrower range of evidence prices. Charge units are point replies. Neither the slopes used by the reviewer nor the fees are observed procurement terms.
- S56 expands the calculations for Theorems 1, 2, 4 and 10–13, Lemma 1 and Propositions 1 and 7. The proofs are in the article.

</details>

<details>
<summary><strong>S57–S62 · Price grids, list pairs and witnesses · 6 checks</strong></summary>

~~~sh
python CheckOptimalGrid.py
python CheckLogPairs.py
python CheckFour.py
python CheckAnchor.py
python CheckDirectWitness.py
python CheckJointAudit.py
~~~

- S57 and Figure 9. `CheckOptimalGrid.py` checks upper and lower bounds, the continuous family, all price states, tie-broken grid winners, arbitrary choices and the French capacity comparison. A geometric walk filters at continuous prices only if specified. A grid prefix uses winners at integer prices, with ties toward smaller budgets. The counts in optimum/States.csv are arithmetic states, not firms or sampled screens.
- S58. `CheckLogPairs.py` checks search from the endpoints alone, the separate designs, the additional rate settings and long edges. The complete rule first identifies the forced endpoint when applicable, discards dominated second choices and bisects. At the stated prices it needs at most five pair evaluations in addition to the endpoint calculations. The long-edge benchmark excludes purchasing proofs or producing executable lists.
- S59. `CheckFour.py` checks the certificates and the minimum number of witnesses for a given two-place choice. It includes both order sharing and proof transfer. The four-list upper and lower bounds refer to the stated verification rule on a single edge with positive optimal loss. Five main windows span multiple edges and are costed separately.
- S60. `CheckAnchor.py` checks the sharp integer spread, one-pool calculation, exact and truncated searches, timing inputs and transfer comparisons. The later period and intake separate screens within the French reconstruction. The transfer and threshold rows use the same 1,473 constructed windows with different rates. Do not add them to the French observations.
- S61. `CheckDirectWitness.py` tests each proposed certificate against alternative pairs and verifies the choice between tied optima. The verification service requires actual feasible lists to rule out rivals. Temporary witnesses do not consume execution places. The algorithm counts point replies separately from its arithmetic and excludes the cost of acquiring the original edge.
- S62. `CheckJointAudit.py` checks partial sharing, sensitivity to the screen, the 430-firm example and full-frontier prices. The five main requests span multiple edges. `Global.csv` contains a feasible order and a matching set of interval marks at each fee. Exact heights and sufficient certification are different targets. The 455 within-edge requests form a separate comparison. The independent script also checks the paired changes of rate, near-main capacity band, the exception at budget 29 and what a paid price that excludes ties can prove.

</details>

<details>
<summary><strong>S63–S69 · Stopping rules, shared evidence and search · 8 checks</strong></summary>

~~~sh
python CheckSpan.py
python CheckStop.py
python CheckPoolAudit.py
python CheckBand.py
python CheckNear.py
python CheckEarly.py
python CheckPathAudit.py
python CheckAblateNear.py
~~~

- S63 and Theorems 15–16. `CheckSpan.py` prices the boundary constructions under probability protection, checks the effect of a free supplement and verifies the partners and witness counts directly on expanded clips. The length is the number of steps U − x. Only the rate endpoints and the move cost must be integers. The rate itself varies continuously.
- S64. `CheckStop.py` reconstructs the records, checks all stopping margins and reprices the same French windows. Counts of misses among windows with a third record are conditional on a tariff.
- S65. `CheckPoolAudit.py` verifies the pooled orders, proof rights, selected global rates, lower bounds and the three comparison scopes. It uses `CheckJointAudit.py` for the two-sided rival test. All 59,004 main windows and the 93,736 single-edge windows are distinct designs on the grouped data. Neither count is a sample size for statistical inference.
- S66 and Theorem 15. `CheckBand.py` rebuilds the eligible windows and compares the threshold with slope and cost tests. It enumerates all admissible pairs and singletons on every additional window at every relevant integer upper endpoint. Prices inside each interval are real.
- S66 and Figure 10B. `CheckNear.py` retains the two-step neighborhood of S58. The French row reuses 93,736 windows under 18 tariffs. The two smaller constructed samples use the same 1,473 windows at different prices. The final comparison selects the best of Near, Inward and Two by loss, with selection free.
- S67 and Figure 11B. `CheckEarly.py` reconstructs purchases and the independent packing lower bound. It checks both tie rules, the stopping decisions and the screen-specific breakpoints for buying support information. A proof fee applies to each rate. An authentication fee applies once per screen if bought. Run the check at the package root.
- S68, Theorem 17 and Figure 11A. `CheckPathAudit.py` recomputes the rate sets, disjoint point packings, all label inequalities and the restart decisions. It includes the constructed examples and the scale check. Execution lists remain fixed.
- S69 and Figure 10A. `CheckAblateNear.py` verifies all seven combinations of the three proposal sets and their score counts. The French tariffs reuse the same windows.

</details>

<details>
<summary><strong>Additional experiments · Section 6.7 and S68</strong></summary>

These five programs are separate from the main run and the 41 checks above. Run them from the same repository folder.

~~~sh
python -B StressPath.py
python -B PrefixAudit.py
python -B SparseAudit.py
python -B GapAudit.py
python EmbeddedAudit.py
~~~

**Shortest paths and shared costs**

`StressPath.py` compares the solver with an exhaustive set-cover recursion at four fees on 1,500 seeded small frontiers. It also checks two adjacent edges in S68, where the fractional packing bound is 3 and the least cost is 4, and complementary purchases on three edges. `PrefixAudit.py` tests 3,192 bills under the empirical prefix condition and reports both shared and separate point costs.

**Which purchases can be priced on one axis?**

`SparseAudit.py` constructs the unit penalties in Proposition 10 without the path table. It uses `PrefixAudit.py` for the grouped inputs and rate cells, and `EmbeddedAudit.py` for the probability witness. A constructed screen of 950 firms needs one execution list at ceilings 3 and 24. With a rate fee of three, point sharing costs six units against seven under separate charges. The script tests seven fees per disclosure. It also checks 15,936 rate subsets for the 1,070-firm screen across 211 pools and two disclosure rules.

`GapAudit.py` uses the point costs on consecutive arcs to test whether nonnegative interval penalties preserve every subset cost on the full maximal menu. On the S68.5 three-edge example it checks 808 subsets across 130 pairs of prescribed thresholds. Only (48,45) and (49,45) have a negative coefficient. Each pair makes purchasing both outer rates profitable at fee 5/4 even though neither purchase pays alone. These are tests of given evidence requirements, separate from the thresholds implied by the screening decisions.

Both scripts compute point costs on 7,584 subsets over 798 French inputs and compare all 3,192 bills with the supplied orders. Counts include empty subsets and repeated menus across scopes and disclosures. The calculations fix execution lists and compulsory witnesses. The certificate interpretation requires the feasibility and rival checks described in S62, S65 and S68.5.

**Table S150 and the example in Section 6.7**

`EmbeddedAudit.py` constructs six populations using only the Python standard library. It reads no files and uses no French records.

The program builds the probability witnesses, ranks the entrants and derives the archived lists and evidence thresholds. It tests the largest ceiling alone and all supported ceilings together. For 1,060 firms it checks every subset of the four maximal rate sets. Under point disclosure either greedy order costs three units. A retry costs four, so the buyer keeps the original order. A path of cost two meets a packing lower bound of two. Free verification of price support reduces the greedy bill to two at the same optimum.

Section S68.8 uses a different frontier with 1,070 firms. Starting from ceiling 22, add up to two of the 20 unsupported ceilings. All 211 pools, including 207 distinct sets of compulsory budgets, are evaluated under each disclosure rule. The script compares a scan of rate intervals, the shortest path and enumeration of every rate subset. At unit fees the interval scan attains every optimum. The greedy procedure uses a packing lower bound to decide whether to retry. Even with the alternate tie rule, it misses three optima under each disclosure. For extra ceilings 3 and 18, they spend six units including the three compulsory purchases. The minimum is five. The program also checks the fee regions for that example. Verifying that the stored records are supported does not certify that the archive is complete.

</details>

<details>
<summary><strong>Optional timing experiments</strong></summary>

The main run uses recorded benchmark times. For fresh measurements, run the relevant command below in a separate working copy. These commands print the new results. Leave the archived measurements unchanged.

~~~sh
python TimeRules.py
python TimeEdges.py
python TimeEqual.py
python TimeReserve.py
python Evidence/Limits/LogPairs.py --timing
python Evidence/Limits/Anchor.py --timing
python Evidence/Limits/Stop.py --timing
~~~

- `RuleTimes.txt`, `EdgeTimes.txt` and `EqualTimes.txt` contain machine-specific measurements. The experiment excludes external request delays and private assignment generation.
- `ReserveTimes.txt` records six passes of the two-place selection calculation. Timing excludes finding supported positions, issuing lists and buying evidence.
- `LogPairTimes.txt` includes all rotations and median milliseconds. `AnchorTimes.txt` and `StopTimes.txt` record six cyclic orders. Compare runtimes within a matched run because hardware and load affect the measurements.

</details>

## Data and Results

All output paths below start in `../ReproducedResults/`. The [results index](Results_Index.md) maps the article and appendix to the corresponding inputs and scripts.

| What to inspect | Where to look |
| --- | --- |
| Stage status and elapsed time | `checks.json` and `logs/` |
| All 59 vector figures | `Source/Figure_*.pdf` |
| Table 1 | `Evidence/Comparisons/Data/Capacity.csv`, historical screens |
| Table 2 | `Evidence/Comparisons/Data/Summary.csv`, historical screens in input order |
| Table 3 | `Evidence/Limits/search/SearchTimes.csv`, historical screens |
| Table 4 | `Evidence/Limits/compact/Summary.csv` and `Bounds.csv`, original grades |
| Baseline calculations | `OriginalChecks/`, corresponding to [the reported tables](Evidence/Original/Results/Reported_Tables.xlsx) |
| 2,592 paired release distributions | `BilateralScenarios.csv` |

**Data access.** [Inputs](Inputs.md) describes the source records and study dates. The [data map](DataMap.csv) lists the columns, row counts and roles of the 538 CSV files in `Evidence/`. The grouped data support the published comparisons. Reconstructing individual histories, refitting the original models or verifying the source of the fine-probability coefficients requires controlled records.

<details>
<summary><strong>Run options, data sources and interpretation</strong></summary>

**Environment and run options**

- The reference environment used 64-bit CPython 3.12.10 on Windows. See [requirements](requirements.txt), the [reference environment](Environment.txt) and the [file checksums](SHA256SUMS.txt). Keep assertions enabled by running Python without `-O`. The figures use Arial when available. Fonts and PDF metadata can vary across machines.
- The driver works on copies of the supplied data. The full run includes extended solver checks, two algorithms for the probability bounds and an exhaustive check of small release problems. `PriceCheck.py` verifies the approval formula on 19,530 abstract sequences.
- Omitting `--full` skips the extended checks. Adding `--parallel` to the full command overlaps the baseline calculations with the remaining stages. It changes scheduling and elapsed times.

**Reading the evidence**

The package includes the 175-dataset baseline, grouped grade profiles, policy counts, decision certificates, timing records and simulated release mechanisms. The paths below start in `Evidence/`.

- [Decision models](Evidence/Decision/README.md) covers `Model.py`, `Forecast.py` and `Tables.py`. These programs verify the lower hull, rounded crossing, capacity sensitivity, shared workloads and coverage joins. They reconstruct dated logistic fits and decisions for seven scores from grouped moments.
- [Policy comparisons](Evidence/Comparisons/README.md) covers six decision rules, score floors, cost experiments, integer verification and the controlled reconstruction of `Outcomes.csv`. The 16 later screens are a subset of the historical sample. The April intake contains 14 separate screens. `Decision/Release.csv` verifies Keep and Exact.
- [Release experiments](Evidence/Release/README.md) covers S31, the limits of verification from grouped inputs and the controlled commands. [Budget and pricing experiments](Evidence/Limits/README.md) covers S32–S69. See [the evidence guide](Evidence/README.md) for the individual stages.
- For S30, `Bilateral/ArticlePolicies.csv` and `Bilateral/ArticleTriggers.csv` document the fixed-budget extension. `ArticleTie.csv` and `ArticleTieMass.csv` give the conditional distribution of paired coverage under a common random order within screen, cell and grade.
- `Bilateral/ChannelSummary.csv` compares shared and separate staff. Common feasible costs exclude screens on which either strategy misses the deadline. The last column includes all feasible reselected screens. A missing cost indicates infeasibility.
- `Bilateral/IntakeGrades.csv` contains 14 integer grade profiles. `IntakeAudit.py` recovers decisions under four capacities and three waits. `ChannelPaired.csv` contains grouped outcomes and `ChannelBlocks.csv` records exchange-group multiplicities.

**Theory and numerical examples**

The article contains the proofs of all 17 theorems, ten propositions, four corollaries and two lemmas. Use the following calculations to reproduce examples and check the ranges of the bounds.

* For Proposition 2 and Theorem 5, S52 gives the two probability constructions and the numerical bounds in the reduction. S34 and Figure 7 compare releases under identical price records.
* For Lemma 2 and Theorems 13 and 14, S44, S53 and S57 relate the probability construction to reserve size, continuous prices and the penny grid. `CheckOptimalGrid.py` verifies finite cases. The grouped screens give a separate empirical comparison.

</details>

## Acknowledgements

The authors thank France's Direction de l'information légale et administrative (DILA) for the BODACC notices, INPI and Signaux Faibles for the French financial statements, and B. F. van Dongen and 4TU.ResearchData for the BPI Challenge 2012 and 2017 event logs.

The authors thank the Data Science Innovation and Entrepreneurship Laboratory at Hanshan Normal University for providing computational resources and research support.
