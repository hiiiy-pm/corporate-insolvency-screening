"""Independent geometry audit. Only standard-library modules, no solver imports."""
from fractions import Fraction as Q
from collections import Counter,defaultdict
from math import gcd
from pathlib import Path
from itertools import combinations
from functools import lru_cache
import csv

base=Path(__file__).resolve().parent/'Evidence'
def rows(f):
    with (base/(f+'.csv')).open(encoding='utf-8-sig',newline='') as file:
        yield from csv.DictReader(file)

def tables(f):
    return rows('Limits/geometry/'+f)

pell=[0,1]
while len(pell)<60:
    pell.append(2*pell[-1]+pell[-2])

def chain(y,x,c):
    s=[]
    for i in range(x,c+1):
        while len(s)>=2:
            a,b=s[-2:]
            if (b-a)*(y[i]-y[b])>(i-b)*(y[b]-y[a]):
                break
            s.pop()
        s.append(i)
    return s

def euclid(m,w,x):
    # Directions expressed by lengths and signed integer errors.
    u,v=w,m%w
    a,b=0,1
    r=(x*m)%w
    out=[x]
    while r:
        while u>r:
            assert u!=v
            if u>v:
                a+=b
                u-=v
            else:
                b+=a
                v-=u
        assert a*v+b*u==w and u<=r<u+v
        q,n=divmod(r,u)
        assert n<min(u,v) and n*2<r
        x+=q*a
        assert x<=w and n==m*x%w
        r=n
        out.append(x)
    assert x==w or gcd(m,w)>1
    return out


def check_math():
    tested=0
    for w in range(2,101):
        for m in range(1,w):
            if gcd(w,m)>1:
                continue
            y=[-(m*i//w) for i in range(w+1)]
            for i in range(1,w):
                seq=chain(y,i,w)
                assert seq==euclid(m,w,i)
                assert all(pell[k]*(j*m%w)<w for k,j in enumerate(seq,1))
                tested+=1
    print(tested,'primitive clipped edges, all strict vertices checked')
    for z in tables('Sharp'):
        k,N,w,m,G,K,b,x,v=map(int,(z[f] for f in 'k N w m G K b x competitor'.split()))
        assert pell[k]==N and gcd(w,m)==1 and 2*w+m==K and w+m<=G<=K
        # Incumbent and official probability witness in millionths, per slot.
        assert 19994+19982+8*10003==120000 and 19994-19982>=10
        assert 6*Q(1,980006)+18*Q(1,980018)-24*Q(1,989997)>0
        assert 0<m<3*w and 120*(3*w+m)*K < 1000*w*(20*K+G-Q(K-G,2)+w+m)
        Y=lambda t:w+m-m*t//w
        assert Y(x)-x==b==9*G//10<Y(x-1)-(x-1)
        chosen=list(map(int,z['selected'].split()))
        walk=euclid(m,w,x)
        assert len(chosen)==k and chosen==walk[:k]
        rate=300+Q(z['allowance'])
        assert 300<=rate<=1300 and x<v<w
        cost=lambda j:j*rate+190*Y(j)
        reserve=min(map(cost,chosen+[w]))
        assert reserve<rate*(Y(0)-b)+190*Y(0)
        assert reserve-cost(v)==Q(z['lower'])<Q(z['supremum'])==Q(190,N)
        assert 0<Q(z['lower'])
        switches=[Q(190*(Y(i)-Y(j)),j-i) for i,j in zip(walk,walk[1:])]
        assert all(300<p<1300 for p in switches)
        if w<=250000:
            assert walk==chain([Y(i) for i in range(w+1)],x,w)
    print('Pell families and competitor costs verified')


@lru_cache(None)
def review(y,held):
    # Strict optimality by direct half-line intersection, no vertex walk.
    active=[]
    lines=set(enumerate(y))|set(held)
    for j,v in enumerate(y):
        if (j,v) in held:
            continue
        lo=max([Q(300)]+[Q(190*(v-r),i-j) for i,r in enumerate(y) if i>j])
        hi=min([Q(1300)]+[Q(190*(r-v),j-i) for i,r in enumerate(y) if i<j])
        if lo<hi:
            active.append(j)
    plans=[]
    for k in range(1,5):
        add=active[:k]
        keep=set(held)|{(j,y[j]) for j in add}
        prices={300,1300}
        for (i,a),(j,b) in combinations(keep,2):
            if i!=j:
                q=Q(190*(a-b),j-i)
                if 300<q<1300:
                    prices.add(q)
        f=lambda s,p:min(i*p+190*v for i,v in s)
        worst=max(f(keep,p)-f(lines,p) for p in prices)
        plans.append((add,worst))
    return plans


def check_data():
    curves=defaultdict(list)
    paid=defaultdict(list)
    D={z['key']:int(z['D']) for z in rows('Release/tables/Cases')}
    for z in rows('Release/tables/Curves'):
        name=z['key']
        curves[name].append(int(z['moves']))
        if int(z['supported']):
            paid[name].append(int(z['j']))
    count=0
    for v in tables('Contractions'):
        y=curves[v['key']]
        a,c,i,z=map(int,[v[j] for j in ('a','c','i','z')])
        m,w=y[a]-y[c],c-a
        s=chain(y,i,c)
        assert s[1]==z and len(s)-1==int(v['positions'])
        assert [a+j for j in euclid(m,w,i-a)]==s
        assert Q(v['ratio'])==Q((z-a)*m%w,(i-a)*m%w)<Q(1,2)
        count+=1
    assert count==17024
    witness={(s['key'],int(s['b']),int(s['k']),int(s['deleted'])):s for s in tables('Deletion')}
    assert len(witness)==725
    n=0
    stats=defaultdict(Counter)
    for s,z in zip(tables('Filtered'),rows('Limits/slots/Plans'),strict=True):
        assert all(s[q]==z[q] for q in ('key','x','c','b','binding','main','band'))
        key=s['key']
        y=curves[key]
        b,x,c=map(int,[s[q] for q in ('b','x','c')])
        assert y[x]-x-D[key]<=b and (x==0 or y[x-1]-x+1-D[key]>b)
        assert c==next(j for j in paid[key] if j>=x)
        held={(c-x,y[c]-y[x])}
        if x<c:
            left=max(j for j in paid[key] if j<x)
            t=y[left]-D[key]-b
            if t<=c:
                held.add((t-x,y[left]-y[x]))
        ys=tuple(i-y[x] for i in y[x:c+1])
        for k,(add,e) in enumerate(review(ys,tuple(sorted(held))),1):
            a=str(k)
            assert Q(s['pence'+a])==e==Q(z['exact'+a])
            txt=' '.join(str(i+x) for i in add)
            assert txt==s['lists'+a]==z['exact'+a+'_lists']==z['greedy'+a+'_lists']
            if e:
                assert len(add)==k
                for j in add:
                    v=witness.pop((key,b,k,j+x))
                    p=300+Q(v['allowance'])
                    assert 300<=p<=1300
                    other=(set(enumerate(ys))|held)-{(j,ys[j])}
                    loss=min((i-j)*p+190*(s1-ys[j]) for i,s1 in other)
                    assert loss==Q(v['exclusion'])>e==Q(v['loss'])
            for t in (['binding',z['pop']] if int(z['binding']) else [])+[tag for tag in ('main','band') if int(z[tag])]:
                h=stats[t,k]
                h['windows']+=1
                h['forced' if e else 'zero']+=1
                h['lists']+=len(add)
                h['max_pence']=max(e,h['max_pence'])
        n+=int(z['binding'])
    assert n==89052 and not witness
    for v in tables('Summary'):
        h=stats.pop((v['design'],int(v['slots'])))
        assert all(h[q]==Q(t) for q,t in v.items() if q not in ('design','slots'))
    assert not stats
    print(n,'binding capacities, four sizes, 725 deletion prices verified')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    check_math()
    check_data()
