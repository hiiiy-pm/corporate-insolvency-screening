"""S60. A sharp integer tariff threshold and comparisons under common inputs.

Run after LogPairs.py. The optional --timing switch prints raw measurements
without modifying the deterministic files. All positions are offsets from a.
"""
import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from math import gcd
from pathlib import Path

from Euclid import floor_min
import LogPairs as old

OUT = Path(__file__).resolve().parent/'anchor'
FEES = (300, 1300, 190)
LIMIT = (301, 870, 190)


def solve(w, m, x, U, L=300, H=1300, B=190, method='bisect'):
    """Return maximum loss, retained indices and the number of pairs scored.

    Inward prices the best partner and the best strictly closer partner.
    One and two truncate the record list after one or two entries. Walk and
    bisect locate the crossing exactly using the same record construction.
    """
    assert 0 < x <= U < w and m > 0 and L >= B > 0 and H-L >= 3*B-1
    if m*x < w:
        return 0, (), 0
    p = m//w
    if H >= B*(p+2):
        anchor, t, direction = x, L, 1
    else:
        assert L <= B*(p-1)
        anchor, t, direction = U, H, -1

    def cost(j):
        return t*j-B*(m*j//w)

    def winner(left, right):
        # Add an infinitesimal tie break toward the anchor.
        k, _ = floor_min(t*w+direction, -w*B, m, m*left, w, right-left)
        return left+k

    j0 = winner(x, U)
    v = cost(j0)
    A = cost(anchor)-v
    if A == 0:
        return 0, (anchor,), 1

    def score(j, gap):
        a,c = (anchor,j) if anchor < j else (j,anchor)
        den = c-a
        num = B*((m*c//w)-(m*a//w))
        assert L*den < num < H*den
        i, _ = floor_min(num, -B*den, m, m*x, w, U-x)
        z = num*(a-x-i)+B*den*((m*(x+i)//w)-(m*a//w))
        return (max(gap,Q(z,den)),(a,c)), gap*den >= z

    if method == 'inward':
        best = score(j0,0)[0]
        if abs(j0-anchor) <= 1:
            return *best, 1
        j = winner(x,j0-1) if direction == 1 else winner(j0+1,U)
        gap = cost(j)-v
        if gap >= min(A,B):
            return *best, 1
        return *min(best,score(j,gap)[0]), 2

    limit = 1 if method == 'one' else 2 if method == 'two' else None
    records = []
    num,den = 0,1
    for gap,j in old.representatives(w,m,x,U,t,B,direction==1,v):
        i = abs(j-anchor)
        if (A-gap)*den > i*num:
            records.append((j,gap))
            if len(records) == limit:
                break
            num,den = A-gap,i
    assert records[0] == (j0,0)
    left, right = 0, len(records)
    best, evaluated = None, 0
    while left < right:
        k = (left+right)//2 if method == 'bisect' else left
        candidate, stop = score(*records[k])
        best = candidate if best is None else min(best,candidate)
        evaluated += 1
        if method == 'bisect' or method == 'walk':
            if stop:
                right = k
            else:
                left = k+1
        else:
            assert method in ('one','two')
            left = k+1
    assert method != 'bisect' or evaluated <= (B//gcd(t,B)).bit_length()
    return *best, evaluated


def transfer():
    """An additional fixed grid. Same windows at the two price bands."""
    for w in (23,41,103):
        for m in range((301*w+189)//190,870*w//190+1):
            if gcd(m,w) == 1:
                for x,U in ((w//13,2*w//5),(w//5,4*w//5),(w//3,6*w//7)):
                    yield w,m,x,U


def save(name, rows):
    with (OUT/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        stream = csv.DictWriter(f, fieldnames=list(rows[0]))
        stream.writeheader()
        stream.writerows(rows)


def five_alt(w,m,x,U,L,H,B):
    """Same five proposals at other tariffs, including a paid supplement."""
    h = old.chain([(i,-(m*i//w)) for i in range(x,U+1)])
    target = [z for k,z in enumerate(h)
              if (not k or B*(h[k-1][1]-z[1]) > L*(z[0]-h[k-1][0]))
              and (k+1==len(h) or B*(z[1]-h[k+1][1]) < H*(h[k+1][0]-z[0]))]
    if len(target) <= 2:
        return 0
    start = x+m*x//w
    free = [(start,0)] if start<=U else []
    def loss(ids):
        selected = old.chain(free+[(i,-(m*i//w)) for i in ids])
        pts = [(L,1),(H,1)]
        for (i,v),(j,u) in zip(selected,selected[1:]):
            if L*(j-i) < B*(v-u) < H*(j-i):
                pts.append((B*(v-u),j-i))
        worst = 0
        for t,d in pts:
            gap = min(t*i+B*d*y for i,y in selected)-min(t*i+B*d*y for i,y in target)
            if gap > worst*d:
                worst = Q(gap,d)
        return worst
    j = min(range(x,U+1),key=lambda i:loss((i,)))
    proposals = [(target[0][0],target[1][0]),(x,U),
                 (target[0][0],target[-1][0]),(x,U-1)]
    proposals.extend((j,i) for i in range(x,U+1) if j!=i)
    return min(map(loss,proposals))


def report():
    OUT.mkdir(exist_ok=True)
    totals = defaultdict(Counter)
    def evaluate(designs, arg, tariff=FEES):
        sol = {k:solve(*arg,*tariff,method=k)
               for k in ('one','inward','two','walk','bisect')}
        loss, pair, _ = sol['bisect']
        five = old.five_rule(*arg)[0] if tariff == FEES else five_alt(*arg,*tariff)
        assert loss == sol['walk'][0] == old.solve(*arg,*tariff)[0]
        assert loss <= five
        data = dict(five=five,exact=loss,lists=' '.join(map(str,pair)))
        for design in designs:
            c = totals[design]
            c['windows'] += 1
            c['positive'] += int(loss>0)
            c['five_miss'] += int(five>loss)
            c['five_max'] = max(c['five_max'],five-loss)
            for k,(val,_,checks) in sol.items():
                data[k],data[k+'_checks'] = val,checks
                assert val>=loss
                c[k+'_miss'] += int(val>loss)
                c[k+'_max'] = max(c[k+'_max'],val-loss)
                c[k+'_checks'] += checks
                c[k+'_limit'] = max(c[k+'_limit'],checks)
        return data

    dates = {v['key']:v['date'] for v in old.read(OUT.parents[1]/'Release'/'tables'/'Capacity.csv')}
    for arg,r,a in old.frames():
        tag = 'intake' if r['pop']!='history' else (
              'early' if dates[r['key']]<='2022-04-30' else 'later')
        data = evaluate(('inside',tag),arg)
        assert data['exact']==Q(r['exact'])
    for arg,r in old.local():
        data = evaluate(('local',),arg)
        assert data['exact']==Q(r['exact'])
    for arg in old.broad():
        evaluate(('broad',),arg)
    prior = {r['design']:r for r in old.read(old.OUT/'Summary.csv')}
    for design in ('inside','local','broad'):
        for k,j in (('positive','positive'),('five_miss','five_miss'),
                    ('bisect_checks','binary'),('windows','windows')):
            assert totals[design][k]==int(prior[design][j])

    extra = []
    for w,m,x,U in transfer():
        G = w+m
        b = G-(m*x//w)-x
        assert 0 <= b <= G
        for tag,(L,H,B) in [('transfer',FEES),('threshold',LIMIT)]:
            data = evaluate((tag,),(w,m,x,U),(L,H,B))
            extra.append(dict(design=tag,w=w,m=m,x=x,U=U,G=G,b=b,L=L,H=H,B=B,**data))
    save('Transfer',extra)
    summary = [dict(design=k,**c) for k,c in totals.items()]
    save('Summary',summary)
    print(*summary,sep='\n')

    # Exhaust all interior clips on small coprime edges, including low slopes.
    boundaries = []
    for B in (1,2,3,5,11,190):
        for delta in (0,1,2):
            L,H = B+1,4*B+delta
            n = Counter()
            for w in range(3,12):
                for m in range(1,6*w):
                    if gcd(w,m)!=1:
                        continue
                    for x in range(1,w):
                        for U in range(x,w):
                            args = w,m,x,U,L,H,B
                            v,_,q = solve(*args)
                            assert v == old.solve(*args,method='scan')[0]
                            n['windows'] += 1
                            n['positive'] += int(v>0)
                            n['max_checks'] = max(n['max_checks'],q)
            boundaries.append(dict(B=B,L=L,H=H,delta=delta,**n))
    save('Boundary',boundaries)
    family = []
    for B in (2,3,4,5,7,19,95,190):
        N = B+1
        w = 2*N+1
        m = 2*w+2
        x,U,L,H = N,2*N,B+1,4*B-1
        v = old.solve(w,m,x,U,L,H,B)[0]
        assert v == B-1 < Q(B*(N-1),N)
        family.append(dict(B=B,L=L,H=H,w=w,m=m,x=x,U=U,b=w+m-3*N,
                           G=w+m,outer=Q(B*(N-1),N),inside=B-1,optimum=v))
    save('Family',family)


def timing():
    from time import perf_counter_ns
    from statistics import median
    import json
    import sys
    import gc
    import platform
    print(json.dumps(dict(platform=platform.platform(), python=sys.version,
                          processor=platform.processor())), flush=True)
    def compare(name, jobs):
        methods = ['five','inward','two','walk','bisect','scanbin']
        runs = defaultdict(list)
        for k in range(len(methods)):
            for method in methods[k:]+methods[:k]:
                if method == 'five':
                    fn = old.five_rule
                    kw = {}
                else:
                    fn = old.solve if method == 'scanbin' else solve
                    kw = dict(method=method)
                fn(*jobs[0],**kw)
                gc.collect()
                start = perf_counter_ns()
                for spec in jobs:
                    fn(*spec,**kw)
                runs[method].append((perf_counter_ns()-start)/1e6)
        print(json.dumps(dict(design=name, windows=len(jobs), ms=runs,
                    median_ms={k:median(v) for k,v in runs.items()})), flush=True)
    compare('inside', [arg for arg,_,_ in old.frames()])
    compare('broad', list(old.broad()))
    compare('transfer', list(transfer()))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', action='store_true', help='print timing measurements only')
    if parser.parse_args().timing:
        timing()
    else:
        report()