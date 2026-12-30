# Inputs and scope of verification

## Unit of analysis and time window

One historical screen is a cohort on a decision date, with its own slots, target and limits. Repeated firms, shared dates and repeated comparisons of the same ruling are retained. There are 184 screens, 31 dates and 16 cohorts. The later subset consists of the last 16 screens. The April 28, 2026 intake uses separate firms. The main endpoint requires the first eligible opening judgment after the screen and within six calendar months, publication within eight months and a lead strictly greater than 30 days after release. For the April intake, the cutoffs are October 28 and December 28, 2026. Short-horizon files use other explicitly named windows. They do not enter the equal-horizon comparison.

## Public source records

* [BODACC](https://www.data.gouv.fr/datasets/bodacc) and [DILA historical publications](https://echanges.dila.gouv.fr/OPENDATA/BODACC/) supply French legal notices. The application uses the decision date, judgment date and publication date separately. Appendix S3 specifies eligibility and field transformations.
* [BPI Challenge 2012](https://doi.org/10.4121/uuid:3926db30-f712-4394-aebc-75976070e91f) and [BPI Challenge 2017](https://doi.org/10.4121/uuid:5f3067df-f10b-45da-b98b-86ae4c7a310b) supply the original financial workflow logs. The XES archives are separate from the grouped timing files. Evidence/Controlled/PairedLog.py and Evidence/Validation/Workflow.py implement the two analyses.
* [Baseline data and code](Evidence/Original/) supply the grouped inputs and routines for the extended calculations.

## Restricted reconstruction

Individual histories, event keys, firm-level decision masks, employee-level logs and historical training panels are excluded to limit reidentification. The grouped run does not depend on these files. For researchers with the same prepared inputs, the following procedure regenerates the new paired comparison. Use a fresh restricted copy of the working tree. Keep working copies separate from dated evidence.

1. Set PANEL_ROOT to the archive root. It contains Index.csv with kind, file and sha256 for dated registry and court shards, together with registry.parquet and court.parquet for the late extracts. The historical masks and monthly training extracts described in Evidence/README.md are needed to reconstruct exclusions.
2. Set HISTORY to the directory of historical decision panels. Its numbered project folders 82 through 87 contain the data subdirectories. The historical comparison reads inputs_KEY.parquet with sid, cell and s, and event_KEY.parquet with sid and lead. The four cells have the same definition as the paper. Assigning a new input order can change which tied firms are selected.
3. Set GROUPED to the absolute path of the working Evidence/Bilateral directory and add Evidence/Original/Code to the Python module search path. The historical audit and full intake pipeline are documented in Evidence/README.md. For vintage decisions already sealed, set FRENCH_VINTAGE to their panels_month directory with PKEY.parquet and LKEY.json. The coverage script only reads the sealed files. Each P file uses the firm key as index and contains at least cell and s. Each L file gives k, d, rmin and g.
4. Run python Evidence/Controlled/Vintage/ChannelCoverage.py. It writes ChannelPaired.csv, ChannelBlocks.csv and IntakeGrades.csv in the working Bilateral directory. The first has 792 comparisons, the second contains frequencies without cohort keys inside each of three time blocks, and the last contains counts by quota cell and score for the separate intake. Run IntakeAudit.py and ArticleTables.py in Bilateral to recheck these inputs. Running the grouped driver on the original distribution uses the supplied tables.

A historical checksum records a particular extraction. A current registry download may differ after corrections. Reconstructing every individual forecast requires the historical estimation panels and linkage keys. This package provides grouped verification and controlled processing code, without claiming that later public extracts reproduce the original linked microdata.

The earlier monthly-processing scripts use the historical folder layout. For these optional programs place the dated index and its relative shards in the working Controlled directory, expose the historical numbered panels under Controlled/panels and include Controlled and Original/Code on the module search path. R2_LOCKS denotes the earlier sealed monthly panel directory. ArchiveIndex.csv lists the source shard basenames and digests. It is a reference manifest. Replace the basenames by the corresponding relative paths to make Index.csv in an authorized workspace. Keep private files separate from all grouped deliveries.

## Linkage for the release experiments

The aggregate analyses use the data in this package. The independent controlled builder in Evidence/Decision/LinkedInputs.py accepts three arguments. Supply the prepared archive root, the historical panel root and an output directory distinct from the distributed inputs. The first two follow Evidence/Controlled/Calibrate.py. The archive contains Index.csv, indexed court shards, court.parquet for the last publication increment, earlier training and exclusion panels, and the sealed April files under r4/field/panels_month. Historical inputs and outcomes are under the numeric prefixes 83 through 87 of the prepared panel archive. The script checks 18 indexed court files and 71 April hashes. The late increment is separate. Exclude linked files and any firm identifiers from distribution. The published grouped data do not reconstruct the raw judicial archive or identify delays at an actual review desk.

## Outcome verification for the policy comparison

Evidence/Comparisons/OutcomeAudit.py separately verifies the reconstructed lists. Use the historical panels, sealed April panels, index and latest court increment described above. Evidence/Comparisons/README.md gives the command and the identifiers of the six policies. The grouped route reads Data/Outcomes.csv as an input. It can reconstruct the resource choices, resummarize the warning totals, and check agreement with the original two plans. The historical and April records needed to reconstruct each firm's membership and outcome are excluded.

## Joint limits, list construction and numerical certificates

Read Evidence/Release/README.md for the source roles, scripts, seals and additional court extract. The 30 adjacent screens cover five 2026 dates. They share 2,949 firms with the 28 April analysis. They are an exploratory comparison. Protected forecasts and earlier witness archives are required for source-level validation of the proof coefficients. The offline replay uses the supplied grouped inputs and rational coefficients.

## Additional evidence for resource limits

Limits uses the archived historical profiles, supported indices, grouped outcomes and approved inputs described above. No new personal records are required. Each unit is a screen under specified limits. The 24 synthetic cases and the cost windows are diagnostics, not new observations. Observed.csv and YObserved.csv contain measured clock readings. The grouped calculations take the validity of the supplied list certificates and affine bounds as inputs. The generator and all rational verification inputs for the constructed cases are public in this archive.

## Score transfer and reuse of evidence

Transfer.py uses dated score fits and the intake already described. A search grid is a sensitivity exercise with repeated capacities on the same screen. Reuse.py and Certify.py use Seeds.json, Cuts.json.gz, Receipts.csv and the initial columns of Certified.csv. The Y replay takes validity of the supplied inequalities as given. The public miniature in Limits/information has its own generated inputs and checks every retained official composition with an explicit probability vector. The arbitrary-scale examples are mathematical constructions.

## Section S36. Acquisition costs and information access

S36 uses no additional firm identifiers or linked records. Limits/acquisition/Observed.txt contains the measured cumulative times for prefix construction and requests. Host.txt records the computing environment and random seed. These raw files are inputs. Batch, ByScreen and Repeats are recalculated. Each timed method receives the initial approval cap, move limit, workload and grouped grades. No clocks are available for building the 42 original Y records. The complete supported menu in this comparison is recovered from the finished frontier and is a retrospective benchmark.

Proof.py uses the reference values as an oracle emulator for exact, single-response requests. Its policy uses only current incumbents, bounds and replies. These calls have no timing interpretation. Policies.py instead uses the archived records. The two information models are different. The 16 constructed examples are a subset of the earlier stress design. Robustness.py uses prior mature dates to update scores. Refits, budget grids and proposal sets on the same screens are dependent sensitivity tests.

## Section S37. Grouped frontiers and inherited evidence

S37 reuses grouped frontiers for the 184 historical screens, 14 separate intake groups, 16 constructed ranges and population Y. The 89,052 binding capacities are repeated choices within screens. The two 80-firm examples are constructions. Joint.py generates their grade profiles and records the common initial information. For a price request, one list at the smallest minimizing cap is returned. The oracle can read true scores to generate a reply. The adaptive policy sees the specified initial state and the replies to date. The offline minimum can use the completed frontier.

The archived affine bounds and node counts are treated as inputs. The inherited subsets are sensitivity tests. The price of a point or a price reply is an assumed cost in the model. The archive contains no observation of its original acquisition time. No additional identities, forecasts or realized outcomes are required.

## Section S38. Local search and proof transfer

S38 adds no linked records. The local search uses the 198 existing graded frontiers and the corresponding initial approval and move limits in Release/tables/Curves and Cases. All screens receive the complete supported menu, including ties, before the local additions. CheckTransfer.py also measures the loss from removing the menu. The 85 to 95 percent comparison uses every binding integer revision capacity between the two rounded limits. The cash bill excludes the common initial approvals. A nonnegative allowance is a scenario weight per extra approval. Money in CSV fields is in pence unless otherwise indicated.

The reuse policy reads the initial upper and lower bounds in Limits/joint/Bounds. The reply simulator uses the true turnover to return one list at the smallest minimizing cap. At a larger cap that list is still feasible. No new proof passes from a point to another cap. The hull used for choosing a request never supplies proof. Prices have ten relative charges in the sensitivity analysis, expressed in point checks, not observed times. The 408 active starts use 140 distinct keys. The small integer instances and the sharpness examples are constructions.

## Section S39. Alternative scores, selection and safeguards

S39 reuses the existing grouped exports only. Compact.py reads the 198 original grade profiles, reconstructs four alternative score specifications from the same grouped inputs as Transfer.py, and uses the 24 constructed arrays and the certified Y frontier. A binding comparison has integer revision capacity from zero through one less than initial turnover minus initial approvals. This excludes the nonbinding endpoint. The original move ceiling can shift the first feasible index in a sensitivity calculation. The retention proxy rescales the slope-based forecast before rounding. It repeats 86,889 model-limit results in the present data. There are no new firms or labels, and no outcomes are assigned to new counterfactual lists.

Selector.py uses joint/Bounds.csv and Release/tables/Cases.csv and Curves.csv. Prices in a shifted window optimize within the window only. Each window has its own endpoint information and offline benchmark. Counts from overlapping windows must not be pooled as new observations. The counterexamples in selectors are abstract arrays. Separately, joint/Pair.csv gives the 80-firm screening example for the tight equal-cost guarantee. Only the reverse-transfer sensitivity propagates point proofs to tighter caps.

Guard.py uses the same 644 starts as Tariff.py and the same positive integer charges. Its threshold family is synthetic. CheckExtensions.py verifies a two-grade realization given in S39. No administrative cost or solver time was estimated for these queries. Query counts treat an incumbent as a usable list and charge only for new replies. Access to the starting evidence is a separate input.

## Section S40. Matched comparisons and exact search

S40 uses Release/tables/Cases.csv and Curves.csv, the existing response profiles and incumbent records, and the grouped policies and outcomes in Comparisons/Data. Euclid.py passes only the ordered support records to its cost calculation. It uses complete arrays as a comparator and to test the rounding assumption. The rates in Tests.csv are in pence. Prices 225/4 and 3865/78 were selected after the common-rate analysis. Switching.csv uses fixed plans and an illustrative extra handover charge.

Classify.py and Matched.py access the true window for simulated replies and ex post scoring. A decision uses only the permitted bounds and previous replies. A row for a different seed, window or charge can represent the same underlying screen. The shape experiments also include generated arrays (seed 614), the eleven-cap example and the two realizable lower-bound instances. CheckFrontiers.py uses seed 417 for additional initial proof vectors. No live query cost, linked individual records or additional forecast fits enter S40.

## S41

Protected.py needs no empirical input. Its masses are expressed in millionths. The 480-firm witness and the growing family are constructions. The neighbouring arrays in CheckSeparation.py are abstract oracle tests. They are not a frequency estimate. The probabilities of the official list and the objective scores have different roles.

Portfolio.py, Screen.py and the two timing programs use the existing joint bounds, grouped graded curves and classifications. The three choices are estimated only on screens through 10 April 2022. Active starts exclude already closed designs. The same screen can supply several starts, so paired differences and screen deletion totals accompany pooled counts. EdgeBench.py uses ordered support, two ceilings and price fractions. It reconstructs all rounded values for the table alternative. No firm outcomes enter the selection of the audit rule. Runtime records describe local replay with no live service or separate firm-level list generation.

## S42

The extensions use the same official witnesses and grouped inputs as S34 and S41. For the small disclosure example a diagnostic at the penultimate cap reveals the threshold when both a maximum-score tie rule and the exact aggregate are available. In the shifted example a query reveals a side of the threshold. Scores and gains use millionths. The initial high list is feasible across the interior, with no secondary optimality requirement on inherited lists. Counts use arbitrary-precision integers.

Rules trained on the first 120 historical screens are evaluated on the later 64 and the 14 intake screens. They share nine test dates. Each of the twelve bundles includes 1,344 designs before removing closed starts. A storage record is a cap position and does not imply distinct membership. The lower proof at a retained position is included only when specified. Counterfactual charges and record costs are illustrative.

For the minimum menu calculation, the main, binding, ceiling and all-interval rows weight decisions differently. They come from the same 198 curves. Prices are positive ratios after eliminating the common cost. An assignment available at a smaller budget can be supplemented but its membership must remain unchanged. The representative examples use zero-based additional-approval indices.

## Sections S53–S59

All three experiments in S57–S59 start from grouped evidence. The decision-level observations remain the screens in Release/tables/Cases.csv and Curves.csv. Individual firms are not new observations when a budget, price, evidence reach or clip changes. The grid cases and the broad slope checks are deterministic mathematical constructions. The 455 selected within-edge requests have strictly positive optimal loss under the two-place limit. They are a subset of 93,736 decisions. The five positive main requests are analyzed separately. These are procurement scenarios without observed approval fees.

The endpoint calculation assumes a known rounded frontier for computing a decision. The proof experiment accepts only the explicitly priced evidence and given endpoint records. It permits temporary witnesses outside the execution reserve. If a reviewer accepts the structural calculation itself as proof of attainability, the four-list requirement does not follow. LogPairTimes.txt records local processor, software and raw repeats for the optional timing exercise.

## Sections S60–S62

The scripts for S60–S62 use only grouped curves, decision tables and integer parameters in the three appendix sections. No new court outcomes or administrative prices were collected. A window indexes a decision at specified resource limits. Several windows can describe the same screen. The early and later groups use the April 2022 cutoff chosen during analysis. The separate intake is a different set of firms. Its 114 positive single-edge windows belong to one screen.

Anchor.py generates the additional grid and tests each clip twice. The rule comparisons are exploratory. DirectWitness.py takes the optimum for a fixed pair as its starting point and separately checks which optimal pairs require fewer witnesses. JointAudit.py fixes execution lists and changes the proof service. In every shared pool the requests are known together. Prices are hypothetical and no certificate travels between screens.

## Sections S63–S65

Span.py uses the same two-grade construction as S49 and the integer parameters printed in S63. Stop.py uses the support edges in Release/tables/Curves.csv and the two designs in Limits/ceilings/Plans.csv. Changing the tariff holds the French firms and resource frontiers fixed. The 18 settings are exploratory. The timing observations are machine dependent.

PoolAudit.py fixes the additional lists returned for each request and assumes the desk knows its entire request set. The positive subset includes five main requests. The zero subset covers the other 58,999. Dollar or pound values cannot be inferred from the proof units. The support treatment accepts an archived point's membership of the lower convex envelope without demanding a new purchase. It does not grant an archive-completeness certificate or an interior attaining list. The two-place limit applies separately to each request. Joint purchases can be stored without a capacity charge. No panel represents an observed audit policy.

## Sections S66–S67

Both studies reuse the same grouped decisions and introduce no new firm observations. Band.py and Near.py keep the ceiling windows and supported heights fixed. Band changes the upper endpoint only, with L = 300 and B = 190 pence. A certified endpoint identifies a necessary part of an optimum. It does not quantify an improvement in value. Near keeps the original S58 neighborhood. The additional pair in the Plus column was chosen after inspecting earlier errors. All price changes are sensitivity tests.

Early.py holds the S65 execution budgets, transfers and menus of admissible global prices fixed. Each screen is one pool. We compare search procedures under identical rights and then vary the rights and their cost. Of 1,584 combinations of screen, proof fee and evidence rule, 908 have no residual requirements. The lower bound uses only disjoint point intervals and admissible price overlaps. Matching the upper bound certifies the proposal even when many orders tie. Positive gaps trigger the exact fallback. The optional verification fee covers the entire archive of a single screen and supplies only the support bounds in S65. A tie is resolved without payment. No fee is an observed institutional charge.

## Sections S68 and S69

PathAudit.py reuses S65 thresholds and S67 fees and disclosures. The three scopes are overlapping views of the same 59,004 requests. The restart was designed after inspecting the two gaps under full pooling. The three-job example and graph size tests use specified thresholds. For the five block examples in S68.7, EmbeddedAudit.py constructs the firms and derives the thresholds from their scores. It needs no data files. In S68.8 the same script generates 1,070 firms on a second frontier and varies the pool of requests. SparseAudit.py applies the S68.7 construction to a seventh population of 950 firms, two ceilings and the same two disclosure rules. All seven populations are separate from the French screening data. GapAudit.py holds the three-edge frontier of S68.5 fixed and supplies thresholds independent of any choice of execution lists. It varies the two middle thresholds over all integers above the right record and no higher than their respective true heights. Both scripts read the grouped screen inputs used by PrefixAudit.py. The 798 French inputs count scopes and disclosure rules before fees. AblateNear.py uses the S66 clips and tariffs without selecting on positive loss or prior misses. Multiple tariffs are within-screen sensitivity analyses.
