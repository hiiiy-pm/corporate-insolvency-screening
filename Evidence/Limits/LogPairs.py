"""Two additional lists with two caps on one certified rounded edge (S58).

No access to interior observations in solve(). Coordinates are relative to the
left end of the original edge. Costs omit the common vertical and horizontal
terms. The default run writes deterministic tables. --timing only prints JSON.
"""
import argparse
import csv
from bisect import bisect_right
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import combinations, product
from math import gcd
from pathlib import Path

from Euclid import floor_min
from Ceilings import chain, score

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'logpairs'
FEES = (300, 1300, 190)
WIDTHS = (17, 31, 47, 101)


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def save(name, data):
    with (OUT / (name+'.csv')).open('w', encoding='utf8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def representatives(w, m, x, U, t, B, low, value):
    """Return (excess, index) in increasing excess. No interior scan."""
    d = gcd(t, B)
    s = B//d
    inv = pow(t//d, -1, s)
    D = t*w-B*m
    # -B < t*j - B*m*j/w - z <= 0, and t*j == z modulo B.
    for diff in range(0, B, d):
        z = value+diff
        if D > 0:
            a = max(x, (z-B)*w//D+1)
            c = min(U, z*w//D)
        elif D < 0:
            a = max(x, -((-z*w)//D))
            c = min(U, -(((B-z)*w)//D)-1)
        elif 0 <= z < B:
            a, c = x, U
        else:
            continue
        if a > c:
            continue
        r = (z//d)*inv % s
        j = a+(r-a) % s if low else c-(c-r) % s
        if a <= j <= c:
            yield diff, j


def solve(w, m, x, U, L=300, H=1300, B=190, method='log'):
    """Return (loss, paid indices, initial pairs, undominated, evaluated).

    log uses arithmetic representatives and bisection. With a narrow band
    the fallback tests the Cartesian product. raw uses the Cartesian product
    throughout. scan and scanbin reconstruct the full clip for comparison.
    hybrid uses scanbin up to the larger residue count and log thereafter.
    Counts include singleton decisions, exclude endpoint preprocessing and
    count nothing if the free list solves the problem.
    """
    assert 0 < x <= U < w and m > 0 and H >= L >= B > 0
    if m*x < w:
        return 0, (), 0, 0, 0

    def y(j):
        return -(m*j//w)

    if method == 'hybrid':
        bands = max(B//gcd(t, B) for t in (L, H))
        method = 'scanbin' if U-x+1 <= bands else 'log'

    if method in ('scan', 'scanbin'):
        # Reconstruct all heights once. Store the strict chain for pricing.
        Y = [y(i) for i in range(x, U+1)]
        vertices = []
        for j, v in enumerate(Y):
            while len(vertices) > 1:
                i, k = vertices[-2:]
                if (Y[i]-Y[k])*(j-k) > (Y[k]-v)*(k-i):
                    break
                vertices.pop()
            vertices.append(j)

        def price(p, den):
            return min(p*(j+x)+B*den*Y[j] for j in vertices)

        def pool(t, low, value):
            keep = {}
            ids = range(len(Y)) if low else reversed(range(len(Y)))
            for i in ids:
                gap = t*(x+i)+B*Y[i]-value
                if gap < B:
                    keep.setdefault(gap, x+i)
            return sorted(keep.items())
    else:
        def price(p, den):
            i, _ = floor_min(p, -B*den, m, m*x, w, U-x)
            j = x+i
            return p*j+B*den*y(j)

        def pool(t, low, value):
            return list(representatives(w, m, x, U, t, B, low, value))

    f, g = price(L, 1), price(H, 1)
    low, high = pool(L, True, f), pool(H, False, g)
    n = len(low)*len(high)
    if H-L < 4*B or method in ('raw', 'scan'):
        # Each retained pair is tested at both endpoints and any switch.
        best = None
        for (_, j), (_, k) in product(low, high):
            a, c = sorted((j, k))
            loss = max(min(L*j+B*y(j), L*k+B*y(k))-f,
                       min(H*j+B*y(j), H*k+B*y(k))-g)
            den = c-a
            p = B*(y(a)-y(c))
            if L*den < p < H*den:
                loss = max(loss, Q(p*a+B*den*y(a)-price(p, den), den))
            pair = (a,) if a == c else (a, c)
            best = min(best, (loss, len(pair), pair)) if best else (loss, len(pair), pair)
        return best[0], best[2], n, n, n

    # The compulsory anchor is read from the endpoint pools.
    if high == [(0, x)]:
        anchor, t, v, pool = x, L, f, low
    else:
        assert low == [(0, U)]
        anchor, t, v, pool = U, H, g, high
    A = t*anchor+B*y(anchor)-v
    if not A:
        return 0, (anchor,), n, 1, 1

    # Endpoint gap increases, so only strict records in D_j/j can survive.
    front = []
    num, denom = 0, 1
    for gap, j in pool:
        distance = abs(j-anchor)
        saving = A-gap
        if saving*denom > num*distance:
            front.append((gap, j))
            num, denom = saving, distance

    left, right = 0, len(front)
    best = None
    seen = 0
    while left < right:
        mid = (left+right)//2
        gap, j = front[mid]
        a, c = sorted((anchor, j))
        den = c-a
        p = B*(y(a)-y(c))
        assert L*den < p < H*den
        switch = p*a+B*den*y(a)-price(p, den)
        loss = max(gap, Q(switch, den))
        z = (loss, (a, c))
        if best is None or z < best:
            best = z
        seen += 1
        if gap*den >= switch:
            right = mid
        else:
            left = mid+1
    assert seen <= len(front).bit_length()
    return best[0], best[1], n, len(front), seen


def frames():
    """The historical and intake stress windows. Endpoints are the solver input."""
    y, support = defaultdict(list), defaultdict(list)
    for r in read(ROOT.parent/'Release'/'tables'/'Curves.csv'):
        key = r['key']
        y[key].append(int(r['moves']))
        if int(r['supported']):
            support[key].append(int(r['j']))
    for r in read(ROOT/'ceilings'/'Plans.csv'):
        if r['design'] != 'inside':
            continue
        key, x, U = r['key'], int(r['x']), int(r['U'])
        k = bisect_right(support[key], x)
        a, c = support[key][k-1:k+1]
        yield (c-a, y[key][a]-y[key][c], x-a, U-a), r, a


def local():
    for r in read(ROOT/'ceilings'/'Fifth.csv'):
        if r['design'] == 'constructed':
            yield tuple(int(r[v]) for v in ('w', 'm', 'x', 'U')), r


def broad():
    for w in WIDTHS:
        for m in range((300*w+189)//190, 1300*w//190+1):
            if gcd(m, w) == 1:
                for j in (3, 5, 7, 9):
                    yield w, m, w//10, j*w//10


def scaled(s):
    n = 2**s
    w, m = 19*n+1, 30*n+2
    return w, m, w//10, 9*w//10


def tariffs():
    for L, H, B in [(1, 5, 1), (11, 55, 11), (300, 1060, 190),
                     (300, 1300, 190), (301, 1301, 190), (380, 1140, 190),
                     (300, 1059, 190), (300, 470, 190), (545, 640, 190),
                     (299, 465, 190), (300, 301, 190), (760, 760, 190)]:
        yield L, H, B



def simple(w, m, x, U, near):
    """Fixed proposal alone and with all pairs within two of the ends.

    Returns losses in pence. x,U-1 is reported separately only when distinct.
    y_0 = 0. At the smallest revision capacity giving x, the free predecessor
    costs t*(x-y_x). It remains available to every candidate when executable.
    """
    import Ceilings as C
    y = tuple(-(m*i//w) for i in range(x, U+1))
    ref = tuple((i, y[i]) for i in C.active(y))
    held = ((-y[0], 0),) if -y[0] < len(y) else ()

    def score(i, j):
        return C.score(((i, y[i]), (j, y[j]))+held, ref)

    right = score(0, U-x-1) if U-x >= 2 else None
    if not near:
        return right, None
    ids = [i for i in range(U-x+1) if min(i, U-x-i) <= 2]
    return right, min(score(i, j) for i, j in combinations(ids, 2))



def five_rule(w, m, x, U):
    """Cheaper early exit on zero for the five proposals, without any oracle."""
    if m*x < w:
        return 0, ()
    y = [-(m*j//w) for j in range(x, U+1)]
    final = len(y)-1
    free = ((-y[0], 0),) if -y[0] <= final else ()
    h = chain(enumerate(y))
    target = [v for k,v in enumerate(h)
              if (not k or 190*(h[k-1][1]-v[1]) > 300*(v[0]-h[k-1][0]))
              and (k+1==len(h) or 190*(v[1]-h[k+1][1]) < 1300*(h[k+1][0]-v[0]))]
    if len(target) <= 2:
        return 0, tuple(x+j for j,_ in target)
    def risk(pair):
        return score(free+tuple((j,y[j]) for j in pair), target)
    proposals = [(target[0][0], target[1][0]), (0, final),
                 (target[0][0], target[-1][0]), (0, final-1)]
    i = min(range(final+1), key=lambda j:risk((j,)))
    proposals.extend((i,j) for j in range(final+1) if i!=j)
    val, pair = min((risk(p), tuple(sorted(p))) for p in proposals)
    return val, tuple(x+j for j in pair)


def report():
    import Ceilings as C
    from Precision import choices
    OUT.mkdir(exist_ok=True)
    totals = defaultdict(Counter)

    def record(key, arg, sol, four, right, near):
        exact, pair, n, nd, checked = sol
        five = min(four, right) if right is not None else four
        edge = min(four, near) if near is not None else four
        assert not (near is None and four > exact)
        assert exact <= edge <= five <= four
        assert five_rule(*arg)[0] == five
        assert solve(*arg, method='hybrid') == sol
        c = totals[key]
        c['windows'] += 1
        c['positive'] += int(exact > 0)
        c['four_miss'] += int(four > exact)
        c['five_miss'] += int(five > exact)
        c['right_eligible'] += int(right is not None)
        c['right_miss'] += int(right is not None and right > exact)
        c['near_miss'] += int(edge > exact)
        c['max_five_excess'] = max(c['max_five_excess'], five-exact)
        c['free'] += int(not pair)
        c['scan'] += n
        c['pareto'] += nd
        c['binary'] += checked
        c['max_scan'] = max(c['max_scan'], n)
        c['max_pareto'] = max(c['max_pareto'], nd)
        c['max_binary'] = max(c['max_binary'], checked)
        assert n <= 19 and checked <= 5
        return five, edge

    for arg, r, a in frames():
        sol = solve(*arg)
        assert sol[0] == Q(r['exact'])
        assert len(sol[1]) == len(r['exact_lists'].split())
        four = Q(r['best'])
        right, near = simple(*arg, four > sol[0])
        record('inside', arg, sol, four, right, near)
    for arg, r in local():
        sol = solve(*arg)
        assert sol[0] == Q(r['exact'])
        record('local', arg, sol, Q(r['four']), Q(r['right']), Q(r['edge2']))

    data = []
    for arg in broad():
        w, m, x, U = arg
        Y = [w+m-(m*j//w) for j in range(w+1)]
        b = Y[x]-x
        G = (10*b+8)//9
        assert w+m <= G <= 2*w+m and 9*G//10 == b
        y, held = choices(Y, [0, w], x, U, b)
        rules = C.solve(y, held)[1]
        sol = solve(*arg)
        assert sol[0] == rules['exact'][0]
        right, near = simple(*arg, True)
        four = rules['best'][0]
        five, edge = record('w'+str(w), arg, sol, four, right, near)
        record('broad', arg, sol, four, right, near)
        data.append(dict(w=w, m=m, x=x, U=U, G=G, b=b,
                         **{k: rules[k][0] for k in ('filtered','greedy','ends','prices')},
                         four=four, right=right, five=five, near=edge, exact=sol[0],
                         lists=' '.join(map(str, sol[1])), scan=sol[2], pareto=sol[3],
                         binary=sol[4]))

    summary = [dict(design=k, **v) for k, v in totals.items()]
    save('Summary', summary)
    save('Stress', data)
    print(*summary, sep='\n', flush=True)

    scale = []
    for s in (5, 9, 13, 16, 20, 30, 60, 120):
        arg = scaled(s)
        w, m, x, U = arg
        exact, pair, n, nd, seen = solve(*arg)
        assert n == 19 and seen <= 5 and solve(*arg, method='raw')[0] == exact
        if s <= 16:
            assert solve(*arg, method='scan')[0] == exact
        scale.append(dict(s=s, w=w, m=m, x=x, U=U, positions=U-x+1, scan=n,
                          pareto=nd, binary=seen, exact=exact, lists=' '.join(map(str, pair))))
    save('Scale', scale)

    alt = []
    for L, H, B in tariffs():
        a, b = B//gcd(L, B), B//gcd(H, B)
        limit = max(a, b) if H-L >= 4*B else a*b
        c = Counter()
        for w in range(3, 15):
            for m in range(1, 8*w):
                if gcd(w, m) > 1:
                    continue
                arg = (w, m, max(1,w//5), w-1, L, H, B)
                loss, pair, n, nd, seen = solve(*arg)
                assert solve(*arg, method='scan')[0] == loss
                assert n <= limit
                c['windows'] += 1
                c['positive'] += int(loss > 0)
                c['max_pairs'] = max(c['max_pairs'], n)
                c['max_checked'] = max(c['max_checked'], seen)
                c['checked'] += seen
        alt.append(dict(L=L, H=H, B=B, wide=int(H-L>=4*B), limit=limit, **c))
    save('Tariffs', alt)


def timing():
    """Compare exact methods on common clipped-edge inputs, without file I/O."""
    from time import perf_counter_ns
    from statistics import median
    import json
    import platform
    import sys
    import gc
    print(json.dumps(dict(platform=platform.platform(), python=sys.version,
                          processor=platform.processor())), flush=True)
    def compare(name, jobs, copies):
        names = ['scan','scanbin','raw','log','hybrid']
        if name in ('inside','broad'):
            names.append('five')
        runs = defaultdict(list)
        for method in names:
            if method == 'five':
                five_rule(*jobs[0])
            else:
                solve(*jobs[0], method=method)
        for k in range(len(names)):
            for method in names[k:]+names[:k]:
                gc.collect()
                start = perf_counter_ns()
                for _ in range(copies):
                    for spec in jobs:
                        if method == 'five':
                            five_rule(*spec)
                        else:
                            solve(*spec, method=method)
                delta = (perf_counter_ns()-start)/1e6/copies
                runs[method].append(delta)
        print(json.dumps(dict(design=name, windows=len(jobs), repeats=copies,
                              ms=runs, median_ms={k:median(v) for k,v in runs.items()})), flush=True)
    compare('inside', [arg for arg, _, _ in frames()], 1)
    compare('broad', list(broad()), 1)
    for s, copies in [(5, 100), (9, 40), (13, 5), (16, 1)]:
        compare(str(s), [scaled(s)], copies)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', action='store_true', help='print machine-dependent timing data only')
    if parser.parse_args().timing:
        timing()
    else:
        report()

