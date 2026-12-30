# Price menus, reserve limits and verification costs

This directory extends the decision tests. Use the root Reproduce.py in a clean environment. Its driver runs the calculations in dependency order and then renders figures. Each script below can also be run with Python 3.12 from Evidence in a disposable working copy, after Release/Run.py. Scripts use relative paths resolved from the program location. Assertions must be enabled. Fixed-rate costs are in integer pence. Continuous allowance breakpoints and losses may be rational pence.

## Sections S53–S69

Run these stages from Evidence after the earlier calculations, including Slots.py and Procure.py. The driver regenerates the output folders before comparing the tables. The package root holds separate Check scripts.

~~~text
python Limits/Geometry.py
python Limits/Grid.py
python Limits/Ceilings.py
python Limits/Fifth.py
python Limits/Portable.py
python Limits/OptimalGrid.py
python Limits/LogPairs.py
python Limits/Four.py
python Limits/Anchor.py
python Limits/DirectWitness.py
python Limits/JointAudit.py
python Limits/Span.py
python Limits/Stop.py
python Limits/PoolAudit.py
python Limits/Band.py
python Limits/Near.py
python Limits/Early.py
python Limits/PathAudit.py
python Limits/AblateNear.py
python Limits/EvidencePlots.py
~~~

* Geometry writes Filtered for each decision in slots/Plans, Summary by stratum, Contractions for every interior position and Deletion for each mandatory line tested at positive loss. Sharp contains parametric witnesses, with H = scale times N. Grid.py adds Grid with one row per price and size. A zero result requires no attaining example. All costs in these tables are in pence. Fraction strings are exact.
* Ceilings writes Plans with two designs. For main use the original capacity and vary U. For inside use all a < x <= U < c with the tightest capacity for x. Costs are maximal losses in pence, not total payments. Lists and prices are absolute indices and allowances. Stage names the first test. A path flag leads to the strict scan in refine. Summary stratifies these designs. Sequence is a two-update counterexample. Fifth contains only the 460 positive cases for the four-rule choice plus the designed grid. Widths, heights and counts describe constructions. Blank fields designate inapplicable construction parameters or empty plans.
* Portable writes Separate and Pooled, with proof and list requirements and the point counts for direct backward reach 0, 1, 2, 4, 8, 16 and all. Costs uses one point as the unit and crosses these seven settings with the fee alpha, a common per-reply fee g and per-list retention h. The bounded columns restrict acceptable evidence prices to the interval of execution. The near and main flags overlap. Pooling is within screen and edge, never across dates.
* OptimalGrid writes optimum/Bounds, States, Witnesses, Continuous and Screens. Bounds separates a continuous-price vertex walk evaluated on the penny grid, a prefix of grid winners, and arbitrary selection. States describes distinct arithmetic cases with a positive initial gap. It is not an empirical distribution. The upper bound uses a sufficient terminal price offset. The lower bounds use the full construction in S57. Screens groups repeated capacity decisions by key and place count.
* LogPairs writes logpairs/Summary, Scale, Stress and Tariffs. The inside and local designs come from S54. The broad design is the union of w17, w31, w47 and w101. Do not add it to these rows. Right is the fifth pair alone, five takes the best value over five proposals, and near expands the original four with all pairs within two positions of the ends. The scan, pareto and binary fields count pair evaluations, excluding acquisition, construction and verification. The optional --timing command reports machine-dependent measurements separately.
* Four writes four/Separate, Pooled and Costs for optimal pairs with positive regret. Point orders include executable lists and temporary witnesses. The improved and unchanged groups partition inside. Main can cross edges and uses its own purchase rules. Costs use a point response as one unit. Alpha prices the chord, and radius gives direct backward proof reach. All denotes unlimited reach within the allowed range. Evidence is shared only within a purchase unit. A zero count of strict price wins can include ties. See S59 for the accepted upper and lower bounds.
* Anchor writes anchor/Summary, Transfer, Family and Boundary. One-pool scores count candidate evaluations, excluding price minimizations and list production. Walk and Bisect are exact. Inward and Two stop early. Rates are held fixed within each comparison. The optional --timing run writes to standard output only.
* DirectWitness writes direct/Witnesses, Summary and Scale. Sizes include both execution lists but exclude the chord fee. The joint fields optimize over tied execution pairs. They refer to one window at a time. CheckDirectWitness.py also implements the reduced two-candidate test for ties.
* JointAudit writes jointaudit/Sharing, Pools, Screens, Construction, Global and Intervals. Use scope to distinguish fixed starts, fixed ceilings and full sharing by edge. In Global, target height requires exact levels. Audit uses only the thresholds that pass both validation inequalities. Rates in that file are expressed in units of moves per approval. The recorded orders and marked intervals are certificates of equal upper and lower cost.
* Span uses the fixed-distance guarantee with N = U − x. Family checks protected examples at the limiting spread less one, Boundary compares exact portfolios and certificates at the threshold, and Free evaluates all nonempty choices of up to two paid budgets in the supplement example. Run CheckSpan.py from the package root.
* Stop compares strict records by the gap to the previous best loss, with exact rational arithmetic. Summary reports total and maximum scores. Edges describes the eight French edges with at least three records at baseline. Reprice varies L, H and B. Misses contains only those French windows where some restricted method loses. A blank g3 denotes absence of a third record. The union takes the cheapest proposal without charging for selection. Run CheckStop.py from the root. StopTimes.txt records separate timing passes.
* PoolAudit uses the main design. Summary groups the full set, zero losses and positive losses by accepted records and price fee. Screens and Orders report counts and evidence within each screen. The low and one options allow at most one rate, global allows several. The support treatment grants convexity bounds once, before buying evidence. Point replies still travel only backwards on the same edge. CheckPoolAudit.py checks primal orders and marks, plus the positive-loss witness requirements.
* Band.py creates band/Summary.csv for every upper endpoint from 680 to 760 pence, including both controls. The 948 windows at slope floor two are the fixed comparison group. Columns coarse and local refer to S60 and S63. Uniform uses the length bound alone. Added counts windows meeting this bound while neither S60 test settles the choice. Clips.csv compresses repeated upper endpoints after checking each solution. CheckBand.py recovers the curves and verifies all 24,915 additional window and upper-endpoint combinations.
* Near.py applies S58's unchanged set of proposals and the S64 rates to every French window. The design field identifies the sample. Inside is French, broad is the S58 grid, transfer and threshold use the same S60 grid at two tariffs. Summary.csv counts strict misses and records the largest excess in pence. Plus adds the pair x and U minus two to Five. Union takes the best of Five, Inward and Two. Combined replaces Five by Near. Misses.csv retains any row where any proposal fails. French x and U use absolute budgets. CheckNear.py works directly with the height data, endpoint costs and switches.
* Early.py builds the S65 requirements independently of the optimal orders before testing the stop decision. In early/Decisions.csv each row fixes a screen, evidence rule and price proof fee. Greedy and reverse use opposite tie orders. A fallback in the primary run calls the subset solver only after the low-rate rule fails to meet the best of four lower bounds. Summary.csv includes all screens. Nonempty counts those requiring extra evidence. Subtract the empty cases from stops before forming conditional fractions. Support.csv uses four units per proof and an optional lump sum for verification on each screen. CheckEarly.py checks the proposals, disjoint marks, fallback values and bills at every breakpoint.
* PathAudit.py constructs the graph for S68. Orders.csv gives all 3,192 records. Costs include fixed obligations. Labels exclude them. Rates have indices 1 to h. Nodes 0 and h+1 are the source and sink. Predecessors, path, prices and extra points recover the order. Active counts rates serving more requirements than their fee. The algorithm retains all h maximal sets. Reverse denotes the high-rate tie rule. Retry records a second low-rate run, ban identifies its excluded final rate and repaired keeps the cheaper bill. A blank retry_bill means no restart. Separate_point optimizes with one point charged per requirement left uncovered by prices. Arcs.csv breaks each chosen path into its assigned and residual requirements. Summary.csv gives scope totals. Examples.csv holds five block constructions and the fractional packing example. Counterexample.csv lists coverage by rate for one block. Scale.csv compares graph sizes with known optima. CheckPathAudit.py tests these outputs using a reverse interval sweep and checks every arc.
* For Proposition 10 and S68.5 run python -B SparseAudit.py and python -B GapAudit.py from the package root. The first uses the ceiling and loss conditions to group overlapping point intervals. The second tests the exact arc criterion on the retained rate menu and compares with enumeration. They use PrefixAudit.py and call the probability witness or the path solver as needed. The scripts reproduce the 950-firm screen and the sensitivity calculation on 130 threshold pairs, as well as the grouped comparisons. All results go to standard output.
* From the package root, run python EmbeddedAudit.py for S68.7. For k from 1 to 5 it builds a screening instance, solves the evidence problem for the largest ceiling and the pool of supported ceilings, and compares point disclosure with free verification of price support. Subtracting 24k from each height and threshold gives the coordinates for blocks1 through blocks5 in pathaudit/Examples.csv under point disclosure. This translation preserves coverage and costs.
* The same program constructs the two-edge example in S68.8, tests 211 pools in each disclosure regime and checks the fee regions. The 20 unsupported ceilings are tested individually and in all pairs alongside ceiling 22. No data files are required for either construction.
* AblateNear.py creates ablate/Summary.csv, Totals.csv and Misses.csv. Letters L, B and G stand for local, base and greedy. Figure 10 labels the base group R. Nogreedy removes the full-window search, nobase removes the other three proposals, and four omits local pairs. A miss is a strict loss difference. Zero counts misses when optimal loss is zero. Max is the largest excess in pence. Scores count distinct evaluations without early stopping. Misses.csv gives actual losses when any method misses. CheckAblateNear.py rebuilds all combinations independently.
* EvidencePlots.py draws Figures 9–11. All panel values come from output tables or the cost lines of the identified example. No outcomes are imputed. The earlier plots still use Pair.py. S56 uses no additional data.

## Sections S48–S52

Run after the S43–S46 stages from the Evidence directory. The main driver enforces the order and verifies the regenerated CSVs. The figures need all four new stages.

~~~text
python Limits/Penny.py
python Limits/Slots.py
python Limits/Fair.py
python Limits/Procure.py
python Limits/Pair.py
~~~

* S48 uses penny/Bounds and Examples. Loss is in pence. Each k denotes k+1 consecutive positions, with the right endpoint already available. Construction fields are empty if the upper bound is zero. The empirical capacity studies in S49 and S51 use continuous prices.
* S49 uses slots/Plans (one per capacity plus otherwise missing main cases), Summary, Examples and Work. Here k counts places. Filter binding=1 for 89,052 comparisons from 187 screens. The main and band flags overlap. A blank position list means that no new assignment is ordered. Each need column gives the minimum number of additions at that tolerance in pence. Work counts arithmetic tests before caching. Examples use constructed scores. The manuscript discusses the 3,530-firm example.
* S50 uses fair/Windows, Summary and Pairs. The seven relative prices apply to each starting state. Use the late and intake rows together for the 1,344 test designs per charge, excluding early rows. Only 832 require replies. Guard here is the S39 one-move rule. The guard field in access is a separate Left/Hull choice. The offline packing check and fit audits are in CheckFair.py.
* S51 uses procure/Edges, Pairs and Costs. The window excludes supported starting budgets. u in Edges is D+b+a−y_c in translated coordinates. The checks, keep and extra columns by tolerance are P, M and M′−M. The capped upper bound is computed only for h=0. Setup records are held fixed. File fees are per eligible window and assume a complete trusted file purchased for the collection. They are not prices per interior vertex. Costs count hypothetical units and are separate from the pound losses.
* S52 supplies the analytical details of three results. CheckPenny, CheckSlots, CheckFair, CheckProcure and CheckPooling in the root can be run directly on the shipped archive. The grouped evidence is sufficient for these checks.

## Sections S43–S47

The release tables provide the cost frontiers. The retention study provides the comparison windows. From Evidence after the earlier tasks, use the following commands in a working copy.

~~~text
python Limits/Dyadic.py
python Limits/Fibonacci.py
python Limits/Precision.py
python Limits/Access.py
~~~

The first four commands regenerate the dyadic, fibonacci, precision and access folders. After all stages Pair.py draws Figures 5–8 and S19–S38. The full driver also rebuilds all earlier figures. Running the five additional checks in the top-level README is independent of running the main driver.

* S43 and Figure S32 use the dyadic loss paths and exact decision trees. Read Summary for all sizes, Instances for compressed parameters, Policies for optimal leaves and Replies for example disclosures. Blank depth fields indicate a size outside the exact tree study.
* S44 and Figure S33 use Scales and Vertices for the first optimal budget, Tolerance for the minimum number of newly prepared assignments within a stated loss. Grid step zero denotes a continuum. Vertex price bounds run from the included lower end to the excluded upper end, with the final grid endpoint included on the first vertex. Scales.earliest is a count and additions lists the indices.
* S45 and Figure S34 distinguish the first feasible budget from its executable list. Consult Probes, Risk, Summary, Six and Witnesses, then run CheckProbes.py separately from the root. Grids and tolerances use pence. Hard limits never receive a tolerance. P2 pays for at most two downward budget tests. Its stopping plan is supplied separately if necessary.
* S46 and Figure S35 use Bills, Routes, Rules and Starts. The tariff is the price charge in point units. Guard in Bills denotes the S41 initial test. Adaptive selects by observable features and early costs. BestTrace is a retrospective lower envelope of the compared procedures. Trusted coordinates change the allowed evidence. Payload bytes are calculated assuming fixed-width identifiers.
* S47 uses existing evidence in S3–S5 and S31–S42. Replication does not recover individual outcomes from grouped records.

## S42

From Evidence, after S41 and with assertions enabled, the driver runs

~~~text
python Limits/Disclosure.py
python Limits/Retention.py
python Limits/EqualWork.py
python Limits/Reserve.py
~~~

* Disclosure.py writes five tables. The eleven regions use exact fractions. All left endpoints are included, as is the right endpoint of the last region. The shifted family represents the loss sequence by integer counts and a short tail. M, the number of firms and some score denominators in the CSVs are arbitrary-precision integers. Preserve their digit strings when importing. The oracle returns one highest-scoring minimizer and its exact score. A final audit can accept any minimum-turnover list with the required proof.
* Retention.py writes seven tables. The panel consists of 1,338 overlapping windows crossed with 15 retention patterns. Summary.csv bundles full, periodic and endpoint designs at each setting. The periodic spacing h4 is the reference. Shift designs keep the record count and move only interior positions. Paired adds each retained local proof. Propagated also applies the initial suffix maximum and then uses local updates. Selected is mix, trained is the separate three-rule selection. Costs at different charges use fixed query sequences.
* EqualWork.py writes two tables. It compares trace identity for direct and vertex-based pricing interval calculations, including the returned caps and values. At the package root TimeEqual.py measures both engines, printing the JSON schema used in EqualTimes.txt. This optional measurement is separate from the deterministic driver. Concurrent machine load can change the order of close timings.
* Reserve.py writes four tables. It counts distinct additional operational lists needed within each budget interval when the future relative price may be any positive number. Existing price-supported assignments can be supplemented. Counts by window cannot be summed to obtain the total storage of a set of screens.
* Three independent standard-library programs are at the package root. CheckDisclosure.py checks loss, ranking and odds conditions, price intersections and both disclosure families. CheckRetention.py checks the panel and timing records and verifies the per-record price envelope. CheckMenus.py reconstructs the grouped minima, recovers support, splits windows at surviving supported points and verifies the eight hardest windows by rational witness prices.

## S41

After the S40 jobs, run the following from Evidence in a disposable copy.

~~~text
python Limits/Protected.py
python Limits/EdgeBench.py
python Limits/Portfolio.py
python Limits/Screen.py
~~~

* Protected.py uses rational arithmetic. It checks mass, top-list gaps, odds and uniform loss for the official vectors. It checks the 480-firm window and an 880m-firm family with constant aggregate scores for the designated assignments. The point oracle returns one minimizing list without a secondary objective. Profiles.csv includes one illustrative member of the second family. Hidden.csv covers all 668 threshold instances.
* EdgeBench.py reads the supported rows of the grouped graded curves. It reduces them to strict vertices, restores adjacent supported ties, and compares the recursion, an exact scan and stored minima. Grouped truth is used for validation. The two exploratory rates are separate from the two specified prices. In Scale.csv direct=0 means the scan length follows analytically. The recursion was executed in every row.
* Portfolio.py checks the direct interval rules, the jump condition and a chronological selection. Labels priority, raw and hull denote First, Left and Hull. Selection.csv uses only the early screens. Distinct.csv retains one row per screen, actual window and retention pattern. Rates.csv reprices fixed traces. It does not reoptimize the policy.
* Screen.py takes only U and L in its prior test. The start must have exact endpoints and inherited lists already passed forward. A flag indicates that the twofold guarantee cannot be inferred from this test. The policy then uses Hull. The subsequent simulated scoring uses saved costs.
* CheckSeparation.py at the package root independently checks the witnesses and menus, 5,684 abstract neighbours, the prior filter, time split and archived medians. The two timing programs at the same level are optional. First and Left use direct interval comparisons. Hull uses a hull algorithm. These are implementation measurements.

## S40

The full driver runs the following programs from Evidence after the S39 jobs.

~~~text
python Limits/Classify.py
python Limits/Matched.py
python Limits/Euclid.py
~~~

* Classify.py recomputes price intervals and the offline minimum. The raw column denotes Left, priority denotes first-open and hull denotes Hull. Each matching step whose true interval meets a later anchor is counted once in discarded. The next point correction gives disc_zero, disc_one or disc_large. Bounds.csv includes overlapping subgroup and total rows. Windows.csv retains all nominal placements even where the actual windows coincide.
* Matched.py calculates the reverse decision-tree boundary in three ways and compares each policy from an identical state under a common charge. Total columns include the common prefix. Columns ending in _res exclude it. Residual ratios compare only with the matching proof convention. A planned skip becomes an actual skip only if the scan has not finished. Retain one row per population, key, seed, start, actual cap count and charge in Windows.csv to reproduce the pooled comparison. The grouping in Sensitivity.csv keeps placements separate.
* Euclid.py solves the rounded problem directly from supported records. Binding varies the revision allowance. Ceiling varies the approval ceiling at the primary revision capacity. Report a strict local miss separately from an incorrect tie. Levels include terminal calls. Scale.csv marks the instances directly enumerated. Larger ones are checked against the constructive optimum. Switching.csv counts handovers relative to an alternative proposed plan.
* At the package root, CheckFrontiers.py implements a separate finite cover solver and checks the reverse strategy. CheckComparisons.py recomputes Tables S104–S107 diagnostics including the effect of deleting a whole screen. Neither script imports the production algorithms. Key 2026 denotes the April 2026 historical cohort H.

## S39

Run the following after the S38 scripts in a working copy of Evidence. The root driver does this automatically and deletes the prior output CSVs in these directories only in its new working copy.

    python -B Limits/Compact.py
    python -B Limits/Selector.py
    python -B Limits/Guard.py
    python -B Limits/Pair.py

Compact.py uses exact cost and approval pairs and retains collinear price ties. In compact, X1 means x and its successor alone. J includes the lowest unconstrained minimizer when feasible. C includes the first supported index at or beyond x. XJC omits the successor. Switch evaluates the unconstrained plan if feasible and otherwise compares X1 and C. Candidate counts exclude obtaining x, reading the price support, or building the lists. K is the full slot count, original is the original move ceiling and loose is a nonbinding move ceiling on the supplied arrays. Bounds evaluates sufficient arithmetic tests only for the original rounded grades. The union of intermediate price failures need not occur at a single allowance. In Common and Sweep the allowance and gaps are in pence. Fractions are stored as exact numerator/denominator strings.

Selector.py holds forward list transfer fixed. Direct, priority, raw and hull correspond to the rows in S39, Table S101. Minimum counts list and proof obligations together. Back_min and back_hull additionally allow lower proofs to pass to earlier caps. Hidden tests the resulting abstract impossibility result by bisection and a finite recursion. Windows uses total caps for start and clips positions at either boundary. The three seeds supply all lists, every fourth, or endpoints only. The 594 starts in each window placement cover the 198 graded screens. The original sample of 644 starts additionally has constructed and Y cases.

Guard.py compares buying a price on predicted coverage, using a point when the open bounds differ by one overall, or entering the minimax policy when one consecutive open block and a known flat tail remain. The minimax statement concerns the block only, with integer charges and all threshold locations possible. The global replay may reach the block after earlier replies. The two modifications retain the baseline behavior at unit charge. Family and Trees record the first low transition, decision costs and independent finite-tree optima. In Family, k=0 denotes points alone when the minimax branch is active. For alpha=1 the replay uses coverage.

Use python CheckExtensions.py from the package root to check every graded suffix directly, the two rate-specific certificates, the selector traces, the shifted window totals, the graded construction and the worst-case block ratios. It imports only Python standard library modules.

## S32 and article Table 3

Search.py reconstructs lower bounds, screen-specific depths, exact ceiling queries, shared-capacity checks and paired construction trials from the same grouped grades. It uses the Release tables and the Decision and Release code, with grouped inputs accessed through Model.records. SearchTimes.csv uses the nine observed trials in search/Observed.csv with host information in Host.json. Query and setup exclude loading, model fitting and operational work. Memory is the packed payload of the arrays. For new timing files use python -B Limits/Search.py --measure PATH_TO_NEW_DIRECTORY. The proof and the search test concern additional approvals. Full assignment construction may still be needed at an identified budget.

## S33 computations and Table S65 in S31.1

Decisions.py regenerates the difference ledger, release decisions, conditional reopening, warning envelopes, alternative orders and costs from the grouped exports. RowsS65 lists changed screens. The last interval of LossEnvelope is unbounded. Figure 3 uses Comparisons/Data/Strata.csv and Limits/robustness/Envelope.csv. ReleaseProbes uses frontier values to evaluate stopping rules. It does not measure execution times. Assignment changes and delayed fallback are hypothetical. The one-endpoint alternative requires solving a fixed-budget problem and may have permission to go outside the menu. The tie orders and omissions are sensitivity checks on the same screens.

## S34 and Figures 7 and S20

Fine.py verifies rational inequalities, generates four gain profiles at six scales and evaluates exact grouped queries, including first hits and proofs. It distinguishes the constructed family from Y. For Y it replays limited access to the witness library and bound coefficients, holding back the final values for scoring. Only YObserved.csv is a frozen clock input in fine. To replace those observations use python -B Limits/Fine.py --measure in a separate copy. Its times exclude original proof-tree construction and the controlled verification of the source. Pair.py draws Figures 5–8 and S19–S38. The controlled verification requirements in Release/README.md also apply here.

## S35 and prices

PriceWindow.py checks a bounded search at nine relative prices using the support menu. It verifies against the full integer arrays and tests arbitrary intervals on small roundable sequences. CostWindows.csv uses 300 pence per approval and 190 per move, with no revision charge. A check counts one normalized objective value at an interpolated budget. The price sweep compares values, without requiring identical optimizers at ties. The driver joins all 57,421 screen and ceiling combinations to the independent costs from Decisions.py.

## Reproducibility

Comparisons/Figures.py draws Figures 1 and 3 and Figures S16 to S18. Run the full driver for the complete set. Table cells and plots are computed from grouped records or the declared constructions. Success on the public replay does not re-estimate the forecasts, relink private outcomes or establish that an agency used the scenario limits.

## Information, score transfer and reuse

Run the scripts with Python from the working copy of Evidence, after Fine.py. The full driver regenerates the numerical tables without relying on their supplied copies.

1. Limits/Information.py computes budget ranges (Intervals), changes hidden gains (Hidden) and compares direct inversion to bisection (Prefix). MiniInputs, MiniProofs and MiniSolutions reconstruct an 80-firm problem with public rational witnesses.
2. Limits/Transfer.py tests score and population changes. In transfer/Summary, K permits up to K moves and original retains the archived move cap. The all-capacity columns refer to K. See Depth and IntakeGrid for binding capacities.
3. Limits/Reuse.py distinguishes 42 source records from 37 memberships. Summary counts records read after sorting, visits, attempts, rejections and evaluations. Capacity includes 768 original approvals. Forward transfer gives the common initial bounds in reuse/Start.csv.
4. Limits/Certify.py reads Start.csv. Schedules and Progress replay decisions to obtain archived proofs. Only posthoc selects records using final outcomes. Intervals, SlopePacking and WitnessCheck test the lower bounds. Use python -B Limits/Certify.py --measure 12 for in-memory replay clocks. The archived observations for Table S83 are in certify/ReplayTimes.txt. The posthoc rule excludes choosing the cover. Generating the original search trees requires controlled data.

The interval proof applies to pointwise rounding of affine bounds. The seven-record bound additionally fixes the archive and the use of ordered substitutions from one record at a time.

## S36

Run the four scripts in the following order from the working copy of Evidence after Certify.py. The main driver executes them before Render.py. Each output directory is rebuilt from the earlier stages and the original inputs. The second check in the package root is independent of the search code.

1. Run python -B Limits/Acquisition.py for input ablations, 184 historical workloads, paired setup costs and raw timing checks. To collect new clocks use python -B Limits/Acquisition.py --measure NewClocks in a separate location. No external creation times are imputed. Only the new searches in Y have measured archive seconds.
2. Run python -B Limits/Proof.py for the exact responses of Theorem 8. The frontiers emulate replies. Each point affects only its cap. A price can certify several counts by rounding but returns one witness. The endpoints start closed. Windows records full, quarter and ends starts. Steps uses local indices on Y. Enumeration verifies the bounded example space by an independent set cover.
3. Run python -B Limits/Policies.py for fixed charges on the Y archive. Uniform sampling is an exact distribution over open caps. The alternative tie convention was chosen retrospectively. Coverage enumerates inherited subsets, not new populations.
4. Run python -B Limits/Robustness.py to compare five scores at common ceilings, delete training dates and select proposals by screen. The recorded warning counts are used only for evaluation. Pound values are illustrative.

Figure 3B uses robustness/Envelope.csv. Figure 6A uses acquisition/Contrast.csv and S19 uses acquisition/Batch.csv and policies/Summary.csv. The standard scripts reproduce the checked records without timing a new experiment.

## S37

Run these four S37 scripts in order from the working copy of Evidence after the S36 calculations. Each script writes CSV files to the corresponding lower-case subdirectory of Limits. The full driver rebuilds all four directories of results. The supplied tables can also be checked independently from the root with python CheckLimits.py.

1. Limits/Choices.py compares the nested sets of proposals and the price menu supplemented by one minimum-turnover candidate. Main and Removal concern observed totals. Grid counts the binding revision capacities. GapRanges records where the menu augmented at the true first feasible budget misses the minimum objective. All losses refer to the same objective at each allowance. The smallest allowances above which there is no loss are 650 and 460 pence for history and the separate intake, respectively. These are sample results.
2. Limits/Inherited.py varies the available lists and then the price records on Y. Reuse and Spread describe the list experiment. ProofCost holds all optimal lists fixed and reports ideal prices, disjoint intervals and covers selected from the archive. A node count measures the size of a stored proof.
3. Limits/Joint.py builds one requirement per open cap. The interval for a missing list uses the smallest minimizing cap at ties. Proof-only intervals use integer rounding. Empty intervals require separate checks. Windows and Summary report the adaptive rule and the minimum in hindsight. Pair and PairInputs give the two indistinguishable starts. Enumeration checks small instances by considering attainable unions of responses.
4. Limits/Charges.py gives the offline minimum at nine relative charges, including equality. Validation gives the additional small-instance checks. The deterministic factor of two applies to equal charges and the specified one-list replies. It does not bound wall-clock time or the cost of acquiring the initial records.

## S38

The root driver runs these three programs in order after Charges.py. The working copy starts without the output CSV files. All comparisons use the original integer data or explicit constructed frontiers.

1. Limits/Neighborhood.py checks the first feasible budget and subsequent consecutive positions. Radius gives counts for the continuous range of nonnegative allowances. Costs compares P2, X and X1 with the complete feasible frontier for the two stated charges. All three keep the supplemented menu. X adds the minimum budget. X1 adds its successor when available. P2 adds the budget reached after two local tests. Positive bill_change means the full solution raises the bill, and loss measures the improvement in weighted cost. Sharp checks that the denominator bound can be attained in a consecutive search.
2. Limits/TransferProof.py uses joint/Bounds and checks all starting states in joint/Windows. In sharing/Windows the column old is the S36 lower bound. The columns optimum and free_optimum are offline requirements under separate and reusable lists. The naive column uses the separate policy with forward transfer enabled. The adaptive column is the hull rule. The initial obligations and their costs can change when reuse is permitted. Ratios always compare algorithms subject to the same rules. The illustrative eight-slot pair is checked at and between price breakpoints.
3. Limits/Tariff.py separates hypothetical charges from request counts. The charged policy buys a price only when the predicted number of certified caps exceeds its charge. This forecast can fail when a reply improves the price objective. Counts of such replies are in shortfall. There is no competitive guarantee claimed for this policy. The offline calculation reduces redundant list obligations before applying the weighted recursion.

CheckTransfer.py is independent of the Limits modules. It prices intervals by selecting a first right endpoint, checks direct unions of reply masks and uses suffix minima for the two economic weights, including a test without menu access. See Results_Index.md at the package root for the map of S38 to data.
