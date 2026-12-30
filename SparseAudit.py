"""One-dimensional evidence orders for nonconsecutive requests (S68.5).

Run python -B SparseAudit.py in the replication package. The French replay
uses the grouped requirements of PrefixAudit. The constructed pools start
from weighted entrant gains and use the probability check in EmbeddedAudit.
Costs are compared with exhaustive rate subsets before reading stored bills.
"""

from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import accumulate, combinations
from math import ceil
from pathlib import Path

import PrefixAudit as grouped
from EmbeddedAudit import probability_witness
from PrefixAudit import HIGH, LOW


def population(edges, G):
    """Build the S68.7 two-grade population at 90 percent capacity."""
    width = sum(w for w, m in edges)
    target = width + sum(m for w, m in edges)
    K = target + width
    mass, _ = probability_witness(K)
    assert target <= G <= K
    highs = [F(1)] * G + [F(-1, 2)] * (K - G)
    lows = [1 + F(m, w) for w, m in edges for _ in range(w)]
    assert lows == sorted(lows, reverse=True) and min(lows) > 1
    gains = sorted(highs + lows + [F(0)] * (9 * K - width), reverse=True)
    scale = mass / (20 * K + sum(gains))
    assert 0 < scale * (2 + min(gains)) <= scale * (2 + max(gains)) < 1
    assert len(gains) == 10 * K and scale * (20 * K + sum(gains)) == mass
    assert sum(gains[:K]) == 2 * target and sum(gains[:width]) == target
    y = []
    for j in range(width + 1):
        increments = sorted(highs + lows[:j], reverse=True)[:K]
        y.append(next(k for k, value in enumerate(accumulate(increments), 1)
                      if value >= target))
    assert all(i > j for i, j in zip(y, y[1:]))
    assert y[0] == target and y[-1] == width
    b = 9 * G // 10
    x = next(i for i, value in enumerate(y) if value <= b + i)
    support = grouped.hull(y)
    assert support == list(accumulate((w for w, m in edges), initial=0))
    return y, b, x, support


def request(y, b, x, support, U):
    """Certify zero regret on the continuous band before pooling records."""
    ids = range(x, U + 1)
    # Even a paid supplement from below x uses at least x approvals.
    # In these designs the list at x strictly dominates every such supplement.
    for i in range(x):
        first = max(i, y[i] - b)
        assert first > U or (first >= x and y[i] > y[x])
    cuts = {F(y[i] - y[j], j - i) for i, j in combinations(ids, 2)}
    cuts = sorted({LOW, HIGH} | {t for t in cuts if LOW < t < HIGH})
    active = set()
    for left, right in zip(cuts, cuts[1:]):
        mid = (left + right) / 2
        i = min(ids, key=lambda j: y[j] + mid * j)
        assert all(i == j or y[i] + mid * i < y[j] + mid * j for j in ids)
        active.add(i)
        assert all(y[i] + t * i <= y[j] + t * j for t in (left, right) for j in ids)
    fixed = active.difference(support)
    assert len(fixed) <= 2 and x in active
    V = {t: min(y[i] + t * i for i in active) for t in cuts}
    d = {j: b + j + 1 for j in range(x)}
    d.update({j: ceil(max(v - t * j for t, v in V.items())) for j in ids})
    assert all(d[j] <= y[j] for j in d)
    # Each paid or free rival line lies above the submitted envelope at
    # both ends of every linear piece, so no rival can improve on zero.
    certified = {j: y[j] if j in fixed or j in support else d[j] for j in d}
    assert all(certified[j] > b + j for j in range(x))
    assert all(certified[j] >= y[x] for j in range(x))
    assert all(certified[j] + t * j >= v for j in ids for t, v in V.items())
    return fixed, d


def residual(y, support, fixed, demand, evidence):
    """Credit all allowed free transfers and S65.2 extensions once."""
    assert evidence in ('point', 'support')
    pending = {}
    for a, c in zip(support, support[1:]):
        for j in range(a + 1, c):
            if j not in demand or j in fixed:
                continue
            d = demand[j]
            paid = max(y[i] for i in set(support) | fixed if j <= i <= c)
            if evidence == 'support':
                for p, q in zip(support, support[1:]):
                    if j < p or q < j:
                        extension = y[p] + F((j - p) * (y[q] - y[p]), q - p)
                        paid = max(paid, ceil(extension))
            assert paid <= y[j]
            if paid < d:
                end = max(i for i in range(j, c) if y[i] >= d)
                pending[j] = end, a, c, d
    return pending


def mark(points, pending):
    """Choose the largest remaining left endpoint on one edge at a time."""
    last = None
    for j in sorted(points, reverse=True):
        if last is None or pending[j][0] < last:
            last = j
            yield j


def reduce_to_penalties(y, x, pending, menu):
    """Return unit penalties on representative indices 1,...,h.

    An empty interval (1,0) incurs a constant cost. On an in-band edge
    check the dominance condition for each deleted group. On exterior
    edges use point-cost differences from the nearer end of the band.
    """
    blocks = defaultdict(list)
    spans = {}
    hits = [cover for t, cover in menu]
    h = len(hits)
    for j, (end, a, c, d) in pending.items():
        assert a < j <= end < c and y[end] >= d > y[end + 1]
        blocks[a, c].append(j)
        idx = [k for k, cover in enumerate(hits, 1) if j in cover]
        spans[j] = (idx[0], idx[-1]) if idx else (1, 0)
        assert idx == list(range(spans[j][0], spans[j][1] + 1))
    penalties = []
    for (a, c), jobs in blocks.items():
        slope = F(y[a] - y[c], c - a)
        if LOW <= slope <= HIGH:
            assert all(pending[j][3] >= y[j] - 1 for j in jobs if j >= x)
            last = None
            for j in sorted(jobs, reverse=True):
                if last is None or pending[j][0] < last:
                    last = j
                    penalties.append(spans[j])
                else:
                    assert pending[j][3] - pending[last][3] <= LOW * (last - j)
                    assert all(last not in cover or j in cover for cover in hits)
            continue

        prefix = slope < LOW
        covers = hits if prefix else hits[::-1]
        costs = []
        for cover in covers + [set()]:
            remaining = [j for j in jobs if j not in cover]
            costs.append(len(list(mark(remaining, pending))))
        assert all(r == 0 or (l == 1 if prefix else r == h)
                   for l, r in (spans[j] for j in jobs))
        penalties.extend([(1, 0)] * costs[0])
        for k, (old, new) in enumerate(zip(costs, costs[1:]), 1):
            assert new >= old
            penalties.extend([(1, k) if prefix else (h + 1 - k, h)] * (new - old))
    return penalties


def order(penalties, fee):
    """Skip a missed interval for one unit or buy its last representative."""
    states = {0: (0, ())}
    for left, right in sorted(penalties, key=lambda span: span[1]):
        choices = {}
        for k, (bill, paid) in states.items():
            skip = (bill + int(k < left), paid)
            choices[k] = min(choices.get(k, skip), skip)
            if right and k < left:
                buy = bill + fee, paid + (right,)
                choices[right] = min(choices.get(right, buy), buy)
        states = choices
    return min(states.values())


def verify(y, x, Q, menu, fees, stats):
    """Compare the transformed charge with point orders for every rate subset."""
    penalties = reduce_to_penalties(y, x, Q, menu)
    proposed = {fee: order(penalties, fee) for fee in fees}
    by_end = sorted(Q, key=lambda j: Q[j][0])
    h = len(menu)
    actual = {}
    for k in range(h + 1):
        for subset in combinations(range(1, h + 1), k):
            covered = set().union(*(menu[i - 1][1] for i in subset))
            points = grouped.buy_points(by_end, Q, covered)
            missed = sum(not any(l <= i <= r for i in subset) for l, r in penalties)
            assert len(points) == missed
            actual[subset] = len(points)
    for fee, (bill, paid) in proposed.items():
        hit = set().union(*(menu[i - 1][1] for i in paid))
        bought = list(mark(set(Q) - hit, Q))
        assert all(j in hit or any(j <= i <= Q[j][0] for i in bought) for j in Q)
        assert len(bought) == actual[paid]
        assert bill == fee * len(paid) + len(bought)
        assert bill == min(fee * len(s) + n for s, n in actual.items())
    stats.update(profiles=1, requirements=len(Q), penalties=len(penalties),
                 subsets=len(actual), bills=len(fees))
    return {fee: cost for fee, (cost, paid) in proposed.items()}


def french(root):
    """Keep the three empirical scopes separate even when their orders coincide."""
    stats = Counter()
    bills = {}
    for key, y, support, u, x, jobs, targets in grouped.inputs(root):
        for scope in ('all', 'zero', 'positive'):
            if scope != 'all' and not any(bool(r) == (scope == 'positive')
                                          for r, _ in jobs.values()):
                continue
            for rule in ('point', 'support'):
                fixed, Q = grouped.requirements(y, support, u, x, jobs, targets, scope, rule)
                menu, _ = grouped.price_menu(y, support, Q)
                costs = verify(y, x, Q, menu, grouped.FEES, stats)
                for fee, cost in costs.items():
                    bills[key, scope, rule, fee] = len(fixed) + cost
    assert len(bills) == 3192
    for row in grouped.read(root, 'Limits/pathaudit/Orders'):
        key = row['key'], row['scope'], row['evidence'], int(row['alpha'])
        assert bills.pop(key) == int(row['optimum'])
    assert not bills
    print('French audits:', dict(stats))


def pooled(y, b, x, support, requests, fees, stats):
    fixed = set()
    demand = {}
    for execution, bounds in requests:
        fixed.update(execution)
        for j, d in bounds.items():
            demand[j] = max(demand.get(j, d), d)
    for rule in ('point', 'support'):
        Q = residual(y, support, fixed, demand, rule)
        menu, _ = grouped.price_menu(y, support, Q)
        costs = verify(y, x, Q, menu, fees, stats)
        yield fixed, Q, menu, {fee: len(fixed) + value for fee, value in costs.items()}


def clipped():
    """S68.8. Keep ceiling 22 and add up to two unsupported ceilings."""
    y, b, x, support = population([(11, 32), (11, 31)], 95)
    assert (b, x, support) == (85, 0, [0, 11, 22])
    extra = sorted(set(range(len(y))) - set(support))
    records = {i: request(y, b, x, support, i) for i in extra + [22]}
    stats, masks = Counter(), set()
    for size in range(3):
        for added in combinations(extra, size):
            requests = [records[i] for i in added + (22,)]
            for fixed, Q, menu, costs in pooled(y, b, x, support, requests, [1], stats):
                masks.add(frozenset(fixed))
                if added == (3, 18):
                    assert fixed == {3, 16, 18} and costs == {1: 5}
    assert len(masks) == 207 and stats['profiles'] == 422
    print('1,070 firms, 211 request pools, two disclosure rules:', dict(stats))


def overlap():
    """Nonconsecutive zero-loss requests with overlapping in-band points."""
    y, b, x, support = population([(5, 14), (19, 33)], 71)
    assert (b, x, support) == (63, 3, [0, 5, 24])
    requests = [request(y, b, x, support, i) for i in (3, 24)]
    fees = [F(1, 2), 1, 2, F(5, 2), 3, 18, 19]
    stats = Counter()
    for fixed, Q, menu, costs in pooled(y, b, x, support, requests, fees, stats):
        assert fixed == {3} and len(Q) == 21 and len(menu) == 3
        assert Q[1] == (2, 0, 5, 65) and Q[2] == (2, 0, 5, 66)
        assert Q[4] == (4, 0, 5, 60)
        assert all(Q[j][0] == j for j in Q if j != 1)
        assert len(reduce_to_penalties(y, x, Q, menu)) == 20
        assert 1 in menu[1][1] and menu[1][1] - {1} < menu[0][1]
        assert [len(cover) for _, cover in menu] == [18, 15, 3]
        assert menu[0][1] == set(range(6, 24)) and menu[2][1] == {1, 2, 4}
        assert costs == {a: 1 + min(18, a) + min(2, a) for a in fees}
        assert 1 + min(3 * len(s) + len(set(Q).difference(*s))
                       for k in range(4)
                       for s in combinations([c for t, c in menu], k)) == 7
    print('950 firms, ceilings 3 and 24, two disclosure rules:', dict(stats))
    print('Fee 3 including the compulsory record: shared 6, separate 7.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled.')
    overlap()
    clipped()
    french(Path(__file__).resolve().parent)
