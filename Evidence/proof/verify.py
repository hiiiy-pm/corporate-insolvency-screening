"""Independent enumeration check of the lower and upper certificates.

Uses no function from radius.py. Every local subset attaining its
necessary grade floor is visited directly in position order. The code
uses only integer comparison and rational scaling.
"""
from pathlib import Path
from fractions import Fraction
from collections import Counter
import itertools
import json
import sys

here=Path(__file__).resolve().parent
path=(Path(sys.argv[1]) if len(sys.argv)>1 else
      here.parent/"Original"/"Data"/"Research_Data.json")
answer=json.loads((here/"witness.json").read_text(encoding="utf8"))
data=json.loads(path.read_text(encoding="utf8"))["datasets"]
source=data["AprilInputs"]
items=sorted([(c,-g,-w,-o,-f) for c,g,w,o,f,n in source["records"] for _ in range(n)])
items=[(c,-g,-w,-o,-f) for c,g,w,o,f in items]
assert len(items)==4608
gids=[[i for i,x in enumerate(items) if x[0]==c] for c in range(4)]
grade=[x[1] for x in items]
weight=[x[2] for x in items]
outside=[x[3] for x in items]
focal,=[j for j,y in enumerate(items) if y[-1]]
prefix=[[0]+list(itertools.accumulate(grade[i] for i in cell)) for cell in gids]
quota,=[(a,394-a,67-b,b) for a in range(252,269) for b in range(17)
         if sum(prefix[c][u] for c,u in enumerate((a,394-a,67-b,b)))>=4437896]
assert quota==(252,142,51,16)
slack=sum(prefix[c][k] for c,k in enumerate(quota))-4437896
assert slack==1972
# Optional aggregate-preserving implementation at the minimizing count.
# Every firm whose grade is farther than the entire slack from its cell
# cutoff has constant membership. It can absorb a balancing shift without
# changing a single comparison, even if the outside count varies.
active_count = Counter(outside[i] for c,cell in enumerate(gids) for i in cell
                       if abs(grade[i]-grade[cell[quota[c]-1]])<=slack)
inert_count = Counter(outside)-active_count
assert active_count == {0:105,1:49} and inert_count == {0:368,1:4086}
assert (min(weight),max(weight))==(189,46323)
for mode in answer:
    assert Fraction(mode["radius"]) < min(min(weight),10**6-max(weight))
    assert all(inert_count[i] >= active_count[i] for i in (0,1))
print("Active and fixed positions",dict(active_count),dict(inert_count),flush=True)
seed={i for c,cell in enumerate(gids) for i in cell[:quota[c]]}
index={}
for c,cell in enumerate(gids):
    # Keep a compact independent index of every position which might
    # change. Capacity leaves out scores too low to reach the target.
    for i in cell:
        if i in seed or grade[i]>=grade[cell[quota[c]-1]]-slack:
            index[i]=1<<len(index)
outside_mask=sum(b for i,b in index.items() if outside[i])
focal_mask=index[focal]
seed_mask=sum(index[i] for i in seed)
def mask(ids):
    assert len(set(ids))==len(ids)
    return seed_mask ^ sum(index[i] for i in ids)
def check(ids,q,f):
    s=seed.symmetric_difference(ids)
    assert sorted(Counter(items[j][0] for j in s).items())==list(enumerate(quota))
    assert sum(grade[j] for j in s)>=4437896
    assert sum(outside[j] for j in s)==q
    assert (focal in s)==f
    return sum(weight[j] for j in s),mask(ids)
def local(c):
    # Recursively choose the next member. The best permissible completion
    # after any choice is bounded by the next highest grades.
    cell=gids[c]
    sums=prefix[c]
    b=quota[c]
    goal=sums[b]-slack
    def pick(start,need,g,v,m):
        if not need:
            yield sums[b]-g,v,m
            return
        for j in range(start,len(cell)-need+1):
            if g+sums[j+need]-sums[j]<goal:break
            i=cell[j]
            yield from pick(j+1,need-1,g+grade[i],v+weight[i],m|index[i])
    yield from pick(0,b,0,0,0)
checks=[]
blockers={}
for mode in answer:
    sensitive=outside_mask if mode["mode"]=="outsiders" else ~0
    for record in mode["by_q"]:
        q=record["q"]
        a=Fraction(record["radius"])
        t,m=check(record["forced"]["toggle"],q,True)
        x,r=check(record["excluding"]["toggle"],q,False)
        assert t==record["forced_value"] and x==record["excluding_value"]
        assert x-t==a*((r^m)&sensitive).bit_count()
        checks.append((m,sensitive,a.numerator,a.denominator,t,record))
        group=sorted((check(ids,q,False) for ids in record["blockers"]),reverse=True)
        blockers.setdefault(q,[]).append((sensitive,a.numerator,a.denominator,group))

def review_lower():
    # Every feasible list containing i must be blocked at every strictly
    # smaller radius by at least one feasible same-count rival.
    partial=[sorted((x,v,m) for x,v,m in local(c) if c or m&focal_mask) for c in range(4)]
    totals=Counter()
    def combine(c,g,v,m):
        if c<4:
            for y,w,b in partial[c]:
                if y+g>slack:break
                combine(c+1,g+y,v+w,m|b)
            return
        q=(m&outside_mask).bit_count()
        totals[q]+=1
        for sensitive,num,den,group in blockers[q]:
            for val,s in group:
                if (val-v)*den>=num*((m^s)&sensitive).bit_count(): break
            else: raise AssertionError(("not blocked",q,v))
    combine(0,0,0,0)
    for test in checks:
        assert totals[test[-1]["q"]]==test[-1]["forced_lists"]
    print("Forced lists",dict(sorted(totals.items())),flush=True)
    return totals

def review_upper():
    # For every transformed objective and exact cell grade loss, retain
    # the best value. No trade between utility and grade is used to prune.
    menus=[]
    for c,cell in enumerate(gids):
        active=sum(index[i] for i in cell if i in index)
        objectives=[(m&active,sensitive,num,den) for m,sensitive,num,den,t,r in checks]
        tab={}
        for loss,v,m in local(c):
            key=(loss,(m&outside_mask).bit_count(),int(bool(m&focal_mask)))
            vals=tab.setdefault(key,[-10**16]*len(checks))
            for j,(forced,sensitive,num,den) in enumerate(objectives):
                y=den*v-num*((m^forced)&sensitive).bit_count()
                if y>vals[j]:vals[j]=y
        menus.append(tab)
    # Independent convolution in the order 3, 2, 1, 0. Keep the
    # maximum over loss values for the final cell join.
    scores={}
    dp={(0,0,0):[0]*len(checks)}
    for c in [3,2,1,0]:
        nxt={}
        entries=sorted(menus[c].items())
        for (a,q,f),u in dp.items():
            for (b,z,h),v in entries:
                if a+b>slack: break
                key=(a+b if c else 0,q+z,f+h)
                prior=nxt.setdefault(key,[-10**16]*len(checks))
                for j in range(len(checks)):
                    if u[j]+v[j]>prior[j]:prior[j]=u[j]+v[j]
        dp=nxt
    for j,(m,sensitive,num,den,t,record) in enumerate(checks):
        q=record["q"]
        assert dp[0,q,0][j]==dp[0,q,1][j]==t*den
        best={h:max(v[j] for (_,k,_),v in dp.items() if k==h) for h in range(8)}
        lo=max([Fraction(0)]+[Fraction(best[h]-best[q],den*(q-h)) for h in range(q)])
        hi=min([Fraction(best[q]-best[h],den*(h-q)) for h in range(q+1,8)],default=None)
        interval=None if hi is not None and hi<lo else [str(lo),str(hi) if hi is not None else "infinity"]
        assert interval==record["linear_bonus_interval"]
        assert Fraction(record["bonus_for_this_count_only"])*den+best[q]>max(best.values())
    print("Exact tie and price interval verified for",len(checks),"witnesses.")

review_lower()
review_upper()

