"""Separate checks for S38. No dependency on the replication modules.

Run with CPython 3.12 from the package root. Independent interval recursion
for paid requests, direct enumeration of joint coverage on short frontiers,
and an independent check of all binding capacities at the two stated tariffs.
"""
from pathlib import Path
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations_with_replacement
from collections import Counter, defaultdict
from bisect import bisect_left
import csv

root = Path(__file__).resolve().parent/'Evidence'/'Limits'


def read(name):
    with (root/(name+'.csv')).open('r',encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def key(z):
    return z['pop'],z['key'],z['seed']


def obligations(r,l,u,share):
    forced=0
    tasks=[]
    for i in range(1,len(r)-1):
        missing=r[i]<u[i] and (not share or r[i]<r[i-1])
        if not missing and l[i]==r[i]:
            continue
        q=int(not missing)
        a=max([F(0)]+[F(r[i]-r[j]-q,j-i) for j in range(i+1,len(r))])
        b=min(F(r[j]-r[i]+q,i-j) for j in range(i))
        if a>=b:
            forced+=1
        else:
            tasks.append((a,b))
    return forced,tasks


def payment(forced,tasks,alpha):
    # At cutoff s the remaining intervals have left endpoints >=s. If the
    # first price is just below b, all finishing strictly before b pay one
    # point each and only the intervals starting at or after b survive.
    cuts=sorted({b for a,b in tasks},reverse=True)
    best={}
    for s in cuts+[F(0)]:
        pending=sorted(b for a,b in tasks if a>=s)
        best[s]=min([len(pending)]+[bisect_left(pending,b)+alpha+best[b] for b in set(pending)])
    return forced+best[F(0)]


def all_ranges():
    table=defaultdict(list)
    for z in read('joint/Bounds'):
        table[key(z)].append(z)
    results={(key(z),z['mode'],int(z['alpha'])):z for z in read('tariff/Windows')}
    assert len(results)==12880
    for k,rows in table.items():
        r,l,u=([int(z[col]) for z in rows] for col in ('r','L','U'))
        for share in (True,False):
            model='reuse' if share else 'separate'
            f,I=obligations(r,l,u,share)
            for a in (1,2,3,4,5,8,10,11,16,32):
                obs=results[k,model,a]
                assert int(obs['points_only'])==f+len(I)
                assert int(obs['ideal'])==payment(f,I,a)
                assert int(obs['tariff_rule'])==int(obs['points'])+a*int(obs['prices'])
    print('12,880 weighted optima verified by a left-to-right interval recursion.')


def tiny():
    # Action masks include every missing list and every missing proof,
    # including repeated values. Propagate returned lists explicitly.
    opt=[0]*4
    runs=0
    for n in range(3,8):
        vectors=[[4,*reversed(z),0] for z in combinations_with_replacement(range(5),n-2)]
        l=[4]+[0]*(n-1)
        for y in vectors:
            cuts={F(0)}
            for i in range(n):
                for j in range(i+1,n):
                    cuts.update(F(y[i]-y[j]+d,j-i) for d in (-1,0,1) if y[i]-y[j]+d>0)
            p=sorted(cuts)
            prices=p[1:]+[(a+b)/2 for a,b in zip(p,p[1:]+[p[-1]+1])]
            witness=[sum(1<<(n+k) for k in range(i,n) if y[i]==y[k]) for i in range(n)]
            point=[witness[i]|(1<<i) for i in range(n)]
            price=set()
            for t in prices:
                h,i=min((v+t*j,j) for j,v in enumerate(y))
                price.add(witness[i]|sum(1<<j for j in range(n) if h-t*j>y[j]-1))
            @lru_cache(None)
            def best(mask,c):
                if mask==0:
                    return 0
                bit=mask&-mask
                return min([1+best(mask&~v,c) for v in point if v&bit]+
                           [c+best(mask&~v,c) for v in price if v&bit])
            for u in vectors:
                if any(a<b for a,b in zip(u,y)):
                    continue
                runs+=1
                aim=sum(1<<(n+i) for i in range(n) if u[i]>y[i])
                aim+=sum(1<<i for i in range(n) if l[i]<y[i])
                f,I=obligations(y,l,u,True)
                for j,c in enumerate((1,2,3,5)):
                    q=best(aim,c)
                    assert payment(f,I,c)==q
                    opt[j]+=q
    assert runs==7666 and opt[0]==20719
    print('30,664 weighted reuse checks by union of reply masks.',opt)


def budgets():
    profiles=defaultdict(list)
    for z in read('../Release/tables/Curves'):
        profiles[z['pop'],z['key']].append((int(z['moves']),int(z['supported'])))
    agg=defaultdict(Counter)
    alone=Counter()
    for z in read('../Release/tables/Cases'):
        pop=z['pop']
        d,h=map(int,[z['D'],z['H']])
        y,P=zip(*profiles[pop,z['key']])
        support=[j for j in range(len(y)) if P[j]]
        cut=[d+i-v for i,v in enumerate(y)]
        for lp in (0,1000):
            p=300+lp
            val=[(p*i+190*y[i],i) for i in range(len(y))]
            full=val[:]
            menu=val[:]
            for i in range(len(y)-2,-1,-1):
                full[i]=min(val[i],full[i+1])
                menu[i]=min(val[i],menu[i+1]) if P[i] else menu[i+1]
            for b in range(y[0]-d):
                x=bisect_left(cut,-b)
                i=bisect_left(support,x)
                a=support[i-1]
                j=y[a]-d-b
                added=max(x,min(j,support[i])-2)
                sup=min(menu[x],(p*j+190*y[a],j))
                assert min(sup,*val[x:x+2])==full[x]
                alone[pop,lp]+=int(min(val[x:x+2])[0]>full[x][0])
                test=min(sup,val[added])
                delta=test[0]-full[x][0]
                saved=test[1]-full[x][1]
                for scope in ['all']+(['band'] if 85*(h-d)//100<=b<=95*(h-d)//100 else []):
                    agg[pop,lp,scope].update(cases=1,misses=int(delta>0),loss=delta,
                        approvals_saved=saved,bill_change=lp*saved-delta)
    for z in read('neighborhood/Costs'):
        if z['rule']=='P2':
            a=agg[z['pop'],int(z['lambda_pence']),z['window']]
            assert a and all(int(z[k])==v for k,v in a.items())
    assert sum(v['cases'] for (p,h,s),v in agg.items() if h==0 and s=='all')==89052
    assert [alone[p,v] for v in (0,1000) for p in ('history','vintage')]==[21386,1516,5761,375]
    print('Without the menu, strict misses by population and allowance in pence:',dict(alone))
    print('All 89,052 binding capacities, both charges and the narrower band agree.')


if __name__=='__main__':
    all_ranges()
    tiny()
    budgets()

