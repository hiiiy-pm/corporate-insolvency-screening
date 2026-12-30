"""Independent cost sensitivity on the disclosed initial states in S37.

The benchmark is offline. Point checks cost one. Every exact price reply costs
alpha point checks. No conversion to seconds or to archive records is made.
"""
import csv
from collections import defaultdict
from fractions import Fraction as Q
from itertools import combinations_with_replacement
from math import ceil
from pathlib import Path
root = Path(__file__).resolve().parent
out = root/'charges'


def read(name):
    with (root/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def save(name,rows):
    with (out/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def columns(y,l,u):
    """Enumerate price cells ending just below the first obstruction for each cap."""
    tasks = [i for i in range(len(y)) if l[i]<u[i]]
    assert not tasks or 0<min(tasks)<=max(tasks)<len(y)-1
    endpoints = {Q(0)}
    for i in tasks:
        allow = int(y[i]==u[i])
        a=max(Q(y[i]-allow-y[j],j-i) for j in range(i+1,len(y)))
        b=min(Q(y[j]+allow-y[i],i-j) for j in range(i))
        if b>max(0,a):
            endpoints.update([max(Q(0),a),b])
    prices=sorted(endpoints)
    masks=[]
    for x,z in zip(prices,prices[1:]):
        p=(x+z)/2
        a,b=p.numerator,p.denominator
        h,j=min((b*v+a*k,k) for k,v in enumerate(y))
        covered=0
        for i in tasks:
            # Only the returned cap can receive a new list.
            if (j==i or u[i]==y[i]) and h-a*i>b*(y[i]-1):
                covered |= 1<<i
        if covered and (not masks or masks[-1]!=covered):
            masks.append(covered)
    for i in tasks:
        ix=[j for j,m in enumerate(masks) if m>>i&1]
        assert not ix or max(ix)-min(ix)+1==len(ix)
    return len(tasks),masks


def best(n,masks,alpha):
    # Each newly reached cap is absent from the immediately preceding column.
    dp=[(0,0)]
    seen=[0]
    for m in masks:
        save,neg_k=max((s+(m&~p).bit_count()-alpha,k-1) for (s,k),p in zip(dp,seen))
        dp.append((save,neg_k))
        seen.append(m)
    saved,k=max(dp)
    return n-saved,-k,n-saved+alpha*k


def enumerate_small():
    """Independent cover by exact, breakpoint and interior prices plus point queries."""
    reports=[]
    for m in range(3,8):
        vectors=0
        for mid in combinations_with_replacement(range(5),m-2):
            y=[4]+list(mid[::-1])+[0]
            l=[4]+[0]*(m-1)
            cuts={Q(0)}
            for i in range(m):
                for j in range(i+1,m):
                    cuts.update(Q(y[i]-y[j]+a,j-i) for a in [-1,0,1] if y[i]-y[j]+a>0)
            grid=sorted(cuts)
            probes={p for p in cuts if p>0}|{(s+t)/2 for s,t in zip(grid,grid[1:]+[grid[-1]+1])}
            responses=set()
            for p in probes:
                h,j=min((v+p*i,i) for i,v in enumerate(y))
                responses.add((j,sum(1<<i for i,v in enumerate(y) if ceil(h-p*i)==v)))
            for a in combinations_with_replacement(range(5),m-2):
                u=[4]+list(a[::-1])+[0]
                if any(q<r for q,r in zip(u,y)):continue
                targets=sum(1<<i for i,v in enumerate(u) if v>l[i])
                right=sum(1<<i for i,v in enumerate(u) if v==y[i])
                bank={c&(right|1<<j)&targets for j,c in responses}
                n,masks=columns(y,l,u)
                assert n==targets.bit_count()
                # Number of price responses for every attainable union.
                unions={0:0}
                for col in sorted(bank):
                    for prev,cost in list(unions.items()):
                        unions[prev|col]=min(unions.get(prev|col,m+1),cost+1)
                for alpha in (1,2,3,5):
                    answer=min((k*alpha+n-z.bit_count(),k) for z,k in unions.items())
                    assert answer==best(n,masks,alpha)[:2]
                vectors+=1
        reports.append(dict(length=m,starts=vectors,charges=4,checks=4*vectors))
    assert sum(z['starts'] for z in reports)==7666
    save('Validation.csv',reports)


def main():
    out.mkdir(exist_ok=True)
    states=defaultdict(list)
    for z in read('joint/Bounds.csv'):
        states[z['pop'],z['key'],z['seed']].append(z)
    assert len(states)==644
    totals=defaultdict(lambda:[0]*7)
    results=[]
    for (pop,key,seed),xs in sorted(states.items()):
        xs.sort(key=lambda v:int(v['i']))
        y,l,u=([int(v[f]) for v in xs] for f in ('r','L','U'))
        n,cols=columns(y,l,u)
        limit=max((z.bit_count() for z in cols),default=0)
        for alpha in (1,2,3,4,5,8,10,16,32):
            cost,prices,points=best(n,cols,alpha)
            assert cost==prices*alpha+points and (n>cost)==(alpha<limit)
            data=totals[pop,seed,alpha]
            current=[1,int(n>0),n,cost,prices,points,int(cost<n)]
            for i,v in enumerate(current):data[i]+=v
            results.append(dict(pop=pop,key=key,seed=seed,alpha=alpha,open=n,cost=cost,prices=prices,
                                points=points,threshold=limit))
    summary=[dict(pop=g,seed=s,alpha=a,runs=n,active=r,open=m,cost=c,prices=i,points=j,strict=k)
             for (g,s,a),(n,r,m,c,i,j,k) in sorted(totals.items())]
    for q in read('joint/Summary.csv'):
        assert totals[q['pop'],q['seed'],1][3]==int(q['optimum'])
    save('Windows.csv',results)
    save('Summary.csv',summary)
    enumerate_small()
    print('Checked unit charges against joint optimum and 30,664 independent covers.')
    for z in summary:
        if z['alpha'] in (1,2,4,8,16) and z['seed'] in ('first','quarter','full'):
            print(*z.values())


if __name__=='__main__': main()

