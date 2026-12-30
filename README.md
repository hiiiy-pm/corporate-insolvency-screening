# When do price-supported assignments suffice for timely corporate insolvency screening?

Yongye Huang, Xiaoyi Fan and Zhining Wang

This package contains the data and code needed to reproduce the analysis offline from grouped records. The inputs include integer grade profiles, policy counts, decision certificates, timing measurements and simulated release mechanisms. The SHA256SUMS.txt file lists the checksums of the code, data and documentation.

Start with Evidence/Limits/README.md for S32 through S69. Read Evidence/Release/README.md for the tests in S31, the limits on verification from grouped data and the optional controlled commands. The grouped replay uses the supplied fine-probability proof coefficients. Rechecking their source requires protected inputs.

## Run in a clean environment

Use 64-bit CPython 3.12 with assertions enabled. The reference run used Windows and Python 3.12.10. From the directory containing this README, activate a new virtual environment, then run

~~~text
python -m pip install -r requirements.txt
python -m pip check
python Reproduce.py --full --output ../ReproducedResults
python CheckCertificates.py
python CheckProposals.py
python CheckLimits.py
python CheckTransfer.py
python CheckExtensions.py
python CheckFrontiers.py
python CheckComparisons.py
python CheckSeparation.py
python CheckDisclosure.py
python CheckRetention.py
python CheckMenus.py
python CheckDyadic.py
python CheckFibonacci.py
python CheckPrecision.py
python CheckProbes.py
python CheckAccess.py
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
python CheckOptimalGrid.py
python CheckLogPairs.py
python CheckFour.py
python CheckAnchor.py
python CheckDirectWitness.py
python CheckJointAudit.py
python CheckSpan.py
python CheckStop.py
python CheckPoolAudit.py
python CheckBand.py
python CheckNear.py
python CheckEarly.py
python CheckPathAudit.py
python CheckAblateNear.py
python EmbeddedAudit.py
~~~

Choose a new output directory outside the package. In the paths below, Check/ refers to that directory (../ReproducedResults/ in the example).

For S42 CheckDisclosure, CheckRetention and CheckMenus independently test the parameter regions and maximum-score replies, the retained information and query costs, and the smallest set of extra assignments under changing prices. CheckSeparation.py independently checks the two protected families, neighbouring starts, prior filter, retention choice, local menus and timing summaries in S41. CheckCertificates.py checks the seven-response result in Y independently with the Python standard library. CheckProposals.py independently removes the Reselect proposal across all scarcity allowances. CheckLimits.py independently recomputes the joint minima and weighted costs, checks the thresholds across binding capacities and verifies the inherited proof records. CheckTransfer.py checks the 12,880 weighted optima by a separate interval recursion, 30,664 short cases by covering individual proof and list requirements, and the local search at both fixed charges. CheckExtensions.py enumerates all 178,104 cost suffixes at the two allowances and checks the new query counterexamples, graded threshold family and minimax ratios. CheckFrontiers.py solves the small backward-proof problems separately and replays the run search. CheckComparisons.py checks the cost, window, residual and handover totals directly from the disaggregated tables. 

All 41 independent checks use the supplied grouped evidence separately from the full driver. The driver copies the supplied evidence to a working directory and performs 99 steps with --full. Use --parallel with --full to overlap OriginalChecks with the remaining steps. The optional flag changes scheduling and elapsed times. Keep the inputs intact. PriceCheck.py independently checks the approval formula on 19,530 abstract sequences. 

The full audit includes the extended solver checks, two independent algorithms for the probability bounds and an exhaustive check of small release problems. Omitting --full skips the extended checks. Installation requires package access. Once installed, the standard analysis runs offline. Environment.txt contains the dependencies used for verification. The figures use Arial when available. Fonts and PDF metadata can vary across machines.

## Which purchases can be priced on one axis?

Run the following two standalone experiments at the package root. They use the standard library, the local modules and grouped data. They make no changes to Evidence and are separate from the 99 stages and the 41 Check programs.

~~~text
python -B SparseAudit.py
python -B GapAudit.py
~~~

SparseAudit.py constructs the unit penalties in Proposition 10 without the path table. It uses PrefixAudit.py for the grouped inputs and rate cells, and EmbeddedAudit.py for the probability witness. A constructed screen of 950 firms needs one execution list at ceilings 3 and 24. With a rate fee of three, point sharing costs six units against seven under separate charges. The script tests seven fees per disclosure. It also checks 15,936 rate subsets for the 1,070-firm screen across 211 pools and two disclosure rules.

GapAudit.py uses the point costs on consecutive arcs to test whether nonnegative interval penalties preserve every subset cost on the full maximal menu. On the S68.5 three-edge example it checks 808 subsets across 130 pairs of prescribed thresholds. Only (48,45) and (49,45) have a negative coefficient. Each pair makes purchasing both outer rates profitable at fee 5/4 even though neither purchase pays alone. These are tests of given evidence requirements, separate from the thresholds implied by the screening decisions.

Both scripts compute point costs on 7,584 subsets over 798 French inputs and compare all 3,192 bills with the supplied orders. Counts include empty subsets and repeated menus across scopes and disclosures. The calculations fix execution lists and compulsory witnesses. The certificate interpretation requires the feasibility and rival checks described in S62, S65 and S68.5.

## From firms to audit costs in Sections S68.7 and S68.8

At the package root, run python EmbeddedAudit.py to reproduce Table S150 and the example in Section 6.7. The program uses only the Python standard library. It constructs six populations without reading any files. These cases are separate from the French screens, the 41 checks on grouped evidence and the 99 stages of the full driver.

The program builds the probability witnesses, ranks the entrants and derives the archived lists and evidence thresholds. It tests the largest ceiling alone and all supported ceilings together. For 1,060 firms it checks every subset of the four maximal rate sets. Under point disclosure either greedy order costs three units. A retry costs four, so the buyer keeps the original order. A path of cost two meets a packing lower bound of two. Free verification of price support reduces the greedy bill to two at the same optimum.

Section S68.8 uses a different frontier with 1,070 firms. Starting from ceiling 22, add up to two of the 20 unsupported ceilings. All 211 pools, including 207 distinct sets of compulsory budgets, are evaluated under each disclosure rule. The script compares a scan of rate intervals, the shortest path and enumeration of every rate subset. At unit fees the interval scan attains every optimum. The greedy procedure uses a packing lower bound to decide whether to retry. Even with the alternate tie rule, it misses three optima under each disclosure. For extra ceilings 3 and 18, they spend six units including the three compulsory purchases. The minimum is five. The program also checks the fee regions for that example. Verifying that the stored records are supported does not certify that the archive is complete.

## Where the simple choices stop working

The fourteen checks for S57–S69 run independently of the 99 driver stages and read the supplied grouped records. No solver runs in the confidential environment are required for these checks.

* S66 and Theorem 15. CheckBand.py rebuilds the eligible windows and compares the threshold with slope and cost tests. It enumerates all admissible pairs and singletons on every additional window at every relevant integer upper endpoint. Prices inside each interval are real.
* S68, Theorem 17 and Figure 11A. CheckPathAudit.py recomputes the rate sets, disjoint point packings, all label inequalities and the restart decisions. It includes the constructed examples and the scale check. Execution lists remain fixed. For a separate implementation test, run python -B StressPath.py at the package root. It compares the production solver with an exhaustive set-cover recursion at four fees on 1,500 seeded small frontiers. It also checks the two adjacent edges in S68, where the fractional packing bound is 3 and the least cost is 4, and the complementary purchases on three edges. Run python -B PrefixAudit.py for the independent one-dimensional comparison on 3,192 bills. This check uses the empirical prefix condition and reports both shared and separate point costs.
* S69 and Figure 10A. CheckAblateNear.py verifies all seven combinations of the three proposal sets and their score counts. The French tariffs reuse the same windows.
* S66 and Figure 10B. CheckNear.py retains the two-step neighborhood of S58. The French row reuses 93,736 windows under 18 tariffs. The two smaller constructed samples use the same 1,473 windows at different prices. The final comparison selects the best of Near, Inward and Two by loss, with selection free.
* S67 and Figure 11B. CheckEarly.py reconstructs purchases and the independent packing lower bound. It checks both tie rules, the stopping decisions and the screen-specific breakpoints for buying support information. A proof fee applies to each rate. An authentication fee applies once per screen if bought. Run the check at the package root.
* S63 and Theorems 15–16. CheckSpan.py prices the boundary constructions under probability protection, checks the effect of a free supplement and verifies the partners and witness counts directly on expanded clips. The length is the number of steps U − x. Only the rate endpoints and the move cost must be integers. The rate itself varies continuously.
* S64. CheckStop.py reconstructs the records, checks all stopping margins and reprices the same French windows. Counts of misses among windows with a third record are conditional on a tariff. To repeat the six cyclic orders run python Evidence/Limits/Stop.py --timing. The original observations in StopTimes.txt include the processor and Python environment. Compare runtimes within one matched run.
* S65. CheckPoolAudit.py verifies the pooled orders, proof rights, selected global rates, lower bounds and the three comparison scopes. It uses CheckJointAudit.py for the two-sided rival test. All 59,004 main windows and the 93,736 single-edge windows are distinct designs on the grouped data. Neither count is a sample size for statistical inference.

* S60. CheckAnchor.py checks the sharp integer spread, one-pool calculation, exact and truncated searches, timing inputs and transfer comparisons. The later period and intake separate screens within the French reconstruction. The transfer and threshold rows use the same 1,473 constructed windows with different rates. Do not add them to the French observations. Run python Evidence/Limits/Anchor.py --timing to repeat the six cyclic orders. AnchorTimes.txt gives the original measurements. Compare timings within a run.
* S61. CheckDirectWitness.py tests each proposed certificate against alternative pairs and verifies the choice between tied optima. The verification service requires actual feasible lists to rule out rivals. Temporary witnesses do not consume execution places. The algorithm counts point replies separately from its arithmetic and excludes the cost of acquiring the original edge.
* S62. CheckJointAudit.py checks partial sharing, sensitivity to the screen, the 430-firm example and full-frontier prices. The five main requests span multiple edges. Global.csv contains a feasible order and a matching set of interval marks at each fee. Exact heights and sufficient certification are different targets. The 455 within-edge requests form a separate comparison. The independent script also checks the paired changes of rate, near-main capacity band, the exception at budget 29 and what a paid price that excludes ties can prove.

* S57 and Figure 9. CheckOptimalGrid.py checks upper and lower bounds, the continuous family, all price states, tie-broken grid winners, arbitrary choices and the French capacity comparison. A geometric walk filters at continuous prices only if specified. A grid prefix uses winners at integer prices, with ties toward smaller budgets. The counts in optimum/States.csv are arithmetic states, not firms or sampled screens.
* S58. CheckLogPairs.py checks search from the endpoints alone, the separate designs, the additional rate settings and long edges. The complete rule first identifies the forced endpoint when applicable, discards dominated second choices and bisects. At the stated prices it needs at most five pair evaluations in addition to the endpoint calculations. To repeat the optional timing experiment run **python Evidence/Limits/LogPairs.py --timing**. LogPairTimes.txt contains the reference run including all rotations and median milliseconds. Timing varies with the machine and load. The long-edge benchmark excludes purchasing proofs or producing executable lists.
* S59. CheckFour.py checks the certificates and the minimum number of witnesses for a given two-place choice. It includes both order sharing and proof transfer. The four-list upper and lower bounds refer to the stated verification rule on a single edge with positive optimal loss. Five main windows span multiple edges and are costed separately.

* S53. CheckGeometry.py rebuilds the clipped hulls, verifies the Pell examples and certifies filtered choices without importing a portfolio solver. CheckGrid.py recomputes all 6,006 penny bounds from reverse hulls. The price filter uses the continuous range even in the comparison on the integer grid.
* S54. CheckCeilings.py tests two separate samples of windows. CheckFifth.py verifies the additional pair suggested by the data and the post hoc construction grid. CheckStrip.py compares the endpoint reduction to the released answers and enumerates all paid singles and pairs on the 250 designed intervals. Run python CheckStrip.py > StripResults.txt to keep the scaling output. The 19-pair limit applies only within one rounded edge, with two places, the stated rates and the original supplemented menu.
* S55. CheckPortable.py recomputes procurement costs, including partial proof reuse and the narrower range of evidence prices. Charge units are point replies. Neither the slopes used by the reviewer nor the fees are observed procurement terms.
* S56 gives the structural arguments for Theorems 1, 2 and 4, Lemma 1 and Propositions 1 and 7. It also gives the proofs of Theorems 10–13.

## Reserve and pricing comparisons

The calculations use the grouped curves in Release/tables and the same starts as the retention study. No external data directory is required. The paper counts values at ties unless it explicitly asks for the earliest minimizer. Capacity settings, reserve sizes, retention patterns and tariffs are repeated decisions on shared observations.

1. For a fixed reserve, inspect Limits/slots/Summary.csv and Examples.csv under Check/Evidence. CheckSlots.py recomputes losses by interval reachability and exhaustion on the examples. CheckPenny.py tests the independent price-grid bound for consecutive positions. That bound concerns a whole-penny grid. The reserve comparison uses every real allowance from zero to ten pounds.
2. For a full audit, compare Limits/fair/Summary.csv and Pairs.csv. Charge each policy its own queries at each price. CheckFair.py uses interval packings to certify the weighted offline minima. Results for the original five candidates remain available in access. The eight-candidate retrospective choice includes the rules in S38 and S39.
3. For a local certificate, read Limits/procure/Costs.csv. CheckProcure.py enumerates small query sets and recomputes the costs on every eligible edge. This service protects a reserve on one edge. Its bills cannot be pooled with the full-window audits. CheckPooling.py verifies shared purchases across capacities of a single screen edge and optionally writes edge-level results to a new path, for example python CheckPooling.py Shared.csv.

Run python TimeReserve.py separately to time the two-place selection calculation. ReserveTimes.txt archives six passes on the stated host. Timing is outside the deterministic replay and varies with load. It excludes the work needed to find supported positions, issue lists or buy evidence.

## Read the results

* Check/checks.json contains the exit status and elapsed time for each stage. Individual transcripts are in Check/logs. Check/OriginalChecks contains the baseline calculations for the tables in Evidence/Original/Results/Reported_Tables.xlsx.
* For Tables 1 and 2 use Check/Evidence/Comparisons/Data/Capacity.csv (history) and Summary.csv (history, input order). For Table 3 use Check/Evidence/Limits/search/SearchTimes.csv (history). The earlier construction and budget benchmarks are distinguished in S31 and S32. Summary includes the later subset of 16 screens and the firm-disjoint April intake of 14 screens. Never add the later subset to the historical total. Decision/Release.csv verifies Keep and Exact. Bilateral/ArticlePolicies.csv and ArticleTriggers.csv document the separate fixed-budget extension in S30.
* Read Evidence/Comparisons/README.md for the six decision rules, the score floors, the cost experiments, integer verification and the optional reconstruction of Outcomes.csv from controlled sources.
* Check/Evidence/Bilateral/ArticleTie.csv and ArticleTieMass.csv give the exact conditional distribution of paired coverage under a common random order within screen, cell and grade. These are distributions of tie resolutions.
* Check/Evidence/Bilateral/ChannelSummary.csv gives the separate and shared staff calculations. Fixed and reselected costs on the common feasible set exclude screens on which one strategy misses the deadline. The last column gives the sum for all feasible reselected screens. A missing cost indicates infeasibility.
* Check/BilateralScenarios.csv contains the 2,592 paired release distributions. The full driver verifies 418 grouped and benchmark tables. Check/Source contains all 59 vector figures. Results_Index.md maps figures and tables to their inputs. DataMap.csv lists the columns, row counts and roles of all 538 CSV files under Evidence.
* The independent intake uses IntakeGrades.csv for the 14 integer grade profiles. IntakeAudit.py recovers their decisions over all four capacities and three waits, without names or individual outcomes. ChannelPaired.csv supplies the linked outcomes in grouped form. ChannelBlocks.csv stores the multiplicities of the exchange groups used for the common-order calculations.

## What can be verified

The default inputs include the 175-dataset baseline, certificates, held-out grouped counts, benchmark records and machine-readable sources for the figures. Reproduce.py verifies the published results from these inputs. It reads the measured benchmark times and does not replace those times. For a fresh timing experiment use the procedure in Evidence/README.md on a disposable copy. The analysis codes in Evidence/Controlled describe upstream data processing. See Inputs.md for the source records, data requirements and dates that are needed to repeat the controlled record linkage.


## Supporting decision checks

Read Evidence/Decision/README.md for individual commands. Model.py certifies the minimum, the lower hull, the rounded crossing, capacity sensitivity and shared workloads. Forecast.py reconstructs dated logistic fits and the decisions for seven scores from grouped moments. Tables.py verifies the coverage joins and reports the results. Historical outcome linkage and the continuous fine score require controlled files. They are not reread by the grouped run. Reproduction compares generated reports to archived files and checks measured solver logs. It does not claim to retime a computer or refit every original classifier.

## Measured computation

Run python TimeRules.py, python TimeEdges.py or python TimeEqual.py from this directory for new measurements. These programs print their results. Leave the archived RuleTimes.txt, EdgeTimes.txt and EqualTimes.txt unchanged. Their medians and peak allocations are machine-specific. The full experiment excludes external request delays and private assignment generation. The full driver rebuilds deterministic outputs separately. The independent checks use the packaged evidence and do not change it.

## Matching the claims to the evidence

The article contains the proofs of all 17 theorems, ten propositions, four corollaries and two lemmas. Use the following calculations to reproduce examples and check the ranges of the bounds.

* For Proposition 2 and Theorem 5, S52 gives the two probability constructions and the numerical bounds in the reduction. S34 and Figure 7 compare releases under identical price records.
* For Lemma 2 and Theorems 13 and 14, S44, S53 and S57 relate the probability construction to reserve size, continuous prices and the penny grid. CheckOptimalGrid.py verifies the finite cases, and the grouped screens give a separate empirical comparison.

* For the lower bounds in Theorems 12 and 13, run CheckDyadic.py and CheckFibonacci.py. The first compares disclosures and checks compulsory point pairs. The second checks the single revision limit and price bands using integer identities and solves a shortest path problem for each tolerance test.
* CheckPrecision.py compares the costs of prepared menus for the 198 screens. CheckProbes.py separately prices the lists actually returned by successful point queries and the cost effect of providing the list at the stopping budget. It prints its results without creating files. An allowance or tolerance expressed in pounds in the article is multiplied by 100 in the price tables.
* CheckAccess.py prices the adaptive choice, initial archive and alternative proof services. The time to reconstruct protected initial proof trees is unavailable. Communication and storage are scenarios. Choosing a charge for a record is distinct from observing one.
* Consult S47 for secondary comparisons. These are based on the earlier calculations and add no firms. S43–S44 contain mathematical examples. S45–S46 vary the decision conditions on existing samples.

## Acknowledgements

The authors thank France's Direction de l'information légale et administrative (DILA) for the BODACC notices, INPI and Signaux Faibles for the French financial statements, and B. F. van Dongen and 4TU.ResearchData for the BPI Challenge 2012 and 2017 event logs.

The authors thank the Data Science Innovation and Entrepreneurship Laboratory at Hanshan Normal University for providing computational resources and research support.
