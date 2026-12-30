"""Independent checks for Portable.py without importing the solver.

Enumerate certificates on small edges. Recover the empirical service
contracts from the grouped curves and solve an adjacent-query shortest
path, without using envelope vertices or an interval stabbing rule.
"""
from collections import Counter, defaultdict
import csv
from fractions import Fraction
from functools import lru_cache
from math import gcd
from pathlib import Path

ROOT = Path(__file__).resolve().parent / 'Evidence'
LIMITS = (0, 1, 2, 4, 8, 16, 'all')


def read(file):
    with (ROOT / (file + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def beats(j, r, opponents):
    """Strict improvement somewhere at full prices from 300 through 1300."""
    s, t, u, v = 300, 1, 1300, 1
    for i, z in opponents:
        if i == j:
            if z <= r:
                return False
        elif i > j:
            a, b = 190*(r-z), i-j
            if a*t > s*b:
                s, t = a, b
        else:
            a, b = 190*(z-r), j-i
            if a*v < u*b:
                u, v = a, b
        if s*v >= u*t:
            return False
    return True


@lru_cache(None)
def test(y, u):
    feasible = tuple((j, r) for j, r in enumerate(y) if r <= j+u)
    need, lists = [0]*len(y), set()
    for j, r in enumerate(y):
        if not j or j == len(y)-1:
            continue
        if r <= j+u and beats(j, r, [(i,z) for i,z in feasible if i != j]):
            lists.add(j)
        # First integer height at which the optimistic alternative is harmless.
        low, high = -1, r
        while high > low+1:
            z = (high+low)//2
            if z <= j+u and beats(j, z, feasible):
                low = z
            else:
                high = z
        need[j] = high
    return tuple(need), frozenset(lists)


@lru_cache(None)
def solve(y, need, lists, d):
    """Gaps between consecutive queried budgets, including endpoints.
    Between i and t, i supplies the best earlier list and t the strongest
    later point bound. Earlier lists have at least as many moves, and any
    further proof also travels a greater distance. A valid gap costs one
    new reply except at the given right endpoint.
    """
    w = len(y)-1
    dp = [0]
    for t in range(1, w+1):
        first = 0
        for j in range(1, t):
            if j in lists:
                first = max(first, y.index(y[j]))
            if d is not None and need[j] and (t-j > d or y[t] < need[j]):
                first = j
        dp.append(min(dp[first:t]) + int(t < w))
    return dp[-1]


@lru_cache(None)
def best_bounded(y):
    """Compare both execution prices and the endpoint switch if allowed.
    Minimize over the complete edge at each price. Check that one query
    alone delivers the coordinatewise maximum, with a free first winner.
    """
    w = len(y)-1
    candidates = [(300,1), (1300,1)]
    if 300*w <= 190*y[0] <= 1300*w:
        candidates.append((190*y[0],w))
    bounds = []
    for p,d in candidates:
        score, winner = min((p*i + 190*d*b,i) for i,b in enumerate(y))
        assert winner in (0,w)
        bounds.append(tuple(max(0,-((p*j-score)//(190*d))) for j in range(w+1)))
    result = tuple(map(max,zip(*bounds)))
    assert result in bounds
    return result


def valid(y, offers, queries, radius, priced=False):
    """Direct review of the submitted plans against every optimistic line."""
    w = len(y)-1
    bought = (0,) + queries + (w,)
    for u in offers:
        plans = []
        for i in bought:
            j = max(i, y[i]-u)
            if j <= w:
                plans.append((j,y[i]))
        for j, r in enumerate(y):
            lower = r if radius is None or j in bought else max(
                (y[t] for t in queries if j < t <= j+radius), default=0)
            if priced:
                lower = max(lower, best_bounded(y)[j])
            if lower <= j+u and beats(j, lower, plans):
                return False
    return True


def small():
    checked = cases = 0
    for w in range(2, 7):
        for m in range(1, 8*w+1):
            if gcd(m, w) != 1:
                continue
            y = tuple((m*(w-j)+w-1)//w for j in range(w+1))
            offers = tuple(range(y[-2]-(w-1), m))
            # Each order individually and the union of all distinct first starts.
            groups = [(u,) for u in offers] + [tuple(y[j]-j for j in range(1,w))]
            for group in groups:
                cases += 1
                need, active = zip(*(test(y,u) for u in group))
                needs = tuple(map(max,zip(*need)))
                lists = frozenset.union(*active)
                residual = tuple(x if x > z else 0 for x,z in zip(needs,best_bounded(y)))
                for d,priced in [(0,False),(1,False),(w,False),(None,False),(0,True),(1,True),(w,True)]:
                    best = w
                    for mask in range(1 << (w-1)):
                        bought = tuple(i for i in range(1,w) if mask & (1 << (i-1)))
                        if valid(y, group, bought, d, priced):
                            best = min(best, len(bought))
                        checked += 1
                    assert best == solve(y,residual if priced else needs,lists,d)
            special(y,needs,lists)
    print('Small-edge service requests:', cases, 'direct reviews:', checked)


def restricted(y, m, p, t):
    """Three slope regimes for pooled requests with every first start."""
    width = len(y)-1
    if y[0] < width:
        assert t == p
    elif y[0] <= 6*width:
        assert t == p == m
    else:
        assert t == m
        if 190*y[0] > 1300*width:
            assert m == 0


def special(y, need, lists):
    """Closed form for gentle full-edge service and sharp threshold at one."""
    w = len(y)-1
    M = solve(y,need,lists,None)
    gentle = y[-2]-y[-1] <= 6
    residual = tuple(x if x > z else 0 for x,z in zip(need,best_bounded(y)))
    for d in range(min(3,w)):
        p = solve(y,need,lists,d)
        restricted(y,M,p,solve(y,residual,lists,d))
        assert min(p,M+1) == min(w-1,M+1)
        if gentle:
            # One more query per block of d+1 positions after a run starts.
            runs = Counter(y[1:-1])
            rest = sum((size-int(z != y[0])+d)//(d+1) for z,size in runs.items())
            assert p == M+rest
        else:
            assert p >= M+1
    if y == (1,1,1,0):
        assert (M,solve(y,need,lists,0),solve(y,need,lists,1)) == (0,2,1)


def read_empirical():
    data = {r['key']:r for r in read('Release/tables/Cases')}
    costs, given = defaultdict(list), defaultdict(list)
    for r in read('Release/tables/Curves'):
        k = r['key']
        i = int(r['j'])
        assert i == len(costs[k])
        costs[k].append(int(r['moves']))
        if int(r['supported']):
            given[k].append(i)
    expected = {}
    pooled = defaultdict(list)
    for key, row in data.items():
        D, H, B = (int(row[z]) for z in ('D','H','b'))
        for a,c in zip(given[key],given[key][1:]):
            if c-a < 2:
                continue
            v = costs[key]
            y = tuple(r-v[c] for r in v[a:c+1])
            assert all(0 < y[j]*(c-a)-(c-a-j)*y[0] < c-a for j in range(1,c-a))
            for x in range(a+1,c):
                for b in range(v[x]-x-D,v[x-1]-x-D+1):
                    main = b == B
                    band = 85*(H-D)//100 <= b <= 95*(H-D)//100
                    tags = ['binding','history' if row['pop'] == 'history' else 'intake']
                    if main:
                        tags.append('main')
                    if band:
                        tags.append('band')
                    u = b+D+a-v[c]
                    assert (key,a,c,b) not in expected
                    expected[key,a,c,b] = (x,y,main,band,tags,u)
                    for tag in tags:
                        pooled[tag,key,a,c].append((y,u))
    return expected,pooled


def audit(record, y, offers, a):
    need, active = zip(*(test(y,u) for u in offers))
    needs = tuple(map(max,zip(*need)))
    lists = frozenset.union(*active)
    w = len(y)-1
    M = solve(y,needs,lists,None)
    assert int(record['lists']) == M
    sizes, bounded = {}, {}
    residual = tuple(x if x > z else 0 for x,z in zip(needs,best_bounded(y)))
    for d in LIMITS:
        value = solve(y,needs,lists,w if d == 'all' else d)
        assert int(record['checks_'+str(d)]) == value
        sizes[d] = value
        bounded[d] = solve(y,residual,lists,w if d == 'all' else d)
        assert int(record['bounded_'+str(d)]) == bounded[d]
    for col, count, d in (('fetch_all',sizes['all'],w),('fetch_chord',M,None),
                          ('fetch_bounded_all',bounded['all'],w)):
        query = tuple(int(i)-a for i in record[col].split())
        assert len(query) == count == len(set(query)) and all(0 < j < w for j in query)
        assert valid(y,offers,query,d,col == 'fetch_bounded_all')
    if record.get('design') == 'binding':
        special(y,needs,lists)
        for d,p in sizes.items():
            restricted(y,M,p,bounded[d])
            assert p-bounded[d] <= 4
        assert all(min(z,M+1) == min(w-1,M+1) for z in sizes.values())
        if y[-2] <= 6:
            for d,z in sizes.items():
                r = w if d == 'all' else d
                rest = sum((n-int(v != y[0])+r)//(r+1)
                           for v,n in Counter(y[1:-1]).items())
                assert z == M+rest
    return M, sizes, bounded


def empirical():
    separate, pooled = read_empirical()
    totals = defaultdict(Counter)
    print('Separate and pooled contracts:', len(separate),len(pooled))
    for row in read('Limits/portable/Separate'):
        k,a,c,b = row['key'],int(row['a']),int(row['c']),int(row['b'])
        x,y,main,band,tags,u = separate.pop((k,a,c,b))
        assert (x,main,band) == tuple(int(row[j]) for j in ('x','main','band'))
        M,sizes,bounded = audit(row,y,(u,),a)
        for tag in tags:
            for d,p in sizes.items():
                totals[tag,'separate',str(d)][M,p,1,bounded[d]] += 1
    classes = Counter()
    for row in read('Limits/portable/Pooled'):
        tag,k,a,c = row['design'],row['key'],int(row['a']),int(row['c'])
        terms = pooled.pop((tag,k,a,c))
        assert len(terms) == int(row['windows'])
        ys,offers = zip(*terms)
        assert len(set(ys)) == 1
        M,sizes,bounded = audit(row,ys[0],offers,a)
        if tag == 'binding':
            height = ys[0][0]
            classes[0 if height < c-a else 1 if height <= 6*(c-a) else 2] += 1
        for d,p in sizes.items():
            totals[tag,'pooled',str(d)][M,p,len(terms),bounded[d]] += 1
    assert not separate and not pooled
    assert classes == {0:2745, 1:1280, 2:51}
    print('Pooled edge counts by slope:', sorted(classes.items()))
    return totals


def tariffs(totals):
    remaining = {(k,Fraction(2)**i,g,h) for k in totals for i in range(-2,5)
                 for g in (0,1,4) for h in (0,1,4)}
    n = len(remaining)
    for row in read('Limits/portable/Costs'):
        key = row['design'],row['scope'],row['radius']
        alpha,g,h = Fraction(row['alpha']),int(row['g']),int(row['h'])
        remaining.remove((key,alpha,g,h))
        z = Counter()
        for (m,p,t,s),k in totals[key].items():
            premium = (p-m)*(1+g)
            C = alpha+g
            baseline = m*(1+g+h)
            need = C+(s-m)*(1+g)
            z.update(bounded_wins=k*(need < premium),bounded_ties=k*(need == premium),
                     bounded_only=k*(baseline+need),bounded_choose=k*(baseline+min(need,premium)),
                     windows=k*t,purchases=k,lists=k*m,price_cheaper=k*(C < premium),
                     points_cheaper=k*(C > premium),ties=k*(C == premium),
                     choose=k*(baseline+min(C,premium)),chord_only=k*(baseline+C),
                     points_only=k*(baseline+premium))
        z['lower_uniform'] = min(z['points_only'],z['chord_only'])
        assert all(Fraction(row[name]) == value for name,value in z.items())
    assert not remaining
    print('Independently verified charge rows:', n)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O.')
    small()
    tariffs(empirical())
