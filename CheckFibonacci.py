"""Verify the single-bound construction independently of the experiment.
No calls to Fibonacci.py. In particular, use a path problem for storage.
"""
import csv
from pathlib import Path
from fractions import Fraction as F
from functools import lru_cache
from math import ceil,floor

def read(name):
    with (Path(__file__).resolve().parent/'Evidence/Limits/fibonacci'/(name+'.csv')).open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f))

@lru_cache(None)
def fib(n):
    return n if n<2 else fib(n-2)+fib(n-1)

def cost(p,j):
    return (300+p)*j+190*y[j]

def span(j,e):
    # Work in relative slope units. Minimise against EVERY cap for small cases.
    left,right=F(30,19),F(130,19)
    p=j or 3
    for i in (range(1,w+1) if k<=5 else vertices):
        diff=190*(y[j]-y[i])-e
        if i==p:
            if diff>0:return None
        elif i>p:left=max(left,F(diff,190*(i-p)))
        else:right=min(right,F(diff,190*(i-p)))
        if left>right:return None
    return 190*left-300,190*right-300

def shortest(part,step,chosen):
    # A vertex represents one feasible interval. An arc continues coverage
    # with a strictly larger right endpoint and no intervening price gap.
    reach={}
    allowed=set(chosen)|{0,w}
    end=1000//step if step else 1000
    arcs=[]
    for j,(a,b) in part.items():
        x,z=(ceil(a/step),floor(b/step)) if step else (a,b)
        if x<=z:arcs.append((z,x,j))
    inc=int(bool(step))
    last=-inc
    for z,x,j in sorted(arcs):
        if x<=last+inc and j in allowed:last=max(last,z)
        d=0 if x==0 else min((v for v,t in reach.items() if t+inc>=x),default=w+1)
        # Endpoints are sorted. At fixed path cost only the furthest is needed.
        # Nonnegative costs make transitions at equal endpoints redundant.
        if d<=w:reach[d+int(j not in (0,w))]=z
    assert last==end
    return min(d for d,z in reach.items() if z==end)

scales,points,tols=map(read,['Scales','Vertices','Tolerance'])
grid=(0,1,10,50,100,500,1000)
assert (len(scales),len(points),len(tols))==(77,110,294)
for k in range(4,15):
    w=fib(2*k+1);m=fib(2*k+3);K=2*w+m
    g=next(i for i in range(w+m,K+1) if 9*i//10==w+m-3)
    # Incumbent and official vectors in millionths per K slots.
    groups=[(20000,19994,1),(20000,19982,1),(10000,10003,8)]
    assert sum((a-b)*n for a,b,n in groups)==0 and 19994-19982==120000//10000
    for a,b,n in groups:
        assert F(20,21)<F(b*(10**6-a),a*(10**6-b))<F(21,20)
    assert sum(n*max(F(a-b,b)-F(5,1000),F(b-a,10**6-b)) for a,b,n in groups)<0
    # Use base 2, increments +1 on g, -1/2 on other high outsiders,
    # +1+m/w on w low. Unrestricted gain K+m. Rescale to mass.
    scale=F(120000*K,10**6)/(20*K+g-F(K-g,2)+w+m)
    assert 0<scale*(3+F(m,w))<1 and 0<(K-g)<=w
    y=[w+m-(m*j//w) for j in range(w+1)]
    for j,r in enumerate(y):
        assert r>=w and 0<=r-j<=g and w*(r-1)+m*j<w*(w+m)<=w*r+m*j
        assert j in (0,w) or w*(w+m-r)<m*j
    assert y[0]>9*g//10==y[1]-1
    vertices=[fib(2*t+1) for t in range(k+1)]
    # Primitive supporting inequalities and equality at both ends.
    for u in range(1,k+1):
        A,B=fib(2*u+1),fib(2*u)
        assert A*w>B*(m-w)
        assert all(A*i-B*(i*(m-w)//w)==1 for i in vertices[u-1:u+1])
        if u<k:assert A*fib(2*u+2)-B*fib(2*u+3)==1
    lines=[q for q in points if int(q['k'])==k]
    assert [int(q['cap']) for q in lines]==vertices
    for t,row in enumerate(lines):
        j=vertices[t];a,b=map(F,[row['low_pence'],row['high_pence']])
        assert a<b and a==(F(190*fib(2*t+3),fib(2*t+2))-110 if t<k else 0)
        assert b==(F(lines[t-1]['low_pence']) if t else 1000)
        assert int(row['turnover'])==y[j] and int(row['new'])==int(t<k)
        assert min(vertices,key=lambda i:cost((a+b)/2,i))==j
    for step in grid:
        row,=[q for q in scales if int(q['k'])==k and int(q['step_pence'])==step]
        assert list(map(int,[row[a] for a in ['width','drop','slots','firms','greedy','b']]))==[w,m,K,10*K,g,y[1]-1]
        need=[int(q['cap']) for q in lines[:-1] if not step or q==lines[0] or ceil(F(q['low_pence'])/step)*step<F(q['high_pence'])]
        assert list(map(int,row['additions'].split()))==need and len(need)==int(row['earliest'])
    # Verify the mandatory-list interval of S44 against all other budgets.
    for j in range(1,k):
        a,b=map(F,[lines[j]['low_pence'],lines[j]['high_pence']])
        u,v=fib(2*j),fib(2*j+2)
        assert (b-a)*u*v==190 and (w+m-y[vertices[j]])==fib(2*j+3)
        center=(u*b+v*a)/(u+v)
        for half in ((a+center)/2,(b+center)/2):
            # Use integer numerators, including non-vertex budgets.
            den=half.denominator
            C=300*den+half.numerator
            best=C*vertices[j]+190*den*y[vertices[j]]
            test=range(1,w+1) if k<=10 else vertices
            assert all(i==vertices[j] or (C*i+190*den*y[i]-best)*(u+v)>=95*den for i in test)
        assert m*vertices[j]-w*fib(2*j+3)==fib(2*(k-j))
    if k==7:
        for p0,opt,diff in [(F(198),13,32),(F(395,2),34,40)]:
            assert min(range(1,w+1),key=lambda j:cost(p0,j))==opt
            assert min(cost(p0,j) for j in (1,2,w))-cost(p0,opt)==diff
    if k<=9:
        for eps in grid:
            part={j:s for j in range(w+1) if (s:=span(j,eps)) is not None}
            for step in grid:
                row,=[q for q in tols if (int(q['k']),int(q['step_pence']),int(q['tolerance_pence']))==(k,step,eps)]
                chosen=list(map(int,row['chosen'].split()))
                assert len(chosen)==int(row['count'])==shortest(part,step,chosen)
print('All 11 grade instances, 110 price ranges, 77 earliest and 294 tolerance designs verified.')
