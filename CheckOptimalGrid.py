"""Read-only verification for S57. No imports from the reserve algorithms.

The finite optimum at each size is checked by a packing lower bound and
a matching cover, using all s residues and every price offset 0..380.
Reconstruct the displayed finite examples directly on their original
curves. Check the grouped screens using a reverse scan.
"""
from collections import Counter, defaultdict
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from math import gcd
from pathlib import Path
import csv

import numpy as np

E = Path(__file__).resolve().parent / 'Evidence'
O = E / 'Limits' / 'optimum'


def rows(name, base=O):
    with (base / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def numbers(z, fields):
    return tuple(int(z[key]) for key in fields.split())


def parse(v):
    return tuple(int(x) for x in v.split())


def admissible(w, m, x, G):
    K = 2*w+m
    b = w+m-m*x//w-x
    assert m < 7*w and gcd(m, w) == 1 and 0 < x < w
    assert b == 9*G//10 < w+m-m*(x-1)//w-x+1
    assert w+m <= G <= K
    # S49 scaled weights, S44 incumbent and probability witness.
    assert 120*(3*w+m)*K < 1000*w*(20*K+G-F(K-G, 2)+w+m)
    assert 19994+19982+8*10003 == 120000 and 19994-19982 >= 12
    assert F(6, 980006)+F(18, 980018)-F(24, 989997) > 0


def continuous():
    pell = [0, 1]
    for _ in range(12):
        pell.append(2*pell[-1]+pell[-2])
    seen = set()
    for z in rows('Continuous'):
        k, A, B, H, w, m, G, x, v, scale = numbers(z, 'k A B H w m G x v scale')
        assert (k, scale) not in seen
        seen.add((k, scale))
        admissible(w, m, x, G)
        assert A == pell[k] and H == A*(A*scale)**2
        assert w == A*H**3 and 0 < m < 3*w
        y = lambda j: w+m-m*j//w
        # Find the vertices independently, by subtracting integer errors.
        up, dn, a, b = w, m % w, 0, 1
        positions = [x]
        while len(positions) < k:
            i = positions[-1]
            rem = i*m % w
            assert rem
            while up > rem:
                assert up != dn
                if up > dn:
                    up -= dn
                    a += b
                else:
                    dn -= up
                    b += a
            assert up <= rem < up+dn and a*dn+b*up == w
            positions.append(i+a*(rem//up))
        assert tuple(positions) == parse(z['vertices'])
        slopes = [F(y(i)-y(j), j-i) for i, j in zip(positions, positions[1:])]
        for p, q in zip(slopes, slopes[1:]):
            t = F(p.numerator+q.numerator, p.denominator+q.denominator)
            assert F(300, 190) < q < t < p < F(1300, 190)
            assert t.denominator < A
        eta = F(1, A*A*scale)
        alpha = 2+F(B, A)
        delta = alpha-F(m, w)
        t = (300+F(z['allowance_high']))/190
        u = (300+F(z['allowance_low']))/190
        assert F(300, 190) < u < t < F(1300, 190)
        assert t == alpha+eta and u == F(m, w)+delta**2
        i = positions[-1]
        M = A*scale
        assert i+M < v < w
        assert t*i+y(i)-y(0) == F(1, A)+i*eta
        assert all(A*(alpha*j+y(j)-y(0)) >= 2 for j in positions[:-1])
        # Rival at the low price and the bound uniform over i+M budgets.
        gap = F(1, A)-(i+M)*delta-(u*v+y(v)-y(0))
        val = 190*min(F(1, A)-i*eta, gap)
        assert 0 < val == F(z['lower_pence']) < F(z['supremum_pence']) == F(190, A)
        assert w*delta**2 > F(1, A)
    assert len(seen) == 36
    print(len(seen), 'continuous bounds checked by exact fractions')


def all_winners(excess, k, lo, hi):
    """Allow every line with a tie anywhere. Search from the right end."""
    if lo == hi:
        return lo
    sub = excess[:, (excess == 0).any(axis=0)]
    while lo < hi:
        mid = (lo+hi)//2
        score = sub <= mid
        last = score.shape[0]-1
        for _ in range(k):
            # The union of intervals covering last extends to the
            # left endpoint of one such interval.
            left = score[:last+1, score[last]].any(axis=1)
            assert left[-1]
            last = int(left.argmax())-1
            if last < 0:
                break
        if last < 0:
            hi = mid
        else:
            lo = mid+1
    return hi


def finite():
    totals = defaultdict(Counter)
    expected = {(q, g) for q in range(190)
                for g in range(1, 190//gcd(300+q, 190))}
    times = np.arange(381, dtype=np.int64)[:, None]
    for z in rows('States'):
        q, g, s, p, d, J = numbers(z, 'q g s P d J')
        expected.remove((q, g))
        assert (p, s) == F(300+q, 190).as_integer_ratio() and s*d == 190
        j = np.arange(s, dtype=np.int64)
        drops = (p*j+g)//s
        cost = (300+q+times)*j-190*drops
        winners = cost.argmin(axis=1)
        assert winners[0] == J and (winners[190:] == 0).all()
        winners = tuple(map(int, np.unique(winners)))
        assert winners == parse(z['winners']) and len(winners) <= 5
        totals[len(winners)]['winners'] += 1
        excess = cost-cost.min(axis=1, keepdims=True)
        for k in range(1, 5):
            gap = int(excess[:, winners[:k]].min(axis=1).max())
            assert gap == int(z['prefix'+str(k)])
            sol = parse(z['chosen'+str(k)])
            packing = parse(z['packing'+str(k)])
            opt = int(z['optimum'+str(k)])
            assert 0 <= opt <= gap and len(sol) <= k and min(sol) == 0 and max(sol) <= J
            assert int(excess[:, sol].min(axis=1).max()) == opt
            if opt:
                assert len(packing) == k+1 and 0 <= min(packing) and max(packing) <= 380
                good = excess[list(packing)] < opt
                assert np.all(good.sum(axis=0) <= 1) and np.all(good.any(axis=1))
            else:
                assert not packing
            # Enumerate all subsets, including those omitting the first
            # winner and all subsets smaller than the limit.
            if gap > opt:
                only = min(int(excess[:, subset].min(axis=1).max())
                           for count in range(1, min(k, len(winners))+1)
                           for subset in combinations(winners, count))
            else:
                only = opt
            assert only == int(z['winner_only'+str(k)])
            tied = all_winners(excess, k, opt, only)
            if (q, g, k) == (139, 126, 2):
                assert (only, tied, opt) == (54, 54, 41)
                assert tuple(np.flatnonzero((excess == 0).any(axis=0))) == (0, 2, 14, 146)
                assert sol == (0, 5) and packing == (0, 12, 57)
            if (q, g, k) == (174, 94, 2):
                assert (only, tied, opt) == (92, 84, 84)
                assert excess[1, 1] == excess[1, 9] == 0
            s0 = totals[k]
            s0['tied'] = max(s0['tied'], tied)
            s0['improved_tied'] += tied > opt
            s0['restricted'] = max(s0['restricted'], only)
            s0['nonwinner'] += only > opt
            s0['prefix'] = max(s0['prefix'], gap)
            s0['optimum'] = max(s0['optimum'], opt)
            s0['better'] += opt < gap
    assert not expected
    table = list(rows('Bounds'))
    assert [int(z['k']) for z in table] == list(range(1, 7))
    for z in table:
        k, geo, pre, opt, count, improved, wins = numbers(z,
            'k geometric_pence winner_pence optimal_pence phases improved exactly_k_winners')
        v = totals[k]
        assert (pre, opt, improved, wins) == (v['prefix'], v['optimum'], v['better'], v['winners'])
        assert (v['restricted'], v['nonwinner']) == numbers(z, 'winner_only_pence need_nonwinner')
        assert geo == [189, 92, 35, 14, 3, 0][k-1] and count == 21419
        assert v['tied'] == opt == [189, 84, 29, 10, 0, 0][k-1]
        assert v['improved_tied'] == [0, 499, 155, 1, 0, 0][k-1]
    print('Grid winners including every tie, k=1..5, worst loss and strict improvements:',
          [(totals[k]['tied'], totals[k]['improved_tied']) for k in range(1, 6)])
    print('21,419 sets of primal and packing certificates checked on the full residue classes')


def witnesses():
    seen = set()
    for z in rows('Witnesses'):
        k, loss, w, m, x, G, b, n = numbers(z, 'k loss_pence w m x G b firms')
        q, g, p, s = numbers(z, 'q g P s')
        admissible(w, m, x, G)
        assert k not in seen and loss == [189, 84, 29, 10][k-1]
        seen.add(k)
        assert b == 9*G//10 and n == 10*(2*w+m)
        assert (p, s) == F(300+q, 190).as_integer_ratio() and (p*x-1) % s == g
        prices = parse(z['allowances'])
        assert len(prices) == k+1 and min(prices) >= 0 and max(prices) <= 1000
        y = [w+m-m*t//w for t in range(w+1)]
        hits = set()
        for a, total in zip(prices, parse(z['qualifying_counts']), strict=True):
            cost = lambda j: (300+a)*j+190*y[j]
            limit = min(map(cost, range(x, w+1)))+loss
            qualifying = {t for t in range(x, w+1) if cost(t) < limit}
            assert total == len(qualifying) and qualifying and hits.isdisjoint(qualifying)
            assert w not in qualifying and (300+a)*(y[0]-b)+190*y[0] >= limit
            hits.update(qualifying)
    assert seen == {1, 2, 3, 4}
    print('All k+1 incompatible prices checked on the original finite curves')


def reduction():
    tests = 0
    for w in range(2, 33):
        for m in range(1, 7*w+1):
            if gcd(w, m) != 1:
                continue
            y = [w+m-i*m//w for i in range(w+1)]
            price = max(300, (190*m+w-1)//w)
            if price > 1300:
                continue
            p, s = F(price, 190).as_integer_ratio()
            for x in range(1, w):
                cost = [price*i+190*v for i, v in enumerate(y[x:])]
                J = cost.index(min(cost))
                g = s*(y[x]-y[x+J])-p*J
                assert 0 <= g < s and J == (-pow(p, -1, s)*g) % s
                assert all(s*(v-cost[J]) == 190*((p*i+g) % s)
                           for i, v in enumerate(cost[:J+1]))
                tests += 1
    print(tests, 'small primitive cuts checked for the integer reduction')


@lru_cache(None)
def estimate(y, prior):
    # Independent reverse interval test. At each last uncovered price, a
    # single line covers the longest suffix reachable from that price.
    price = np.arange(1300, 299, -1, dtype=np.int64)
    menu = np.array([190*u+i*price for i, u in enumerate(y)])
    target = menu.min(axis=0)
    free = menu[-1]
    held = {len(y)-1}
    if prior:
        a, h = prior
        free = np.minimum(free, 190*h+a*price)
        if y[a] == h:
            held.add(a)
    ids = tuple(sorted(set(map(int, menu.argmin(axis=0)))-held))
    assert len(ids) <= 5
    output = []
    for k in range(1, 6):
        choice = ids[:k]
        best = free
        for i in choice:
            best = np.minimum(best, menu[i])
        risk = int((best-target).max())
        if risk:
            fits = menu < (target+risk)
            uncovered = free >= target+risk
            pos = 0
            for _ in range(k+1):
                left = np.flatnonzero(uncovered[pos:])
                assert len(left)
                pos += int(left[0])
                tail = ~fits[fits[:, pos], pos:].any(axis=0)
                first = np.flatnonzero(tail)
                pos += int(first[0]) if len(first) else len(tail)
        output.append((risk, len(choice)))
    return output


def screens():
    y = defaultdict(list)
    menus = defaultdict(list)
    D = {z['key']: int(z['D']) for z in rows('Cases', E/'Release'/'tables')}
    for z in rows('Curves', E/'Release'/'tables'):
        key = z['key']
        y[key].append(int(z['moves']))
        if int(z['supported']):
            menus[key].append(int(z['j']))
    stats = defaultdict(Counter)
    for rec in rows('Plans', E/'Limits'/'slots'):
        if not int(rec['binding']):
            continue
        x, c, b = numbers(rec, 'x c b')
        key = rec['key']
        values = y[key]
        assert values[x]-x <= b+D[key] < values[x-1]-(x-1)
        prior = None
        if c > x:
            a = max(t for t in menus[key] if t < x)
            j = values[a]-D[key]-b
            if j <= c:
                prior = j-x, values[a]-values[x]
        for k, (risk, size) in enumerate(estimate(tuple(i-values[x] for i in values[x:c+1]), prior), 1):
            ct = stats[rec['pop'], key, k]
            ct['windows'] += 1
            ct['positive'] += risk > 0
            ct['winner_lists'] += size
            ct['worst'] = max(ct['worst'], risk)
    assert len(stats) == 5*187 and sum(z['windows'] for z in stats.values()) == 5*89052
    for z in rows('Screens'):
        key = z['pop'], z['key'], int(z['k'])
        ct = stats.pop(key)
        assert all(int(z[field]) == ct[field] for field in ('windows', 'positive', 'winner_lists'))
        assert ct['worst'] == int(z['worst_optimal']) == int(z['worst_winner'])
        assert int(z['improved']) == 0
    assert not stats
    print('89,052 historical and intake capacities checked at all 1,001 whole-penny prices')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    continuous()
    reduction()
    finite()
    witnesses()
    screens()

