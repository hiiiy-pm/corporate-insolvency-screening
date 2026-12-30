"""Pair each rule with two implementations of its price-interval calculations.

Run after Portfolio.py. All computations are deterministic. Clocks and peak
allocations are measured separately by TimeEqual.py at the package root.
"""
from collections import defaultdict, Counter
from fractions import Fraction
from pathlib import Path
import csv

import Portfolio as P

OUT = Path(__file__).resolve().parent / 'equalwork'
RULES = ('First', 'Left', 'Hull')
OLD = dict(First='priority', Left='raw', Hull='hull', Mix='mix')


def write(name, records):
    with (OUT / (name + '.csv')).open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def test_inputs():
    cases = {z['key']: z for z in P.load('../Release/tables/Cases')}
    curves = defaultdict(list)
    for row in P.load('../Release/tables/Curves'):
        y = curves[row['key']]
        assert int(row['j']) == len(y)
        y.append(int(row['moves']))
    records = []
    for z in P.load('portfolio/Distinct'):
        if z['split'] == 'early':
            continue
        n, a = int(z['caps']), int(z['start'])
        i = a-int(cases[z['key']]['D'])
        y = tuple(curves[z['key']][i:i+n])
        step = dict(full=1, quarter=4, ends=n)[z['seed']]
        u = tuple(y[j-j%step] for j in range(n-1))+(y[-1],)
        l = (y[0],)+(y[-1],)*(n-1)
        assert len(y) == n
        records.append((z, y, u, l))
    assert len(records) == 1344
    return records


def original_inputs():
    lookup = {tuple(row[k] for k in P.keys): row for row in P.load('classify/Replay')}
    return [(lookup[key], y, u, l) for key, y, u, l in P.batch()]


def select():
    choice, _ = P.fit(P.distinct())
    return {seed: ('First' if x == 'priority' else 'Left') for seed, x in choice.items()}


def choose(u, l, first, arm, vertices):
    """Compare each candidate against every cap or against strict vertices.

    The envelope query min_j (U_j + t*j) has the same value on the strict
    vertices at every t. Hence all open intervals used by a fixed rule are
    identical. First and Left always target U_i. Only Hull targets W_i.
    Compute the same complete rounded chain for every vertex implementation.
    """
    n = len(u)
    z = u[first]-1
    if (u[first-1]-z)*(n-1-first) <= z-u[-1]:
        return first, 0, 0
    if vertices or arm == 'Hull':
        w, chain = P.round_chain(u)
    if arm == 'Hull':
        if w[first] < u[first]:
            return first, 0, 0
        target = w
    else:
        target = u
    indices = chain if vertices else range(n)
    cells = []
    scale = n*n
    for i in range(first, n-1):
        if l[i] >= target[i]:
            continue
        z = target[i]-1
        x, d, r, h = 0, 1, u[0]-z, i
        for j in indices:
            if j < i:
                if (u[j]-z)*h < r*(i-j):
                    r, h = u[j]-z, i-j
            elif j > i and (z-u[j])*d > x*(j-i):
                x, d = z-u[j], j-i
                if x*h >= r*d:
                    break
        if x*h < r*d:
            cells.append((i,x*scale//d,r*scale//h,x,d,r,h))
        elif i == first:
            return i, 0, 0
    if arm == 'First':
        i, _, right, _, _, r, h = min(cells, key=lambda z:z[2])
        _, _, _, x, d, _, _ = max((c for c in cells if c[1] < right), key=lambda z:z[1])
        return i, x*h+r*d, 2*d*h
    i, _, _, x, d, _, _ = max(cells, key=lambda z:z[1])
    return i, x*scale+d, d*scale


def simulate(y, u, l, arm, vertices, trace=None):
    u, l = list(u), list(l)
    first = 1
    points = prices = 0
    n = len(y)
    while True:
        while first < n and l[first] == u[first]:
            first += 1
        if first == n:
            return points, prices, tuple(u)
        i, s, t = choose(u, l, first, arm, vertices)
        j, value = P.response(y, i, s, t)
        if trace is not None:
            trace.append((i, Fraction(s,t) if t else None, j, value))
        if t:
            prices += 1
            for h in range(n):
                l[h] = max(l[h], value+(s*(j-h)+t-1)//t)
        else:
            points += 1
            l[j] = value
        while j < n and u[j] > value:
            u[j] = value
            j += 1
        assert points+prices <= 2*n


def audit():
    prior = select()
    rows, sums = [], []
    for sample, records in [('original', original_inputs()), ('test', test_inputs())]:
        counts = defaultdict(Counter)
        for index, (z,y,u,l) in enumerate(records):
            rules = RULES if sample == 'original' else (*RULES, 'Mix')
            stored = {}
            for rule in rules:
                arm = prior[z['seed']] if rule == 'Mix' else rule
                if arm not in stored:
                    direct, vertex = [], []
                    a = simulate(y, u, l, arm, False, direct)
                    b = simulate(y, u, l, arm, True, vertex)
                    assert direct == vertex and a == b and a[2] == y
                    old = []
                    c = P.simulate(u, l, OLD[arm], lambda i,s,t:P.response(y,i,s,t), old)
                    assert old == direct and a == c
                    stored[arm] = a[:2]
                p,q = stored[arm]
                assert p == int(z[OLD[rule]+'_points']) and q == int(z[OLD[rule]+'_prices'])
                if rule == 'Mix':
                    assert z['choice'] == OLD[arm]
                rows.append(dict(sample=sample,index=index,pop=z['pop'],key=z['key'],
                                 seed=z['seed'],start=z.get('start',''),caps=len(y),rule=rule,
                                 chosen=arm,points=p,prices=q,total=p+q,identical=1))
                counts[rule].update(starts=1,active=int(u!=l),points=p,prices=q,total=p+q)
        for rule, counter in counts.items():
            sums.append(dict(sample=sample,rule=rule,**counter))
            print(sample,rule,dict(counter),flush=True)
    OUT.mkdir(exist_ok=True)
    write('Identity',rows)
    write('Summary',sums)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    audit()

