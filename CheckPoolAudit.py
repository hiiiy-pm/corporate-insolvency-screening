"""Independent certificate replay for the full-screen orders in PoolAudit.

No imports of production solvers. Recover thresholds and paid witnesses
from screening records. Test all price bounds against the original curves,
including unsupported budgets, and all possible point and price purchases
against the saved packing. The five positive cases use CheckJointAudit's
independent half-interval test of the two-sided protocol.
"""
import csv
from collections import defaultdict
from fractions import Fraction as F
from itertools import product
from math import ceil
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parent
JOINT = run_path(str(ROOT/'CheckJointAudit.py'))
LO, HI = F(300,190), F(1300,190)
FEES = (1,2,4,8)


def read(prefix):
    with (ROOT/'Evidence'/(prefix+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)


def table(name):
    return read('Limits/poolaudit/'+name)


def fields(row):
    return row['key'],row['scope'],row['evidence'],int(row['alpha'])


def as_set(s):
    parsed = list(map(int,s.split()))
    assert len(set(parsed))==len(parsed)
    return set(parsed)


def prepare(y,S,par,P):
    D,b,x = (int(par[h]) for h in ('D','b','exact'))
    assert x == min(j for j,v in enumerate(y) if v<=D+b+j)
    assert set(P)==set(range(x,len(y)))
    positive,zero = {},{}
    selected,necessary,demands = set(),set(),{}
    for j,(regret,budgets) in P.items():
        assert budgets.isdisjoint(S) and all(x<=i<=j for i in budgets)
        if not regret:
            zero[j] = budgets
            continue
        positive[j] = budgets
        info = JOINT['inspect'](y,S,D,dict(x=x,U=j,b=b,design='main',
                                           pair=' '.join(map(str,budgets)),
                                           loss_pence=regret))
        paid,chosen,demand,conditions,free,e = info
        selected.update(chosen)
        for s in conditions:
            if len(s)==1:
                necessary.update(s)
        for i,h in demand.items():
            demands[i] = max(demands.get(i,0),h)
        assert j in budgets and P[j+1][0]==0
        assert j not in P[j+1][1]
    full = set.union(*zero.values()) | selected
    assert demands.keys() <= full
    compulsory = {'zero':set.union(*zero.values()), 'all':full}
    if positive:
        compulsory['positive'] = necessary | selected
    sizes = dict(all=len(P),zero=len(zero),positive=len(positive))
    # Compute the lower bound for every successive zero-loss prefix at
    # price 300 from the actual executed lines, including free plans.
    lo = {}
    f = 10**30
    best_free = f
    for j in range(x,len(y)):
        f = min(f,300*j+190*y[j])
        if j in S:
            best_free = min(best_free,300*j+190*y[j])
        if j in zero:
            found = min([best_free]+[300*i+190*y[i] for i in zero[j]])
            assert found==f
            lo[j] = ceil(F(found-300*j,190))
        else:
            # At the chord of this budget, even the first surviving
            # larger ceiling needs its full integer lower bound.
            a,c = max(i for i in S if i<j), min(i for i in S if i>j)
            t = F(y[a]-y[c],c-a)
            assert LO<=t<=HI
            charge = min(t*i+y[i] for i in set(S).union(P[j+1][1]) if x<=i<=j+1)
            assert ceil(charge-t*j)==y[j]
            lo[j] = y[j]
    prior = {j:D+b+j+1 for j in range(x)}
    for scope,fixed in compulsory.items():
        floor = dict(prior)
        floor.update(demands if scope=='positive' else lo)
        assert all(y[j]>=level for j,level in floor.items())
        if scope!='zero':
            # Use the weakest allowed bounds to test all rival pairs.
            ell = [v if i in fixed or i in S else floor.get(i,v) for i,v in enumerate(y)]
            for j,budgets in positive.items():
                free = [(max(i,y[i]-b-D),y[i]) for i in S if max(i,y[i]-b-D)<=j]
                paid = set(range(x,j+1))-set(S)
                needs = JOINT['witness_sets'](y,paid,free,budgets,P[j][0],ell)
                assert all(s&fixed for s in needs)
        for evidence in ('point','support'):
            Q = {}
            for k,(a,c) in enumerate(zip(S,S[1:])):
                known = y[c]
                for j in reversed(range(a+1,c)):
                    if j in fixed:
                        known = y[j]
                    if floor.get(j,0)<=known:
                        continue
                    h = floor[j]
                    if evidence=='support':
                        # Check whether h-1 would contradict a certified
                        # slope of a preceding or subsequent support pair.
                        if k and (h-1-y[a])*(a-S[k-1]) < (y[a]-y[S[k-1]])*(j-a):
                            continue
                        if k+2<len(S) and (y[c]-h+1)*(S[k+2]-c) > (y[S[k+2]]-y[c])*(c-j):
                            continue
                    last = j
                    while last+1<c and y[last+1]>=h:
                        last += 1
                    left = max([LO]+[F(h-1-v,i-j) for i,v in enumerate(y) if i>j])
                    right = min([HI]+[F(v-h+1,j-i) for i,v in enumerate(y) if i<j])
                    Q[j] = h,(a,c),last,left,right
            yield scope,evidence,sizes[scope],fixed,Q


def verify(y,Q,fixed,row,order):
    fee = int(row['alpha'])
    assert as_set(order['mandatory'])==fixed
    marks = as_set(order['marks'])
    paid = as_set(order['extra'])
    prices = list(map(F,order['prices'].split()))
    assert marks<=Q.keys() and not paid&fixed
    assert all(LO<=t<=HI for t in prices)
    lower = {t:min(t*i+v for i,v in enumerate(y)) for t in prices}
    assert all(any(i>=j and i<c and y[i]>=h for i in paid)
               or any(ceil(val-t*j)>=h for t,val in lower.items())
               for j,(h,(_,c),last,l,r) in Q.items())
    # One point hits at most one marked interval. A global query
    # hits at most fee marks, including rates near a cell boundary.
    previous = -1
    events = []
    for j in sorted(marks):
        h,block,last,l,r = Q[j]
        assert previous<j
        previous = last
        if l<r:
            events += [(l,1),(r,-1)]
    active = 0
    for t,v in sorted(events):
        active += v
        assert 0<=active<=fee
    assert len(marks)==len(paid)+fee*len(prices)
    assert len(marks)+len(fixed)==int(row['global'])

    def count(todo):
        # Greedy in the reverse direction, picking left endpoints.
        chosen = []
        for j in sorted(todo,reverse=True):
            if not chosen or chosen[-1]>Q[j][2]:
                chosen.append(j)
        return len(chosen)

    pts = count(Q)
    local = 0
    for a,c in {(v[1]) for v in Q.values()}:
        group = [j for j in Q if a<j<c]
        n = count(group)
        if n>fee:
            tau = min(HI,max(LO,F(y[a]-y[c],c-a)))
            val = min(v+tau*i for i,v in enumerate(y))
            assert all(ceil(val-tau*j)>=Q[j][0] for j in group)
        local += min(n,fee)
    # Test the lower endpoint directly. For an arbitrary single rate,
    # sweep elementary cells defined using every integer budget.
    val = min(v+i*LO for i,v in enumerate(y))
    low = min(pts,fee+count(j for j in Q if ceil(val-j*LO)<Q[j][0]))
    cuts = sorted({LO,HI}|{t for h,g,d,l,r in Q.values() for t in (l,r) if LO<t<HI})
    one = min([pts]+[fee+count(j for j,(h,g,d,l,r) in Q.items() if l>=b or r<=a)
                     for a,b in zip(cuts,cuts[1:])])
    for col,val in [('points',pts),('edge',local),('low',low),('one',one)]:
        assert len(fixed)+val == int(row[col])
        if col!='points':
            assert int(row['vs_'+col])==int(val>len(marks))


def main():
    cases = {z['key']:z for z in read('Release/tables/Cases')}
    curves,plans = defaultdict(list),defaultdict(dict)
    for z in read('Release/tables/Curves'):
        curves[z['key']].append(int(z['moves']))
    for z in read('Limits/ceilings/Plans'):
        if z['design']=='main':
            assert int(z['U']) not in plans[z['key']]
            plans[z['key']][int(z['U'])] = F(z['exact']),as_set(z['exact_lists'])
    orders = {fields(row):row for row in table('Orders')}
    screens = {fields(row):row for row in table('Screens')}
    assert len(orders)==len(screens)==3192
    by = defaultdict(list)
    for key,y in curves.items():
        S = JOINT['support'](y)
        for scope,policy,size,fixed,Q in prepare(y,S,cases[key],plans[key]):
            for fee in FEES:
                idx = key,scope,policy,fee
                row = screens.pop(idx)
                assert row['pop']==cases[key]['pop']
                assert [int(row[j]) for j in ('windows','fixed','requirements')]==[size,len(fixed),len(Q)]
                verify(y,Q,fixed,row,orders.pop(idx))
                by[idx[1:]].append(row)
    assert not orders and not screens
    assert set(by)==set(product(('all','zero','positive'),('point','support'),FEES))
    for row in table('Summary'):
        scope,policy,fee = row['scope'],row['evidence'],int(row['alpha'])
        group = by.pop((scope,policy,fee))
        assert len(group)==int(row['screens'])
        for name in set(row)-{'scope','evidence','alpha','screens'}:
            assert sum(int(z[name]) for z in group)==int(row[name])
        if fee==4:
            print(scope,policy,*[int(row[col]) for col in ('windows','points','edge','low','one','global')])
            if scope=='all':
                assert sum(int(z['global']) for z in group if z['pop']!='history')==(163 if policy=='point' else 154)
    assert not by
    print('All pooled orders, dual certificates, baselines and disclosure treatments verified.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable Python assertions.')
    main()

