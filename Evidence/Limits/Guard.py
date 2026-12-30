"""Unequal query charges under forward reuse, with a local minimax policy.

Run after Tariff.py. The online controllers see only the current bounds,
the relative charge and past replies. A point proves its own lower bound
only. A returned list is reusable at every higher cap. No information
about other caps is inferred from a point when certifying lower bounds.
"""
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from functools import lru_cache
from itertools import accumulate, combinations_with_replacement
from math import ceil
from pathlib import Path

import Charges
from Tariff import charges, identity, offer, service

out = Path(__file__).resolve().parent / 'guard'


def write(name, rows):
    with (out / name).open('w', newline='', encoding='utf8') as f:
        tab = csv.DictWriter(f, fieldnames=rows[0])
        tab.writeheader()
        tab.writerows(rows)


@lru_cache(None)
def strategy(m, a):
    """Return optimal deterministic ratio and probe number (0 for points)."""
    assert m > 0 and a >= 1
    if m <= a:
        return Q(1), 0
    if a == 1:
        return Q(1), 1
    options = [(Q(m, a), 0)]
    for k in range(1, a):
        excess = max(Q(k, a), Q(1, k) if k < a-1 else 0)
        options.append((1+excess, k))
    return min(options)


def block(u, l, active):
    """Exactly one open block, a unit gap, and an exact constant tail."""
    h, j = active[0], active[-1]
    v = u[-1]
    return (j-h+1 == len(active) and
            all(l[i] == v and u[i] == v+1 for i in active) and
            all(x >= v+1 for x in u[:h]) and
            all(x == v for x in u[j+1:]))


def run(hi, lo, alpha, rule, reply, log=None):
    """Reuse lists, first minimax entry is binding for the rest of that run."""
    u, l = list(hi), list(lo)
    points = prices = entered = selected = 0

    def ask(i=None, t=None):
        nonlocal u, l, prices, points
        old = sum(x < z for x, z in zip(l, u))
        j, value = reply(i, t)
        if t is None:
            assert i == j
            points += 1
            l[j] = value
        else:
            prices += 1
            h = value+j*t
            l = [max(x, ceil(h-k*t)) for k, x in enumerate(l)]
        u[j] = value
        u = list(accumulate(u, min))
        left = sum(x < z for x, z in zip(l, u))
        assert left < old and all(x <= z for x, z in zip(l, u))
        if log is not None:
            log.append(dict(rule=rule, alpha=alpha, step=points+prices,
                            kind='price' if t is not None else 'point',
                            slope=t, returned=j, value=value, remaining=left,
                            cost=points+prices*alpha))
        return value

    while u != l:
        active = tuple(i for i in range(len(u)) if l[i] < u[i])
        h = active[0]
        if rule == 'minimax' and alpha > 1 and block(u, l, active):
            entered = len(active)
            _, selected = strategy(entered, alpha)
            if selected:
                # Check k-1 positions, then test the (alpha-1)st position.
                for i in range(h, h+selected-1):
                    if ask(i) == u[-1]:
                        break
                if u != l and ask(h+alpha-2) > u[-1]:
                    ask(t=Q(1, len(u)))
            # Points-only, or a low reply with unresolved earlier positions.
            while u != l:
                ask(next(i for i in range(len(u)) if u[i] > l[i]))
            break
        if (rule == 'guard' and alpha > 1 and
                max(u[i] for i in active)-min(l[i] for i in active) == 1):
            entered = max(entered, len(active))
            ask(h)
            continue
        gain, t = (0, None) if len(active) <= alpha else offer(tuple(u), active)
        if gain > alpha:
            ask(t=t)
        else:
            ask(h)
    return u, points, prices, entered, selected


def compare(y, u, l, a, optimum, points_only, log=None):
    row = dict(alpha=a, ideal=optimum, points_only=points_only)
    for rule in ('tariff', 'guard', 'minimax'):
        final, p, q, m, k = run(u, l, a, rule, service(y), log)
        c = p+a*q
        assert list(y) == final and c >= optimum
        row[rule] = c
        row[rule+'_points'] = p
        row[rule+'_prices'] = q
        if rule != 'tariff':
            row[rule+'_entry'] = m
        if rule == 'minimax':
            row['k'] = k
    return row


def summarise(group):
    active = [z for z in group if z['ideal']]
    result = dict(runs=len(group), active=len(active))
    for name in ('ideal', 'points_only', 'tariff', 'guard', 'minimax'):
        result[name] = sum(z[name] for z in active)
    for name in ('tariff', 'guard', 'minimax'):
        for field in ('points', 'prices'):
            key = name+'_'+field
            result[key] = sum(z[key] for z in active)
        result[name+'_above_points'] = sum(z[name] > z['points_only'] for z in active)
        result[name+'_exact'] = sum(z[name] == z['ideal'] for z in active)
        result[name+'_max_ratio'] = max((Q(z[name], z['ideal']) for z in active), default='')
        if name != 'tariff':
            result[name+'_entered'] = sum(z[name+'_entry'] > 0 for z in active)
            result[name+'_better'] = sum(z[name] < z['tariff'] for z in active)
            result[name+'_worse'] = sum(z[name] > z['tariff'] for z in active)
    result['probe_branch'] = sum(z['k'] > 0 for z in active)
    return result


def replay():
    data = defaultdict(list)
    for z in Charges.read('joint/Bounds.csv'):
        xs = data[identity(z)]
        assert int(z['i']) == len(xs)
        xs.append(tuple(int(z[f]) for f in ('r', 'U', 'L')))
    assert len(data) == 644
    rows, trace = [], []
    cells = defaultdict(list)
    for z in Charges.read('tariff/Windows.csv'):
        if z['mode'] != 'reuse':
            continue
        pop, key, seed = ident = identity(z)
        y, u, l = zip(*data[ident])
        alpha = int(z['alpha'])
        example = ident == ('history', 'TA2018', 'ends')
        row = compare(y, u, l, alpha, int(z['ideal']), int(z['points_only']),
                      trace if example else None)
        assert row['tariff'] == int(z['tariff_rule'])
        assert row['tariff_prices'] == int(z['prices'])
        if example:
            assert y == l == (152,)+(151,)*32
            assert u == (152,)*32+(151,)
            assert row['tariff'] == (alpha if alpha < 31 else 1)
        rows.append(dict(pop=pop, key=key, seed=seed, **row))
        cells[pop, seed, alpha].append(row)
    assert len(rows) == 644*len(charges)
    write('Windows.csv', rows)
    write('Example.csv', trace)
    write('Strata.csv', [dict(pop=p, seed=s, alpha=a, **summarise(g))
                         for (p, s, a), g in sorted(cells.items())])
    totals = [dict(alpha=a, **summarise([z for z in rows if z['alpha'] == a]))
              for a in charges]
    write('Summary.csv', totals)
    for z in totals:
        assert z['active'] == 408
        print(z['alpha'], z['ideal'], z['tariff'], z['guard'], z['minimax'],
              z['tariff_above_points'], z['guard_above_points'],
              z['minimax_above_points'], z['probe_branch'], flush=True)


def small():
    """Use every monotone (r,U) pair on the five-level reference grid."""
    rows = []
    for n in range(3, 8):
        seq = [(4, *reversed(x), 0)
               for x in combinations_with_replacement(range(5), n-2)]
        l = (4,)+(0,)*(n-1)
        groups = defaultdict(list)
        for y in seq:
            for u in seq:
                if any(x < z for x, z in zip(u, y)):
                    continue
                target = [v if i and y[i-1] == v else u[i] for i, v in enumerate(y)]
                count, masks = Charges.columns(y, l, target)
                for a in (1, 2, 3, 5):
                    opt, _, _ = Charges.best(count, masks, a)
                    groups[a].append(compare(y, u, l, a, opt, count))
        rows.extend(dict(length=n, alpha=a, **summarise(g))
                    for a, g in groups.items())
    assert sum(z['runs'] for z in rows) == 7666*4
    write('Small.csv', rows)


def tree(m, alpha):
    """Exhaust all point choices, separately from the closed-form strategy.

    The hidden first low lies in [start, end], with m+1 for all high.
    Only the earliest low encountered and the set of point-proven highs
    affect the remaining obligations. Each price can finish at cost alpha,
    so the first price may always be taken to be terminal.
    """
    @lru_cache(None)
    def solve(mask, start, end, used):
        ideal_min = min(start, m, alpha)
        if not mask:
            return Q(used, ideal_min)
        ans = Q(used+alpha, ideal_min)
        bits = mask
        while bits:
            bit = bits & -bits
            bits ^= bit
            j = bit.bit_length()
            assert j < end
            high = solve(mask ^ bit, max(start, j+1), end, used+1)
            low = solve(mask & (bit-1), start, j, used+1) if j >= start else 0
            ans = min(ans, max(high, low))
        return ans
    ratio = solve((1 << m)-1, 1, m+1, 0)
    return ratio, solve.cache_info().currsize


def family():
    rows, checks = [], []
    for m in (*range(1, 11), 16, 31, 64, 128):
        u = (1,)*(m+1)+(0,)
        l = (1,)+(0,)*(m+1)
        for a in sorted(set(range(1, min(m+2, 12))) | {16, 32}):
            start = len(rows)
            for s in range(1, m+2):
                y = (1,)*s+(0,)*(m+2-s)
                price = Q(1, m+2)
                j, v = service(y)(None, price)
                assert (j, v) == (s, 0)
                assert all(max(z, ceil((s-i)*price)) == y[i] for i, z in enumerate(l))
                k = min(m, s)
                ans = compare(y, u, l, a, min(k, a), k)
                assert ans['tariff'] == (a if m > a else k)
                assert ans['guard'] == (k if a > 1 else 1)
                rows.append(dict(m=m, first_low=s, **ans))
            worst = max(Q(z['minimax'], z['ideal']) for z in rows[start:])
            ratio, probe = strategy(m, a)
            assert worst == ratio
            if m <= 10 and a <= m+1:
                direct, states = tree(m, a)
                assert direct == ratio
                checks.append(dict(m=m, alpha=a, states=states, tree=direct,
                                   theory=ratio, replay=worst, k=probe))
    assert len(checks) == 65
    write('Family.csv', rows)
    write('Trees.csv', checks)
    print('All', len(rows), 'threshold replays and', len(checks), 'decision trees agree.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable numerical assertions.')
    out.mkdir(exist_ok=True)
    replay()
    family()
    small()

