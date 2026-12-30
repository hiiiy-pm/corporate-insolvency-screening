"""Exhaustive finite checks. Pure Python. No empirical or personal data."""
from itertools import combinations,product
from decimal import Decimal as D,getcontext
from fractions import Fraction
def subsets(n,k):
    return [frozenset(c) for c in combinations(range(n),k)]
def trace(n,k):
    T=subsets(n,k);L=T[0];index={t:i for i,t in enumerate(T)}
    ideals=[]
    for u in T:
        ideals.append(sum(1<<j for j,t in enumerate(T) if all(a<=b for a,b in zip(sorted(t),sorted(u)))))
    masks={0}
    for ideal in ideals:masks.update([u|ideal for u in masks])
    tested=0
    for m in masks-{0}:
        ok=[b for i,b in enumerate(T) if m>>i&1]
        for t in T:
            r=len(t-L)
            for d in range(r+1):
                h=r-d
                q=L.difference(sorted(L-t,reverse=True)[:h]).union(sorted(t-L)[:h])
                vals=[len(b-L) for b in ok if len(t-b)<=d]
                assert (q in ok)==bool(vals) and (not vals or min(vals)==h)
                tested+=1
    print('Shifted families n,k,nonempty ideals,tests',n,k,len(masks)-1,tested)
def is_matroid(f):
    return all(any((x-{i})|{j} in f for j in y-x) for x in f for y in f for i in x-y)
def bases(n,k):
    T=subsets(n,k);L=T[0]
    na=nn=ct=0
    for mask in range(1,1<<len(T),2):
        f={x for i,x in enumerate(T) if mask>>i&1}
        if not is_matroid(f):continue
        na+=1
        for t in T:
            rank=max(len(t&u) for u in f)
            r=len(t-L)
            for d in range(r+1):
                vals=[len(u-L) for u in f if len(t-u)<=d]
                assert (rank>=k-d)==bool(vals) and (not vals or min(vals)==r-d)
                nn+=1
        for s in product(range(3),repeat=n):
            scores={t:sum(s[i] for i in t) for t in T}
            for z in range(scores[L],max(scores.values())+1):
                good=[t for t in T if scores[t]>=z]
                R=min(len(t-L) for t in good)
                pts=[]
                for d in range(R+1):
                    y=[len(t-L) for t in good if min(len(t-u) for u in f)<=d]
                    if y:pts.append(min(y))
                for i,j,l in combinations(range(len(pts)),3):
                    num=((l-j)*pts[i]+(j-i)*pts[l])
                    assert pts[j]<=(num+l-i-1)//(l-i)
                for d in range(0,R+1):
                    vals=[len(t-L) for t in good if min(len(t-u) for u in f)<=d]
                    if vals:
                        assert min(vals)==pts[len(pts)-1-R+d]
                ct+=1
    print('Matroids n,k,families,canonical cost tests,price sequences',n,k,na,nn,ct)
trace(6,3);trace(7,3);bases(5,2)
getcontext().prec=70
def phi(t):return -(1-t).ln()-t
q=(-D('.005')).exp()
def f(t):return q*t/(1-t+q*t)
for x in map(D,('.029575','.029576')):
    A=D('.03');B=D('.0011');D0=D('.0002');m=A+2*x+6*B+D0
    P=f(A);T=P+m/10000;H=21*D0/(20+D0)
    c=(m-P-T-H-f(x))/6
    F=phi(P)+phi(T)+phi(f(x))+6*phi(c)+phi(H)-phi(A)-2*phi(x)-6*phi(B)-phi(D0)
    print('Hardness endpoints: x,F,c',x,F,c)

# Counterexample for closure without the matroid property. K=4t, 4t near and
# 2t far, values expressed in tenths. Enumerate all feasible cell counts.
for t in range(2,20):
    K=4*t
    series=[]
    for d in range(2*t+1):
        opt=min(x+y for x in range(K+1) for y in range(2*t+1)
                if x+y<=K and x+2*y>=K and (y<=d or x+y<=t+d))
        series.append(opt)
    assert series==[K-j if j<t else 2*t for j in range(2*t+1)]
    gap=series[t-1]+2*(t-1)-min(v+2*j for j,v in enumerate(series))
    assert gap==t-1
    if t==3:print("Down-set example t=3",series,"price gap at d=2",gap)
print("Verified the non-matroid family for t=2,...,19")
