"""S63. Endpoint selection, verification and the length-dependent boundary.

Coordinates are measured from the left support. The optimization routine
uses the endpoint data, the two cuts and integer rate parameters only.
All maxima over prices refer to a real interval. No list is materialized.
"""
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from itertools import combinations, combinations_with_replacement
from math import gcd
from pathlib import Path

from Euclid import floor_min
from LogPairs import representatives

OUT = Path(__file__).resolve().parent / 'span'


def threshold(N, B):
    assert N >= 2 and B >= 1
    return B + 2*(B*(N-1)//N) + 1


def solve(w, m, x, U, L, H, B):
    """Return optimal loss, budgets, point evidence and forced endpoint.

    Positive losses assume the S59.1 audit with a chord. When loss is
    zero we return an empty witness tuple and make no certificate claim.
    """
    N = U-x
    assert 0 < x < U < w and m > 0 and L >= B and H-L >= threshold(N,B)
    p, E = m//w, B*(N-1)//N
    if x*m < w:
        return 0, (), (), None
    if H >= B*(p+1) + E+1:
        j0, direction, t = x, 1, L
    else:
        assert L <= B*p-E-1 and p >= 2
        j0, direction, t = U, -1, H

    def budget(i):
        return j0+direction*i

    def bill(j):
        return t*j-B*(m*j//w)

    def D(i):
        return bill(j0)-bill(budget(i))

    def winner(u, far=False):
        # Break a tie toward the nearest (or farthest) distance.
        a = t*u.denominator+direction*u.numerator
        delta = -direction if far else direction
        k, _ = floor_min(a*(N+1)+delta, -B*u.denominator*(N+1),
                         m, m*x, w, N)
        return abs(x+k-j0)

    a = winner(0)
    A = D(a)
    if not A:
        return 0, (j0,), (), j0
    pool, records = [], []
    f = bill(j0)-A
    for z in (f, f+B):
        for _, j in representatives(w, m, x, U, t, B, direction == 1, z):
            i = abs(j-j0)
            if not i or D(i) <= 0:
                continue
            r = Q(D(i), i)
            pool.append((D(i), r))
            if z == f and (not records or records[-1][1] < r):
                records.append((A-D(i), r, i))
    assert records[0][2] == a
    lo, hi = 0, len(records)
    best = None
    while lo < hi:
        mid = (lo+hi)//2
        gap, r, i = records[mid]
        h = winner(r, True)
        switch = D(h)-h*r
        current = max(switch,gap), i, h
        if best is None or current < best:
            best = current
        if gap >= switch:
            hi = mid
        else:
            lo = mid+1
    e, s, h = best
    S = {0, s}

    def positions(W):
        return tuple(sorted(budget(i) for i in W))

    assert 0 <= e <= Q(B*(N-1), N)
    if not e:
        return 0, positions(S), (), j0

    def R(z):
        return max(r for d, r in pool if d > z-e)

    def passes(W):
        return max(Q(D(i)-e,i) for i in W if i) >= R(max(map(D,W)))

    for k in (a,h):
        W = S | {k}
        if passes(W):
            assert len(W) == 3
            break
    else:
        W = S | {a, winner(R(A))}
        assert len(W) == 4 and passes(W), (w,m,x,U,L,H,B,e,W)
    return e, positions(S), positions(W), j0


def construction(N,B):
    """S49 two grades and the S63 halfway target at 90 percent capacity."""
    E = B*(N-1)//N
    w = 10*N+1
    m = 2*w+10
    K = 2*w+m
    G = w+m+2
    b = 9*G//10
    L, H = 2*B-E, 3*B+E
    assert w+m <= G <= K and gcd(m,w) == 1
    assert b == w+m-m*N//w-N and w+m-b > 2*N
    assert H-L+1 == threshold(N,B)
    # The extrema lose B(N-1)/N. The intermediate pair loses E.
    assert all(m*(N+i)//w == 2*(N+i)+int(i>0) for i in range(N+1))
    return dict(N=N,B=B,spread=H-L+1,L=L,H=H,w=w,m=m,K=K,G=G,b=b,
                x=N,U=2*N,outer=Q(B*(N-1),N),interior=E)


def boundaries():
    counts = defaultdict(Counter)
    for w in range(4,12):
        for m in range(1,5*w):
            if gcd(w,m) != 1:
                continue
            for x in range(1,w-2):
                for U in range(x+2,w):
                    N = U-x
                    for B in (2,5,11,190):
                        T = threshold(N,B)
                        pivot = B*(m//w)-B*(N-1)//N
                        for L in sorted({B+1,30*B//19,pivot-1,pivot}):
                            if L < B:
                                continue
                            e, S, W, j = solve(w,m,x,U,L,L+T,B)
                            c = counts[B,N]
                            c['windows'] += 1
                            c['shorter'] += T < 3*B-1
                            c['free'] += j is None
                            c['left'] += j == x
                            c['right'] += j == U
                            c['positive'] += e > 0
                            c['three'] += len(W) == 3
                            c['four'] += len(W) == 4
    return [dict(B=B,N=N,spread=threshold(N,B),**c)
            for (B,N), c in sorted(counts.items())]


def supplement():
    """Inspect every singleton and pair in the free-list example."""
    # Table coordinates are absolute within the original edge.
    def loss(pair, predecessor):
        lines = [(j,47-32*j//15) for j in pair]
        if predecessor:
            lines.append((3,47))
        prices = {Q(2),Q(7)}
        for (i,v),(j,z) in combinations(lines,2):
            if i != j:
                t = Q(2*(v-z),j-i)
                if 2 < t < 7:
                    prices.add(t)
        return max(min(t*i+2*v for i,v in lines)-
                   min(t*j+2*(47-32*j//15) for j in range(1,15))
                   for t in prices)
    return [dict(i=i,j=j,paid_only=loss((i,j),False),with_free=loss((i,j),True))
            for i,j in combinations_with_replacement(range(1,15),2)]


def save(name, rows):
    with (OUT/(name+'.csv')).open('w', encoding='utf8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    OUT.mkdir(exist_ok=True)
    examples = [construction(n,b) for b in range(1,18) for n in range(2,11)]
    examples += [construction(n,190) for n in (2,3,5,10,20,86,189,190,191)]
    save('Family',examples)
    stats = boundaries()
    save('Boundary',stats)
    print({k:sum(z[k] for z in stats) for k in list(stats[0])[3:]})
    save('Free',supplement())


if __name__ == '__main__':
    main()
