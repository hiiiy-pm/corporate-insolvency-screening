"""Support-only optimization on ceiling-rounded curves, plus resource sensitivities.

Run with Python >= 3.10 and assertions enabled. No imports from earlier solvers.
The full arrays enter the verification driver only. A support chain is input to
the solver, not obtained free in an application. The solver returns a budget
and a value. Constructing a list and checking the rounding hypothesis are
separate tasks. Counters refer to arithmetic, never to solver or list queries.
"""
import csv
from collections import defaultdict, Counter
from fractions import Fraction
from itertools import combinations_with_replacement
from math import gcd
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / 'euclid'
TABLES = HERE.parent / 'Release' / 'tables'


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def save(name, records):
    with (OUT / (name + '.csv')).open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=records[0])
        writer.writeheader()
        writer.writerows(records)


def floor_min(A, B, u, v, w, N):
    """Minimize A*t+B*floor((u*t+v)/w) on 0..N. Return index and levels.

    Use an explicit stack for very large arbitrary-precision integers. At
    opposite signs of the two possible increments, compare one extreme
    with the best first (last) occurrence on the remaining floor levels.
    """
    frames = []
    while True:
        q, u = divmod(u, w)
        A += B*q
        v %= w
        Q = (u*N+v)//w
        if Q == 0 or A*(A+B) >= 0:
            t = N if A*N+B*Q < 0 else 0
            break
        Z = w-v+(u-1 if A > 0 else -1)
        frames.append((A, B, u, v, w, N, Q, Z))
        A, B, u, v, w, N = B, A, w, Z, u, Q-1
    for A, B, u, v, w, N, Q, Z in reversed(frames):
        t = (w*t+Z)//u
        value = A*t+B*((u*t+v)//w)
        if A > 0 and value >= 0:
            t = 0
        if A < 0 and value > A*N+B*Q:
            t = N
    return t, len(frames)+1


class Chain:
    """A sorted lower chain with nonincreasing integer ordinates."""

    def __init__(self, points):
        self.j, self.y = zip(*points)

    def locate(self, test):
        lo, hi, checks = 0, len(self.j)-1, 0
        while lo < hi:
            middle = (lo+hi)//2
            checks += 1
            if test(middle):
                hi = middle
            else:
                lo = middle+1
        return lo, checks

    def first(self, D, b, H):
        """First index satisfying revisions and moves. None if infeasible."""
        def feasible(i):
            return self.y[i] <= min(D+b+self.j[i], H)
        if not feasible(-1):
            return None, 1
        i, checks = self.locate(feasible)
        if i == 0:
            return 0, checks+1
        a, c = self.j[i-1:i+1]
        w, m = c-a, self.y[i-1]-self.y[i]
        t = (w*(self.y[i-1]-D-a-b)+w+m-1)//(w+m)
        if self.y[i-1] > H:
            t = max(t, (w*(self.y[i-1]-H)+m-1)//m)
        return a+t, checks+1

    def unrestricted(self, p, s):
        def rises(i):
            return p*(self.j[i+1]-self.j[i]) >= s*(self.y[i]-self.y[i+1])
        i, checks = self.locate(rises)
        return self.j[i], self.y[i], checks

    def clipped(self, left, right, opt):
        """Return a single index or the only edge needing arithmetic."""
        j, y, _ = opt
        if left <= j <= right:
            return (j, j, y, 0, 0, j, j, 0)
        endpoint = left if j < left else right
        i, checks = self.locate(lambda k: self.j[k] >= endpoint)
        c = self.j[i]
        if endpoint == c:
            return (c, c, self.y[i], 0, 0, c, c, checks)
        a = self.j[i-1]
        return (a, c, self.y[i-1], c-a, self.y[i-1]-self.y[i],
                max(left, a), min(right, c), checks)


def exact(edge, p, s):
    a, _, y, w, m, l, h, _ = edge
    if w == 0:
        return (p*a+s*y, a), 0
    t, levels = floor_min((w+1)*p+1, -(w+1)*s, m, m*(l-a), w, h-l)
    j = l+t
    return (p*j+s*(y-m*(j-a)//w), j), levels


def compare(edge, p, s, j0, expected, hits):
    """Local candidates and an exact denominator scan, with the same inputs.

    From the nearer endpoint test one neighbour and the far clipped end.
    For the exact scan stop as soon as a rounded chord lower bound rules
    out all remaining positions. Preserve the lowest index at a tie.
    """
    answer, levels = exact(edge, p, s)
    assert answer == expected
    a, _, y, w, m, l, h, checks = edge
    hits['pairs'] += 1
    hits['edge_checks'] += checks
    hits['levels'] += levels
    hits['max_levels'] = max(hits['max_levels'], levels)
    hits['edge_calls'] += int(levels > 0)
    hits['max_span'] = max(hits['max_span'], h-l+1)
    hits['span'] += h-l+1
    if l == h:
        hits['local_terms'] += 1
        hits['scan_terms'] += 1
        return
    inc = 1 if j0 < l else -1
    start = l if inc == 1 else h
    def value(j):
        return p*j+s*(y-m*(j-a)//w), j
    local = {l, h, start+inc}
    proposal = min(map(value, local))
    loss = proposal[0]-answer[0]
    hits['local_terms'] += len(local)
    hits['local_miss'] += int(loss > 0)
    hits['local_tie'] += int(not loss and proposal != answer)
    hits['loss_units'] += loss
    hits['max_loss_units'] = max(hits['max_loss_units'], loss)
    best = value(start)
    terms = 1
    for k in range(1, min(s, h-l+1) if inc > 0 else h-l+1):
        j = start+inc*k
        lb = p*j+s*y-s*m*(j-a)//w
        if lb > best[0] or (lb == best[0] and inc > 0):
            break
        best = min(best, value(j))
        terms += 1
    assert best == expected
    hits['scan_terms'] += terms
    hits['max_scan'] = max(hits['max_scan'], terms)


def hull(y):
    ids = []
    for j, val in enumerate(y):
        while len(ids) > 1:
            a, c = ids[-2:]
            if (y[c]-y[a])*(j-c) <= (val-y[c])*(c-a):
                break
            ids.pop()
        ids.append(j)
    return ids


def empirical():
    curves, support = defaultdict(list), defaultdict(list)
    for z in read(TABLES/'Curves.csv'):
        key = z['key']
        j = int(z['j'])
        assert j == len(curves[key])
        curves[key].append(int(z['moves']))
        if int(z['supported']):
            support[key].append(j)
    stats, screens = defaultdict(Counter), []
    for case in read(TABLES/'Cases.csv'):
        key, pop = case['key'], case['pop']
        D, H, b0 = (int(case[k]) for k in ('D', 'H', 'b'))
        y, ids = curves[key], support[key]
        J = len(y)-1
        assert hull(y) == ids and y[-1] == D+J
        for a, c in zip(ids, ids[1:]):
            assert all(y[j] == y[a]-(y[a]-y[c])*(j-a)//(c-a) for j in range(a, c))
        chain = Chain([(i, y[i]) for i in ids])
        x0, n0 = chain.first(D, b0, H)
        assert x0 == int(case['exact'])
        starts = [chain.first(D, b, H) for b in range(y[0]-D)]
        assert all(y[x]-D-x <= b < y[x-1]-D-x+1 for b, (x, _) in enumerate(starts))
        # Reference prices and two post hoc interior stress prices (pence).
        for rate in map(Fraction, (0, 1000, '225/4', '3865/78')):
            ratio = (300+rate)/190
            p, s = ratio.numerator, ratio.denominator
            opt = chain.unrestricted(p, s)
            values = [(p*j+s*v, j) for j, v in enumerate(y)]
            assert min(values)[1] == opt[0]
            suffix = values.copy()
            for j in reversed(range(J)):
                suffix[j] = min(suffix[j+1], suffix[j])
            for mode in ('binding', 'ceiling'):
                count = Counter()
                if mode == 'binding':
                    for x, checks in starts:
                        count['start_checks'] += checks
                        compare(chain.clipped(x, J, opt), p, s, opt[0], suffix[x], count)
                else:
                    best = values[x0]
                    for q in range(x0, J+1):
                        count['start_checks'] += n0
                        best = min(best, values[q])
                        compare(chain.clipped(x0, q, opt), p, s, opt[0], best, count)
                if not count['pairs']:
                    continue
                count['max_scan'] = max(count['max_scan'], 1)
                count['slope_checks_once'] = opt[2]
                count['screens'] = 1
                totals = stats[pop, mode, rate]
                for k, v in count.items():
                    totals[k] = max(totals[k], v) if k.startswith('max_') else totals[k]+v
                screens.append((pop, mode, rate, key, count))
    fields = sorted(set().union(*(set(c) for c in stats.values())))
    def row(pop, mode, rate, key, data):
        ratio = (300+rate)/190
        unit = Fraction(190, ratio.denominator)
        return dict(pop=pop, design=mode, lambda_pence=rate, key=key,
                    p=ratio.numerator, s=ratio.denominator,
                    loss_pence=unit*data['loss_units'], max_loss_pence=unit*data['max_loss_units'],
                    **{k:data[k] for k in fields})
    assert sum(v['pairs'] for (g, m, r), v in stats.items()
               if m == 'binding' and r in (0, 1000)) == 178104
    assert stats['history', 'ceiling', 0]['pairs'] == 57421
    save('ByScreen', [row(*z) for z in screens])
    save('Tests', [row(*k, 'all', v) for k, v in stats.items()])


def algebra():
    sets, windows, firsts, ties = 0, 0, 0, 0
    prices = [(0, 1), (1, 1), (3, 2), (2, 5), (7, 4), (30, 19),
              (130, 19), (287, 156), (15511, 10007)]
    for n in range(1, 8):
        for row in combinations_with_replacement(range(8), n):
            y = row[::-1]
            ids = hull(y)
            if any(y[j] != y[a]-(y[a]-y[c])*(j-a)//(c-a)
                   for a, c in zip(ids, ids[1:]) for j in range(a, c)):
                continue
            sets += 1
            chain = Chain([(j, y[j]) for j in ids])
            for b in range(8):
                for H in range(8):
                    expected = next((j for j, v in enumerate(y) if v <= min(b+j, H)), None)
                    assert chain.first(0, b, H)[0] == expected
                    firsts += 1
            for p, s in prices:
                opt = chain.unrestricted(p, s)
                vals = [(p*j+s*v, j) for j, v in enumerate(y)]
                assert opt[0] == min(vals)[1]
                for l in range(n):
                    for h in range(l, n):
                        expected = min(vals[l:h+1])
                        edge = chain.clipped(l, h, opt)
                        assert exact(edge, p, s)[0] == expected
                        windows += 1
                        ties += sum(v == expected[0] for v, j in vals[l:h+1]) > 1
    assert sets == 1730 and windows == 319860
    save('Algebra', [dict(curves=sets, prices=len(prices), intervals=windows,
                           tied_intervals=ties, move_revision_tests=firsts)])


def sharp_pair(p, s, direct):
    """One-edge instance. The first minimum is at the sth feasible budget."""
    u = pow(p, -1, s)
    w = 2*u+3*s
    m = (p*w-2)//s
    assert p*w-s*m == 2 and gcd(w, m) == 1
    def y(j):
        return w+m-m*j//w
    chain = Chain([(0, y(0)), (w, y(w))])
    x = u+1
    assert chain.first(0, y(x)-x, y(0))[0] == x
    edge = chain.clipped(x, w, chain.unrestricted(p, s))
    (cost, index), levels = exact(edge, p, s)
    assert index == x+s-1 and cost == s*y(0)+1
    if direct:
        assert (cost, index) == min((p*j+s*y(j), j) for j in range(x, w+1))
    loss = min(p*j+s*y(j)-cost for j in (x, x+1, w))
    assert loss == int(s > 2)
    return dict(p=p, s=s, width=w, drop=m, x=x, argmin=index, levels=levels,
                consecutive_terms=s, local_loss_units=loss, direct=int(direct))


def stress():
    checks = [sharp_pair(p, s, True) for s in range(2, 101)
              for p in range(1, 301) if gcd(p, s) == 1]
    assert len(checks) == 17962
    save('Sharp', [dict(s=s, pairs=len(group),
                        local_misses=sum(z['local_loss_units'] for z in group),
                        max_levels=max(z['levels'] for z in group),
                        sum_levels=sum(z['levels'] for z in group))
                   for s in range(2, 101) if (group := [z for z in checks if z['s'] == s])])
    large = []
    prev, curr = 1, 2
    for i in range(3, 94):
        if i in (5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 70, 80, 90, 93):
            for p in (prev+curr, curr*2+1):
                large.append(sharp_pair(p, curr, curr < 100000))
        prev, curr = curr, prev+curr
    save('Scale', large)


def economics():
    """Resource-only sensitivity. Switching and warning values are hypothetical."""
    data = HERE.parent/'Comparisons'/'Data'
    policies = {(z['key'], z['rule']): z for z in read(data/'Policies.csv')}
    outs = {(z['key'], z['rule']): z for z in read(data/'Outcomes.csv')
            if z['ordering'] == 'input'}
    totals = defaultdict(Counter)
    for z in read(TABLES/'Cases.csv'):
        key = z['key']
        if z['pop'] == 'history':
            groups = ['history', 'through_202204' if z['date'] <= '2022-04-10' else 'after_202204',
                      'cohort_'+z['cohort']]
        else:
            groups = ['intake', 'C_6' if key == 'C_6' else 'other_intake']
        for other in ('Keep', 'Amended', 'Matched', 'Cost'):
            i = key, other
            j = key, 'Exact'
            l, r = policies[i], policies[j]
            diff = {k:int(l[k])-int(r[k]) for k in ('extra', 'moves', 'revisions')}
            diff['pence'] = 300*diff['extra']+190*diff['moves']
            diff['changes'] = int(outs[i]['vs_exact'])
            diff['warnings_lost'] = int(outs[i]['gained_x'])
            diff['warnings_gained'] = int(outs[i]['lost_x'])
            diff['net_warnings'] = int(outs[j]['warnings'])-int(outs[i]['warnings'])
            assert diff['warnings_gained']-diff['warnings_lost'] == diff['net_warnings']
            for group in groups:
                totals[group, other].update(diff, screens=1)
    assert totals['history', 'Keep']['pence'] == 2221430
    assert totals['history', 'Amended']['pence'] == -5390
    rows = []
    for (group, other), d in totals.items():
        rows.append(dict(group=group, baseline=other, target='Reselect', **d,
                         break_even_pence=Fraction(d['pence'], d['changes']) if d['changes'] else '',
                         **{'net_at_'+str(t)+'p':d['pence']-t*d['changes']
                            for t in (100, 200, 400, 403, 404, 500)}))
    save('Switching', rows)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must remain enabled.')
    OUT.mkdir(exist_ok=True)
    economics()
    algebra()
    stress()
    empirical()
    print('Support inversion, Euclidean search, stress and resource checks passed.')

