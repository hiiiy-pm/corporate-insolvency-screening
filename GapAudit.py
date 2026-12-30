"""Reproduce the arc differences and threshold experiment in S68.5.

Run python -B GapAudit.py at the package root. Each test fixes the
ordered maximal rate representatives. A rate fee enters optimization,
but is excluded from the arc table used for the differences.
The exhaustive checks are intended for the small menus in this study.
"""
from bisect import bisect_right
from collections import Counter
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import sys

import PrefixAudit as base

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "Evidence" / "Limits"))
from PathAudit import shortest


def differences(y, pending, menu):
    """Return the all-rates point cost and the nonzero interval coefficients."""
    h = len(menu)
    rates = [t for t, _ in menu]
    hit = [set()] + [C for _, C in menu] + [set()]
    by_end = []
    for j in sorted(pending, key=lambda j: pending[j][0]):
        end, a, c, _ = pending[j]
        slope = min(base.HIGH, max(base.LOW, F(y[a]-y[c], c-a)))
        by_end.append((j, end, bisect_right(rates, slope)))
    m = [[0]*(h+2) for _ in range(h+2)]
    for i, k in combinations(range(h+2), 2):
        last = -1
        for j, end, rank in by_end:
            if i <= rank < k and j not in hit[i] and j not in hit[k] and last < j:
                last = end
                m[i][k] += 1
    weights = {}
    for a in range(1, h+1):
        for b in range(a, h+1):
            w = m[a-1][b+1] - m[a][b+1] - m[a-1][b] + m[a][b]
            if w:
                weights[a, b] = w
    return sum(m[i][i+1] for i in range(h+1)), weights


def compare(y, support, pending, fees):
    """Calculate each residual cost independently by reverse point packing."""
    menu, _ = base.price_menu(y, support, pending)
    fixed, w = differences(y, pending, menu)
    ordered = sorted(pending, reverse=True)
    h = len(menu)
    costs = {}
    for size in range(h+1):
        for chosen in combinations(range(1, h+1), size):
            covered = set().union(*(menu[i-1][1] for i in chosen))
            last, count = len(y), 0
            for j in ordered:
                if j not in covered and last > pending[j][0]:
                    last = j
                    count += 1
            assert count == fixed + sum(v for (a, b), v in w.items()
                                        if not any(a <= i <= b for i in chosen))
            costs[chosen] = count
    need = {j: job[1:] for j, job in pending.items()}
    ends = {j: job[0] for j, job in pending.items()}
    choices = [(frozenset(C), t) for t, C in menu]
    minima = {}
    for fee in fees:
        value = min(fee*len(S)+cost for S, cost in costs.items())
        assert shortest(y, need, ends, choices, fee)[0] == value
        minima[fee] = value
    return w, costs, minima


def screens():
    bills, shapes = {}, Counter()
    for key, y, support, u, x, jobs, targets in base.inputs(ROOT):
        for scope in ('all', 'zero', 'positive'):
            if scope != 'all' and not any(bool(loss) == (scope == 'positive')
                                          for loss, _ in jobs.values()):
                continue
            for rule in ('point', 'support'):
                M, pending = base.requirements(y, support, u, x, jobs, targets, scope, rule)
                w, costs, minima = compare(y, support, pending, base.FEES)
                shapes['cases'] += 1
                shapes['nonempty'] += bool(pending)
                shapes['subsets'] += len(costs)
                shapes['negative'] += any(q < 0 for q in w.values())
                for fee, value in minima.items():
                    bills[key, scope, rule, fee] = len(M) + value
    reference = {(row['key'], row['scope'], row['evidence'], int(row['alpha'])):
                 int(row['optimum']) for row in base.read(ROOT, 'Limits/pathaudit/Orders')}
    assert reference == bills and len(bills) == 3192 and not shapes['negative']
    assert shapes == dict(cases=798, nonempty=344, subsets=7584, negative=0)
    print('French audits:', dict(shapes), 'bills:', len(bills))


def prescribed():
    """Vary the two middle thresholds above the credited right endpoint."""
    y = [155-97*j//20 for j in range(21)] + [58-19*j//6 for j in range(1, 7)]
    y += [39-39*j//20 for j in range(1, 21)]
    fees = (1, F(5, 4), F(3, 2), 2, 4)
    total, exceptions = Counter(), set()
    for p in range(y[26]+1, y[22]+1):
        for q in range(y[26]+1, y[23]+1):
            jobs = {10: (0, 20, 107), 22: (20, 26, p),
                    23: (20, 26, q), 36: (26, 46, 20)}
            pending = {j: (max(i for i in range(j, c) if y[i] >= d), a, c, d)
                       for j, (a, c, d) in jobs.items()}
            w, costs, best = compare(y, [0, 20, 26, 46], pending, fees)
            neg = any(val < 0 for val in w.values())
            total['cases'] += 1
            total['negative'] += neg
            if neg:
                exceptions.add((p, q))
            assert all(b-a >= 2 for (a, b), v in w.items() if v < 0)
            total['subsets'] += len(costs)
            fee = F(5, 4)
            solo = min(cost+fee for S, cost in costs.items() if len(S) == 1)
            barrier = solo > costs[()] > best[fee]
            total['joint_only'] += barrier
            assert not barrier or neg
            if (p, q) == (49, 45):
                assert [costs[S] for S in ((), (1,), (3,), (1, 3))] == [3, 2, 2, 0]
                assert w[1, 3] == -1 and barrier
                assert all(best[a] == min(3, 2*a) for a in fees)
                print('Prescribed (49,45):', w, costs, best)
    assert exceptions == {(48, 45), (49, 45)}
    assert total == dict(cases=130, negative=2, subsets=808, joint_only=2)
    print('Negative differences at thresholds:', sorted(exceptions))
    print('Prescribed grid:', dict(total))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    prescribed()
    screens()
