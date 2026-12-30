"""Independent S59 audit using strict and closed interval covers.

No production modules imported. Enumerate smaller witness sets and test
the disclosed price and point cost schedules for positive regret.
"""
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from itertools import combinations
from pathlib import Path

E = Path(__file__).resolve().parent/'Evidence'
RADII = (0,1,2,4,8,16,'all')


def read(path):
    with (E/(path+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)


def parse(z):
    s = tuple(map(int,z.split()))
    assert s==tuple(sorted(set(s)))
    return frozenset(s)


def menu(y):
    s = []
    for i in range(len(y)):
        while len(s)>1:
            j,k = s[-2:]
            if (y[j]-y[k])*(i-j) >= (y[j]-y[i])*(k-j):
                break
            s.pop()
        s.append(i)
    return frozenset(s)


def span(i,h,y,others,r,strict=True):
    """Rates at which line (i,h) falls within r of all comparison lines."""
    lo,hi = 299,1301
    for j in others:
        v = r+190*(y[j]-h)
        if i==j:
            if v<0 or strict and v==0:
                return None
        elif i<j:
            lo = max(lo,v/(i-j))
        else:
            hi = min(hi,v/(i-j))
    a,b = max(lo,300),min(hi,1300)
    if a>b or strict and a==b:
        return None
    return lo,hi


def complete(seq):
    front = 300
    for a,b in sorted(s for s in seq if s):
        if a>front:
            break
        front = max(b,front)
    return front>=1300


class Request:
    def __init__(self,z,y,P,D):
        self.y = y
        self.x,self.U,b = (int(z[j]) for j in ('x','U','b'))
        self.u,self.r = b+D,Q(z['exact'])
        assert 0 < self.r < 190
        self.spot = frozenset(range(self.x,self.U+1))
        self.F,self.paid = P&self.spot,self.spot-P
        self.S = parse(z['exact_lists'])
        self.changed = Q(z['best'])>self.r
        assert self.S == (frozenset((self.x,self.U-1)) if self.changed else parse(z['best_lists']))
        self.edges = []
        for a,c in zip(sorted(P),sorted(P)[1:]):
            if c-a<=1 or c<=self.x or a>=self.U:
                continue
            self.edges.append((a,c))
            assert 300*(c-a)<=190*(y[a]-y[c])<=1300*(c-a)
            for j in range(a+1,c):
                assert 0 < y[j]*(c-a)-y[a]*(c-j)-y[c]*(j-a) < c-a
        assert (z['design']=='main')==(len(self.edges)>1)
        assert y[self.x-1]>self.x-1+self.u and y[self.x]<=self.x+self.u
        # The last earlier free list cannot improve on even the witness
        # envelope. Any earlier paid supply is dominated for verification.
        prev = max(i for i in P if i<self.x)
        for i in range(prev,self.x):
            j = max(i,y[i]-self.u)
            if j<=self.U:
                tol = self.r if i==prev else Q(0)
                assert span(j,y[i],y,self.F|self.S,tol) is None
        intervals = {i:span(i,y[i],y,self.spot,self.r,False) for i in self.spot}
        fixed = [intervals[i] for i in self.F]
        matches = [frozenset((i,j)) for i,j in combinations(self.paid,2)
                   if complete(fixed+[intervals[i],intervals[j]])]
        assert matches == [self.S] and self.proves(self.paid)
        # The best possible later point alone cannot defend any skipped cap.
        for i in self.paid:
            assert span(i,y[i+1],y,self.F|self.S,-self.r)

    def proves(self,orders):
        """Fail if two paid intervals with free intervals beat the claim."""
        W = self.F|(self.paid&orders)
        if not self.S<=W:
            return False
        intervals = [(span(i,self.y[i],self.y,W,self.r),i in self.F) for i in self.spot]
        reach,used = 300,0
        while reach<=1300:
            options = [(f,s[1]) for s,f in intervals if s and s[0]<reach<s[1]]
            if not options:
                return True
            free,reach = max(options)
            used += int(not free)
            if used>2:
                return True
        return False

    def main_witness(self,orders):
        # On the main requests a unique additional witness is required
        # even if every other feasible budget is available for inspection.
        assert self.S<orders<=self.paid and len(orders)==3
        assert self.proves(orders)
        assert not self.proves(self.paid-(orders-self.S))
        self.forced = orders


def no_price(edge,group):
    """Enumerate subsets of undetermined pre-window positions."""
    a,c = edge
    y = group[0].y
    base,need = set(),{}
    for t in group:
        for j in range(a+1,min(c,t.U+1)):
            if j>=t.x:
                base.add(j)
            elif y[c]<=t.u+j:
                assert span(j,t.u+j,y,t.F|t.S,-t.r)
                need[j] = max(need.get(j,0),t.u+j+1)
    optional = sorted(set(need)-base)
    sizes = {}
    for r in RADII:
        d = c-a if r=='all' else r
        def accepts(query):
            return all(any(0<=i-j<=d and y[i]>=h for i in query) for j,h in need.items())
        n = next(k for k in range(len(optional)+1)
                 if any(accepts(base|set(sub)) for sub in combinations(optional,k)))
        sizes[r] = len(base)+n
    return base,need,sizes


def contract(edge,group,candidate,row=None):
    a,c = edge
    interior = frozenset(range(a+1,c))
    base,need,sizes = no_price(edge,group)
    execute = frozenset.union(*(x.S for x in group))&interior
    bought = candidate&interior
    if len(group[0].edges)>1:
        assert all(len(t.edges)>1 for t in group)
        assert bought==frozenset.union(*(x.forced for x in group))&interior
    else:
        assert all(len(t.edges)==1 for t in group)
        assert execute<=bought<=base
        assert all(t.proves(bought) for t in group)
        # Any cheaper set can be extended to one point fewer than claimed.
        k = len(bought)-len(execute)-1
        if k>=0:
            for sub in combinations(sorted(base-execute),k):
                trial = execute|frozenset(sub)
                assert any(not t.proves(trial) for t in group)
    if row is not None:
        assert len(group)==int(row['requests'])
        assert len(execute)==int(row['executing'])
        assert len(bought)==int(row['with_chord'])
        for r,n in sizes.items():
            assert int(row['points_'+str(r)])==n
        for r in ('0','all'):
            fetch = parse(row['orders_'+r])
            assert base<=fetch<=interior and len(fetch)==sizes[0 if r=='0' else 'all']
            assert all(any(i>=j and (r=='all' or i==j) and group[0].y[i]>=h
                           for i in fetch) for j,h in need.items())
    return len(execute),len(bought),sizes


def gather():
    curves = defaultdict(list)
    for z in read('Release/tables/Curves'):
        y = curves[z['key']]
        assert len(y)==int(z['j'])
        y.append(int(z['moves']))
    D = {z['key']:int(z['D']) for z in read('Release/tables/Cases')}
    support = {k:menu(y) for k,y in curves.items()}
    def label(z):
        return tuple(z[f] for f in ('design','key','x','U','b'))
    original = {label(z):z for z in read('Limits/ceilings/Plans') if Q(z['exact'])}
    tally,counts = Counter(),Counter()
    groups,shared = defaultdict(list),defaultdict(list)
    for z in read('Limits/four/Separate'):
        k = z['key']
        req = Request(original.pop(label(z)),curves[k],support[k],D[k])
        assert int(z['improved'])==req.changed and req.r==Q(z['loss_pence'])
        assert parse(z['pair'])==req.S and len(req.edges)==int(z['edges'])
        orders = parse(z['orders'])
        assert len(orders)==int(z['with_chord'])
        if z['design']=='main':
            tags = ['main']
            req.main_witness(orders)
        else:
            tags = ['inside','improved' if req.changed else 'unchanged']
        counts.update(tags)
        tally[z['design'],len(orders)]+=1
        if k=='12023' and req.x==106 and req.U==109:
            assert len(orders)==4 and req.r==95 and req.S=={106,108}
            assert [req.y[i]-req.y[110] for i in range(106,110)]==[10,7,5,3]
        values = []
        for edge in req.edges:
            val = contract(edge,[req],orders)
            values.append(val)
            for t in tags:
                shared[t,k,*edge].append(req)
                groups[t,'separate'].append(val)
        for r in RADII:
            assert sum(s[r] for _,_,s in values)==int(z['points_'+str(r)])
        assert sum(min(s['all'],4+m) for _,m,s in values)==int(z['choose4_all'])
    assert not original and tally=={('inside',3):382,('inside',4):73,('main',3):5}
    for z in read('Limits/four/Pooled'):
        tag,k,a,c = z['design'],z['key'],int(z['a']),int(z['c'])
        vals = contract((a,c),shared.pop((tag,k,a,c)),parse(z['orders']),z)
        groups[tag,'pooled'].append(vals)
    assert not shared
    print('Positive windows, certificate sizes:',dict(tally))
    return groups,counts


def check_cost(groups,counts):
    combos = {(t,s,str(r),Q(2)**p):r for t,s in groups for r in RADII for p in range(-2,5)}
    for z in read('Limits/four/Costs'):
        t,s,a = z['design'],z['scope'],Q(z['alpha'])
        r = combos.pop((t,s,z['radius'],a))
        pieces = groups[t,s]
        assert len(pieces)==int(z['purchases']) and counts[t]==int(z['windows'])
        aggregate = Counter()
        for n,m,proof in pieces:
            baseline = proof[r]
            gain = baseline-m-a
            aggregate.update(points_only=baseline,choose=baseline-max(gain,0),chord_only=m+a,
                             retained=n,with_chord=m,price_cheaper=gain>0,ties=gain==0)
        assert all(Q(z[col])==v for col,v in aggregate.items())
    assert not combos
    print('All individual and pooled evidence charges agree.')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Use Python with assertions enabled.')
    check_cost(*gather())
