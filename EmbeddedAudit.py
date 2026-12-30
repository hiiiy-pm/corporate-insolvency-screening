"""Reproduce the protected populations and disclosure comparisons in S68.7 and S68.8.

Run with Python 3.12 and assertions enabled. No files or packages are needed.
Compare point disclosure with free verification of support status. Vary the
size in S68.7 and the request pool in S68.8. Each point costs one unit.
Global rates cost one except in fee_check. Arithmetic is exact.
"""

from fractions import Fraction as F
from itertools import accumulate, combinations
from math import ceil, floor

LOW, HIGH = F(300, 190), F(1300, 190)  # Moves per approval.


def probability_witness(K):
    """Permuting the high grade permits every K-subset of that grade."""
    h, low = F(2, 100), F(1, 100)
    u = [h]*K + [h]*K + [low]*(8*K)
    v = [F(19994, 10**6)]*K + [F(19982, 10**6)]*K + [F(10003, 10**6)]*(8*K)
    mass = sum(u)
    assert len(v) == len(u) and sum(v) == mass
    assert min(v[:K]) - max(v[K:]) >= mass / (1000 * len(u))

    def odds(p):
        return p / (1 - p)

    box = F(21, 20)
    # Every high firm outranks every low firm throughout the odds boxes.
    assert odds(h) / box > odds(low) * box
    ratios = [odds(a) / odds(b) for a, b in zip(u, v)]
    assert all(1/box <= z <= box for z in ratios)
    # The event branch minus the non-event branch is log(z) - rho.
    # Use log(z) <= z - 1 here and again to bound the worst label loss.
    assert max(ratios) - 1 <= F(5, 1000)
    bound = sum((1-a)/(1-b) - 1 for a, b in zip(u, v))
    assert bound < 0
    return mass, bound


def frontier(k, edges=None):
    """Compute each turnover by selecting firms, without a rounding formula."""
    if edges is None:
        edges = [(n, d+s*n) for s in reversed(range(k))
                 for n, d in ((11, 27), (5, 12), (8, 19))]
    w = sum(n for n, d in edges)
    m = sum(d for n, d in edges)
    K = 2*w + m
    G = ceil(F(10*(w+m), 9))
    assert w+m <= G <= K
    mass, bound = probability_witness(K)
    scheduled = [F(2)]*K
    high = [F(3)]*G + [F(3, 2)]*(K-G)
    low = [3 + F(d, n) for n, d in edges for _ in range(n)] + [F(2)]*(8*K-w)
    raw = scheduled + high + low
    scale = mass / sum(raw)
    scores = [v * scale for v in raw]
    assert len(scores) == 10*K and sum(scores) == mass
    assert 0 < min(scores) <= max(scores) < 1
    target = (sum(sorted(scores, reverse=True)[:K]) - sum(scores[:K])) / 2
    allowance = sum(v > scheduled[0] for v in high)
    capacity = floor(F(9, 10) * allowance)
    assert target == (w+m)*scale and capacity == w+m

    # The scheduled scores are equal. The best r entrants at cap j come
    # from all high outsiders plus the best j lows. Restore the scheduled
    # firms displaced by lows to obtain an admissible official list.
    def crossing(outsiders):
        gains = sorted((v-scheduled[0] for v in outsiders), reverse=True)
        return next(i for i, total in enumerate(accumulate(gains[:K]), 1)
                    if total*scale >= target)

    low.sort(reverse=True)
    assert crossing(high + low) == w
    y = [crossing(high + low[:j]) for j in range(w+1)]
    # A feasible zero cap gives D=x=0. The largest ceiling is w.
    assert max(y) <= allowance and all(v-j <= capacity for j, v in enumerate(y))
    if not k:
        assert scale == F(321, 57850) and G == 95 and K == 107
    print(f"Design={k or 'clipped'}  firms={len(raw)}  K={K}  G={allowance}  b={capacity}  U={w}")
    if k == 1:
        print("  Mass:", mass, "  Score multiplier:", scale, "  Loss bound:", bound)
        print("  Turnovers:", y)
    return y, edges


def requirements(y, edges):
    """Recover the free menu, then derive every threshold for zero loss."""
    ids = range(len(y))
    menu = []
    for i in ids:
        # Intersect all inequalities y_i + t*i <= y_j + t*j for t >= 0.
        lo = max([F(0)] + [F(y[i]-y[j], j-i) for j in ids if j > i])
        if all(y[i]+lo*i <= y[j]+lo*j for j in range(i)):
            menu.append(i)
    assert menu == list(accumulate((n for n, d in edges), initial=0))
    assert [y[a]-y[c] for a, c in zip(menu, menu[1:])] == [d for n, d in edges]
    slopes = {j: F(y[a]-y[c], c-a) for a, c in zip(menu, menu[1:])
              for j in range(a+1, c)}
    assert all(LOW < t < HIGH for t in slopes.values())
    # For each supported ceiling, compare the free and unrestricted menus
    # at both limits and all free switches. Linearity covers the full band.
    # There is no paid execution list or witness. Apply S62 to each request.
    pooled = {}
    for U in menu:
        free = [i for i in menu if i <= U]
        envelope = {}
        for t in set(slopes.values()) | {LOW, HIGH}:
            envelope[t] = min(y[i]+t*i for i in free)
            assert envelope[t] == min(y[i]+t*i for i in range(U+1))
        need = {j: ceil(max(cost-t*j for t, cost in envelope.items()))
                for j in slopes if j <= U}
        assert all(d == y[j] for j, d in need.items())
        for j, d in need.items():
            pooled[j] = max(pooled.get(j, 0), d)
    # The last pass is the single request U=w. Its requirements alone
    # equal the union of the requirements for all supported ceilings.
    assert need == pooled
    print(f"  Supported ceilings={len(menu)}  single and pooled requirements={len(need)}")
    # Even ignoring edge boundaries, no later point meets a requirement.
    assert all([i for i in ids if i >= j and y[i] >= d] == [j]
               for j, d in need.items())
    if len(edges) == 3:
        print("  Free records:", [(i, y[i]) for i in menu])
        print("  Uncovered thresholds:", sorted(need.items()))
    return need, slopes, menu


def purchases(y, need):
    """Derive price intervals and the first midpoint of each maximal set."""
    ids = range(len(y))
    intervals = {}
    for j, d in need.items():
        # Solve y_i + (i-j)t > d_j-1 for every i and clip to the band.
        lo = max([LOW] + [F(d-1-y[i], i-j) for i in ids if i > j])
        hi = min([HIGH] + [F(y[i]-d+1, j-i) for i in ids if i < j])
        assert lo < hi
        intervals[j] = (lo, hi)
    cuts = sorted({LOW, HIGH} | {t for ends in intervals.values() for t in ends})

    def covered(t):
        value = min(y[i]+t*i for i in ids)
        return frozenset(j for j, d in need.items() if value-t*j > d-1)

    first = {}
    for a, b in zip(cuts, cuts[1:]):
        t = (a+b)/2
        C = covered(t)
        assert C == {j for j, (l, h) in intervals.items() if l < t < h}
        if C:
            first.setdefault(C, t)
    menu = sorted((t, C) for C, t in first.items() if not any(C < D for D in first))
    # No isolated rate purchase at a boundary improves on these choices.
    for t in cuts:
        C = covered(t)
        assert any(C <= D for _, D in menu)
    return menu, intervals


def greedy(jobs, choices, high=False, banned=None):
    """At unit cost a price must save strictly more than one point."""
    remaining, bought = set(jobs), []
    while True:
        i = max((i for i in choices if i != banned),
                key=lambda i: (len(remaining & choices[i]), i if high else -i))
        if len(remaining & choices[i]) <= 1:
            return len(bought) + len(remaining), bought, sorted(remaining)
        remaining -= choices[i]
        bought.append(i)


def shortest_path(menu, slopes):
    """Theorem 17 specialized to singleton point intervals."""
    nodes = [(LOW-1, set())] + menu + [(HIGH+1, set())]
    sink = len(nodes)-1
    labels, paths = [0], [[0]]
    for k, (right, B) in enumerate(nodes[1:], 1):
        candidates = []
        for i, (left, A) in enumerate(nodes[:k]):
            points = sum(left <= rate < right and j not in A and j not in B
                         for j, rate in slopes.items())
            candidates.append((labels[i]+points+(k != sink), paths[i]+[k]))
        value, path = min(candidates)
        labels.append(value)
        paths.append(path)
    return labels, paths[-1]


def verify_support(y, records, need, slopes, k):
    """Credit S65.2 once at no charge, holding the requested lists fixed."""
    unpaid = {}
    for i, (a, c) in enumerate(zip(records, records[1:])):
        for j in range(a+1, c):
            # Extend the adjacent chords beyond their right or left ends.
            bounds = []
            if i > 0:
                p = records[i-1]
                bounds.append(y[a] + F((j-a)*(y[a]-y[p]), a-p))
            if i+2 < len(records):
                q = records[i+2]
                bounds.append(y[c] + F((j-c)*(y[q]-y[c]), q-c))
            lower = ceil(max(bounds))
            assert lower <= y[j]
            if lower < need[j]:
                unpaid[j] = need[j]

    assert set(unpaid) == {24*i+j for i in range(k) for j in (1, 2, 4, 6, 21)}
    menu, _ = purchases(y, unpaid)
    choices = {i: C for i, (_, C) in enumerate(menu, 1)}
    # The maximal sets partition the residual jobs. No purchase can
    # hit two different parts, and one rate per part always suffices.
    assert [p for p, C in menu] == [
        i + p for i in range(k) for p in (F(71, 30), F(89, 36))]
    assert set().union(*choices.values()) == set(unpaid)
    assert sum(map(len, choices.values())) == len(unpaid)
    labels, _ = shortest_path(menu, {j: slopes[j] for j in unpaid})
    low = greedy(unpaid, choices)
    high = greedy(unpaid, choices, high=True)
    assert low[0] == high[0] == labels[-1] == len(menu) == 2*k
    assert all(len(rates) == len(points) == k for _, rates, points in (low, high))
    if k == 1:
        print("  Unpaid with verified support:", sorted(unpaid))
    print(f"  Verified support: requirements={len(unpaid)}  rates={len(menu)}"
          f"  low={low[0]}  high={high[0]}  optimum={labels[-1]}")


def run(k):
    y, edges = frontier(k)
    need, slopes, records = requirements(y, edges)
    assert len(records) == 3*k+1
    menu, intervals = purchases(y, need)
    choices = {i: C for i, (_, C) in enumerate(menu, 1)}
    assert len(need) == 21*k and len(menu) == 4*k
    # A disjoint interval packing is a global lower bound since every
    # point serves only one budget. Check disjointness on every rate set.
    marks = []
    for j in sorted(intervals, key=lambda j: (intervals[j][1], j)):
        if not marks or intervals[marks[-1]][1] <= intervals[j][0]:
            marks.append(j)
    assert all(len(C.intersection(marks)) <= 1 for C in choices.values())
    primary = greedy(need, choices)
    reverse = greedy(need, choices, high=True)
    assert primary[0] > len(marks) and primary[1]
    retry = greedy(need, choices, banned=primary[1][-1])
    retained = min(primary[0], retry[0])
    labels, path = shortest_path(menu, slopes)
    selected = path[1:-1]
    uncovered = set(need).difference(*(choices[i] for i in selected))
    assert len(selected) + len(uncovered) == labels[-1] == len(marks) == 2*k
    assert primary[0] == reverse[0] == retained == 3*k
    assert retry[0] == 3*k+1
    assert [p for p, C in menu] == [
        i + p for i in range(k)
        for p in (F(311, 130), F(289, 120), F(307, 126), F(485, 198))]
    if k == 1:
        assert primary == reverse == (3, [2, 4], [21])
        assert path == [0, 1, 4, 5] and labels == [0, 1, 2, 2, 2, 2]
        for i, (t, C) in enumerate(menu, 1):
            print(f"  Rate {i} = {t}  Uncovered: {sorted(set(need)-C)}")
        print("  Low, high and restart (bill, rates, points):", primary, reverse, retry)
        print("  Packing:", marks, "  Path:", path, "  Labels:", labels)
        bills = [q + len(set(need).difference(*subset)) for q in range(len(menu)+1)
                 for subset in combinations(choices.values(), q)]
        assert min(bills) == labels[-1]
    print(f"  Requirements={len(need)}  rates={len(menu)}  low={primary[0]}"
          f"  high={reverse[0]}  retry={retry[0]}  kept={retained}"
          f"  lower={len(marks)}  optimum={labels[-1]}")
    verify_support(y, records, need, slopes, k)



def clipped():
    """Section S68.8. Change the request pool while holding the firms fixed."""
    y, edges = frontier(0, [(11, 32), (11, 31)])
    assert y[0] == 85 and y[22] == 22
    need, slopes, archive = requirements(y, edges)
    assert archive == [0, 11, 22]
    as_set = set(archive)

    # A line is compulsory exactly when it wins on a nonempty open cell.
    # Check the attaining lines at every intersection, including both limits.
    extra = {}
    for U in range(23):
        ids = list(range(U+1))
        cuts = {F(y[i]-y[j], j-i) for i, j in combinations(ids, 2)}
        cuts = sorted({LOW, HIGH} | {x for x in cuts if LOW < x < HIGH})
        active = set()
        for a, c in zip(cuts, cuts[1:]):
            best = min((y[i]+(a+c)*i/2, i) for i in ids)[1]
            assert all(y[best]+t*best <= y[j]+t*j for j in ids for t in (a, c))
            active.add(best)
        extra[U] = active - as_set
        assert len(extra[U]) <= 2
    assert extra[3] == {3} and extra[18] == {16, 18} and not extra[22]
    # The common request U=22 already requires each interior height exactly.
    # Any additional zero-loss request requires at most that height.
    assert all(y[j] > y[j+1] for j in range(22))
    residual = {j for j in need if all(
        ceil(y[a] + F((j-a)*(y[c]-y[a]), c-a)) < need[j]
        for a, c in zip(archive, archive[1:]) if j < a or j > c)}
    print("Additional execution budgets by ceiling:", extra)
    skips = sorted(need)
    counts, failures, masks = [0, 0, 0], [[], []], set()
    for size in range(3):
        for pair in combinations(skips, size):
            counts[size] += 1
            M = set().union(*(extra[U] for U in pair))
            masks.add(frozenset(M))
            for verified, base in enumerate((set(need), residual)):
                jobs = {j: need[j] for j in sorted(base-M)}
                menu, intervals = purchases(y, jobs)
                sets = {i: C for i, (_, C) in enumerate(menu, 1)}
                # Independent interval rule: buy the last eligible
                # representative for the interval ending first.
                reach = {j: [i for i, C in sets.items() if j in C] for j in jobs}
                chosen, marks = [], []
                for j in sorted(jobs, key=lambda z: reach[z][-1]):
                    assert reach[j] == list(range(reach[j][0], reach[j][-1]+1))
                    if not chosen or chosen[-1] < reach[j][0]:
                        chosen.append(reach[j][-1])
                        marks.append(j)
                assert all(len(C.intersection(marks)) <= 1 for C in sets.values())
                assert set(jobs) == set().union(*(sets[i] for i in chosen))
                low = greedy(jobs, sets)
                high = greedy(jobs, sets, high=True)
                retry = low
                if low[0] > len(marks) and low[1]:
                    retry = greedy(jobs, sets, banned=low[1][-1])
                retained = min(low[0], high[0], retry[0])
                labels, path = shortest_path(menu, {j: slopes[j] for j in jobs})
                assert labels[-1] == len(marks)
                assert labels[-1] == min(
                    q + len(set(jobs).difference(*sub))
                    for q in range(len(menu)+1) for sub in combinations(sets.values(), q))
                if retained > labels[-1]:
                    failures[verified].append(pair)
                    assert len(M) == 3 and retained == 3 and labels[-1] == 2
                if pair == (3, 18):
                    print("Verified status", bool(verified), "M", sorted(M), "residual", sorted(jobs))
                    print("Representatives:", [(str(t), sorted(C)) for t, C in menu])
                    print("Low, high, retry:", low, high, retry, "Labels", labels, "Path", path)
                    assert low == high == (3, [2, 4], [17])
                    assert retry == (4, [2], [1, 2, 17])
                    assert intervals[17][1] < intervals[1][0]
                    assert path == [0, 1, 4, 5] and labels == [0, 1, 2, 2, 2, 2]
                    fee_check(jobs, sets, marks)
    print("Pools by number of extra ceilings:", counts, "Total:", sum(counts),
          "Distinct execution sets:", len(masks))
    print("Misses by disclosure (point, verified):", failures)
    assert counts == [1, 20, 190] and len(masks) == 207
    assert failures == [[(2, 18), (2, 19), (3, 18)]]*2


def fee_check(jobs, sets, marks):
    """Check the open fee regions, breakpoints and both fixed tie rules."""
    n = len(jobs)
    assert [len(C) for C in sets.values()] == [n-4, n-3, n-4, n-4]
    assert [len(C-sets[2]) for C in sets.values()] == [1, 0, 1, 2]
    assert sets[1] | sets[4] == set(jobs)

    def buy(fee, sign, ban=None):
        left, order = set(jobs), []
        while True:
            i = max((i for i in sets if i != ban),
                    key=lambda i: (len(sets[i] & left), sign*i))
            if len(sets[i] & left) <= fee:
                return len(order)*fee + len(left), order
            order.append(i)
            left -= sets[i]

    for z in range(1, 2*n+3):
        fee = F(z, 2)
        # Each purchase serves at most one marked budget.
        lower = len(marks) * min(1, fee)
        cost, order = buy(fee, -1)
        other = buy(fee, 1)[0]
        retry = buy(fee, -1, order[-1])[0] if cost > lower and order else cost
        opt = min(q*fee + len(set(jobs).difference(*sub))
                  for q in range(len(sets)+1) for sub in combinations(sets.values(), q))
        assert opt == min(2*fee, fee+3, n)
        assert lower <= opt
        assert min(cost, other, retry) - opt == (min(fee, 1) if fee < 2 else 0)


if __name__ == "__main__":
    for copies in range(1, 6):
        run(copies)
    clipped()
