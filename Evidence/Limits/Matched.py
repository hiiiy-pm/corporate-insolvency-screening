"""Matched forward policies and a reverse-proof threshold policy.

Run after Guard.py. Costs are query units. Each policy receives the same
starting state and coverage prefix, then its own replies. No computed
threshold, oracle optimum or hindsight estimate enters the controller.
Reverse transfer is enabled only after the shared prefix, on the open
unit block; it is a different proof protocol.
"""
from collections import defaultdict
from fractions import Fraction as Q
from functools import lru_cache
from itertools import accumulate
from pathlib import Path

import numpy as np

import Guard
import Tariff
from Charges import read
from Model import save

out = Path(__file__).resolve().parent / "matched"


def capacity(g):
    """g denotes twice the proposed ratio, for alpha >= 2."""
    d = g // 2
    return 2 + (1 << g) - (2 << (g-d))


@lru_cache(None)
def reverse_bound(m, a):
    g = 2
    while g < min(2*a, a+2) and m+1 > capacity(g):
        g += 1
    return Q(g, 2)


def game(a):
    """Independent exact decision tree search, with doubled ratios.

    State size n is the number of possible thresholds. Class e is 0 for
    an interior interval, 1 for an interval touching the left end (reflect
    if needed), 2 for the root. d counts points paid. All nontrivial splits
    and terminal price purchases are considered, with no Kraft constraint.
    """
    @lru_cache(None)
    def solve(n, e, d):
        multiplier = 2 if e or a == 1 else 1
        if n == 1:
            return d*multiplier
        value = (d+a)*multiplier
        for j in range(1, n):
            left = solve(j, int(e > 0), d+1)
            if left >= value:
                continue
            right = solve(n-j, int(e == 2), d+1)
            value = min(value, max(left, right))
        return value
    return solve


def reverse_request(m, a, lo, hi, d):
    """Choose a test for surviving thresholds lo,...,hi, or a price.

    Use an ordered binary code where possible; split close to the middle
    subject to the capacity of each child. Otherwise test endpoints before
    buying. Returning None requests the terminating price.
    """
    g = int(2*reverse_bound(m, a))
    if a == 1 or (m+1 > capacity(g) and g >= 2*a):
        return None
    if m+1 > capacity(g):
        assert g >= a+2
        if lo == 1:
            return 1
        if hi == m+1:
            return m
        assert d == 2
        return None
    child = 1 << (g-d-1)
    reserved = (1 << (g-g//2)) - 1
    left = child - reserved*int(lo == 1)
    right = child - reserved*int(hi == m+1)
    n = hi-lo+1
    assert min(left, right) > 0 and n <= left+right
    return lo-1 + max(n-right, min(left, n//2))


def reverse_run(m, a, ask):
    lo, hi, d = 1, m+1, 0
    while lo < hi:
        i = reverse_request(m, a, lo, hi, d)
        if i is None:
            ask(None)
            return d+a
        assert lo <= i < hi
        if ask(i):
            lo = i+1
        else:
            hi = i
        d += 1
    return d


def verify_reverse():
    checks = []
    for a in Tariff.charges:
        solve = game(a)
        for m in (*range(1, 33), 64, 128):
            bound = reverse_bound(m, a)
            dp = Q(solve(m+1, 2, 0), 2)
            costs, ratios = [], []
            for s in range(1, m+2):
                y = (1,)*s+(0,)*(m+2-s)
                u, l = [1]*(m+1)+[0], [1]+[0]*(m+1)
                def ask(i):
                    return update(u, l, Tariff.service(y), i, True)
                cost = reverse_run(m, a, ask)
                assert tuple(u) == y == tuple(l)
                costs.append(cost)
                ratios.append(Q(cost, min(a, 1 + (1 < s <= m))))
            assert dp == bound == max(ratios)
            checks.append(dict(m=m, alpha=a, formula=bound, dp=dp,
                               replay=max(ratios), thresholds=m+1,
                               worst_cost=max(costs), left_cost=costs[0],
                               right_cost=costs[-1]))
        solve.cache_clear()
    save(out/'Reverse.csv', checks)
    print('Reverse checks:', len(checks), sum(r['thresholds'] for r in checks), flush=True)


def update(u, l, reply, i, back=False, price=None):
    """One local query, including the optional reverse closure."""
    if i is None:
        t = price if price is not None else Q(1, len(u))
        j, v = reply(None, t)
        b, c = t.numerator, t.denominator
        h = c*v+b*j
        l[:] = [max(x, (h-b*k+c-1)//c) for k, x in enumerate(l)]
    else:
        j, v = reply(i, None)
        assert i == j
        l[i] = v
    u[j] = v
    u[:] = accumulate(u, min)
    if back:
        l[:] = list(accumulate(reversed(l), max))[::-1]
    return v > u[-1]


@lru_cache(None)
def distances(n):
    ii = np.arange(n, dtype=np.int64)
    diff = ii[:, None] - ii[None, :]
    return np.maximum(1, np.abs(diff)), diff > 0, diff < 0


@lru_cache(256)
def endpoints(u):
    """Exact integer ordering of all price endpoints for longer windows.

    Distinct fractions with denominators at most n-1 differ by at least
    1/(n-1)^2. Ranking by floor(n^2 * endpoint) is therefore injective.
    Retain the true rational endpoints for constructing the reply price.
    """
    n = len(u)
    assert n < 1000 and 0 <= u[-1] <= u[0] < 10**9
    v = np.asarray(u, dtype=np.int64)
    gap = v[:, None] - v[None, :]
    dx, before, after = distances(n)
    slope = ((gap-1)*(n*n)) // dx
    lower = np.where(after, slope, 0).argmax(axis=1)
    upper = np.where(before, slope, -10**18).argmax(axis=1)
    ans = []
    for i, (j, k) in enumerate(zip(lower.tolist(), upper.tolist())):
        a, b = (u[i]-1-u[j], j-i) if j > i and u[i]-1 > u[j] else (0, 1)
        c, d = (u[k]+1-u[i], i-k) if i else (0, 1)
        ans.append((a*n*n//b, c*n*n//d, (a, b), (c, d)))
    return ans


@lru_cache(65536)
def offer(u, active):
    if len(u) <= 33:
        return Tariff.offer(u, active)
    bounds = endpoints(u)
    events = defaultdict(int)
    exact = {}
    for i in active:
        a, b, l, r = bounds[i]
        if a < b:
            events[a] += 1
            events[b] -= 1
            exact[a], exact[b] = l, r
    cuts = sorted(events)
    peak = count = 0
    price = None
    for a, b in zip(cuts, cuts[1:]):
        count += events[a]
        if count > peak:
            peak = count
            price = (Q(*exact[a])+Q(*exact[b]))/2
    return peak, price


def prefix(hi, lo, a, reply):
    u, l = list(hi), list(lo)
    p = q = 0
    while u != l:
        active = tuple(i for i, v in enumerate(u) if v > l[i])
        if a > 1 and Guard.block(u, l, active):
            return u, l, p, q, active[0], len(active)
        gain, t = (0, None) if len(active) <= a else offer(tuple(u), active)
        if gain > a:
            update(u, l, reply, None, price=t)
            q += 1
        else:
            update(u, l, reply, active[0])
            p += 1
        assert p+q <= len(u)
    return u, l, p, q, 0, 0


def finish(hi, lo, a, h, m, rule, reply):
    u, l = hi[:], lo[:]
    p = q = 0

    def ask(i):
        nonlocal p, q
        if i is None:
            q += 1
        else:
            p += 1
        return update(u, l, reply, None if i is None else h+i-1, rule == 'reverse')

    if rule == 'reverse':
        assert reverse_run(m, a, ask) == p+a*q
    elif rule == 'coverage' and m > a:
        gain, t = offer(tuple(u), tuple(range(h, h+m)))
        assert gain == m
        update(u, l, reply, None, price=t)
        q = 1
    else:
        k = Guard.strategy(m, a)[1] if rule == 'block' else 0
        if k and all(ask(i) for i in range(1, k)):
            if ask(a-1):
                ask(None)
        while u != l:
            ask(1+next(i for i in range(h, h+m) if u[i] > l[i])-h)
    assert l == u
    return tuple(u), p, q


def pair(y, hi, lo, a):
    """Replay all branches before using the hidden threshold for scoring."""
    u, l, p, q, h, m = prefix(hi, lo, a, Tariff.service(y))
    row = dict(alpha=a, prefix_points=p, prefix_prices=q, prefix=p+a*q,
               m=m, k=0, first_low='', forward_opt='', reverse_opt='',
               plan_skip=0, reached_skip=0, sequential=0, bought=0)
    for name in ('coverage', 'scan', 'block', 'reverse'):
        if m:
            cert, ps, qs = finish(u, l, a, h, m, name, Tariff.service(y))
            assert y == cert
        else:
            assert y == tuple(u) == tuple(l)
            ps = qs = 0
        row[name] = p+ps+a*(q+qs)
        row[name+'_res'] = ps+a*qs
        if name == 'block':
            row['bought'] = qs
    if m:
        s = 1+next((i for i, v in enumerate(y[h:h+m]) if v == y[-1]), m)
        bound, k = Guard.strategy(m, a)
        row.update(k=k, first_low=s, forward_opt=min(m, s, a),
                   reverse_opt=min(a, 1+int(1 < s <= m)),
                   plan_skip=int(0 < k < a-1),
                   reached_skip=int(0 < k < a-1 and s >= k),
                   sequential=int(k > 0 and k == a-1))
        assert row['scan_res'] == min(m, s)
        assert row['coverage_res'] == (a if m > a else min(m, s))
        assert row['bought'] == int(k > 0 and s >= a)
        assert 1 <= Q(row['block_res'], row['forward_opt']) <= bound
        assert 1 <= Q(row['reverse_res'], row['reverse_opt']) <= reverse_bound(m, a)
    row.update(win=int(row['block'] < row['scan']),
               tie=int(row['block'] == row['scan']),
               loss=int(row['block'] > row['scan']))
    return row


def summary(rows):
    active = [r for r in rows if r['prefix'] or r['m']]
    entered = [r for r in active if r['m']]
    picked = [r for r in entered if r['k']]
    outrow = dict(active=len(active), entries=len(entered),
                  eligible=sum(r['m'] > r['alpha'] for r in entered),
                  positive_k=len(picked))
    for name in ('plan_skip', 'reached_skip', 'sequential', 'bought',
                 'win', 'tie', 'loss', 'coverage', 'scan', 'block', 'reverse'):
        outrow[name] = sum(r[name] for r in active)
    outrow['block_minus_scan'] = outrow['block'] - outrow['scan']
    for name in ('forward_opt', 'reverse_opt', 'coverage_res', 'scan_res', 'block_res', 'reverse_res'):
        outrow[name] = sum(r[name] for r in entered)
    for name in ('coverage', 'scan', 'block', 'reverse'):
        den = 'reverse_opt' if name == 'reverse' else 'forward_opt'
        outrow[name+'_worst'] = max((Q(r[name+'_res'], r[den]) for r in entered), default='')
    return outrow


def replay():
    arrays = defaultdict(list)
    for r in read('joint/Bounds.csv'):
        arr = arrays[Tariff.identity(r)]
        assert len(arr) == int(r['i'])
        arr.append(tuple(int(r[f]) for f in ('r', 'U', 'L')))
    rows = []
    strata = defaultdict(list)
    for z in read('guard/Windows.csv'):
        if int(z['ideal']) == 0:
            continue
        pop, key, seed = ident = Tariff.identity(z)
        y, u, l = zip(*arrays[ident])
        r = dict(pop=pop, key=key, seed=seed, ideal=int(z['ideal']),
                 **pair(y, u, l, int(z['alpha'])))
        assert r['coverage'] == int(z['tariff'])
        assert r['block'] == int(z['minimax'])
        assert r['m'] == int(z['minimax_entry']) and r['k'] == int(z['k'])
        assert r['scan'] >= r['ideal']
        rows.append(r)
        strata[pop, seed, r['alpha']].append(r)
    assert len(rows) == 4080
    save(out/'Pairs.csv', rows)
    save(out/'Strata.csv', [dict(pop=p, seed=s, alpha=a, **summary(group))
                             for (p, s, a), group in sorted(strata.items())])
    totals = []
    for a in (*Tariff.charges, 'all'):
        group = [r for r in rows if a == 'all' or r['alpha'] == a]
        for name, sample in (
            ('all', group), ('eligible', [r for r in group if r['m'] > r['alpha']]),
            ('positive_k', [r for r in group if r['k']]),
            ('planned', [r for r in group if r['plan_skip']]),
            ('jump', [r for r in group if r['reached_skip']]),
            ('sequential', [r for r in group if r['sequential']])):
            vals = dict(alpha=a, subset=name,
                        starts=len({Tariff.identity(r) for r in sample}),
                        screens=len({(r['pop'], r['key']) for r in sample}),
                        **summary(sample))
            if a == 'all' or (a in (2, 8) and name == 'eligible'):
                print(vals, flush=True)
            totals.append(vals)
    save(out/'Summary.csv', totals)
    return arrays


def windows(arrays):
    """Repeat the three list densities at four positions and three widths.

    A width is truncated if the entire frontier has fewer caps. The
    'amended' position uses a centered window clipped at either endpoint.
    Repeated placements are deliberate paired sensitivities.
    """
    curves = defaultdict(list)
    for z in read('../Release/tables/Curves.csv'):
        curve = curves[z['key']]
        assert len(curve) == int(z['j'])
        curve.append(int(z['moves']))
    cases = read('../Release/tables/Cases.csv')
    assert len(curves) == len(cases) == 198
    rows, sums = [], []
    for width in (33, 65, 129):
        groups = defaultdict(list)
        for z in cases:
            key, pop = z['key'], z['pop']
            ys = curves[key]
            end = max(0, len(ys)-width)
            near = max(0, min(end, int(z['amended'])-width//2))
            for position, first in [('centre', end//2), ('left', 0),
                                    ('amended', near), ('right', end)]:
                y = tuple(ys[first:first+width])
                n = len(y)
                l = (y[0],)+(y[-1],)*(n-1)
                for seed, step in [('full', 1), ('quarter', 4), ('ends', n)]:
                    u = tuple(y[i-i%step] for i in range(n-1))+(y[-1],)
                    if width == 33 and position == 'centre':
                        assert list(zip(y, u, l)) == arrays[pop, key, seed]
                    for a in (2, 8):
                        row = dict(width=width, position=position, pop=pop, key=key,
                                   seed=seed, start=int(z['D'])+first, caps=n,
                                   **pair(y, u, l, a))
                        rows.append(row)
                        for kind in ('all', seed):
                            groups[position, a, kind].append(row)
        for (pos, a, kind), group in groups.items():
            vals = dict(width=width, position=pos, alpha=a, seed=kind,
                        starts=len(group), truncated=sum(r['caps'] < width for r in group),
                        **summary(group))
            sums.append(vals)
        print('Graded sensitivity, width', width, flush=True)
    assert len(rows) == 3*198*4*3*2
    save(out/'Windows.csv', rows)
    save(out/'Sensitivity.csv', sums)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    out.mkdir(exist_ok=True)
    verify_reverse()
    windows(replay())

