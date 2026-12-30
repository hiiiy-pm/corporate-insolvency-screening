# Deadline decisions and retrospective comparisons

Run Reproduce.py at the package root. Each module also accepts an explicit package path and --out for an alternate result directory. For Summaries.py and Figures.py, use --out alone. Figures.py also reads the sibling Release/tables/Cases.csv. Keep the Evidence directory layout intact. The default Data folder contains grouped observations, computed resources and saved reports. Work on copies when running individual modules.

## Choices and outcomes

The rule named Reselect in the article appears as Exact in the data. At the 90% scenario the six rules use the same cells, slots, move limit, initial approvals and prompt release capacity. Keep attains the maximum grade sum at the fewest moves at the initial cap. Supported searches all supported budgets, including collinear points, with a separate price per screen. Amended chooses from the same menu but allows further authorization of the selected assignment. It breaks ties in additional approvals by fewer moves and then the earlier generating cap. Exact minimizes extra approvals and then moves over all assignments. Matched raises each score floor to Keep's own attained score. Cost minimizes 300 times extra approvals plus 190 times moves with ties settled by fewer approvals. All six prefer the greatest grade sum at the generating cap and turnover. Within equal grades they prefer cutoff changes and use the specified order.

In Policies.csv, profile_cap generates the list and D plus extra authorizes it. Revisions are moves minus D minus extra. Scores before rescaling are integer units within a screen. Outcomes.csv stores rescaled sums and ex post counts. Each row corresponds to one screen, policy and tie order. Its input order is the main analysis. Each historical screen also has an archived tie key and a finer logistic score. The April intake uses input order only. In Summary.csv later_subset is nested inside history, and vintage denotes the separate intake. The suffix _x measures differences from Exact. Other paired losses and gains use Keep. Strata.csv compares each screen's Exact score with Keep before grouping the policies.

## Files in order of execution

1. CapacityAudit.py recomputes all 101 capacity percentages and all binding integer revision limits. In Binding.csv, binding_budgets is the number of nonnegative capacities below M minus D. The numerator amended_hits counts capacities requiring more approvals than Exact after supplementary authorization. The Target table uses one fifth of the slot count, with a move limit equal to the slots. The Shared table conditions comparisons on feasibility. Examples checks the parameter family for k from 1 to 100.
2. ScreenAudit.py generates the six assignment specifications for each screen using only grades and capacities. It verifies the original minimum remains feasible after increasing the floor to Keep's score.
3. CostAudit.py changes the unit costs of approvals, moves and revisions. All nine examples have approval cost at least revision cost. An authorized price plan is charged for all additional approvals. Costs exclude the common original approvals. Only the 300, 190, 0 rule is linked to court outcomes.
4. CheckOptima.py builds separate integer models in CP-SAT, with a 30-second limit per solve and one worker. It certifies the baseline maximum score, both score-floor optima and the illustrative cost optimum on each of 198 inputs. IntegerCheck and CheckCost record the resulting certificates. The timed trials in Decision/Times.csv are a separate analysis.
5. Summaries.py joins policies and grouped outcomes, then writes Summary and Strata. The linked totals in Outcomes.csv are inputs. The optional controlled program below can regenerate them.
6. PriceCheck.py verifies the approval-gap formula without importing any project code. For lengths from one to six it tests every vector of successive drops with components from zero to four. Prices are bounded by direct rational inequalities and approvals are enumerated. These integer sequences test algebraic identities and need not arise from real lists.
7. Runtime.py summarizes archived timings using medians across three trials per profile before summarizing across profiles. Figures.py generates Figures 1, 3, S16, S17 and S18. It also reads the search and decision tables under Limits. Render.py calls it after staging the other panels.

## Optional controlled verification

The default analysis uses no firm identifiers. To rebuild the outcome export, first complete the grouped replay. From the root of the unmodified replication package, run the following in an authorized environment with the inputs in Inputs.md. The final argument names the working data location from the grouped run.

~~~text
python Evidence/Comparisons/OutcomeAudit.py ARCHIVE PANELS INDEX LATE --out Check/Evidence/Comparisons/Data
python Evidence/Comparisons/Summaries.py --out Check/Evidence/Comparisons/Data
~~~

ARCHIVE contains the numbered historical panel folders 83 to 87. PANELS contains the 14 April panel files. INDEX identifies 18 dated court shards with relative paths and hashes. LATE is the late publication extract. The program builds assignments before reading their hits. It verifies each baseline against Decision/Linked.csv and the historical event archives. It uses the eligible six-month judgment window and eight-month publication window. A warning requires strictly more than 30 days. Replaying grouped outputs does not re-estimate firm models or identify real authorization times. The resource scenarios were developed after linkage.
