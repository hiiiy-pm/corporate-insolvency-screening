"""Optional seeded cross-check for the S68 interval solver.

Run python -B StressPath.py at the package root. Generate 1,500 rounded
frontiers with one to three edges, including ties, clipped slopes,
empty rate intervals and shared point evidence. Use only prescribed
thresholds. These are software tests, not new observations.

The solver is the production path code. Its reference enumerates point
coverages and price boundaries from uncompressed height vectors, then
branches on each purchase that meets the first unmet requirement.
"""
from fractions import Fraction as F
from pathlib import Path
from random import Random
from functools import lru_cache
import sys
a=Path(__file__).resolve().parent
sys.path.insert(0,str(a/'Evidence/Limits'))
import PathAudit as solver

if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    rng=Random(389061)
    records=0
    multi=0
    for test in range(1500):
        slopes=sorted(set((rng.choice((1,3,5,8,15,20,27,31,42,54)),rng.randint(2,6))for i in range(1+test%3)),key=lambda v:-F(*v))
        y=[sum(m for m,w in slopes)]
        S=[0];J={}
        for m,w in slopes:
            a0=len(y)-1
            y.extend(y[a0]-(m*i)//w for i in range(1,w+1))
            S.append(a0+w)
            for j in range(a0+1,a0+w):
                if y[j]>y[-1] and rng.random()<.69:
                    J[j]=(a0,a0+w,rng.randint(y[-1]+1,y[j]))
        ends,sp,_,C,_=solver.pool.actions(y,S,J)
        multi+=sum(v>k for k,v in ends.items())
        # Find all changes of coverage directly from every integer position.
        cuts={solver.pool.LO,solver.pool.HI}
        for j,(_,_,d) in J.items():
            for i,z in enumerate(y):
                if i==j:continue
                q=F(d-1-z,i-j)
                if solver.pool.LO<q<solver.pool.HI:cuts.add(q)
        X=sorted(cuts)
        sets=set()
        for p in X+[(j+k)/2 for j,k in zip(X,X[1:])]:
            val=min(z+p*i for i,z in enumerate(y))
            sets.add(frozenset(j for j,(_,_,d)in J.items()if val-p*j>d-1))
        points=set(frozenset(j for j,(a1,c,d)in J.items() if j<=point<c and y[point]>=d)for point in range(len(y)))
        for fee in [F(1,2),1,F(3,2),4]:
            act=[(x,fee)for x in sets if x]+[(x,1)for x in points if x]
            @lru_cache(None)
            def expand(left):
                if not left:return 0
                lead=min(left)
                return min(z+expand(left-G)for G,z in act if lead in G)
            expected=expand(frozenset(J))
            got,_,_=solver.shortest(y,J,ends,C,fee)
            assert got==expected,(got,expected,test)
            records+=1
    print('Independent set-cover comparisons',records,'reusable point intervals across input instances',multi)

    # S68. Two triangles of residual obligations on adjacent rounded edges.
    # The maximum fractional packing equals three, even before rounding.
    from itertools import combinations
    y=[160-140*j//19 for j in range(20)]+[20-20*j//19 for j in range(1,20)]
    J={1:(0,19,138),3:(0,19,131),4:(0,19,116),
       21:(19,38,16),23:(19,38,15),24:(19,38,13)}
    lo,hi=F(30,19),F(130,19)
    blocks=[{1,3,4},{21,23,24}]
    pairs={frozenset(p) for block in blocks for p in combinations(block,2)}
    bounds=[(1,3),(3,4),(4,6),(21,23),(23,24),(24,26)]
    for (j,(_,c,d)),(L,R) in zip(J.items(),bounds):
        assert [k for k in range(j,c) if y[k]>=d]==list(range(L,R+1))
    # Test all boundary and interior cells, without solver preprocessing.
    cuts={lo,hi,F(13,2),F(19,3),F(5,2),F(8,5)}
    for j,(_,_,d) in J.items():
        for i,z in enumerate(y):
            if i!=j:
                q=F(d-1-z,i-j)
                if lo<=q<=hi:cuts.add(q)
    X=sorted(cuts)
    covers={frozenset(j for j,(_,c,d) in J.items() if j<=k<c and y[k]>=d)
            for k in range(len(y))}
    for rate in X+[(u+v)/2 for u,v in zip(X,X[1:])]:
        val=min(z+rate*i for i,z in enumerate(y))
        G=frozenset(j for j,(_,_,d) in J.items() if val-rate*j>d-1)
        assert G=={j for j,test in [(1,rate>F(13,2)),(4,rate>F(19,3)),
                                    (21,rate<F(5,2)),(24,rate<F(8,5))] if test}
        covers.add(G)
    assert {g for g in covers if len(g)>=2}==pairs
    assert all(F(len(g),2)<=1 for g in covers)
    # Sum the six pair inequalities. Each vertex occurs in exactly two.
    assert all(sum(j in g for g in pairs)==2 for j in J)
    assert F(len(pairs),2)==F(len(J),2)==3
    target=set(J)
    best=next(k for k in range(1,7) if any(set().union(*c)==target for c in combinations(covers,k)))
    ends,_,_,A,_=solver.pool.actions(y,[0,19,38],J)
    cost,cert,_=solver.shortest(y,J,ends,A,1)
    assert best==cost==4 and cert['extra']=='3 6 23 26'
    assert cert['rates']=='151/95 507/76' and cert['labels']=='0 2 3 4'
    print('S68 two triangles: fractional packing 3, enumeration and path 4.')

    # A complementarity check on a rounded frontier with three interior slopes.
    y=[155-97*j//20 for j in range(21)]+[58-19*j//6 for j in range(1,7)]+[39-39*j//20 for j in range(1,21)]
    J={10:(0,20,107),22:(20,26,49),23:(20,26,45),36:(26,46,20)}
    pts={frozenset(j for j,(_,c,d) in J.items() if j<=k<c and y[k]>=d) for k in range(len(y))}
    def at(q):
        val=min(z+q*i for i,z in enumerate(y))
        return frozenset(j for j,(_,_,d) in J.items() if val-q*j>d-1)
    left,mid,right=map(at,(F(39,20),F(19,6),F(97,20)))
    assert (left,mid,right)==({23,36},{22,23},{10,22})
    ends,_,_,A,_=solver.pool.actions(y,[0,20,26,46],J)
    assert {s for s,q in A}=={left,mid,right}
    def point_cost(covered):
        return next(k for k in range(5) if any(covered.union(*choice)==set(J)
                    for choice in combinations(pts,k)))
    costs=list(map(point_cost,(set(),left,right,left|right)))
    assert costs==[3,2,2,0] and solver.shortest(y,J,ends,A,1)[0]==2
    print('S68 complementary rate purchases: residual point costs',costs)
