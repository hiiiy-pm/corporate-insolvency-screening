"""Independent S63 verification on expanded integer lines.

The solver is used only to obtain proposals in the boundary sweep. All
optimality and evidence checks below use the original two-sided audit,
without the residue pools, Euclidean descent or critical-ratio formula.
"""
from collections import Counter, defaultdict
import csv
from fractions import Fraction as F
from itertools import combinations, combinations_with_replacement
from math import gcd
from pathlib import Path
import sys

LIM = Path(__file__).resolve().parent/'Evidence'/'Limits'
sys.path.insert(0,str(LIM))
from Span import solve


def rows(name):
    with (LIM/'span'/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)


def tests(lines,L,H):
    """Endpoint and intersection charges as numerator-denominator pairs."""
    yield L,1
    yield H,1
    for (i,v),(j,z) in combinations(lines,2):
        n,d = v-z,j-i
        if d<0:
            n,d = -n,-d
        if L*d<n<H*d:
            yield n,d


def loss(lines,Y,L,H):
    worst = 0
    for n,d in tests(lines,L,H):
        diff = min(i*n+v*d for i,v in lines)-min(i*n+v*d for i,v in Y.items())
        if diff > worst*d:
            worst = F(diff,d)
    return worst


def families():
    expected = {(n,b) for n in range(2,11) for b in range(1,18)}
    expected.update((n,190) for n in (2,3,5,10,20,86,189,190,191))
    # S44 official witness and uniform log-loss protection in millionths.
    witness = [(20000,19994,1),(20000,19982,1),(10000,10003,8)]
    assert sum((v-u)*n for u,v,n in witness)==0
    assert 19994-19982==12
    for u,v,_ in witness:
        ratio = F(v*(10**6-u),u*(10**6-v))
        assert F(20,21)<=ratio<=F(21,20) and ratio>=F(200,201)
    assert sum(F((v-u)*n,10**6-v) for u,v,n in witness)<0
    assert F(2,98)*F(20,21)>F(1,99)*F(21,20)
    for z in rows('Family'):
        N,B,L,H,w,m,K,G,b,x,U = (int(z[k]) for k in
                                  'N B L H w m K G b x U'.split())
        expected.remove((N,B))
        assert U-x==N and int(z['spread'])==H-L+1==3*B+1-2*((B+N-1)//N)
        assert K==2*w+m and gcd(w,m)==1 and w+m<=G<=K and b==G*9//10
        unit = F(12*K,100)/(20*K+G-F(K-G,2)+w+m)
        assert 0<unit*(3+F(m,w))<1
        assert K-w<=G and K+m==2*(w+m)
        # Smallest r with r + min(j,w)*m/w >= w+m for j <= w.
        y = [w+m-(j*m//w) for j in range(w+1)]
        assert x==next(j for j,r in enumerate(y) if r<=b+j)
        assert y[0]-b>U
        Y = {j:B*y[j] for j in range(x,U+1)}
        def val(i,j):
            return loss([(i,Y[i]),(j,Y[j])],Y,L,H)
        e = val(x+1,U-1)
        assert val(x,U)==F(z['outer'])==F(B*(N-1),N)
        assert e==F(z['interior'])==B-(B+N-1)//N
        if N<=10:
            assert min(val(i,j) for i,j in combinations_with_replacement(Y,2))==e
        else:
            # Any strict improvement must beat the claim at both endpoints.
            lo = min(L*i+Y[i] for i in Y)
            hi = min(H*i+Y[i] for i in Y)
            for i in Y:
                if L*i+Y[i] < lo+e:
                    for j in Y:
                        if H*j+Y[j] < hi+e:
                            assert val(i,j)>=e
    assert not expected


def free_example():
    Y = {i:2*(47-32*i//15) for i in range(1,15)}
    pairs = set(combinations_with_replacement(Y,2))
    values = {}
    for z in rows('Free'):
        i,j = int(z['i']),int(z['j'])
        pairs.remove((i,j))
        lines = [(k,Y[k]) for k in {i,j}]
        assert loss(lines,Y,2,7)==F(z['paid_only'])
        values[i,j] = loss(lines+[(3,94)],Y,2,7)
        assert values[i,j]==F(z['with_free'])
        if (i,j)==(13,14):
            assert F(z['paid_only'])==34 and values[i,j]==18
    assert not pairs and min(values.values())==F(12,13)
    # S58.2. A positive endpoint saving alone need not reduce regret
    # after the free predecessor has been included in both portfolios.
    y = {j:2*(62-47*j//15) for j in range(1,15)}
    anchor, partner, free = (14,y[14]), (13,y[13]), (4,124)
    assert 10+y[14]-y[13] == 4
    assert loss([anchor],y,2,10)==50
    assert loss([anchor,partner],y,2,10)==46
    assert loss([anchor,free],y,2,10)==loss([anchor,partner,free],y,2,10)==36


def check(w,m,x,U,L,H,B):
    e,S,W,j0 = solve(w,m,x,U,L,H,B)
    Y = {j:-B*(m*j//w) for j in range(x,U+1)}
    pred = x-Y[x]//B
    free = [(pred,0)] if pred<=U else []
    assert loss([(j,Y[j]) for j in S]+free,Y,L,H)==e
    assert e<=F(B*(U-x-1),U-x)
    if j0 is None:
        assert free and pred==x and e==0 and not S
        return e,0,None
    assert j0 in (x,U) and j0 in S
    force = H if j0==x else L
    assert all(force*j+v>force*j0+Y[j0]+e
               for j,v in list(Y.items())+free if j!=j0)
    if not e:
        return e,0,j0
    assert len(S)==2 and set(S)<=set(W)<=set(Y) and len(set(W))==len(W)
    # Rivals lacking the forced budget lose against it at the forcing
    # price. Every remaining rival is a singleton or contains a partner.
    # Each set below lists all individual witnesses able to exclude it.
    required = []
    for i in Y:
        rival = [(k,Y[k]) for k in {i,j0}]+free
        cover = set()
        for n,d in tests(rival,L,H):
            rhs = min(n*j+d*v for j,v in rival)*e.denominator-d*e.numerator
            if any((n*j+d*v)*e.denominator<=rhs for j,v in free):
                cover.update(Y)
                break
            cover.update(j for j,v in Y.items() if (n*j+d*v)*e.denominator<=rhs)
        if not cover.intersection(S):
            required.append(cover)
    assert required and all(c.intersection(W) for c in required)
    assert len(W)==(3 if set.intersection(*required) else 4)
    return e,len(W),j0


def stopping():
    """Three outcomes for the next-gap test on one 90% construction."""
    B,w,m,x,U = 9,41,92,4,8
    G = 135
    assert 9*G//10==w+m-m*x//w-x==121 and w+m-121>U
    Y = {j:B*(w+m-m*j//w) for j in range(x,U+1)}
    for L in (14,15,16):
        H = L+22
        ranks = []
        for j in range(U,x,-1):
            benefit = x*L+Y[x]-j*L-Y[j]
            assert benefit>0
            r = F(benefit,j-x)
            assert not ranks or r>ranks[-1][0]
            diff = j*L+Y[j]-U*L-Y[U]
            if diff<B:
                v = loss([(x,Y[x]),(j,Y[j])],Y,L,H)
                ranks.append((r,diff,v,j-x))
        assert [v[-1] for v in ranks[:3]]==[4,3,2]
        e2 = min(v[2] for v in ranks[:2])
        assert e2==6 and ranks[2][1]==(8,6,4)[L-14]
        e = min(loss([(i,Y[i]),(j,Y[j])],Y,L,H)
                for i,j in combinations_with_replacement(Y,2))
        assert e==(6,6,F(9,2))[L-14] and (e2>e)==(ranks[2][1]<e2)
        assert (e2==ranks[2][1])==(L==15)
        assert solve(w,m,x,U,L,H,B)[0]==e


def grid():
    counts = defaultdict(Counter)
    for B in (2,5,11,190):
        for N in range(2,10):
            spread = 3*B+1-2*((B+N-1)//N)
            c = counts[B,N]
            for w in range(N+2,12):
                for m in range(1,5*w):
                    if gcd(m,w)>1:
                        continue
                    l0 = B*(m//w-1)+(B+N-1)//N
                    for L in {B+1,30*B//19,l0,l0-1}:
                        if L<B:
                            continue
                        for x in range(1,w-N):
                            e,k,a = check(w,m,x,x+N,L,L+spread,B)
                            c.update(windows=1,shorter=int(N<B),free=int(a is None),
                                     left=int(a==x),right=int(a==x+N),positive=int(e>0),
                                     three=int(k==3),four=int(k==4))
    for z in rows('Boundary'):
        B,N = int(z['B']),int(z['N'])
        assert int(z['spread'])==3*B+1-2*((B+N-1)//N)
        c = counts.pop((B,N))
        assert all(int(z[k])==v for k,v in c.items())
    assert not counts


if __name__=='__main__':
    families()
    free_example()
    stopping()
    grid()
    print('S63 length, forcing, losses and smallest certificates verified.')
