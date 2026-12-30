"""Exact two-list compression for a single rounded edge, capped at both ends.

Standalone. In the data sections compare every within-edge minimum to the
released graph/zero tests. Enumerate all pairs independently on a constructed
grid, including the executable earlier free alternative. The long-edge rows
are throughput counts, not timings or populations sampled from a screen.
"""
import csv
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import combinations
import json
from math import gcd
from pathlib import Path

E = Path(__file__).resolve().parent / 'Evidence'


def read(folder, name):
    with (E/folder/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)


def chain(y, ties):
    v=[]
    for i,u in enumerate(y):
        while len(v)>=2:
            a,b=v[-2:]
            d=(y[a]-y[b])*(i-b)-(y[b]-u)*(b-a)
            if d>0 or (ties and d==0):
                break
            v.pop()
        v.append(i)
    return v


def strip(y,a,c,x,U):
    """Return optimal pence, pair, number of pairs scored, number of vertices.

    y can be a lazy indexable sequence. No list or supporting assignment needs
    to be built during the comparison. Input is one certified rounded edge.
    """
    assert a<x<=U<c
    if y[a]==y[x]:
        return 0,(),0,0
    assert y[a]>y[x]
    v=tuple(y[j]-y[x] for j in range(x,U+1))
    h=chain(v,False)
    n=len(v)
    cand=[]
    for t,indices in [(300,range(n)),(1300,range(n-1,-1,-1))]:
        floor=min(t*i+190*v[i] for i in h)
        retain={}
        for i in indices:
            delta=t*i+190*v[i]-floor
            if delta<190:
                assert delta>=0 and delta%10==0
                retain.setdefault(delta,i)
        cand.append(retain)
    low,high=cand
    assert (low=={0:n-1} or high=={0:0}) and len(low)*len(high)<=19
    best=None
    for lo,i in low.items():
        for hi,j in high.items():
            # One endpoint is forced, so this orientation is automatic.
            assert i>=j
            risk=max(min(lo,lo+300*(j-i)+190*(v[j]-v[i])),
                     min(hi,hi+1300*(i-j)+190*(v[i]-v[j])))
            d=i-j
            p=190*(v[j]-v[i])
            if 300*d<p<1300*d:
                num=max(p*(i-k)+190*d*(v[i]-v[k]) for k in h)
                risk=max(risk,Q(num,d))
            pair=tuple(sorted({i+x,j+x}))
            z=risk,len(pair),pair
            if best is None or z<best:
                best=z
    assert best[0]<190
    return best[0],best[2],len(low)*len(high),len(h)


def brute(y,x,U,b):
    """All portfolios on the constructed grid, with the free line included.

    Independently evaluate both endpoint minima and all pairwise crossings
    of the proposed lines. Also test a free-only portfolio if one exists.
    """
    t=y[0]-b
    free=((t,y[0]),) if t<=U else ()
    full=tuple((i,y[i]) for i in range(x,U+1))
    def bill(lines,p,d):
        return min(i*p+190*d*h for i,h in lines)
    ends=[(t,bill(full,t,1)) for t in (300,1300)]
    best=None
    for size in range(0 if free else 1,3):
        for pair in combinations(full,size):
            lines=pair+free
            loss=max(bill(lines,t,1)-f for t,f in ends)
            for (i,u),(j,v) in combinations(lines,2):
                p,d=190*(u-v),j-i
                if d<0:
                    p,d=-p,-d
                if 300*d<p<1300*d:
                    delta=bill(lines,p,d)-bill(full,p,d)
                    if delta>loss*d:
                        loss=Q(delta,d)
            if best is None or loss<best:
                best=loss
    return best


def frames():
    curves=defaultdict(list)
    for row in read('Release/tables','Curves'):
        curves[row['key']].append(int(row['moves']))
    frames={}
    for key,y in curves.items():
        p=chain(y,True)
        for a,c in zip(p,p[1:]):
            for x in range(a+1,c):
                assert y[x]==y[a]-(x-a)*(y[a]-y[c])//(c-a)
                for U in range(x,c):
                    frames[key,x,U]=a,c
    freq,hard=Counter(),Counter()
    raw=0
    for row in read('Limits/ceilings','Plans'):
        if row['design']!='inside':
            continue
        key,x,U=row['key'],int(row['x']),int(row['U'])
        a,c=frames.pop((key,x,U))
        loss,sol,n,h=strip(curves[key],a,c,x,U)
        assert loss==Q(row['exact'])
        assert sol==tuple(map(int,row['exact_lists'].split()))  # this data set only
        freq[n]+=1
        if n:
            raw+=(U-x+1)*(U-x+2)//2
        if Q(row['best'])>loss:
            hard[n]+=1
    assert not frames and sum(freq.values())==93736
    report('inside',freq,hard,raw)


def constructions():
    freq,hard=Counter(),Counter()
    raw=0
    for w in range(50,100):
        m=(19*w+9)//10
        while gcd(w,m)>1:
            m+=1
        y=[w+m-m*i//w for i in range(w+1)]
        x=w//10
        b=y[x]-x
        G=(10*b+8)//9
        assert 9*G//10==b and w+m<=G<=2*w+m
        for q in range(5,10):
            U=q*w//10
            loss,sel,n,h=strip(y,0,w,x,U)
            assert loss==brute(y,x,U,b)
            freq[n]+=1
            raw+=(U-x+1)*(U-x+2)//2
            # The known order-two neighbourhood failure at w=75, U=45.
            if w==75 and U==45:
                assert sel==(7,42) and loss==50
                print(json.dumps(dict(example=w,x=x,U=U,pair=sel,pence=int(loss),scored=n)))
    report('constructed',freq,None,raw)


def report(tag,freq,hard,raw):
    print(json.dumps(dict(design=tag,windows=sum(freq.values()),paid=sum(freq.values())-freq[0],
                          maximum=max(freq),scored=sum(k*v for k,v in freq.items()),
                          all_singletons_and_pairs_if_paid=raw,distribution=dict(freq),
                          four_improvements=None if hard is None else dict(hard)),sort_keys=True))


def scale():
    """Near the lower endpoint slope. Expand the width to over one million."""
    for s in (5,9,13,16):
        r=2**s
        w,m=19*r+1,30*r+2
        assert gcd(w,m)==1
        x,U=w//10,9*w//10
        y=[w+m-m*j//w for j in range(w+1)]
        b=y[x]-x
        G=(10*b+8)//9
        assert 9*G//10==b and w+m<=G<=2*w+m
        loss,sel,n,h=strip(y,0,w,x,U)
        assert n==19
        if s==16:
            assert sel==(124518,155660) and loss==Q(1089650,15571)
        print(json.dumps(dict(design='scale',w=w,m=m,x=x,U=U,positions=U-x+1,
                              strict=h,pence=str(loss),scored=n,pair=sel)))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    frames()
    constructions()
    scale()
