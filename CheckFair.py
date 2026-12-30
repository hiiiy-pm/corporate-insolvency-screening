"""Verify S50 without importing any of the experiment code.

The offline test builds interval packing certificates against every claimed
bill. It also checks the fitted choices against early rows, the per-date
contrasts, and independently replays price decisions on audit subsamples.
"""
from bisect import bisect_right, insort
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path
from functools import lru_cache
import csv

ROOT = Path(__file__).resolve().parent / 'Evidence' / 'Limits'
ARMS = ['First', 'Left', 'Hull', 'Scan', 'Sweep', 'Tariff', 'Guard', 'Minimax']
RATES = [.25, .5, 1, 2, 4, 8, 16]
FIT = {'Adaptive': 5, 'Six': 6, 'Eight': 8, 'Pattern': 5, 'Pattern6': 6, 'Pattern8': 8}


def rows(name):
    with (ROOT/(name+'.csv')).open(newline='', encoding='utf-8-sig') as f:
        yield from csv.DictReader(f)


def identifier(r):
    return r['key'], int(r['start']), int(r['caps']), r['pattern']


def lower_bounds(y, step):
    # Price intervals from all pairwise inequalities. A point is compulsory
    # for an empty cell. For the rest, pack intervals of depth <= a.
    mandatory, intervals = 0, []
    for j in range(1, len(y)-1):
        witness = j % step != 0 and y[j-1] != y[j]
        if not witness and y[j] == y[-1]:
            continue
        cutoff = y[j] if witness else y[j]-1
        x, t, z, d = 0, 1, y[0]-cutoff, j
        for h in range(1, j):
            if (y[h]-cutoff)*d < z*(j-h):
                z, d = y[h]-cutoff, j-h
        for h in range(j+1, len(y)):
            if (cutoff-y[h])*t > x*(h-j):
                x, t = cutoff-y[h], h-j
        if x*d < z*t:
            intervals.append((F(x, t), F(z, d)))
        else:
            mandatory += 1
    intervals.sort()
    prices = []
    for rate in RATES:
        live, depth, size = [], max(rate, 1), 0
        for x, z in intervals:
            del live[:bisect_right(live, x)]
            insort(live, z)
            if len(live) > depth:
                live.pop()
            else:
                size += 1
        prices.append(mandatory+min(rate, 1)*size)
    return prices


def block(m, a, first):
    # Enumerate actual costs for every possible first low for each fixed
    # switch, optimizing the worst ratio. First low m+1 means all highs.
    def counts(k, s):
        if not k or s < k:
            return min(m, s), 0
        if s >= a:
            return k, 1
        return min(a-1, s+1), 0

    def ratio(k):
        costs = [counts(k, s) for s in range(1, m+2)]
        return max(F(p+a*q, min(s, m, a)) for s, (p, q) in enumerate(costs, 1))

    choice = min(range(a if m > a else 1), key=ratio)
    return counts(choice, first)


@lru_cache(maxsize=512)
def offer(u, open_set):
    intervals = []
    for i in open_set:
        h = u[i]-1
        x, d, v, b = 0, 1, u[0]-h, i
        for j in range(1, i):
            if (u[j]-h)*b < v*(i-j):
                v, b = u[j]-h, i-j
        for j in range(i+1, len(u)):
            if (h-u[j])*d > x*(j-i):
                x, d = h-u[j], j-i
        if x*b < v*d:
            intervals.append((F(x, d), F(v, b)))
    price, score = None, 0
    cuts = sorted(set(sum(intervals, ())))
    starts, ends = (sorted(v[i] for v in intervals) for i in (0, 1))
    for x, z in zip(cuts, cuts[1:]):
        cover = bisect_right(starts, x)-bisect_right(ends, x)
        if cover > score:
            score, price = cover, (x+z)/2
    return score, price


def replay(y, step, a, name):
    # Direct pairwise comparisons against every incumbent at every step.
    u = [y[i-i%step] for i in range(len(y))]
    u[-1] = y[-1]
    l = [y[0]] + [y[-1]]*(len(y)-1)
    p = q = 0
    while u != l:
        open_set = [i for i in range(len(y)) if u[i] > l[i]]
        first, last = open_set[0], open_set[-1]
        tail = u[-1]
        if (name == 'Minimax' and a > 1 and last-first+1 == len(open_set)
                and all(u[i] == tail+1 and l[i] == tail for i in open_set)
                and all(v == tail for v in u[last+1:])):
            n, r = block(len(open_set), a, 1+sum(y[i] > tail for i in open_set))
            return p+n, q+r
        guard = (name == 'Guard' and a > 1 and
                 max(u[i] for i in open_set) == min(l[i] for i in open_set)+1)
        if not guard and len(open_set) > a and (len(open_set) > 1 or name == 'Solo'):
            score, price = offer(tuple(u), tuple(open_set))
            if score <= a:
                price = None
        else:
            price = None
        if price is None:
            p += 1
            i = first
            l[i] = y[i]
        else:
            q += 1
            b, d = price.numerator, price.denominator
            value, i = min((d*r+b*k, k) for k, r in enumerate(y))
            for j in range(len(y)):
                l[j] = max(l[j], -((b*j-value)//d))
        for j in range(i, len(y)):
            u[j] = min(u[j], y[i])
        assert p+q <= len(y)
    assert u == y
    return p, q


def calls(r, name):
    return int(r[name+'_points']), int(r[name+'_prices'])


def cost(r, name):
    p, q = calls(r, name)
    return p+float(r['tariff'])*q


def verify():
    ds = {r['key']: int(r['D']) for r in rows('../Release/tables/Cases')}
    ys = defaultdict(list)
    for z in rows('../Release/tables/Curves'):
        ys[z['key']].append(int(z['moves']))
    old = {identifier(z): z for z in rows('access/Starts') if z['pattern'] in ('full', 'h4', 'ends')}
    windows = defaultdict(dict)
    for r in rows('fair/Windows'):
        key, start, n, pattern = k = identifier(r)
        a = float(r['tariff'])
        assert a not in windows[k]
        assert all(r[h] == v for h, v in old[k].items())
        windows[k][a] = r
    assert len(windows) == 4014 and windows.keys() == old.keys()
    tests = defaultdict(list)
    train = defaultdict(Counter)
    checks = 0
    for serial, ((k, start, n, pattern), group) in enumerate(windows.items()):
        offset = start-ds[k]
        y = ys[k][offset:offset+n]
        h = {'full': 1, 'h4': 4, 'ends': n}[pattern]
        assert len(group) == 7
        for a, dual in zip(RATES, lower_bounds(y, h)):
            r = group[a]
            assert dual == cost(r, 'Offline')
            if serial % 43 == 0 or (r['active'] == '1' and n <= 8):
                for arm in ('Tariff', 'Solo', 'Minimax', 'Guard'):
                    assert calls(r, arm) == replay(y, h, a, arm)
                    checks += 1
            if r['active'] == '0':
                continue
            if r['split'] == 'early':
                for feat in ((), (r['short'], r['steep'])):
                    for name in ARMS:
                        train[a, pattern, feat][name] += cost(r, name)
            else:
                tests[a].append(r)
    for a, test in tests.items():
        assert len(test) == 832
        for r in test:
            p = r['pattern']
            for name, length in FIT.items():
                feat = () if name.startswith('Pattern') else (r['short'], r['steep'])
                cell = train.get((a, p, feat), train[a, p, ()])
                pick = min(ARMS[:length], key=cell.get)
                assert r[name+'_choice'] == pick and calls(r, name) == calls(r, pick)
            assert cost(r, 'Trace8') == min(cost(r, t) for t in ARMS)
            assert calls(r, 'Selected') == calls(r, r['selected'])
    for z in rows('fair/Summary'):
        test = tests[float(z['tariff'])]
        name = z['arm']
        assert float(z['cost']) == sum(cost(r, name) for r in test)
        assert float(z['optimum']) == sum(cost(r, 'Offline') for r in test)
        assert int(z['exact']) == sum(cost(r, name) == cost(r, 'Offline') for r in test)
        assert int(z['reply_bytes']) == sum(sum(calls(r, name))*(8+4*int(r['slots'])) for r in test)
        assert [int(z[t]) for t in ('points', 'prices')] == list(map(sum, zip(*(calls(r, name) for r in test))))
    for z in rows('fair/Pairs'):
        test = tests[float(z['tariff'])]
        diff = [cost(r, z['arm'])-cost(r, z['other']) for r in test if z['date'] in ('all', r['date'])]
        assert [float(z[t]) for t in ('n','win','tie','loss','total','smallest','largest')] == [
            len(diff), sum(x < 0 for x in diff), diff.count(0), sum(x > 0 for x in diff),
            sum(diff), min(diff), max(diff)]
    print('Verified 28,098 offline bills by dual packing, all selector test totals,')
    print('date contrasts and', checks, 'independent policy runs.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    verify()

