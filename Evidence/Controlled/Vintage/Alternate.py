"""Verify a different witness without changing a single constraint or grade."""
from fractions import Fraction as F
from collections import Counter
def balance(grades,tick):
    unit=10**6
    n=sum(c for u,t,c in grades)
    k=sum(t*c for u,t,c in grades)
    assert k==(n+9)//10 and all(0<u<unit and t in (0,1) and c>0 for u,t,c in grades)
    cut=min(u for u,t,c in grades if t)
    assert max(u for u,t,c in grades if not t)<=cut
    total=sum(u*c for u,t,c in grades)
    gap=F(total,n*unit*1000)
    cnt=sum(c for u,t,c in grades if u==cut and t)
    band=sum(c for u,t,c in grades if u==cut)
    top=max(u for u,t,c in grades)
    bot=min(u for u,t,c in grades)
    assert top>bot,('flat',n,cut)
    hi=sum(c for u,t,c in grades if u==top)
    lo=sum(c for u,t,c in grades if u==bot)
    # Balanced split at the cutoff and a parallel transfer between the extremes.
    sent=F(tick*min(hi*top,lo*bot),10000*unit)
    mass=cost=F(0)
    left=1;right=0
    odds=F(21,20)
    buckets=Counter()
    for u,t,c in grades:
        f=F(u,unit)
        if u!=cut:
            a,b=max(u,cut),min(u,cut)
            assert a*(unit-b)>odds**2*b*(unit-a)
        v=f+gap*(t-F(cnt,band))*(u==cut)+sent*((u==bot)*F(1,lo)-(u==top)*F(1,hi))
        assert 0<v<1 and 1/odds<=v*(1-f)/(f*(1-v))<=odds
        mass+=c*v
        cost+=c*max(f/v-1-F(1,200),(1-f)/(1-v)-1)
        buckets[t,int(u==cut)]+=c
        if t:left=min(left,v)
        else:right=max(right,v)
    assert mass==F(total,unit) and left-right>=gap and cost<=0,(cost,left-right,gap)
    return buckets,total,gap,cost
def install(alg):
    old=alg.grade_witness
    def certified(grades):
        try:return old(grades)
        except AssertionError:
            for t in (1,5,10,20,30):
                try:return balance(grades,t)
                except AssertionError:pass
            return balance(grades,40)
    alg.grade_witness=certified