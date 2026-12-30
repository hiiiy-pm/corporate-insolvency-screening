"""Buy an exact reserve under direct proof transfer of varying reach.

Use a single supported edge as the purchasing unit. The reviewer accepts
only the certificates specified in the online appendix. Endpoints are
given, point lists can move forward, and a paid point bound can travel
backwards by at most the indicated distance. No relaying through unpaid
caps. A verified chord proves all heights but supplies no interior list.
The restricted contract allows only audit slopes in the execution range.
The nearest allowed slope to the chord maximizes all point bounds jointly.

Run after Procure.py. All query decisions use integer arithmetic on
rounded forecasts. The last step checks them against observed heights.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'portable'
RADII = (0, 1, 2, 4, 8, 16, 'all')
PRICE4 = (1, 2, 4, 8, 16, 32, 64)  # quarter points


def read(name):
    with (ROOT / (name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def write(name, table):
    with (OUT / (name + '.csv')).open('w', encoding='utf8', newline='') as stream:
        tab = csv.DictWriter(stream, fieldnames=list(table[0]))
        tab.writeheader()
        tab.writerows(table)


def winners(y, x):
    """Strict lower-envelope pieces intersecting the open price interval."""
    v = []
    for j in range(x, len(y)):
        while len(v) >= 2:
            i, z = v[-2:]
            if (y[i] - y[z]) * (j - z) > (y[z] - y[j]) * (z - i):
                break
            v.pop()
        v.append(j)
    return [j for h, j in enumerate(v)
            if (h == 0 or 190*(y[v[h-1]]-y[j]) > 300*(j-v[h-1]))
            and (h+1 == len(v) or 190*(y[j]-y[v[h+1]]) < 1300*(v[h+1]-j))]


@lru_cache(None)
def requirements(w, m, u):
    """Relative budgets and moves. Right endpoint has zero excess moves."""
    y = tuple(m - j*m//w for j in range(w+1))
    x = next(j for j, r in enumerate(y) if r <= j+u)
    assert 0 < x < w
    active = winners(y, x)
    assert active
    lists = frozenset((y.index(y[i]), i) for i in active if 0 < y[i] < m)
    # Knots are pairs (numerator, denominator) for the full rate, in pence.
    knots = [(300, 1), (1300, 1)]
    knots += [(190*(y[i]-y[j]), j-i) for i, j in zip(active, active[1:])]
    costs = [(p, d, min(p*i + 190*d*y[i] for i in active)) for p, d in knots]
    proof, residual = set(), set()
    # Full unit price times w, clamped to the execution range.
    pstar = max(300*w, min(190*m, 1300*w))
    anchor = min(190*m*w, pstar*w)
    for j in range(1, w):
        # Integer height enough to make j infeasible or no cheaper than F.
        need = min(u+j+1, max(-((j*p-f)//(190*d)) for p, d, f in costs))
        if need > 0:
            assert need <= y[j]
            t = j
            while t+1 < w and y[t+1] >= need:
                t += 1
            proof.add((j, t))
            bounded = -((j*pstar-anchor)//(190*w))
            if need > bounded:
                residual.add((j, t))
    return x, lists, frozenset(proof), frozenset(residual)


def stab(intervals):
    """Selected points plus disjoint triggering intervals certify optimality."""
    last = -1
    points = []
    for i, j in sorted(intervals, key=lambda x: (x[1], x[0])):
        if i > last:
            assert j >= i
            points.append(j)
            last = j
    return tuple(points)


def summarize(terms, offset):
    supply, proof, residual = terms
    schedules, bounded = {}, {}
    for d in RADII:
        intervals = proof if d == 'all' else {(i, min(j, i+d)) for i, j in proof}
        schedules[d] = stab(supply | intervals)
        left = residual if d == 'all' else {(i,min(j,i+d)) for i,j in residual}
        bounded[d] = stab(supply | left)
    base = stab(supply)
    counts = [len(schedules[d]) for d in RADII]
    assert counts == sorted(counts, reverse=True) and counts[-1] >= len(base)
    out = {'lists': len(base)}
    out.update({'checks_'+str(d): len(schedules[d]) for d in RADII})
    out['fetch_chord'] = ' '.join(str(offset+i) for i in base)
    out['fetch_all'] = ' '.join(str(offset+i) for i in schedules['all'])
    for d in RADII:
        assert len(base) <= len(bounded[d]) <= len(schedules[d])
        out['bounded_'+str(d)] = len(bounded[d])
    out['fetch_bounded_all'] = ' '.join(str(offset+i) for i in bounded['all'])
    return out


def totals(hist):
    table = []
    for (design, scope, radius), groups in sorted(hist.items(), key=lambda x: str(x[0])):
        for p4 in PRICE4:
            for g in (0, 1, 4):
                for h in (0, 1, 4):
                    a, c = 4*(1+g), p4+4*g
                    z = Counter()
                    for (windows, n, m, s), k in groups.items():
                        point = a*n + 4*h*m
                        chord = c + (a+4*h)*m
                        bounded = c + a*s + 4*h*m
                        assert bounded >= chord
                        z.update(bounded_only=k*bounded, bounded_choose=k*min(point,bounded),
                                 bounded_wins=k*(bounded < point), bounded_ties=k*(bounded == point),
                                 windows=k*windows, purchases=k, lists=k*m,
                                 price_cheaper=k*(chord < point), ties=k*(chord == point),
                                 points_cheaper=k*(chord > point),
                                 points_only=k*point, chord_only=k*chord,
                                 choose=k*min(point, chord))
                    assert z['price_cheaper'] + z['ties'] + z['points_cheaper'] == z['purchases']
                    assert z['choose'] <= min(z['points_only'], z['chord_only'])
                    row = dict(design=design, scope=scope, radius=radius, alpha=p4/4, g=g, h=h)
                    for name in ('windows','purchases','lists','price_cheaper','ties','points_cheaper'):
                        row[name] = z[name]
                    for name in ('points_only','chord_only','choose'):
                        row[name] = z[name]/4
                    row['lower_uniform'] = min(row['points_only'], row['chord_only'])
                    for name in ('bounded_only','bounded_choose'):
                        row[name] = z[name]/4
                    for name in ('bounded_wins','bounded_ties'):
                        row[name] = z[name]
                    table.append(row)
    return table


def main():
    OUT.mkdir(exist_ok=True)
    cases = {r['key']: r for r in read('../Release/tables/Cases')}
    curves = defaultdict(list)
    for r in read('../Release/tables/Curves'):
        curves[r['key']].append(int(r['moves']))
    hist = defaultdict(Counter)
    pooled = defaultdict(lambda: [set(), set(), set(), 0])
    separate, shared = [], []

    def count(design, scope, windows, values):
        for radius in RADII:
            hist[design, scope, radius][windows, values['checks_'+str(radius)], values['lists'], values['bounded_'+str(radius)]] += 1

    for row in read('procure/Edges'):
        key = row['key']
        a, c, b = (int(row[z]) for z in ('a','c','b'))
        y = curves[key]
        w, m, u = c-a, y[a]-y[c], b+int(cases[key]['D'])+a-y[c]
        x, supply, proof, residual = requirements(w, m, u)
        value = summarize((supply, proof, residual), a)
        # Validation only. The planning step above uses the endpoint forecast.
        assert all(y[a+j] == y[a]-j*m//w for j in range(w+1))
        assert a+x == int(row['x'])
        assert value['lists'] == int(row['keep0']) and value['checks_0'] == int(row['checks0'])
        separate.append(dict(key=key, a=a, c=c, b=b, x=a+x, main=row['main'], band=row['band'], **value))
        pop = {'history':'history', 'vintage':'intake'}[cases[key]['pop']]
        for design in ['binding',pop] + [d for d in ('main','band') if int(row[d])]:
            count(design, 'separate', 1, value)
            group = pooled[design, key, a, c]
            group[0].update(supply)
            group[1].update(proof)
            group[2].update(residual)
            group[3] += 1

    for (design, key, a, c), (supply, proof, residual, n) in sorted(pooled.items()):
        value = summarize((supply, proof, residual), a)
        count(design, 'pooled', n, value)
        shared.append(dict(design=design, key=key, a=a, c=c, windows=n, **value))

    write('Separate', separate)
    write('Pooled', shared)
    table = totals(hist)
    write('Costs', table)
    print('Decisions, pooled designs, cost rows:', len(separate), len(shared), len(table))
    for z in table:
        if z['design'] == 'binding' and z['g'] == z['h'] == 0 and z['alpha'] == 4:
            print(z['scope'], z['radius'], z['points_only'], z['choose'], z['price_cheaper'])


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O.')
    main()
