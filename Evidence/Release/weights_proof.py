"""Verify the branch cover and attainable utility in exact integer arithmetic.

Only the Python standard library is used. Untrusted optimizer outputs are
treated as proposed prices, lists and interval endpoints. No search solver
code is used. The recorded upper bound is a rational number, never rounded
down. All estimates in this checker are for the specific recorded inputs.
"""
from math import factorial
from pathlib import Path
from fractions import Fraction as F
from functools import lru_cache
from collections import Counter
from itertools import repeat
import json,sys,gzip,hashlib,time
D=Path(__file__).resolve().parents[1]/'results'
Q=1<<100
E=sum(F(-1,200)**j/factorial(j) for j in range(12))
assert F(1,200)**12/factorial(12)<F(1,Q)
B=1<<80
def up(x,d):return -((-x)//d)
def clip(z,a,b):return max(a,min(z,b))
ERR=1024
def log_floor(a,b):
    """Lower bound on Q log(a/b). Upper bound is returned value + 1024.

    For x=abs(a-b)/(a+b)<=2^-k use m=ceil(49/k) terms. Fixed point
    multiplication rounds the scaled odd powers down. Each power errs
    by at most four units by induction with x<=1/2. Division truncates
    by <1 more per term. Twice 49*5 units plus the tail <1024 units.
    """
    if a==b:return 0
    num,den=abs(a-b),a+b
    assert 2*num<=den and min(a,b)>0
    k=min(16,(den//num).bit_length()-1)
    m=up(49,k)
    t=(num<<100)//den
    p=t;v=p
    for j in range(3,2*m+1,2):
        p=(p*t*t)>>200
        v+=p//j
    return 2*v if a>b else -2*v-ERR
def log_ceil(a,b):
    return -log_floor(b,a)
def score_hash(values):
    return hashlib.sha256(json.dumps(values,separators=(',',':')).encode('ascii')).hexdigest()
def inputs(pkg):
    X=[];Y=[];Z=[]
    for a,b,s,r in pkg['pairs']:
        assert 0<a<B//3 and 0<b<B and 1<=r<=pkg['n'] and s in (0,1)
        assert int((a/B)*B)==a and int((b/B)*B)==b
        X.extend(repeat(a<<20,r));Y.extend(repeat(b<<20,r));Z.extend(repeat(bool(s),r))
    assert len(X)==pkg['n'] and sorted(X,reverse=True)==X
    assert min(X)>Q//100000 and sum(Z)==(len(X)+9)//10
    return X,Y,Z
def proof(pkg):
    u,s,m=inputs(pkg)
    n=len(u);k=(n+9)//10;M=sum(u);g=M//(1000*n);G=up(M,1000*n)
    L=[up(20*x*Q,21*Q-x) for x in u]
    H=[21*x*Q//(20*Q+x) for x in u]
    f=[x*E.numerator*Q//(x*E.numerator+(Q-x)*E.denominator) for x in u]
    assert all(0<l<z<z+2<h<Q//2 for l,z,h in zip(L,f,H))
    # Inward rounding for a common separator and a feasible list.
    t=clip(pkg['z'],max(l for l,y in zip(L,m) if not y),
           min(h for h,y in zip(H,m) if y)-G)
    lo=[max(l,t+G) if y else l for y,l in zip(m,L)]
    hi=[h if y else min(h,t) for y,h in zip(m,H)]
    assert all(l<=h for l,h in zip(lo,hi))
    if 'nu' in pkg:
        a=pkg['nu']
        def base(z):
            if a>Q:return max(z,Q-Q*Q//a)
            if a< -Q:return min(z,Q*Q//(-a))
            return z
        v=[clip(base(z),l,h) for z,l,h in zip(f,lo,hi)]
    else:
        assert len(pkg['trial'])==n
        v=[clip(z,l,h) for z,l,h in zip(pkg['trial'],lo,hi)]
    due=M-sum(v)
    i=max(range(n),key=(lambda i:hi[i]-v[i]) if due>=0 else (lambda i:v[i]-lo[i]))
    v[i]+=due
    assert sum(v)==M and all(l<=y<=h for y,l,h in zip(v,lo,hi))
    assert max(y for y,z in zip(v,m) if not z)+G<=min(y for y,z in zip(v,m) if z)
    risk=sum(r*max(log_ceil(a,b)-Q//200,log_ceil(Q-a,Q-b)) for (a,b),r in Counter(zip(u,v)).items())
    assert risk<=0,('primal price',risk/Q)
    score=sum(x for x,y in zip(s,m) if y)
    unconstrained=sum(sorted(s,reverse=True)[:k])
    inc=sum(s[:k]);best=score
    out=dict(id=pkg['id'],n=n,k=k,incumbent=inc,unrestricted=unconstrained,achieved=score,
             primal_upper=risk,unique_pairs=len(set(zip(u,s))),score_hash=score_hash(pkg['pairs']),
             swaps=sum(m[k:]),nodes=len(pkg['tree']))
    if not pkg['tree']:
        assert score==unconstrained
        return out|dict(bound=unconstrained,gap=0,optimal=True,leaves=0)
    # Fixed mass price nu=1/(1-c). For w=min(h,max(c,f)), bound
    # S=-sum_i {b_i(w_i)-nu*(w_i-u_i)} from above using the non-event
    # branch. The rounded w used here lies between w_i-2/Q and w_i.
    c=pkg['c'];assert 0<c<Q//3
    def slopeup(x):return up(x*Q,Q-c)
    def slopedown(x):return x*Q//(Q-c)
    wc=[min(h,max(c,z)) for h,z in zip(H,f)]
    budget=sum(r*(log_ceil(Q-y,Q-x)+slopeup(y+2-x)) for (x,y),r in Counter(zip(u,wc)).items())
    assert budget>0
    start,stop=pkg['window'];raw=pkg['tree']
    assert 0<=start<k<stop<=n
    core=s[start:stop];need=k-start;pref=sum(s[:start]);width=stop-start
    assert min(f[start:stop])>=c
    root=raw[0];A=root[1];Z=root[2];ref=f[k]
    assert 0<A<=Z<Q//2 and Z>=H[k-1]+1-g
    assert (not start or L[start-1]-1>Z) and (stop==n or H[stop]+1<A+g)
    # z<A would force at least one of the k+1 strongest names to leave.
    # Each would have f>=f[k] and thus this mandatory cost or more.
    assert (A<=L[k]-1 or (A<ref and log_floor(ref,A)+slopedown(ref-A)>budget))
    # Upper and lower ends for independent selected and rejected costs.
    # Only the active range is charged. All other penalties are nonnegative.
    ff=f[start:stop];hh=H[start:stop];ll=L[start:stop]
    @lru_cache(None)
    def high_U(y):return log_ceil(Q,Q-y)-slopedown(y)
    @lru_cache(None)
    def low_D(y):return log_floor(y,ref)+slopedown(y)
    U=[high_U(z+2) for z in ff];V=[low_D(z) for z in ff]
    @lru_cache(32)
    def inc_cost(x):
        r=log_floor(Q,Q-x)-slopeup(x)
        return [max(0,r-y) if z+2<x else 0 for y,z in zip(U,ff)]
    @lru_cache(32)
    def dec_cost(x):
        r=log_ceil(x,ref)+slopeup(x)
        return [max(0,y-r) if z>x else 0 for y,z in zip(V,ff)]
    # Establish tree coverage explicitly. Child order is immaterial.
    children=[[] for _ in raw]
    for j,(parent,a,b,op,val) in enumerate(raw):
        assert A<=a<=b<=Z
        if j==0:assert parent==-1
        else:
            assert 0<=parent<j
            children[parent].append(j)
    used=Counter()
    def leaf(a,b,positive,negative,rate):
        nonlocal best
        x=a+g
        p,q=inc_cost(x),dec_cost(b)
        yes=[l-1>b or val>budget for l,val in zip(ll,q)]
        no=[h+1<x or val>budget for h,val in zip(hh,p)]
        # A maximizer with least sum of incumbent ranks is closed upward
        # under (earlier position, no smaller utility). This is true at the
        # same separator by the exchange proof. It holds across the branches.
        for i in positive:
            for j in range(i+1):
                if core[j]>=core[i]:yes[j]=True
        for j in negative:
            for i in range(j,width):
                if core[j]>=core[i]:no[i]=True
        count=need-sum(yes)
        if count<0 or sum(no)>width-need or any(i and j for i,j in zip(yes,no)):
            used['box']+=1;return
        value=pref;spend=0;free=[];d=[]
        for i,amount in enumerate(core):
            if yes[i]:
                value+=amount;spend+=p[i]
            else:
                spend+=q[i]
                if not no[i]:free.append(amount);d.append(p[i]-q[i])
        assert 0<=count<=len(free)
        if spend+sum(sorted(d)[:count])>budget:
            used['cost']+=1;return
        assert rate is not None and rate>=0
        # Lagrangian upper value. Utility, charges and price are Q-scaled.
        # Keep both products unrounded until the final upward division.
        term=sorted((z*Q-rate*w for z,w in zip(free,d)),reverse=True)
        num=value*Q+rate*(budget-spend)+sum(term[:count])
        edge=up(num,Q)
        best=max(best,edge);used['price' if rate else 'order']+=1
    def walk(j,positive,negative):
        parent,a,b,op,val=raw[j]
        seq=children[j]
        if op=='leaf':
            assert not seq
            leaf(a,b,positive,negative,val);return
        assert len(seq)==2
        i,h=seq
        if op=='split':
            assert a<val<b and raw[i][1:3]==[a,val] and raw[h][1:3]==[val,b]
            walk(i,positive,negative);walk(h,positive,negative)
        else:
            assert op=='item' and 0<=val<width and raw[i][1:3]==raw[h][1:3]==[a,b]
            walk(i,positive+(val,),negative);walk(h,positive,negative+(val,))
    walk(0,(),())
    best=min(unconstrained,best)
    assert best<=unconstrained and best>=score
    return out|dict(bound=best,gap=best-score,optimal=score==best,leaves=sum(used.values()),categories=dict(used))
def run(tag='V',save=False,only=None):
    file=D/f'weighted_{tag}_pack.json.gz'
    with gzip.open(file,'rt',encoding='utf8') as h:items=json.load(h)
    checks=[];tic=time.perf_counter()
    for pkg in items:
        if only and pkg['id']!=only:continue
        r=proof(pkg)
        print(r['id'],r['nodes'],r['achieved']/Q,r['gap']/Q,r['primal_upper']/Q,round(time.perf_counter()-tic,2),flush=True)
        checks.append(r)
    assert checks
    if only:return checks
    p=D/f'weighted_{tag}_verify.json'
    content=dict(scale=Q,packed_sha=hashlib.sha256(file.read_bytes()).hexdigest(),problems=checks)
    if save:p.write_text(json.dumps(content,indent=1),encoding='utf8')
    assert json.loads(p.read_bytes())==content
    return checks
if __name__=='__main__':
    assert not sys.flags.optimize
    args=[x for x in sys.argv[1:] if x!='--save']
    for name in args or ['V','W']:run(name,'--save' in sys.argv)
