"""Check S66 by rebuilding clips, comparing actual endpoint costs and
exhausting all possible purchases on the newly covered French windows.

No production solver, candidate records or precomputed plan choices are used.
All costs are in pence. Only the rate endpoints must be integers.
"""
from collections import Counter, defaultdict
import csv
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent/'Evidence'


def read(name):
    with (ROOT/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)


def loss(lines, costs, H):
    """A selected envelope is linear between its intersections."""
    tests = [(300,1),(H,1)]
    for (i,v),(j,w) in combinations(lines,2):
        if j<i:
            i,j,v,w = j,i,w,v
        if 300*(j-i)<v-w<H*(j-i):
            tests.append((v-w,j-i))
    worst = 0
    for n,d in tests:
        gap = (min(n*i+d*v for i,v in lines)-
               min(n*i+d*v for i,v in costs.items()))
        if gap > d*worst:
            worst = F(gap,d)
    return worst


def verify():
    y,S = defaultdict(list),defaultdict(list)
    for z in read('Release/tables/Curves'):
        k,j = z['key'],int(z['j'])
        assert j == len(y[k])
        y[k].append(int(z['moves']))
        if int(z['supported']):
            S[k].append(j)
    details = {}
    for z in read('Limits/band/Clips'):
        ident = z['key'],int(z['x']),int(z['U'])
        assert ident not in details
        details[ident] = z

    totals = Counter()
    upper = range(680,761)
    results = {h:Counter() for h in upper}
    screens = defaultdict(set)
    additional = set()
    for z in read('Release/tables/Cases'):
        k = z['key']
        heights = y[k]
        ref = int(z['H'])-int(z['D'])
        for a,c in zip(S[k],S[k][1:]):
            p = (heights[a]-heights[c])//(c-a)
            for x in range(a+1,c):
                b = heights[x]-x-int(z['D'])
                band = 85*ref//100<=b<=95*ref//100
                for U in range(x,c):
                    totals['windows'] += 1
                    n = U-x
                    if n<2 or heights[x]==heights[a]:
                        continue
                    totals['eligible'] += 1
                    if p!=2:
                        assert p<=1 or 300<=190*(p-1)
                        continue
                    totals['p2'] += 1
                    costs = {i:190*heights[i] for i in range(x,U+1)}
                    # Include every feasible supplement of an earlier supported list.
                    free = []
                    for i in S[k]:
                        if i>=x:
                            break
                        budget = max(i,heights[i]-int(z['D'])-b)
                        if budget<=U:
                            assert budget>=x and heights[i]>=heights[x]+2
                            free.append((budget,190*heights[i]))
                    outer = [(x,costs[x]),(U,costs[U])]+free
                    # At and beyond 680 the x line minimizes the full menu.
                    assert all(680*i+v>680*x+costs[x] for i,v in costs.items() if i!=x)
                    e = loss(outer,costs,680)
                    assert e == loss(outer,costs,760)
                    margin_L = min(300*i+v for i,v in list(costs.items())+free
                                   if i!=U)-(300*U+costs[U])
                    assert margin_L>0
                    limit = 300+571-2*((190+n-1)//n)
                    for h in upper:
                        r = results[h]
                        margin_H = min(h*i+v for i,v in list(costs.items())+free
                                       if i!=x)-(h*x+costs[x])
                        margin = max(margin_L,margin_H)
                        r['gap_B'] += margin>=190
                        r['instance'] += margin>e
                        r['local'] += (h-570)*n>190*(n-1) or (380-300)*n>190*(n-1)
                        r['coarse'] += h>=760
                        r['uniform'] += h>=limit
                        if h<limit or h>=760:
                            continue
                        ident = k,x,U
                        additional.add(ident)
                        t = details[ident]
                        assert t['pop']==z['pop']
                        assert [int(t[f]) for f in ('a','c','b','N','band','start_H','end_H')] == [
                            a,c,b,n,band,limit,759]
                        assert int(t['first_drop_pence'])==costs[x]-costs[x+1]
                        assert int(t['last_drop_pence'])==costs[U-1]-costs[U]
                        assert F(t['ends_loss'])==e and margin_H>e
                        trials = {ids:loss([(j,costs[j]) for j in ids]+free,costs,h)
                                  for size in (0,1,2) for ids in combinations(costs,size)
                                  if ids or free}
                        optimum = min(trials.values())
                        assert optimum==F(t['optimum'])
                        assert all(x in ids for ids,v in trials.items() if v==optimum)
                        if ident==('A2015',17,19):
                            assert heights[x:U+1]==[1473,1470,1468] and b==975 and band
                            assert (trials[17,18],trials[17,19],trials[18,19])==(80,95,h-570)
                        r.update(added=1,positive=int(optimum>0),band=int(band),
                                 positive_band=int(optimum>0 and band),
                                 below_B=int(margin<190),ends_worse=int(e>optimum))
                        screens[h].add(k)
    assert set(details)==additional and len(additional)==459 and ('A2015',17,19) in additional
    assert totals == dict(windows=93736,eligible=31279,p2=948)
    checks = 0
    for z in read('Limits/band/Summary'):
        h = int(z['H'])
        r = results.pop(h)
        r.update(totals)
        r.update(L=300,B=190,H=h,screens=len(screens[h]))
        assert all(r[f]==int(v) for f,v in z.items()), (h,r,z)
        expected = (0,0) if h in (680,760) else ((276,44) if h<=742 else (459,110))
        assert (r['added'],r['positive'])==expected
        checks += r['added']
    assert not results and checks==24915
    print('S66 narrow bands: 81 settings, 459 distinct clips and',checks,
          'additional clip/price combinations verified.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    verify()
