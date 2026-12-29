# How much would the decision weights have to change?

The calculation concerns **Second** at each date's minimum turnover. It tests an ex post change in the value assigned to each firm. It keeps fixed the primary grades, proposal union, budget, reference list and everything else that determines feasibility. A count payment may vary by date. All utility values below are millionths of a projected warning. The stress test uses real-valued additive weights. It does not assume that fitted probabilities or model parameters can be adjusted independently in practice.

The highest coverage among optimal lists stays at **88** for any allowed radius below 96 when all weights may vary, or below 99.5 when only outsiders' weights may vary. At the respective boundary, **89** becomes attainable with a suitable choice among tied lists. The statements concern the maximum over all allowed perturbations and payments. An arbitrary perturbation can lower coverage.

## Run from this directory

Python 3.10 or later suffices. Leave assertions enabled. Each script accepts a path to `Research_Data.json` as its first argument. The default path points to the bundled original release in `Original/Data`.

```powershell
python dates.py
python radius.py
python verify.py
```

- `dates.py` reconstructs date-specific minimum turnovers, individual reach and the exclusion tests from `Scope`, `Marked`, `Issued` and `Precedence`. Its recorded output is [dates.json](dates.json).
- `radius.py` enumerates all admissible lists containing the focal warning. It derives the best perturbation for each count, with a separate optimization over rivals. Its recorded output is [witness.json](witness.json). To regenerate that file in PowerShell 7, run `python radius.py | Set-Content -Encoding utf8 witness.json`.
- `verify.py` independently checks the stored lower and upper certificates from `AprilInputs` and the dated quotas. It directly enumerates subsets within the four cells, uses a different recursion for their combinations and imports no functions from the first two scripts. It verifies all 14 ties, linear bonus intervals and lower exclusions. It reads `witness.json` from this directory. Use `python verify.py` after regenerating that file.

Data release checks apply to the supplied grouped records. The result does not verify firm linkage, reconstruct the original forecasts, or establish that these scores are accurate. The principal calculation uses the complete April input distribution, including the columns that need not appear in an unperturbed optimum. No reduced optimization certificate is reused to eliminate candidates after changing the weights.

## Exact result for a fixed outside count

Let $i$ be the focal outsider. Write $q(T)=|T\setminus U|$ and $v(T)=\sum_{j\in T} v_j$. Let $A$ contain all firms whose values may change, including $i$. Use either the full population or all outsiders. Write $d_A(S,T)=|(S\triangle T)\cap A|$. For a fixed count $q$ and feasible lists, the required radius is

$$
r_q(A)=\min_{T\ni i,\ q(T)=q}\ 
\max_{S\not\ni i,\ q(S)=q}
\frac{[v(S)-v(T)]_+}{d_A(S,T)} .
$$

The empty inner maximum is zero and the empty outer minimum is infinite. The denominator is positive because $i$ belongs to exactly one list and may change. The list $T$ has to tie or beat every list omitting $i$. If another list containing $i$ beats $T$, the objective of admitting $i$ is still attained. A payment by count cancels within $q$.

For any vector with $|\eta_j|\le e$ on $A$ and zero elsewhere, the advantage of $T$ over $S$ can increase by at most $e\,d_A(S,T)$. Choosing $+e$ on $T\cap A$ and $-e$ on $A\setminus T$ attains these bounds simultaneously for all $S$. This proves both directions. An arbitrary payment can favor the chosen count over every other count because the family is finite. The unrestricted radius over such payments is therefore $\min_q r_q(A)$. A linear bonus may require more in general. The witnesses at $q=6$ below also admit a linear bonus, proving equality here.

The move charge is constant at a fixed turnover. Perturbations apply to the selection weights in the objective. A common shift of both utility endpoints of each firm gives the same change in the objective up to a constant depending only on the fixed reference. The basic calculation imposes no total or fitted-model restrictions. All three roles of eligibility, forecast value and evaluation outcome stay separate.

## Counts and thresholds for April 2022

| New outsiders $q$ | Distinct lists containing the warning | All weights | Outsider weights only |
|---:|---:|---:|---:|
| 1 | 16,145 | 154 | 213 |
| 2 | 254,673 | 154 | 177 |
| 3 | 1,041,627 | 133 | 133 |
| 4 | 1,240,233 | 1,339/6 | 1,339/4 |
| 5 | 353,615 | 133 | 133 |
| 6 | 15,966 | **96** | **199/2** |
| 7 | 24 | 2,009/2 | 1,600 |
| **Total** | **2,922,283** | | |

At $q=0$ the warning cannot enter. The two smallest radii occur at $q=6$ and admit the same reference perturbation pattern on the eligible coordinates. The forced list has value 4,645,087 before the perturbation and slack 21 in the integer grade requirement. With all weights adjustable, a binding rival has original value 4,645,279. The difference is 192 on two changed firms. With just outsider weights adjustable, a binding rival has value 4,645,286. The difference is 199 on two changed outsiders. The highest original value at this count without the warning is 4,645,358. The rival that binds after the perturbation can differ from the original maximizer.

The linear bonus intervals for these particular perturbations are $[2157,4070]$ and $[2342,7599/2]$, respectively. A bonus of 3,000 per outsider in April 2022 lies strictly inside both. Leave all other dates unchanged with zero payments. A tie at the radius permits the additional warning. If only integer changes are allowed, the first possible radii are 96 and 100. Above a threshold, an extra positive increase on the focal weight alone can separate lists containing it from lists omitting it. The smallest bonus on that single firm with all other weights fixed is 266, which answers a different question.

## Preserving aggregate decision weights

At the minimizing count, the thresholds still apply if the sum of the additive weights is required to remain constant, even separately within the union and outside it. In each cell, every firm whose grade differs from the cutoff grade by more than 1,972 has constant membership across all feasible lists. Moving it across the boundary would exhaust more than the entire grade slack by itself. There are only 105 positions inside the union and 49 outside it that pass this necessary test. Apply the signed perturbations to these positions and distribute the opposite net sum over the 368 fixed positions inside and 4,086 fixed positions outside, separately in each group. For an outsider-only perturbation, leave the entire union untouched. Each balancing shift has magnitude at most the radius. It contributes the same amount to every comparison list or to none of them. The released original values range from 189 to 46,323, so these two minimizing constructions preserve the range $[0,10^6]$. This concerns aggregate selection weights. It does not preserve the parameters, fit or calibration of any underlying forecasting model.

## Why the warning count can rise

The 21 dates have 504 potential warnings. The proposals cover 88. At the minimum turnover, only twelve missed warnings are individually reachable. Eleven require the exclusion of a same-cell outsider with at least as high a grade and a strictly higher decision weight. Their smallest unavoidable loss in such a comparison is 1,204. A two-firm exchange can narrow that difference by at most twice the perturbation radius. Consequently none of the eleven can be optimal below 602. These are lower bounds, not individually exact radii for the eleven.

For every date, `dates.py` reconstructs each attainable vector of cell counts and uses the highest grades left after forcing the required firms. It verifies all 1,488 individually reachable outsiders in the released priority table. If an outside warning is attainable, each of its predecessors is attainable by itself because a same-cell replacement preserves quotas and weakly increases the grade. This permits a complete predecessor check using the released priority table. The first allowed gap comes from relaxing the requirement that all predecessors with larger gaps be present. At threshold zero the focal firm alone passes among the twelve.

For April 2022 the 2,061 groups in `AprilInputs` expand to 4,608 positions, including 473 firms in the proposal union. Only cell counts $(252,142,51,16)$ can meet the target at 461 seats, 16 approvals and 67 moves. The maximum grade total exceeds 4,437,896 by 1,972. The `Marked` histogram and `AprilInputs` agree on all counts by cell, grade and outside status. Two inside warnings occur, one in cell 0 at grade 8,726, the other in cell 1 at grade 5,923. Omitting the first sacrifices at least $8726-631=8095$ grade units. Omitting the second sacrifices at least $5923-4017=1906$. Admitting the focal firm in cell 0 sacrifices at least $696-319=377$. Because the latter two constraints occur in different cells, their losses add. The sum 2,283 exceeds the available slack. Thus every feasible list containing the focal warning retains both inside warnings. None of the other five outside warnings on this date is reachable. April coverage can rise from two to three and total coverage from 88 to 89.

## Reading the certificates

Sort the groups by cell ascending and by grade, unperturbed weight, outsider indicator and focal indicator descending. Expand multiplicities to distinct positions indexed from zero. Equal positions denote interchangeable firms for optimization. Take the highest grades in each cell as a starting list using the fixed cell counts above. Each `toggle` array records positions whose membership changes. The `drop` and `add` records have the fields cell, grade, value, outside indicator and focal indicator. The `blockers` arrays are alternative lists omitting the firm, represented by the same toggles.

For the lower bound, every admissible list $T$ including the firm has at least one saved same-count blocker $S$ satisfying $v(S)-v(T)\ge r_q(A)d_A(S,T)$. The verifier checks this by complete traversal of feasible combinations. For the upper bound, the chosen $T$ attains the same best perturbed value as the best excluding list. The verifier checks all other counts when intersecting the conditions on the linear bonus. It uses exact integer arithmetic after clearing denominators. A missing linear interval rules out a linear bonus for that particular witness, without ruling out all other witnesses at that radius.

An unchanged list on a different date preserves the recorded outcome for that date. The calculation is retrospective and target-specific. It does not predict which firm deserves a new score or estimate the likelihood of a realized benefit.

