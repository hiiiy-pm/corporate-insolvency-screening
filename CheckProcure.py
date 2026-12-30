"""Independently audit local proof costs without using the experiment scripts.

Check every subset of point replies on small primitive edges. On the supplied
curves recover compulsory points directly from the true minimum at zero
allowance, then solve the coverage problem by shortest interval chains.
"""
import csv
from collections import Counter, defaultdict
from fractions import Fraction as F
from functools import lru_cache
from math import gcd
from pathlib import Path

ROOT = Path(__file__).resolve().parent / 'Evidence'
EPS = (0, 1, 10, 25, 50, 100)
INF = 10**6


def read(name):
    with (ROOT / (name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def envelope(lines):
    """Only the lower convex chain can set an active bound."""
    out = []
    for j, r in lines:
        while len(out) > 1:
            (a, b), (c, d) = out[-2:]
            if (r - d) * (c - a) > (d - b) * (j - c):
                break
            out.pop()
        out.append((j, r))
    return out


def reserve(y, u, e, queried, chord):
    """Least paid lists for any query set. Include all legal supplements."""
    w = len(y) - 1
    known = set(queried) | {0, w}
    targets = []
    for j, r in enumerate(y):
        bound = r if chord or j in known else 0
        if bound <= u + j:
            targets.append((j, bound))
    ref = envelope(targets)
    spans = []
    for j in known:
        # More than w approvals is dominated by the free right endpoint.
        yj = y[j]
        i = max(j, yj - u)
        if i > w:
            continue
        lo, hi = 300, 1300
        for a, b in ref:
            delta = e + 190 * (b - yj)
            if a > i:
                if -delta > lo * (a - i):
                    lo = F(-delta, a - i)
            elif a < i:
                if delta < hi * (i - a):
                    hi = F(delta, i - a)
            elif delta < 0:
                hi = 0
            if lo >= hi:
                break
        if lo < hi:
            spans.append((hi, lo, int(0 < j < w)))
    # A path covers a closed interval with strictly increasing right ends.
    dp = {300: 0}
    for hi, lo, fee in sorted(spans):
        pre = min((v for z, v in dp.items() if z >= lo), default=INF)
        dp[hi] = min(dp.get(hi, INF), pre + fee)
    return dp.get(1300, INF)


@lru_cache(None)
def audit(y, u, e):
    w = len(y) - 1
    C = min(300 * i + 190 * v for i, v in enumerate(y) if v <= i + u)
    # At q=0 every optimistic line under C-e needs a point or a price.
    forced = tuple(i for i in range(1, w) if i + u >= 0 and 300 * i < C - e)
    p = len(forced)
    need = reserve(y, u, e, range(1, w), True)
    keep = reserve(y, u, e, forced, False)
    assert need <= keep <= min(p, need + 1)
    first = max(1, -u)
    t = first + p
    assert forced == tuple(range(first, t))
    if keep > need:
        assert t < w and reserve(y, u, e, forced + (t,), False) == need
    return p, need, keep - need


def exhaustive():
    checked = populations = 0
    for w in range(2, 7):
        for m in range(1, 3 * w + 1):
            if gcd(w, m) != 1:
                continue
            y = tuple((m * (w - j) + w - 1) // w for j in range(w + 1))
            for u in range(y[-2] - w + 1, m):
                for e in EPS + (189,):
                    populations += 1
                    p, need, extra = audit(y, u, e)
                    best = [[INF] * w for _ in range(2)]
                    for mask in range(1 << (w - 1)):
                        subset = [j for j in range(1, w) if (mask >> (j - 1)) & 1]
                        n = len(subset)
                        for chord in (False, True):
                            r = reserve(y, u, e, subset, chord)
                            best[chord][n] = min(best[chord][n], r)
                            checked += 1
                    assert best[0] == [INF] * p + [need + extra] + [need] * (w - 1 - p)
                    assert best[1] == [INF] * need + [need] * (w - need)
    print('Small edges:', populations, 'designs,', checked, 'query sets including chord choices.')


def edges():
    cases = {r['key']: r for r in read('Release/tables/Cases')}
    costs = defaultdict(list)
    held = defaultdict(list)
    for r in read('Release/tables/Curves'):
        key = r['key']
        j = int(r['j'])
        assert j == len(costs[key])
        costs[key].append(int(r['moves']))
        if int(r['supported']):
            held[key].append(j)
    # All interior x and all capacities that put first feasibility at x.
    expected = {}
    for key, y in costs.items():
        D = int(cases[key]['D'])
        for a, c in zip(held[key], held[key][1:]):
            for x in range(a + 1, c):
                for b in range(y[x] - x - D, y[x - 1] - x - D + 1):
                    assert (key, b) not in expected
                    expected[key, b] = a, c, x
    total = len(expected)
    hist = defaultdict(Counter)
    for row in read('Limits/procure/Edges'):
        key = row['key']
        b = int(row['b'])
        a, c, x = expected.pop((key, b))
        assert [a, c, x] == [int(row[j]) for j in ('a', 'c', 'x')]
        D, H, B = [int(cases[key][j]) for j in ('D', 'H', 'b')]
        y = tuple(v - costs[key][c] for v in costs[key][a:c+1])
        w = len(y) - 1
        assert all(0 < y[i] * w - (w - i) * y[0] < w for i in range(1, w))
        u = b + D + a - costs[key][c]
        assert u == int(row['u'])
        tags = ['binding', cases[key]['pop']]
        for label, flag in [('band', 85 * (H - D) // 100 <= b <= 95 * (H - D) // 100),
                            ('main', b == B)]:
            assert int(row[label]) == flag
            if flag:
                tags.append(label)
        for e in EPS:
            triple = audit(y, u, e)
            assert triple == tuple(int(row[t + str(e)]) for t in ('checks', 'keep', 'extra'))
            for tag in tags:
                hist[tag, e][triple] += 1
    assert not expected
    documented = defaultdict(Counter)
    for row in read('Limits/procure/Pairs'):
        triple = tuple(int(row[j]) for j in ('checks', 'keep', 'extra'))
        tab = documented[row['design'], int(row['tolerance'])]
        assert triple not in tab
        tab[triple] = int(row['windows'])
    assert documented == hist
    print('Empirical local windows:', total, 'at', len(EPS), 'tolerances.')
    return hist


def audit_costs(hist):
    rates = [F(2)**j for j in range(-2, 5)]
    all_cases = {(tag, e, z, g, h) for tag, e in hist for z in rates
                 for g in (0, 1, 4) for h in (0, 1, 4)}
    count = len(all_cases)
    for row in read('Limits/procure/Costs'):
        tag, e = row['design'], int(row['tolerance'])
        z, g, h = F(row['alpha']), int(row['g']), int(row['h'])
        all_cases.remove((tag, e, z, g, h))
        # Minimize the three routes independently in quarter-point units.
        unit = 4 * (1 + g)
        price = int(4 * z) + 4 * g
        out = Counter()
        for (p, m, more), f in hist[tag, e].items():
            direct = min((n * unit + 4 * h * r, n, r)
                         for n, r in [(p, m + more), (p + more, m)])
            buy = (price + m * (unit + 4 * h), m, m)
            d, v = direct[0], buy[0]
            cost, points, kept = direct if d <= v else buy
            out.update(windows=f, ties=f * (d == v), price_cheaper=f * (v < d),
                       retained=f * kept, points=f * points, points_only=f * d,
                       chord_only=f * v, choose=f * cost, trusted=f * m * (unit + 4 * h))
            if not h:
                done = min(p, price // unit)
                cap = done * unit
                if done < p:
                    cap += price + min(m, p - done) * unit
                assert cost <= cap <= 2 * cost
                out['capped_upper'] += f * cap
        for j in ('windows', 'ties', 'price_cheaper', 'retained', 'points'):
            assert int(row[j]) == out[j]
        for j in ('points_only', 'chord_only', 'choose', 'trusted', 'capped_upper'):
            if j == 'capped_upper' and h:
                assert row[j] == ''
            else:
                assert F(row[j]) == F(out[j], 4)
        delta = F(out['choose'] - out['trusted'], 4 * out['windows'])
        assert abs(F(row['file_break_even']) - delta) <= F(1, 2000000)
    assert not all_cases
    print('Verified local tariff, reply and retention cost rows:', count)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O.')
    exhaustive()
    audit_costs(edges())
