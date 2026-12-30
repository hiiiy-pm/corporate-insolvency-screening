"""Independent finite checks for list transfer and reverse proof propagation.

Standard library only. Run with Python 3.12 without -O. No replication imports.
The exact oracle used for the controller and the independent finite set cover
both break ties towards the smallest cap. All caps are zero-based.
"""
import csv
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import accumulate, combinations_with_replacement
from pathlib import Path
from random import Random

root = Path(__file__).resolve().parent/'Evidence'/'Limits'


def close(l):
    return tuple(accumulate(reversed(l),max))[::-1]


def ordered(z):
    return all(a>=b for a,b in zip(z,z[1:]))


@lru_cache(None)
def grid(n,height):
    # Superset of all list breakpoints and integer proof boundaries. Include
    # the ties, one point per open cell, and the unbounded cell on the right.
    cuts = sorted({F(a,b) for b in range(1,n) for a in range(height+2)})
    return tuple(cuts[1:]+[(x+y)/2 for x,y in zip(cuts,cuts[1:]+[cuts[-1]+1])])


def covers(r):
    """Direct DP on all still missing bits, without interval packing."""
    n = len(r)
    lists = [sum(1<<(n+k) for k in range(j,n) if r[j]==r[k]) for j in range(n)]
    common = set()
    for t in grid(n,r[0]-r[-1]):
        a,b = t.numerator,t.denominator
        p,j = min((v*b+k*a,k) for k,v in enumerate(r))
        # A price proof is already nonincreasing.
        proof = sum(1<<k for k,v in enumerate(r) if p-k*a>(v-1)*b)
        common.add(lists[j]|proof)
    actions = [common.copy(),common.copy()]
    for j in range(n):
        actions[0].add(lists[j]|(1<<j))
        actions[1].add(lists[j]|sum(1<<k for k in range(j+1) if r[k]==r[j]))

    @lru_cache(None)
    def solve(mask,back):
        if not mask:
            return 0
        bit = mask & -mask
        return 1+min(solve(mask & ~m,back) for m in actions[back] if m&bit)

    def exact(u,l,back):
        if back:
            l = close(l)
        missing = sum(1<<i for i in range(n) if l[i]<r[i])
        missing |= sum(1<<(n+i) for i in range(n) if u[i]>r[i])
        return solve(missing,back)
    return exact


@lru_cache(maxsize=8192)
def rounded(u):
    # Direct minimum over all chords, independent of the stack construction.
    return tuple(min([v]+[u[a]-((u[a]-u[b])*(i-a))//(b-a)
                         for a in range(i) for b in range(i+1,len(u))])
                 for i,v in enumerate(u))


@lru_cache(maxsize=16384)
def interval(u,i):
    left = max([F(0)]+[F(u[i]-u[j]-1,j-i) for j in range(i+1,len(u))])
    right = min(F(u[j]-u[i]+1,i-j) for j in range(i))
    return left,right


def oracle(r):
    def answer(i,t):
        if t is None:
            return i,r[i]
        _,j = min((v+k*t,k) for k,v in enumerate(r))
        return j,r[j]
    return answer


def controller(u,l,ask,hull,back,bisect=False):
    """Execute queries from the public bounds. The oracle is the only input
    carrying private values. Every request, including extra points, costs one.
    """
    n = len(u)
    assert not bisect or (hull and back)
    if back:
        l = close(l)
    trace,runs,changes = [],[],[]

    def request(i,t=None):
        nonlocal u,l
        j,value = ask(i,t)
        trace.append((i,t,j,value))
        if t is None:
            assert j==i
            changed = u[i]>value
            l = l[:i]+(value,)+l[i+1:]
        else:
            p = value+t*j
            prior = min(z+t*k for k,z in enumerate(u))
            assert p<=prior
            changed = p<prior
            a,b = t.numerator,t.denominator
            l = tuple(max(x,value-a*(k-j)//b) for k,x in enumerate(l))
        u = u[:j]+tuple(min(value,x) for x in u[j:])
        if back:
            l = close(l)
        assert all(x<=z for x,z in zip(l,u))
        return changed,j

    while l!=u:
        first = next(i for i in range(n) if l[i]<u[i])
        left,right = interval(u,first)
        i,t = first,None
        if left<right:
            bound = rounded(u) if hull else u
            prices = []
            for k in range(1,n-1):
                if l[k]<bound[k]:
                    a,b = interval(bound,k)
                    if a<b:
                        prices.append((a,-k))
            x,negative = max(prices)
            i,t = -negative,x+F(1,n*n)
            assert t<interval(bound,i)[1]
        changed,j = request(i,t)
        if not bisect:
            continue
        if changed:
            changes.append(j)
            continue

        # Matching price or unchanged first point. Resolve the anchor, then
        # certify the run up to its last member using only queried values.
        if l[i]<u[i]:
            request(i)
        assert l[i]==u[i]
        value = u[i]
        a,b = i,n
        cost = len(trace)
        while b-a>1:
            k = (a+b)//2
            if l[k]<u[k]:
                request(k)
            if u[k]==value:
                a = k
            else:
                b = k
        assert len(trace)-cost<=(n-1).bit_length()
        assert l[a]==u[a]==value
        runs.append((i,a,t))
    return u,trace,runs,changes


def verify_search(r,u,l,opt):
    answer,trace,runs,changes = controller(u,l,oracle(r),True,True,True)
    assert answer==r
    missing = {i for i in range(1,len(r)) if r[i]<r[i-1] and r[i]<u[i]}
    assert len(changes)==len(set(changes)) and set(changes)<=missing
    assert len(missing)<=opt
    assert len({b for _,b,_ in runs})==len(runs)<=opt
    ends = []
    for i,b,t in runs:
        assert r[i]==r[b] and (b==len(r)-1 or r[b+1]<r[b])
        assert close(l)[b]<r[b]
        x,z = interval(r,b)
        if x<z:
            assert t is not None
            a,c = interval(r,i)
            assert a<t<c and a<=x<z<=c
            assert all(z<=v or w<=x for v,w in ends)
            ends.append((x,z))
    steps = (len(r)-1).bit_length()
    assert opt<=len(trace)<=len(changes)+(2+steps)*len(runs)<=(3+steps)*opt
    return len(trace),len(runs)


def verify(r,u,l,minimum,count):
    f,g = minimum(u,l,False),minimum(u,l,True)
    assert g<=f
    count['starts'] += 1
    count['reverse saves'] += g<f
    if ordered(l):
        count['ordered'] += 1
        if r==rounded(r):
            assert f==g
            count['ordered and rounded'] += 1
        for hull in [False,True]:
            a,s,_,_ = controller(u,l,oracle(r),hull,False)
            b,t,_,_ = controller(u,l,oracle(r),hull,True)
            assert a==b==r and s==t
            assert f<=len(t)<=(2 if hull or r==rounded(r) else 3)*f
    cost,runs = verify_search(r,u,l,g)
    count['search queries'] += cost
    count['run searches'] += runs
    return f,g


def finite():
    flat,partial,closed = Counter(),Counter(),Counter()
    rng = Random(417)
    with (root/'selectors'/'Short.csv').open(newline='',encoding='utf-8-sig') as stream:
        records = {(z['r'],z['U']):(int(z['minimum']),int(z['back_min']))
                   for z in csv.DictReader(stream)}
    for n in range(3,8):
        seq = [(4,*reversed(z),0) for z in combinations_with_replacement(range(5),n-2)]
        low = (4,)+(0,)*(n-1)
        for r in seq:
            minimum = covers(r)
            for u in seq:
                if any(a>b for a,b in zip(r,u)):
                    continue
                key = tuple(' '.join(map(str,z)) for z in (r,u))
                assert verify(r,u,low,minimum,flat)==records.pop(key)
                # Replicate each start with arbitrary feasible lower bounds
                # and then give both protocols their common suffix closure.
                l = (4,*(rng.randint(0,v) for v in r[1:-1]),0)
                _,g = verify(r,u,l,minimum,partial)
                _,h = verify(r,u,close(l),minimum,closed)
                assert g==h
    assert not records and flat['starts']==7666
    for label,counts in zip(('Flat','Partial','Closed'),(flat,partial,closed)):
        print(label,dict(counts))


def hidden():
    # Prices expose only the endpoints. Each k needs one point proof at k-1
    # and one list at k. Two point checks suffice with reverse propagation.
    for h in range(1,9):
        m = (1<<h)+1
        top = 2*(m+1)
        u = (top,)*(m+1)+(0,)
        l = (top,)+(top-1,)*m+(0,)
        counts = []
        for k in range(2,m+1):
            r = (top,)*k+(top-1,)*(m-k+1)+(0,)
            assert all(top-2*i<l[i]<=r[i] for i in range(1,m+1))
            assert all(interval(r,i)[0]>=interval(r,i)[1] for i in (k-1,k))
            if h<=3:
                assert covers(r)(u,l,True)==2
            cost,runs = verify_search(r,u,l,2)
            assert runs==1
            counts.append(cost)
        print('Hidden',h,len(counts),min(counts),max(counts),sum(counts))


def replay():
    """Compare the worst-case safeguard to ordinary Hull on the stored starts."""
    def key(z):
        return z['pop'],z['key'],z['seed']

    arrays = {}
    with (root/'joint'/'Bounds.csv').open(newline='',encoding='utf-8-sig') as f:
        for z in csv.DictReader(f):
            current = arrays.setdefault(key(z),[])
            assert len(current)==int(z['i'])
            current.append(tuple(int(z[k]) for k in ('r','U','L')))
    result = Counter()
    with (root/'selectors'/'Ablation.csv').open(newline='',encoding='utf-8-sig') as f:
        for z in csv.DictReader(f):
            r,u,l = zip(*arrays.pop(key(z)))
            assert ordered(l)
            opt = int(z['back_min'])
            base = int(z['back_hull'])
            assert base==int(z['hull'])
            if rounded(r)==r:
                assert opt==int(z['minimum'])
            cost,runs = verify_search(r,u,l,opt)
            result.update(starts=1,active=int(opt>0),optimum=opt,ordinary=base,
                          queries=cost,searches=runs,wins=int(cost<base),
                          ties=int(cost==base and opt>0),losses=int(cost>base))
    assert not arrays
    assert result==Counter(starts=644,active=408,optimum=2670,ordinary=2722,
                           queries=2815,searches=419,wins=1,ties=342,losses=65)
    print('Reverse replay',dict(result))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled.')
    replay()
    finite()
    hidden()

