"""Independent S61 replay without the direct solver, anchor or residue pools.

Test optimal pairs by endpoint coverage and line intersections. For each
pair test every single additional witness by strict interval covering.
For ordinary windows every budget is available. The huge special scale
family has a separate exact reduction based on 19*m-30*w = 8.
"""
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from math import gcd
from pathlib import Path

E = Path(__file__).resolve().parent/'Evidence'
FEES = (300, 1300, 190)


def read(path):
    with (E/(path+'.csv')).open(encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def integers(z, *fields):
    return tuple(int(z[f]) for f in fields)


def parse(s, a=0):
    j = tuple(int(i)-a for i in s.split())
    assert j == tuple(sorted(set(j)))
    return frozenset(j)


def starts(w, m, x, U):
    """Large test only. Each 19-step run drops 30, except at one break.

    The first position in a run is no dearer at every price >= 300.
    This is valid both for competitors and for temporary witnesses.
    """
    assert 19*m-30*w == 8
    for j in range(x, min(x+19,U+1)):
        yield j
        k = (w - m*j%w + 7)//8
        if j + 19*k <= U:
            yield j + 19*k


def intersections(A, L, H):
    yield L, 1
    yield H, 1
    for i, (j,y) in enumerate(A):
        for k,z in A[:i]:
            if j != k:
                p, q = z-y, j-k
                if q < 0:
                    p,q = -p,-q
                if L*q < p < H*q:
                    yield p, q



def two_options(w,m,x,U,L,H,B,e,opposite_minimum):
    """S61.3. At most two pairs to test once the optimal value is known.

    Supply the opposite endpoint minimum in translated edge coordinates.
    This step needs only the S58 endpoint arithmetic. The independent
    evaluator checks the two candidates against all optimal pairs.
    """
    j0,t = (x,L) if H >= B*(m//w+2) else (U,H)
    g = gcd(t,B)
    n = B//g
    inv = pow(t//g,-1,n)
    anchor_cost = t*j0-B*(m*j0//w)
    h = t*w-B*m
    equality = set()
    strict = []
    for gap in range(0,int(e)+1,g):
        z = opposite_minimum+gap
        # Equivalent cost levels form one progression in an interval.
        lo,hi = x,U
        if h>0:
            lo,hi = max(x,(z-B)*w//h+1),min(U,z*w//h)
        elif h<0:
            lo,hi = max(x,-(z*w//(-h))),min(U,((B-z)*w-1)//(-h))
        elif not 0<=z<B:
            continue
        r = (z//g)*inv % n
        j = lo+(r-lo)%n if j0==x else hi-(hi-r)%n
        if lo<=j<=hi:
            assert j!=j0 and t*j-B*(m*j//w)==z
            if gap==e:
                equality.add(frozenset((j,j0)))
            else:
                i = abs(j-j0)
                strict.append((Q(anchor_cost-z,i),i,j))
    out = equality | {frozenset((j0,max(strict)[2]))}
    assert 1<=len(out)<=2
    return out


class Window:
    def __init__(self, w, m, x, U, fees, eps, extra=None):
        self.params = (w,m,x,U,*fees)
        self.L, self.H, self.B = fees
        self.e = eps
        self.p, self.q = eps.numerator, eps.denominator
        if extra is None:
            J = range(x,U+1)
        else:
            assert fees == FEES
            J = sorted(set(starts(w,m,x,U)) | extra)
        self.y = {i:-self.B*(m*i//w) for i in J}
        self.j = list(self.y)
        # The sole earlier supported budget can be supplemented at the
        # minimum revision limit exactly when its required index fits.
        pred = x+m*x//w
        self.free = [(pred,0)] if pred <= U else []
        self.ll = {j:j*self.L+y for j,y in self.y.items()}
        self.hh = {j:j*self.H+y for j,y in self.y.items()}

    def optimal(self):
        """Return every optimal pair given a strictly positive exact value.

        If the price-pair claim is zero, finding one such pair suffices.
        Budgets that miss both endpoints cannot occur in a positive optimum
        unless a single budget would already attain the same value.
        """
        y, e = self.y, self.e
        lo, hi = min(self.ll.values()), min(self.hh.values())
        if self.free:
            # Equality of the two heights makes x free and optimal at all
            # rates. Verify at both endpoints in this case.
            k = self.free[0][0]
            if k*self.L == lo and k*self.H == hi:
                assert e == 0
                return set()
            assert k*self.L > lo+e and k*self.H > hi+e
        a = [j for j,z in self.ll.items() if z<=lo+e]
        b = [j for j,z in self.hh.items() if z<=hi+e]
        if set(a) & set(b):
            # Check the singleton by direct pricing. Each regret function
            # for a fixed singleton is convex.
            j = min(set(a)&set(b))
            assert max(self.ll[j]-lo,self.hh[j]-hi) == 0 == e
            return set()
        best = set()
        for i in a:
            for j in b:
                bills = [(i,y[i]),(j,y[j])] + self.free
                value = 0
                for p,q in intersections(bills,self.L,self.H):
                    gap = min(p*h+q*v for h,v in bills) - min(p*h+q*v for h,v in y.items())
                    if gap > q*value:
                        value = Q(gap,q)
                assert value >= e
                if value == e:
                    best.add(frozenset((i,j)))
        assert best
        return best

    def trial(self, S):
        """Build a test for W >= S by covering the continuous price interval.

        To improve strictly on W, a pair needs a line at each endpoint.
        Their open intervals of strict improvement must overlap. All
        endpoint and intersection comparisons use integer cross products.
        """
        assert len(S) == 2
        q, p = self.q, self.p
        y = self.y
        if self.free:
            k = self.free[0][0]
            lines = [(j,y[j]) for j in S]
            for a,b in intersections(lines,self.L,self.H):
                assert (a*k-min(a*j+b*v for j,v in lines))*q >= b*p
        # Each entry is an open bound from one witness. None marks a
        # violation already at the endpoint. The lists touching left and
        # right are small after intersecting with the two execution lines.
        def endpoint(side):
            Lows = side == 'left'
            cost = self.ll if Lows else self.hh
            out = []
            for j in self.j:
                if (cost[j]-min(cost[h] for h in S))*q >= p:
                    continue
                span = {}
                for i in self.j:
                    if (cost[j]-cost[i])*q >= p:
                        span[i] = None
                    elif Lows and j>i:
                        # t < (e + y_i - y_j)/(j-i)
                        span[i] = (p+q*(y[i]-y[j]),q*(j-i))
                    elif not Lows and j<i:
                        # t > (y_j - y_i - e)/(i-j)
                        span[i] = (q*(y[j]-y[i])-p,q*(i-j))
                    else:
                        span[i] = (self.H+1 if Lows else self.L-1,1)
                out.append(span)
            return out

        left,right = endpoint('left'),endpoint('right')

        def valid(W):
            def front(ends, up):
                a,b = (self.L-1 if up else self.H+1),1
                for bounds in ends:
                    c,d = (self.H+1 if up else self.L-1),1
                    for i in W:
                        value = bounds[i]
                        if value is None:
                            break
                        u,v = value
                        if (u*d<c*v if up else u*d>c*v):
                            c,d = u,v
                    else:
                        if (a*d<c*b if up else a*d>c*b):
                            a,b = c,d
                return a,b
            a,b = front(left,True)
            c,d = front(right,False)
            return a*d <= c*b
        return valid

    def check(self, row, best, a):
        S = parse(row['pair'],a)
        T = parse(row['joint_pair'],a)
        assert best and {S,T} <= best
        paid = parse(row['points'],a)
        joint = parse(row['joint_points'],a)
        sizes = {}
        for option in best:
            valid = self.trial(option)
            assert not valid(option)
            third = [j for j in self.j if j not in option and valid(option | {j})]
            sizes[option] = 3 if third else 4
            for fixed, W in ((S,paid),(T,joint)):
                if fixed == option:
                    assert fixed < W <= set(self.j) and valid(W)
                    assert len(W) == sizes[fixed]
        assert sizes[T] == min(sizes.values())
        w0,m0,x0,U0,L,H,B = self.params
        opposite = self.ll if H>=B*(m0//w0+2) else self.hh
        candidates = two_options(*self.params,self.e,min(opposite.values()))
        assert candidates & best
        assert min(sizes[p] for p in candidates & best)==sizes[T]
        assert integers(row,'point_count','joint_count') == (len(paid),len(joint))
        if len(paid) == 3:
            i,j = sorted(S)
            k, = paid-S
            y = self.y
            price = Q(y[i]-y[j],j-i)
            assert self.L < price < self.H
            def gap(t):
                return min(t*h+y[h] for h in S) - (t*k+y[k])
            end = max(gap(self.L),gap(self.H)) == self.e
            middle = gap(price) == self.e
            assert end or middle
            assert row['method'] in (('endpoint','either') if end else ('switch','either'))
            if row['method']=='switch':
                assert middle
        else:
            assert row['method']=='four'
        assert int(row['direct_calls']) in (2,3)
        assert int(row['joint_calls']) >= int(row['direct_calls'])
        assert 1 <= int(row['representatives']) <= max(self.B//gcd(t,self.B) for t in (self.L,self.H))
        return tuple(sorted(sizes.values()))


def source():
    support = defaultdict(list)
    history = defaultdict(list)
    for z in read('Release/tables/Curves'):
        k = z['key']
        if int(z['supported']):
            support[k].append(int(z['j']))
        history[k].append(int(z['moves']))
    approvals = {z['key']:int(z['D']) for z in read('Release/tables/Cases')}
    for z in read('Limits/four/Separate'):
        if z['design']!='inside':
            continue
        k = z['key']
        x,U = integers(z,'x','U')
        a = max(j for j in support[k] if j<x)
        c = min(j for j in support[k] if j>x)
        Y = history[k]
        w,m = c-a,Y[a]-Y[c]
        assert all(Y[j]==Y[a]-m*(j-a)//w for j in range(a,c+1))
        assert Y[x] == int(z['b'])+approvals[k]+x
        yield 'inside',k,a,w,m,x-a,U-a,FEES,Q(z['loss_pence']),z['pair'],int(z['with_chord'])
    for z in read('Limits/logpairs/Stress'):
        if Q(z['exact']):
            yield 'broad','',0,*integers(z,'w','m','x','U'),FEES,Q(z['exact']),z['lists'],None
    for w in range(5,13):
        for m in range(1,6*w):
            if gcd(w,m)!=1:
                continue
            for x in range(1,w-2):
                for L,B in ((7,7),(8,7),(20,7),(191,190)):
                    yield 'boundary','',0,w,m,x,w-1,(L,L+3*B-1,B),None,None,None
    for z in read('Limits/logpairs/Scale'):
        yield 'scale',z['s'],0,*integers(z,'w','m','x','U'),FEES,Q(z['exact']),z['lists'],None


def main():
    groups = defaultdict(list)
    pending = {}
    for name in ('Witnesses','Scale'):
        for z in read('Limits/direct/'+name):
            a,w,m,x,U,L,H,B = integers(z,'a','w','m','x','U','L','H','B')
            label = (z['design'],z['key'],a,w,m,x-a,U-a,(L,H,B))
            assert label not in pending
            pending[label]=z
            groups[z['design']].append(z)
    totals = Counter()
    for tag,k,a,w,m,x,U,fees,eps,pair,count in source():
        row = pending.pop((tag,k,a,w,m,x,U,fees),None)
        if row is None:
            assert tag == 'boundary'
            Window(w,m,x,U,fees,Q(0)).optimal()
            totals[tag,()] += 1
            continue
        target = Q(row['loss'])
        assert 0 < target < fees[2]
        assert eps is None or target == eps
        assert pair is None or pair == row['pair']
        assert count is None or int(row['point_count']) == count
        supplied = parse(row['points']) | parse(row['joint_points']) if tag=='scale' else None
        model = Window(w,m,x,U,fees,target,supplied)
        best = model.optimal()
        sizes = model.check(row,best,a)
        totals[tag,sizes]+=1
    assert not pending
    for summary in read('Limits/direct/Summary'):
        v = groups.pop(summary['design'])
        assert len(v) == int(summary['positive'])
        for condition, value in (('three',3),('four',4)):
            for r in ('','joint_'):
                key = 'joint_count' if r else 'point_count'
                assert sum(int(row[key])==value for row in v)==int(summary[r+condition])
        for method in ('endpoint','switch','either'):
            assert sum(row['method']==method for row in v)==int(summary[method])
        for item in ('direct_calls','representatives','joint_calls'):
            assert max(int(row[item]) for row in v) == int(summary['maximum_'+item])
    assert not groups
    print('Minimum witness counts by optimal pair', totals)
    print('All S61 coverage and tie tests passed.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    main()
