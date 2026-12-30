# Figures, tables and source records

All paths start at Evidence. Original dataset names refer to keys in Original/Data/Research_Data.json. Render.py generates all 59 figures. Unless stated otherwise, the release files are in Bilateral.

| Article item | Principal inputs | Reproduction |
| --- | --- | --- |
| Table 1 | Comparisons/Data/Capacity and Grid | CapacityAudit.py. Use history and the specified capacity percentage. |
| Table 2 | Comparisons/Data/Policies, Outcomes and Summary | ScreenAudit.py and Summaries.py. Use history and input order. Compare Keep and Exact with Decision/Release.csv. |
| Table 3 | Limits/search/Observed and SearchTimes | Search.py. Nine measured trials and common lower information. S31 records the earlier construction comparison. |
| S31 earlier timing table | Decision/Times and Comparisons/Data/Baseline | Runtime.py. Read median_ms. The last group is nested in the binding group. |
| Figure 1 | Set example and Comparisons/Data/April | Comparisons/Figures.py checks the distances and shows the April 2022 crossing. |
| Figure 2 | Release/tables/GridMax and Six | Release/Plots.py, approval gaps and individual ceilings. |
| Figure 6 | Limits/acquisition/Contrast and Limits/inherited/ProofCost | Limits/Pair.py separates lists found from proofs and compares inherited records. |
| Figure S17 | Comparisons/Data/Capacity | Counts of excess approvals and affected screens over 101 capacity settings. |
| Figure 3 | Comparisons/Data/Strata and Limits/robustness/Envelope | Six fixed policies plus the local choice of Amended or Reselect, under three tie orders. |
| Figure 4 | Decision/ForecastChecks and Thresholds | Decision/Display.py compares grade and slope by year and counts timely openings by lag. |
| Figure 5 | Limits/transfer/Depth, Archive and IntakeGrid | Limits/Pair.py compares historical depths, recalibration and the April 2026 intake. |
| Figure 7 | Limits/fine/StressFrontiers, Limits/joint/Pair and Limits/sharing/Responses | Limits/Pair.py checks the decision examples and draws the returned caps on T3O2017. |
| Figure 8 | Limits/fair/Summary and Limits/procure/Costs | Test tariff gaps to the offline optimum and savings over the cheaper uniform local procedure. |
| Figure S36 | Limits/retention/Summary and Rates | Limits/Pair.py holds storage fixed when shifting records and reprices fixed traces. |
| Figure S29 | Limits/selectors/Examples and Limits/protected/Separation, Traces and Hidden | Limits/Pair.py translates the no_hull example by 12 caps and 23 moves for panel A. Panel B shows the change hidden at cap 12. |
| Figure S27 | Limits/neighborhood/Radius and Limits/selectors/Groups | Limits/Pair.py compares local budgets and four query rules with reuse fixed. |
| Figure S22 | Limits/tariff/Summary | Costs on the evaluated charges through eleven. |
| Figure S23 | Theorems 6 to 9, Propositions 1, 4 and 5 | Decision and stopping rules with separate staff. |
| Figure S24 | Limits/guard/Family | Costs by threshold and worst ratios across tested charges. |
| S32.4 | Limits/transfer/Summary, Calibrations and Depth | Transfer.py tests both move limits and the common objective. |
| S34.4 | Limits/information/MiniInputs, MiniProofs and MiniSolutions | Information.py verifies the complete reduced example. |
| S34.6 | Limits/reuse/Summary, Budgets, Capacity and Start | Reuse.py compares filters and transfer. |
| S34.7 and Table S83 | Limits/certify/Schedules, Progress, SlopePacking, Intervals, WitnessCheck and ReplayTimes.txt | Certify.py verifies affine coverage, the witness and adaptive choices. |
| Table S84 | Limits/prices/CostWindows | PriceWindow.py verifies finite cost search. |
| Figure S19 | Limits/acquisition/Batch and Limits/policies/Summary | Limits/Pair.py compares paired timing differences and marginal requests. |
| Figure S20 | Release/tables/Resolved, Limits/information/Hidden, Intervals and Prefix, Limits/fine/StressSearch | Limits/Pair.py compares capacity decisions and hidden gains. |
| Figure S21 | Limits/choices/Grid and Limits/charges/Windows | Limits/Pair.py compares cost gaps and query charges. |
| Figure S18 | ChannelSummary, ArticleRelease and Release/tables/Cases | Comparisons/Figures.py uses load 0, 0.5 and 1 and the separate April intake. |
| Figure S16 | DailyPairs | Comparisons/Figures.py counts the initially unequal comparisons. |
| S30 policy and trigger tables | Policy_totals.csv and Issued, Update/Tails, Update/Matched | ArticleTables.py writes ArticlePolicies.csv and ArticleTriggers.csv. |
| Figure S12 | Extension/timeline | Extension/review.py and Extension/Plates.py |
| Figure S13 | GapBounds and Cases | Dual.py and Plots.py |
| Figure S14 | Deleted and AuditOrder | Deletion.py and Plots.py |
| Figure S15 | Extension/Interleaved and RepeatRace | Plots.py counts status zero. Each run has 33 inputs, four methods and three repetitions. |
| S1, S2 | Remainders, Columns, Extremes, Leads | Original/Code/Figures.py with the shared palette |
| S3 | Scope, ScopePairs | Extension/Views.py |
| S4, S5 | AdmissionTest, Precedence, GapPath | Original/Code/Figures.py |
| S6, S7 | Familiarity, Reciprocal | Original/Code/Figures.py |
| S8 | Extension/Pairs2012 | Extension/Additional.py |
| S9 | Extension/NormalRates and Extension/deadlines | Bilateral/Plots.py |
| S10, S11 | Extension/monthly, Later, LaterPairs, LaterFlex and Update/Flex | Extension/Additional.py |
| D.1 | Rankings, Raw | Bilateral/Plots.py |
| D.2, D.3 | Rankings and Envelope | Original/Code/Figures.py |
| E.1, E.2, E.3 | Room, Order, Differences, Increment and Leads | Original/Code/Figures.py |
| F.1, F.2 | ChangedCases, OrderLimits, Freedom, CommonPrice | Extension/Views.py and proof/verify.py |
| G.1, G.2 | Validation/VisibilityScores, Extension/CourtTest, Validation/Benchmarks, Extension/Pipeline | Extension/Views.py |

## Staffing, paired outcomes and workflow timing

The shared-staff check uses 3,864 combinations of screen, budget and processing time. ChannelSummary reports 21 combinations. ChannelExample gives the revision threshold for one screen. In the 90% separate-staff scenario, the original 32,564 exceptions are charged under both plans. Total exception use therefore changes from 37,417 to 33,025. Only additional exceptions fall by 90.5%.

For each group in ChannelBlocks, change is the signed difference in the number of files selected within a quota cell and score. Each row represents count such groups. For a common priority order the difference in timely hits is a signed hypergeometric variable. ArticleTables.py convolves the distributions and checks each mean against its direct sum. The 14 intake profiles in IntakeGrades reproduce the 168 rows of IntakeResource. ChannelPaired includes four capacity levels for each of the 184 historical screens and 14 intake groups.

The descriptive checks in S26–S29 and S4 distinguish recorded firm outcomes, observed workflow timestamps and simulated approval rates. The timing tests use empirical timestamps from separate financial processes. They do not determine a staffing parameter for the French screens.


## Additional analyses in S5 and S30

* Decision/Model.py reads Original/Data/Research_Data.json and Bilateral/IntakeGrades.csv. Frontier and Strength contain one row per profile and per profile by gain fraction, respectively. The fields load4 to load16 set gamma to the suffix divided by four.
* Decision/Linked, Thresholds, Recurrence, Moments, ForecastChecks, MatureWait and ByDate are aggregate exports from the controlled path. Roll, Release, Years, Omit and ForecastTable are rebuilt from the grouped inputs. The rows labeled Later are nested. Joint models refer to the event at leads over 30 or 37 days.
* Times, Machine.json, Stages and Memory record primary benchmark trials. Ablation concerns a different, secondary objective. Finite is regenerated by Bilateral/Deletion.py using Decision/Intervals.py. Supporting captions and the 59 plot files are included with the LaTeX source.

## Decision comparisons in S3

For the approval gap and score-matching experiments see Comparisons/README.md. The code calls Reselect Exact. The table Examples checks the analytical construction. PriceCheck.py solves all pairwise price inequalities independently. Its log gives the number of finite tests in S3. Binding uses all integer revision capacities that exclude the starting assignment. Target, Shared and Costs change one part of the operating assumptions. Outcomes is a controlled aggregate input. IntegerCheck and CheckCost are separate solver checks. They do not measure runtimes.

See Release/README.md for S31. Use Six, Daily, DailyStaff, Enforcement, AreaSummary, Design, Strata, OutcomeSummary, LocalSummary, YoungSummary, Certified, Resolved and Stop under Release/tables. Figures D.2 and D.3 use the original bounds. Figure S20A uses the completed bounds.

## Short search and certification

See Limits/README.md for S32 through S69. Table S65 in S31.1 uses the six screens in Release/tables/Six.csv with different approval counts. Limits/Decisions.py computes the signed differences (X minus A) in Limits/decisions/RowsS65.csv. The row for Recent in April 2026 has equal approval counts and contributes to the overall totals. The driver checks the grouped results and independent cost searches.

## Theorem 8 and S36

| Question | Evidence under Limits | Check |
|---|---|---|
| What did the 68 scores assume? | acquisition/Contrast, Budgets, Capacity, Ledger, Menu, MenuFactorial | Separate starting records, final support information and new responses. |
| When is setup recovered? | acquisition/Batch, ByScreen, Repeats | Compare paired cumulative times from Observed.txt. |
| Does the order matter? | policies/Summary, Acquisition, Distribution, Coverage | Condition on the inherited subset. Keep original archive seconds separate from record counts. |
| Can a price also supply the witness? | proofs/Steps, Windows, Enumeration | Index Y from cap 768. Run CheckCertificates.py for the independent bound. |
| Does release change? | robustness/FixedSummary, Deletion | Use the same original approval and staffing limits. |
| What happens if each screen chooses a proposal? | robustness/Portfolio, Envelope, AllSix, ExpandedEnvelope | Selection includes the scarcity allowance. Evaluation excludes it. |

Tables S85 to S89 use acquisition/Contrast, policies/Summary, proofs/Windows, robustness/FixedSummary and robustness/Portfolio in that order. CheckProposals.py uses Comparisons/Data/Policies and Comparisons/Data/Outcomes, compares exact rational breakpoints and intervening intervals, and checks the tied resources and warning counts by screen. This test removes one candidate proposal. Matched still requires optimization.

## Theorem 8 and S37

* Tables S90 and S91 use Limits/choices/Main, Removal and Grid. GapRanges records the open intervals where the augmented menu loses. The allowance thresholds are in pence.
* Table S92 uses Limits/inherited/Reuse, Spread and ProofCost. The right panel assumes all optimal lists are supplied.
* Table S93 uses Limits/joint/Windows and Summary. Bounds, Responses, Enumeration, Extremes, Pair and PairInputs document the interval covers, small cases and lower bound.
* Section S37.5 uses Limits/charges/Windows, Summary and Validation. CheckLimits.py is run separately from the package root. It uses a different recurrence for the weighted optima.

## Theorem 9 and S38

* Tables S94 and S95 use Limits/neighborhood/Radius and Costs. ByScreen gives the screen weights. Sharp, Vertices, Finite and Example document the proofs and example.
* Table S96 uses Limits/sharing/Strata. Windows, Summary, Responses, Enumeration and Pair give individual starts, sample totals, selected queries, small cases and the eight-slot test.
* Table S97 uses Limits/tariff/Summary and Windows. Columns unit_rule and tariff_rule price the original unit-cost policy in each protocol and the charge-aware policy, respectively.
* Run CheckTransfer.py in the package root to check the cost recursion, small instances and the two fixed economic weights. It additionally removes the menu from the first two consecutive candidates.

## What the simpler rules establish in S39

Table 4 in the article combines the original grade rows of compact/Summary with compact/Bounds. Theorem 10 is the block result repeated in Proposition S5 with a detailed proof and construction. The following paths are relative to Evidence/Limits. Scripts generate the CSV files in the corresponding directory. The independent root check is CheckExtensions.py.

| Article or appendix result | Files | Comparison |
| --- | --- | --- |
| Proposition 6 and Table S98 | compact/ByScreen, Summary, Misses | Selection and ties with two local indices, a feasible unrestricted optimum and the first feasible supported point. |
| Table S99 and sharpness in S38 | compact/Bounds, Sharp | Extra arithmetic for a value or a tie and 17,962 rational test prices. |
| Table S100 | compact/Sweep, Common | Common intermediate allowance, strict failures and objective loss in pence. |
| Figure S27B and Table S101 | selectors/Ablation, Groups, Examples, Traces | Change only point priority, price direction or rounded selection bounds. |
| Table S102 | selectors/Windows, Positions | Four placements with 594 starts each, including inactive starts. |
| Propositions S3 and S4 | selectors/Short, Enumeration, Hidden | Additional reverse proof transfer and threshold counterexamples. |
| Proposition S5 and Figure S24 | guard/Trees, Family | Decision-tree check and threshold replays on the one-move block. |
| Table S103 | guard/Windows, Strata, Summary, Example, Small | End-to-end costs under ten charges and a separate small-array check. |

## S40 and the additional independent checks

Paths in this table start at Evidence/Limits. All numerical files are CSV.

| Article item | Files | What to verify |
| --- | --- | --- |
| Proposition 7 and Table S104 | euclid/Tests, ByScreen, Algebra, Sharp, Scale | Count actual recursion levels separately from support comparisons, bounds and local misses. |
| Theorem 11 and Table S105 | classify/Bounds, Replay | Split replay rows by realized shape. Use the row with shape all for the total. |
| Figure S25 | classify/Widths, Strata, Windows | Compute raw less hull for each width and placement. Each difference in the second panel counts a start. |
| Theorem 12 and S40.3 | ../../CheckFrontiers.py | Check the two offline minima, the search and the hidden thresholds. |
| Proposition S6 and Figure S26A | matched/Reverse, guard/Family | Compare reverse and forward minimax ratios with separate offline benchmarks. |
| Table S106 and Figure S26B | matched/Summary, Strata, Pairs | Use the same entry event before switching rules. |
| Wider windows in S40.5 | matched/Sensitivity, Windows | CheckComparisons.py removes duplicate placements and lengths, then excludes each screen in turn. |
| Table S107 | euclid/Switching | All costs and break-even handover charges are in pence. Warning counts use input order. |

## S41 and the two protected constructions

CSV paths start at Evidence/Limits. Timing records are at the package root.

| Article item | Files | What to verify |
| --- | --- | --- |
| Theorem 11 and Table S108 | protected/Profiles, Checks, Separation, Traces | The true and inherited values at caps 12 to 22 and the price and point replies. |
| Smaller disclosure examples in S41.2 | protected/Hidden, Summary | Both required boundary checks and the exact maximum depth. |
| S41.3 | portfolio/Shape, Random and screen/Filter, Summary | Separate the condition on truth from the initial guarantee. CheckSeparation.py generates the neighbourhood in memory. |
| Table S109 | portfolio/Selection, Distinct, ByScreen, Groups, Rates, TraceAudit | Retain the earlier choice when scoring later and intake windows. Check deletion totals and separate points from prices. |
| S41.4 | RuleTimes.txt | Rotated runs on original starts and alternating orders on later and intake designs. |
| Figure S28 and Table S110 | edgebench/Geometry, Cases, Summary, Scale and EdgeTimes.txt | Recover tied supports from vertices and compare time, peak bytes, exact values and earliest minimizing indices. |

## S42 and the binary construction for Theorem 12

Paths start at Evidence/Limits for CSV files and at the package root for timing records and independent checks.

| Article item | Files | What to verify |
| --- | --- | --- |
| Theorem 11, Figure S30A, Table S111 | disclosure/Regions, Parameter | Exact intervals and replies under the same retention instructions. |
| Theorem 12, Figure S30B, Table S112 | disclosure/Diagnostic, Shifted, Summary | Recovery of the old threshold, common maximum scores within each outcome in the shifted family and padded search depth. |
| Figure S36, Tables S113 and S114 | retention/Windows, Choices, Summary, Patterns, Dates, Cutoffs, Rates | Fixed and refitted choices, matched offline totals, sensitivity to positions and per-record charges. CheckRetention.py verifies the cost envelope. |
| Table S115 | equalwork/Identity, Summary and EqualTimes.txt | Check both interval implementations on the same starts. Timing and memory runs are separate. |
| Figure S31, Table S116 | reserve/Counts, Summary, Examples, ByScreen | One strict lower chain per interval, coverage by existing supplemented assignments and exposure of all additional vertices. |

## S43–S47 and numerical checks for Theorems 12 and 13

Files in the second column start under Evidence/Limits. Checks are run from the replication root.

| Article item | Files | Verification |
| --- | --- | --- |
| Theorem 12, Table S117, Figure S32 | dyadic/Summary, Instances, Policies, Replies | CheckDyadic.py tests the five disclosure rules and tree depths. |
| Theorem 13, Figure S33 | fibonacci/Scales, Vertices, Tolerance | CheckFibonacci.py reconstructs the grade family and the interval path calculation. |
| Tables S118–S119, Figure S34 | precision/Summary, Six, Probes, Risk, Witnesses | CheckPrecision.py prices budgets. CheckProbes.py separately checks the executable lists returned. |
| Tables S120–S121, Figure S35 | access/Starts, Rules, Bills, Routes | CheckAccess.py replays acquisition and the use of the earlier-period fits. |
| S47 | Original assessments cross-referenced in S3–S5 and S31–S42 | Additional detail on shared screens and sensitivity tests. |

## S48–S52

Paths below start at Evidence/Limits. Monetary losses in penny and slots use pence. The query experiments use units of one point response.

| Article item | Principal inputs | Independent check |
| --- | --- | --- |
| Proposition 8, S48 and Table S122 | penny/Bounds and Examples | CheckPenny.py tests cyclic spacings, probability feasibility and the three finite examples. |
| S49, Table S123 and Figure S37 | slots/Plans, Summary, Work and Examples | CheckSlots.py tests covering certificates and exact losses, including nonnested choices. TimeReserve.py is optional. |
| S50, Tables S124–S125 and Figure 8A | fair/Windows, Summary and Pairs | CheckFair.py uses a separate interval packing and recreates early candidate selection. |
| S51, Table S126, Figures 8B and S38 | procure/Edges, Pairs and Costs | CheckProcure.py verifies the prefix, retained lists and fees, including small unrestricted query subsets. CheckPooling.py prices the pooled sensitivity independently. |
| S52 | Probability calculations and an eight-slot example | Numerical details for Proposition 2 and Theorem 5, plus the sharp pair in Theorem 8. |

## S53–S69 and the stopping decision

The starting directory for all tables below is Evidence/Limits. Sums over limits are repeated decisions. Zero differences for a proposal chosen after inspection are descriptive. Separate, pooled and restricted-price costs are different contracts.

| Article item | Principal output | Independent cross-check |
| --- | --- | --- |
| Theorem 14 and S53 | geometry/Sharp and Grid | CheckGeometry.py verifies the examples via Euclidean reduction. CheckGrid.py works with all residues in reverse order. |
| Filtered choices and S53 | geometry/Filtered, Summary, Contractions, Deletion and slots/Summary | CheckGeometry.py checks the price filter and 725 exclusion prices. |
| Proposition 9 and S54 | ceilings/Plans, Sequence and Summary | CheckCeilings.py tests the certificate and the attainable value separately. |
| Fifth choice and Theorem 15 | ceilings/Fifth and CheckStrip.py standard output | CheckFifth.py checks neighborhood alternatives. CheckStrip.py exhausts the constructed grid and reports candidate counts at scale. |
| S55 | portable/Separate, Pooled and Costs | CheckPortable.py checks all reach levels and both allowable price ranges. |
| S56 | Structural calculations | Expanded calculations for the proofs in the article. See S43–S44 for Theorems 12–13 and S53 and S57 for Theorem 14. |
| Theorem 14, S57 and Figure 9 | optimum/Bounds, States, Continuous, Witnesses and Screens | CheckOptimalGrid.py verifies the reductions, finite proofs and grouped screen results. |
| Theorem 15, S58 | logpairs/Summary, Stress, Scale and Tariffs, ceilings/Plans and Fifth | CheckLogPairs.py tests the two-list search, additional rates and proposed rules. Timings are in LogPairTimes.txt at the root. |
| Theorem 16, S59 | four/Separate, Pooled and Costs | CheckFour.py verifies the fixed proposals and admissible witness sets under both purchasing regimes. |
| Theorem 15, S60 | anchor/Summary, Transfer, Family and Boundary | CheckAnchor.py verifies the integer spread, failure at one unit less, matched baselines and generalization grids. AnchorTimes.txt reports a separate timing run. |
| Theorem 16, S61 | direct/Witnesses, Scale and Summary | CheckDirectWitness.py compares the two critical tests with enumeration, including multiple optimal execution pairs. |
| S62 | jointaudit/Pools, Sharing, Screens and Construction | CheckJointAudit.py verifies partition-specific purchases, the cost of certifying attainability and the counterexample. |
| S62, five main requests | jointaudit/Global and Intervals | CheckJointAudit.py checks cross-edge prices and witnesses against all relevant budgets and verifies each lower bound. |
| Theorems 15 and 16, S63 | span/Family, Boundary and Free | CheckSpan.py verifies the length threshold, sharp examples, supplement qualification, expanded certificates and stopping ties. |
| S64 | stop/Summary, Edges, Reprice and Misses | CheckStop.py verifies trial truncation, exhaustive prices on missed windows and the full prefix test. StopTimes.txt gives all matched timings. |
| S65 | poolaudit/Summary, Screens and Orders | CheckPoolAudit.py checks execution points, admissible bounds, lower marks, the single-rate comparison and the contribution of the five positive windows. |
| Theorem 15 and S66.1 | band/Summary and Clips | CheckBand.py verifies the additional windows, upper endpoints and exact instance tests. |
| S66.2 and Figure 10B | near/Summary and Misses | CheckNear.py verifies missed and optimal choices, including the seven-record example. |
| S67.1 | early/Decisions and Summary | CheckEarly.py reconstructs requirements and the two tie rules and verifies order costs and packing lower bounds. |
| S67.2 and Figure 11B | early/Support and poolaudit/Screens | CheckEarly.py verifies optional support purchases and each integer breakpoint. |
| Theorem 17, S68 and Figure 11A | pathaudit/Orders, Arcs, Summary | CheckPathAudit.py tests graph distances, orders, bounds, interval packings and the one-restart comparison in all three audit scopes. PrefixAudit.py independently reduces all 3,192 bills to one-dimensional interval penalties. |
| Proposition 10 and S68.5, arbitrary ceiling sets | Inputs to PrefixAudit.py and constructed profiles | SparseAudit.py computes penalties for all 798 grouped inputs, tests the overlapping point intervals on the 950-firm screen and enumerates rate subsets for the 211 pools of S68.8. |
| Proposition 10 and S68.5, arc costs | Grouped inputs and prescribed thresholds | GapAudit.py computes successive arc differences and verifies the point cost of each representative subset. It checks 130 threshold pairs at five fees and 3,192 French bills. |
| S68 constructed instances | pathaudit/Examples, Counterexample, Scale | CheckPathAudit.py tests failed restarts, a gap for global markings and independent blocks with a known solution. StressPath.py checks the gap after rounding and complementary prices on three edges. |
| S68.7, Table S150 and the 1,060-firm example in Section 6.7 | Constructed populations, no input files | Run EmbeddedAudit.py from the package root. It derives the evidence requirements, checks both disclosure rules and recovers the point-disclosure bills of blocks1 through blocks5 in pathaudit/Examples. |
| S68.8 and the 1,070-firm example in Section 6.7 | Constructed scores and 211 request pools | EmbeddedAudit.py derives compulsory lists and tests two disclosure rules. It checks fee sensitivity for the pool with ceilings 3, 18 and 22. |
| S69, Table S151 and Figure 10A | ablate/Summary, Totals, Misses | CheckAblateNear.py verifies seven component combinations with common prices, loss and score accounting. |
