"""S58. Reprice all pairs by explicit intersections and test the solver.

Run from anywhere with the replication environment. The candidate solver is
called as a black box. This file reconstructs the input and true values without
its congruences, Euclidean recursion, candidate pruning or bisection.
"""
import csv
import sys
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import combinations_with_replacement
from math import gcd
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent/'Evidence'
FOLDER = ROOT/'Limits'/'logpairs'
sys.path.insert(0, str(ROOT/'Limits'))
from LogPairs import solve


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as source:
        yield from csv.DictReader(source)


def direct(Y, a, c, L=300, H=1300, B=190):
    """Price the selected two lines without any free line, relative to x."""
    pairs = [(L, 1), (H, 1)]
    if L*(c-a) < B*(Y[a]-Y[c]) < H*(c-a):
        pairs.append((B*(Y[a]-Y[c]), c-a))
    worst = 0
    for p, d in pairs:
        best = min(p*i+B*d*v for i,v in enumerate(Y))
        gap = min(p*a+B*d*Y[a], p*c+B*d*Y[c])-best
        if gap > d*worst:
            worst = Q(gap,d)
    return worst


def all_pairs(Y, L=300, H=1300, B=190):
    """All pairs including repeats and the supplemented predecessor if feasible.

    The two-dimensional matrix of exact numerators and denominators is small.
    At most 81 positions, heights below 700 in absolute value, rates <= 1301.
    Test all pairwise equalities, even if the switch is below a third line.
    """
    n = len(Y)
    free = -Y[0]
    # Coordinates relative to x, with y_0 of the original support edge at zero.
    assert n <= 81 and max(map(abs,Y)) < 700 and H <= 1301
    j = np.arange(n, dtype=np.int64)
    y = np.asarray(Y, dtype=np.int64)
    num = np.zeros((n,n), dtype=np.int64)
    den = np.ones_like(num)
    for t in (L,H):
        cost = t*j+B*y
        v = np.minimum.outer(cost,cost)
        if free<n:
            v = np.minimum(v, t*free)
        num = np.maximum(num,v-cost.min())

    def update(i,k,p,d,predecessor):
        # At p/d evaluate every line, then restrict the upper envelope witness
        # to the proposed portfolio and the executable predecessor.
        valid = (L*d<p)&(p<H*d)
        i,k,p,d = (v[valid] for v in (i,k,p,d))
        if not len(p):
            return
        v = p[:,None]*j+B*d[:,None]*y
        ix = np.arange(len(p))
        feasible = v[ix,i]
        if predecessor:
            feasible = np.minimum(feasible,v[ix,k])
        elif free<n:
            feasible = np.minimum(feasible,p*free)
        gap = feasible-v.min(axis=1)
        chosen = gap*den[i,k] > d*num[i,k]
        i,k = i[chosen],k[chosen]
        num[i,k] = num[k,i] = gap[chosen]
        den[i,k] = den[k,i] = d[chosen]

    i,k = np.triu_indices(n,k=1)
    update(i,k,B*(y[i]-y[k]),k-i,False)
    if free<n:
        i,k = np.triu_indices(n)
        update(i,k,-B*y[i],i-free,True)
        update(k,i,-B*y[k],k-free,True)

    # All quotient comparisons are performed by exact integer products.
    # The minimum is the first attainable multiple of 1/d at some d.
    def lowest(mask):
        nums, ds = num[mask].ravel(), den[mask].ravel()
        idx = int(np.argmin(nums/ds))
        a,b = int(nums[idx]),int(ds[idx])
        assert (a*ds <= b*nums).all()
        return Q(a,b)

    return num, den, lowest


def walk(Y):
    """Walk right from the high-rate optimum, breaking ties to the right."""
    i = min(range(len(Y)), key=lambda j:(1300*j+190*Y[j],-j))
    yield i
    while i+1 < len(Y):
        p,q = 300,1
        nxt = None
        for j in range(i+1,len(Y)):
            a,b = 190*(Y[i]-Y[j]),j-i
            if a > 300*b and a*q>=b*p:
                nxt,p,q = j,a,b
        if nxt is None:
            return
        yield nxt
        i = nxt


def constructions():
    actual = list(read(FOLDER/'Stress.csv'))
    nearby = [r for r in read(ROOT/'Limits'/'ceilings'/'Fifth.csv')
              if r['design']=='constructed']
    specs = {(w,m,w//10,w*t//10) for w in (17,31,47,101) for m in range(1,7*w)
             if gcd(w,m)==1 and 300*w<=190*m<=1300*w for t in (3,5,7,9)}
    assert len(actual)==len(specs)==4052 and len(nearby)==250
    total = Counter()
    for i,r in enumerate(nearby+actual):
        w,m,x,U = arg = tuple(int(r[k]) for k in ('w','m','x','U'))
        Y = tuple(-(m*j//w) for j in range(x,U+1))
        n = len(Y)
        assert int(r['b']) == w+m+Y[0]-x == 9*int(r['G'])//10
        assert w+m <= int(r['G']) <= 2*w+m
        num,den,minimum = all_pairs(Y)
        def risk(a,c):
            return Q(int(num[a,c]),int(den[a,c]))
        all_ids = np.arange(n)
        start = minimum((all_ids,all_ids))
        seed = next(j for j in range(n) if risk(j,j)==start)
        greedy = minimum(seed)
        active = list(walk(Y))
        filtered = risk(active[0],active[min(1,len(active)-1)])
        prices,ends = risk(active[0],active[-1]),risk(0,n-1)
        four,right = min(greedy,filtered,prices,ends),risk(0,n-2)
        near_ids = all_ids[(all_ids<=2)|(all_ids>=n-3)]
        edge = min(four,minimum(np.ix_(near_ids,near_ids)))
        exact = minimum(np.s_[:,:])
        opt,pair,count,nd,seen = solve(*arg)
        assert opt==exact==Q(r['exact'])
        assert risk(pair[0]-x,pair[-1]-x)==exact
        assert four==Q(r['four']) and right==Q(r['right'])
        if i<len(nearby):
            assert edge==min(four,Q(r['edge2']))
            strata = ['local']
        else:
            specs.remove(arg)
            assert tuple(map(int,r['lists'].split()))==pair
            assert tuple(Q(r[k]) for k in ('filtered','greedy','prices','ends','five','near')) == (
                filtered,greedy,prices,ends,min(four,right),edge)
            assert (count,nd,seen) == tuple(int(r[k]) for k in ('scan','pareto','binary'))
            strata = ['broad','w'+str(w)]
        for name in strata:
            total[name]+=n*(n+1)//2
            collect(name, four, right, edge, opt, count, nd, seen)
    assert not specs
    print('Constructed singleton and pair tests',dict(total),flush=True)


results = defaultdict(Counter)


def collect(name,four,right,edge,opt,count,nd,seen):
    five = min(four,right) if right is not None else four
    ctr = results[name]
    for k,v in [('windows',1), ('positive',opt>0), ('four_miss',four>opt),
                ('five_miss',five>opt), ('right_eligible',right is not None),
                ('right_miss',right is not None and right>opt), ('near_miss',edge>opt),
                ('free',count==0), ('scan',count), ('pareto',nd), ('binary',seen)]:
        ctr[k]+=int(v)
    for k,v in [('max_scan',count),('max_pareto',nd),('max_binary',seen),
                ('max_five_excess',five-opt)]:
        ctr[k] = max(ctr[k],v)


def observed():
    profiles = defaultdict(list)
    for r in read(ROOT/'Release'/'tables'/'Curves.csv'):
        profiles[r['key']].append(int(r['moves']))
    bounds = {}
    for key, Y in profiles.items():
        S = []
        for c,v in enumerate(Y):
            while len(S)>1:
                a,b = S[-2:]
                if (Y[a]-Y[b])*(c-b)>=(Y[b]-v)*(b-a):
                    break
                S.pop()
            S.append(c)
        for a,c in zip(S,S[1:]):
            for j in range(a+1,c):
                bounds[key,j] = a,c

    for r in read(ROOT/'Limits'/'ceilings'/'Plans.csv'):
        if r['design']!='inside':
            continue
        key,x,U = r['key'],int(r['x']),int(r['U'])
        a,c = bounds[key,x]
        Y = profiles[key]
        arg = (c-a,Y[a]-Y[c],x-a,U-a)
        val, pair, n, s, z = solve(*arg)
        assert val==Q(r['exact']) and len(pair)==len(r['exact_lists'].split())
        assert solve(*arg, method='scanbin') == (val,pair,n,s,z)
        y = Y[x:U+1]
        if pair:
            assert direct(y,pair[0]+a-x,pair[-1]+a-x)==val
        else:
            assert Y[a]==Y[x] and val==0
        right = direct(y,0,U-x-1) if U>x+1 else None
        four = Q(r['best'])
        assert four==val or right==val
        collect('inside',four,right,val,val,n,s,z)

    for r in read(FOLDER/'Summary.csv'):
        key = r.pop('design')
        assert {k:Q(v) for k,v in r.items()} == dict(results.pop(key)),key
    assert not results
    print('Rechecked all 93,736 decisions, one-pair proposal and summaries.',flush=True)


def prices():
    for row in read(FOLDER/'Tariffs.csv'):
        L,H,B = (int(row[a]) for a in ('L','H','B'))
        bound = [B//gcd(B,t) for t in (L,H)]
        limit = max(bound) if H-L>=4*B else bound[0]*bound[1]
        assert limit==int(row['limit']) and int(row['wide'])==int(H-L>=4*B)
        cnt = Counter()
        for w in range(3,15):
            for m in range(1,8*w):
                if gcd(m,w)!=1:
                    continue
                x,U = max(1,w//5),w-1
                Y = [-(i*m//w) for i in range(x,U+1)]
                result = min(direct(Y,a,c,L,H,B) for a,c in
                             combinations_with_replacement(range(len(Y)),2))
                val,pair,n,p,z = solve(w,m,x,U,L,H,B)
                assert result==val
                if pair:
                    assert direct(Y,pair[0]-x,pair[-1]-x,L,H,B)==val
                else:
                    assert Y[0]==0 and val==0
                assert n<=limit
                cnt['windows']+=1
                cnt['positive']+=int(val>0)
                cnt['checked']+=z
                cnt['max_pairs']=max(cnt['max_pairs'],n)
                cnt['max_checked']=max(cnt['max_checked'],z)
        assert all(cnt[k]==int(row[k]) for k in cnt)
    print('Alternative tariffs checked by full pair enumeration.',flush=True)


def scale():
    """Independent closed-form test using the expansion m/w=30/19+8/(19w).

    Along a fixed residue mod 19, the floor equals its initial height plus
    linear increments of 30 and at most one extra drop. The endpoints of
    these runs suffice for every price. To check all pair choices at the
    low-price end, retain the first occurrence of every improving cost.
    """
    for r in read(FOLDER/'Scale.csv'):
        w,m,x,U = (int(r[k]) for k in ('w','m','x','U'))
        assert 19*m-30*w==8
        def y(i):
            return -(m*i//w)
        reps = set()
        for a in range(x,x+19):
            z = a+19*((U-a)//19)
            reps.update((a,z))
            # At a+19k the extra floor is floor(((m*a mod w)+8k)/w).
            k = (w-(m*a)%w+7)//8
            j = a+19*k
            if j<=z:
                reps.update((j-19,j))
        p = sorted(reps)
        def bill(j, t, d):
            return t*j+190*d*y(j)
        def loss(i):
            rates = [(300,1),(1300,1)]
            d = i-x
            t = 190*(y(x)-y(i))
            if 300*d<t<1300*d:
                rates.append((t,d))
            return max(Q(min(bill(j,t,d) for j in (i,x))-min(bill(j,t,d) for j in p),d)
                       for t,d in rates)
        # x compulsory. Later points on a run tie at 300 and cannot help.
        best = min(loss(j) for j in p)
        value, pair, count, nd, checked = solve(w,m,x,U)
        assert best==value==Q(r['exact']) and pair[0]==x and loss(pair[-1])==best
        assert (count,nd,checked)==tuple(int(r[k]) for k in ('scan','pareto','binary'))
        assert str(U-x+1)==r['positions'] and tuple(map(int,r['lists'].split()))==pair
    print('Scale family verified by direct runs in 19 residue classes.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    constructions()
    observed()
    prices()
    scale()

