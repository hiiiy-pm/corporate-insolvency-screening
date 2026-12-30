"""Minimum new lists on a bounded surcharge interval, with exact pence arithmetic.

Price choices are either continuous or evenly spaced. Admissible price sets
are intervals from pairwise inequalities. Greedy covering uses free assignments
before purchasing any further assignment. All scenario counts refer to the
same grouped curves as Reserve.py. Each capacity is a separate preparation.
"""
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'precision'
LEVELS = (0, 1, 10, 50, 100, 500, 1000)
SPEC = [('value', g, e) for e in LEVELS for g in LEVELS] + [
    ('earliest', g, 0) for g in LEVELS]
# All eight maximizers of the positive-price count from S42.5.
SIX = [('FO2012',61,73), ('FO2012',61,162), ('FO2012',66,162),
       ('12021',53,113)] + [('C_6',x,q) for x in (656,657) for q in (679,682)]


def read(name):
    with (ROOT.parent / 'Release' / 'tables' / (name+'.csv')).open(
            encoding='utf-8-sig', newline='') as source:
        yield from csv.DictReader(source)


def save(name, rows):
    with (OUT / (name+'.csv')).open('w', encoding='utf8', newline='') as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)


def prices(y, i, h, tol):
    """Closed admissible interval in pence. hi excludes the external cap.
    When tol=0, an earlier tie forbids the finite upper breakpoint itself.
    """
    a, b, c, d = 0, 1, 1001, 1
    for j, v in enumerate(y):
        if j == i:
            if 190*(h-v) > tol:
                return
        elif j < i:
            z = tol+190*(v-h)-300*(i-j)
            if z*d < c*(i-j):
                c, d = z, i-j
        else:
            z = 190*(h-v)-tol-300*(j-i)
            if z*b > a*(j-i):
                a, b = z, j-i
        if a*d > c*b or a > 1000*b:
            return
    return F(a,b), F(c,d)


def cover(intervals, step):
    """An interval ending at h covers h itself, even for a zero-width tie."""
    if step:
        parts = [(-(-a//step), b//step+1, held, i) for a,b,held,i in intervals]
        end = 1+1000//step
    else:
        parts = intervals
        end = 1000
    paid, edge = [], 0
    while edge < end:
        # First close the covered prefix under all free intervals.
        high = choice = edge
        who = None
        for a,b,held,i in parts:
            if a<=edge<b:
                if held:
                    high = max(high,b)
                elif b>choice:
                    choice, who = b,i
        if high>edge:
            edge = high
        else:
            assert who is not None
            paid.append(who)
            edge = choice
    return tuple(sorted(paid))


@lru_cache(maxsize=8192)
def inventory(y, held):
    """Arguments use local indices and relative turnovers, for exact caching."""
    free = set(held)
    ans = {}
    for tol in LEVELS:
        periods = []
        for i,h in enumerate(y):
            t = prices(y,i,h,tol)
            if t is not None:
                periods.append((*t,(i,h) in free,i))
        for i,h in held:
            if h>y[i]:
                t = prices(y,i,h,tol)
                if t is not None:
                    periods.append((*t,True,i))
        for step in LEVELS:
            ans['value',step,tol] = cover(periods,step)
            if tol == 0:
                def occurs(a,b):
                    p = -(-a//step)*step if step else a
                    return p<=1000 and p<b
                exact = tuple(i for a,b,f,i in periods if not f and occurs(a,b))
                ans['earliest',step,0] = exact
                assert len(exact)>=len(ans['value',step,0])
    return tuple(ans[s] for s in SPEC)


@lru_cache(maxsize=8192)
def worst(y, allowed):
    """Worst gap in pence. On each restricted linear piece the gap is convex."""
    knots = {F(0), F(1000)}
    for (a,u),(b,v) in combinations(allowed,2):
        if a!=b:
            p = F(190*(u-v),b-a)-300
            if 0 < p < 1000:
                knots.add(p)
    def gap(p):
        t = 300*p.denominator+p.numerator
        q = 190*p.denominator
        gold = min(t*i+q*z for i,z in enumerate(y))
        return F(min(t*i+q*z for i,z in allowed)-gold,p.denominator)
    return max((gap(p),p) for p in knots)


def choices(y, P, x, q, u):
    """u=b+D. Only the last pre-x support can be useful if supplemented."""
    i = bisect_left(P,x)
    held = [(j-x, y[j]-y[x]) for j in P[i:] if j<=q]
    if i:
        j = P[i-1]
        t = max(j, y[j]-u)
        assert t>=x
        if t<=q:
            held.append((t-x,y[j]-y[x]))
    return tuple(v-y[x] for v in y[x:q+1]), tuple(sorted(set(held)))


def six_windows(cases,curves,support):
    rows = []
    for k,x,q in SIX:
        y = curves[k]
        D = int(cases[k]['D'])
        u = y[x]-x  # tightest integer capacity producing x
        v,held = choices(y,support[k],x,q,u)
        near = tuple((i,v[i]) for i in (0,1,len(v)-2,len(v)-1))
        loss,rate = worst(v,held+near)
        for (rule,g,e), add in zip(SPEC, inventory(v,held)):
            rows.append(dict(key=k,x=x,q=q,b=u-D,criterion=rule,step_pence=g,
                             tolerance_pence=e,need=len(add),
                             lists=' '.join(str(x+i) for i in add),
                             four_gap_pence=loss,four_at_pence=rate))
    save('Six',rows)


def main():
    OUT.mkdir(exist_ok=True)
    cases = {r['key']:r for r in read('Cases')}
    curves, support = defaultdict(list),defaultdict(list)
    for r in read('Curves'):
        k = r['key']
        assert int(r['j']) == len(curves[k])
        curves[k].append(int(r['moves']))
        if int(r['supported']):
            support[k].append(int(r['j']))
    six_windows(cases,curves,support)
    hist = defaultdict(Counter)
    risk = defaultdict(Counter)
    probes = defaultdict(Counter)
    missed = defaultdict(set)
    pairs = defaultdict(set)
    zero = ((),)*len(SPEC)
    examples = []
    totals = Counter()
    for k,r in cases.items():
        D,H,B = map(int,(r['D'],r['H'],r['b']))
        y,P = curves[k], support[k]
        grid = [D+j-v for j,v in enumerate(y)]
        # Larger feasible caps lie above the target -b on this increasing grid.
        assert bisect_left(grid,-B)==int(r['exact'])
        for x in range(len(y)):
            pos = bisect_left(P,x)
            c = P[pos]
            for b in (range(-grid[x],-grid[x-1]) if x else
                      ([B] if B>=-grid[0] else [])):
                tags = []
                if b==B:
                    tags.append('main')
                if x:
                    tags.append('binding')
                    if 85*(H-D)//100<=b<=95*(H-D)//100:
                        tags.append('band')
                amended = c if not x else min(c,y[P[pos-1]]-D-b)
                assert x<=amended<=c
                if b==B:
                    assert amended == int(r['amended'])
                depth = amended-x
                # Literal descent without early stopping on a chord bound.
                tests = depth+int(x>0)
                for tag in tags:
                    z = probes[tag]
                    z['amended_misses']+=int(depth>0)
                    z['two_misses']+=int(depth>2)
                    z['two_calls']+=min(2,tests)
                    z['two_complete']+=int(tests<=2)
                    z['until_failure']+=tests
                    z['extra_calls']+=max(0,tests-2)
                    z['max_calls']=max(z['max_calls'],tests)
                    totals[tag]+=1
                if c==x:
                    continue
                v,held = choices(y,P,x,c,b+D)
                add = inventory(v,held)
                for tag in tags:
                    hist[tag][add]+=1
                for name,positions in [('menu',()), ('P2',(max(depth-2,0),)),
                                       ('x',(0,)), ('pair',(0,1))]:
                    avail = tuple(sorted(set(held).union((i,v[i]) for i in positions)))
                    gap,p = worst(v,avail)
                    if gap:
                        for tag in tags:
                            z = risk[tag,name]
                            z['misses']+=1
                            z['above_50p']+=int(gap>50)
                            z['above_100p']+=int(gap>100)
                            z['max_pence']=max(gap,z['max_pence'])
                            missed[tag,name].add(k)
                            pairs[tag,name].add((k,x))
                        if name=='pair' or b==B and name=='menu':
                            examples.append(dict(pop=r['pop'],key=k,x=x,b=b,rule=name,
                                                 main=int(b==B),band=int('band' in tags),
                                                 max_pence=gap,at_pence=p))
    report, risks, effort = [],[],[]
    for tag in ('main','binding','band'):
        n = totals[tag]
        hist[tag][zero]+=n-hist[tag].total()
        for idx,(rule,g,e) in enumerate(SPEC):
            h = Counter()
            for rec,mult in hist[tag].items():
                h[len(rec[idx])]+=mult
            report.append(dict(design=tag,criterion=rule,step_pence=g,tolerance_pence=e,
                               windows=n,zero=h[0],one=h[1],two=h[2],more=n-h[0]-h[1]-h[2],
                               worst=max(h),additions=sum(c*count for c,count in h.items())))
        for name in ('menu','P2','x','pair'):
            z = risk[tag,name]
            risks.append(dict(design=tag,rule=name,windows=n,misses=z['misses'],
                              screens=len(missed[tag,name]),starts=len(pairs[tag,name]),
                              max_pence=z['max_pence'],above_50p=z['above_50p'],
                              above_100p=z['above_100p']))
        effort.append(dict(design=tag,windows=n,**probes[tag]))
    assert totals==dict(main=198,binding=89052,band=6692)
    save('Summary',report)
    save('Risk',risks)
    save('Probes',effort)
    save('Witnesses',examples)
    for row in risks:
        print(row)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()
