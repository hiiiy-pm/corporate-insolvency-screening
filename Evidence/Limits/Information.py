"""Exact budget recovery and Boolean lower bounds for Online Appendix S34.

Run python -B Limits/Information.py from Evidence after Limits/Fine.py.
Uses only the public construction. All witnesses and inequalities use
integers or rational arithmetic. No hidden instance parameter goes to search.
"""
from pathlib import Path
from fractions import Fraction as Q
from bisect import bisect_left
from itertools import accumulate, product
import csv
import random

HERE = Path(__file__).resolve().parent
OUT = HERE / 'information'
B = 10**6


def save(name, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def read(name):
    with (HERE / 'fine' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def interval(m, b):
    # Weakest scores: all 300. Strongest: minimum tail and/or maximum head.
    if b < 2*m:
        return 4*m-b, 4*m-b
    missing = 8*m-b
    return min(2*m, (5*missing-min(b, missing)+9)//10), min(2*m, (missing+1)//2)


def direct(m, b, prefix):
    if b < 2*m:
        return 4*m-b
    return min(2*m, (2400*m-prefix[b]+599)//600)


def search(lo, hi, feasible):
    path = []
    while hi > lo:
        d = (lo+hi)//2
        yes = feasible(d)
        path.append(f'{d}{"Y" if yes else "N"}')
        if yes:
            hi = d
        else:
            lo = d+1
    return lo, len(path), ' '.join(path)


def frontier(m, w):
    """Forward check independent of the inversion and the interval bounds."""
    assert len(w) == 8*m and sum(w) == 2400*m and min(w) >= 240 and max(w) <= 360
    prefix = list(accumulate(sorted(w, reverse=True), initial=0))
    r = [d+bisect_left(prefix, 2400*m-600*d) for d in range(2*m)]
    assert r[0] == 8*m and all(r[d] > 8*m-2*d for d in range(1, 2*m))
    r += [4*m]*(2*m+1)
    assert all(a >= b for a, b in zip(r, r[1:]))
    return prefix, r


def stress():
    ref = {(z['pattern'], int(z['m']), int(z['b'])): int(z['x']) for z in read('StressTasks')}
    records, spans = [], []
    for m in (1, 4, 8, 16, 64, 256):
        for b in range(8*m+1):
            lo, hi = interval(m, b)
            depth = (hi-lo).bit_length()
            spans.append(dict(m=m, b=b, L=lo, U=hi, count=hi-lo+1, depth=depth))
            # Check every possible answer and the worst path, with no prior
            # probabilities or access to the gains. The existence proof is
            # by k pairs, each replacing (300,300) by (240,360).
            possible = set()
            for k in range(min(b, 8*m-b)+1):
                x = 4*m-b if b < 2*m else min(2*m, (2400*m-300*b-60*k+599)//600)
                possible.add(x)
            assert possible == set(range(lo, hi+1))
            worst = 0
            for x in sorted(possible):
                ans, steps, _ = search(lo, hi, lambda d: d >= x)
                assert ans == x
                worst = max(worst, steps)
            assert worst == depth
        for tag, eta in [('flat',0), ('split30',30), ('split60',60), ('paired',None)]:
            rng = random.Random(70131+m)
            shifts = [eta if eta is not None else rng.randint(1,60) for _ in range(4*m)]
            w = [300+s*t for t in shifts for s in (1,-1)]
            prefix, r = frontier(m, w)
            for b in range(8*m+1):
                lo, hi = interval(m, b)
                x = direct(m, b, prefix)
                y, calls, path = search(lo, hi, lambda d: r[d]-d <= b)
                assert y == x == ref.pop((tag, m, b))
                assert r[x]-x <= b and (not x or r[x-1]-(x-1) > b)
                records.append(dict(pattern=tag, m=m, b=b, prefix=prefix[b],
                                    minimum=x, calls=calls, path=path))
    assert not ref and len(records) == 11192 and len(spans) == 2798
    save('Intervals', spans)
    save('Prefix', records)
    print('Prefix inverse and bounded bisection agree for all', len(records), 'tasks.')


def hidden():
    rows = []
    m = 256
    b = 6*m
    lo, hi = interval(m, b)
    for k in range(2*m+1):
        w = [360]*k+[300]*(8*m-2*k)+[240]*k
        prefix, r = frontier(m, w)
        x, calls, path = search(lo, hi, lambda d: r[d]-d <= b)
        assert x == direct(m, b, prefix) == m-k//10
        assert prefix[b] == 300*b+60*k
        rows.append(dict(m=m, b=b, k=k, minimum=x, calls=calls, path=path))
    assert {z['minimum'] for z in rows} == set(range(205,257))
    assert [sum(z['calls'] == j for z in rows) for j in (5,6)] == [120,393]
    save('Hidden', rows)
    print('513 score vectors, 52 answers, 120 paths of length 5 and 393 of length 6.')


def odds(p):
    return Q(p, B-p)


def low(p):
    return Q(20*B*p, 21*B-p)


def high(p):
    return Q(21*B*p, 20*B+p)


def verify(counts, u, p, mask=None):
    # All input probabilities are in millionths. For an official vector,
    # bound log(x) by x-1. Where the odds ratio exceeds exp(-rho),
    # first discard the dominated event branch using an exponential bound.
    assert sum(n*(x-y) for n,x,y in zip(counts, p, u)) == 0
    assert all(low(a) <= b <= high(a) and Q(20,21) <= odds(b)/odds(a) <= Q(21,20)
               for a,b in zip(u,p))
    if mask is None:
        return
    g = Q(sum(n*x for n,x in zip(counts,u)),1000*sum(counts))
    assert sum(n*z for n,z in zip(counts,mask))*10 == sum(counts)
    assert min(x for x,z in zip(p,mask) if z)-max(x for x,z in zip(p,mask) if not z) >= g
    def upper_loss(x,y):
        non_event = Q(y-x,B-y)
        if odds(y)/odds(x) >= 1/(1+Q(1,200)+Q(1,80000)):
            return non_event
        return max(non_event, Q(x-y,y)-Q(1,200))
    upper = sum(n*upper_loss(x,y) for n,x,y in zip(counts,u,p))
    assert upper <= 0
    return upper


def scalable():
    # Normalize by m. Endpoints control every intermediate score by monotonicity.
    n = (80,6,2,8,2,6,776)
    u = (900000,30000,27850,27850,27340,27340,1200)
    v = (899560,29090,27850,29190,27340,27340,1200+Q(29940,776))
    z = (899560,30000,27850,27850,28660,27340,1200+Q(32560,776))
    s = (900000,28616,28616,28641,28666,28666,1200-Q(10164,776))
    g = Q(sum(a*b for a,b in zip(u,n)),1000*sum(n))
    assert low(u[0]) > high(u[1]) and high(u[-1]) < low(u[4])
    assert high(u[4]) < low(u[1])+g
    verify(n,u,s)
    assert low(u[3]) <= 28616+20 < 28616+30 <= high(u[3])
    assert (s[4]-s[1])*12 == 600 and (s[3]-s[1])*12 == 300
    a = verify(n,u,v,(1,0,0,1,0,0,0))
    b = verify(n,u,z,(1,1,0,0,1,0,0))
    assert a < Q(-1517,10000) and b < Q(-3151,10000)
    print('Scalable witnesses, loss bounds per unit:', float(a), float(b))


def miniature():
    """All pairs up to within-class permutation for m=1, k=2.

    For a fixed pair of count vectors, aligning by class maximizes overlap,
    preserving every other quantity. The set of official lists is exhaustive
    by the two exclusions checked below and an explicit certificate for
    every retained count vector.
    """
    n = (6,2,2,4,2,8,56)
    u = [p for p,k in zip((30000,29660,29660,29660,29660,28300,200),n) for _ in range(k)]
    s = [p for p,k in zip((29000,29000,29360,29300,29240,29600,Q(11000,56)),n) for _ in range(k)]
    counts = [1]*80
    verify(counts,u,s)
    g = Q(sum(u),80000)
    # Subtract nu times the mass identity, then use the log-loss tangents.
    nu = Q(1029,1000)
    lower = 0
    for x in u:
        ell = Q(B,B-x)-nu
        lower += ell*(high(x)-x)/B if ell < 0 else -ell*x/(200*B)
    assert high(200) < low(28300)
    penalty = (Q(B,30000)+nu)*(30000-high(28300)+g)/B-Q(1,200)
    assert penalty+lower > 0 and low(30000) < high(28300)-g
    schedule = set(range(8))

    def members(x):
        return {j for start,size in zip(accumulate(n,initial=0),x) for j in range(start,start+size)}

    def encode(t):
        return ' '.join(str(i+1) for i in sorted(t))

    def witness(take, use_c):
        if use_c:
            p = [29855]*6+[29517]*10+[29526]*2+[28200]*6+[208]*56
            selected = set(range(6)) | {16,17}
        else:
            p = [29855]*6+[29517]*2+[29864]*8+[28200]*8+[200+Q(324,56)]*56
            selected = set(range(8,16))
        for i,j in zip(sorted(take-selected), sorted(selected-take)):
            assert u[i] >= u[j]
            p[i],p[j] = p[j],p[i]
        upper = verify(counts,u,p,[i in take for i in range(80)])
        return dict(official=encode(take), upper_loss=upper,
                    probabilities=' '.join(map(str,p)))

    # A single E in T would cost far more than all other possible gains,
    # but include these count vectors too. Only the target filters T.
    feasible, assignments = [], []
    pairs = []
    for x in product(*(range(min(8,k)+1) for k in n)):
        if sum(x) != 8:
            continue
        t = members(x)
        if sum(s[i] for i in t) >= 8*29000+2400:
            assignments.append(t)
        if x[-1] or (x[-2] and x[0] != 6):
            continue
        feasible.append(witness(t, x[-2] > 0))
        pairs.append(t)
    solved = []
    for b in range(9):
        d, j, assignment = min((len(t-a),i,encode(t)) for i,a in enumerate(pairs)
                               if len(a-schedule) <= b for t in assignments)
        prefix = list(accumulate([360]*2+[300]*4+[240]*2, initial=0))
        assert d == direct(1,b,prefix)
        solved.append(dict(b=b, minimum=d, official=encode(pairs[j]), assigned=assignment))
    save('MiniInputs',[dict(firm=i+1, incumbent=a, challenger=c, scheduled=int(i<8))
                       for i,(a,c) in enumerate(zip(u,s))])
    save('MiniProofs',feasible)
    save('MiniSolutions',solved)
    print('80 firms. Official count vectors:', len(pairs), 'qualified assignment counts:',len(assignments))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable the checks.')
    OUT.mkdir(exist_ok=True)
    scalable()
    miniature()
    stress()
    hidden()

