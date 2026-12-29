"""Exact resource frontiers, price support and screening assignments.

Yongye Huang and Zhining Wang
Exception budgets and reassignment in fixed-capacity corporate insolvency screening

Run python Reproduce.py from the code folder for the article tables and figures.
Run python Screening.py to check the grouped results. Section S10 of the
online appendix describes the data and the limits of replication.
The reader looks in ../Data first and also supports a flat download.

Optional switches can be combined.
    --milp       Check the H frontier by independent integer programming.
    --consensus  Recover conditional coverage limits and tie distributions.
    --orders     Verify priority ceilings and values at fixed outside counts.

The fitting and decision functions accept new, user-supplied inputs.
    fit_grades, graded_screen, priced_screen
    screen_reversals, screen_increment, screen_warnings
    screen_protected, screen_entry, screen_priorities

admission_losses prices mandatory inclusion. order_curve and common_curve
evaluate retrospective limits. matched_handoffs and reciprocal_work build
worker comparisons. Monetary calculations use integer pence or rational
values. The priced solver uses zero-based positions.

Figures.py renders the article and appendix figures independently.
"""

import hashlib
import json
from collections import Counter
from fractions import Fraction as R
from heapq import heappop, heappush
from itertools import combinations
from math import ceil as round_up
from math import factorial
from pathlib import Path


def canonical(plan, seats, approvals):
    """Earliest official list for the given operational plan (Theorem 5)."""
    plan = set(plan)
    if approvals < 0 or len(plan) != seats or any(i < 1 for i in plan):
        raise ValueError("Use positive ranks, the stated number of seats and a nonnegative budget.")
    scheduled = set(range(1, seats + 1))
    entering = sorted(plan - scheduled)
    leaving = sorted(scheduled - plan, reverse=True)
    shared = max(0, len(entering) - approvals)
    return (scheduled - set(leaving[:shared])) | set(entering[:shared])


def ordered_assignment(scores, seats, approvals, moves, official):
    """Maximize the sum in the entire predecessor family of one feasible list.

    Scores are in incumbent order. Return None for an impossible move count.
    Feasibility of the supplied official list is an input assumption.
    """
    n = len(scores)
    official = set(official)
    if len(official) != seats or not official <= set(range(1, n + 1)):
        raise ValueError("Invalid official list.")
    if not 0 <= moves <= min(seats, n - seats) or approvals < 0:
        return None
    base = set(range(1, seats + 1))
    h = max(0, moves - approvals)
    if h > len(official - base):
        return None

    def select(pool, marked, sign):
        # Items stay available once their rank is reached. The final slots are free.
        ends = [j for j, i in enumerate(pool, 1) if i in marked]
        limits = ends[len(ends) - h :] + [len(pool)] * (moves - h)
        heap, chosen, start = [], set(), 0
        for end in limits:
            for rank in range(start, end):
                i = pool[rank]
                heappush(heap, (-sign * scores[i - 1], rank, i))
            chosen.add(heappop(heap)[2])
            start = end
        return chosen

    inc = select(range(seats + 1, n + 1), official - base, 1)
    dep = select(range(seats, 0, -1), base - official, -1)
    return (base - dep) | inc


def minimum_turnover(scores, seats, target, approvals, family):
    """Return a minimum and implementing lists, or None for an infeasible target.

    Supply all maximal official lists for a global answer. With a restricted
    family the result applies only to their predecessor sets.
    """
    family = tuple(map(set, family))
    for r in range(min(seats, len(scores) - seats) + 1):
        for official in family:
            plan = ordered_assignment(scores, seats, approvals, r, official)
            if plan is not None and sum(scores[i - 1] for i in plan) >= target:
                return r, plan, canonical(plan, seats, approvals)
    return None


def resource_test(bounds, approvals, turnover, revisions):
    """Three-way feasibility for an integer interval of caps (Theorem 6).

    bounds maps each approval cap from D through R to (lower, upper) moves.
    An unresolved decision requires a tighter certificate at the stated cap.
    """
    d = min(approvals, max(bounds))
    if d < min(bounds):
        return "infeasible"
    low, high = bounds[d]
    cap = min(turnover, d + revisions)
    if low > cap:
        return "infeasible"
    return "feasible" if high <= cap else "unresolved"


def price_bounds(bounds, price):
    """Return the minimum linear bill's lower and upper bounds."""
    return tuple(min(v[k] + price * d for d, v in bounds.items()) for k in (0, 1))


def regret_bounds(bounds, approval, rates, fee=0):
    """Bound worst-case regret, charging a fee for a revision, in pence."""
    direct = max(bounds)

    def bill(d, side, b):
        return approval * d + b * bounds[d][side] + (fee if d < direct else 0)

    best = {(s, b): min(bill(d, s, b) for d in bounds) for s in (0, 1) for b in rates}

    def solve(s):
        return min((max(0, max(bill(d, s, b) - best[1 - s, b] for b in rates)), d) for d in bounds)

    return solve(0), solve(1)


def issue_threshold(bounds, approval, low, high):
    """Issue fee in pence at which direct repair is a minimax choice."""
    direct = max(bounds)

    def solve(side):
        def saving(d, rate):
            return approval * (direct - d) - rate * (bounds[d][side] - direct)

        best = max(saving(d, low) for d in bounds)
        return max(min(saving(d, low), R(best + saving(d, high), 2)) for d in bounds)

    return solve(1), solve(0)


DATA_SHA256 = "e42415cd85b974471756b3603e609183d2dbd834a7a751d32e1958474c7d1e59"


def load_data():
    """Load the released grouped data, with Git newline conversion allowed."""
    directory = Path(__file__).resolve().parent
    candidates = [p / "Research_Data.json" for p in (directory.parent / "Data", directory)]
    paths = [p for p in candidates if p.is_file()]
    if not paths:
        raise FileNotFoundError("Place Research_Data.json in ../Data or next to Screening.py.")
    for path in paths:
        raw = path.read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(raw).hexdigest() == DATA_SHA256:
            return json.loads(raw)
    raise ValueError("Research_Data.json differs from the article release. Check the download.")


def rows(book, name):
    """Return field-labelled records from one named dataset, in original order."""
    section = book["datasets"][name]
    return [dict(zip(section["fields"], r, strict=True)) for r in section["records"]]


def french(book):
    points = rows(book, "Frontier")
    assert len(points) == 12
    for x in points:
        bound = R(x["intercept"]) - x["approvals"] * R(x["slope"])
        assert max(x["direct_moves"], round_up(bound)) == x["moves"]
        assert x["official_changes"] == x["moves"] - x["approvals"] and x["excess"] >= 0
        assert x["hits"] - x["from_hits"] == x["gained"] - x["lost"] == x["net"]
    for x in rows(book, "Targets"):
        assert x["prior_upper"] < x["target"] <= x["witness_value"]
    paired = rows(book, "Comparisons")
    assert all(x["net"] == 0 for x in paired if x["ref"] == "canonical")
    assert sorted(x["net"] for x in paired if x["ref"] == "greedy") == [0] * 9 + [
        1,
        1,
        2,
    ]
    bounds = {
        x["approval_cap"]: (x["lower_moves"], x["feasible_moves"]) for x in rows(book, "Envelope")
    }
    assert set(bounds) == set(range(768, 1011))
    assert sum(a == b for a, b in bounds.values()) == 51
    assert resource_test(bounds, 817, 1039, 221) == "infeasible"
    assert resource_test(bounds, 818, 1039, 221) == "feasible"
    for p in map(R, ["1/2", "9/10", "1", "11/10", "29/25", "6/5", "5/4", "3/2", "2", "3", "15"]):
        low, high = price_bounds(bounds, p)
        assert low == high
        if 1 <= p <= R(5, 4):
            assert low == 1049 + 807 * p
    assert bounds[805] == (1052, 1052) and bounds[804][0] > 1052
    assert bounds[803][1] + bounds[807][1] < 2 * 1052
    low, high = regret_bounds(bounds, 300, (190, 760))
    assert low[0] == high[0] == 2920
    assert issue_threshold(bounds, 300, 190, 760) == (47310, 47310)
    external = rows(book, "Transfer")
    assert len(external) == 243 and len({x["id"] for x in external}) == 47
    assert all(x["lower_moves"] == x["moves"] and x["approvals"] <= x["cap"] for x in external)
    print("Twelve French minima, 47 transfer problems and the GBP 473.10 threshold verified.")


def policy_contrasts(book):
    obs = rows(book, "Policies")
    for x in obs:
        assert x["net30"] == 30 * x["pence"] + x["fee30"] * x["B_edits"]
    groups = {}
    for x in obs:
        cell = groups.setdefault((x["year"], x["cap"], x["fee30"]), {})
        assert x["policy"] not in cell
        cell[x["policy"]] = x
    assert len(groups) == 150 and len(obs) == 1980
    for (_, _, fee), cell in groups.items():
        assert len(cell) == (26 if fee == 0 else 10)
        base = cell["B"]
        for name, x in cell.items():
            assert all(x[k] == base[k] for k in ("n", "events", "slots", "approvals", "moves"))
            assert x["hits"] - base["hits"] == x["B_in"] - x["B_out"]
            if name != "B":
                assert x["net30"] <= cell["Paid"]["net30"] <= base["net30"]
    zero = {(x["year"], x["policy"]): x for x in obs if x["fee30"] == 0 and x["cap"] == "wide"}
    for prefix, first, last, totals in [
        ("US", 2017, 2022, (87248, 87236, 87236)),
        ("US", 2023, 2024, (39251, 39276, 39276)),
        ("FR", 22, 26, (4577, 4604, 4603)),
        ("FR", 20, 21, (914, 921, 920)),
        ("OS", 25, 25, (10, 11, 11)),
    ]:
        annual = [prefix + str(i) for i in range(first, last + 1)]

        def total(name, key, annual=annual):
            return sum(zero[year, name][key] for year in annual)

        assert tuple(total(k, "hits") for k in ("B", "M", "Pair")) == totals
        for year in annual:
            for key in ("n", "events", "slots", "approvals", "moves"):
                assert (
                    len({zero[year, k][key] for k in ("B", "M", "Pair", "MeanValue", "AllPairs")})
                    == 1
                )
        if prefix == "FR" and first == 22:
            assert total("M", "pence") - total("Pair", "pence") == 89604
            assert total("M", "pence") - total("MeanValue", "pence") == 74226
            assert total("MeanValue", "hits") == 4605 and total("AllPairs", "hits") == 4608
    print("Same-resource policy comparisons verified.")


def county_menu(book):
    """Reconstruct integer scores and test the finite price certificates."""
    p = rows(book, "Profiles")
    cols = list(p[0])[2:]
    assert len(p) == 98 and len(cols) == 20
    Q = {int(a["rank"]): [int(a[k]) for k in cols] for a in p}
    c = {int(a["rank"]): int(a["half"]) for a in p}
    a = rows(book, "Plans")
    n = len(a)
    assert n == 7053
    J = range(n)
    K = range(20)
    b, m = 5813, 5859
    S = []
    C = []
    d = []
    Y = []
    T = []
    for j, v in enumerate(a):
        assert int(v["plan"]) == j
        I = [int(v["change" + str(k)]) for k in range(1, 11)]
        assert len(set(I)) == 10 and max(I[:5]) <= 313 < min(I[5:])
        S.append(tuple(sum(Q[i][k] * (1 if i > 313 else -1) for i in I) for k in K))
        T.append({x for x in Q if x <= 313} ^ set(I))
        C.append(sum(c[i] for i in I) + 600)
        d.append(int(v["B_edits"]))
        Y.append(int(v["coverage"]))
        assert C[-1] == int(v["pence"])
    for j in J:
        assert len(T[j] - T[b]) == d[j] and len(T[j] - T[m]) == int(a[j]["M_edits"])
        for k in range(7):
            assert S[j][k] - S[b][k] == int(a[j][cols[k]])
    H = [j for j in J if Y[j] >= Y[b] and C[j] < C[b]]
    assert len(H) == 342 and sum(C[j] <= C[m] for j in H) == 272

    def dominant(i, j):
        return all(x > y for x, y in zip(S[i], S[j]))

    def mix(j, wt):
        assert all(sum(w * (S[i][k] - S[j][k]) for i, w in wt) > 0 for k in K)

    def bill(i, f):
        return C[i] + d[i] * f

    def allowed(i, f):
        return bill(i, f) <= min(bill(m, f), bill(b, f))

    assert [j for j in H if not any(C[i] <= C[j] and dominant(i, j) for i in J)] == [
        1918,
        6990,
    ]
    assert Y[6990] == 12381 and C[6990] == 2247
    for value in (0, 1):
        v = [
            (3 * s[3] + 2 * s[8]) * (319 if value else 1) - value * 50000 * x for s, x in zip(S, C)
        ]
        assert v[6990] > max(v[:6990] + v[6991:])
    # Closed cost intervals include the non-saving endpoints for a conservative exclusion.
    live = []
    gaps = {}
    for j in H:
        l = R(0)
        u = R(C[b] - C[j], d[j])
        if d[j] == 2 and C[j] > C[m]:
            continue
        if d[j] > 2:
            u = min(u, R(C[m] - C[j], d[j] - 2))
        if d[j] < 2:
            l = max(l, R(C[j] - C[m], 2 - d[j]))
        if l > u:
            continue
        live.append(j)
        for i in J:
            if not dominant(i, j):
                continue
            if d[i] == d[j] and C[i] <= C[j]:
                l = u + 1
                break
            if d[i] > d[j]:
                l = max(l, R(C[j] - C[i], d[i] - d[j]))
            if d[i] < d[j]:
                u = min(u, R(C[i] - C[j], d[j] - d[i]))
            if l > u:
                break
        if l <= u:
            gaps[j] = (l, u)
    assert len(live) == 274 and gaps == {207: (13, 20), 1918: (0, 5), 5496: (1, 26)}
    for j, wt in [(207, [(b, 2), (5496, 1)]), (1918, [(176, 5), (1983, 1), (6012, 1)])]:
        mix(j, wt)
        for f in gaps[j]:
            assert all(allowed(i, f) for i, w in wt)
            assert sum(w * (bill(i, f) - bill(j, f)) for i, w in wt) <= 0
    j = 5496
    f0 = R(129127, 53939)
    x = [37594 * (S[0][k] - S[j][k]) + 70284 * (S[5503][k] - S[j][k]) for k in K]
    assert min(x) == 0 and x.count(0) == 1 and x[5] == 0
    for f in [0, f0]:
        assert all(allowed(i, f) for i in [0, 5503])
        assert 37594 * (bill(0, f) - bill(j, f)) + 70284 * (
            bill(5503, f) - bill(j, f)
        ) == 107878 * (f - f0)
    for f in [f0, 5]:
        diff = [4 * (S[i][5] - S[j][5]) - 107878 * (bill(i, f) - bill(j, f)) for i in J]
        assert max(diff) == 0 and [i for i in J if diff[i] == 0] == (
            [0, j, 5503] if f == f0 else [j]
        )
    assert [min(C[i] for i in J if d[i] == k) for k in range(7)] == [
        2250,
        2230,
        2198,
        2193,
        2194,
        2197,
        2234,
    ]
    assert max(d) == 6 and [i for i in J if d[i] == 2 and C[i] == 2198] == [j] and Y[j] == 12381
    for ref in [b, m]:
        assert 319 * min(S[ref][k] - S[j][k] for k in K) > 52 * 10000

    # Proof tokens compare rival mixtures against the seven original forecasts.
    for ceiling, count in [(2250, 342), (2242, 272)]:
        tested = 0
        for j, record in enumerate(a):
            token = record["proof" + str(ceiling)]
            assert bool(token) == (j in H and C[j] <= ceiling)
            if not token:
                continue
            terms = [tuple(map(int, o.split("x"))) for o in token.split()]
            assert all(w > 0 and i != j and C[i] <= ceiling for i, w in terms)
            assert sum(w * (C[i] - C[j]) for i, w in terms) <= 0
            for k in range(7):
                assert sum(w * (S[i][k] - S[j][k]) for i, w in terms) > 0
            tested += 1
        assert tested == count
    assert dominant(5503, 5496)
    assert all(allowed(5496, f) for f in (f0, 5, 26))
    print("All 7,053 plans and the support interval [129127/53939, 26) verified.")


# Outward-rounded interval arithmetic for Appendix B.
F = R


def ceil(a, b):
    return -((-a) // b)


def context(bits):
    Q = 1 << bits

    class I:
        __slots__ = ("a", "b")

        def __init__(self, a, b):
            assert a <= b
            self.a = a
            self.b = b

        def __neg__(self):
            return I(-self.b, -self.a)

        def __add__(self, x):
            x = asI(x)
            return I(self.a + x.a, self.b + x.b)

        __radd__ = __add__

        def __sub__(self, x):
            return self + -asI(x)

        def __rsub__(self, x):
            return asI(x) + -self

        def __mul__(self, x):
            x = asI(x)
            z = [a * b for a in (self.a, self.b) for b in (x.a, x.b)]
            return I(min(z) // Q, ceil(max(z), Q))

        __rmul__ = __mul__

        def inv(self):
            assert self.a > 0
            return I(Q * Q // self.b, ceil(Q * Q, self.a))

        def __truediv__(self, x):
            return self * asI(x).inv()

        def __rtruediv__(self, x):
            return asI(x) * self.inv()

        def inside(self, a, b):
            assert F(a) * Q < self.a <= self.b < F(b) * Q, (self.show(), a, b)

        def show(self):
            return [self.a / Q, self.b / Q]

        def pair(self):
            return [self.a, self.b]

    def asI(x):
        if isinstance(x, I):
            return x
        assert not isinstance(x, float)
        z = F(x) * Q
        return I(z.numerator // z.denominator, ceil(z.numerator, z.denominator))

    def interval(x, y):
        return I(asI(x).a, asI(y).b)

    m = 1
    while F(1, 200) ** m / factorial(m) > F(1, Q):
        m += 1
    z = sum(F(-1, 200) ** i / factorial(i) for i in range(m))
    E = interval(z - F(1, Q), z + F(1, Q))

    def f(x):
        return E * x / (1 - (1 - E) * x)

    def df(x):
        d = 1 - (1 - E) * x
        return E / (d * d)

    def ddf(x):
        d = 1 - (1 - E) * x
        return 2 * (1 - E) * E / (d * d * d)

    def h(x):
        return 21 * x / (20 + x)

    def ell(x):
        return 20 * x / (21 - x)

    def phi(x):
        assert 0 < x.a <= x.b < Q // 16
        p = x
        r = asI(0)
        # Tail after j >= ceil(bits/4) has size below one unit.
        for j in range(2, (bits + 3) // 4 + 1):
            p = p * x
            r = r + p / j
        return I(r.a, r.b + 1)

    def d(x):
        return x / (1 - x)

    A, B, L = map(asI, [".03", ".0011", ".0002"])
    P, H = f(A), h(L)

    def data(x):
        m = A + 2 * x + 6 * B + L
        T = P + m / 10000
        c = (m - T - P - H - f(x)) / 6
        return m, T, c

    const = phi(P) + phi(H) - phi(A) - 6 * phi(B) - phi(L)

    def price(x):
        _, T, c = data(x)
        return const + phi(T) + phi(f(x)) + 6 * phi(c) - 2 * phi(x)

    def audit():
        outer = interval(".02957499", ".02957601")
        x = interval(".029575", ".029576")
        m, T, c = data(x)
        c += interval(-F(1, 10**12), F(1, 10**12))
        c.inside(".001097", ".001100")
        f(B).inside("0", ".001095")
        H.inside(".000209", ".000211")
        # Selected variable, nonselected variable, top pin and both reserve groups.
        assert f(outer).b < P.a < P.b < T.a < T.b < h(outer).a and H.b < c.a
        assert c.b < min(h(B).a, P.a) and c.a > f(B).b
        for z in [A, B, L, outer]:
            assert ell(z).b < f(z).a and f(z).b < h(z).a
        lam = 1 / (1 - T) - 1 / (1 - c)
        lam.inside(".028", ".031")
        assert (1 / (1 - c) - lam).a > 0
        for u, s in [
            (A, asI(".0292")),
            (outer, asI(".0299") + interval(-F(1, 10**12), F(1, 10**12))),
            (B, (m - asI(".0292") - 2 * asI(".0299") - L) / 6),
            (L, L),
        ]:
            assert ell(u).b < s.a <= s.b < h(u).a and s.b <= A.a
        assert (m - asI(".0292") - 2 * asI(".0299") - L).b < (6 * asI(".0292")).a
        deriv = d(T) / 5000 + d(f(x)) * df(x) + d(c) * (2 - F(1, 5000) - df(x)) - 2 * d(x)
        gain = df(x) * (d(f(x)) - d(c))
        deriv.inside("-.031", "-.028")
        gain.inside(".028", ".031")
        df(outer).inside(".99", "1.01")
        ddf(outer).inside("0", ".011")
        # The transfer to an unboxed reserve saves over 4.8e-9 per seat.
        saving = asI(".000006") * (d(c - asI(".000001")) - d(H + asI(".000006")))
        saving.inside(".0000000048", ".000000006")
        left = price(asI(".029575"))
        right = price(asI(".029576"))
        left.inside(".00000002", ".00000003")
        right.inside("-.000000006", "-.000000004")
        return {
            "scale": Q,
            "left": left.pair(),
            "right": right.pair(),
            "derivative": deriv.pair(),
            "coefficient": gain.pair(),
            "excess_saving": saving.pair(),
            "pin": P.pair(),
            "chosen": T.pair(),
            "reserve": c.pair(),
            "small": H.pair(),
            "df": df(outer).pair(),
            "ddf": ddf(outer).pair(),
        }

    return audit


def small_instance_check():
    """Enumerate every earlier-closed family in Section S2.6 of the online appendix."""
    c = Counter()

    def earlier(a, b):
        return all(i <= j for i, j in zip(sorted(a), sorted(b)))

    for n in range(2, 7):
        for k in range(1, min(3, n - 1) + 1):
            plans = [frozenset(x) for x in combinations(range(1, n + 1), k)]
            base = plans[0]
            families = [frozenset()]
            for plan in plans:
                prev = frozenset(p for p in plans if p != plan and earlier(p, plan))
                families += [f | {plan} for f in families if prev <= f]
            for f in families[1:]:
                c["families"] += 1
                last = [s for s in f if not any(s != u and earlier(s, u) for u in f)]
                for x in plans:
                    least = min(len(x - s) for s in f)
                    for d in range(k + 1):
                        assert (frozenset(canonical(x, k, d)) in f) == (least <= d)
                        c["canonical"] += 1
                for weights in [
                    list(range(n)),
                    [i % 2 for i in range(n)],
                    [6, 2, 4, 1, 0, 7][:n],
                ]:

                    def value(z, weights=weights):
                        return sum(weights[i - 1] for i in z)

                    for z in sorted(set(map(value, plans))):
                        triples = {
                            (len(x - s), len(x - base), len(s - base))
                            for x in plans
                            if value(x) >= z
                            for s in f
                        }
                        pareto = {
                            v
                            for v in triples
                            if not any(
                                v != u and all(x <= y for x, y in zip(u, v)) for u in triples
                            )
                        }
                        D = min(v[0] for v in triples)
                        R = min(v[1] for v in triples)
                        theory = set()
                        for d in range(D, R + 1):
                            count = min(r for e, r, m in triples if e <= d)
                            theory.add((d, count, count - d))
                            r, T, S = minimum_turnover(weights, k, z, d, last)
                            assert (
                                r == count
                                and value(T) >= z
                                and frozenset(S) in f
                                and (len(T - S), len(T - base), len(S - base)) == (d, r, r - d)
                            )
                            c["solutions"] += 1
                        assert theory == pareto
                        c["frontiers"] += 1
                    for s in last:
                        for d in range(k + 1):
                            for r in range(min(k, n - k) + 1):
                                ans = ordered_assignment(weights, k, d, r, s)
                                optimum = max(
                                    (
                                        value(x)
                                        for x in plans
                                        if len(x - base) == r
                                        and any(len(x - y) <= d and earlier(y, s) for y in f)
                                    ),
                                    default=None,
                                )
                                assert (value(ans) if ans is not None else None) == optimum
                                c["ordered"] += 1
    assert (c["families"], c["canonical"], c["ordered"], c["frontiers"]) == (
        160,
        8042,
        8922,
        3451,
    )
    print("Small instances agree on all 3,451 complete resource frontiers.")


def grade_witness(grades):
    """Check every permissible official boundary subset using exact rational bounds."""
    unit, odds, rho = 10**6, R(21, 20), R(1, 200)
    assert all(0 < u < unit and old in (0, 1) and w > 0 for u, old, w in grades)
    n = sum(w for u, old, w in grades)
    k = (n + 9) // 10
    assert sum(w * old for u, old, w in grades) == k
    cut = min(u for u, old, w in grades if old)
    assert cut >= max(u for u, old, w in grades if not old)
    total = sum(w * u for u, old, w in grades)
    gap = R(total, n * 1000 * unit)
    lower = sum(w * u for u, old, w in grades if u < cut)
    sent = sum(w * (3 - 2 * old) for u, old, w in grades if u == cut) * gap / 2
    assert lower > 0
    mass = loss = R(0)
    buckets = Counter()
    lo_in, hi_out = 1, 0
    for u, old, w in grades:
        f = R(u, unit)
        # Outside grades cannot cross the cutoff grade, even at the odds limits.
        if u != cut:
            hi, lo = max(u, cut), min(u, cut)
            assert hi * (unit - lo) > odds**2 * lo * (unit - hi)
        if u > cut:
            v = f
        elif u == cut:
            v = f - (3 - 2 * old) * gap / 2
        else:
            v = f + sent * u / lower
        assert 0 < v < 1 and 1 / odds <= v * (1 - f) / (f * (1 - v)) <= odds
        mass += w * v
        # log(x) <= x - 1 on both loss branches, including the event charge.
        loss += w * max(f / v - 1 - rho, (1 - f) / (1 - v) - 1)
        buckets[old, int(u == cut)] += w
        if old:
            lo_in = min(lo_in, v)
        else:
            hi_out = max(hi_out, v)
    assert mass == R(total, unit) and lo_in - hi_out >= gap and loss <= 0
    return buckets, total, gap, loss


def quota_frontier(grades, scores):
    """Independent count-table certificate. No optimizer or row identifiers."""
    buckets, total, gap, loss = grade_witness(grades)
    pools, counts = {key: [] for key in buckets}, Counter()
    raw = base = 0
    for old, band, s, w in scores:
        assert 0 < s < 10**6 and w > 0
        counts[old, band] += w
        pools[old, band].extend([s * (1 - 2 * old)] * w)
        raw += w * s
        base += old * w * s
    assert counts == buckets and max(x[2] for x in scores) * total < raw * 10**6
    # Prefixes of the unconstrained merge. At a binding cap take exactly d outsiders.
    from itertools import accumulate

    pre, whole, far = {}, {}, {}
    for old in (0, 1):
        mix = []
        for b in (0, 1):
            pool = pools.get((old, b), [])
            pool.sort(reverse=True)
            pre[old, b] = list(accumulate(pool, initial=0))
            mix.extend((s, 1 - b) for s in pool)
        mix.sort(key=lambda t: (-t[0], t[1]))
        whole[old] = list(accumulate((t[0] for t in mix), initial=0))
        far[old] = list(accumulate((t[1] for t in mix), initial=0))

    def best(old, r, d):
        if far[old][r] <= d:
            return whole[old][r]
        return pre[old, 0][d] + pre[old, 1][r - d]

    def gain(r, d):
        return best(0, r, d) + best(1, r, d)

    limit = min(len(whole[j]) for j in (0, 1)) - 1
    full = max(gain(r, limit) for r in range(limit + 1))
    direct = next(r for r in range(limit + 1) if 2 * gain(r, limit) >= full)
    width = min(buckets[j, 1] for j in (0, 1))
    frontier = {}
    for d in range(direct + 1):
        lo, hi = 0, min(limit, width + d)
        while lo < hi:
            r = (lo + hi) // 2
            if gain(r, d) < gain(r + 1, d):
                lo = r + 1
            else:
                hi = r
        if 2 * gain(lo, d) < full:
            continue
        lo, hi = 0, lo
        while lo < hi:
            r = (lo + hi) // 2
            if 2 * gain(r, d) >= full:
                hi = r
            else:
                lo = r + 1
        r = lo
        before, after = gain(max(0, r - 1), d), gain(r, d)
        assert 2 * after >= full and (r == 0 or 2 * before < full)
        root = r - 1 + R(full - 2 * before, 2 * (after - before)) if r else R(0)
        assert r == round_up(root)
        frontier[d] = (r, 2 * before - full, 2 * after - full, root)
    assert list(frontier) == list(range(min(frontier), direct + 1))
    return frontier, (base, full, total, raw, gap, loss)


def support_gaps(frontier):
    """Distance from each integer solution to the lower convex hull in move units."""
    hull = []
    for d, value in sorted(frontier.items()):
        r = value[0]
        while len(hull) >= 2:
            x, u = hull[-2]
            y, v = hull[-1]
            if (v - u) * (d - y) < (r - v) * (y - x):
                break
            hull.pop()
        hull.append((d, r))
    gaps = {d: R(0) for d, r in hull}
    for (x, u), (y, v) in zip(hull, hull[1:]):
        assert u >= v
        for d in range(x + 1, y):
            gaps[d] = frontier[d][0] - u - R((v - u) * (d - x), y - x)
    assert all(0 <= gaps[d] <= row[0] - row[3] < 1 for d, row in frontier.items())
    return gaps


def stopping_check(scores, full):
    """Recover the greedy comparison and its last removable official trades."""
    # Identifiers are irrelevant here. Scores within a tied cell are identical.
    scheduled, inside, weight = [], [], []
    for old, band, s, w in scores:
        scheduled.extend([old] * w)
        inside.extend([band] * w)
        weight.extend([s] * w)
    ids = range(len(weight))
    original = {i for i in ids if scheduled[i]}
    ranked = sorted(ids, key=lambda i: (-weight[i], -scheduled[i]))
    fixed = {i for i in original if not inside[i]}
    border = [i for i in ranked if inside[i]]
    official = fixed | set(border[: len(original) - len(fixed)])
    inc = sum(weight[i] for i in original)
    utility = sum(weight[i] for i in official)
    assert len(official - original) == 1345
    entries = [i for i in ranked if i not in official]
    leaves = [i for i in reversed(ranked) if i in official]
    d = 0
    while 2 * (utility - inc) < full:
        utility += weight[entries[d]] - weight[leaves[d]]
        d += 1
    assert d == 1006 and 2 * (utility - inc) - full == 17171
    assert all(not inside[i] and not scheduled[i] for i in entries[:d])
    assert all(not inside[i] and scheduled[i] for i in leaves[:d])
    # These inequalities rule out reversals even under different tie orders.
    assert weight[entries[d - 1]] > max(weight[i] for i in border if i not in official)
    assert weight[leaves[d - 1]] < min(weight[i] for i in border if i in official)
    added = sorted(weight[i] for i in official - original)
    dropped = sorted((weight[i] for i in original - official), reverse=True)
    losses = [x - y for x, y in zip(added, dropped)]
    assert min(losses) > 0 and sum(losses[:34]) == 8572
    assert 17171 - 2 * sum(losses[:34]) == 27
    assert 17171 - 2 * sum(losses[:35]) == -1295
    print("The last 34 boundary trades can be omitted. A 35th would miss the target.")


def check_grades(book):
    """Reconstruct the full attainable frontier and its price implications."""
    grades = [tuple(x.values()) for x in rows(book, "Grades")]
    scores = [tuple(x.values()) for x in rows(book, "Scores")]
    frontier, stats = quota_frontier(grades, scores)
    base, full, total, raw, gap, loss = stats
    stopping_check(scores, full)
    prices = support_gaps(frontier)
    curve = rows(book, "Curve")
    assert len(frontier) == len(curve) == 930
    assert {x["cap"] for x in curve} == set(frontier)
    for x in curve:
        d = x["cap"]
        r, before, after, root = frontier[d]
        assert (r, r - d, before, after) == (x["moves"], x["revisions"], x["prior"], x["excess"])
        assert R(x["price_num"], x["price_den"]) == prices[d]
    efficient = [d for d in frontier if d == min(frontier) or frontier[d][0] < frontier[d - 1][0]]
    assert (len(efficient), sum(prices[d] > 0 for d in efficient)) == (192, 78)
    assert max(prices[d] for d in efficient) == R(7, 8)
    assert max(prices.values()) == R(49, 50)
    assert sum(g > 0 for g in prices.values()) == 325
    direct = max(frontier)

    def saving(d, b):
        return 300 * (direct - d) - b * (frontier[d][0] - direct)

    for x in rows(book, "Charges"):
        b = x["b_pence"]
        opt = max(frontier, key=lambda d: saving(d, b))
        assert (opt, frontier[opt][0], saving(opt, b)) == (x["cap"], x["moves"], x["switch_pence"])
        assert x["cost_pence"] == (300 + b) * direct - saving(opt, b)
    a = max(saving(d, 190) for d in frontier)
    h = max(saving(d, 760) for d in frontier)
    threshold = max(min(saving(d, 190), R(a + saving(d, 760), 2)) for d in frontier)
    regret = min((max(a - saving(d, 190), h - saving(d, 760)), d) for d in frontier)
    assert (a, h, threshold, regret) == (233270, 194320, 213795, (5590, 1133))
    trial = rows(book, "Trial")
    scheduled = {x["endpoint"]: x["hits"] for x in trial if x["plan"] == "Scheduled"}
    for x in trial:
        assert x["hits"] - scheduled[x["endpoint"]] == x["gained"] - x["lost"]
        assert x["lower"] <= x["hits"] <= x["upper"] <= x["events"]
        assert R(str(x["gbp"])) * 100 == 300 * x["approvals"] + 190 * x["moves"]
        value = R((2 * base + full + x["excess"]) * total, 2 * raw * 10**6)
        assert abs(float(value) - x["projection"]) < 1e-10
        if x["plan"] in ("Least approval", "Staff price", "First minimum", "Direct"):
            d = x["approvals"]
            assert frontier[d][0] == x["moves"] == x["official"] + d
            assert frontier[d][2] == x["excess"]
    for x in rows(book, "Handovers"):
        assert abs(x["other_min"] - x["same_min"] - x["delta_min"]) < 1e-10
        assert abs(x["delta_min"] * 56 / 60 - x["delta_eur"]) < 1e-10
    print(f"H: gap {float(gap):.9g}, loss upper bound {float(loss):.9g}.")
    print("All 930 H minima verified. Among 192 two-resource optima, 78 lack a price.")
    print("With uncertain UK rates, direct repair enters at GBP 2,137.95.")
    return scores, frontier


def integer_check(scores, frontier):
    """Optional independent MILP check. Requires numpy and scipy with milp."""
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp

    old, band, s, w = np.array(scores, dtype=np.int64).T
    k = old @ w
    full = np.sort(np.repeat(s, w))[-k:].sum() - s @ (old * w)
    obj = 1 - old
    mat = np.vstack([1 - 2 * old, (1 - band) * obj, (1 - band) * old, 2 * s * (1 - 2 * old)])
    for d in range(min(frontier) - 1, max(frontier) + 1):
        lc = LinearConstraint(mat, [0, -np.inf, -np.inf, full], [0, d, d, np.inf])
        fit = milp(
            obj,
            integrality=np.ones(len(w)),
            bounds=Bounds(0, w),
            constraints=lc,
            options={"mip_rel_gap": 0.0},
        )
        if d < min(frontier):
            assert fit.status == 2
            continue
        assert fit.status == 0
        x = np.rint(fit.x).astype(np.int64)
        assert (0 <= x).all() and (x <= w).all() and obj @ x == frontier[d][0]
        balance, entering, leaving, target = mat @ x
        assert balance == 0 and max(entering, leaving) <= d and target >= full
    print("Independent MILP agrees at all 930 caps and rejects the preceding cap.")


def sharpness():
    """Check finite members of the tight example, using exact score units."""
    for n in (2, 3, 11, 97):
        k = 3 * n + 1
        grades = [(20000, 1, k), (20000, 0, k), (10000, 0, 8 * k)]
        # Common level 5,000. Gain units n and 2n+1. Scaling preserves all choices.
        scores = [
            (1, 1, 5000, k),
            (0, 1, 5000 + n, k),
            (0, 0, 5000 + 2 * n + 1, n),
            (0, 0, 5000, 8 * k - n),
        ]
        front, _ = quota_frontier(grades, scores)
        assert (min(front), max(front)) == (0, n)
        assert support_gaps(front)[n - 1] == R(n - 1, n)
    print("Sharpness examples verified.")


"""Two ordered quota lists and the exact path for a binary secondary objective."""


def valid_counts(counts, totals, approvals, moves):
    return (
        totals[0] - counts[0] <= approvals
        and counts[3] <= approvals
        and counts[2] + counts[3] <= moves
    )


class PriorityPath:
    """Presort categories once. Each flow step examines at most 16 pairs."""

    def __init__(self, cells, seats, approvals):
        self.cells = [sorted(pool, key=lambda a: (-a[0], a[2])) for pool in cells]
        self.totals = [len(pool) for pool in cells]
        self.seats = seats
        self.d = approvals
        assert self.totals[0] + self.totals[1] == seats
        self.bins = [[[], []] for _ in range(4)]
        self.pre = [[0] for _ in range(4)]
        self.marks = [[0] for _ in range(4)]
        for j, pool in enumerate(self.cells):
            for v in pool:
                self.bins[j][v[1]].append(v)
                self.pre[j].append(self.pre[j][-1] + v[0])
                self.marks[j].append(self.marks[j][-1] + v[1])
        inc = sorted(
            (s, int(j == 0), -int(key), j)
            for j in (0, 1)
            for s, flag, key, i in (
                self.cells[j][::-1][:approvals] if j == 0 else self.cells[j][::-1]
            )
        )
        ent = sorted(
            (-s, int(j == 3), int(key), j)
            for j in (2, 3)
            for s, flag, key, i in (self.cells[j][:approvals] if j == 3 else self.cells[j])
        )
        self.initial = [[self.totals[0], self.totals[1], 0, 0]]
        for a, b in zip(inc, ent):
            if a[0] + b[0] >= 0:
                break
            counts = list(self.initial[-1])
            counts[a[-1]] -= 1
            counts[b[-1]] += 1
            self.initial.append(counts)

    def solve(self, moves, target2, select=True, history=False):
        """Maximize the flagged count at twice-score threshold target2."""
        counts = list(self.initial[min(moves, len(self.initial) - 1)])
        used = [self.marks[j][q] for j, q in enumerate(counts)]
        score = sum(self.pre[j][q] for j, q in enumerate(counts))
        if 2 * score < target2:
            return None
        steps = []
        origin = (sum(used), 2 * score - target2)
        prev = 0
        while True:
            best = None
            for leave in range(4):
                n0 = counts[leave] - used[leave]
                if not n0:
                    continue
                rm = self.bins[leave][0][n0 - 1]
                for enter in range(4):
                    available = self.bins[enter][1]
                    if used[enter] >= len(available):
                        continue
                    ct = list(counts)
                    ct[leave] -= 1
                    ct[enter] += 1
                    if not valid_counts(ct, self.totals, self.d, moves):
                        continue
                    add = available[used[enter]]
                    cost = rm[0] - add[0]
                    label = (cost, ct[2] + ct[3], enter, leave)
                    if best is None or label < best:
                        best = label
            if best is None:
                next_margin = None
                break
            cost, change, enter, leave = best
            assert cost >= prev
            prev = cost
            next_margin = 2 * (score - cost) - target2
            if next_margin < 0:
                break
            score -= cost
            counts[leave] -= 1
            counts[enter] += 1
            used[enter] += 1
            if history:
                steps.append((sum(used), 2 * score - target2, cost, enter, leave))
        pick = None
        if select:
            pick = [
                v[3]
                for j in range(4)
                for tag in (0, 1)
                for v in self.bins[j][tag][: (used[j] if tag else counts[j] - used[j])]
            ]
            assert len(pick) == self.seats
        return dict(
            count=sum(used),
            moves=counts[2] + counts[3],
            score=score,
            margin=2 * score - target2,
            next_margin=next_margin,
            selected=pick,
            steps=steps,
            original=origin,
            approvals=max(self.totals[0] - counts[0], counts[3]),
        )

    def fewest(self, lower, upper, target2):
        demand = self.solve(upper, target2, False)["count"]
        a, b = lower, upper
        while a < b:
            r = (a + b) // 2
            mid = self.solve(r, target2, False)
            if mid is not None and mid["count"] >= demand:
                b = r
            else:
                a = r + 1
        sol = self.solve(a, target2, True, True)
        assert sol["moves"] == a and sol["count"] == demand
        return sol


def exhaustive_paths():
    """Independent enumeration, including zero slack, ties, empty pools and caps."""
    from itertools import combinations
    from random import Random

    rng = Random(814)
    checks = examples = 0
    for n in range(5, 13):
        for _ in range(65):
            k = rng.randint(1, n - 1)
            left, right = rng.randrange(k + 1), rng.randrange(n - k + 1)
            d = rng.randint(0, k)
            code = [0] * left + [1] * (k - left) + [2] * right + [3] * (n - k - right)
            q = [rng.randint(0, 9) for _ in code]
            flag = [rng.randrange(2) for _ in code]
            cells = [
                [(q[i], flag[i], i, i) for i, j0 in enumerate(code) if j0 == j] for j in range(4)
            ]
            opt = PriorityPath(cells, k, d)
            feasible = []
            for plan in combinations(range(n), k):
                included = set(plan)
                lost = sum(i not in included for i in range(left))
                gained = sum(i in included for i in range(k + right, n))
                if max(lost, gained) > d:
                    continue
                feasible.append(
                    (sum(flag[i] for i in plan), sum(q[i] for i in plan), sum(i >= k for i in plan))
                )
            for r in range(min(k, n - k) + 1):
                pool = [x for x in feasible if x[2] <= r]
                best = max(x[1] for x in pool)
                for z in sorted({0, 2 * best, 2 * best + 1, rng.randint(0, 2 * best)}):
                    ok = [t for t in pool if 2 * t[1] >= z]
                    s = opt.solve(r, z)
                    if not ok:
                        assert s is None
                    else:
                        assert (s["count"], s["score"]) == max(t[:2] for t in ok)
                        finish = opt.fewest(0, r, z)
                        assert (finish["count"], -finish["moves"], finish["score"]) == max(
                            (c, -moves, score) for c, score, moves in ok
                        )
                    checks += 1
            examples += 1
    print(f"Binary priority paths: {checks} enumerated checks on {examples} instances.")


def dated_decisions(book):
    """Rebuild optimal primary values and priority counts from unlinked histograms."""
    events = rows(book, "Allocation")
    dates = rows(book, "Landmarks")
    grades = rows(book, "Eligibility")
    marks = rows(book, "Priority")
    assert len(dates) == 10 and len(events) == 360
    plans = {(x["landmark"], x["plan"]): x for x in events if x["endpoint"] == "event"}
    for x in events:
        assert 300 * x["approvals"] + 190 * x["moves"] == x["pence"]
        assert x["approvals"] <= x["cap"] and x["moves"] <= x["limit"]
        assert x["net"] == x["gain"] - x["lost"] and x["margin"] >= 0
    for v in dates:
        key = v["landmark"]
        k = v["k"]
        grades_in = [(x["u"], x["old"], x["n"]) for x in grades if x["landmark"] == key]
        pool = [x for x in marks if x["landmark"] == key]
        scores = [(int(x["cell"] < 2), int(x["cell"] in (1, 2)), x["s"], x["n"]) for x in pool]
        front, stats = quota_frontier(grades_in, scores)
        assert (min(front), max(front)) == (v["first"], v["direct"])
        assert 2 * stats[0] + stats[1] == v["target_twice"]
        d = v["approval_cap"]
        assert v["minimum"] == front[d][0]
        cheapest = min(front, key=lambda e: 300 * e + 190 * front[e][0])
        assert (cheapest, front[cheapest][0]) == (v["bill_cap"], v["bill_moves"])
        assert sum(x["priority"] for x in pool) == k
        cells = [[] for _ in range(4)]
        i = 0
        for x in pool:
            for j in range(x["n"]):
                cells[x["cell"]].append((x["s"], int(j < x["priority"]), i, i))
                i += 1
        assert i == v["n"]
        for cap, lo, lim, policy in [
            (d, v["minimum"], v["saving_cap"], "Priority"),
            (d, v["minimum"], v["minimum"], "Fixed"),
            (cheapest, v["bill_moves"], v["bill_moves"], "Retied"),
        ]:
            model = PriorityPath(cells, k, cap)
            sol = model.fewest(lo, lim, v["target_twice"])
            row = plans[key, policy]
            assert (sol["moves"], sol["count"], sol["margin"]) == (
                row["moves"],
                row["tags"],
                row["margin"],
            )
        for left, right in [
            ("Minimum", "Preserve"),
            ("Minimum", "Continuous"),
            ("Tariff", "Price order"),
        ]:
            assert all(
                plans[key, left][q] == plans[key, right][q]
                for q in ("moves", "approvals", "margin", "pence", "edits")
            )
    assert sum(v["n"] for v in dates if v["landmark"] != "Apr 2026") == 1043923
    for policy, hits, moves in [
        ("Minimum", 594, 27676),
        ("Greedy", 593, 28199),
        ("Priority", 594, 28076),
        ("Preserve", 593, 27676),
        ("Tariff", 582, 21919),
        ("Price order", 584, 21919),
    ]:
        chosen = [v for (date, p), v in plans.items() if p == policy and date != "Apr 2026"]
        assert (sum(x["hits"] for x in chosen), sum(x["moves"] for x in chosen)) == (hits, moves)
    for x in rows(book, "Reach"):
        assert x["below"] < 0 <= x["low_slack"] and x["above"] < 0 <= x["high_slack"]
        assert x["low"] <= x["high"]
    room = sorted(rows(book, "Room"), key=lambda v: v["moves"])
    assert [x["moves"] for x in room] == list(range(2317, 2352))
    assert [(room[i]["hits_low"], room[i]["hits_high"]) for i in [0, 1, -1]] == [
        (92, 92),
        (90, 93),
        (82, 105),
    ]
    for x, y in zip(room, room[1:]):
        assert y["hits_low"] <= x["hits_low"] and y["hits_high"] >= x["hits_high"]
    for x in rows(book, "Episodes"):
        assert abs(x["prior_delta"] + x["minutes_delta"] - x["pair_delta"]) < 1e-8
    print("Ten dated frontiers and thirty constrained priority optima reconstructed.")
    print("Outcome ranges checked against reported margins. Event linkage is not public.")


def conditional_ties(book):
    """Uniform sampling within the partial cells, with judicial outcomes held fixed."""
    from fractions import Fraction
    from math import comb

    def law(records):
        probabilities = {sum(z["certain"] for z in records): Fraction(1)}
        for row in records:
            cells = [] if row["counts"] in (None, "", "None") else row["counts"].split()
            for cell in cells:
                n, y, k = map(int, cell.split("/"))
                updated = {}
                for a in range(max(0, k + y - n), min(k, y) + 1):
                    weight = Fraction(comb(y, a) * comb(n - y, k - a), comb(n, k))
                    for total, probability in probabilities.items():
                        updated[total + a] = updated.get(total + a, 0) + probability * weight
                probabilities = updated
        assert sum(probabilities.values()) == 1
        return probabilities

    def tail(mass, score):
        return sum(z for t, z in mass.items() if t >= score)

    records = list(rows(book, "Ties"))
    observed = {
        (z["landmark"], z["plan"]): z["hits"]
        for z in rows(book, "Allocation")
        if z["endpoint"] == "event"
    }
    bounds = {(z["landmark"], z["budget"]): z for z in rows(book, "Reach")}
    assert len(records) == 20
    for row in records:
        key = row["landmark"], row["budget"]
        m = law([row])
        assert min(m) == row["low"] >= bounds[key]["low"]
        assert max(m) == row["high"] <= bounds[key]["high"]
        assert row["baseline"] == observed[key] and row["baseline"] in m
        rule = "Preserve" if key[1] == "Minimum" else "Price order"
        assert row["ordered"] == observed[key[0], rule] and row["ordered"] in m
        assert abs(float(tail(m, row["ordered"])) - row["tail"]) < 1e-10
        assert abs(float(sum(k * v for k, v in m.items())) - row["expected"]) < 1e-10
        if key == ("Apr 2026", "Tariff"):
            assert round(float(tail(m, 92)), 5) == 0.15514
    oct_price = [z for z in records if z["landmark"].startswith("Oct") and z["budget"] == "Tariff"]
    assert round(float(tail(law(oct_price), 344)), 6) == 0.345989
    print("Uniform tie distributions verified for all 20 fixed allocations.")


def fit_grades(training, evaluation):
    """Fit once per season on dated pandas tables and score unlabelled firms.

    Required fields follow Sections S3.1 and S10.1 of the online appendix.
    sid is a unique positive integer. stamp and birth are datetime columns.
    event is supplied only in training. No data access occurs in this function.
    """
    import pandas as pd

    if (
        "event" in evaluation
        or not training.sid.is_unique
        or not evaluation.sid.is_unique
        or set(training.sid).intersection(evaluation.sid)
        or (training.stamp + pd.DateOffset(months=8)).max() >= evaluation.stamp.min()
    ):
        raise ValueError("Use disjoint firms and fully mature historical labels.")
    return _grade_models(training, evaluation)


def _grade_models(training, evaluation):
    import numpy as np
    import pandas as pd
    from scipy.special import expit
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from threadpoolctl import threadpool_limits

    def features(rows):
        fields = ["creations", "sales", "registrations", "exits", "mods", "recent"]
        x = rows[fields].astype(float).copy()
        x["days"] = (rows.stamp - rows.birth).dt.days
        x["uncapital"] = rows.capital.isna().astype(int)
        x["logcapital"] = np.log1p(rows.capital.fillna(0))
        for prefix, size in [("sector", 17), ("amend", 8)]:
            for j in range(size):
                k = prefix + str(j)
                x[k] = rows[k].fillna(0)
        return x

    f = evaluation[["sid", "stamp"]].copy()
    x = features(training)
    y = training.event.astype(int)
    v = features(evaluation)
    z = np.asarray(f.sid, dtype=np.uint64) + np.uint64(1500031)
    z = (z ^ (z >> 30)) * np.uint64(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> 27)) * np.uint64(0x94D049BB133111EB)
    f["tie"] = z ^ (z >> 31)
    with threadpool_limits(1):
        for name, width, base in [("u", 9, 1.25), ("s", 34, 1.05)]:
            estimator = make_pipeline(
                StandardScaler(), LogisticRegression(C=1.0, max_iter=1000, tol=1e-9)
            )
            estimator.fit(x.iloc[:, :width], y)
            logit = estimator.decision_function(v.iloc[:, :width])
            g = np.rint(logit / np.log(base))
            f[name] = np.rint(1e6 / (1 + base ** (-g))).astype("int64").clip(1, 999999)
            if name == "s":
                f["fine"] = expit(logit)
        tree = HistGradientBoostingClassifier(
            max_leaf_nodes=7,
            max_iter=100,
            learning_rate=0.05,
            min_samples_leaf=300,
            l2_regularization=1.0,
            early_stopping=False,
            random_state=8101,
        )
        f["tree"] = tree.fit(x, y).predict_proba(v)[:, 1]
    return f


def graded_screen(scored):
    """Choose the twelve lists on one date. Return a Boolean frame indexed by sid.

    The caller supplies fit_grades output for that date. This procedure assumes
    the study's graded model. A failed witness or infeasible target stops it.
    """
    import numpy as np
    import pandas as pd

    if (
        scored.stamp.nunique() != 1
        or not scored.sid.is_unique
        or not scored.tie.is_unique
        or "event" in scored
    ):
        raise ValueError("Use one unlabelled evaluation date and distinct identifiers.")
    f = scored.sort_values(["u", "tie"], ascending=[False, True]).reset_index(drop=True)
    n = len(f)
    k = (n + 9) // 10
    f["old"] = (f.index < k).astype(int)
    f["band"] = f.u.eq(f.u.iat[k - 1]).astype(int)
    f["cell"] = np.where(f.old, f.band, 3 - f.band)

    def histogram(fields):
        return list(f.groupby(fields).size().reset_index().itertuples(index=False, name=None))

    front, witness = quota_frontier(histogram(["u", "old"]), histogram(["old", "band", "s"]))
    base, gain, total, raw, gap, loss = witness
    threshold = 2 * base + gain
    f["mean"] = f.u * raw + f.s * total
    old = f.old.eq(1).to_numpy()
    band = f.band.eq(1).to_numpy()
    s = f.s.to_numpy()

    def rank(mask, high=True):
        return f[mask].sort_values(["s", "tie"], ascending=[not high, True]).index.to_numpy()

    up, down = rank(band & ~old), rank(band & old, False)
    length = min(len(up), len(down))
    edits = int(sum(s[up[:length]] > s[down[:length]]))
    official = old.copy()
    official[up[:edits]] = True
    official[down[:edits]] = False
    add, drop = rank(~official)[:k], rank(official, False)
    gains = np.r_[0, np.cumsum(s[add] - s[drop])]
    d = int(np.flatnonzero(2 * (int(s[official].sum()) + gains) >= threshold)[0])
    greedy = official.copy()
    greedy[add[:d]] = True
    greedy[drop[:d]] = False
    q = int(sum(greedy & ~old))
    least = front[d][0]
    cap = max(least, q - 1)
    bill = min(front, key=lambda a: 300 * a + 190 * front[a][0])
    bill_moves = front[bill][0]
    plans = pd.DataFrame({"Greedy": greedy})

    def path(approvals, field=None):
        marked = np.zeros(n, dtype=bool)
        if field is not None:
            order = f.sort_values([field, "tie"], ascending=[False, True]).index
            marked[order[:k]] = True
        cells = [[] for _ in range(4)]
        for i, (leaf, score, tie) in enumerate(zip(f.cell, f.s, f.tie)):
            cells[leaf].append((score, int(marked[i]), -tie if leaf < 2 else tie, i))
        return PriorityPath(cells, k, approvals)

    def choose(name, solution):
        selected = np.zeros(n, dtype=bool)
        selected[solution["selected"]] = True
        plans[name] = selected

    plain = path(d)
    choose("Minimum", plain.solve(least, threshold))
    choose("Projection", plain.solve(cap, threshold))
    for name, field in [("Priority", "tree"), ("Mean", "mean"), ("Fine", "fine")]:
        p = path(d, field)
        choose(name, p.fewest(least, cap, threshold))
        if name == "Priority":
            choose("Fixed", p.fewest(least, least, threshold))
    choose("Tariff", path(bill).solve(bill_moves, threshold))
    choose("Retied", path(bill, "tree").fewest(bill_moves, bill_moves, threshold))
    for name, original, field in [
        ("Preserve", "Minimum", "tree"),
        ("Continuous", "Minimum", "fine"),
        ("Price order", "Tariff", "tree"),
    ]:
        b = f[["cell", "s", "tie", field]].assign(previous=plans[original].astype(int))
        b = b.sort_values(
            ["cell", "s", field, "previous", "tie"], ascending=[True, True, False, False, True]
        )
        g = b.groupby(["cell", "s"])
        plans[name] = (g.cumcount() < g.previous.transform("sum")).reindex(f.index)
    for name in plans:
        x = plans[name].to_numpy()
        priced = name in ("Tariff", "Retied", "Price order")
        approvals = max(sum(x & ~old & ~band), sum(~x & old & ~band))
        assert approvals <= (bill if priced else d)
        assert sum(x & ~old) <= (bill_moves if priced else q)
        assert int(x.sum()) == k and 2 * int(s[x].sum()) >= threshold
    return plans.set_index(f.sid)


def file_cost_check(book):
    """Test the overlap identity for variable handling effort from observed counts."""
    rows_by_plan = {
        (x["landmark"], x["plan"]): x for x in rows(book, "Allocation") if x["endpoint"] == "event"
    }
    dates = [date for date, rule in rows_by_plan if rule == "Greedy"]
    for plan, counts in [
        ("Minimum", (1046, 0)),
        ("Priority", (696, 450)),
        ("Preserve", (1384, 338)),
        ("Price order", (396, 396)),
    ]:
        canceled = added = 0
        for t in dates:
            baseline = "Tariff" if plan == "Price order" else "Greedy"
            ref, trial = rows_by_plan[t, baseline], rows_by_plan[t, plan]
            assert ref["approvals"] == trial["approvals"] and trial["ref"] == baseline
            h = trial["entrants"]
            delta = ref["moves"] - trial["moves"]
            assert h >= delta >= 0
            if plan == "Minimum":
                assert h == delta
            if t != "Apr 2026":
                canceled += h + delta
                added += h - delta
        assert (canceled, added) == counts
    print("Two-sided file changes checked against all dated list overlaps.")


def blend_weight(fitted, outcomes):
    """Forward held-out log-loss minimizer, with logistic as the first endpoint."""
    import numpy as np

    p = np.asarray(fitted.fine, float)
    direction = np.asarray(fitted.tree, float) - p
    y = np.asarray(outcomes, float)

    def gradient(w):
        m = np.clip(p + w * direction, 1e-15, 1 - 1e-15)
        return float(np.sum(direction * (m - y) / (m * (1 - m))))

    if gradient(0) >= 0:
        return 0.0
    if gradient(1) <= 0:
        return 1.0
    a, b = 0.0, 1.0
    for _ in range(58):
        mid = (a + b) / 2
        if gradient(mid) >= 0:
            b = mid
        else:
            a = mid
    return b


def annual_price(full, total, raw, d, minimum, factor=R(1)):
    """Millionths of an expected opening per additional move, rounded half up."""
    if full == 0:
        return 0
    x = R(190 * int(full) * int(total), 2 * int(raw) * (300 * int(d) + 190 * int(minimum))) * factor
    return (2 * x.numerator + x.denominator) // (2 * x.denominator)


def array_total(a):
    """Use a wide accumulator only where an int64 sum might overflow."""
    if not a.size:
        return 0
    if max(abs(int(a.min())), abs(int(a.max()))) * a.size < 2**63:
        return int(a.sum())
    return sum(a.tolist())


class PricedSelection:
    """A weighted selection oracle and an integer core under two resource limits.

    The four status groups run from previously scheduled above the boundary
    to unscheduled below it. Scores and utility must be integers.
    """

    def __init__(self, cell, score, seats, target, d, ceiling, minimum):
        import numpy as np

        self.cell = np.asarray(cell, dtype=np.int64)
        self.s = np.asarray(score, dtype=np.int64)
        self.n = len(cell)
        self.new = (self.cell >= 2).astype(np.int64)
        self.groups = [np.flatnonzero(self.cell == i) for i in range(4)]
        self.k = int(seats)
        self.z = int(target)
        self.d = int(d)
        self.r = int(ceiling)
        self.lower = int(minimum)
        self.floor = max(0, len(self.groups[0]) - self.d)
        assert self.k == len(self.groups[0]) + len(self.groups[1])
        assert 0 <= self.lower <= self.r
        assert self.n == len(self.s) and sum(map(len, self.groups)) == self.n
        self.scale = self.r - self.lower + 1

    def oracle(self, w, tie, dual=False):
        """Take required seats first and then fill nested upper quotas."""
        import numpy as np

        c0, c1, c2, c3 = self.groups
        lo, d, r, k = self.floor, self.d, self.r, self.k

        def take(ix, count):
            n = len(ix)
            if count <= 0:
                return ix[:0], ix, (int(w[ix].max()) if n else 0)
            if n <= count:
                return ix, ix[:0], None
            a = w[ix]
            cut = int(np.partition(a, n - count)[n - count])
            use = a > cut
            tied = np.flatnonzero(a == cut)
            rest = count - int(use.sum())
            if rest < len(tied):
                tied = tied[np.argsort(-tie[ix[tied]], kind="stable")[:rest]]
            use[tied] = True
            return ix[use], ix[~use], cut

        must, optional, _ = take(c0, lo)
        far, _, q3 = take(c3, d)
        entrants, _, q2 = take(np.concatenate([c2, far]), r)
        eligible = np.concatenate([optional, c1, entrants])
        extra, _, p = take(eligible, k - lo)
        chosen = np.concatenate([must, extra])
        assert len(chosen) == k
        if not dual:
            return chosen
        if p is None:
            p = int(w[extra].min()) if len(extra) else 0
        p0 = min(p, int(w[must].min())) if lo else p
        p2 = p if q2 is None else max(p, q2)
        p3 = p2 if q3 is None else max(p2, q3)
        residual = w - np.asarray([p0, p, p2, p3], dtype=np.int64)[self.cell]
        bound = (
            k * p
            - lo * (p - p0)
            + r * (p2 - p)
            + d * (p3 - p2)
            + array_total(residual[residual > 0])
        )
        assert bound == array_total(w[chosen])
        return chosen, residual, (p0, p, p2, p3), bound

    def support(self, u):
        """Find a minimizing nonnegative multiplier by intersecting score lines."""
        import numpy as np

        s = self.s

        def point(idx):
            return array_total(s[idx]), array_total(u[idx]), idx

        low = point(self.oracle(u, s))
        if low[0] >= self.z:
            return low, 0, 1, 0
        high = point(self.oracle(s, u))
        if high[0] < self.z:
            raise ValueError("Target infeasible at these limits")
        calls = 0
        while True:
            v = R(low[1] - high[1], high[0] - low[0])
            a, b = v.numerator, v.denominator
            assert a >= 0
            if max(abs(int(u.min())), abs(int(u.max()))) * b + a * int(s.max()) >= 2**61:
                raise OverflowError("Rescale the integer rewards")
            mid = point(self.oracle(b * u + a * s, s))
            calls += 1
            excess = (mid[1] - high[1]) * b + (mid[0] - high[0]) * a
            assert excess >= 0
            if not excess:
                return high, a, b, calls
            if mid[0] >= self.z:
                high = mid
            else:
                low = mid

    def solve(self, prediction, penalty, seconds=30, witness=None):
        """Price the hard projection constraint and optimize the remaining integer problem."""
        import numpy as np
        from scipy.optimize import milp, LinearConstraint, Bounds

        v = np.asarray(prediction, dtype=np.int64)
        u = self.scale * (v - int(penalty) * self.new) - self.new
        (score, lb, ids), a, b, calls = self.support(u)
        if witness is not None:
            incumbent = np.flatnonzero(witness)
            assert len(incumbent) == self.k and array_total(self.s[incumbent]) >= self.z
            assert (
                self.new[incumbent].sum() <= self.r
                and (self.cell[incumbent] == 3).sum() <= self.d
                and (self.cell[incumbent] == 0).sum() >= self.floor
            )
            if array_total(u[incumbent]) > lb:
                lb, ids = array_total(u[incumbent]), incumbent
        w = b * u + a * self.s
        _, loss, prices, bound = self.oracle(w, self.s, True)
        upper = bound - a * self.z
        original_lb = lb
        assert upper >= b * lb
        pick = np.zeros(self.n, bool)
        pick[ids] = True
        status, core, variables, nodes = 0, 0, 0, 0
        solver_upper = upper // b
        if upper >= b * (lb + 1):
            remaining = upper - b * (lb + 1)
            ones = np.flatnonzero(loss > remaining)
            free = np.flatnonzero(np.abs(loss) <= remaining)
            core = len(free)
            if core:
                aggregate = np.column_stack([self.cell[free], self.s[free], u[free]])
                groups, inv, caps = np.unique(
                    aggregate, axis=0, return_inverse=True, return_counts=True
                )
                inv = inv.ravel()
                variables = len(groups)
                leaf, s, q = groups.T
                co = self.cell[ones]
                rhs0 = self.k - len(ones)
                rhs1 = self.floor - int(sum(co == 0))
                rhs2 = self.d - int(sum(co == 3))
                rhs3 = self.r - int(sum(co >= 2))
                rhs4 = self.z - array_total(self.s[ones])
                mat = np.vstack([np.ones_like(s), leaf == 0, leaf == 3, leaf >= 2, s])
                constraints = LinearConstraint(
                    mat, [rhs0, rhs1, -np.inf, -np.inf, rhs4], [rhs0, np.inf, rhs2, rhs3, np.inf]
                )
                sol = milp(
                    -q.astype(float),
                    integrality=1,
                    bounds=Bounds(0, caps),
                    constraints=constraints,
                    options=dict(time_limit=seconds, mip_rel_gap=0.0),
                )
                status = sol.status
                if sol.x is not None:
                    count = np.rint(sol.x).astype(np.int64)
                    assert np.all((0 <= count) & (count <= caps))
                    assert np.all(mat @ count >= constraints.lb) and np.all(
                        mat @ count <= constraints.ub
                    )
                    objective = array_total(u[ones]) + array_total(q * count)
                    nodes = int(sol.mip_node_count or 0)
                    if objective > lb:
                        order = np.argsort(inv, kind="stable")
                        within = np.arange(len(order)) - np.repeat(np.cumsum(caps) - caps, caps)
                        use = within < np.repeat(count, caps)
                        pick.fill(False)
                        pick[ones] = True
                        pick[free[order[use]]] = True
                        lb = objective
                    if sol.mip_dual_bound is not None and np.isfinite(sol.mip_dual_bound):
                        ub = array_total(u[ones]) + int(np.floor(-sol.mip_dual_bound + 1e-5))
                        solver_upper = min(solver_upper, max(original_lb, lb, ub))
                elif sol.status == 2:
                    solver_upper = lb
                elif sol.status != 1:
                    raise RuntimeError(sol.message)
            else:
                if len(ones) == self.k and array_total(self.s[ones]) >= self.z:
                    cc = self.cell[ones]
                    if (
                        sum(cc == 0) >= self.floor
                        and sum(cc == 3) <= self.d
                        and sum(cc >= 2) <= self.r
                        and array_total(u[ones]) > lb
                    ):
                        lb = array_total(u[ones])
                        pick.fill(False)
                        pick[ones] = True
                solver_upper = lb
        moves = int(self.new[pick].sum())
        spent = max(int(sum((self.cell == 0) & ~pick)), int(sum((self.cell == 3) & pick)))
        assert spent <= self.d and self.lower <= moves <= self.r and pick.sum() == self.k
        sc = array_total(self.s[pick])
        assert sc >= self.z and array_total(u[pick]) == lb and lb <= upper // b
        audit = dict(
            penalty=int(penalty),
            value=array_total(v[pick]),
            moves=moves,
            approved=spent,
            score=sc,
            slack=sc - self.z,
            initial=original_lb,
            achieved=lb,
            bound_num=upper,
            den=b,
            num=a,
            calls=calls,
            core=core,
            variables=variables,
            status=status,
            mip_nodes=nodes,
            solver_ub=solver_upper,
            p0=prices[0],
            p1=prices[1],
            p2=prices[2],
            p3=prices[3],
        )
        return pick, audit


def interaction_risk(training, evaluation):
    """Use the same notice fields with industry-specific slopes for age and capital."""
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from threadpoolctl import threadpool_limits
    import pandas as pd

    if "event" in evaluation or set(training.sid).intersection(evaluation.sid):
        raise ValueError("Disjoint evaluation rows without outcomes required")
    if (training.stamp + pd.DateOffset(months=8)).max() >= evaluation.stamp.min():
        raise ValueError("Training outcomes must mature before evaluation")
    scaler = StandardScaler()

    def features(frame, learn):
        a = (
            frame[["creations", "sales", "registrations", "exits", "mods", "recent"]]
            .astype(float)
            .copy()
        )
        a["days"] = (frame.stamp - frame.birth).dt.days
        a["missing"] = frame.capital.isna().astype(int)
        a["capital"] = np.log1p(frame.capital.fillna(0))
        x = scaler.fit_transform(a) if learn else scaler.transform(a)
        days, capital = x[:, 6], x[:, 8]
        fields = [k + str(j) for k, n in [("sector", 17), ("amend", 8)] for j in range(n)]
        b = frame[fields].fillna(0).to_numpy(dtype=float)
        return np.column_stack(
            [
                x,
                b,
                days**2,
                capital**2,
                days * capital,
                days[:, None] * b[:, :17],
                capital[:, None] * b[:, :17],
            ]
        )

    with threadpool_limits(1):
        model = LogisticRegression(C=1.0, max_iter=1000, tol=1e-9)
        model.fit(features(training, True), training.event.astype(int))
        return model.predict_proba(features(evaluation, False))[:, 1]


def exclusion_depth(cell, grade, logistic, tree, original, outcomes, k, d, r, z):
    """Post-decision analysis only. No outcomes enter the screening algorithm.

    For each missed opening return the fewest strictly better peers in the
    same operational group that would have to be passed over. -1 means that
    even forced admission of the firm by itself is impossible.
    """
    import numpy as np

    cell, s = np.asarray(cell), np.asarray(grade)
    a, b = np.asarray(logistic), np.asarray(tree)
    L = max(int((cell == 0).sum()) - d, 0)
    n = len(cell)
    groups = [np.flatnonzero(cell == c) for c in range(4)]
    groups = [v[np.argsort(-s[v], kind="stable")] for v in groups]

    def fill(c, forced):
        m = len(forced)
        if m > k or (c >= 2 and m > r) or (c == 3 and m > d):
            return None
        available = groups.copy()
        chosen = np.zeros(n, bool)
        chosen[forced] = True
        available[c] = groups[c][~chosen[groups[c]]]
        need = max(0, L - (m if c == 0 else 0))
        left = k - m - need
        if left < 0 or need > len(available[0]):
            return None
        approved = d - (m if c == 3 else 0)
        upper = r - (m if c >= 2 else 0)
        extra = np.concatenate([s[available[2]], s[available[3][:approved]]])
        if upper < len(extra):
            extra = np.partition(extra, len(extra) - upper)[-upper:] if upper else extra[:0]
        pool = np.concatenate([s[available[0][need:]], s[available[1]], extra])
        if left > len(pool):
            return None
        best = np.partition(pool, len(pool) - left)[-left:].sum() if left else 0
        return int(best + s[forced].sum() + s[available[0][:need]].sum())

    cutoff = []
    for c, ix in enumerate(groups):
        lo, hi = -1, len(ix)
        while hi - lo > 1:
            m = (lo + hi) // 2
            v = fill(c, ix[m : m + 1])
            if v is not None and v >= z:
                lo = m
            else:
                hi = m
        cutoff.append(int(s[ix[lo]]) if lo >= 0 else int(s.max()) + 1)
    result = []
    for i in np.flatnonzero(np.asarray(outcomes, dtype=bool) & ~np.asarray(original, dtype=bool)):
        c = int(cell[i])
        if s[i] < cutoff[c]:
            result.append((int(i), c, int(s[i]), -1, -1, -1, -1, -1))
            continue
        group = groups[c]
        better = group[(a[group] > a[i]) & (b[group] > b[i]) & (s[group] >= s[i])]

        def margin(count):
            v = fill(c, np.r_[i, better[:count]])
            return v - z if v is not None else -(10**18)

        assert margin(0) >= 0
        lo, hi = 0, len(better) + 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            if margin(m) >= 0:
                lo = m
            else:
                hi = m
        result.append(
            (
                int(i),
                c,
                int(s[i]),
                len(better),
                lo,
                len(better) - lo,
                margin(lo),
                margin(lo + 1) if lo < len(better) else 0,
            )
        )
    return result, cutoff


def small_price_tests():
    """Independent enumeration including ties, zero ceilings and arbitrary flags."""
    import numpy as np
    from itertools import combinations

    rng = np.random.default_rng(8203)
    cases = pair_checks = reductions = 0
    for n in range(4, 13):
        for _ in range(31):
            k = int(rng.integers(1, n))
            na, nb = int(rng.integers(0, k + 1)), int(rng.integers(0, n - k + 1))
            cell = np.asarray([0] * na + [1] * (k - na) + [2] * nb + [3] * (n - k - nb))
            grade = rng.integers(0, 14, n)
            fine = grade + rng.integers(0, 10, n)
            tree = rng.integers(0, 16, n)
            old = cell < 2
            d, r = map(int, rng.integers(0, k + 1, 2))
            allsets = np.zeros((len(list(combinations(range(n), k))), n), bool)
            for j, ix in enumerate(combinations(range(n), k)):
                allsets[j, list(ix)] = True
            s0 = allsets @ grade
            count = allsets @ (~old).astype(int)
            ok = (
                (count <= r)
                & (allsets @ (cell == 3).astype(int) <= d)
                & (allsets @ (cell == 0).astype(int) >= na - d)
            )
            z = int(rng.integers(int(s0[ok].min()), int(s0[ok].max()) + 1))
            ok &= s0 >= z
            minimum = int(count[ok].min())
            solve = PricedSelection(cell, grade, k, z, d, r, minimum)
            for tariff in [0, 3]:
                utility = tree + fine
                x, report = solve.solve(utility, tariff)
                test = ((allsets @ utility - count * tariff) * solve.scale - count)[ok].max()
                assert int(test) == report["achieved"] == report["solver_ub"]
                assert any((allsets[ok] == x).all(axis=1))
                cases += 1
            resulting, _ = exclusion_depth(
                cell, grade, fine, tree, old, np.ones(n, bool), k, d, r, z
            )
            valid = allsets[ok]
            closure = np.ones(len(valid), bool)
            for i in range(n):
                better = (
                    (cell == cell[i]) & (fine > fine[i]) & (tree > tree[i]) & (grade >= grade[i])
                )
                closure &= ~(valid[:, i] & (~valid[:, better]).any(axis=1))
            for i, group, s, npeer, room, depth, _, _ in resulting:
                subset = valid[valid[:, i]]
                better = (cell == group) & (fine > fine[i]) & (tree > tree[i]) & (grade >= s)
                require = int((~subset[:, better]).sum(axis=1).min()) if len(subset) else -1
                assert require == depth
                assert bool(valid[closure, i].any()) == (depth == 0)
                pair_checks += 1
            actual = rng.random(n) < 0.45
            dom = np.zeros((n, n), bool)
            for i in range(n):
                dom[i] = (
                    (cell == cell[i]) & (fine > fine[i]) & (tree > tree[i]) & (grade >= grade[i])
                )
            for size in range(int(actual.sum()) + 1):
                for subset in combinations(np.flatnonzero(actual), size):
                    must = np.zeros(n, bool)
                    must[list(subset)] = True
                    expanded = must | dom[must].any(axis=0)
                    assert bool(valid[closure][:, must].all(axis=1).any()) == bool(
                        valid[:, expanded].all(axis=1).any()
                    )
                    reductions += 1
    print(
        "Full enumeration:",
        cases,
        "priced selections,",
        pair_checks,
        "individual admission tests and",
        reductions,
        "closure checks.",
    )


def ordered_bounds(book):
    """Reconstruct the order-constrained hindsight ceilings using grouped counts."""
    import numpy as np
    from collections import Counter, defaultdict
    from itertools import combinations

    supply = Counter()
    for row in rows(book, "Scores"):
        group = row["band"] if row["old"] else 3 - row["band"]
        supply[group, row["s"]] += row["count"]
    blocks = defaultdict(Counter)
    for row in rows(book, "Forced"):
        blocks[row["Request"]][row["Group"], row["Grade"]] += row["Required"]
    k, z = 11983, 87484089
    all0 = sum(n for (c, s), n in supply.items() if c == 0)
    kinds = sorted(supply, key=lambda x: -x[1])

    def fits(must, d, r):
        if not must <= supply:
            raise ValueError("Demand exceeds a score cell")
        used = [0] * 4
        base = 0
        for (c, s), n in must.items():
            used[c] += n
            base += n * s
        left = k - sum(used)
        need = max(0, all0 - d - used[0])
        far = d - used[3]
        new = r - used[2] - used[3]
        if need > left or min(far, new) < 0:
            return False
        for c, s in kinds:
            count = supply[c, s] - must[c, s]
            if c == 0:
                take = min(need, count)
                left -= take
                base += s * take
                need -= take
                count -= take
            if c == 3:
                count = min(count, far)
            if c >= 2:
                count = min(count, new)
            take = min(count, left - need)
            if c >= 2:
                new -= take
            if c == 3:
                far -= take
            left -= take
            base += take * s
            if left == 0:
                break
        return need == left == 0 and base >= z

    def depth(key, own, d, r):
        if not fits(own, d, r):
            return -1
        assert own <= blocks[key]
        peers = blocks[key] - own
        lo, hi = 0, peers.total() + 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            m = mid
            force = own.copy()
            for x in sorted(peers, key=lambda x: -x[1]):
                v = min(m, peers[x])
                force[x] += v
                m -= v
                if m == 0:
                    break
            if fits(force, d, r):
                lo = mid
            else:
                hi = mid
        return peers.total() - lo

    miss = rows(book, "Missed")
    passed = defaultdict(list)
    counts = Counter()
    for row in miss:
        key = row["Request"]
        own = Counter({(row["Group"], row["Grade"]): 1})
        mode = row["Limits"]
        counts[mode] += 1
        for col, d, r in (
            [("Stop", 1006, 2317), ("One", 1006, 2318), ("Depth", 1006, 2351)]
            if mode == "G"
            else [("Depth", 1077, 2062)]
        ):
            v = depth(key, own, d, r)
            assert v == row[col]
            if v >= 0:
                passed[mode, r].append((v, key))
    assert counts == {"G": 141, "T": 142}
    assert not passed["G", 2317]
    assert sorted(v for v, _ in passed["G", 2318]) == [41, 52, 54, 152, 170, 185, 224, 408]
    assert sorted(v for v, _ in passed["T", 2062]) == [32, 43, 123]
    assert fits(blocks["RetainT"], 1077, 2062)
    possible = sorted(key for v, key in passed["G", 2351] if not v)
    assert possible == list("ABC") and len(passed["G", 2351]) == 112

    def first(force):
        return next((r for r in range(2317, 2352) if fits(force, 1006, r)), -1)

    assert first(blocks["RetainG"]) == 2317
    thresholds = {}
    for j in range(1, 4):
        for case in combinations(possible, j):
            key = "".join(case)
            assert all(blocks[i] <= blocks[key] for i in case)
            assert blocks[key] <= blocks["With" + key] and blocks["RetainG"] <= blocks["With" + key]
            thresholds[key] = first(blocks[key])
            assert thresholds[key] == first(blocks["With" + key])
    assert thresholds == dict(A=2349, B=2319, C=2325, AB=2351, AC=-1, BC=2329, ABC=-1)
    envelope = rows(book, "Order")
    assert len(envelope) == 35
    for row in envelope:
        r = row["Moves"]
        high = 92 + max([0] + [len(x) for x, t in thresholds.items() if 0 <= t <= r])
        assert row["Lower"] == row["Upper"] == high
    print("All 283 admission profiles and 35 restricted ceilings reproduced from counts.")


def priced_screen(training, evaluation, seconds=25):
    """Fit on two dated cohorts and return ex ante priced selections for one date.

    Training data and identifiers follow fit_grades. Decisions must precede
    outcome linkage. The optional industry interactions use the same fields.
    """
    import numpy as np
    import pandas as pd

    if training.stamp.nunique() != 2 or evaluation.stamp.nunique() != 1:
        raise ValueError("Supply two training dates and one decision date.")
    early = training.stamp.min()
    first = training[training.stamp == early]
    second = training[training.stamp != early]
    fit = fit_grades(first, second.drop(columns=["event", "by6", "lead30"], errors="ignore"))
    wt = blend_weight(fit, second.event)
    raw = fit_grades(training, evaluation)
    chosen = graded_screen(raw)
    f = raw.sort_values(["u", "tie"], ascending=[False, True]).reset_index(drop=True)
    k = (len(f) + 9) // 10
    f["old"] = (f.index < k).astype(int)
    f["band"] = f.u.eq(f.u.iat[k - 1]).astype(int)
    f["cell"] = np.where(f.old, f.band, 3 - f.band)

    def hist(fields):
        return list(f.groupby(fields).size().reset_index().itertuples(index=False, name=None))

    front, witness = quota_frontier(hist(["u", "old"]), hist(["old", "band", "s"]))
    start, full, total, raw_total, _, _ = witness
    z = (2 * start + full + 1) // 2
    greedy = chosen.loc[f.sid, "Greedy"].to_numpy()
    d = max(int(((f.cell == 0) & ~greedy).sum()), int(((f.cell == 3) & greedy).sum()))
    g = int(((f.cell >= 2) & greedy).sum())
    m = front[d][0]
    assert m <= g and d == min(front)
    cash = min(front, key=lambda i: (300 * i + 190 * front[i][0], i))
    least = front[cash][0]

    def penalty(x):
        return annual_price(full, total, raw_total, d, m, x)

    def align(x):
        x = np.asarray(x)
        return np.rint(x * int(total) / x.sum()).astype(np.int64)

    tau = penalty(1)
    aux = align(f.fine * (1 - wt) + f.tree * wt)
    model = interaction_risk(training, evaluation)
    sector = align(pd.Series(np.asarray(model), index=evaluation.sid).loc[f.sid])
    answer = chosen.copy()
    meta = {}
    for rule, cap, ceiling, minimum, fee, val in [
        ("Net", d, g, m, tau, aux),
        ("Stop", d, m, m, tau, aux),
        ("One", d, min(m + 1, g), m, tau, aux),
        ("Price", cash, least, least, 0, aux),
        ("Free", d, g, m, 0, aux),
        ("Half", d, g, m, penalty(R(1, 2)), aux),
        ("Double", d, g, m, penalty(2), aux),
        ("Logistic", d, g, m, tau, align(f.fine)),
        ("Tree", d, g, m, tau, align(f.tree)),
        ("Equal", d, g, m, tau, align(f.fine + f.tree)),
        ("Graded", d, g, m, tau, align(f.s)),
        ("Sector", d, g, m, tau, sector),
        ("SectorOne", d, min(m + 1, g), m, tau, sector),
        ("SectorPrice", cash, least, least, 0, sector),
    ]:
        solver = PricedSelection(f.cell, f.s, k, z, cap, ceiling, minimum)
        take, record = solver.solve(val, fee, seconds=seconds)
        answer[rule] = pd.Series(take, index=f.sid)
        meta[rule] = dict(record, weight=wt, ceiling=ceiling, minimum=minimum)
    return answer, pd.DataFrame(meta).T


def decision_margin(scores, candidate, reference, total, penalty, weight):
    """Forecast advantage of this specific switch. Units are expected cases.

    Use unrounded endpoints after total alignment. The second test permits
    each coordinate to vary separately between the two forecasts while
    preserving their total mass. This is a sensitivity set, not a confidence set.
    """
    import numpy as np

    x, y = np.asarray(candidate, bool), np.asarray(reference, bool)
    assert x.sum() == y.sum()
    plus, minus, other = x & ~y, y & ~x, x == y

    def aligned(p):
        p = np.asarray(p, dtype=float)
        z = p * (int(total) / 1e6) / p.sum()
        assert np.all((0 <= z) & (z <= 1))
        return z

    p, q = aligned(scores.fine), aligned(scores.tree)
    w = aligned((1 - weight) * scores.fine + weight * scores.tree)
    lo, hi = np.minimum(p, q), np.maximum(p, q)
    entering = np.asarray(scores.cell) >= 2
    diff = int((entering & x).sum()) - int((entering & y).sum())
    cost = penalty * diff / 1e6

    def gain(v):
        return v[plus].sum() - v[minus].sum() - cost

    down, up = w - lo, hi - w
    a, b = down[plus].sum(), up[minus].sum()
    u, v = up[other].sum(), down[other].sum()
    loss = min(a + b, 2 * b + u, 2 * a + v)
    mixed = min(gain(p), gain(q))
    value = gain(w)
    box = value - loss
    assert box <= mixed + 1e-9 and mixed <= value + 1e-9
    # Explicit primal movement verifying the adverse allocation.
    risk = w.copy()

    def move(group, margin, amount, sign):
        if amount > 0 and margin[group].sum() > 0:
            risk[group] += sign * margin[group] * amount / margin[group].sum()

    a0, b0 = min(a, b + u), min(b, a + v)
    move(plus, down, a0, -1)
    move(minus, up, b0, 1)
    if a0 > b0:
        move(other, up, a0 - b0, 1)
    else:
        move(other, down, b0 - a0, -1)
    assert abs(risk.sum() - w.sum()) < 1e-8 and abs(gain(risk) - box) < 1e-8
    assert ((lo - 1e-9 <= risk) & (risk <= hi + 1e-9)).all()
    return dict(
        Added=diff,
        Swaps=int(plus.sum()),
        Charge=cost,
        Logit=gain(p),
        Tree=gain(q),
        Blend=value,
        Fall=a,
        Rise=b,
        OutsideUp=u,
        OutsideDown=v,
        Mixture=mixed,
        Box=box,
        GlobalPass=int(mixed > 1e-9),
        LocalPass=int(box > 1e-9),
    )


def check_archive(book):
    """Prove each conditional ceiling by one feasible witness and a hitting set."""
    from collections import Counter, defaultdict
    from fractions import Fraction
    from math import comb

    forced = defaultdict(Counter)
    data = defaultdict(Counter)
    for y in rows(book, "ArchiveCells"):
        c = y["Band"] if y["Old"] else 3 - y["Band"]
        data[y["Date"]][c, y["Score"]] += y["Count"]
    cfg = {a["Date"]: a for a in rows(book, "Limits")}
    for y in rows(book, "Demands"):
        forced[y["Date"], y["Plan"], y["Request"]][y["Cell"], y["Score"]] += y["Seats"]

    def can(d, t, k, cap, r, z):
        assert t <= d
        group = Counter()
        for (c, s), n in t.items():
            group[c] += n
        left = k - t.total()
        lo = max(0, sum(n for (c, s), n in d.items() if c == 0) - cap - group[0])
        new = r - group[2] - group[3]
        far = cap - group[3]
        if min(left - lo, far, new) < 0:
            return False
        value = sum(s * n for (c, s), n in t.items())
        # Visit score levels in decreasing order, keeping room for mandatory seats.
        for c, s in sorted(d, key=lambda x: -x[1]):
            n = d[c, s] - t[c, s]
            if c == 0:
                take = min(n, lo)
                lo -= take
                n -= take
                left -= take
                value += s * take
            take = min(n, left - lo, far if c == 3 else k, new if c >= 2 else k)
            new -= take * (c >= 2)
            far -= take * (c == 3)
            left -= take
            value += s * take
        return left == lo == 0 and value >= z

    def group_names(x):
        return frozenset() if x == "None" else frozenset(int(k) for k in str(x).split())

    def minimum_omissions(clauses):
        if not clauses:
            return 0
        first = min(clauses, key=len)
        return 1 + min(minimum_omissions([z for z in clauses if i not in z]) for i in first)

    cuts = defaultdict(list)
    for y in rows(book, "Conflicts"):
        cuts[y["Date"], y["Plan"]].append((y["Request"], group_names(y["Members"])))
    totals = Counter()
    limits = rows(book, "Witnesses")
    for y in limits:
        day, rule = y["Date"], y["Plan"]
        a = cfg[day]

        def test(name):
            w = forced[day, rule, name]
            assert w
            return can(data[day], w, a["k"], y["Approvals"], y["Cap"], a["target"])

        assert test("Witness")
        universe = set(range(1, y["Pool"] + 1))
        omit = group_names(y["Omit"])
        assert omit <= universe and len(omit) == y["Pool"] - y["Exact"]
        constraints = []
        for key, ids in cuts[day, rule]:
            assert ids <= universe and (ids & omit) and not test(key)
            constraints.append(ids)
        assert len(constraints) == y["Cuts"] and minimum_omissions(constraints) == len(omit)
        totals[rule] += y["Exact"]
    assert len(limits) == 44 and totals == dict(Stop=1042, One=1045, Net=1051, Price=1025)
    print("All 44 archival order ceilings verified conditionally on the grouped requests.")
    # Recompute the exact distribution under independent draws within partial cells.
    inputs = rows(book, "Draws")
    for a in rows(book, "Lotteries"):
        subset = [x for x in inputs if x["Plan"] == a["Plan"]]
        dist = {sum(x["Full"] for x in subset): Fraction(1)}
        for x in subset:
            for entry in str(x["Partial"]).split():
                if entry == "None":
                    continue
                n, y, k = map(int, entry.split("/"))
                after = Counter()
                for i in range(max(0, k + y - n), min(k, y) + 1):
                    p = Fraction(comb(y, i) * comb(n - y, k - i), comb(n, k))
                    for j, q in dist.items():
                        after[i + j] += p * q
                dist = after
        assert sum(dist.values()) == 1 and (min(dist), max(dist)) == (a["Low"], a["High"])
        assert abs(float(sum(i * q for i, q in dist.items())) - a["Mean"]) < 1e-8
        for status, prob in [("Actual", "Prob"), ("Secondary", "SecondaryProb")]:
            assert a[status] == sum(x[status] for x in subset)
            assert abs(float(sum(q for i, q in dist.items() if i >= a[status])) - a[prob]) < 1e-8
    print("All five conditional distributions verified by exact convolution.")


def verify_mass():
    """Solve independent small fixed-total linear programs for the adverse margin."""
    import numpy as np
    from scipy.optimize import linprog
    from types import SimpleNamespace

    rng = np.random.default_rng(8291)
    tested = 0
    for n in range(4, 21):
        for _ in range(14):
            a = rng.random(n)
            b = rng.random(n)
            alpha = rng.random()
            if _ % 6 == 0:
                alpha = 0
            if _ % 5 == 0:
                b = a
            S = SimpleNamespace(fine=a, tree=b, cell=rng.integers(0, 4, n))
            k = rng.integers(1, n)
            x = np.zeros(n, bool)
            y = np.zeros(n, bool)
            x[rng.choice(n, k, replace=False)] = True
            y[rng.choice(n, k, replace=False)] = True
            total = 730000
            p, q = [v * 0.73 / v.sum() for v in (a, b)]
            penalty = 1391
            result = decision_margin(S, x, y, total, penalty, alpha)
            delta = x.astype(int) - y.astype(int)
            check = linprog(
                delta,
                A_eq=np.ones((1, n)),
                b_eq=[0.73],
                bounds=list(zip(np.minimum(p, q), np.maximum(p, q))),
                method="highs",
            )
            assert check.success
            assert abs(result["Box"] - (check.fun - result["Charge"])) < 1e-8
            tested += 1
    print(tested, "independent fixed-mass linear programs agree.")


def verify_selection(book):
    """Check limits, gains, dual bounds and mixture stress tests from aggregates."""
    import math

    verify_mass()
    import collections

    cfg = {r["Date"]: r for r in rows(book, "Limits")}
    decisions = {(r["Date"], r["Policy"]): r for r in rows(book, "Decisions")}
    assert len(decisions) == 17 * len(cfg)
    for (day, rule), row in decisions.items():
        info = cfg[day]
        other = rule in ("Tariff", "Price", "SectorPrice")
        ref = decisions[day, "Tariff" if other else "Minimum"]
        assert row["Hits"] == ref["Hits"] + row["In"] - row["Out"]
        assert row["Score"] >= info["target"]
        assert row["Pence"] == 300 * row["Approvals"] + 190 * row["Moves"]
        assert 0 <= row["In"] <= row["Entered"] and 0 <= row["Out"] <= row["Entered"]
        if other:
            assert (row["Approvals"], row["Moves"]) == (info["cash"], info["rprice"])
        else:
            assert row["Approvals"] == info["d"] and info["rmin"] <= row["Moves"] <= info["g"]
            assert row["Hits"] == decisions[day, "Greedy"]["Hits"] + row["GainG"] - row["LossG"]
    for x in rows(book, "Bounds"):
        r = decisions[x["Date"], x["Policy"]]
        a, b = x["Num"], x["Den"]
        assert a >= 0 and b > 0 and x["Target"] == cfg[x["Date"]]["target"]
        p0, p1, p2, p3 = (x["P" + str(j)] for j in range(4))
        assert p0 <= p1 <= p2 <= p3
        upper = x["K"] * p1 - x["Floor"] * (p1 - p0) + x["Cap"] * (p2 - p1) + x["D"] * (p3 - p2)
        upper += x["Positive"] - a * x["Target"]
        assert upper == x["Bound"] and x["Initial"] <= x["Final"] <= x["Numeric"] <= upper // b
        scale = x["Cap"] - x["Min"] + 1
        assert x["Final"] == scale * (x["Value"] - x["Fee"] * r["Moves"]) - r["Moves"]
        assert x["MicroGap"] == (upper // b - x["Final"] + x["Cap"] - r["Moves"]) // scale
    for x in rows(book, "Margins"):
        a, b, u, v = (x[k] for k in ["Fall", "Rise", "OutsideUp", "OutsideDown"])
        assert abs(x["Mixture"] - min(x["Logit"], x["Tree"])) < 1e-8
        assert abs(x["Box"] - x["Blend"] + min(a + b, 2 * b + u, 2 * a + v)) < 1e-8
        assert x["Box"] <= x["Mixture"] + 1e-8
        assert x["GlobalPass"] == int(x["Mixture"] > 1e-9)
        assert x["LocalPass"] == int(x["Box"] > 1e-9)
    for y in rows(book, "Crossover"):
        if y["Files"] > 0:
            assert abs(y["Switch"] - y["Same"] - y["Total_diff"]) < 1e-7
            assert abs(y["Total_diff"] - y["Prior_diff"] - y["Receiver_diff"]) < 1e-7
    extra = [k for k in cfg if k[0] in "AO" and k[1:].isdigit()]
    if extra:
        check_archive(book)
        grades, cells = collections.defaultdict(list), collections.defaultdict(list)
        for y in rows(book, "ArchiveGrades"):
            grades[y["Date"]].append((y["Grade"], y["Old"], y["Count"]))
        for y in rows(book, "ArchiveCells"):
            cells[y["Date"]].append((y["Old"], y["Band"], y["Score"], y["Count"]))
        for k in extra:
            frontier, wit = quota_frontier(grades[k], cells[k])
            start, full, total, raw = wit[:4]
            t = cfg[k]
            d = t["d"]
            assert min(frontier) == d and frontier[d][0] == t["rmin"]
            cash = min(frontier, key=lambda i: (300 * i + 190 * frontier[i][0], i))
            assert cash == t["cash"] and frontier[cash][0] == t["rprice"]
            assert (2 * start + full + 1) // 2 == t["target"]
            assert annual_price(full, total, raw, d, t["rmin"]) == t["rate"]
        for rule in ("Minimum", "Greedy", "Net", "Tariff", "Price"):
            tot = [
                sum(decisions[d, rule][col] for d in extra) for col in ("Moves", "Hits", "Pence")
            ]
            print("Archive", rule, *tot)
    print(
        len(cfg), "dates and", len(decisions), "decisions verified against their resource limits."
    )


def profile_codes(frame):
    """Profiles for annual calibration. The text-availability flag is not an industry."""
    import numpy as np

    b = frame[["sector" + str(i) for i in range(1, 17)]].fillna(0).to_numpy(bool)
    sector = np.where(b.any(1), b.argmax(1) + 1, 0)
    age = (frame.stamp - frame.birth).dt.days.to_numpy() > 182
    cap = frame.capital.to_numpy(float)
    amount = np.where(np.isnan(cap), 0, 1 + (cap > 1000).astype(int))
    return ((sector * 2 + age) * 3 + amount) * 2 + (frame.recent.to_numpy() > 0)


def annual_corrections(training):
    """Separate residual factors from three out-of-fold predictions per historical year."""
    import numpy as np
    import pandas as pd
    from threadpoolctl import threadpool_limits

    if training.stamp.nunique() != 2 or not training.sid.is_unique:
        raise ValueError("Two dated training years with distinct identifiers are required.")
    rows = []
    with threadpool_limits(1):
        for day, sample in training.groupby("stamp", sort=True):
            x = sample.reset_index(drop=True)
            z = np.asarray(x.sid, dtype=np.uint64) + np.uint64(1500031)
            z = (z ^ (z >> 30)) * np.uint64(0xBF58476D1CE4E5B9)
            z = (z ^ (z >> 27)) * np.uint64(0x94D049BB133111EB)
            folds = (z ^ (z >> 31)) % np.uint64(3)
            predicted = np.zeros(len(x))
            for j in range(3):
                case = folds == j
                test = x.loc[case].drop(columns=["event", "by6", "lead30", "late"], errors="ignore")
                if not case.any() or x.loc[~case, "event"].nunique() != 2:
                    raise ValueError("Insufficient information for annual calibration")
                p = _grade_models(x.loc[~case], test)
                assert p.sid.equals(test.sid)
                predicted[case] = 0.5 * (p.fine + p.tree).to_numpy()
            cells = profile_codes(x)
            n = np.bincount(cells, minlength=204)
            obs = np.bincount(cells, weights=x.event.astype(int), minlength=204)
            exp = np.bincount(cells, weights=predicted, minlength=204)
            exp *= obs.sum() / exp.sum()
            var = max(0.0, float((((obs - exp) ** 2 - obs).sum()) / (exp @ exp)))
            mult = (1 + var * obs) / (1 + var * exp)
            rows.append(
                pd.DataFrame(
                    dict(
                        year=day.year,
                        profile=np.arange(204),
                        firms=n,
                        observed=obs.astype(int),
                        expected=exp,
                        variance=var,
                        factor=mult,
                    )
                )
            )
    return pd.concat(rows, ignore_index=True)


def corrected_scores(scored, features, factors, weight, total):
    import numpy as np

    if "event" in features or "event" in scored:
        raise ValueError("Remove outcome columns")
    c = profile_codes(features.set_index("sid").loc[scored.sid])

    def align(x):
        v = x * int(total) / x.sum()
        assert np.min(v) >= 0 and np.max(v) < 1e6
        return np.rint(v).astype(np.int64)

    p = scored.fine.to_numpy() * (1 - weight) + scored.tree.to_numpy() * weight
    rates = [
        t.sort_values("profile").factor.to_numpy()[c] for _, t in factors.groupby("year", sort=True)
    ]
    assert len(rates) == 2
    return align(p), align(p * rates[0]), align(p * rates[1]), c


def direct_edges(f, ref, pick):
    """Pairs (addition, withdrawal) that reverse both continuous scores in one leaf."""
    import numpy as np

    cell, s, a, b = [f[k].to_numpy() for k in ("cell", "s", "fine", "tree")]
    drops = np.flatnonzero(ref & ~pick)
    return [
        (int(i), int(j))
        for i in np.flatnonzero(pick & ~ref)
        for j in drops[
            (cell[drops] == cell[i]) & (s[drops] >= s[i]) & (a[drops] > a[i]) & (b[drops] > b[i])
        ]
    ]


def cancel_pairs(f, ref, pick, value=None):
    """Restore conflicting pairs, optionally only if the additive objective permits it."""
    import numpy as np

    a = pick.copy()
    s = f.s.to_numpy()
    t = f.tie.to_numpy()
    for i, j in sorted(
        direct_edges(f, ref, pick), key=lambda e: (s[e[0]], t[e[0]], -s[e[1]], t[e[1]])
    ):
        if a[i] and not a[j] and (value is None or value[i] <= value[j]):
            a[i] = False
            a[j] = True
    assert all(value is not None and value[i] > value[j] for i, j in direct_edges(f, ref, a))
    return a


def cell_repair(f, ref, value):
    """Preserve each leaf-grade count, then favor the reference at a value tie."""
    import numpy as np

    take = ref.copy()
    for ix in f.groupby(["cell", "s"]).indices.values():
        m = int(ref[ix].sum())
        if 0 < m < len(ix):
            order = np.lexsort((f.tie.to_numpy()[ix], ~ref[ix], -value[ix]))
            take[ix] = False
            take[ix[order[:m]]] = True
    return take


def robust_changes(scored, base, params, risk1, risk2, seconds=25):
    """Work with integer millionths. Base lists use the graded official ranking."""
    import numpy as np
    import pandas as pd

    f = scored
    k, z, d, g, m, t, dd, rr = [
        params[j] for j in ("k", "target", "d", "g", "rmin", "rate", "cash", "rprice")
    ]
    ref = base.Minimum.to_numpy(bool)
    lower = np.minimum(risk1, risk2)
    upper = np.maximum(risk1, risk2)
    midpoint = (risk1 + risk2 + 1) // 2
    mu = np.where(ref, upper, lower)
    results = {}
    audits = {}
    cache = {}
    for name, alt, ceiling, fee, utility in [
        ("Guard", False, g, t, mu),
        ("Fixed", False, m, t, mu),
        ("Unpriced", False, g, 0, mu),
        ("Twice", False, g, 2 * t, mu),
        ("Middle", False, g, t, midpoint),
        ("Earlier", False, g, t, risk1),
        ("Later", False, g, t, risk2),
        ("Economy", True, rr, 0, np.where(base.Tariff.to_numpy(bool), upper, lower)),
    ]:
        r = base.Tariff.to_numpy(bool) if alt else ref
        cap = dd if alt else d
        minimum = rr if alt else m
        key = (cap, ceiling, fee, utility.tobytes())
        if key not in cache:
            solver = PricedSelection(f.cell, f.s, k, z, cap, ceiling, minimum)
            cache[key] = solver.solve(utility, fee, seconds=seconds)
        pick, a = cache[key]
        pick = cancel_pairs(f, r, pick, utility)
        change = int(utility[pick].sum() - utility[r].sum())
        net = change - fee * (int((pick & f.cell.ge(2).to_numpy()).sum()) - minimum)
        if net <= 0:
            pick = r.copy()
        if (
            name == "Twice"
            and a["status"] != 0
            and audits["Guard"]["status"] == 0
            and int((results["Guard"] & f.cell.ge(2).to_numpy()).sum()) == m
        ):
            pick = results["Guard"].copy()
            net = int(utility[pick].sum() - utility[ref].sum())
        results[name] = pick
        audits[name] = dict(a, certified=max(0, int(net)), ceiling=ceiling)
    out = cancel_pairs(f, ref, results["Guard"])
    if mu[out].sum() - mu[ref].sum() <= t * ((out & f.cell.ge(2).to_numpy()).sum() - m):
        out = ref.copy()
    results["Restore"] = out
    results["Cells"] = cell_repair(f, ref, mu)
    return pd.DataFrame(results), audits


def bipartite_witness(left, right, weight):
    """Integer certificate for a nonnegative optional matching. Zero fills are ignored."""
    import numpy as np
    from scipy.optimize import linear_sum_assignment

    w = np.asarray(weight, dtype=np.int64)
    if w.shape != (len(left), len(right)) or (w < 0).any():
        raise ValueError("Invalid weights")
    rows, cols = linear_sum_assignment(w, maximize=True)
    x = rows[w[rows, cols] > 0]
    y = cols[w[rows, cols] > 0]
    mate = np.full(len(right), -1, dtype=int)
    mate[y] = x
    # Tight matched edges express right prices through their partners.
    u = np.zeros(len(left), np.int64)
    for step in range(len(left) + 2):
        v = np.zeros(len(right), np.int64)
        v[y] = w[x, y] - u[x]
        assert (v >= 0).all()
        a = np.maximum(0, (w - v).max(axis=1, initial=0))
        if np.array_equal(a, u):
            break
        u = a
    assert (w <= u[:, None] + v[None, :]).all()
    assert int(u.sum() + v.sum()) == int(w[x, y].sum())
    return list(zip(x.tolist(), y.tolist())), u, v


def supported_pairs(f, reference, q1, q2, shared=False):
    """Matched reversals within the same grade and leaf. No outcome input."""
    import numpy as np

    a = f.fine.to_numpy()
    b = f.tree.to_numpy()
    take = reference.copy()
    edges = []
    numbers = [0, 0, 0]
    for key, ix in f.groupby(["cell", "s"], sort=True).indices.items():
        enter = ix[~reference[ix]]
        drop = ix[reference[ix]]
        if not len(enter) or not len(drop):
            continue
        i, j = enter[:, None], drop[None, :]
        ok = (a[j] > a[i]) & (b[j] > b[i])
        numbers[0] += int(ok.sum())
        w = (
            np.minimum(q1[i] - q1[j], q2[i] - q2[j])
            if shared
            else (np.minimum(q1[i], q2[i]) - np.maximum(q1[j], q2[j]))
        )
        w = np.where(ok & (w > 0), w, 0)
        if not w.any():
            continue
        numbers[1] += int((w > 0).sum())
        li = np.flatnonzero((w > 0).any(1))
        ri = np.flatnonzero((w > 0).any(0))
        enter = enter[li]
        drop = drop[ri]
        w = w[np.ix_(li, ri)]
        selected, u, v = bipartite_witness(enter, drop, w)
        for x, y in selected:
            take[enter[x]] = True
            take[drop[y]] = False
        numbers[2] += int(u.sum() + v.sum())
        for x, y in zip(*w.nonzero()):
            incoming = int(enter[x])
            outgoing = int(drop[y])
            edges.append(
                (
                    incoming,
                    outgoing,
                    int(w[x, y]),
                    int(u[x]),
                    int(v[y]),
                    int((x, y) in selected),
                    int(q1[incoming] - q1[outgoing]),
                    int(q2[incoming] - q2[outgoing]),
                )
            )
    assert int((take & ~reference).sum()) == sum(e[5] for e in edges)
    return take, edges, numbers


def reversal_lists(f, base, factors, params):
    """A fixed unit prior compared with estimated dispersion."""
    import numpy as np
    import pandas as pd

    wt = params["weight"]
    p = f.fine.to_numpy() * (1 - wt) + f.tree.to_numpy() * wt

    def unit(t):
        t = t.sort_values("profile")
        rate = ((1 + t.observed) / (1 + t.expected)).to_numpy()[f.profile.to_numpy()]
        val = p * rate
        return np.rint(val * int(params["total"]) / val.sum()).astype(np.int64)

    q1, q2 = [unit(t) for _, t in factors.groupby("year", sort=True)]
    out = {}
    ledger = []
    profile = []
    for label, r, a, b, shared in [
        ("Pair", "Minimum", f.risk1.to_numpy(), f.risk2.to_numpy(), False),
        ("Unit", "Minimum", q1, q2, False),
        ("Shared", "Minimum", q1, q2, True),
        ("Billed", "Tariff", q1, q2, True),
    ]:
        selection, pairs, stats = supported_pairs(f, base[r].to_numpy(bool), a, b, shared)
        out[label] = selection
        profile.append((label, *stats))
        ledger.extend((label, *row) for row in pairs)
    return pd.DataFrame(out), ledger, profile


def calendar_matching(entries, start=None):
    """Common-year maximin on strictly improving edges.
    Each entry has two vertex indices followed by the two integer improvements.
    """
    import numpy as np
    from fractions import Fraction
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import coo_matrix

    if not len(entries):
        return [], [], [0, 1, 0, 0, 0, 0, 0, 0]
    a, b, m, n = np.asarray(entries, dtype=np.int64).T
    ls, l = np.unique(a, return_inverse=True)
    rs, r = np.unique(b, return_inverse=True)
    l, r = l.ravel(), r.ravel()
    count = len(l)
    assert np.all(m > 0) and np.all(n > 0) and len(set(zip(l, r))) == count
    where = {(int(i), int(j)): k for k, (i, j) in enumerate(zip(l, r))}

    def amounts(idx):
        return (int(m[idx].sum()), int(n[idx].sum()))

    def support(x):
        h, t = x.numerator, x.denominator
        w = np.zeros((len(ls), len(rs)), dtype=np.int64)
        w[l, r] = m * h + n * (t - h)
        assert int(w.max()) * min(w.shape) < 2**52
        chosen, u, v = bipartite_witness(ls, rs, w)
        ids = [where[pair] for pair in chosen]
        A, B = amounts(ids)
        return ids, A, B, u, v

    def slope(data):
        return data[1] - data[2]

    def value(data):
        return min(data[1:3])

    x = Fraction(0)
    lo = support(x)
    cand = lo
    if slope(lo) < 0:
        x = Fraction(1)
        hi = support(x)
        cand = hi
        if slope(hi) > 0:
            for _ in range(count * 10 + 100):
                x = Fraction(lo[2] - hi[2], slope(hi) - slope(lo))
                cand = support(x)
                if slope(cand) == 0 or (cand[2] - lo[2]) + x * (slope(cand) - slope(lo)) == 0:
                    break
                if slope(cand) < 0:
                    lo = cand
                else:
                    hi = cand
            else:
                raise ArithmeticError("No supporting weight")
    up = int(cand[3].sum() + cand[4].sum())
    floor = up // x.denominator
    choice = cand[0]
    if slope(cand) != 0 and 0 < x < 1:
        choice = max((lo, hi, cand), key=value)[0]
    used = status = 0
    val = min(amounts(choice))
    if start is not None:
        assert all(0 <= j < count for j in start)
        assert len(set(l[start])) == len(set(r[start])) == len(start)
        if min(amounts(start)) == floor:
            choice = list(start)
            val = floor
    if floor > val:
        used = 1
        ids = np.arange(count)
        z = len(ls) + len(rs)
        ri = np.r_[l, len(ls) + r, np.full(count, z), np.full(count, z + 1), z, z + 1]
        ci = np.r_[ids, ids, ids, ids, count, count].astype(int)
        ww = np.r_[np.ones(2 * count), -m, -n, 1, 1]
        mat = coo_matrix((ww, (ri, ci)), shape=(z + 2, count + 1)).tocsc()
        lc = LinearConstraint(mat, -np.inf, np.r_[np.ones(z), 0, 0])
        result = milp(
            np.r_[np.zeros(count), -1.0],
            integrality=1,
            bounds=Bounds(np.r_[np.zeros(count), val], np.r_[np.ones(count), floor]),
            constraints=lc,
            options=dict(mip_rel_gap=0.0, time_limit=45.0),
        )
        status = result.status
        if result.x is not None:
            ids = np.flatnonzero(result.x[:-1] > 0.5).tolist()
            if min(amounts(ids)) > val:
                choice = ids
    f, g = amounts(choice)
    assert len(set(l[choice])) == len(set(r[choice])) == len(choice)
    assert min(f, g) <= floor
    witness = [(int(cand[3][i]), int(cand[4][j])) for i, j in zip(l, r)]
    return choice, witness, [x.numerator, x.denominator, up, f, g, floor - min(f, g), used, status]


def verify_calendar_bound(edges, incumbent, limit=200000):
    """Branch on vertex membership in a graph with additive endpoint scores.
    Vertex bonuses enforce presence. Verify each support optimum via a dual.
    """
    import numpy as np
    from fractions import Fraction as Q

    goal = int(incumbent) + 1
    if not len(edges):
        assert goal == 1
        return 1
    a, b, f, h = np.asarray(edges, dtype=np.int64).T
    x, l = np.unique(a, return_inverse=True)
    y, r = np.unique(b, return_inverse=True)
    l, r = l.ravel(), r.ravel()
    n, m = len(x), len(y)
    assert np.all(f > 0) and np.all(h > 0)
    where = {(int(i), int(j)): k for k, (i, j) in enumerate(zip(l, r))}
    assert len(where) == len(edges)
    # Check additivity component by component before using a vertex split.
    diff = [[] for _ in range(n + m)]
    for i, j, z in zip(l, r, f - h):
        diff[i].append((n + j, -int(z)))
        diff[n + j].append((i, int(z)))
    slope = {}
    for s in range(n + m):
        if s in slope:
            continue
        slope[s] = 0
        work = [s]
        while work:
            i = work.pop()
            for j, z in diff[i]:
                if j in slope:
                    assert slope[j] == slope[i] + z
                else:
                    slope[j] = slope[i] + z
                    work.append(j)
    # Interchangeable vertices have identical neighbors and both edge weights.
    # Choosing the first k representatives loses no objective vectors.
    twins = {}
    for j0 in range(n + m):
        mask = l == j0 if j0 < n else r == j0 - n
        neighbors = r if j0 < n else l
        signature = (j0 < n, tuple(sorted(zip(neighbors[mask], f[mask], h[mask]))))
        twins.setdefault(signature, []).append(j0)
    sets = list(twins.values())
    better = [set([i]) for i in range(n + m)]
    worse = [set([i]) for i in range(n + m)]
    for part, z in [(range(n), 0), (range(n, n + m), n)]:
        table = []
        for i in part:
            mask = l == i if z == 0 else r == i - z
            nbr = r if z == 0 else l
            table.append(dict(zip(nbr[mask], zip(f[mask], h[mask]))))
        for i in part:
            for j in part:
                if i == j:
                    continue
                p, q = table[i - z], table[j - z]
                if len(p) < len(q) or (p == q and i > j):
                    continue
                if all(k in p and p[k][0] >= u and p[k][1] >= v for k, (u, v) in q.items()):
                    better[j].add(i)
                    worse[i].add(j)
    todo = [(frozenset(), frozenset(), Q(0))]
    count = 0
    while todo:
        must, banned, first = todo.pop()
        count += 1
        if count > limit:
            raise ArithmeticError("Proof budget exceeded")
        have = np.zeros(n + m, dtype=np.int64)
        have[list(must)] = 1
        off = np.zeros(n + m, dtype=bool)
        off[list(banned)] = True
        free = ~(off[l] | off[n + r])
        if not free.any():
            continue
        plus = have[l] + have[n + r]

        def call(z):
            p, d = z.numerator, z.denominator
            w = np.zeros((n, m), np.int64)
            val = p * f + (d - p) * h
            big = int(val[free].sum()) + 1
            assert (2 * big + int(val.max())) * min(n, m) < 2**52
            w[l[free], r[free]] = val[free] + big * plus[free]
            picked, u, v = bipartite_witness(x, y, w)
            sel = set(i for i, j in picked) | set(n + j for i, j in picked)
            if not must.issubset(sel):
                return True, 0, 0, set()
            inds = [where[ij] for ij in picked]
            aa, bb = int(f[inds].sum()), int(h[inds].sum())
            assert min(aa, bb) < goal
            high = int(u.sum() + v.sum()) - len(must) * big
            assert high == p * aa + (d - p) * bb
            return high < d * goal, aa - bb, bb, sel

        q = call(first)
        if q[0]:
            continue
        if q[1] < 0:
            lo, hi = q, call(Q(1))
        else:
            lo, hi = call(Q(0)), q
        if lo[0] or hi[0]:
            continue
        assert lo[1] < 0 < hi[1]
        while True:
            z = Q(lo[2] - hi[2], hi[1] - lo[1])
            cur = call(z)
            if cur[0]:
                break
            if (cur[1] - lo[1]) * z + cur[2] - lo[2] == 0:
                # A change of slope must change at least one matched vertex.
                changes = []
                for twins0 in sets:
                    c1 = len(lo[3].intersection(twins0))
                    c2 = len(hi[3].intersection(twins0))
                    if c1 != c2:
                        changes.append(
                            (
                                abs((c1 - c2) * slope[twins0[0]]),
                                -twins0[0],
                                twins0,
                                (c1 + c2 + 1) // 2,
                            )
                        )
                _, _, group, k = max(changes)
                assert group[k - 1] not in banned | must
                cut = group[k - 1]
                if not (must & worse[cut]):
                    todo.append((must, banned | worse[cut], z))
                if not (banned & better[cut]):
                    todo.append((must | better[cut], banned, z))
                break
            if cur[1] < 0:
                lo = cur
            else:
                hi = cur
    return count


def matching_range(graph, marked_in, marked_out, value):
    """Outcome range conditional on a known integer optimum. Diagnostic only."""
    h = len(marked_in) + len(marked_out)
    if h == 0:
        return 0, 0, 0, 0
    answers = []
    factor = h + 1
    for sign in (-1, 1):
        aug = []
        for i, j, a, b in graph:
            v = sign * (int(i in marked_in) - int(j in marked_out))
            aug.append((i, j, factor * a + v, factor * b + v))
        ids, dual, cert = calendar_matching(aug)
        score = min(cert[3:5])
        nodes = verify_calendar_bound(aug, score)
        observed = sum(int(graph[k][0] in marked_in) - int(graph[k][1] in marked_out) for k in ids)
        assert score == factor * value + sign * observed
        answers.extend((observed, nodes))
    assert answers[0] <= answers[2]
    return tuple(answers)


def screen_reversals(training, evaluation, seconds=25):
    """Fit on two dated cohorts and return the 21 selections for one date.

    Training data and identifiers follow fit_grades. Decisions must precede
    outcome linkage. Matched identifiers are returned separately from the full decisions.
    """
    import numpy as np
    import pandas as pd

    if training.stamp.nunique() != 2 or evaluation.stamp.nunique() != 1:
        raise ValueError("Supply two training dates and one decision date.")
    early = training.stamp.min()
    first = training[training.stamp == early]
    second = training[training.stamp != early]
    fit = fit_grades(first, second.drop(columns=["event", "by6", "lead30"], errors="ignore"))
    wt = blend_weight(fit, second.event)
    raw = fit_grades(training, evaluation)
    chosen = graded_screen(raw)
    f = raw.sort_values(["u", "tie"], ascending=[False, True]).reset_index(drop=True)
    k = (len(f) + 9) // 10
    f["old"] = (f.index < k).astype(int)
    f["band"] = f.u.eq(f.u.iat[k - 1]).astype(int)
    f["cell"] = np.where(f.old, f.band, 3 - f.band)

    def hist(fields):
        return list(f.groupby(fields).size().reset_index().itertuples(index=False, name=None))

    front, witness = quota_frontier(hist(["u", "old"]), hist(["old", "band", "s"]))
    start, full, total, raw_total, _, _ = witness
    z = (2 * start + full + 1) // 2
    greedy = chosen.loc[f.sid, "Greedy"].to_numpy()
    d = max(int(((f.cell == 0) & ~greedy).sum()), int(((f.cell == 3) & greedy).sum()))
    g = int(((f.cell >= 2) & greedy).sum())
    m = front[d][0]
    assert m <= g and d == min(front)
    cash = min(front, key=lambda i: (300 * i + 190 * front[i][0], i))
    least = front[cash][0]
    tau = annual_price(full, total, raw_total, d, m)
    if (
        training.stamp.max() + pd.DateOffset(months=8) >= evaluation.stamp.min()
        or training.sid.isin(evaluation.sid).any()
    ):
        raise ValueError("Use disjoint training cohorts with mature outcomes.")
    ref = chosen.loc[f.sid, ["Minimum", "Greedy", "Tariff"]].reset_index(drop=True)
    factors = annual_corrections(training)
    aux, p1, p2, codes = corrected_scores(f, evaluation, factors, wt, total)
    f = f.assign(profile=codes, aux=aux, risk1=p1, risk2=p2)
    params = dict(
        k=k, d=d, g=g, rmin=m, target=z, cash=cash, rprice=least, total=total, rate=tau, weight=wt
    )
    calibrated, logs = robust_changes(f, ref, params, p1, p2, seconds)
    paired, ledger, stats = reversal_lists(f, ref, factors, params)
    pairs = [(i, j, a, b) for label, i, j, w, u, v, t, a, b in ledger if label == "Shared"]
    ids, duals, certificate = calendar_matching(pairs)
    current = ref.Minimum.to_numpy(bool).copy()
    for ix in ids:
        i, j, _, _ = pairs[ix]
        assert current[j] and not current[i]
        current[j] = False
        current[i] = True
    nodes = verify_calendar_bound(pairs, min(certificate[3:5]))
    res = pd.concat([ref, calibrated, paired], axis=1)
    for name, cap, top, bottom, fee in [
        ("Net", d, g, m, tau),
        ("Stop", d, m, m, tau),
        ("Price", cash, least, least, 0),
    ]:
        oracle = PricedSelection(f.cell, f.s, k, z, cap, top, bottom)
        res[name], logs[name] = oracle.solve(aux, fee, seconds=seconds)
    res["Calendar"] = current
    res.index = f.sid
    selected = [
        (int(f.sid.iat[pairs[ix][0]]), int(f.sid.iat[pairs[ix][1]]), *pairs[ix][2:]) for ix in ids
    ]
    return res, dict(
        limits=params,
        solves=logs,
        statistics=stats,
        edges=ledger,
        common=certificate,
        duals=duals,
        proof=nodes,
        matched_identifiers=selected,
    )


def exhaustive_reversals():
    """Independent enumeration of small exchange graphs and the endpoint bound."""
    from random import Random

    rng = Random(45021)
    for trial in range(128):
        a, b = rng.randint(1, 4), rng.randint(1, 4)
        left = [(rng.randint(3, 14), rng.randint(3, 14)) for _ in range(a)]
        right = [(rng.randint(0, 8), rng.randint(0, 8)) for _ in range(b)]
        edges = [
            (i, j, h - u, k - v)
            for i, (h, k) in enumerate(left)
            for j, (u, v) in enumerate(right)
            if h > u and k > v and rng.random() < 0.8
        ]

        def enumeration(i, used):
            if i == a:
                yield 0, 0
                return
            yield from enumeration(i + 1, used)
            for s, t, f, h in edges:
                if s == i and t not in used:
                    for first, second in enumeration(i + 1, used | {t}):
                        yield first + f, second + h

        values = list(enumeration(0, set()))
        best = max(min(x, y) for x, y in values)
        ids, _, cert = calendar_matching(edges)
        p, d, up, first, second = cert[:5]
        assert best == min(first, second)
        assert up == max(x * p + (d - p) * y for x, y in values)
        largest = sum(sorted([abs(x - y) for x, y in left + right])[-2:])
        assert 0 <= d * (up - best * d) <= p * (d - p) * largest
        assert verify_calendar_bound(edges, best) > 0
    print("128 common-year optima and endpoint bounds checked by enumeration.")


def verify_reversals(book):
    """Use anonymous histograms, edges and shadow prices. No outcome fitting."""
    from collections import defaultdict

    def groups(name, keys):
        out = defaultdict(list)
        for r in rows(book, name):
            out[tuple(str(r[k]) for k in keys.split())].append(r)
        return out

    caps = {str(r["Date"]): r for r in rows(book, "Filters")}
    assert len(caps) == 38
    grades = groups("CheckGrades", "Date")
    pools = groups("CheckPools", "Date")
    assert len(grades) == 17 and set(grades) == set(pools)
    for key in grades:
        c = caps[key[0]]
        a = [(r["u"], r["old"], r["Count"]) for r in grades[key]]
        b = [(r["old"], r["band"], r["s"], r["Count"]) for r in pools[key]]
        front, wit = quota_frontier(a, b)
        start, full, total, raw, _, _ = wit
        d = min(front)
        cash = min(front, key=lambda i: (300 * i + 190 * front[i][0], i))
        assert (d, front[d][0], cash, front[cash][0]) == tuple(
            c[k] for k in ("D", "Minimum", "Cash", "CashMoves")
        )
        assert (full, total, raw, (2 * start + full + 1) // 2) == tuple(
            c[k] for k in ("Full", "Total", "Raw", "Target")
        )
        assert annual_price(full, total, raw, d, c["Minimum"]) == c["Rate"]
    plans = groups("Exchange", "Date Plan")
    assert len(plans) == 38 * 21 and all(len(g) == 1 for g in plans.values())
    for (day, plan), rs in plans.items():
        v = rs[0]
        c = caps[day]
        alt = plan in {"Price", "Economy", "Tariff", "Billed"}
        base = plans[day, "Tariff" if alt else "Minimum"][0]
        net = plans[day, "Price" if alt else "Net"][0]
        assert (v["N"], v["Seats"]) == (c["N"], c["Seats"])
        assert v["Approvals"] == c["Cash" if alt else "D"]
        if alt:
            assert v["Moves"] == c["CashMoves"]
        else:
            assert c["Minimum"] <= v["Moves"] <= c["Ceiling"]
        if plan in ("Calendar", "Unit", "Pair", "Shared", "Cells", "Fixed", "Stop"):
            assert v["Moves"] == c["Minimum"]
        if plan in ("Guard", "Economy", "Fixed", "Restore", "Cells", "Pair"):
            assert v["Floor"] >= 0
        if plan == "Guard":
            assert v["Crossings"] == 0
        assert v["Pence"] == 300 * v["Approvals"] + 190 * v["Moves"]
        assert (
            v["Hits"]
            == base["Hits"] + v["Gained"] - v["Lost"]
            == net["Hits"] + v["NewNet"] - v["LostNet"]
        )
        assert 0 <= max(v["Gained"], v["Lost"]) <= v["Added"]
        assert max(v["Lead"], v["BySix"]) <= v["Hits"] <= min(v["Seats"], v["Events"])
    edges = groups("Edges", "Date Plan")
    checks = rows(book, "Reversal")
    assert len(checks) == 152

    def prices(graph, left, right, flag, weight):
        u, v = {}, {}
        chosen = set()
        amount = 0
        for r in graph:
            i, j = r["Enter"], r["Drop"]
            a, b = r[left], r[right]
            assert u.setdefault(i, a) == a and v.setdefault(j, b) == b
            assert min(a, b) >= 0 and a + b >= weight(r) > 0
            assert r[flag] in (0, 1)
            if r[flag]:
                assert ("l", i) not in chosen and ("r", j) not in chosen
                chosen.update([("l", i), ("r", j)])
                amount += weight(r)
        return len(chosen) // 2, amount, sum(u.values()) + sum(v.values())

    for c in checks:
        key = str(c["Date"]), c["Plan"]
        graph = edges[key]
        assert len(graph) == c["Eligible"] <= c["Pairs"]
        assert len({(r["Enter"], r["Drop"]) for r in graph}) == len(graph)
        for r in graph:
            assert r["Value"] <= min(r["First"], r["Second"])
            if key[1] in ("Shared", "Billed"):
                assert r["Value"] == min(r["First"], r["Second"])
        n, a, b = prices(graph, "Left", "Right", "Take", lambda r: r["Value"])
        assert n == c["Matched"] == plans[key][0]["Added"] and a == b == c["Value"]
    total = 0
    for z in rows(book, "Common"):
        date = str(z["Date"])
        g = edges[date, "Shared"]
        p, d = z["Num"], z["Den"]
        assert 0 <= p <= d and d >= 1
        count, weighted, upper = prices(
            g, "LeftDual", "RightDual", "Selected", lambda r: p * r["First"] + (d - p) * r["Second"]
        )
        assert upper == z["Upper"] and weighted <= upper
        assert count == plans[date, "Calendar"][0]["Added"]
        for k in ("First", "Second"):
            assert sum(r[k] for r in g if r["Selected"]) == z[k]
        value = min(z["First"], z["Second"])
        assert upper // d - value == z["Gap"] >= 0
        entries = [tuple(r[k] for k in ("Enter", "Drop", "First", "Second")) for r in g]
        total += verify_calendar_bound(entries, value)

    marks = groups("MarkedVertices", "Date Side")
    multiple = []
    for z in rows(book, "EqualValues"):
        key = str(z["Date"])
        data = edges[key, "Shared"]
        g = [tuple(r[k] for k in ("Enter", "Drop", "First", "Second")) for r in data]
        a, b = ({r["Vertex"] for r in marks[key, side]} for side in ("Enter", "Drop"))
        assert len(a) == z["Entrants"] and len(b) == z["Departures"]
        assert a <= {i for i, j, x, y in g} and b <= {j for i, j, x, y in g}
        assert z["Reference"] == plans[key, "Minimum"][0]["Hits"]
        assert z["Actual"] == plans[key, "Calendar"][0]["Hits"]
        picked = [r for r in data if r["Selected"]]
        assert z["Value"] == min(sum(r[k] for r in picked) for k in ("First", "Second"))
        assert z["Actual"] == z["Reference"] + sum(
            int(r["Enter"] in a) - int(r["Drop"] in b) for r in picked
        )
        lo, _, hi, _ = matching_range(g, a, b, z["Value"])
        assert z["Lower"] == z["Reference"] + lo <= z["Actual"] <= z["Reference"] + hi == z["Upper"]
        if hi != lo:
            multiple.append(key)
        for vertex in {"A2017": [16, 21], "TA2014": [6]}.get(key, []):
            remainder = [e for e in g if e[0] != vertex]
            _, _, cert = calendar_matching(remainder)
            value = min(cert[3:5])
            assert verify_calendar_bound(remainder, value)
            assert value == (80169 if key == "A2017" else 21676)
    assert multiple == ["A2017"]
    print("All 38 ranges at tied optima and the three deletion checks verified.")
    points = rows(book, "Thresholds")
    index = {(str(v["Date"]), v["Edge"]): v for v in points}
    expected = {
        (date, j)
        for (date, kind), g in edges.items()
        if kind == "Shared"
        for j, r in enumerate(g, 1)
        if r["Selected"]
    }
    assert set(index) == expected and len(index) == len(points) == 650
    for (key, j), v in index.items():
        r = edges[key, "Shared"][j - 1]
        assert min(r["First"], r["Second"]) == v["Gain"] > 0 and v["Loss"] >= 0
        assert abs(v["Boundary"] - v["Gain"] / (v["Gain"] + v["Loss"])) < 1e-12
    for panel in ("Archive", "Trade", "First", "Repeat", "Known", "H"):
        pairs = [v for v in points if v["Sample"] == panel]
        kept = [sum((4 - k) * v["Gain"] > k * v["Loss"] for v in pairs) for k in range(4)]
        print(
            panel, "favorable pairs at zero, one-quarter, half and three-quarters reversion", kept
        )
    print("17 resource frontiers, 798 lists, 152 exchange graphs and 38 integer bounds verified.")
    print("Independent membership search visited", total, "nodes.")


def one_overflow(scored):
    """One exceptional score. Reject corrections that change the original order."""
    f = scored.copy()
    t = int(f.u.sum())
    raw = int(f.s.sum())
    high = int(f.s.max())
    if high * t < raw * 1000000:
        return f
    if t <= 999999 or (f.s == high).sum() != 1:
        raise ValueError("Expected exactly one exceptional top grade")
    cap = (raw - high) * 999999 // (t - 999999)
    if cap <= f.loc[f.s < high, "s"].max():
        raise ValueError("Cannot preserve the highest grade")
    f.loc[f.s == high, "s"] = cap
    assert int(f.s.max()) * t <= 999999 * int(f.s.sum())
    return f


def select_calibration(gram, cross):
    """Least squares on a triangle. Coordinates are the blend and correction weights."""
    import numpy as np

    h = np.asarray(gram, float)
    c = np.asarray(cross, float)
    vertices = [np.zeros(2), np.array([1.0, 0.0]), np.array([0.0, 1.0])]
    candidates = vertices.copy()
    for i, j in [(0, 1), (0, 2), (1, 2)]:
        x = vertices[i]
        d = vertices[j] - x
        norm = d @ h @ d
        if norm > 0:
            candidates.append(x + np.clip(d @ (c - h @ x) / norm, 0, 1) * d)
    interior = np.linalg.lstsq(h, c, rcond=None)[0]
    if min(interior) >= 0 and sum(interior) <= 1:
        candidates.append(interior)

    def loss(w):
        return float(w @ h @ w - 2 * w @ c)

    best = min(candidates, key=lambda w: (loss(w), w.sum(), w[1]))
    return float(best[0]), float(best[1]), float(candidates[3][0] if h[0, 0] > 0 else 0)


def history_weights(training, factors=None):
    """Same two historical dates. The second estimates weights and is not a test set."""
    import numpy as np

    if training.stamp.nunique() != 2 or not training.sid.is_unique:
        raise ValueError("Need two historical dates")
    if factors is None:
        factors = annual_corrections(training)
    first = training.stamp.min()
    old = training[training.stamp == first]
    val = training[training.stamp != first]
    x = val.drop(columns=["event", "lead30", "by6", "late"], errors="ignore")
    f = fit_grades(old, x)
    weight = blend_weight(f, val.event)
    assert f.sid.equals(val.sid)
    c = profile_codes(x)
    h = factors[factors.year == first.year].sort_values("profile")
    ratio = ((h.observed + 1) / (h.expected + 1)).to_numpy()[c]
    total = f.u.sum() / 1e6

    def scale(x):
        return x * total / x.sum()

    raw = (1 - weight) * f.fine.to_numpy() + weight * f.tree.to_numpy()
    g = scale(f.s.to_numpy(float))
    b = scale(raw)
    adj = scale(raw * ratio)
    y = val.event.to_numpy(float)
    mat = np.column_stack([b - g, adj - g])
    gram = mat.T @ mat
    cross = mat.T @ (y - g)
    a, t, base = select_calibration(gram, cross)
    estimate = g + mat @ np.array([a, t])

    def brier(est):
        return float(np.mean((y - est) ** 2))

    return dict(
        Tree=float(weight),
        Blend=a,
        Correction=t,
        Plain=base,
        N=len(y),
        Events=int(y.sum()),
        BB=float(gram[0, 0]),
        BC=float(gram[0, 1]),
        CC=float(gram[1, 1]),
        BY=float(cross[0]),
        CY=float(cross[1]),
        GradeRisk=brier(g),
        BlendRisk=brier(b),
        AdjustRisk=brier(adj),
        FitRisk=brier(estimate),
    )


def score_components(f, factors, setting, total):
    import numpy as np

    def align(x):
        return x * int(total) / x.sum()

    blend = f.fine.to_numpy() * (1 - setting["Tree"]) + f.tree.to_numpy() * setting["Tree"]
    code = f.profile.to_numpy(int)
    adj = []
    for _, h in factors.groupby("year", sort=True):
        h = h.sort_values("profile")
        adj.append(align(blend * ((1 + h.observed) / (1 + h.expected)).to_numpy()[code]))
    assert len(adj) == 2
    b = align(blend)
    g = align(f.s.to_numpy(float))
    a, t, base = [setting[x] for x in ("Blend", "Correction", "Plain")]
    c = (adj[0] + adj[1]) / 2

    def integer(x):
        assert np.min(x) >= 0 and np.max(x) < 1e6
        return np.rint(x).astype(np.int64)

    return dict(
        Learn=integer(g * (1 - a - t) + a * b + t * c),
        Plain=integer((1 - base) * g + base * b),
        Adjusted=integer(c),
        Native=integer(b),
        Grade=integer(g),
        FirstYear=integer(adj[0]),
        SecondYear=integer(adj[1]),
    )


def grade_queues(f, reference, v, params):
    """Prefix certificate for all primary-optimal allocations at one approval cap."""
    import numpy as np

    k, m, g, d, tau, z = [int(params[n]) for n in ("k", "rmin", "g", "d", "rate", "target")]
    cell, s, t = [f[h].to_numpy() for h in ("cell", "s", "tie")]
    old = cell < 2

    def top(mask):
        ix = np.flatnonzero(mask)
        return ix[np.lexsort([t[ix], ~reference[ix], -v[ix], -s[ix]])]

    # Require the best floor members of leaf 0. Cap leaf 3 by deleting its tail.
    left = max(0, int(np.sum(cell == 0)) - d)
    forced = top(cell == 0)[:left]
    mask = old.copy()
    mask[forced] = False
    existing = np.r_[forced, top(mask)]
    mask = cell == 2
    mask[top(cell == 3)[:d]] = True
    outside = top(mask)
    assert k - g >= left and g <= len(outside)

    def prefix(y, q):
        return np.r_[0, np.cumsum(y[q], dtype=np.int64)]

    r = np.arange(m, g + 1)
    main = prefix(s, existing)[k - r] + prefix(s, outside)[r]
    util = prefix(v, existing)[k - r] + prefix(v, outside)[r]
    assert np.all(np.diff(main, 2) <= 0)
    good = main >= z
    assert main[0] == s[reference].sum() and good[0] and good[-1] and good.all()
    dm = np.diff(main)
    du = np.diff(util)
    assert np.all((np.diff(dm) != 0) | (np.diff(du) <= 0))

    def choose(n):
        mark = np.zeros(len(f), bool)
        mark[existing[: k - n]] = True
        mark[outside[:n]] = True
        return mark

    best = int(np.argmax(util - tau * r))
    return choose(int(r[best])), choose(m), list(zip(r.tolist(), main.tolist(), util.tolist()))


def increment_lists(f, base, params, components, seconds=35):
    """Learned policy, resource-matched comparisons and grade-first allocations."""
    import numpy as np
    import pandas as pd

    m, d, g, k, tau, z, dc, rc = [
        int(params[i]) for i in ("rmin", "d", "g", "k", "rate", "target", "cash", "rprice")
    ]
    prior = base.Minimum.to_numpy(bool)
    current = f.cell.ge(2).to_numpy()
    val = components["Learn"]
    result = {}
    details = {}
    cache = {}
    for name, score, cap, ceiling, lo, price in [
        ("Hold", "Learn", d, m, m, tau),
        ("Learn", "Learn", d, g, m, tau),
        ("Plain", "Plain", d, g, m, tau),
        ("Adjusted", "Adjusted", d, g, m, tau),
        ("Zero", "Learn", d, g, m, 0),
        ("Double", "Learn", d, g, m, 2 * tau),
        ("LowBill", "Learn", dc, rc, rc, 0),
    ]:
        v = components[score]
        ref = base.Tariff.to_numpy(bool) if name == "LowBill" else prior
        key = (v.tobytes(), cap, ceiling, lo, price)
        if key not in cache:
            solver = PricedSelection(f.cell, f.s, k, z, cap, ceiling, lo)
            cache[key] = solver.solve(v, price, seconds=seconds)
        pick, record = cache[key]
        pick = cancel_pairs(f, ref, pick, v)
        if v[pick].sum() - v[ref].sum() <= price * ((pick & current).sum() - lo):
            pick = ref.copy()
        details[name] = dict(record)
        result[name] = pick
    y = cancel_pairs(f, prior, result["Learn"])
    if val[y].sum() - val[prior].sum() <= tau * ((y & current).sum() - m):
        y = prior.copy()
    result["Restore"] = y
    q, b, path = grade_queues(f, prior, val, params)
    result["Queue"] = q
    result["Static"] = b
    return pd.DataFrame(result), details, path


def simple_or_full(entries, chosen, dual_bound):
    """Keep the simple matching if its guarantee meets a certified integer bound."""
    a, b = map(int, dual_bound)
    gain = min(sum(entries[i][t] for i in chosen) for t in (2, 3))
    assert b > 0 and gain * b <= a
    return gain == a // b, gain


def support_path(cell, grade, v, k, d, m, g, target, prices):
    """Fixed-turnover price bounds. Integer sums are returned for independent arithmetic."""
    import numpy as np

    cell, grade, v = map(np.asarray, (cell, grade, v))
    r = np.arange(m, g + 1)
    book = []
    for a, b in prices:
        a, b = int(a), int(b)
        assert a >= 0 and b >= 1
        if b * int(v.max()) + a * int(grade.max()) >= 2**62:
            raise OverflowError("Rescale values")
        w = v * b + grade * a

        def ordered(mask):
            ix = np.flatnonzero(mask)
            return ix[np.lexsort((ix, -grade[ix], -w[ix]))]

        mo = cell < 2
        must = ordered(cell == 0)[: max(0, int((cell == 0).sum()) - d)]
        mo[must] = False
        inc = np.r_[must, ordered(mo)]
        mn = cell == 2
        mn[ordered(cell == 3)[:d]] = True
        add = ordered(mn)
        assert g <= len(add) and k - g >= len(must)

        def amounts(q):
            def partial(indices):
                return np.r_[0, np.cumsum(q[indices], dtype=np.int64)]

            return partial(inc)[k - r] + partial(add)[r]

        score = amounts(grade)
        val = amounts(v)
        bound = [int(t) + a * (int(s) - target) // b for t, s in zip(val, score)]
        book.extend([val.tolist(), score.tolist(), bound])
    upper = list(map(min, zip(*book[2::3])))
    return list(zip(r.tolist(), *book, upper))


def small_increment_check():
    import numpy as np
    import pandas as pd
    import itertools

    rng = np.random.default_rng(77203)
    n = 0
    for i in range(401):
        k = int(rng.integers(2, 6))
        f = pd.DataFrame(
            dict(
                cell=np.r_[rng.integers(0, 2, k), rng.integers(2, 4, k + 1)],
                s=rng.integers(1, 12, 2 * k + 1),
                tie=np.arange(2 * k + 1),
            )
        )
        v = rng.integers(1, 18, 2 * k + 1)
        d = int(rng.integers(0, k + 1))
        if i == 0:
            k = 3
            d = 0
            v = np.array([4, 4, 4, 10, 4, 10])
            f = pd.DataFrame(dict(cell=[1] * 3 + [2] * 3, s=[1] * 3 + [6, 4, 3], tie=np.arange(6)))
        cell = f.cell.to_numpy()
        s = f.s.to_numpy()
        feasible = []
        for ids in itertools.combinations(range(len(f)), k):
            mask = np.zeros(len(f), bool)
            mask[list(ids)] = True
            if max(sum((~mask) & (cell == 0)), sum(mask & (cell == 3))) <= d:
                feasible.append((sum(mask & (cell >= 2)), s[mask].sum(), v[mask].sum(), mask))
        z = (s[:k].sum() + max(a[1] for a in feasible) + 1) // 2
        opt = [r for r in feasible if r[1] >= z]
        m = min(a[0] for a in opt)
        g = max(a[0] for a in opt)
        ref = max((a for a in opt if a[0] == m), key=lambda a: a[1])[3]
        cfg = dict(k=k, rmin=m, g=g, d=d, rate=2, target=z)
        q, base, track = grade_queues(f, ref, v, cfg)
        cert = support_path(cell, s, v, k, d, m, g, z, [(0, 1), (5, 7), (3, 1)])
        for (r, main, utility), caps in zip(track, cert):
            assert (main, utility) == max((a, b) for t, a, b, _ in opt if t == r)
            assert utility <= max(b for t, a, b, _ in opt if t == r) <= caps[-1]
            for pos, (x, y) in enumerate([(0, 1), (5, 7), (3, 1)]):
                assert (
                    caps[3 * pos + 3]
                    == (max(y * b + x * (a - z) for t, a, b, _ in feasible if t == r)) // y
                )
            n += 1
        if i == 0:
            assert [a[2] for a in track] == [18, 18, 24] and (q & (cell >= 2)).sum() == 3 and z == 8
    print(
        "Grade and support paths verified by enumeration at", n, "turnover levels in 401 instances."
    )


def screen_increment(training, evaluation, seconds=35, repair=False):
    """Apply the increment study without evaluation outcomes.

    Exactly two historical dates and one decision date are required.
    The optional repair is reserved for one isolated normalization overflow.
    Return firm membership, the grade-first value path, historical coefficients,
    numerical records and a certificate for the matching choice.
    """
    import pandas as pd
    import numpy as np

    if (
        training.stamp.nunique() != 2
        or evaluation.stamp.nunique() != 1
        or "event" in evaluation
        or not training.sid.is_unique
        or not evaluation.sid.is_unique
    ):
        raise ValueError("Check dates, duplicate firms and evaluation labels.")
    raw = fit_grades(training, evaluation)
    if repair:
        raw = one_overflow(raw)
    ref = graded_screen(raw)
    f = raw.sort_values(["u", "tie"], ascending=[False, True]).reset_index(drop=True)
    k = (len(f) + 9) // 10
    f["old"] = (f.index < k).astype(int)
    f["band"] = f.u.eq(f.u.iat[k - 1]).astype(int)
    f["cell"] = np.where(f.old, f.band, 3 - f.band)

    def levels(keys):
        return list(f.groupby(keys).size().reset_index().itertuples(index=False, name=None))

    front, wit = quota_frontier(levels(["u", "old"]), levels(["old", "band", "s"]))
    base, full, total, raw_sum, _, _ = wit
    target = (2 * base + full + 1) // 2
    base0 = ref.loc[f.sid, ["Minimum", "Greedy", "Tariff"]].reset_index(drop=True)
    d = min(front)
    m = front[d][0]
    g = int((base0.Greedy & ~f.old.astype(bool)).sum())
    cash = min(front, key=lambda x: (300 * x + 190 * front[x][0], x))
    moves = front[cash][0]
    factors = annual_corrections(training)
    weight = history_weights(training, factors)
    fee = annual_price(full, total, raw_sum, d, m)
    cfg = dict(
        k=k,
        d=d,
        g=g,
        rmin=m,
        target=target,
        cash=cash,
        rprice=moves,
        total=total,
        rate=fee,
        weight=weight["Tree"],
    )
    aux, u, v, code = corrected_scores(f, evaluation, factors, cfg["weight"], total)
    f = f.assign(aux=aux, risk1=u, risk2=v, profile=code)
    vals = score_components(f, factors, weight, total)
    chosen, stats, path = increment_lists(f, base0, cfg, vals, seconds)
    ans = pd.concat([base0, chosen], axis=1)
    for name, cap, ceiling, minimum, rate in [
        ("Net", d, g, m, fee),
        ("Stop", d, m, m, fee),
        ("Price", cash, moves, moves, 0),
    ]:
        oracle = PricedSelection(f.cell, f.s, k, target, cap, ceiling, minimum)
        ans[name], stats[name] = oracle.solve(aux, rate, seconds=seconds)
    pair, ledger, _ = reversal_lists(f, base0, factors, cfg)
    ans["Shared"] = pair.Shared
    arcs = [r for r in ledger if r[0] == "Shared"]
    graph = [(r[1], r[2], r[7], r[8]) for r in arcs]
    simple = [i for i, r in enumerate(arcs) if r[6]]
    ids, dual, rec = calendar_matching(graph, simple)
    skip, lb = simple_or_full(graph, simple, (rec[2], rec[1]))
    if not skip:
        verify_calendar_bound(graph, min(rec[3:5]))
    check = base0.Minimum.to_numpy().copy()
    for ix in ids:
        i, j, _, _ = graph[ix]
        check[i] = True
        check[j] = False
    if skip:
        assert np.array_equal(check, pair.Shared)
    ans["Check"] = check
    ans.index = f.sid
    return ans, dict(
        setting=weight,
        limits=cfg,
        prices=path,
        records=stats,
        saved=skip,
        simple=lb,
        certificate=rec,
        prices_on_graph=dual,
    )


def verify_increment(book):
    import numpy as np
    from collections import defaultdict
    from fractions import Fraction

    def collect(sheet, *fields):
        ret = defaultdict(list)
        for r in rows(book, sheet):
            ret[tuple(str(r[key]) for key in fields)].append(r)
        return ret

    def single(sheet, *fields):
        rec = collect(sheet, *fields)
        assert all(len(v) == 1 for v in rec.values())
        return {k: v[0] for k, v in rec.items()}

    pop = {str(r["Date"]): r for r in rows(book, "Intake")}
    sol = single("Increment", "Date", "Plan")
    status = single("Optimization", "Date", "Plan")
    assert len(pop) == 58 and len(sol) == 58 * 19 and len(status) == 58 * 7
    for x in rows(book, "Estimates"):
        a, b, c = select_calibration([[x["BB"], x["BC"]], [x["BC"], x["CC"]]], [x["BY"], x["CY"]])
        assert np.allclose(
            [a, b, c], [x["Blend"], x["Correction"], x["Plain"]], atol=1.0e-9, rtol=0
        )
        assert x["FitRisk"] <= min(x["GradeRisk"], x["BlendRisk"], x["AdjustRisk"]) + 1e-12
    grades = collect("ExtensionGrades", "Date")
    pool = collect("ExtensionPools", "Date")
    assert len(grades) == 20 and set(grades) == set(pool)
    for (day,) in grades:
        g = grades[day,]
        p = pool[day,]
        c = pop[day]
        front, wit = quota_frontier(
            [(x["u"], x["old"], x["Count"]) for x in g],
            [(x["old"], x["band"], x["s"], x["Count"]) for x in p],
        )
        b, q, t, r, _, _ = wit
        d = min(front)
        m = front[d][0]
        alt = min(front, key=lambda i: (300 * i + 190 * front[i][0], i))
        assert (
            d,
            m,
            alt,
            front[alt][0],
            (2 * b + q + 1) // 2,
            q,
            t,
            r,
            annual_price(q, t, r, d, m),
        ) == tuple(c[a] for a in "Cap Minimum BillCap BillMoves Target Full Total Raw Rate".split())
    for (day, name), v in sol.items():
        c = pop[day]
        alt = name in ("Price", "LowBill", "Tariff")
        assert v["Approvals"] == c["BillCap" if alt else "Cap"]
        if alt:
            assert v["Moves"] == c["BillMoves"]
        else:
            assert c["Minimum"] <= v["Moves"] <= c["Ceiling"]
        assert 300 * v["Approvals"] + 190 * v["Moves"] == v["Pence"]
        ref = sol[day, "Tariff" if alt else "Minimum"]
        net = sol[day, "Price" if alt else "Net"]
        assert v["Slack"] >= 0 and v["Hits"] <= min(c["Seats"], c["Cases"])
        assert (
            v["Hits"] == ref["Hits"] + v["In"] - v["Out"] == net["Hits"] + v["NetIn"] - v["NetOut"]
        )
        if (day, name) in status:
            s = status[day, name]
            scale = 1 if name in ("Hold", "LowBill") else c["Ceiling"] - c["Minimum"] + 1
            val = scale * (s["value"] - s["penalty"] * s["moves"]) - s["moves"]
            assert val == s["achieved"] <= s["bound_num"] // s["den"]
            assert s["status"] == 0 and s["moves"] == v["Moves"] and s["approved"] == v["Approvals"]
            if name in ("Hold", "Learn"):
                assert s["value"] == v["Utility"]
    for r in rows(book, "Benchmarks"):
        assert r["Status"] == 0 and r["Value"] <= r["Upper"]
    for r in rows(book, "Contrasts"):
        day = str(r["Date"])
        a = sol[day, r["Plan"]]
        b = sol[day, r["Against"]]
        assert a["Hits"] - b["Hits"] == r["Gained"] - r["Lost"]
        assert a["Moves"] - b["Moves"] == r["Extra"] and a["Utility"] - b["Utility"] == r["Gross"]
        assert r["Net"] == r["Gross"] - r["Extra"] * pop[day]["Rate"]
        assert a["Lead"] - b["Lead"] == r["Lead"] and a["Six"] - b["Six"] == r["BySix"]
    paths = collect("Paths", "Date")
    bundles = single("Bundles", "Date")
    bands = single("BandPrices", "Date")
    assert sum(map(len, paths.values())) == 1608
    for day, c in pop.items():
        rows0 = paths[day,]
        b = bundles[day,]
        band = bands[day,]
        m, g, tau, z = [c[k] for k in ("Minimum", "Ceiling", "Rate", "Target")]
        h = status[day, "Hold"]
        q = status[day, "Learn"]
        pr = [(0, 1), (h["num"], h["den"]), (q["num"], q["den"] * (g - m + 1))]
        assert len(rows0) == g - m + 1
        grade = []
        value = []
        for i, r in enumerate(rows0):
            assert r["Moves"] == m + i and r["Primary"] >= z
            grade.append(r["Primary"])
            value.append(r["Utility"])
            for f, (a, d) in enumerate(pr):
                assert a >= 0 and d > 0
                assert r["H" + str(f)] == r["V" + str(f)] + a * (r["S" + str(f)] - z) // d
            assert r["Upper"] == min(r["H0"], r["H1"], r["H2"])
            assert (
                r["Upper"]
                >= r["Lower"]
                == max(
                    value[-1], h["value"] if not i else 0, q["value"] if q["moves"] == m + i else 0
                )
            )
        dm = np.diff(grade)
        dv = np.diff(value)
        assert np.all(np.diff(dm) <= 0) and np.all((np.diff(dm) != 0) | (np.diff(dv) <= 0))
        slopes = [Fraction(v - value[0], j) for j, v in enumerate(value) if j]
        best = max(slopes, default=Fraction(0))
        assert best == Fraction(b["Num"], b["Den"]) and (best > tau) == (b["QueueExtra"] > 0)
        assert b["Bundle"] == (slopes.index(best) + 1 if slopes else 0)
        assert b["QueueExtra"] == int(np.argmax(np.array(value) - tau * np.arange(len(value))))
        assert b["Paid"] == band["Extra"] == q["moves"] - m
        if m == g:
            assert band["Decision"] == "Fixed"
        else:
            low = max(Fraction(r["Lower"] - rows0[0]["Upper"], j) for j, r in enumerate(rows0) if j)
            high = max(
                Fraction(r["Upper"] - rows0[0]["Lower"], j) for j, r in enumerate(rows0) if j
            )
            assert (
                low
                == Fraction(band["LowNum"], band["LowDen"])
                <= Fraction(band["HighNum"], band["HighDen"])
                == high
            )
            assert band["Decision"] == ("Buy" if low > tau else "Stop" if high <= tau else "Open")
            if band["Decision"] != "Open":
                assert (q["moves"] > m) == (low > tau)
    graphs = collect("ExtensionEdges", "Date")
    for r in rows(book, "Edges"):
        if r["Plan"] == "Shared":
            graphs[str(r["Date"]),].append(r)
    for r in rows(book, "Stopping"):
        day = str(r["Date"])
        a = r["Num"]
        d = r["Den"]
        cap = r["Upper"]
        edge = graphs[day,]
        prices = defaultdict(dict)
        for e in edge:
            for name, side, vert in [("Left", "l", "Enter"), ("Right", "r", "Drop")]:
                for k in ("", "Dual"):
                    price = e[name + k]
                    assert prices[k].setdefault((side, e[vert]), price) == price >= 0
            assert e["Left"] + e["Right"] >= e["Value"] == min(e["First"], e["Second"])
            assert e["LeftDual"] + e["RightDual"] >= a * e["First"] + (d - a) * e["Second"]
        assert sum(prices["Dual"].values()) == cap
        raw = [(e["Enter"], e["Drop"], e["First"], e["Second"]) for e in edge]
        for field, key in [("Take", "Simple"), ("Selected", "Optimal")]:
            idx = [j for j, e in enumerate(edge) if e[field]]
            for h in (0, 1):
                assert len({raw[j][h] for j in idx}) == len(idx)
            stop, gain = simple_or_full(raw, idx, (cap, d))
            assert gain == r[key]
            if key == "Simple":
                assert sum(edge[i]["Value"] for i in idx) == sum(prices[""].values())
                assert bool(r["EarlyStop"]) == stop
            elif (day,) in grades:
                verify_calendar_bound(raw, gain)
        assert (
            sol[day, "Check"]["Hits"]
            == r["Hits"]
            == sol[day, "Calendar"]["Hits"]
            == sol[day, "Shared"]["Hits"]
        )
    inv = collect("AgainstBoth", "Date")
    for day in pop:
        arcs = inv[day,]
        take = sol[day, "Learn"]
        assert len(arcs) == take["Pairs"] and len({r["Added"] for r in arcs}) == take["Direct"]
        assert all(r["Margin"] > 0 and r["GradeLoss"] >= 0 and r["BlendLoss"] >= 0 for r in arcs)
    for line in rows(book, "Transfers"):
        assert line["USDCents"] * 60 == line["Minutes"] * line["USDCentsHour"]
    for group in collect("Balance", "Design", "Control", "Group").values():
        assert len(set(r["Pairs"] for r in group)) == 1
        h = {
            r["Choice"]: r["RecSwitch"] + r["PriorSwitch"] - r["RecStay"] - r["PriorStay"]
            for r in group
        }
        assert h["Min"] <= h["Blind"] <= h["Max"]
    print("58 price decisions, 1,608 turnover levels, 1,102 lists and 20 new frontiers checked.")


def exact_awards(case, atoms):
    """Integer verification on a reduced instance. Keep Pareto fronts at fixed size and event count."""
    from collections import defaultdict
    from bisect import bisect_left

    a, b, loss, k, r, need, limit, z, goal, fixed = [
        int(case[t]) for t in "Num Den Gap Seats Room Need Limit Target Goal FixedHits".split()
    ]
    p = [case["P" + str(i)] for i in range(4)]
    assert loss >= 0 and p[0] <= p[1] <= p[2] <= p[3] and a >= 0 and b > 0

    def weight(e):
        return a * e["Grade"] + b * e["Value"] - p[e["Cell"]]

    base = k * p[1] - need * (p[1] - p[0]) + r * (p[2] - p[1]) + limit * (p[3] - p[2])
    assert base + sum(e["Count"] * max(0, weight(e)) for e in atoms) - a * z - b * goal == loss

    def line(frontier):
        best = None
        out = {}
        for s in sorted(frontier, reverse=True):
            t = frontier[s]
            if best is None or t > best:
                best = t
                out[s] = t
        return out

    def side(first, second):
        levels = {(0, 0): {0: 0}}
        baseline = 0
        for cell in [first, second]:
            items = sorted((e for e in atoms if e["Cell"] == cell), key=lambda e: -abs(weight(e)))
            for e in items:
                h, s, v, m = (int(e[key]) for key in ["Event", "Grade", "Value", "Count"])
                baseline += m * max(0, weight(e))
                nxt = defaultdict(dict)
                for (n, y), front in levels.items():
                    top = min(k if second == 1 else r, limit if cell == 3 else k)
                    for j in range(min(m, top - n) + 1):
                        result = nxt[n + j, y + j * h]
                        offset = baseline + (n + j) * p[cell] - loss
                        for x, u in front.items():
                            new = x + j * s
                            val = u + j * v
                            if b * val + a * new < offset:
                                continue
                            if new not in result or val > result[new]:
                                result[new] = val
                levels = {key: line(fr) for key, fr in nxt.items() if fr}
            if cell == first:
                # Charge slack in the inner quota before forgetting its count.
                if first == 0:
                    levels = {q: fr for q, fr in levels.items() if q[0] >= need}
                    baseline -= need * (p[1] - p[0])
                else:
                    baseline += limit * (p[3] - p[2])
        return levels

    inc = side(0, 1)
    out = side(3, 2)
    totals = {}
    for (j, c), right in out.items():
        ss = sorted(right)
        for (n, h), left in inc.items():
            if n + j != k:
                continue
            for s, w in left.items():
                i = bisect_left(ss, z - s)
                if i >= len(ss):
                    continue
                value = w + right[ss[i]]
                if value >= goal:
                    totals[fixed + h + c] = max(totals.get(fixed + h + c, goal), value)
    assert totals
    best = max(totals.values())
    attain = [h for h in totals if totals[h] == best]
    return best, min(attain), max(attain), sum(map(len, inc.values())), sum(map(len, out.values()))


def verify_awards(book):
    from collections import defaultdict

    groups = defaultdict(list)
    for x in rows(book, "Atoms"):
        groups[x["Date"], x["Plan"]].append(x)
    stated = {(x["Date"], x["Plan"]): x for x in rows(book, "OptimalSets")}
    caps = {x["Date"]: x for x in rows(book, "Intake")}
    hits = {(x["Date"], x["Plan"]): x["Hits"] for x in rows(book, "Increment")}
    values = {(x["Date"], x["Plan"]): x["achieved"] for x in rows(book, "Optimization")}
    for q in rows(book, "Benchmarks"):
        values[q["Date"], q["Policy"]] = q["Value"]
    tested = 0
    for c in rows(book, "Residual"):
        day, key = c["Date"], c["Plan"]
        data = groups[day, key]
        stat = stated[day, key]
        assert (
            sum(x["Count"] for x in data)
            == stat["Candidates"]
            == caps[day]["Records"] - c["Forced"] - c["Omitted"]
        )
        assert c["Forced"] + c["Seats"] == caps[day]["Seats"]
        assert (
            c["Objective"] == values[day, key] and c["Placed"] == hits[day, key] == stat["Actual"]
        )
        assert (
            c["FixedHits"] + sum((x["Event"] - x["Missed"]) * x["Count"] for x in data)
            == c["Placed"]
        )
        assert all(0 <= e["Missed"] <= e["Event"] <= 1 for e in data)
        best, low, high, n, m = exact_awards(c, data)
        assert (best - c["Goal"], low, high, n, m) == tuple(
            stat[k] for k in ("Gap", "Low", "High", "Left", "Right")
        )
        other = exact_awards(dict(c, FixedHits=0), [dict(x, Event=x["Missed"]) for x in data])
        assert other[0] == best == c["Goal"] and other[2] == stat["New"] == 0
        assert low == high == c["Placed"]
        tested += 1
    assert tested == 64
    print("64 exact residual objectives, event ranges and missed-event tests verified.")


def tiny_awards():
    """Generate feasible reduced problems with arbitrary valid prices and ties."""
    from itertools import combinations
    from random import Random

    rng = Random(39907)
    different = 0
    for it in range(600):
        n = rng.randint(4, 10)
        k = rng.randint(1, n - 1)
        x = [
            dict(
                Cell=rng.randrange(4),
                Grade=rng.randint(0, 5),
                Value=rng.randint(-3, 3),
                Event=rng.randrange(2),
                Count=1,
            )
            for _ in range(n)
        ]
        if it % 3 == 0:
            x[1] = dict(x[0])
        need = sum(e["Cell"] == 0 for e in x[:k]) - rng.randrange(2)
        limit = sum(e["Cell"] == 3 for e in x[:k]) + rng.randrange(2)
        room = sum(e["Cell"] >= 2 for e in x[:k]) + rng.randrange(2)
        z = sum(e["Grade"] for e in x[:k]) - rng.randrange(5)
        goal = sum(e["Value"] for e in x[:k])
        a, b = rng.randrange(4), rng.randint(1, 4)
        p = sorted(rng.randint(-7, 8) for _ in range(4))
        du = k * p[1] - need * (p[1] - p[0]) + room * (p[2] - p[1]) + limit * (p[3] - p[2])
        gap = (
            du
            + sum(max(0, a * e["Grade"] + b * e["Value"] - p[e["Cell"]]) for e in x)
            - a * z
            - b * goal
        )
        c = dict(
            Num=a,
            Den=b,
            Gap=gap,
            Seats=k,
            Room=room,
            Need=need,
            Limit=limit,
            Target=z,
            Goal=goal,
            FixedHits=0,
            P0=p[0],
            P1=p[1],
            P2=p[2],
            P3=p[3],
        )
        actual = []
        for t in combinations(x, k):
            if (
                sum(e["Cell"] == 0 for e in t) >= need
                and sum(e["Cell"] == 3 for e in t) <= limit
                and sum(e["Cell"] >= 2 for e in t) <= room
                and sum(e["Grade"] for e in t) >= z
            ):
                actual.append((sum(e["Value"] for e in t), sum(e["Event"] for e in t)))
        best = max(actual)[0]
        hits = [y for v, y in actual if v == best]
        different += int(min(hits) != max(hits))
        if it % 3 == 0:
            x = [dict(x[0], Count=2)] + x[2:]
        assert exact_awards(c, x)[:3] == (best, min(hits), max(hits))
    print(
        "600 enumerated integer checks, including",
        different,
        "with different event counts at the optimum.",
    )


def timing_factors(training, evaluation):
    """Cross-predict the fraction with more than thirty days among historical openings."""
    import numpy as np
    import pandas as pd
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    from threadpoolctl import threadpool_limits

    if (
        training.stamp.nunique() != 2
        or not training.sid.is_unique
        or not evaluation.sid.is_unique
        or set(training.sid).intersection(evaluation.sid)
        or (training.stamp + pd.DateOffset(months=8)).max() >= evaluation.stamp.min()
        or any(s in evaluation for s in ["event", "lead", "lead30", "by6", "any30", "late"])
    ):
        raise ValueError("Supply two mature disjoint years and unlabeled firms.")
    if not (training.event >= training.lead30).all():
        raise ValueError("Warning outcomes must be subsets of events.")

    def fields(t):
        v = (
            t[["creations", "sales", "registrations", "exits", "mods", "recent"]]
            .astype(float)
            .copy()
        )
        v["days"] = (t.stamp - t.birth).dt.days
        v["uncapital"] = t.capital.isna().astype(int)
        v["logcapital"] = np.log1p(t.capital.fillna(0))
        for prefix, width in [("sector", 17), ("amend", 8)]:
            for i in range(width):
                v[prefix + str(i)] = t[prefix + str(i)].fillna(0)
        assert v.shape[1] == 34
        return v.to_numpy(float)

    cases = [t[t.event.eq(1)].copy() for _, t in training.groupby("stamp", sort=True)]
    if not all(map(len, cases)):
        raise ValueError("No historical openings")
    out = fields(evaluation)
    raw = []
    prior = []
    inputs = []
    with threadpool_limits(1):
        for i, f in enumerate(cases):
            y = f.lead30.to_numpy(int)
            other = cases[1 - i]
            level = float(y.mean())
            prior.append(level)
            if np.unique(y).size < 2:
                curve = np.full(len(other), level)
                fitted = np.full(len(out), level)
            else:
                mdl = make_pipeline(
                    StandardScaler(), LogisticRegression(C=1.0, max_iter=1000, tol=1e-9)
                )
                mdl.fit(fields(f), y)
                curve = mdl.predict_proba(fields(other))[:, 1]
                fitted = mdl.predict_proba(out)[:, 1]
            raw.append(fitted)
            target = other.lead30.to_numpy(float)
            err = target - level
            delta = curve - level
            inputs.append(
                dict(
                    Year=int(f.stamp.iloc[0].year),
                    Cases=len(f),
                    Long=int(y.sum()),
                    Dot=float(err @ delta),
                    Norm=float(delta @ delta),
                    Loss=float(err @ err),
                )
            )
    dot = sum(r["Dot"] for r in inputs)
    norm = sum(r["Norm"] for r in inputs)
    shrink = min(1.0, max(0.0, dot / norm)) if norm > 0 else 0.0
    p0, p1 = [p + shrink * (v - p) for p, v in zip(prior, raw)]
    pooled = sum(r["Long"] for r in inputs) / sum(r["Cases"] for r in inputs)
    return pd.DataFrame(
        dict(First=p0, Second=p1, UnscaledA=raw[0], UnscaledB=raw[1]), index=evaluation.sid
    ), dict(Weight=shrink, Combined=pooled, Terms=inputs)


def warning_values(v, prob, setting):
    import numpy as np
    import pandas as pd

    def mul(c):
        return np.rint(v * c).astype(np.int64)

    a, b, u, w = [mul(prob[q].to_numpy()) for q in ["First", "Second", "UnscaledA", "UnscaledB"]]
    return pd.DataFrame(
        dict(
            Value=v,
            YearOne=a,
            YearTwo=b,
            Low=np.minimum(a, b),
            High=np.maximum(a, b),
            Average=mul(0.5 * (prob.First + prob.Second).to_numpy()),
            Constant=mul(setting["Combined"]),
            RawLow=np.minimum(u, w),
            RawHigh=np.maximum(u, w),
        )
    )


def warning_plans(f, minimum, parts, cfg, seconds=35):
    """One reassignment from the original schedule. Anchor is a planning comparator."""
    import numpy as np
    import pandas as pd

    d, k, m, g, z, tau = [int(cfg[x]) for x in ["d", "k", "rmin", "g", "target", "rate"]]
    origin = np.asarray(minimum, dtype=bool)
    outsiders = f.cell.ge(2).to_numpy()
    lo, hi = parts.Low.to_numpy(), parts.High.to_numpy()
    chosen = {}
    audit = {}
    cache = {}
    for name in ["Anchor", "Notice", "Direct", "Average", "Constant", "Raw", "Free", "Double"]:
        ref = chosen["Anchor"] if name in ("Notice", "Free", "Double") else origin
        low, high = (
            (parts.RawLow.to_numpy(), parts.RawHigh.to_numpy()) if name == "Raw" else (lo, hi)
        )
        v = parts[name].to_numpy() if name in ["Average", "Constant"] else np.where(ref, high, low)
        cap = m if name == "Anchor" else g
        price = {"Free": 0, "Double": 2 * tau}.get(name, tau)
        ident = (v.tobytes(), cap, price)
        if ident not in cache:
            planner = PricedSelection(f.cell, f.s, k, z, d, cap, m)
            cache[ident] = planner.solve(v, price, seconds)
        take, rec = cache[ident]
        improvement = int(v[take].sum() - v[ref].sum() - price * ((take & outsiders).sum() - m))
        if improvement <= 0:
            take = ref.copy()
        chosen[name] = take.copy()
        audit[name] = dict(rec)
        audit[name].update(net=max(0, improvement), fallback=int(improvement <= 0))
    return pd.DataFrame(chosen), audit


def warning_gap(proposal, reference, low, high):
    """Worst unpriced difference, all values in integer millionths."""
    return int(low[proposal & ~reference].sum()) - int(high[reference & ~proposal].sum())


def screen_warnings(training, evaluation, seconds=35):
    """Apply the timing rule and twelve comparators at one date with no evaluation labels.

    Use the same columns as fit_grades. Historical outcomes also need lead30.
    The returned records distinguish time limits from verified optimality.
    """
    import pandas as pd
    import numpy as np

    if (
        evaluation.stamp.nunique() != 1
        or training.stamp.dt.month.nunique() != 1
        or training.stamp.dt.month.iat[0] != evaluation.stamp.dt.month.iat[0]
    ):
        raise ValueError("One date and two same-season historical dates are required.")
    prob, fit = timing_factors(training, evaluation)
    factors = annual_corrections(training)
    log = history_weights(training, factors)
    x = evaluation.reset_index(drop=True)
    f = fit_grades(training, x)
    mo = int(x.stamp.iat[0].month)
    key = x.stamp.iat[0].isoformat()
    name = "Screen"
    raw = one_overflow(f)
    flag = int(not raw.s.equals(f.s))
    bas = graded_screen(raw)
    x0 = raw.sort_values(["u", "tie"], ascending=[False, True]).reset_index(drop=True)
    k = (len(x0) + 9) // 10
    x0["old"] = (x0.index < k).astype(int)
    x0["band"] = x0.u.eq(x0.u.iat[k - 1]).astype(int)
    x0["cell"] = np.where(x0.old, x0.band, 3 - x0.band)
    bas = bas.loc[x0.sid, ["Minimum", "Greedy"]].reset_index(drop=True)

    def counts(cols):
        return list(x0.groupby(cols).size().reset_index().itertuples(index=False, name=None))

    front, wit = quota_frontier(counts(["u", "old"]), counts(["old", "band", "s"]))
    start, full, total, s0, _, _ = wit
    m = front[min(front)][0]
    g = int((bas.Greedy & x0.cell.ge(2)).sum())
    d = min(front)
    z = (2 * start + full + 1) // 2
    tau = annual_price(full, total, s0, d, m) if (d + m) > 0 else 0
    year = int(x0.stamp.iat[0].year)
    info = dict(
        batch=name,
        key=key,
        year=year,
        month=mo,
        k=k,
        n=len(f),
        target=z,
        d=d,
        rmin=m,
        g=g,
        total=total,
        raw=s0,
        rate=tau,
        full=full,
        adjust=flag,
    )
    x0["profile"] = profile_codes(x.set_index("sid").loc[x0.sid])
    components = score_components(x0, factors, log, total)
    v = components["Learn"]
    extra = {}
    for tag, top, pred in [("Net", g, components["Native"]), ("Hold", m, v), ("Learn", g, v)]:
        out, rec = PricedSelection(x0.cell, x0.s, k, z, d, top, m).solve(pred, tau, seconds)
        if tag in ("Learn", "Hold"):
            ref = bas.Minimum.to_numpy(bool)
            out = cancel_pairs(x0, ref, out, pred)
            if pred[out].sum() - pred[ref].sum() <= tau * (
                (out & x0.cell.ge(2).to_numpy()).sum() - m
            ):
                out = ref.copy()
        bas[tag] = out
        extra[tag] = rec
    x0["aux"] = components["Native"]
    parts = warning_values(v, prob.loc[x0.sid], fit)
    chosen, audit = warning_plans(x0, bas.Minimum, parts, info, seconds)
    answer = pd.concat([bas, chosen], axis=1).astype(bool)
    answer.index = x0.sid
    return answer, dict(timing=fit, calibration=log, settings=info, records={**extra, **audit})


def exact_windows(case, atoms):
    """All optimal warning counts with integer arithmetic on exchangeable grade classes."""
    from collections import defaultdict
    from bisect import bisect_left

    a, b, L, k, r, m, need, limit, z, goal, fixed = map(
        int,
        (case[s] for s in "Num Den Gap Seats Room Lower Need Limit Target Goal FixedHits".split()),
    )
    p = [int(case["P" + str(i)]) for i in range(4)]
    assert p == sorted(p) and a >= 0 and b > 0 and L >= 0 and 0 <= r and 0 <= limit
    base = k * p[1] - need * (p[1] - p[0]) + r * (p[2] - p[1]) + limit * (p[3] - p[2])
    block = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for e in atoms:
        c, s, v, h, u = [int(e[t]) for t in "Cell Grade Value Event Count".split()]
        assert h in (0, 1) and u >= 1 and 0 <= c < 4
        weight = a * s + b * v - p[c]
        assert abs(weight) <= L
        base += u * max(0, weight)
        block[c, s][v][h] += u
    assert base - a * z - b * goal == L
    menus = defaultdict(list)
    for (c, s), items in block.items():
        loss = sum(max(0, a * s + b * v - p[c]) * (u + h) for v, (u, h) in items.items())
        q = val = y = 0
        choices = []
        if loss <= L:
            choices.append((0, loss, 0, 0, 0))
        for v, (u, h) in sorted(items.items(), reverse=True):
            wt = a * s + b * v - p[c]
            for j in range(1, u + h + 1):
                cost = loss - wt * j
                if cost <= L:
                    choices.append((q + j, cost, val + j * v, y + max(0, j - u), y + min(h, j)))
            loss -= wt * (u + h)
            q += u + h
            val += v * (u + h)
            y += h
        menus[c].append((len(choices), s, choices))

    def merge(f, g):
        if not f or g[0] > f[0]:
            return g
        if f[0] > g[0]:
            return f
        return (g[0], min(f[1], g[1]), max(f[2], g[2]), min(f[3], g[3]))

    def side(c0, c1, maxn):
        layer = {0: {0: (0, 0, 0, 0)}}
        for c in [c0, c1]:
            maxcount = min(maxn, limit) if c == 3 else maxn
            for _, s, choices in sorted(menus[c]):
                out = defaultdict(dict)
                for n, front in layer.items():
                    for j, amt, t, d, e in choices:
                        if n + j > maxcount:
                            break
                        dest = out[n + j]
                        for x, (v, h, i, l) in front.items():
                            if amt + l > L:
                                continue
                            idx = x + s * j
                            dest[idx] = merge(dest.get(idx), (v + t, h + d, i + e, l + amt))
                layer = {}
                for n, line in out.items():
                    best = None
                    keep = {}
                    for x in sorted(line, reverse=True):
                        rec = line[x]
                        if best is None or rec[0] >= best:
                            best = rec[0]
                            keep[x] = rec
                    if keep:
                        layer[n] = keep
            if c == c0:
                nxt = {}
                for n, fr in layer.items():
                    if c == 0 and n < need:
                        continue
                    slack = (n - need) * (p[1] - p[0]) if c == 0 else (limit - n) * (p[3] - p[2])
                    assert slack >= 0
                    keep = {
                        x: (v, h, i, l + slack) for x, (v, h, i, l) in fr.items() if l + slack <= L
                    }
                    if keep:
                        nxt[n] = keep
                layer = nxt
        return layer

    inside = side(0, 1, k - max(0, m))
    outside = side(3, 2, min(r, k))
    best = None
    for n, line in outside.items():
        if k - n not in inside:
            continue
        keys = sorted(line)
        tops = [None] * len(keys)
        top = None
        for j in reversed(range(len(keys))):
            top = merge(top, line[keys[j]])
            tops[j] = top
        for s, (v, h, i, l) in inside[k - n].items():
            t = bisect_left(keys, z - s)
            if t >= len(keys):
                continue
            w, d, e, _ = tops[t]
            best = merge(best, (v + w, h + d + fixed, i + e + fixed, 0))
    assert best and best[0] >= goal
    return (*best[:3], sum(map(len, inside.values())), sum(map(len, outside.values())))


def verify_windows(book):
    """Reconstruct dated quotas and verify reduced problems, paired events and certificate claims."""
    from collections import defaultdict, Counter
    import math

    def data(sheet, *keys):
        z = defaultdict(list)
        for x in rows(book, sheet):
            z[tuple(x[i] for i in keys)].append(x)
        return z

    def single(s, *k):
        z = data(s, *k)
        assert all(len(t) == 1 for t in z.values())
        return {j: v[0] for j, v in z.items()}

    for r in data("Timing", "Fit").values():
        den = sum(x["Norm"] for x in r)
        t = min(1.0, max(0.0, sum(x["Dot"] for x in r) / den)) if den else 0
        assert len(r) == 2 and all(abs(x["Weight"] - t) < 1e-10 for x in r)
    for x in rows(book, "Incidence"):
        a, b, c = select_calibration([[x["BB"], x["BC"]], [x["BC"], x["CC"]]], [x["BY"], x["CY"]])
        assert (
            max(abs(y - x[k]) for y, k in zip((a, b, c), ("Blend", "Correction", "Plain"))) < 1.0e-8
        )
    pool = {x["Date"]: x for x in rows(book, "Opportunities")}
    old = data("OldGrades", "Date")
    new = data("NewGrades", "Date")
    assert len(old) == 42 and set(old) == set(new)
    for key, frame in old.items():
        x = pool[key[0]]
        fr, wt = quota_frontier(
            [(a["u"], a["old"], a["Count"]) for a in frame],
            [(a["old"], a["band"], a["s"], a["Count"]) for a in new[key]],
        )
        b, q, t, r, _, _ = wt
        d = min(fr)
        m = fr[d][0]
        assert (d, m, (2 * b + q + 1) // 2, q, t, r, annual_price(q, t, r, d, m)) == tuple(
            x[k] for k in "d m Target Full Total Raw Rate".split()
        )
    w = single("Warnings", "Date", "Plan")
    assert len(w) == 1300 and len(pool) == 100
    for (key, plan), x in w.items():
        c = pool[key]
        assert x["Pence"] == 300 * c["d"] + 190 * x["Moves"] and x["Approval"] == c["d"]
        assert c["m"] <= x["Moves"] <= c["g"] and x["Slack"] >= 0
        assert x["Hits"] >= x["At15"] >= x["At30"] >= x["At60"] >= x["At90"] >= 0
        assert x["Gain"] - x["Loss"] == x["At30"] - w[key, "Minimum"]["At30"]
    days = data("Leads", "Date", "Plan", "Reference")
    for x in rows(book, "Pairs"):
        k, t, r = [x[s] for s in ("Date", "Plan", "Reference")]
        c, d = w[k, t], w[k, r]
        assert x["More"] == c["Moves"] - d["Moves"]
        for name, h in zip(
            "Hits At15 At30 At60 At90 By6 Timely Any30".split(),
            [0, 15, 30, 60, 90, None, None, None],
        ):
            assert x["In" + name] - x["Out" + name] == c[name] - d[name]
            if h is None:
                continue
            for prefix, sign in [("In", 1), ("Out", -1)]:
                assert (
                    sum(i["Count"] for i in days[k, t, r] if i["Days"] > h and i["Sign"] == sign)
                    == x[prefix + name]
                )
    status = single("Objectives", "Date", "Plan")
    proof = single("Extremes", "Date", "Plan")
    offset = single("Excluded", "Date", "Plan")
    atoms = defaultdict(list)
    for row in rows(book, "Columns"):
        key = row["Date"], row["Plan"]
        for word in row["Terms"].split():
            v, h, n = map(int, word[1:].split("/"))
            assert word.startswith("v")
            atoms[key].append(dict(Cell=row["Cell"], Grade=row["Grade"], Value=v, Event=h, Count=n))
    cases = single("Remainders", "Date", "Plan")
    assert len(cases) == 1042 and set(cases) == set(status) == set(proof) == set(offset)
    for key, c in cases.items():
        k, tag = key
        s, y, o, a, l = pool[k], proof[key], offset[key], status[key], w[key]
        cap = s["m"] if tag in ("Anchor", "Hold") else s["g"]
        n = sum(e["Count"] for e in atoms[key])
        f0, f1, f2, f3 = [o["Force" + str(i)] for i in range(4)]
        assert (
            c["Forced"] == f0 + f1 + f2 + f3
            and n + c["Forced"] + c["Omitted"] == s["n"] == o["Size"]
        )
        assert c["Forced"] == 0 or o["MinIn"] > c["Gap"]
        assert c["Omitted"] == 0 or o["MaxOut"] < -c["Gap"]
        assert c["Target"] == s["Target"] - o["Grade"] and c["Goal"] == a["Delivered"] - o["Value"]
        assert (
            c["Lower"] == s["m"] - f2 - f3
            and c["Room"] == cap - f2 - f3
            and c["Limit"] == s["d"] - f3
        )
        assert (
            c["Need"] == max(0, o["OldHigh"] - s["d"]) - f0 and c["Seats"] == s["k"] - c["Forced"]
        )
        assert c["Objective"] == a["Delivered"] and a["Free"] == y["Candidates"] == n
        assert c["Gap"] == a["Gap"] and a["Bound"] == a["Delivered"] + c["Gap"] // c["Den"]
        assert c["Placed"] == l["At30"] == y["Actual"]
        best, lo, hi, left, right = exact_windows(c, atoms[key])
        assert best - c["Goal"] == y["Gap"] == 0 and lo <= l["At30"] <= hi
        assert (lo, hi, left, right) == tuple(y[q] for q in ["Low", "High", "Left", "Right"])
    verify_histograms(cases, atoms, proof)
    for row in rows(book, "Undo"):
        k = row["Date"]
        h, d, a, wd, wa = [row[s] for s in "H D A UndoD UndoA".split()]
        assert 0 <= wa <= d - a <= wd <= row["Width"] and d >= 0 and a >= 0
        assert w[k, "Notice"]["NetM"] == a + h + wa and w[k, "Direct"]["NetH"] == d - wd
        assert w[k, "Anchor"]["NetM"] == h and w[k, "Direct"]["NetM"] == d + h
        assert (a > 0) == (row["Extra"] > 0) and a == w[k, "Notice"]["NetH"]
    for x in rows(book, "Scenarios"):
        assert x["Box"] <= min(x["Year1"], x["Year2"])
        assert x["Box"] - pool[x["Date"]]["Rate"] * x["More"] == x["Net"]
    for bunch in data("Turnaround", "Group", "Layer", "Minutes").values():
        z = {x["Criterion"]: x for x in bunch}
        assert z["Min"]["Difference"] <= z["Blind"]["Difference"] <= z["Max"]["Difference"]
        assert len(set(x["Pairs"] for x in bunch)) == 1
    for x in rows(book, "FeeItems"):
        assert abs(x["Rate"] * x["Minutes"] / 60 - x["Amount"]) < 0.005
    print(
        "42 additional resource frontiers, 100 dated screens and 1,042 exact warning-count ranges verified."
    )


def tiny_warnings():
    """Unrestricted enumeration checks the reversal identity and the integer recursion."""
    from random import Random
    from itertools import combinations

    rng = Random(55030)
    undo = stops = expands = 0
    for trial in range(1000):
        n = rng.randint(5, 11)
        k = rng.randint(2, n - 1)
        l = [rng.randrange(9) for _ in range(n)]
        u = [q + rng.randrange(8) for q in l]
        price = rng.randrange(5)
        s = [rng.randrange(6) for _ in range(n)]
        z = rng.randint(sum(s[:k]), sum(sorted(s)[-k:]))
        lists = [set(x) for x in combinations(range(n), k) if sum(s[i] for i in x) >= z]

        def r(x):
            return sum(i >= k for i in x)

        m = min(map(r, lists))
        g = max(map(r, lists))
        M = max((x for x in lists if r(x) == m), key=lambda x: sum(s[i] for i in x))

        def gain(x, y):
            return sum(l[i] for i in x - y) - sum(u[i] for i in y - x)

        def profit(x, y):
            return gain(x, y) - (r(x) - m) * price

        H = max([M] + [x for x in lists if r(x) == m], key=lambda x: gain(x, M))

        def winner(y):
            return max([y] + lists, key=lambda x: (profit(x, y), -r(x)))

        A = winner(H)
        D = winner(M)

        def width(x):
            return sum(u[i] - l[i] for i in (M ^ H) & (H ^ x))

        d = profit(D, M) - gain(H, M)
        a = profit(A, H)
        assert width(A) <= d - a <= width(D) and (a > 0) == (r(A) > m)
        for x in lists:
            assert gain(x, M) == gain(H, M) + gain(x, H) + width(x)
        undo += int(d != a)
        stops += int(a == 0)
        expands += int(a > 0)
        items = [
            dict(
                Cell=1 if j < k else 2,
                Grade=s[j],
                Value=u[j] if j in H else l[j] - price * (j >= k),
                Event=rng.randrange(2),
                Count=1,
            )
            for j in range(n)
        ]
        for j in H:
            if j >= k:
                items[j]["Value"] -= price

        def val(x):
            return sum(items[j]["Value"] for j in x)

        opt = max(map(val, lists))
        hits = [sum(items[j]["Event"] for j in x) for x in lists if val(x) == opt]
        p = min(e["Value"] for e in items)
        gap = sum(e["Value"] for e in items) - (n - k) * p - val(A)
        case = dict(
            Num=0,
            Den=1,
            Gap=gap,
            Seats=k,
            Room=g,
            Lower=m,
            Need=0,
            Limit=k,
            Target=z,
            Goal=val(A),
            FixedHits=0,
            P0=p,
            P1=p,
            P2=p,
            P3=p,
        )
        # Pad the dual loss without changing the feasible family.
        case.update(P3=p + 100, Gap=gap + 100 * k)
        assert exact_windows(case, items)[:3] == (opt, min(hits), max(hits))
    print(
        "1,000 complete small problems,",
        undo,
        "strict reversal costs,",
        expands,
        "expansions and",
        stops,
        "stops.",
    )


def verify_reference(book):
    """Rebuild both lexicographic extreme event totals for the minimum-turnover comparator."""
    from collections import defaultdict
    from fractions import Fraction

    meta = {e["Date"]: e for e in rows(book, "Opportunities")}
    policies = {(e["Date"], e["Plan"]): e for e in rows(book, "Warnings")}
    seen = set()
    for x in rows(book, "Authority"):
        t = x["Date"], x["Plan"]
        z = meta[t[0]]
        r = policies[t]
        assert x["Moves"] == r["Moves"] and x["Approval"] == x["Cap"] == z["d"]
        assert abs(x["Moves"] - x["Reissued"]) <= x["Cap"]
        assert x["Limit"] == z["g"] and x["Minimum"] == z["m"]
        assert Fraction(str(x["Gap"])) >= 0 and Fraction(str(x["Loss"])) <= 0
        seen.add(t)
    assert seen == set(policies)
    arrays = defaultdict(list)
    for x in rows(book, "PrimaryGroups"):
        for word in x["Terms"].split():
            g, n, e, h = map(int, word[1:].split("/"))
            assert word[0] == "g" and 0 <= h <= e <= n
            arrays[x["Date"]].append((x["Cell"], g, n, e, h))
    assert len(arrays) == 100
    for x in rows(book, "PrimaryTies"):
        key = x["Date"]
        z = meta[key]
        p = policies[key, "Minimum"]
        js = arrays[key]
        m = z["m"]
        d = z["d"]
        assert sum(row[2] for row in js) == z["n"]
        which, field = (3, "Hits") if x["Endpoint"] == "event" else (4, "At30")
        assert sum(row[which] for row in js) == z[field]
        assert x["Recorded"] == p[field]
        for order, col in [(1, "Upper"), (-1, "Lower")]:
            count = sum(line[which] for line in js if line[0] < 2)
            score = sum(g * n for c, g, n, e, h in js if c < 2)
            for side in (0, 1):
                mult = 1 if side else -1
                pool = []
                for row in js:
                    c, g, n = row[:3]
                    if int(c >= 2) != side:
                        continue
                    for mark, size in [(1, row[which]), (0, n - row[which])]:
                        if size:
                            pool.append((mult * g, order * mult * mark, c in (0, 3), size))
                left = m
                far = d
                for u, y, b, r in sorted(pool, reverse=True):
                    take = min(left, r, far if b else r)
                    score += take * u
                    count += take * y * order
                    left -= take
                    if b:
                        far -= take
                    if not left:
                        break
                assert left == 0
            assert count == x[col] and score == p["Slack"] + z["Target"]
    print("1,300 resource records and 200 primary-score tie ranges verified.")


def lead_sensitivity(records):
    """Signed counts for every whole-day service requirement in a six-month window."""
    from collections import defaultdict

    hist = defaultdict(int)
    for z in records:
        k = z["Plan"], z["Reference"]
        if k[0] == "Notice" and k[1] in ("Learn", "Minimum", "Anchor", "Greedy"):
            hist[z["Sample"], z["Reference"], z["Days"]] += z["Sign"] * z["Count"]
    out = []
    for key, cohorts in [
        ("Archive", ["Archive"]),
        ("Late", ["Late"]),
        ("Legacy", ["Legacy"]),
        ("Seasoned", ["Seasoned"]),
        ("Amendments", ["Legacy", "Seasoned"]),
    ]:
        for ref in ("Learn", "Minimum", "Anchor", "Greedy"):
            heights = [sum(hist[k, ref, h] for k in cohorts) for h in range(185)]
            curve = [sum(heights[h + 1 :]) for h in range(185)]
            assert sum(curve) == sum(d * n for d, n in enumerate(heights))
            out.append(
                [
                    key,
                    ref,
                    min(curve),
                    max(curve),
                    sum(i > 0 for i in curve),
                    sum(i < 0 for i in curve),
                    min(curve[15:91]),
                    max(curve[15:91]),
                    sum(curve),
                    sum(curve[30:]),
                    curve[30],
                ]
            )
    return out


def verify_leads(book):
    from collections import defaultdict

    r = rows(book, "Leads")
    for z in r:
        assert 1 <= z["Days"] <= 184
    t = {(x[0], x[1]): x[2:] for x in lead_sensitivity(r)}
    assert t["Amendments", "Learn"] == [0, 5, 173, 0, 2, 5, 630, 564, 5]
    assert t["Amendments", "Minimum"] == [0, 4, 167, 0, 2, 4, 392, 321, 2]
    assert t["Amendments", "Greedy"] == [-52, 0, 0, 181, -46, -28, -4950, -3567, -43]
    assert t["Archive", "Learn"][-3:] == [61, 31, 1] and t["Late", "Learn"][-3:] == [-13, 0, 0]
    assert t["Legacy", "Learn"][0] == t["Seasoned", "Learn"][0] == -1
    assert t["Amendments", "Anchor"][0:2] == [0, 0]
    dates = {
        z["Date"]: int(z["Date"][-4:])
        for z in rows(book, "Opportunities")
        if z["Sample"] in ["Legacy", "Seasoned"]
    }
    assert len(dates) == 42
    v = defaultdict(lambda: [0] * 185)
    for z in r:
        if z["Date"] in dates and z["Plan"] == "Notice" and z["Reference"] == "Learn":
            for k in range(z["Days"]):
                v[dates[z["Date"]]][k] += z["Count"] * z["Sign"]
    full = [sum(v[i][k] for i in range(2016, 2027)) for k in range(185)]
    omit = [[full[k] - v[i][k] for k in range(185)] for i in range(2016, 2027)]
    assert min(min(x[15:91]) for x in omit) == 0 and max(max(x[15:91]) for x in omit) == 6
    assert min(min(x) for x in omit) == -1
    assert (min(map(sum, omit)), max(map(sum, omit))) == (312, 790)
    assert (min(sum(x[30:]) for x in omit), max(sum(x[30:]) for x in omit)) == (306, 694)
    print("Daily lead contrasts, signed warning days and 11 calendar-year deletions verified.")


def necessary_changes(case, columns, changes, scale, rate):
    """Are the particular entries and exits required at all optimal lists?"""
    groups = {}
    for col in columns:
        k = (col["Cell"], col["Grade"], col["Value"])
        groups[k] = groups.get(k, 0) + col["Count"]
    result = []
    saved = {}
    for ch in changes:
        c = ch["Cell"]
        w = scale * (ch["Endpoint"] - rate * (c >= 2)) - (c >= 2)
        k = c, ch["Grade"], w
        if k not in groups:
            residual = case["Num"] * k[1] + case["Den"] * k[2] - case["P" + str(c)]
            assert (residual if ch["Entering"] else -residual) > case["Gap"]
            result.append(1)
            continue
        if k not in saved:
            unit = [dict(x, Event=int((x["Cell"], x["Grade"], x["Value"]) == k)) for x in columns]
            val, lo, hi, _, _ = exact_windows(dict(case, FixedHits=0), unit)
            assert val == case["Goal"] and 0 <= lo <= hi <= groups[k]
            saved[k] = lo, hi
        lo, hi = saved[k]
        result.append(int(lo == groups[k] if ch["Entering"] else hi == 0))
    return result


def expansion_price(anchor, initial, net, optimizer):
    """Return the sharp price per replacement and a witness, using a callable exact oracle.

    anchor and initial are sets of indices. net(T) is integer F_B(T).
    optimizer(p,q) maximizes q*net(T) - p*len(T-anchor) over feasible lists.
    initial must maximize net. The price is an upper endpoint, excluded by strict gain.
    """
    from fractions import Fraction

    assert net(anchor) == 0
    current = initial
    if net(current) <= 0:
        return Fraction(0), anchor
    while True:
        price = Fraction(int(net(current)), len(current - anchor))
        trial = optimizer(price.numerator, price.denominator)
        gain = int(net(trial)) * price.denominator - price.numerator * len(trial - anchor)
        assert gain >= 0
        if gain == 0:
            return price, current
        assert 0 < len(trial - anchor) < len(current - anchor)
        current = trial


def small_prices():
    from itertools import combinations, product
    from fractions import Fraction
    from random import Random

    gen = Random(100532)
    for size in range(3, 8):
        for _ in range(25):
            k = gen.randint(1, size - 1)
            base = frozenset(range(k))
            sets = [frozenset(t) for t in combinations(range(size), k) if gen.randrange(3)]
            if base not in sets:
                sets.append(base)
            scores = [gen.randint(-5, 6) for i in range(size)]

            def net(t):
                return sum(scores[i] for i in t) - sum(scores[i] for i in base)

            def oracle(p, q):
                return max(sets, key=lambda t: q * net(t) - p * len(t - base))

            end, wit = expansion_price(base, oracle(0, 1), net, oracle)
            assert end == max(
                [Fraction(0)] + [Fraction(net(t), len(t - base)) for t in sets if t != base]
            )
            for delta in (0, 1, 2):
                worst = min(
                    max(
                        net(t) + sum(err[i] for i in t - base) - sum(err[i] for i in base - t)
                        for t in sets
                    )
                    for err in product((-delta, delta), repeat=size)
                )
                assert worst == max(net(t) - 2 * delta * len(t - base) for t in sets)
                assert (worst > 0) == (end > 2 * delta)


def verify_prices(book):
    from collections import defaultdict, Counter
    from fractions import Fraction
    import statistics

    small_prices()
    bp = {x["Date"]: x for x in rows(book, "Breakpoints")}
    info = {x["Date"]: x for x in rows(book, "Opportunities")}
    undo = {x["Date"]: x for x in rows(book, "Undo")}
    base = {x["Date"]: x for x in rows(book, "Warnings") if x["Plan"] == "Anchor"}
    assert set(bp) == {k for k in undo if undo[k]["A"] > 0} and len(bp) == 39
    cases = {(x["Date"], x["Plan"]): x for x in rows(book, "PriceCores")}
    unit = defaultdict(list)
    for x in rows(book, "PriceTerms"):
        unit[x["Date"], x["Plan"]].append(x)
    entries = defaultdict(list)
    for x in rows(book, "Membership"):
        entries[x["Date"], x["Plan"]].append(x)
    issued = []
    opt = []
    needed = Counter()
    outcomes = {(x["Date"], x["Plan"]): x for x in rows(book, "LeadChanges")}
    for key, c in bp.items():
        d = info[key]
        rate = d["Rate"]
        scale = d["g"] - d["m"] + 1
        assert undo[key]["A"] == c["Gain"] and undo[key]["Extra"] == c["Extra"]
        assert undo[key]["FlexShift"] == c["Positions"]
        local = Fraction(c["Gain"], c["Positions"])
        rho = Fraction(c["Num"], c["Den"])
        assert local <= rho == Fraction(c["WitnessGain"], c["WitnessPositions"])
        issued.append(local)
        opt.append(rho)
        seen = {}
        for kind, prefix in (("Issued", ""), ("Witness", "Witness")):
            items = entries[key, kind]
            assert len(items) == len(set(x["Item"] for x in items))
            assert sum(x["Entering"] for x in items) == len(items) // 2 == c[prefix + "Positions"]
            assert len(items) % 2 == 0
            for x in items:
                signature = x["Entering"], x["Cell"], x["Grade"], x["Endpoint"]
                assert seen.setdefault(x["Item"], signature) == signature

            def delta(fn):
                return sum((2 * x["Entering"] - 1) * fn(x) for x in items)

            moves = delta(lambda x: x["Cell"] >= 2)
            assert d["m"] + moves <= d["g"] and moves == c[prefix + "Extra"] > 0
            assert base[key]["Slack"] + delta(lambda x: x["Grade"]) >= 0
            assert delta(lambda x: x["Endpoint"]) - moves * rate == c[prefix + "Gain"]
            z = outcomes[key, kind]
            assert (
                z["Extra"] == moves
                and z["Swaps"] == len(items) // 2
                and z["Hits"] - z["Base"] == z["In0"] - z["Out0"]
            )
        for tag in ("In", "Out", "Bound"):
            case = cases[key, tag]
            val, lo, hi, _, _ = exact_windows(case, unit[key, tag])
            assert val == case["Goal"]
            if tag == "In":
                assert lo == c["LeastIn"] and hi == c["Positions"]
                changes = entries[key, "Issued"]
                ans = necessary_changes(case, unit[key, tag], changes, scale, rate)
                for x, n in zip(changes, ans, strict=True):
                    assert x["Required"] == n
                    needed[x["Entering"]] += n
            if tag == "Out":
                assert lo == 0 and c["Positions"] - hi == c["LeastOut"]
            if tag == "Bound":
                assert lo == hi == 0
    assert len(cases) == 117 and sum(a < b for a, b in zip(issued, opt)) == 30
    assert needed == {1: 700, 0: 701}
    assert statistics.median(opt) == 2091
    for plan, totals in [("Issued", [721, 167, 2, 0]), ("Witness", [176, 42, 0, 0])]:
        assert [
            sum(t[x] for t in outcomes.values() if t["Plan"] == plan)
            for x in ["Swaps", "Extra", "In30", "Out30"]
        ] == totals
    service = defaultdict(lambda: [0, 0])
    for row in rows(book, "Service"):
        item = service[row["Layer"], row["Measure"], row["Criterion"]]
        item[0] += row["Pairs"]
        item[1] += row["Total"]
    for layer, counts in [
        ("Lag", [1086, 482160179, 610838078, 718675986, 193, 263, 325]),
        ("Quarter", [716, 321270807, 415452344, 494226543, 129, 182, 228]),
    ]:
        assert all(x[0] == counts[0] for k, x in service.items() if k[0] == layer)
        assert [
            service[layer, m, s][1] for m in ["Active", "Over15"] for s in ["Min", "Blind", "Max"]
        ] == counts[1:]
    print(
        "39 exact price thresholds, 1,442 proposed membership changes and receiver work totals verified."
    )


def warning_convolution(left, right):
    """Integer multiplication of two warning-count polynomials."""
    out = {}
    for i, u in left.items():
        for j, v in right.items():
            out[i + j] = out.get(i + j, 0) + u * v
    return out


def optimal_histogram(case, atoms):
    """Count distinct optimal sets by warnings, conditional on the fixed reference.

    All members of a class are distinct firms. Each set contributes one, irrespective
    of how many official rankings could authorize it. At fixed quota counts and grade
    the reduced loss is determined by the utility. Equal-utility paths are disjoint.
    """
    from collections import defaultdict
    from math import comb
    from bisect import bisect_left

    fields = "Num Den Gap Seats Room Lower Need Limit Target Goal FixedHits".split()
    a, b, L, k, r, m, need, limit, z, goal, fixed = (int(case[t]) for t in fields)
    p = [int(case["P" + str(i)]) for i in range(4)]
    assert p == sorted(p) and a >= 0 and b > 0 and L >= 0 and r >= 0 and limit >= 0
    base = k * p[1] - need * (p[1] - p[0]) + r * (p[2] - p[1]) + limit * (p[3] - p[2])
    block = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for e in atoms:
        c, s, v, h, u = [int(e[t]) for t in "Cell Grade Value Event Count".split()]
        assert h in (0, 1) and u >= 1 and 0 <= c < 4
        weight = a * s + b * v - p[c]
        assert abs(weight) <= L
        base += u * max(0, weight)
        block[c, s][v][h] += u
    assert base - a * z - b * goal == L
    menus = defaultdict(list)
    for (c, s), items in block.items():
        loss = sum(max(0, a * s + b * v - p[c]) * (u + h) for v, (u, h) in items.items())
        q = val = y = 0
        choices = []
        if loss <= L:
            choices.append((0, loss, 0, {0: 1}))
        for v, (u, h) in sorted(items.items(), reverse=True):
            wt = a * s + b * v - p[c]
            for j in range(1, min(u + h, k - q) + 1):
                cost = loss - wt * j
                if cost <= L:
                    ways = {
                        y + d: comb(h, d) * comb(u, j - d)
                        for d in range(max(0, j - u), min(h, j) + 1)
                    }
                    choices.append((q + j, cost, val + j * v, ways))
            loss -= wt * (u + h)
            q += u + h
            val += v * (u + h)
            y += h
        menus[c].append((len(choices), s, choices))

    def pool(first, other, check=False):
        if not first or first[0] < other[0]:
            return other
        if first[0] > other[0]:
            return first
        if check:
            assert first[2] == other[2]
        mass = first[1].copy()
        for i, n in other[1].items():
            mass[i] = mass.get(i, 0) + n
        return first[0], mass, min(first[2], other[2])

    def side(c0, c1, maxn):
        layer = {0: {0: (0, {0: 1}, 0)}}
        for c in [c0, c1]:
            maxcount = min(maxn, limit) if c == 3 else maxn
            for _, s, choices in sorted(menus[c], key=lambda t: t[:2]):
                out = defaultdict(dict)
                for n, front in layer.items():
                    for j, amt, t, ways in choices:
                        if n + j > maxcount:
                            break
                        dest = out[n + j]
                        for x, (v, h, l) in front.items():
                            if amt + l > L:
                                continue
                            idx = x + s * j
                            if idx in dest and dest[idx][0] > v + t:
                                continue
                            more = v + t, warning_convolution(h, ways), l + amt
                            dest[idx] = pool(dest.get(idx), more, True)
                layer = {}
                for n, line in out.items():
                    best = None
                    keep = {}
                    for x in sorted(line, reverse=True):
                        rec = line[x]
                        if best is None or rec[0] >= best:
                            best = rec[0]
                            keep[x] = rec
                    if keep:
                        layer[n] = keep
            if c == c0:
                nxt = {}
                for n, fr in layer.items():
                    if c == 0 and n < need:
                        continue
                    slack = (n - need) * (p[1] - p[0]) if c == 0 else (limit - n) * (p[3] - p[2])
                    assert slack >= 0
                    keep = {x: (v, h, l + slack) for x, (v, h, l) in fr.items() if l + slack <= L}
                    if keep:
                        nxt[n] = keep
                layer = nxt
        return layer

    inside = side(0, 1, k - max(0, m))
    outside = side(3, 2, min(r, k))
    best = None
    for n, line in outside.items():
        if k - n not in inside:
            continue
        keys = sorted(line)
        tops = [None] * len(keys)
        top = None
        for j in reversed(range(len(keys))):
            top = pool(top, line[keys[j]])
            tops[j] = top
        for s, (v, h, l) in inside[k - n].items():
            t = bisect_left(keys, z - s)
            if t >= len(keys):
                continue
            w, d, _ = tops[t]
            best = pool(best, (v + w, warning_convolution(h, d), 0))
    assert best and best[0] >= goal
    return best[0], {i + fixed: n for i, n in best[1].items()}


def tie_law(cases, atoms, proof):
    """Independent uniform draws within date from the entire set of optimal lists."""
    from fractions import Fraction

    law = {}
    for name, groups in [
        ("Legacy", ["Legacy"]),
        ("Seasoned", ["Seasoned"]),
        ("Amendments", ["Legacy", "Seasoned"]),
    ]:
        for tag in ("Learn", "Hold", "Anchor", "Notice"):
            hist = {0: 1}
            if len(groups) > 1:
                hist = warning_convolution(*(law[x, tag] for x in groups))
            else:
                keys = [k for k, z in proof.items() if z["Sample"] == name and k[1] == tag]
                assert len(keys) == 21
                for key in keys:
                    obj, dist = optimal_histogram(cases[key], atoms[key])
                    assert obj == cases[key]["Goal"]
                    assert (min(dist), max(dist)) == (proof[key]["Low"], proof[key]["High"])
                    assert proof[key]["Actual"] in dist
                    hist = warning_convolution(hist, dist)
            law[name, tag] = hist
    result = {}
    for name in ["Legacy", "Seasoned", "Amendments"]:
        for left, right in [("Notice", "Learn"), ("Anchor", "Hold")]:
            a = law[name, left]
            b = law[name, right]
            delta = warning_convolution(a, {-h: k for h, k in b.items()})
            total = sum(delta.values())
            assert total == sum(a.values()) * sum(b.values())
            win, equal, loss = [
                Fraction(sum(n for h, n in delta.items() if (h > 0) - (h < 0) == t), total)
                for t in (1, 0, -1)
            ]
            assert win + equal + loss == 1
            mean = Fraction(sum(h * n for h, n in delta.items()), total)
            result[name, left, right] = mean, win, equal, loss
    return law, result


def tiny_histograms():
    """Independent set enumeration with four cells, arbitrary tied grades and prices."""
    from random import Random
    from itertools import combinations
    from collections import Counter

    gen = Random(9573)
    ties = 0
    for it in range(3000):
        n = gen.randint(5, 11)
        k = gen.randint(1, n - 1)
        cell = [gen.randrange(4) for _ in range(n)]
        grade = [gen.randrange(4) for _ in range(n)]
        value = [gen.randrange(-1, 2) for _ in range(n)]
        event = [gen.randrange(2) for _ in range(n)]

        def count(t, c):
            return sum(cell[i] == c for i in t)

        def total(t, f):
            return sum(f[i] for i in t)

        witness = gen.sample(range(n), k)
        need = gen.randint(0, count(witness, 0))
        limit = gen.randint(count(witness, 3), k)
        turn = count(witness, 2) + count(witness, 3)
        lower = gen.randint(0, turn)
        room = gen.randint(turn, k)
        floor = gen.randint(0, total(witness, grade))
        sets = [
            t
            for t in combinations(range(n), k)
            if total(t, grade) >= floor
            and count(t, 0) >= need
            and count(t, 3) <= limit
            and lower <= count(t, 2) + count(t, 3) <= room
        ]
        opt = max(total(t, value) for t in sets)
        fixed = gen.randrange(4)
        exact = Counter(fixed + total(t, event) for t in sets if total(t, value) == opt)
        ties += len(exact) > 1
        p = sorted(gen.randint(-3, 5) for _ in range(4))
        a = gen.randrange(4)
        b = gen.randint(1, 4)
        h = k * p[1] - need * (p[1] - p[0]) + room * (p[2] - p[1]) + limit * (p[3] - p[2])
        reduced = [a * grade[i] + b * value[i] - p[cell[i]] for i in range(n)]
        gap = h + sum(max(y, 0) for y in reduced) - a * floor - b * opt
        assert gap >= 0
        req = {i for i, w in enumerate(reduced) if w > gap}
        out = {i for i, w in enumerate(reduced) if w < -gap}
        locked = count(req, 2) + count(req, 3)
        case = dict(
            Num=a,
            Den=b,
            Gap=gap,
            Seats=k - len(req),
            Room=room - locked,
            Lower=lower - locked,
            Need=need - count(req, 0),
            Limit=limit - count(req, 3),
            Target=floor - total(req, grade),
            Goal=opt - total(req, value),
            FixedHits=fixed + total(req, event),
            P0=p[0],
            P1=p[1],
            P2=p[2],
            P3=p[3],
        )
        terms = [
            dict(Cell=cell[i], Grade=grade[i], Value=value[i], Event=event[i], Count=1)
            for i in range(n)
            if i not in req | out
        ]
        assert optimal_histogram(case, terms) == (case["Goal"], dict(exact))
    print(
        "Complete list histograms agree on 3,000 four-cell examples,",
        ties,
        "with multiple warning counts.",
    )


def verify_histograms(cases, atoms, proof):
    tiny_histograms()
    law, res = tie_law(cases, atoms, proof)
    for group in ("Legacy", "Seasoned", "Amendments"):
        assert res[group, "Notice", "Learn"] == res[group, "Anchor", "Hold"]
        stats = res[group, "Notice", "Learn"]
        print(group, "mean advantage, better, equal, worse:", *(round(float(x), 10) for x in stats))
    assert list(law["Amendments", "Notice"]) == [1057]
    assert list(law["Amendments", "Anchor"]) == [1057]
    lo = law["Amendments", "Learn"]
    assert (min(lo), max(lo)) == (1038, 1060)
    assert [round(float(x) * 1e6, 2) for x in res["Amendments", "Notice", "Learn"][1:]] == [
        999927.33,
        67.23,
        5.43,
    ]


def direct_warning_fit(training, evaluation):
    """Forecast the joint event rather than learning its conditional timing alone."""
    import numpy as np

    joint = training.copy()
    joint["event"] = joint.lead30.astype(int)
    scores = fit_grades(joint, evaluation)
    return (0.5 * (scores.fine + scores.tree)).to_numpy()


def error_moments(training):
    """Learn correction slope and separate personal and shared error scales using two mature years."""
    import numpy as np

    masks = ["event", "by6", "lead", "lead30", "any30", "late"]
    if (
        training.stamp.nunique() != 2
        or not training.sid.is_unique
        or training.stamp.dt.month.nunique() != 1
    ):
        raise ValueError("Two same-season historical samples required")
    if not (training.lead30.astype(int) <= training.event.astype(int)).all():
        raise ValueError("Invalid historical labels")
    dates = [f.reset_index(drop=True) for _, f in training.groupby("stamp", sort=True)]
    blocks = []
    top = bottom = 0.0
    for i, train in enumerate(dates):
        ref = dates[1 - i]
        x = ref.drop(columns=masks, errors="ignore")
        # Reverse prediction is a historical cross-fit, not a forward test.
        scores = _grade_models(train, x)
        joint = train.copy()
        joint["event"] = joint.lead30.astype(int)
        learned = _grade_models(joint, x)
        assert scores.sid.equals(ref.sid) and learned.sid.equals(ref.sid)
        y = ref.lead30.to_numpy(dtype=float)
        total = float(scores.u.sum()) / 1e6 * train.lead30.sum() / train.event.sum()

        def aligned(a):
            return a * total / a.sum()

        baseline = aligned(scores.s.to_numpy(float))
        change = aligned((learned.fine + learned.tree).to_numpy()) - baseline
        gap = y - baseline
        scheduled = np.zeros(len(ref), bool)
        scheduled[
            scores.sort_values(["u", "tie"], ascending=[False, True]).index[: (len(ref) + 9) // 10]
        ] = True
        for role, ix in [("In", scheduled), ("Out", ~scheduled)]:
            z, t = change[ix], gap[ix]
            xx, yy = z - z.mean(), t - t.mean()
            blocks.append(
                dict(
                    Source=int(train.stamp.iat[0].year),
                    Year=int(ref.stamp.iat[0].year),
                    Role=role,
                    N=int(ix.sum()),
                    Cases=int(y[ix].sum()),
                    MeanX=float(z.mean()),
                    MeanY=float(t.mean()),
                    XX=float(xx @ xx),
                    XY=float(xx @ yy),
                    X2Y2=float((xx * yy) @ (xx * yy)),
                    X3Y=float((xx * xx) @ (xx * yy)),
                    X4=float((xx * xx) @ (xx * xx)),
                )
            )
            top += float(xx @ yy)
            bottom += float(xx @ xx)
    beta = max(0.0, min(1.0, top / bottom)) if bottom > 0 else 0.0
    meat = 0.0
    for u in blocks:
        u["MeanError"] = u["MeanY"] - beta * u["MeanX"]
        meat += u["X2Y2"] - 2 * beta * u["X3Y"] + beta * beta * u["X4"]
    spread = max(meat, 0.0) ** 0.5 / bottom if bottom > 0 else 0.0
    stress = max(0.0, *(blocks[i]["MeanError"] - blocks[i + 1]["MeanError"] for i in [0, 2]))
    return dict(
        Beta=beta,
        Spread=spread,
        Premium=2 * int(round(stress * 5e5)),
        Share=float(training.lead30.sum() / training.event.sum()),
        Blocks=blocks,
    )


def error_values(grades, source, fit):
    """Aligned baseline and innovation in millionths of an opening."""
    import pandas as pd
    import numpy as np

    s = grades.s.to_numpy(float)
    total = float(grades.u.sum()) * fit["Share"]
    base = total * s / s.sum()
    a = np.asarray(source, float)
    change = total * a / a.sum() - base
    point = base + fit["Beta"] * change
    band = np.abs(change) * fit["Spread"]
    return pd.DataFrame(
        dict(
            Base=base,
            Innovation=change,
            Center=np.rint(point).astype("int64"),
            Radius=np.rint(band).astype("int64"),
        )
    )


def error_decisions(f, minimum, amounts, cfg, fit, seconds=35):
    """Seven plans with common score, staffing and authorization constraints."""
    import numpy as np
    import pandas as pd

    d, k, m, g, z, tau = [int(cfg[x]) for x in ["d", "k", "rmin", "g", "target", "rate"]]
    origin = np.asarray(minimum, dtype=bool)
    new = f.cell.ge(2).to_numpy()
    centre, rad = [amounts[x].to_numpy("int64") for x in ("Center", "Radius")]
    premium = fit["Premium"]
    chosen = {}
    audit = {}
    cache = {}
    for tag in ["Core", "Gate", "SamePrice", "Separate", "PointCore", "Point", "RoleOnly"]:
        temp = tag in ("Core", "PointCore")
        ref = origin if temp else chosen["PointCore" if tag in ("Point", "RoleOnly") else "Core"]
        band = rad if tag in ("Core", "Gate", "SamePrice", "Separate") else 0
        if tag == "Separate":
            band = band + premium // 2
        u = centre + np.where(ref, band, -band)
        rate = tau + (premium if tag in ("Gate", "RoleOnly") else 0)
        cap = m if temp else g
        ident = (u.tobytes(), rate, cap)
        if ident not in cache:
            planner = PricedSelection(f.cell, f.s, k, z, d, cap, m)
            cache[ident] = planner.solve(u, rate, seconds)
        take, rec = cache[ident]
        improvement = int(u[take].sum() - u[ref].sum() - rate * ((take & new).sum() - m))
        if improvement <= 0:
            take = ref.copy()
        chosen[tag] = take.copy()
        audit[tag] = dict(rec, net=max(improvement, 0), fallback=int(improvement <= 0))
    return pd.DataFrame(chosen), audit


def protected_lists(f, minimum, anchor, oldvalues, values, cfg, fit, seconds=35):
    """Hold the original warning estimates fixed and price exposure to the alternative model."""
    import numpy as np
    import pandas as pd

    d, k, m, g, z, tau = [int(cfg[x]) for x in ["d", "k", "rmin", "g", "target", "rate"]]
    entered = f.cell.ge(2).to_numpy()
    lo, hi = [oldvalues[t].to_numpy(dtype="int64") for t in ("Low", "High")]
    radius = values.Radius.to_numpy("int64")
    chosen = {}
    audit = {}
    cache = {}
    for tag in ["Reserve", "Overlay", "Fixed", "Charge"]:
        limited = tag == "Reserve"
        ref = np.asarray(
            minimum if limited else chosen["Reserve"] if tag == "Overlay" else anchor, dtype=bool
        )
        width = 0 if tag == "Charge" else radius
        v = np.where(ref, hi + width, lo - width)
        rate = tau if limited else tau + int(fit["Premium"])
        cap = m if limited else g
        key = v.tobytes(), cap, rate
        if key not in cache:
            cache[key] = PricedSelection(f.cell, f.s, k, z, d, cap, m).solve(v, rate, seconds)
        take, record = cache[key]
        gain = int(v[take].sum() - v[ref].sum() - rate * ((take & entered).sum() - m))
        if gain <= 0:
            take = ref.copy()
        chosen[tag] = take.copy()
        audit[tag] = dict(record, net=max(gain, 0), fallback=int(gain <= 0))
    return pd.DataFrame(chosen), audit


def screen_protected(training, evaluation, seconds=35):
    """Run all historical comparators and learned policies for one unlabeled date."""
    import numpy as np

    plans, details = screen_warnings(training, evaluation, seconds)
    cfg = details["settings"]
    f = (
        one_overflow(fit_grades(training, evaluation))
        .sort_values(["u", "tie"], ascending=[False, True])
        .reset_index(drop=True)
    )
    k = cfg["k"]
    f["cell"] = np.where(
        f.index < k, f.u.eq(f.u.iat[k - 1]).astype(int), 3 - f.u.eq(f.u.iat[k - 1]).astype(int)
    )
    assert np.array_equal(plans.index, f.sid)
    imports = direct_warning_fit(training, evaluation)
    fit = error_moments(training)
    values = error_values(
        f, imports[evaluation.reset_index(drop=True).set_index("sid").index.get_indexer(f.sid)], fit
    )
    chosen, summary = error_decisions(f, plans.Minimum.to_numpy(), values, cfg, fit, seconds)
    prob, timing = timing_factors(training, evaluation)
    factors = annual_corrections(training)
    f["profile"] = profile_codes(evaluation.set_index("sid").loc[f.sid])
    aux = score_components(f, factors, details["calibration"], cfg["total"])["Learn"]
    oldvalues = warning_values(aux, prob.loc[f.sid], timing)
    extra, record = protected_lists(
        f, plans.Minimum, plans.Anchor, oldvalues, values, cfg, fit, seconds
    )
    for tag in extra:
        plans[tag] = extra[tag].to_numpy()
    details["records"].update(record)
    for tag in chosen:
        plans[tag] = chosen[tag].to_numpy()
    details["error"] = fit
    details["records"].update(summary)
    return plans, details


def matched_handoffs(g, mode, metric):
    """On one stratum of switched records, use -1, 0, 1 for upper, blind, lower contrasts.
    Supply columns trace, sender, agent, known, minutes and prior, and an integer metric.
    Requires NetworkX for this optional microdata function.
    """
    import networkx as nx
    from collections import Counter

    G = nx.MultiDiGraph()
    data = list(
        g[["trace", "sender", "agent", "minutes", "prior"]].itertuples(index=False, name=None)
    )
    big = 1 + 2 * sum(abs(int(i)) for i in metric)
    for k, (_, i, j, v, w) in enumerate(data):
        fresh = not bool(g.known.iloc[k])
        a, b = ((i, 1), (j, 0)) if fresh else ((j, 0), (i, 1))
        t = int(metric[k])
        cost = mode * t - big if fresh else -mode * t
        G.add_edge(a, b, key=k, capacity=1, weight=cost)
    objective, flow = nx.network_simplex(G)
    use = [key for i, j, key in G.edges(keys=True) if flow[i][j][key]]
    # No negative residual cycle is an exact integer certificate.
    H = nx.DiGraph()
    H.add_nodes_from(G.nodes)
    for i, j, key, edge in G.edges(keys=True, data=True):
        a, b, w = (j, i, -edge["weight"]) if flow[i][j][key] else (i, j, edge["weight"])
        if not H.has_edge(a, b) or H[a][b]["weight"] > w:
            H.add_edge(a, b, weight=w)
    assert not nx.negative_edge_cycle(H)
    chosen = g.iloc[use]
    z = chosen[~chosen.known]
    x = chosen[chosen.known]
    assert Counter(z.sender) == Counter(x.sender) and Counter(x.agent) == Counter(z.agent)
    chosen = g.assign(metric=metric).iloc[use]
    z = chosen[~chosen.known]
    x = chosen[chosen.known]
    u = int(z.metric.sum())
    v = int(x.metric.sum())
    assert objective == -big * len(z) + mode * (u - v)
    return len(z), u, v, u - v


def minimum_histogram(groups, k, d, m):
    """Integer multiplicities of all maximum-primary lists at minimum turnover."""
    from math import comb
    from collections import Counter, defaultdict
    from itertools import accumulate

    cells = [defaultdict(Counter) for _ in range(4)]
    for c, s, h, n in groups:
        cells[c][s][h] += n
    sizes = [sum(sum(v.values()) for v in cell.values()) for cell in cells]
    assert sum(sizes[:2]) == k

    def prefix(i):
        return list(
            accumulate(
                (
                    s
                    for s in sorted(cells[i], reverse=True)
                    for _ in range(sum(cells[i][s].values()))
                ),
                initial=0,
            )
        )

    def law(i, q):
        fixed = 0
        if q == 0:
            return {0: 1}
        for s, v in sorted(cells[i].items(), reverse=True):
            n = sum(v.values())
            u = v[1]
            if q < n:
                return {
                    fixed + j: comb(u, j) * comb(n - u, q - j)
                    for j in range(max(0, q - n + u), min(q, u) + 1)
                }
            q -= n
            fixed += u
            if q == 0:
                return {fixed: 1}
        raise ValueError("Infeasible count")

    value = 0
    poly = {0: 1}
    splits = []
    for i, r, l in [(0, k - m, sizes[0] - d), (2, m, m - d)]:
        p, q = prefix(i), prefix(i + 1)
        a = max(0, r - sizes[i + 1], l)
        b = min(sizes[i], r)
        best = max(p[x] + q[r - x] for x in range(a, b + 1))
        opt = [x for x in range(a, b + 1) if p[x] + q[r - x] == best]
        side = Counter()
        for x in opt:
            side.update(warning_convolution(law(i, x), law(i + 1, r - x)))
        value += best
        poly = warning_convolution(poly, side)
        splits.append(len(opt))
    return value, poly, splits[0] * splits[1]


def uniform_check(book, distributions=None):
    from collections import Counter, defaultdict
    from itertools import combinations
    import random

    rng = random.Random(12886)
    for _ in range(700):
        n = rng.randrange(4, 12)
        k = rng.randrange(1, n)
        rows0 = [
            (rng.randint(0, 1) + 2 * int(i >= k), rng.randint(1, 4), rng.randint(0, 1), 1)
            for i in range(n)
        ]
        d = rng.randint(0, k)
        m = rng.randint(0, min(k, n - k))
        candidates = [
            (sum(rows0[i][1] for i in t), sum(rows0[i][2] for i in t))
            for t in combinations(range(n), k)
            if sum(i >= k for i in t) == m
            and sum(rows0[i][0] == 3 for i in t) <= d
            and sum(rows0[i][0] == 0 for i in range(k) if i not in t) <= d
        ]
        if not candidates:
            continue
        v = max(u for u, w in candidates)
        best, hist, _ = minimum_histogram(rows0, k, d, m)
        assert best == v and hist == Counter(w for u, w in candidates if u == v)
    events = defaultdict(list)
    for x in rows(book, "Marked"):
        for token in x["Terms"].split():
            s, n, e, c, u = map(int, token.split("/"))
            events[x["Date"]].append((x["Cell"], s, x["Class"], n))
    p = {x["Date"]: x for x in rows(book, "ErrorPools")}
    base = {(x["Date"], x["Plan"]): x for x in rows(book, "ByRule")}
    result = []
    for cut, field in [(0, "Hits"), (30, "At30")]:
        table = defaultdict(lambda: {0: 1})
        multi = Counter()
        for key, g in events.items():
            c = p[key]
            pop = c["Sample"]
            v, h, splits = minimum_histogram(
                [(i, s, int(b > int(cut > 0)), n) for i, s, b, n in g], c["K"], c["D"], c["M"]
            )
            assert (
                v == c["Target"] + base[key, "Minimum"]["Slack"]
                and base[key, "Minimum"][field] in h
            )
            table[pop] = warning_convolution(table[pop], h)
            multi[pop] += int(splits > 1)
        table["Amendments"] = warning_convolution(table["Legacy"], table["Seasoned"])
        multi["Amendments"] = multi["Legacy"] + multi["Seasoned"]
        for pop, h in sorted(table.items()):
            if distributions is not None:
                distributions[pop, cut] = dict(h)
            mass = sum(h.values())
            avg = sum(u * i for i, u in h.items()) / mass
            keys = [
                k
                for k in events
                if (
                    p[k]["Sample"] in ["Legacy", "Seasoned"]
                    if pop == "Amendments"
                    else p[k]["Sample"] == pop
                )
            ]
            for tag in ["Minimum", "Notice", "Gate", "Overlay", "Reserve"]:
                level = sum(base[k, tag][field] for k in keys)
                below = sum(u for i, u in h.items() if i < level) / mass
                equal = h.get(level, 0) / mass
                above = sum(u for i, u in h.items() if i > level) / mass
                result.append(
                    [pop, cut, tag, multi[pop], min(h), max(h), avg, level, below, equal, above]
                )
                if cut and tag in ["Gate", "Overlay"]:
                    print(
                        pop,
                        tag,
                        "fixed",
                        level,
                        "Minimum range",
                        min(h),
                        max(h),
                        "mean",
                        round(avg, 4),
                        "lower/equal/higher",
                        *(round(v, 6) for v in (below, equal, above)),
                    )
    return result


def consensus_path(entries, k, d, m, g, z):
    """Return the best attainable warning counts under both, either and neither consensus restrictions.
    A row is (cell, grade, class, count, selected at minimum, missed by all, chosen by all).
    """
    step = 1 + k * max(x[1] for x in entries)
    out = []
    for protect, exclude in [(1, 1), (1, 0), (0, 1), (0, 0)]:
        cells = [[] for _ in range(4)]
        always = 0
        for i, s, h, n, e, u, c in entries:
            always += c
            a = c * protect
            b = u * exclude
            for count, grade in [(a, s + 2 * step), (b, s), (n - a - b, s + step)]:
                items = cells[i]
                items.extend(
                    (grade, int(h > 1), j, 0) for j in range(len(items), len(items) + count)
                )
        obj = PriorityPath(cells, k, d)
        for cap in (m, g):
            y = obj.solve(cap, 2 * (z + step * (k + protect * always)), select=False)
            assert y["margin"] >= 0 and (y["next_margin"] is None or y["next_margin"] < 0)
            out.append(y["count"])
    for x in (out[::2], out[1::2]):
        assert x[0] <= min(x[1:3]) and max(x[1:3]) <= x[3]
    return out


def test_consensus():
    import itertools, random

    rng = random.Random(22186)
    for _ in range(400):
        n = rng.randint(4, 11)
        k = rng.randint(1, n - 1)
        cell = [rng.randint(0, 1) for _ in range(k)] + [rng.randint(2, 3) for _ in range(k, n)]
        grade = [rng.randint(1, 10) for i in range(n)]
        d = rng.randint(0, k)
        g = rng.randint(0, k)
        lists = [
            (sum(i >= k for i in t), sum(grade[i] for i in t), set(t))
            for t in itertools.combinations(range(n), k)
            if sum(cell[i] == 3 for i in t) <= d
            and cell.count(0) - sum(cell[i] == 0 for i in t) <= d
            and sum(i >= k for i in t) <= g
        ]
        z = rng.randint(0, max(w for r, w, t in lists))
        pool = [(r, t) for r, w, t in lists if w >= z]
        m = min(r for r, t in pool)
        base = next(t for r, t in pool if r == m)
        opt = [base] + [t for r, t in pool if rng.random() < 0.2]
        fixed = set.intersection(*opt)
        union = set.union(*opt)
        h = [rng.randint(0, 1) for i in range(n)]
        rows = [
            (cell[i], s, 2 * h[i], 1, int(i in base), int(i not in union), int(i in fixed))
            for i, s in enumerate(grade)
        ]
        exact = [
            max(
                sum(h[i] for i in t)
                for r, t in pool
                if r <= b and (not keep or fixed <= t) and (not omit or t <= union)
            )
            for keep, omit in [(1, 1), (1, 0), (0, 1), (0, 0)]
            for b in [m, g]
        ]
        assert consensus_path(rows, k, d, m, g, z) == exact


def consensus_results(book):
    from collections import defaultdict

    test_consensus()
    p = {t["Date"]: t for t in rows(book, "ErrorPools")}
    old = {t["Date"]: t for t in rows(book, "Freedom") if t["Lead"] == 30}
    frames = defaultdict(list)
    for x in rows(book, "Marked"):
        for term in x["Terms"].split():
            s, n, e, c, u = map(int, term.split("/"))
            frames[x["Date"]].append((x["Cell"], s, x["Class"], n, e, u, c))
    result = []
    tab = defaultdict(lambda: [0] * 8)
    for k, items in frames.items():
        c = p[k]
        a = consensus_path(items, *[c[t] for t in ["K", "D", "M", "G", "Target"]])
        assert a[-2:] == [old[k]["MaxM"], old[k]["MaxG"]] and old[k]["ActualMax"] <= a[1]
        result.append([c["Sample"], k] + a)
        tab[c["Sample"]] = [u + v for u, v in zip(tab[c["Sample"]], a)]
    print("Fixed, keep incumbents, stay in union, unrestricted. Each pair at minimum and cap.")
    for k, v in sorted(tab.items()):
        print(k, *v)
    return result


def access_test(rows, k, d, m, g, z):
    """An exact threshold for individual inclusion, with free redesign of the other seats.
    Rows give cell, grade, event class, frequency, number on Minimum and number never selected.
    """
    from itertools import accumulate

    grades = [[] for _ in range(4)]
    chosen = [0] * 4
    score = 0
    for i, s, h, n, e, u in rows:
        assert 0 <= e <= n and 0 <= u <= n - e
        grades[i].extend([s] * n)
        chosen[i] += e
        score += s * e
    sizes = list(map(len, grades))
    need = max(0, sizes[0] - d)
    assert (
        sum(chosen) == k
        and sum(chosen[2:]) == m
        and chosen[0] >= need
        and chosen[3] <= d
        and score >= z
    )
    for x in grades:
        x.sort(reverse=True)
    p = [list(accumulate(x, initial=0)) for x in grades]
    thresholds = [[float("inf")] * 4 for _ in range(2)]
    for r in range(m, g + 1):
        l = [
            (p[0][i] + p[1][k - r - i], i, k - r - i)
            for i in range(max(need, k - r - sizes[1]), min(sizes[0], k - r) + 1)
        ]
        u = [
            (p[2][r - i] + p[3][i], r - i, i)
            for i in range(max(0, r - sizes[2]), min(sizes[3], d, r) + 1)
        ]
        if not l or not u:
            continue
        for group, opposite, ix in [(l, u, 0), (u, l, 2)]:
            extra = max(opposite)[0] - z
            for val, i, j in group:
                if val + extra < 0:
                    continue
                for c, count in [(ix, i), (ix + 1, j)]:
                    if count:
                        price = grades[c][count - 1] - val - extra
                        thresholds[1][c] = min(thresholds[1][c], price)
                        if r == m:
                            thresholds[0][c] = min(thresholds[0][c], price)
    out = []
    for h in [0, 30]:
        drop = [
            min(
                (s for i, s, t, n, e, u in rows if e and i == j and t <= int(h > 0)),
                default=float("inf"),
            )
            for j in range(4)
        ]
        gain = [float("inf")] * 4
        for i in range(4):
            for j in range(4):
                if i // 2 != j // 2:
                    continue
                if (
                    chosen[0] + int(i == 0) - int(j == 0) < need
                    or chosen[3] + int(i == 3) - int(j == 3) > d
                ):
                    continue
                gain[i] = min(gain[i], z - score + drop[j])
        flags = [
            (n, s >= gain[i], s >= thresholds[0][i], s >= thresholds[1][i])
            for i, s, t, q, e, n in rows
            if t > int(h > 0) and n
        ]
        assert all(a <= b <= c for n, a, b, c in flags)
        out.append(
            [sum(i[0] for i in flags)] + [sum(i[0] for i in flags if i[j]) for j in [1, 2, 3]]
        )
    return out, thresholds


def check_access():
    """Compare forced admission to exhaustive feasible lists, including boundary ties."""
    import itertools, random

    rng = random.Random(1085)
    for _ in range(500):
        n = rng.randrange(4, 11)
        k = rng.randrange(1, n)
        cell = [rng.choice([0, 1]) for _ in range(k)] + [rng.choice([2, 3]) for _ in range(k, n)]
        cost = [rng.randrange(1, 8) for _ in range(n)]
        d = rng.randrange(k + 1)
        cand = [
            (sum(i >= k for i in t), sum(cost[i] for i in t), t)
            for t in itertools.combinations(range(n), k)
            if sum(cell[i] == 3 for i in t) <= d
            and cell.count(0) - sum(cell[i] == 0 for i in t) <= d
        ]
        z = rng.randint(0, max(w for _, w, _ in cand))
        lists = [(r, w, t) for r, w, t in cand if w >= z]
        m = min(r for r, w, t in lists)
        g = rng.randint(m, k)
        sel = max((w, t) for r, w, t in lists if r == m)[1]
        tmp = [(cell[i], a, 2, 1, int(i in sel), int(i not in sel)) for i, a in enumerate(cost)]
        ans, lim = access_test(tmp, k, d, m, g, z)
        for top, h in zip([m, g], lim):
            assert {i for i in range(n) if cost[i] >= h[cell[i]]} == set(
                i for r, w, t in lists if r <= top for i in t
            )


def verify_error(book):
    """Recompute exposure prices, feasibility, membership contrasts and exact optimal ranges."""
    from collections import defaultdict

    def by(sheet, *fs):
        z = defaultdict(list)
        for r in rows(book, sheet):
            z[tuple(r[t] for t in fs)].append(r)
        return z

    def one(sheet, *fs):
        a = by(sheet, *fs)
        assert all(len(g) == 1 for g in a.values())
        return {k: g[0] for k, g in a.items()}

    prices = {}
    for (key,), g in by("ErrorFits", "Series").items():
        assert len(g) == 4 and len({(a["Year"], a["Role"]) for a in g}) == 4
        den = sum(a["XX"] for a in g)
        beta = max(0, min(1, sum(a["XY"] for a in g) / den)) if den else 0
        meat = sum(a["X2Y2"] - 2 * beta * a["X3Y"] + beta**2 * a["X4"] for a in g)
        h = max(0, meat) ** 0.5 / den if den else 0
        q = defaultdict(float)
        for a in g:
            t = a["MeanY"] - beta * a["MeanX"]
            q[a["Year"]] += t if a["Role"] == "In" else -t
            assert max(abs(t - a["MeanError"]), abs(beta - a["Beta"]), abs(h - a["Spread"])) < 1e-8
        prices[key] = 2 * round(max(0, max(q.values())) * 500000)
        assert all(x["Premium"] == prices[key] for x in g)
    meta = {r["Date"]: r for r in rows(book, "ErrorPools")}
    old = by("Origin", "Date")
    new = by("TargetGrades", "Date")
    assert set(old) == set(new) and len(old) == 42 and len(meta) == 142
    for (key,), a in old.items():
        c = meta[key]
        f, w = quota_frontier(
            [(r["u"], r["old"], r["Count"]) for r in a],
            [(r["old"], r["band"], r["s"], r["Count"]) for r in new[key,]],
        )
        u, q, t, r, _, _ = w
        d = min(f)
        m = f[d][0]
        assert (
            d,
            m,
            (2 * u + q + 1) // 2,
            q,
            t,
            r,
            annual_price(q, t, r, d, m) if d + m else 0,
        ) == tuple(c[h] for h in "D M Target Full Total Raw Rate".split())
    plans = one("ByRule", "Date", "Plan")
    assert len(plans) == 3408
    for x in rows(book, "Warnings"):
        a = plans[x["Date"], x["Plan"]]
        for k in "Approval Moves Slack Hits At15 At30 At60 At90 Pence".split():
            assert a[k] == x[k]
    for (key, tag), a in plans.items():
        c = meta[key]
        assert a["Approval"] == c["D"] and c["M"] <= a["Moves"] <= c["G"] and a["Slack"] >= 0
        assert a["Pence"] == 300 * c["D"] + 190 * a["Moves"] and c["Premium"] == prices[c["Series"]]
        assert a["Hits"] >= a["At15"] >= a["At30"] >= a["At60"] >= a["At90"] >= 0
    leads = by("ErrorDays", "Date", "Plan", "Reference")
    for row in rows(book, "ErrorPairs"):
        k, p, t = (row[j] for j in ("Date", "Plan", "Reference"))
        a, b = plans[k, p], plans[k, t]
        z = leads[k, p, t]
        assert a["Moves"] - b["Moves"] == row["Extra"] and abs(row["Extra"]) <= row["Positions"]
        for h, col in [(0, "Hits"), (15, "At15"), (30, "At30"), (60, "At60"), (90, "At90")]:
            v = [sum(u["Count"] for u in z if u["Days"] > h and u["Sign"] == sg) for sg in (1, -1)]
            assert v[0] - v[1] == a[col] - b[col]
            if h in (0, 30):
                assert v == [row[s + ("All" if h == 0 else "30")] for s in ["In", "Out"]]
        for h, col in [(0, "Days"), (30, "Excess")]:
            assert sum(u["Count"] * u["Sign"] * max(0, u["Days"] - h) for u in z) == a[col] - b[col]
    print(
        "Two-fold moments, authority, prices, original comparators and signed event changes verified.",
        flush=True,
    )
    cases = one("ErrorCores", "Date", "Plan")
    endpoints = one("ErrorChecks", "Date", "Plan")
    atoms = defaultdict(list)
    for row in rows(book, "ErrorTerms"):
        for token in row["Terms"].split():
            v, e, n = map(int, token.split("/"))
            atoms[row["Date"], row["Plan"]].append(
                dict(Cell=row["Cell"], Grade=row["Grade"], Value=v, Event=e, Count=n)
            )
    val = one("Exposure", "Date", "Plan")
    for (k, p), a in val.items():
        c = meta[k]
        j = a["Extra"]
        n = a["Seats"]
        b = a["Shared"]
        u = a["Separate"]
        assert j == plans[k, p]["Moves"] - c["M"] and n >= j >= 0
        assert a["Cost"] == c["Rate"] * j and u == c["Premium"] * n and b == c["Premium"] * j
        pay = (
            b
            if p in ["Gate", "Overlay", "Charge", "Fixed", "RoleOnly"]
            else u
            if p == "Separate"
            else 0
        )
        v = a["Gain"] - a["Local"] - a["Cost"] - pay
        assert v == cases[k, p]["Net"] >= 0 and (v > 0 or n == 0)
    for k in meta:
        sep, shared, normal = [cases[k, p]["Net"] for p in ("Separate", "Gate", "SamePrice")]
        left, right = [val[k, p]["Separate"] - val[k, p]["Shared"] for p in ("Separate", "Gate")]
        assert left <= shared - sep <= right and normal >= shared
        for p, t in [("Gate", "SamePrice"), ("RoleOnly", "Point")]:
            assert plans[k, p]["Moves"] <= plans[k, t]["Moves"]
    for a in rows(book, "Reprice"):
        k = a["Date"]
        c = meta[k]
        assert (
            a["Gross"] - a["Personal"] - a["Cost"] - a["Shared"]
            == a["Net"]
            <= cases[k, "Fixed"]["Net"]
        )
        assert a["Expand"] == int(cases[k, "Fixed"]["Net"] > 0)
    assert len(cases) == 2024 and cases.keys() == endpoints.keys()
    for key, v in cases.items():
        k, p = key
        c = meta[k]
        t = endpoints[key]
        items = atoms[key]
        top = c["M"] if p in ("Core", "PointCore", "Anchor", "Hold", "Reserve") else c["G"]
        f0, f1, f2, f3 = [v["F" + str(i)] for i in range(4)]
        assert v["Forced"] == f0 + f1 + f2 + f3 and v["Forced"] + v["Omitted"] + t["Free"] == c["N"]
        assert not v["Forced"] or v["MinIn"] > v["Gap"]
        assert not v["Omitted"] or v["MaxOut"] < -v["Gap"]
        assert (
            v["Target"] == c["Target"] - v["KeptScore"]
            and v["Goal"] == v["Objective"] - v["KeptUtility"]
        )
        assert (
            v["Lower"] == c["M"] - f2 - f3
            and v["Room"] == top - f2 - f3
            and v["Limit"] == c["D"] - f3
        )
        assert (
            v["Need"] == max(0, v["OldHigh"] - c["D"]) - f0 and v["Seats"] == c["K"] - v["Forced"]
        )
        assert sum(u["Count"] for u in items) == t["Free"]
        best, lo, hi, l, r = exact_windows(v, items)
        assert best - v["Goal"] == t["Gap"] == 0 and lo <= t["Actual"] == plans[key]["At30"] <= hi
        assert (lo, hi, l, r) == tuple(t[q] for q in ("Low", "High", "Left", "Right"))
    print(
        "Shared-error bounds, re-pricing, 2,024 integer objectives and all tied warning ranges verified.",
        flush=True,
    )
    groups = by("Marked", "Date")
    check_access()
    index = one("AdmissionTest", "Date", "Lead")
    bounds = {}
    for (k,), xs in groups.items():
        entries = []
        for x in xs:
            for token in x["Terms"].split():
                s, n, sel, common, missed = map(int, token.split("/"))
                assert 0 <= common <= sel <= n - missed
                entries.append((x["Cell"], s, x["Class"], n, sel, missed, common))
        test, _ = access_test(
            [z[:6] for z in entries], *[meta[k][i] for i in ("K", "D", "M", "G", "Target")]
        )
        for h, item in zip([0, 30], test):
            assert item == [index[k, h][i] for i in ["Unseen", "Swap", "Same", "Full"]]
            bounds[k, h] = sum(n - u - b for i, s, t, n, e, u, b in entries if t > int(h > 0))
    print(
        "Admission thresholds verified against 500 complete enumerations and 109 dated screens.",
        flush=True,
    )
    for a in rows(book, "Freedom"):
        k = a["Date"]
        c = meta[k]
        cut = a["Lead"]
        assert bounds[k, cut] == a["Variable"]
        for flip in [False, True]:
            cells = [[] for i in range(4)]
            for x in groups[k,]:
                mark = int((x["Class"] > int(cut > 0)) != flip)
                g = cells[x["Cell"]]
                for token in x["Terms"].split():
                    s, n, sel, common, missed = map(int, token.split("/"))
                    g.extend((s, mark, i, 0) for i in range(len(g), len(g) + n))
            assert sum(map(len, cells)) == c["N"]
            model = PriorityPath(cells, c["K"], c["D"])
            for cap in ["M", "G"]:
                v = model.solve(c[cap], 2 * c["Target"], select=False)
                assert v["margin"] >= 0 and (v["next_margin"] is None or v["next_margin"] < 0)
                assert (c["K"] - v["count"] if flip else v["count"]) == a[
                    ("Min" if flip else "Max") + cap
                ]
    for key, v in by("Familiarity", "Layer", "Group", "Metric").items():
        t = {i["Criterion"]: i["Difference"] for i in v}
        assert len({i["Pairs"] for i in v}) == 1 and t["Min"] <= t["Blind"] <= t["Max"]
        assert all(i["Difference"] == i["New"] - i["Return"] for i in v)
    print(
        "Hindsight ranges at both move limits and balanced receiver contrasts verified.", flush=True
    )


def annual_forecasts(training, evaluation):
    """Independent fits on each historical season. No test outcome is required."""
    import pandas as pd

    if set(evaluation).intersection({"event", "lead", "lead30", "late", "any30", "by6"}):
        raise ValueError("Unlabelled rows required")
    years = [x.reset_index(drop=True) for _, x in training.groupby("stamp", sort=True)]
    assert len(years) == 2 and training.sid.is_unique
    return pd.DataFrame(
        {"Year" + str(i): direct_warning_fit(x, evaluation) for i, x in enumerate(years, 1)},
        index=evaluation.sid,
    )


def annual_bounds(f, pair, share):
    import numpy as np
    import pandas as pd

    x = pair.loc[f.sid].to_numpy()
    v = np.rint(x * (int(f.u.sum()) * share) / x.sum(axis=0)).astype(np.int64)
    return pd.DataFrame({"Low": v.min(axis=1), "High": v.max(axis=1)})


def entry_oracle(f, cfg, cap, allow, v, seconds, ref):
    """Delete only forbidden variables. Retain the ORIGINAL incumbent floor and staffing."""
    import numpy as np

    k, z, d, m, rate = map(int, [cfg[a] for a in ("k", "target", "d", "rmin", "rate")])
    obj = PricedSelection(f.cell, f.s, k, z, d, cap, m)
    ids = np.flatnonzero(allow)
    obj.cell = obj.cell[ids]
    obj.new = obj.new[ids]
    obj.s = obj.s[ids]
    obj.n = len(ids)
    obj.groups = [np.flatnonzero(obj.cell == i) for i in range(4)]
    assert len(obj.groups[0]) >= obj.floor
    selected, rec = obj.solve(v[ids], rate, seconds)
    if rec["status"] or (
        (v[ids] - rate * obj.new)[selected].sum() < (v[ids] - rate * obj.new)[ref[ids]].sum()
    ):
        selected, rec = obj.solve(v[ids], rate, seconds, witness=ref[ids])
    a = np.zeros(len(f), dtype=bool)
    a[ids[selected]] = True
    rec["approved"] = int(
        max((~a & f.cell.eq(0).to_numpy()).sum(), (a & f.cell.eq(3).to_numpy()).sum())
    )
    assert rec["approved"] <= d
    return a, rec


def reopen_lists(f, previous, interval, cfg, seconds=35):
    """One delivered list. Use the robust internal optimum as the new reference."""
    import numpy as np
    import pandas as pd

    assert len(previous.columns) == 24 and not previous.isna().any().any()
    inside = previous.any(axis=1).to_numpy(bool)
    minimum = previous.Minimum.to_numpy(bool)
    lo, hi = [interval[t].to_numpy("int64") for t in ["Low", "High"]]
    assert np.all(lo <= hi)
    new = f.cell.ge(2).to_numpy()
    m, g, rate = [int(cfg[t]) for t in ("rmin", "g", "rate")]
    chosen = {}
    audit = {}

    def solve(tag, ref, restricted=False, cap=g, price=0):
        allow = inside if restricted else np.ones(len(f), bool)
        assert not (ref & ~allow).any() and not (ref & ~inside).any()
        v = np.where(ref, hi, lo) if tag != "Mid" else np.rint((lo + hi) / 2).astype(np.int64)
        v = v - price * (~inside).astype("int64")
        take, r = entry_oracle(f, cfg, cap, allow, v, seconds, ref)
        gain = int(v[take].sum() - v[ref].sum() - rate * ((take & new).sum() - (ref & new).sum()))
        if gain < 0:
            raise ArithmeticError("Inferior to feasible reference")
        if gain == 0:
            take = ref.copy()
        count = int((take & ~inside).sum())
        chosen[tag] = take
        audit[tag] = dict(
            r,
            price=int(price),
            net=gain,
            outside=count,
            allowed=int(allow.sum()),
            cap=int(cap),
            switched=int((take & ~ref).sum()),
            actual=int((take & new).sum()),
        )
        return take, gain, count

    closed, _, _ = solve("Closed", minimum, True)
    selected, gain, n = solve("Reopen", closed)
    assert (gain > 0) == (n > 0)
    fee = steps = 0
    last = "Reopen"
    while gain > 0:
        steps += 1
        fee += (gain + n - 1) // n
        last = "Price" + str(steps)
        _, gain, n = solve(last, closed, price=fee)
        assert not gain or n > 0
    if fee:
        a, b, c = solve("Below", closed, price=fee - 1)
        assert b > 0 and c > 0
    audit["Reopen"].update(threshold=int(fee), steps=int(steps))
    solve("OnePass", minimum)
    solve("Mid", minimum)
    base, _, _ = solve("FloorClosed", minimum, True, m)
    _, gain, n = solve("Floor", base, False, m)
    assert (gain > 0) == (n > 0)
    return pd.DataFrame(chosen), audit


def screen_entry(training, evaluation, seconds=35):
    """Screen one unlabeled date with the original 24 plans and two decision stages."""
    import numpy as np

    plans, details = screen_protected(training, evaluation, seconds)
    f = (
        one_overflow(fit_grades(training, evaluation))
        .sort_values(["u", "tie"], ascending=[False, True])
        .reset_index(drop=True)
    )
    cfg = details["settings"]
    k = cfg["k"]
    band = f.u.eq(f.u.iat[k - 1]).astype(int)
    f["cell"] = np.where(f.index < k, band, 3 - band)
    assert np.array_equal(plans.index, f.sid)
    ranges = annual_bounds(
        f, annual_forecasts(training, evaluation), training.lead30.sum() / training.event.sum()
    )
    out, rec = reopen_lists(f, plans, ranges, cfg, seconds)
    for tag in ["Closed", "Reopen", "OnePass", "Mid", "FloorClosed", "Floor"]:
        plans[tag] = out[tag].to_numpy()
    details["entry"] = rec
    return plans, details


def roster_bounds(rows, k, d, m, g, z):
    import numpy as np

    """An exact threshold for individual inclusion, with free redesign of the other seats.
    Rows give cell, grade, event class, frequency, number on Minimum and number never selected.
    """
    from itertools import accumulate

    grades = [[] for _ in range(4)]
    chosen = [0] * 4
    score = 0
    for i, s, h, n, e, u in rows:
        assert 0 <= e <= n and 0 <= u <= n - e
        grades[i].extend([s] * n)
        chosen[i] += e
        score += s * e
    sizes = list(map(len, grades))
    need = max(0, sizes[0] - d)
    assert (
        sum(chosen) == k
        and sum(chosen[2:]) == m
        and chosen[0] >= need
        and chosen[3] <= d
        and score >= z
    )
    for x in grades:
        x.sort(reverse=True)
    p = [list(accumulate(x, initial=0)) for x in grades]
    thresholds = [[float("inf")] * 4 for _ in range(2)]
    for r in range(m, g + 1):
        l = [
            (p[0][i] + p[1][k - r - i], i, k - r - i)
            for i in range(max(need, k - r - sizes[1]), min(sizes[0], k - r) + 1)
        ]
        u = [
            (p[2][r - i] + p[3][i], r - i, i)
            for i in range(max(0, r - sizes[2]), min(sizes[3], d, r) + 1)
        ]
        if not l or not u:
            continue
        for group, opposite, ix in [(l, u, 0), (u, l, 2)]:
            extra = max(opposite)[0] - z
            for val, i, j in group:
                if val + extra < 0:
                    continue
                for c, count in [(ix, i), (ix + 1, j)]:
                    if count:
                        price = grades[c][count - 1] - val - extra
                        thresholds[1][c] = min(thresholds[1][c], price)
                        if r == m:
                            thresholds[0][c] = min(thresholds[0][c], price)
    return np.array(thresholds)


def admission_losses(f, b, v, pol, c, compute_losses=True):
    """Individually reachable omissions at g with the minimum-turnover flag and loss.
    Supply the ordered firm, original 24 decisions, annual bounds, new decisions
    and settings frames of reopen_lists. A loss of -1 is uncomputed.
    """
    import pandas as pd
    import numpy as np

    agg = (
        f.assign(flag=b.Minimum.astype(int))
        .groupby(["cell", "s"])
        .flag.agg(["size", "sum"])
        .reset_index()
    )
    k, d, m, g, z = [c[j] for j in ["k", "d", "rmin", "g", "target"]]
    t = roster_bounds(
        [(i, s, 0, u, h, 0) for i, s, u, h in agg.itertuples(index=False, name=None)], k, d, m, g, z
    )
    s = f.s.to_numpy()
    cell = f.cell.to_numpy()
    excluded = ~b.any(axis=1).to_numpy()
    cap = excluded & (s >= t[1][cell])
    possible = excluded & (s >= t[0][cell])
    assert np.all(~possible | cap)
    p = pd.DataFrame(dict(Row=np.flatnonzero(cap), Feasible=possible[cap]))
    p["Loss"] = -1
    p["Fallback"] = 0
    p["Core"] = 0
    if compute_losses:
        v0 = np.where(pol.FloorClosed, v.High, v.Low)
        w = v0 - (f.cell.to_numpy() >= 2) * c["rate"]
        base = int(w[pol.Floor].sum())
        obj = PricedSelection(cell, s, k, z, d, m, m)
        for ix in p.index[p.Feasible]:
            i = int(p.loc[ix, "Row"])
            grade = s.copy()
            grade[i] += k * int(s.max()) + 1
            best = obj.oracle(grade, w)
            assert i in best and s[best].sum() >= z
            incumbent = np.zeros(len(f), bool)
            incumbent[best] = True
            boost = base - int(w[best].sum()) + 1
            a = v0.copy()
            a[i] += boost
            take, h = obj.solve(a, c["rate"], 12, witness=incumbent)
            assert take[i] and int(w[take].sum()) <= base
            loss = base - int(w[take].sum())
            p.loc[ix, "Loss"] = loss
            p.loc[ix, "Fallback"] = h["status"]
            p.loc[ix, "Core"] = h["core"]
            # Prove the boosted optimum with exact arithmetic independently.
            den, num = h["den"], h["num"]
            u = w - (cell >= 2).astype(int)
            u[i] += boost
            price = [int(h["p" + str(j)]) for j in range(4)]
            res = den * u + num * s - np.array(price)[cell]
            gap = h["bound_num"] - den * int(u[take].sum())
            keep = res > gap
            free = np.abs(res) <= gap
            count = np.bincount(cell[keep], minlength=4)
            case = dict(
                Num=num,
                Den=den,
                Gap=gap,
                Seats=k - int(keep.sum()),
                Room=m - int(count[2:].sum()),
                Lower=m - int(count[2:].sum()),
                Need=obj.floor - count[0],
                Limit=d - count[3],
                Target=z - int(s[keep].sum()),
                Goal=int(u[take].sum() - u[keep].sum()),
                FixedHits=0,
                **{"P" + str(j): price[j] for j in range(4)},
            )
            atoms = [
                dict(Cell=int(q), Grade=int(hh), Value=int(t0), Event=0, Count=int(size))
                for (q, hh, t0), size in Counter(zip(cell[free], s[free], u[free])).items()
            ]
            val, _, _, _, _ = exact_windows(case, atoms)
            assert val == case["Goal"]
    return p


def first_quartets(x, metric, order):
    """Select reciprocal sets in a waiting stratum with one row per case."""
    from collections import defaultdict
    import numpy as np
    from scipy.optimize import milp, LinearConstraint, Bounds
    from scipy.sparse import csc_matrix

    groups = defaultdict(list)
    for i, (a, b) in enumerate(zip(x.sender, x.agent)):
        groups[str(a), str(b)].append(i)
    loops = sorted(i for i, j in groups if i == j)
    names = set(loops)
    if len(loops) < 2:
        return [], []
    edges = []
    values = metric.to_numpy()

    def rank(ids, dr):
        return sorted(ids, key=lambda i: dr * int(values[i]))

    for a, b in sorted(groups):
        if a < b and a in names and b in names and (b, a) in groups:
            for i, j in zip(rank(groups[a, b], order), rank(groups[b, a], order)):
                edges.append((a, b, i, j))
    if not edges:
        return [], []
    avail = [u for a in loops for u in rank(groups[a, a], -order)]
    h = len(edges)
    size = h + len(avail)
    M = {a: i for i, a in enumerate(loops)}
    mat = np.zeros((len(loops) + 1, size), int)
    mat[-1, :h] = 1
    for ix, (a, b, i, j) in enumerate(edges):
        mat[M[a], ix] = mat[M[b], ix] = 1
    for j, i in enumerate(avail, h):
        mat[M[str(x.sender.iat[i])], j] = -1
    active = np.array(
        [int(values[i]) + int(values[j]) for a, b, i, j in edges] + [-int(values[i]) for i in avail]
    )
    bounds = Bounds(0, 1)
    coef = csc_matrix(mat[:-1])
    cons = [LinearConstraint(coef, 0, 0)]

    def solve(target):
        s = milp(
            target, integrality=1, bounds=bounds, constraints=cons, options={"mip_rel_gap": 0.0}
        )
        assert s.success and abs(s.fun - s.mip_dual_bound) < 0.001
        mask = np.rint(s.x).astype(int)
        assert ((mat[:-1] @ mask) == 0).all() and int(target @ mask) == round(s.fun)
        return mask

    chosen = solve(-mat[-1])
    r = int(chosen[:h].sum())
    if order:
        cons.append(LinearConstraint(mat[-1:], r, r))
        chosen = solve(active * order)
    u = [i for j, x0 in enumerate(chosen[:h]) if x0 for i in edges[j][2:]]
    v = [avail[j] for j, x0 in enumerate(chosen[h:]) if x0]
    assert len(u) == len(v) == 2 * r and len(set(u + v)) == 4 * r
    assert sorted(x.sender.iloc[u]) == sorted(x.agent.iloc[u]) == sorted(x.sender.iloc[v])
    return u, v


def reciprocal_work(g, mode, fields):
    """For disjoint transitions with trace, sender, agent, stamp, workid,
    change, prior, minutes and timing strata, return the sums in Reciprocal.
    Case identifiers impose capacity one across strata. Use an empty fields
    list for Pool, waitbin for Wait and both waitbin and quarter for Quarter.
    """
    import numpy as np
    from scipy.optimize import milp, LinearConstraint, Bounds
    from scipy.sparse import coo_matrix

    g = g.sort_values(["stamp", "workid"]).copy()
    g["st"] = g[fields].astype(str).agg("|".join, axis=1) if fields else "ALL"
    records = list(g[["st", "sender", "agent"]].itertuples(index=False, name=None))
    avail = set(records)
    pairs = {
        (s, a, b)
        for s, a, b in records
        if a < b and (s, b, a) in avail and (s, a, a) in avail and (s, b, b) in avail
    }
    live = {(s, i, j) for s, a, b in pairs for i in [a, b] for j in [a, b]}
    x = g.loc[[p in live for p in records]].reset_index(drop=True)
    print(mode, len(g), len(x), x.trace.nunique(), len(pairs), flush=True)
    if not len(x):
        return []
    m = []
    names = {}
    n = len(x)

    def put(tag, val):
        m.append((names.setdefault(tag, len(names)), i, val))

    for i, (s, a, b) in enumerate(x[["st", "sender", "agent"]].itertuples(index=False, name=None)):
        put((s, a), 1 if a == b else -1)
        if a != b:
            put((s, min(a, b), max(a, b)), 1 if a < b else -1)
    equal = len(names)
    for i, id0 in enumerate(x.trace):
        put(("Trace", id0), 1)
    r, c, w = zip(*m)
    mat = coo_matrix((w, (r, c)), shape=(len(names), n)).tocsc()
    con = [
        LinearConstraint(
            mat, np.zeros(len(names)), np.r_[np.zeros(equal), np.ones(len(names) - equal)]
        )
    ]

    def solve(obj):
        s = milp(
            obj, integrality=1, bounds=Bounds(0, 1), constraints=con, options={"mip_rel_gap": 0.0}
        )
        assert s.success and abs(s.mip_dual_bound - s.fun) < 0.001
        mask = np.rint(s.x).astype(bool)
        assert obj[mask].sum() == round(s.fun)
        assert (mat @ mask >= 0).all() and (mat @ mask <= con[0].ub).all()
        y = x[mask]
        assert y.trace.is_unique and len(y) % 4 == 0
        gr = Counter(y[["st", "sender", "agent"]].itertuples(index=False, name=None))
        assert all(gr[s, i, j] == gr[s, j, i] for s, i, j in gr)
        return mask

    base = solve(-np.ones(n))
    size = int(base.sum())
    print("optimum", size, flush=True)
    if not size:
        return []
    con.append(LinearConstraint(np.ones((1, n)), size, size))
    rows = []
    ch = x.change.to_numpy()
    active = (x.minutes * 60000).round().astype("int64").to_numpy()
    before = (x.prior * 60000).round().astype("int64").to_numpy()
    for name, w in [
        ("Active", active),
        ("Before", before),
        ("Both", active + before),
        ("Long", (x.minutes > 15).astype("int64").to_numpy()),
    ]:
        for tag, sign in [("Blind", 0), ("Low", 1), ("High", -1)]:
            a = base if not sign else solve(sign * w * np.where(ch, 1, -1))
            assert int(a.sum()) == size == 2 * int((a & ch).sum())
            left = w[a & ch].sum()
            right = w[a & ~ch].sum()
            rows.append([mode, name, tag, len(pairs), size // 4, left, right, left - right])
    return rows


def small_entry():
    """Check the two-stage identity and the integer price by complete enumeration."""
    from itertools import combinations
    import random

    rng = random.Random(802130)
    opened = 0
    for _ in range(650):
        n = rng.randint(5, 11)
        ids = range(n)
        k = rng.randint(2, n - 2)
        initial = set(range(k))
        d = rng.randrange(k + 1)
        cells = [rng.choice((0, 1) if i < k else (2, 3)) for i in ids]
        score = [rng.randint(1, 10) for i in ids]
        lo = [rng.randint(0, 18) for i in ids]
        hi = [l + rng.randint(0, 9) for l in lo]
        g = rng.randint(1, k)
        p = rng.randint(0, 5)
        moves = lambda x: len(x - initial)
        space = [
            set(x)
            for x in combinations(ids, k)
            if moves(set(x)) <= g
            and sum(cells[i] == 3 for i in x) <= d
            and sum(cells[i] == 0 for i in initial - set(x)) <= d
        ]
        target = sum(score[i] for i in rng.choice(space))
        space = [t for t in space if sum(score[i] for i in t) >= target]
        m = min(map(moves, space))
        origin = next(t for t in space if moves(t) == m)
        union = origin | rng.choice(space)

        def delta(x, y):
            return sum(lo[i] for i in y - x) - sum(hi[i] for i in x - y) - p * (moves(y) - moves(x))

        b = max((t for t in space if t <= union), key=lambda t: delta(origin, t))
        t = max(space, key=lambda x: delta(b, x))
        assert all(delta(b, x) <= 0 for x in space if x <= union)
        assert max(delta(t, x) for x in space) == 0
        assert all(
            delta(origin, u) - delta(origin, b) - delta(b, u)
            == sum(hi[i] - lo[i] for i in (origin ^ b) & (b ^ u))
            for u in space
        )
        if delta(b, t) > 0:
            opened += 1
            assert t - union
        charge = max([0] + [-(-delta(b, u) // len(u - union)) for u in space if u - union])
        for fee in {0, charge, max(0, charge - 1)}:
            assert (max(delta(b, u) - fee * len(u - union) for u in space) > 0) == (fee < charge)
    assert opened > 0


def verify_entry(book):
    """Verify the new outcomes, opening prices, residual programs and access tables."""
    from collections import defaultdict, Counter

    small_entry()
    pool = {t["Date"]: t for t in rows(book, "Scope")}
    totals = {}
    issued = {}
    count = Counter()
    assert len(pool) == 184
    acc = defaultdict(Counter)
    for t in rows(book, "Issued"):
        k, n = t["Date"], t["Policy"]
        c = pool[k]
        assert c["Sample"] == t["Sample"] and c["M"] <= t["Moves"] <= c["G"]
        assert t["Pence"] == 300 * c["D"] + 190 * t["Moves"]
        assert (
            t["Slack"] >= 0
            and t["Found"] <= t["Novel"]
            and t["Found"] <= t["Early"] <= t["Events"] <= c["Events"]
        )
        if n == "Reopen":
            assert t["Novel"] == c["Introduced"]
        assert (k, n) not in issued
        issued[k, n] = t
        count[k] += 1
        for field in (
            "Moves",
            "Pence",
            "Events",
            "Early",
            "Days",
            "Novel",
            "Found",
            "CleanSelected",
            "CleanEarly",
        ):
            acc[c["Sample"], n][field] += t[field]
    assert len(count) == 184 and set(count.values()) == {30}
    for t in rows(book, "ScopeTotals"):
        q = acc.pop((t["Sample"], t["Policy"]))
        assert all(q[a] == t[a] for a in q)
    assert not acc
    diff = {}
    for t in rows(book, "ScopePairs"):
        k, u, v = t["Date"], t["Policy"], t["Against"]
        a, b = issued[k, u], issued[k, v]
        for name, m in [
            ("Moves", t["Moves"]),
            ("Early", t["In30"] - t["Out30"]),
            ("Events", t["InAny"] - t["OutAny"]),
            ("Days", t["Days"]),
        ]:
            assert a[name] - b[name] == m
        if v == "Closed":
            assert (t["Changes"] > 0) == (pool[k]["Fee"] > 0)
        diff[k, u, v] = t
    changes = defaultdict(list)
    for r in rows(book, "ChangedCases"):
        changes[r["Date"], r["Policy"], r["Against"], r["Side"]].append(r["Days"])
    for r in rows(book, "ScopeLead"):
        for direction in ["In", "Out"]:
            key = r["Date"], r["Policy"], r["Against"], direction
            assert sum(t > r["Lead"] for t in changes[key]) == r[direction + "Count"]
            if r["Lead"] in (0, 30):
                assert (
                    r[direction + "Count"]
                    == diff[key[:3]][direction + ("30" if r["Lead"] else "Any")]
                )

    def group(name):
        a = defaultdict(list)
        for t in rows(book, name):
            a[t["Date"]].append(t)
        return a

    scores = group("IntakeScores")
    raw = group("IntakeRanks")
    qmarks = group("ScopeMarks")
    assert len(scores) == 42
    limits = {t["Date"]: t for t in rows(book, "ScopeLimits")}
    for k in scores:
        c = pool[k]
        f, w = quota_frontier(
            [(t["u"], t["old"], t["Count"]) for t in raw[k]],
            [(t["old"], t["band"], t["s"], t["Count"]) for t in scores[k]],
        )
        assert (min(f), f[min(f)][0], (2 * w[0] + w[1] + 1) // 2) == (c["D"], c["M"], c["Target"])
        cells = [
            tuple(t[h] for h in ["Cell", "Grade", "Class", "N", "M", "U", "C"]) for t in qmarks[k]
        ]
        top = consensus_path(cells, c["K"], c["D"], c["M"], c["G"], c["Target"])
        assert top == [
            limits[k][s] for s in "BothM BothG KeepM KeepG UnionM UnionG MaxM MaxG".split()
        ]
    atoms = defaultdict(list)
    for t in rows(book, "ScopeAtoms"):
        for x in t["Terms"].split():
            atoms[t["Date"], t["Plan"]].append(
                dict(zip(("Cell", "Grade", "Value", "Event", "Count"), map(int, x.split("/"))))
            )
    proof = {}
    for r in rows(book, "ScopeProof"):
        k, n = r["Date"], r["Plan"]
        c = pool[k]
        assert r["Scale"] >= 1 and c["M"] + r["Scale"] - 1 <= c["G"]
        assert r["Seats"] + r["Forced"] == c["K"] and r["Target"] + r["KeptScore"] == c["Target"]
        assert r["Lower"] + r["F2"] + r["F3"] == c["M"] and r["Room"] == r["Lower"] + r["Scale"] - 1
        assert r["Limit"] + r["F3"] == c["D"] and r["Need"] + r["F0"] == max(
            0, r["OldHigh"] - c["D"]
        )
        assert r["Allowed"] == (c["Union"] if n in ("Closed", "FloorClosed") else c["Firms"])
        assert (
            r["Objective"]
            == r["KeptUtility"] + r["Goal"]
            == r["Scale"] * (r["Net"] + r["Reference"]) - r["Reassign"]
        )
        a = atoms.pop((k, n), [])
        assert sum(v["Count"] for v in a) + r["Forced"] + r["Omitted"] == r["Allowed"]
        best, lo, hi, left, right = exact_windows(r, a)
        assert best == r["Goal"] and (lo, hi) == (r["Low"], r["High"]) and lo <= r["Actual"] <= hi
        if (k, n) in issued:
            case = issued[k, n]
            assert (r["Actual"], r["Reassign"], r["Outside"]) == (
                case["Early"],
                case["Moves"],
                case["Novel"],
            )
        proof[k, n] = r
    assert not atoms and len(proof) == 1288
    for k, c in pool.items():
        a = proof[k, "Reopen"]
        assert a["Net"] == c["External"] and proof[k, "Closed"]["Net"] == c["Internal"]
        assert (a["Net"] > 0) == (a["Outside"] > 0) == (c["Fee"] > 0)
        price = 0
        for j in range(c["Steps"]):
            price += (a["Net"] + a["Outside"] - 1) // a["Outside"]
            b = proof[k, "Price" + str(j + 1)]
            assert (
                b["Fee"] == price
                and b["Reference"] == a["Reference"]
                and b["Outside"] <= a["Outside"]
            )
            a = b
        assert not a["Net"] and price == c["Fee"]
        if price:
            assert proof[k, "Below"]["Net"] > 0 and proof[k, "Below"]["Fee"] == price - 1
    access = group("OfferLoss")
    for t in rows(book, "ScopeReach"):
        if t["Sample"] == "Archive":
            continue
        x = access[t["Date"]]
        assert (
            sum(r["Count"] for r in x) == t["ReachM"] and sum(r["Early"] for r in x) == t["EarlyM"]
        )
        assert sum(r["Count"] for r in x if r["Loss"] == 0) == t["Tied"]
    for t in rows(book, "MissedWarnings"):
        x = access[t["Date"]]
        assert t["RankFrom"] == 1 + sum(a["Count"] for a in x if a["Loss"] < t["Loss"])
        assert t["RankTo"] == sum(a["Count"] for a in x if a["Loss"] <= t["Loss"])
        assert t["Strict"] == t["Loss"] + 1
    for t in rows(book, "Reciprocal"):
        assert t["Difference"] == t["Changed"] - t["Continued"]
    print("184 list decisions, 42 additional frontiers and 1,288 integer certificates verified.")


def order_budget(grades, k, d, m, g, z):
    """Only grades and resources enter the conditional capacities.
    A test is for a forced bundle in one cell. A nonnegative return certifies feasibility.
    """
    from itertools import accumulate
    from collections import Counter

    n = list(map(len, grades))
    assert n[0] + n[1] == k
    groups = [Counter(x) for x in grades]
    pref = [list(accumulate(sorted(x, reverse=True), initial=0)) for x in grades]
    need = max(n[0] - d, 0)
    rents = [[{} for _ in range(4)] for _ in range(2)]
    splits = []
    for r in range(m, g + 1):
        a = [
            (pref[0][t] + pref[1][k - r - t], t, k - r - t)
            for t in range(max(need, k - r - n[1]), min(n[0], k - r) + 1)
        ]
        b = [
            (pref[2][t] + pref[3][r - t], t, r - t)
            for t in range(max(0, r - n[3], r - d), min(n[2], r) + 1)
        ]
        if not a or not b:
            continue
        for paired, opposite, cell in ((a, b, 0), (b, a, 2)):
            extra = max(opposite)[0] - z
            for total, x, y in paired:
                if total + extra < 0:
                    continue
                for j, t in [(cell, x), (cell + 1, y)]:
                    if not t:
                        continue
                    for cap in [0, 1] if r == m else [1]:
                        best = rents[cap][j]
                        best[t] = max(best.get(t, -(10**30)), total + extra - pref[j][t])
        if r == m:
            splits = [(i, j, u, v) for s, i, j in a for h, u, v in b if s + h >= z]
    assert splits

    def margin(c, forced, cap=0):
        costs = rents[cap][c]
        if not forced:
            return 0
        if len(forced) > max(costs, default=0):
            return -1
        left = Counter(forced)
        v = sum(forced)
        used = len(forced)
        possible = -1
        for t, fee in sorted(costs.items()):
            if t < used:
                continue
            if t == used:
                possible = max(possible, v + fee)
        if possible >= 0:
            return possible
        end = max(costs)
        for s in sorted(groups[c], reverse=True):
            count = groups[c][s] - left[s]
            assert count >= 0
            for t in range(used + 1, min(used + count, end) + 1):
                if t in costs:
                    possible = max(possible, v + (t - used) * s + costs[t])
                    if possible >= 0:
                        return possible
            used += count
            v += count * s
            if used >= end:
                break
        return possible

    return margin, splits


def order_barriers(outsiders, test):
    """Input is (cell, grade, lower, upper), with no realized outcome.
    Return the exact number of unavoidable comparisons and the least gap tolerance.
    Cap tests keep the original set of individually reachable firms at m.
    """
    answer = []
    for c, s, l, h in outsiders:
        assert test(c, [s]) >= 0
        ahead = [(u, w - l, b) for a, u, w, b in outsiders if c == a and u >= s and w > l]
        both = [u for u, _, b in ahead if b >= h]
        line = [u for u, _, _ in ahead]
        ok = test(c, line + [s]) >= 0
        count = diff = 0
        if not ok:

            def prefix(a):
                lo = 0
                hi = len(a)
                while hi > lo + 1:
                    mid = (lo + hi) // 2
                    if test(c, [s] + [u for u, _, _ in a[:mid]]) >= 0:
                        lo = mid
                    else:
                        hi = mid
                return lo

            count = len(ahead) - prefix(sorted(ahead, reverse=True))
            seq = sorted(ahead, key=lambda p: -p[1])
            diff = seq[prefix(seq)][1]
        two = int(test(c, [s] + both) < 0)
        blocked = int(not ok)
        top = int(test(c, [s] + line, 1) < 0)
        high = int(test(c, [s] + both, 1) < 0)
        assert high <= min(top, two) <= max(top, two) <= blocked
        answer.append((len(ahead), len(both), blocked, count, diff, two, top, high))
    return answer


def order_limit(cells, splits, outsiders, event, z, tolerance=0, both=False):
    """Exact hindsight ceiling. In cells each row is (grade, early AND inside union).
    Only individually reachable outsiders are needed in the order relation.
    """
    import itertools
    from collections import Counter

    warnings = [i for i, x in enumerate(event) if x]
    closure = {}
    for i in warnings:
        a, u, v, w = outsiders[i]
        closure[i] = {i} | {
            j
            for j, (b, s, l, h) in enumerate(outsiders)
            if b == a and s >= u and l > v + tolerance and (not both or h >= w)
        }
    normal = [Counter(s for s, y in part if not y) for part in cells]
    yes = [sorted([s for s, y in part if y], reverse=True) for part in cells]
    no = [sorted(v, reverse=True) for v in normal]
    allres = {}

    def choices(c, t, fixed):
        key = (c, t, tuple(sorted(fixed)))
        if key in allres:
            return allres[key]
        if len(fixed) > t:
            return None
        rem = t - len(fixed)
        cand = yes[c]
        take = Counter(fixed)
        other = []
        for s in no[c]:
            count = normal[c][s] - take[s]
            assert count >= 0
            other.extend([s] * min(rem - len(other), count))
            if len(other) == rem:
                break
        minimum = rem - len(other)
        if len(cand) < minimum:
            return None
        start = sum(fixed) + sum(other) + sum(cand[:minimum])
        jumps = [a - b for a, b in zip(cand[minimum:], reversed(other))]
        allres[key] = (minimum, start, jumps)
        return allres[key]

    best = -1
    for size in range(len(warnings) + 1):
        for subset in itertools.combinations(warnings, size):
            must = set().union(*(closure[i] for i in subset))
            pins = [[] for _ in range(4)]
            for j in must:
                a, s, _, _ = outsiders[j]
                pins[a].append(s)
            for counts in splits:
                if any(len(p) > x for p, x in zip(pins, counts)):
                    continue
                hit = size
                score = 0
                jumps = []
                for c, t in enumerate(counts):
                    data = choices(c, t, pins[c])
                    if data is None:
                        break
                    minimum, base, inc = data
                    hit += minimum
                    score += base
                    jumps.extend(inc)
                else:
                    if score >= z:
                        best = max(best, hit)
                    for change in sorted(jumps, reverse=True):
                        hit += 1
                        score += change
                        if score >= z:
                            best = max(best, hit)
                        elif change <= 0:
                            break
    return best


def order_curve(cells, splits, outsiders, event, z):
    """All increases in the hindsight ceiling as comparisons are relaxed."""
    gaps = {0}
    for (c, s, l, h), y in zip(outsiders, event):
        if y:
            gaps.update(w - l for a, u, w, b in outsiders if a == c and u >= s and w > l)
    grid = sorted(gaps)
    vals = {}

    def value(i):
        if i not in vals:
            vals[i] = order_limit(cells, splits, outsiders, event, z, grid[i])
        return vals[i]

    def walk(a, b):
        if value(a) == value(b):
            return []
        assert value(a) < value(b)
        if b == a + 1:
            return [(grid[b], value(b))]
        mid = (a + b) // 2
        return walk(a, mid) + walk(mid, b)

    path = [(0, value(0))] + walk(0, len(grid) - 1)
    other = order_limit(cells, splits, outsiders, event, z, 0, True)
    assert 0 <= path[0][1] <= other <= path[-1][1]
    return path, other


def common_curve(table, counts, z):
    """At fixed counts, keep the best utility for every number of omissions.
    Rows contain cell, grade, value, outsider flag, focal flag and multiplicity.
    The focal indicator is a diagnostic only. Retain both possible focal states.
    """
    from collections import defaultdict
    from fractions import Fraction

    parts = [[] for _ in range(4)]
    for c, s, v, o, a, n in table:
        parts[c].extend([(s, v, o, a)] * n)

    def thin(data):
        best = -(10**30)
        for score, value in sorted(data.items(), reverse=True):
            if value > best:
                yield score, value
                best = value

    for part in parts:
        part.sort(reverse=True)
    bound = [sum(t[0] for t in x[:k]) for x, k in zip(parts, counts)]
    slack = sum(bound) - z
    assert slack >= 0

    def piece(part, k, top):
        p = [0]
        for s, v, o, a in part:
            p.append(p[-1] + s)
        dp = {(0, 0, 0): {0: 0}}
        for i, (s, v, o, a) in enumerate(part):
            nxt = defaultdict(dict)
            for (size, q, b), states in dp.items():
                for take in (0, 1):
                    r = size + take
                    if not (r <= k and k - r <= len(part) - i - 1):
                        continue
                    threshold = top - slack - p[i + 1 + k - r] + p[i + 1]
                    w = nxt[r, q + take * o, b + take * a]
                    for score, val in states.items():
                        ns = score + take * s
                        if ns >= threshold:
                            w[ns] = max(w.get(ns, -(10**30)), val + take * v)
            dp = {key: dict(thin(out)) for key, out in nxt.items() if out}
        return {
            (q, b): [(top - s, v) for s, v in vs.items()] for (r, q, b), vs in dp.items() if r == k
        }

    cum = {(0, 0): [(0, 0)]}
    for part, k, top in zip(parts, counts, bound):
        step = piece(part, k, top)
        nxt = defaultdict(dict)
        for (q1, b1), states in cum.items():
            for (q2, b2), others in step.items():
                out = nxt[q1 + q2, b1 + b2]
                for x, u in states:
                    for y, v in others:
                        if x + y <= slack:
                            cost = -x - y
                            out[cost] = max(out.get(cost, -(10**30)), u + v)
        cum = {key: [(-s, v) for s, v in thin(w)] for key, w in nxt.items() if w}
    best = {key: max(v for s, v in row) for key, row in cum.items()}
    peak = {q: max(val for (r, b), val in best.items() if r == q) for q, b in best}
    result = []
    for q, v in sorted(peak.items()):
        lo = max([Fraction()] + [Fraction(w - v, q - r) for r, w in peak.items() if r < q])
        hi = min([Fraction(v - w, r - q) for r, w in peak.items() if r > q], default=None)
        result.append(
            (
                q,
                best.get((q, 0)),
                best.get((q, 1)),
                v,
                str(lo),
                str(hi) if hi != None else "inf",
                int(hi == None or lo <= hi),
                int(best.get((q, 1)) == v),
                int(best.get((q, 0)) != v),
            )
        )
    return result


def screen_priorities(grades, proposals, endpoints, settings):
    """Return admission barriers before outcome linkage on one dated screen.

    The frames share a unique row index. Supply only cell and s in grades, the
    24 binary proposal columns including Minimum, and Low and High in endpoints.
    Use integer scores. Settings use k, d, rmin, g and target as in reopen_lists.
    Only jointly omitted firms reachable at minimum turnover are returned.
    Original row indexes are preserved. Blocked means that a uniform change
    cannot suffice. A zero is permission under an order, not a risk prediction.
    """
    import numpy as np
    import pandas as pd

    missing = {"cell", "s"} != set(grades) or set(endpoints) != {"Low", "High"}
    reserved = {"lead", "lead30", "event", "early", "outcome", "days", "by6", "late", "any30"}
    if missing or reserved.intersection(str(j).lower() for j in proposals):
        raise ValueError("Use only grades, assignments and forecast endpoints.")
    if any(
        not x.index.equals(grades.index)
        or not x.index.is_unique
        or not x.columns.is_unique
        or x.isna().any().any()
        for x in (grades, proposals, endpoints)
    ):
        raise ValueError("Need aligned unique rows, unique columns and complete inputs.")
    if (
        len(proposals.columns) != 24
        or "Minimum" not in proposals
        or not proposals.isin([0, 1]).all().all()
    ):
        raise ValueError("Supply the 24 unaltered binary proposals.")
    if any(not pd.api.types.is_integer_dtype(t) for x in (grades, endpoints) for t in x.dtypes):
        raise ValueError("Use integer cell numbers, grades and endpoints.")
    if not grades.cell.isin(range(4)).all() or (endpoints.Low > endpoints.High).any():
        raise ValueError("Invalid cell or interval.")
    k, d, m, g, z = (int(settings[j]) for j in ("k", "d", "rmin", "g", "target"))
    used = proposals.to_numpy(dtype=np.int64)
    cell = grades.cell.to_numpy()
    moves = used[cell >= 2].sum(axis=0)
    count0 = used[cell == 0].sum(axis=0)
    admissible = (
        np.all(used.sum(axis=0) == k)
        and np.all(used[cell == 3].sum(axis=0) <= d)
        and np.all(count0 >= (cell == 0).sum() - d)
        and np.all((m <= moves) & (moves <= g))
        and moves[proposals.columns.get_loc("Minimum")] == m
        and np.all(grades.s.to_numpy(dtype=np.int64) @ used >= z)
    )
    if not admissible:
        raise ValueError("A proposal violates the common resources or target.")
    candidate = admission_losses(grades, proposals, endpoints, None, settings, False)
    idx = candidate.loc[candidate.Feasible, "Row"].to_numpy(dtype=int)
    labels = grades.index.take(idx)
    values = pd.concat([grades, endpoints], axis=1).iloc[idx].copy()
    bycell = [list(map(int, grades.s[grades.cell == j])) for j in range(4)]
    feasible, _ = order_budget(bycell, k, d, m, g, z)
    fields = "Ahead Joint Blocked Reversals Gap Both Cap CapBoth".split()
    points = [tuple(map(int, x)) for x in values[["cell", "s", "Low", "High"]].to_numpy()]
    audit = pd.DataFrame(
        order_barriers(points, feasible), index=labels, columns=fields, dtype="int64"
    )
    return pd.concat([values, audit], axis=1)


def small_orders():
    """Direct list enumeration with optional ties, multiple approvals and two caps."""
    from random import Random
    from itertools import combinations

    r = Random(880163)
    tried = 0
    while tried < 600:
        n = r.randrange(4, 12)
        k = r.randrange(1, n)
        cell = [r.randrange(2) for _ in range(k)] + [2 + r.randrange(2) for _ in range(k, n)]
        d = r.randrange(k + 1)
        g = r.randrange(min(n - k, k) + 1)
        s = [r.randrange(1, 13) for _ in cell]
        l = [r.randrange(1, 10) for _ in cell]
        u = [v + r.randrange(6) for v in l]
        y = [r.randrange(2) for _ in cell]
        feasible = [
            set(t)
            for t in combinations(range(n), k)
            if sum(i >= k for i in t) <= g
            and sum(cell[i] == 3 for i in t) <= d
            and cell.count(0) - sum(cell[i] == 0 for i in t) <= d
        ]
        score = lambda t: sum(s[i] for i in t)
        cost = lambda t: sum(i >= k for i in t)
        z = score(r.choice(feasible))
        wide = [t for t in feasible if score(t) >= z]
        m = min(map(cost, wide))
        lists = [t for t in wide if cost(t) == m]
        internal = r.choice(lists).copy()
        internal.update(i for i in range(n) if r.random() < 0.20)
        outside = sorted(set.union(*lists) - internal)
        item = [(cell[i], s[i], l[i], u[i]) for i in outside]
        team = [
            [(s[i], int(i in internal) * y[i]) for i in range(n) if cell[i] == j] for j in range(4)
        ]
        tm, splits = order_budget([[a for a, b in part] for part in team], k, d, m, g, z)
        result = order_barriers(item, tm)
        before = {
            i: {j for j in outside if cell[i] == cell[j] and s[j] >= s[i] and l[j] > l[i]}
            for i in outside
        }
        also = {i: {j for j in a if u[j] >= u[i]} for i, a in before.items()}
        for i, line in zip(outside, result):

            def absent(seq, order):
                return int(not any(i in t and order[i] <= t for t in seq))

            miss = min(len(before[i] - t) for t in lists if i in t)
            gap = min(max((l[j] - l[i] for j in before[i] - t), default=0) for t in lists if i in t)
            assert line == (
                len(before[i]),
                len(also[i]),
                absent(lists, before),
                miss,
                gap,
                absent(lists, also),
                absent(wide, before),
                absent(wide, also),
            )
        path, dual = order_curve(team, splits, item, [y[i] for i in outside], z)
        best = lambda order, w: max(
            sum(y[i] for i in t)
            for t in lists
            if all(l[j] - l[i] <= w for i in t - internal for j in order[i] - t)
        )
        assert dual == best(also, 0)
        assert all(best(before, w) == max(v for a, v in path if a <= w) for w in range(10))
        focus = r.randrange(n)
        data = [(cell[i], s[i], l[i], int(i not in internal), int(i == focus), 1) for i in range(n)]
        for split in splits:
            prices = common_curve(data, split, z)
            opt = {}
            for t in lists:
                if tuple(sum(cell[i] == j for i in t) for j in range(4)) != split:
                    continue
                pair = len(t - internal), int(focus in t)
                opt[pair] = max(opt.get(pair, -1), sum(l[i] for i in t))
            assert {a[0] for a in prices} == {q for q, b in opt}
            for q, a, b, *_ in prices:
                assert (a, b) == (opt.get((q, 0)), opt.get((q, 1)))
        tried += 1
    print("Order and common payment calculations agree with 600 exhaustive examples.")


def verify_order(book):
    """Recompute individual admission conflicts and the sharp warning curve."""
    from collections import defaultdict, Counter

    scope = {x["Date"]: x for x in rows(book, "Scope")}
    limits = {x["Date"]: x for x in rows(book, "OrderLimits")}
    raw = defaultdict(list)
    for x in rows(book, "Marked"):
        if x["Date"] not in limits:
            continue
        for term in x["Terms"].split():
            s, n, e, c, u = map(int, term.split("/"))
            raw[x["Date"]].append((x["Cell"], s, x["Class"], n, e, u))
    for x in rows(book, "ScopeMarks"):
        raw[x["Date"]].append(
            tuple(x[field] for field in ["Cell", "Grade", "Class", "N", "M", "U"])
        )
    files = defaultdict(list)
    for x in rows(book, "Precedence"):
        files[x["Date"]].append(x)
    steps = defaultdict(list)
    for t in rows(book, "GapPath"):
        steps[t["Date"]].append((t["Gap"], t["Warnings"]))
    assert set(raw) == set(limits) == set(steps) and len(limits) == 74
    bound = {x["Date"]: x for x in rows(book, "ScopeReach")}
    numbers = defaultdict(Counter)
    for key, c in limits.items():
        p = scope[key]
        k, d, m, g, z = map(int, (p[a] for a in ("K", "D", "M", "G", "Target")))
        x = raw[key]
        team = [[] for _ in range(4)]
        threshold = roster_bounds(x, k, d, m, g, z)[0]
        implied = Counter()
        for j, s, h, n, e, u in x:
            if s >= threshold[j] and u:
                implied[j, s, int(h == 2)] += u
            team[j].extend([(s, int(h == 2))] * (n - u) + [(s, 0)] * u)
        assert implied == Counter((t["Cell"], t["Grade"], t["Early"]) for t in files[key])
        grades = [[s for s, y in part] for part in team]
        test, splits = order_budget(grades, k, d, m, g, z)
        assert len(splits) == c["Splits"]
        obs = files[key]
        points = [(t["Cell"], t["Grade"], t["Low"], t["High"]) for t in obs]
        expected = [
            tuple(
                t[h]
                for h in ("Ahead", "Joint", "Blocked", "Reversals", "Gap", "Both", "Cap", "CapBoth")
            )
            for t in obs
        ]
        assert order_barriers(points, test) == expected
        marks = [t["Early"] for t in obs]
        assert (
            len(obs) == c["Eligible"] == bound[key]["ReachM"]
            and sum(marks) == c["Early"] == bound[key]["EarlyM"]
        )
        for tag, out in [
            ("Blocked", "BlockEarly"),
            ("Both", "BothEarly"),
            ("Cap", "CapEarly"),
            ("CapBoth", "CapBothEarly"),
        ]:
            if tag in c:
                assert sum(t[tag] for t in obs) == c[tag]
            assert sum(t[tag] * t["Early"] for t in obs) == c[out]
        path, dual = order_curve(team, splits, points, marks, z)
        assert steps[key] == path and (path[0][1], dual, path[-1][1]) == (
            c["Ordered"],
            c["Dual"],
            c["Free"],
        )
        numbers[c["Sample"]].update({h: c[h] for h in ["Ordered", "Dual", "Free"]})
        if key == "QA2022":
            assert len(splits) == 1
            data = [
                tuple(t[h] for h in ["Cell", "Grade", "Value", "Outside", "Focal", "Count"])
                for t in rows(book, "AprilInputs")
            ]
            assert sum(t[-1] for t in data) == p["Firms"] and sum(t[-1] * t[4] for t in data) == 1
            result = common_curve(data, splits[0], z)
            prices = rows(book, "CommonPrice")
            assert len(result) == len(prices) == 8
            for a, t in zip(result, prices):
                assert a == tuple(
                    t[h]
                    for h in [
                        "Q",
                        "Without",
                        "With",
                        "Best",
                        "Lower",
                        "Upper",
                        "Supported",
                        "Can",
                        "Must",
                    ]
                )
            assert min(r[1] - r[2] for r in result if r[2] != None) == 266
    for key, values in [
        ("Archive", (940, 943, 945)),
        ("Second", (89, 90, 92)),
        ("Third", (14, 14, 15)),
        ("Frequent", (6, 6, 6)),
    ]:
        assert tuple(numbers[key].values()) == values
    ids = [t for t in rows(book, "Coincidence") if t["Sample"] == "Second"]
    assert sum(t["Lists"] for t in ids) == 245
    assert sum(t["AllEarly"] for t in ids) == sum(t["AnyEarly"] for t in ids) == 88
    assert sum(t["AllCases"] for t in ids) == sum(t["AnyCases"] for t in ids) == 101
    lines = [t for t in rows(book, "FeeItems") if t["Source"] == "PrimaLend"]
    assert (
        len(lines) == 9
        and sum(t["Minutes"] for t in lines) == 588
        and sum(t["Amount"] for t in lines) == 5978
    )
    print("74 dates, 5,170 admissions, all order breakpoints and the eight count layers verified.")


def order_milp(book):
    """Optional independent check using integer counts and explicit priority rows."""
    import numpy as np
    import pandas as pd
    from scipy.optimize import milp, Bounds, LinearConstraint
    from scipy.sparse import coo_matrix
    from collections import defaultdict, Counter

    def check(A, lb, ub, reward, upper):
        reward = np.asarray(reward)
        result = milp(
            -reward.astype(float),
            integrality=1,
            bounds=Bounds(0, upper),
            constraints=LinearConstraint(A, lb, ub),
            options={"mip_rel_gap": 0.0},
        )
        assert result.success and result.mip_gap == 0, (result.message, result.mip_gap)
        sol = np.rint(result.x).astype(np.int64)
        ax = A @ sol
        assert np.all((ax >= lb) & (ax <= ub)) and np.all(sol >= 0) and np.all(sol <= upper)
        val = int(sol @ reward)
        assert (
            round(-result.fun) == val
            and -result.mip_dual_bound < val + 1
            and abs(result.fun + val) < 0.01
        ), (val, -result.fun, -result.mip_dual_bound)

        return val

    def data(name):
        return pd.DataFrame(rows(book, name))

    limits = data("OrderLimits").set_index("Date")
    pool = data("Scope").set_index("Date")
    frontier = data("GapPath")
    excluded = data("Precedence")
    inp = defaultdict(list)
    for r in data("Marked").itertuples():
        if r.Date in limits.index:
            for st in r.Terms.split():
                s, n, e, c, u = map(int, st.split("/"))
                inp[r.Date].append((r.Cell, s, r.Class, n, e, u))
    for r in data("ScopeMarks").itertuples():
        inp[r.Date].append((r.Cell, r.Grade, r.Class, r.N, r.M, r.U))
    runs = []
    for key, ref in limits.iterrows():
        a = pool.loc[key]
        obs = excluded.query("Date==@key")
        n = len(obs)
        cols = [
            (c, s, e, 1)
            for c, s, e in obs[["Cell", "Grade", "Early"]].itertuples(index=False, name=None)
        ]
        for c, s, h, t, m, w in inp[key]:
            if t > w:
                cols.append((c, s, int(h == 2), t - w))
        # Every other omitted firm is infeasible at m, hence has upper bound zero.
        cell, grade, hit, num = np.array(cols, dtype=np.int64).T
        nh = sum(x[3] for x in inp[key] if x[0] == 0)
        req = max(0, nh - a.D)
        A = np.array(
            [np.ones(len(cell), dtype=int), cell >= 2, cell == 0, cell == 3, grade], dtype=np.int64
        )
        lb = [a.K, a.M, req, 0, a.Target]
        ub = [a.K, a.M, a.K, a.D, 10**12]
        out = frontier.query("Date==@key")
        grid = [(-1, ref.Dual), (10**8, ref.Free), (0, ref.Ordered)]
        last = ref.Ordered
        for t in out.itertuples():
            if t.Gap:
                grid.extend([(t.Gap - 1, last), (t.Gap, t.Warnings)])
                last = t.Warnings
        lo = obs.Low.to_numpy()
        hi = obs.High.to_numpy()
        for gap, expected in grid:
            li, co = np.nonzero(A)
            vv = list(A[li, co])
            li = list(li)
            co = list(co)
            p = len(lb)
            if gap < 10**8:
                for i in range(n):
                    ok = (
                        (cell[:n] == cell[i]) & (grade[:n] >= grade[i]) & (lo > lo[i] + max(0, gap))
                    )
                    if gap < 0:
                        ok &= hi >= hi[i]
                    js = np.where(ok)[0]
                    if len(js):
                        li.extend([p] * (1 + len(js)))
                        co.extend([i, *js])
                        vv.extend([len(js)] + [-1] * len(js))
                        p += 1
            matrix = coo_matrix((vv, (li, co)), shape=(p, len(cell)), dtype=np.int64).tocsr()
            val = check(
                matrix, np.array(lb + [-n] * (p - 5)), np.array(ub + [0] * (p - 5)), hit, num
            )
            runs.append([key, gap, expected, val, p - 5])
            assert val == expected, (key, gap, expected, val)
    x = data("AprilInputs")
    a = pool.loc["QA2022"]
    mat = np.array(
        [np.ones(len(x)), x.Cell >= 2, x.Cell == 0, x.Cell == 3, x.Grade, x.Outside, x.Focal],
        dtype=np.int64,
    )
    base = [a.K, a.M, max(0, sum(x.Count[x.Cell == 0]) - a.D), 0, a.Target]
    maximum = [a.K, a.M, a.K, a.D, 10**12]
    out = []
    for r in data("CommonPrice").itertuples():
        for i, expected in enumerate((r.Without, r.With)):
            if not r.Q and i:
                continue
            val = check(
                mat,
                np.array(base + [r.Q, i]),
                np.array(maximum + [r.Q, i]),
                x.Value,
                x.Count.to_numpy(),
            )
            assert val == expected, (val, expected)
            out.append([r.Q, i, val])
    q = check(mat[:5], np.array(base), np.array(maximum), x.Outside, x.Count.to_numpy())
    assert q == 7
    print(
        "Independent order MILP agrees for",
        len(runs),
        "ceilings and",
        len(out),
        "conditional maxima. Maximum admissions",
        q,
    )


def main():
    book = load_data()
    import sys

    small_orders()
    verify_order(book)
    if "--orders" in sys.argv:
        order_milp(book)
    verify_entry(book)
    verify_error(book)
    if "--consensus" in sys.argv:
        consensus_results(book)
        uniform_check(book)
    verify_leads(book)
    verify_prices(book)
    tiny_warnings()
    verify_windows(book)
    verify_reference(book)
    small_increment_check()
    verify_increment(book)
    tiny_awards()
    verify_awards(book)
    exhaustive_reversals()
    verify_reversals(book)
    small_price_tests()
    ordered_bounds(book)
    verify_selection(book)
    sharpness()
    scores, frontier = check_grades(book)
    if "--milp" in sys.argv:
        integer_check(scores, frontier)
    exhaustive_paths()
    dated_decisions(book)
    conditional_ties(book)
    file_cost_check(book)
    small_instance_check()
    french(book)
    policy_contrasts(book)
    county_menu(book)
    context(160)()
    print("Interval inequalities for the complexity proof verified.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Please run Python without -O so that assertions are enabled.")
    main()
