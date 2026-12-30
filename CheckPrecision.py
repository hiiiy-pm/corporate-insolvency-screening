"""External audit for the tolerance and price-resolution experiment.

No calls to the experiment code. Rebuild supported ties, treat each capacity
separately, calculate errors along the exact lower envelope, and find the
minimum cost of reaching the last required price by shortest paths.
"""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import csv
from fractions import Fraction as R
from functools import lru_cache
from pathlib import Path

BASE = Path(__file__).resolve().parent/'Evidence'
T = BASE/'Release'/'tables'
A = BASE/'Limits'/'precision'
STEPS = (0,1,10,50,100,500,1000)


def load(folder, name):
    with (folder/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def supported(y):
    h = []
    for k in range(len(y)):
        while len(h)>1:
            i,j = h[-2:]
            if (y[i]-y[k])*(j-i)<=(y[i]-y[j])*(k-i):
                break
            h.pop()
        h.append(k)
    return h


def pieces(lines):
    """All linear pieces in order of increasing price. Earlier indices win ties."""
    starts, chain = [], []
    for i,d in sorted(set(lines),key=lambda z:(-z[0],z[1])):
        if chain and i==chain[-1][0]:
            continue
        while chain:
            j,u=chain[-1]
            t=R(190*(d-u),j-i)-300
            if t>starts[-1]:
                break
            starts.pop()
            chain.pop()
        if chain and t>1000:
            continue
        starts.append(t if chain else R(0))
        chain.append((i,d))
    return list(zip(starts,starts[1:]+[R(1000)],chain))


@lru_cache(None)
def regret(y,available):
    def error(p,line):
        i,v=line
        a=300*p.denominator+p.numerator
        c=190*p.denominator
        return R(a*i+c*v-min(a*j+c*z for j,z in enumerate(y)),p.denominator)
    return max((error(p,l),p) for x,z,l in pieces(available) for p in (x,z))


def shortest(spans,g):
    """Cover price cells. A vertex records the end of a covered prefix."""
    if g:
        spans=[((b//g+1)*g, -(-a//g)*g, fee)
               for a,b,fee in spans if -(-a//g)<=b//g]
    else:
        spans=[(b,a,fee) for a,b,fee in spans]
    d={0:0}
    for r,l,fee in sorted(spans):
        z=min((v for j,v in d.items() if j>=l),default=10**6)
        if z+fee<d.get(r,10**6):
            d[r]=z+fee
    return d[1000+g]


@lru_cache(None)
def requirements(y,available):
    """Invert each piece of the gap function, then solve on the endpoint graph."""
    env=pieces(enumerate(y))
    sections=defaultdict(list)
    res=Counter()
    free=set(available)
    for h,(a,b,line) in enumerate(env):
        if line in free:
            continue
        res['earliest',0,0]+=1
        for g in STEPS[1:]:
            p=-(-a//g)*g
            res['earliest',g,0]+=int(p<b or (p==b and h==len(env)-1))
    for i,v in set(enumerate(y))|free:
        portions=defaultdict(list)
        for a,b,(j,u) in env:
            slope=i-j
            offset=300*slope+190*(v-u)
            ma,mb=offset*a.denominator+slope*a.numerator,offset*b.denominator+slope*b.numerator
            assert min(ma,mb)>=0
            for e in STEPS:
                first=ma<=e*a.denominator
                last=mb<=e*b.denominator
                if first or last:
                    portions[e].append((a if first else R(e-offset,slope),
                                        b if last else R(e-offset,slope)))
        for e,cells in portions.items():
            assert all(k[1]==l[0] for k,l in zip(cells,cells[1:]))
            sections[e].append((cells[0][0],cells[-1][1],int((i,v) not in free)))
    for e in STEPS:
        for g in STEPS:
            res['value',g,e]=shortest(sections[e],g)
            if e==0:
                assert res['value',g,e]<=res['earliest',g,0]
    return res


def restrict(y,menu,x,q,u):
    """Apply the official supplementation formula to the full menu."""
    held=set()
    for i in menu:
        t=max(i,y[i]-u)
        if t<=q:
            assert x<=t
            held.add((t-x,y[i]-y[x]))
    # Remove all dominated prices below x. For the short ordinary gap the
    # algorithm used one candidate. Here all free possibilities compete.
    undominated=[]
    for j,v in sorted(held):
        if not undominated or undominated[-1][1]>v:
            undominated.append((j,v))
    return tuple(v-y[x] for v in y[x:q+1]),tuple(undominated)


def six(cases,ys,menus):
    counts=Counter()
    for row in load(A,'Six'):
        k=row['key']
        x,q,b,g,e=[int(row[f]) for f in ['x','q','b','step_pence','tolerance_pence']]
        y=ys[k]
        u=b+int(cases[k]['D'])
        assert u==y[x]-x
        v,h=restrict(y,menus[k],x,q,u)
        z=requirements(v,h)[row['criterion'],g,e]
        chosen={int(i)-x for i in row['lists'].split()}
        assert len(chosen)==z==int(row['need'])
        avail=h+tuple((i,v[i]) for i in chosen)
        if g:
            assert all(min((300+p)*i+190*w for i,w in avail)<=
                       min((300+p)*i+190*w for i,w in enumerate(v))+e
                       for p in range(0,1001,g))
        else:
            assert regret(v,avail)[0]<=e
        near=h+tuple((i,v[i]) for i in [0,1,q-x-1,q-x])
        assert regret(v,near)[0]==R(row['four_gap_pence'])
        counts[k,x,q]+=1
    assert len(counts)==8 and set(counts.values())=={56}


def main():
    cases={r['key']:r for r in load(T,'Cases')}
    ys=defaultdict(list)
    for r in load(T,'Curves'):
        ys[r['key']].append(int(r['moves']))
    menus={k:supported(y) for k,y in ys.items()}
    six(cases,ys,menus)
    totals=Counter()
    demand=defaultdict(Counter)
    stats=defaultdict(Counter)
    checks=defaultdict(Counter)
    occurrences=defaultdict(set)
    witnesses=set()
    for k,r in cases.items():
        y,P=ys[k],menus[k]
        D,B,H=[int(r[f]) for f in ('D','b','H')]
        need=[w-j for j,w in enumerate(y)]
        f=list(reversed(need))
        m=list(reversed([need[j] for j in P]))
        pset=set(P)
        for b in range(max(y[0]-D,B+1)):
            tags=[]
            if b==B:
                tags.append('main')
            if b<y[0]-D:
                tags.append('binding')
                if (H-D)*85//100<=b<=(H-D)*95//100:
                    tags.append('band')
            if not tags:
                continue
            u=b+D
            x=len(f)-bisect_right(f,u)
            c=P[len(m)-bisect_right(m,u)]
            assert x<=c
            if c!=x:
                v,h=restrict(y,P,x,c,u)
                a=min(i for i,_ in h)+x
            else:
                a=x
            t=a
            calls=0
            while t:
                calls+=1
                if need[t-1]>u:
                    break
                t-=1
            assert t==x
            for tag in tags:
                z=checks[tag]
                z['amended_misses']+=int(a!=x)
                z['two_misses']+=int(a-2>x)
                z['two_calls']+=min(calls,2)
                z['two_complete']+=int(calls<=2)
                z['until_failure']+=calls
                z['extra_calls']+=max(0,calls-2)
                z['max_calls']=max(z['max_calls'],calls)
                totals[tag]+=1
            if x in pset:
                continue
            counts=requirements(v,h)
            for tag in tags:
                for typ,n in counts.items():
                    if n:
                        demand[tag,typ][n]+=1
            for name,I in [('menu',[]),('P2',[max(x,a-2)]),('x',[x]),('pair',[x,x+1])]:
                loss,p=regret(v,h+tuple((i-x,v[i-x]) for i in I))
                if loss:
                    if name=='pair' or (name=='menu' and b==B):
                        witnesses.add((k,x,b,name,loss,p))
                    for tag in tags:
                        z=stats[tag,name]
                        z['misses']+=1
                        z['max_pence']=max(z['max_pence'],loss)
                        z['above_50p']+=(loss>50)
                        z['above_100p']+=(loss>100)
                        occurrences[tag,name].add((k,x))
    assert totals==dict(main=198,binding=89052,band=6692)
    summary=load(A,'Summary')
    assert len(summary)==3*56
    for row in summary:
        tag=row['design']
        h=demand[tag,(row['criterion'],int(row['step_pence']),int(row['tolerance_pence']))]
        assert int(row['windows'])==totals[tag] and int(row['zero'])==totals[tag]-h.total()
        assert int(row['one'])==h[1] and int(row['two'])==h[2]
        assert int(row['more'])==h.total()-h[1]-h[2] and int(row['worst'])==max(h,default=0)
        assert int(row['additions'])==sum(i*n for i,n in h.items())
    for row in load(A,'Risk'):
        key=row['design'],row['rule']
        assert int(row['starts'])==len(occurrences[key])
        assert int(row['screens'])==len({k for k,x in occurrences[key]})
        for field in ('misses','above_50p','above_100p','max_pence'):
            assert R(row[field])==stats[key][field]
    for row in load(A,'Probes'):
        for field,value in checks[row['design']].items():
            assert value==int(row[field])
    given={(r['key'],int(r['x']),int(r['b']),r['rule'],R(r['max_pence']),R(r['at_pence']))
           for r in load(A,'Witnesses')}
    assert given==witnesses
    print('Price resolution, shortest-path reserve counts, regrets, probe charges and eight windows passed.')
    print('Checked 198 main, 89052 binding and 6692 near-main capacities.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()
