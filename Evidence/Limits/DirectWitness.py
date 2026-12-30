"""Construct minimum point evidence for a fixed optimal pair on one edge (S61).

Requires the S59 audit with its chord proof and positive optimum. Positions
passed to the solver are counted from the left supported budget, as in S58.
Prices are integer ticks. No array of interior heights is supplied or built.
The separate joint option may replace the proposed pair by a tied optimum.
"""
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from math import gcd
from pathlib import Path

from Euclid import floor_min
from LogPairs import representatives, solve

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'direct'
FEES = (300, 1300, 190)
BOUNDARY = ((7, 27, 7), (8, 28, 7), (20, 40, 7), (191, 760, 190))


def construct(w, m, x, U, pair, loss, L=300, H=1300, B=190, *, joint=False):
    """Minimum witness set under the given optimal pair and, optionally, ties.

    The supplied pair and its positive claim are checked as part of the
    construction. All test and construction indices below are distances
    from the compulsory endpoint unless marked as budget positions.
    """
    e = Q(loss)
    assert 0 < x < U < w and m*x >= w and 0 < e < B <= L and H-L >= 3*B-1
    p = m//w
    if H >= B*(p+2):
        anchor, direction, t = x, 1, L
    else:
        assert L <= B*(p-1) and p >= 2
        anchor, direction, t = U, -1, H
    assert len(set(pair)) == 2 and anchor in pair and min(pair) >= x and max(pair) <= U

    def budget(i):
        return anchor + direction*i

    def costs(j):
        return t*j - B*(m*j//w)

    def D(i):
        return costs(anchor) - costs(budget(i))

    cache = {}

    def winner(u, far=False):
        """Extreme attaining distance for the full envelope at displacement u."""
        if (u, far) not in cache:
            rate = t + direction*u
            assert L <= rate <= H
            scale = U-x+1
            signed = -direction if far else direction
            a = rate.numerator*scale + signed
            b = -B*rate.denominator*scale
            k, _ = floor_min(a, b, m, m*x, w, U-x)
            cache[u, far] = abs(x+k-anchor)
        return cache[u, far]

    a = winner(0)
    A = D(a)
    assert A > e
    f = costs(budget(a))
    # Each block has width B in endpoint cost. Keep the nearest distance
    # for each attainable saving, including the second block for the tests.
    pool = []
    for start in (f, f+B):
        for _, j in representatives(w, m, x, U, t, B, direction == 1, start):
            i = abs(j-anchor)
            if D(i) > 0:
                pool.append((D(i), Q(D(i), i), i))
    assert pool[0][2] == a and len(pool) <= 2*B//gcd(t, B)

    def critical(z):
        # Strict inequality is essential when a rival just reaches e at u=0.
        return max(r for d, r, j in pool if d > z-e)

    def passes(W):
        z = max(map(D, W))
        if z < e:
            return False
        r = critical(z)
        return max(D(i)-i*r for i in W) >= e

    def assess(s, supplied=False):
        d = D(s)
        if not (d > 0 and A-d <= e):
            assert not supplied
            return None
        u = Q(d, s)
        h = winner(u, far=True)
        g = D(h)-h*u
        if max(A-d, g) != e:
            assert not supplied
            return None
        # Test only the extreme representative of each of the two ways
        # the proposed pair itself can reach the claimed regret.
        S = {0, s}
        possible = []
        for k, active, kind in ((a, A-d == e, 'endpoint'), (h, g == e, 'switch')):
            if active and k not in S and passes(S | {k}):
                possible.append((k, kind))
        if possible:
            W = S | {possible[0][0]}
            method = possible[0][1] if len(possible) == 1 else 'either'
        else:
            b = winner(critical(A))
            W = S | {a, b}
            assert len(W) == 4 and passes(W)
            method = 'four'
        return (len(W), tuple(sorted(map(budget, S))),
                tuple(sorted(map(budget, W))), method)

    s = max(abs(j-anchor) for j in pair)
    chosen = assess(s, supplied=True)
    direct_calls = len(cache)
    assert direct_calls <= 3
    result = dict(anchor=anchor, point_count=chosen[0], points=chosen[2],
                  method=chosen[3], direct_calls=direct_calls)
    if joint:
        # Include the supplied pair even if it was a farther endpoint tie.
        # The representative search suffices to minimize evidence, but
        # does not enumerate every optimal pair.
        valid = [chosen]
        tried = 0
        for d, _, j in pool:
            if d >= A-e:
                tried += 1
                if j != s:
                    other = assess(j)
                    if other:
                        valid.append(other)
        best = min(valid, key=lambda z: (z[0], z != chosen, z[1]))
        assert tried <= B//gcd(t,B)
        result.update(joint_count=best[0], joint_pair=best[1], joint_points=best[2],
                      representatives=tried, joint_calls=len(cache))
    return result


def read(name):
    with (ROOT / (name+'.csv')).open(encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def save(name, data):
    with (OUT / (name+'.csv')).open('w', encoding='utf8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def encode(values, a):
    return ' '.join(str(i+a) for i in values)


def record(design, key, a, w, m, x, U, fees, pair, loss):
    L, H, B = fees
    v = construct(w, m, x, U, pair, loss, L, H, B, joint=True)
    v['anchor'] += a
    for field in ('points', 'joint_pair', 'joint_points'):
        v[field] = encode(v[field], a)
    return dict(design=design, key=key, a=a, w=w, m=m, x=x+a, U=U+a,
                L=L, H=H, B=B, pair=encode(pair,a), loss=loss, **v)


def main():
    OUT.mkdir(exist_ok=True)
    support = defaultdict(dict)
    for z in read('../Release/tables/Curves'):
        if int(z['supported']):
            support[z['key']][int(z['j'])] = int(z['moves'])
    observations = []
    for z in read('four/Separate'):
        if z['design'] != 'inside':
            continue
        k = z['key']
        y = support[k]
        x, U = int(z['x']), int(z['U'])
        a = max(j for j in y if j < x)
        c = min(j for j in y if j > a)
        pair = tuple(int(i)-a for i in z['pair'].split())
        row = record('inside', k, a, c-a, y[a]-y[c], x-a, U-a,
                     FEES, pair, Q(z['loss_pence']))
        assert row['point_count'] == int(z['with_chord'])
        observations.append(row)
    for name in ('Stress', 'Scale'):
        table = []
        for z in read('logpairs/'+name):
            if not Q(z['exact']):
                continue
            pair = tuple(map(int, z['lists'].split()))
            params = (int(z[k]) for k in ('w', 'm', 'x', 'U'))
            table.append(record('broad' if name == 'Stress' else 'scale', z.get('s',''),
                                0, *params, FEES, pair, Q(z['exact'])))
        if name == 'Stress':
            observations.extend(table)
        else:
            scale = table
    # At equality in the strengthened width condition, check the selected
    # pair from S58. The independent check also tests every tied optimum.
    boundary_windows = 0
    for w in range(5,13):
        for m in range(1,6*w):
            if gcd(m,w) != 1:
                continue
            for x in range(1,w-2):
                for fees in BOUNDARY:
                    boundary_windows += 1
                    loss, pair, *_ = solve(w, m, x, w-1, *fees)
                    if loss:
                        observations.append(record('boundary', '', 0, w, m, x, w-1,
                                                   fees, pair, loss))
    counts = Counter()
    for z in observations + scale:
        counts[z['design'],z['point_count']] += 1
    assert counts['inside',3] == 382 and counts['inside',4] == 73
    assert counts['broad',3] == 3249 and counts['broad',4] == 264
    assert boundary_windows == 5712
    totals = []
    for name in ['inside','broad','boundary','scale']:
        group = [z for z in observations + scale if z['design']==name]
        def num(f,v):
            return sum(z[f]==v for z in group)
        totals.append(dict(design=name, positive=len(group),
                           three=num('point_count',3), four=num('point_count',4),
                           endpoint=num('method','endpoint'), switch=num('method','switch'),
                           either=num('method','either'), joint_three=num('joint_count',3),
                           joint_four=num('joint_count',4),
                           maximum_direct_calls=max(z['direct_calls'] for z in group),
                           maximum_representatives=max(z['representatives'] for z in group),
                           maximum_joint_calls=max(z['joint_calls'] for z in group)))
    print(*totals, sep='\n')
    save('Witnesses', observations)
    save('Scale', scale)
    save('Summary', totals)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    main()
