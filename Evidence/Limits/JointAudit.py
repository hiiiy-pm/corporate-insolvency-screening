"""S62. Joint evidence for a positive optimum with two reserve places.

Run after Four.py. Unit point cost, no storage charge, full direct backward
reach on each edge. A global price reply is computed on a screen's whole
frontier before clipping. It provides a lower bound at every budget.
"""
from collections import Counter, defaultdict
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from math import ceil
from pathlib import Path
import csv

from Four import read, collect, purchase, serialize, prices

OUT = Path(__file__).resolve().parent/'jointaudit'
LO, HI = F(300,190), F(1300,190)
SCOPES = ('separate', 'fixed_x', 'fixed_U', 'edge')


def write(name, data):
    with (OUT/(name+'.csv')).open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)


def local(tests, cases):
    groups, screens = defaultdict(list), defaultdict(Counter)
    for k, x, u, a, c, part in tests:
        for scope in SCOPES:
            xi = x if scope in ('separate','fixed_x') else ''
            ui = u if scope in ('separate','fixed_U') else ''
            groups[scope,k,a,c,xi,ui].append(part)
    detail, summary = [], []
    for (scope,k,a,c,x,u), group in sorted(groups.items()):
        info = purchase(group)
        p, m = info['points_all'], info['with_chord']
        if scope == 'separate':
            screens[k].update(windows=1, points_only=p, choose=min(p,m+4),
                              wins=int(p>m+4))
        detail.append(dict(scope=scope,key=k,a=a,c=c,x=x,U=u,windows=len(group),
                           points_only=p,with_chord=m,executing=info['executing'],
                           chord_orders=info['orders'],point_orders=info['orders_all']))
    for scope in SCOPES:
        group = [z for z in detail if z['scope']==scope]
        for alpha in (1,2,3,4,5,6,8):
            opts = Counter()
            for z in group:
                p, m, s = z['points_only'], z['with_chord'], z['executing']
                opts.update(points_only=p, with_chord=m, choose=min(p,m+alpha),
                            wins=int(p>m+alpha), ties=int(p==m+alpha),
                            executing=s, trust=min(p,s+alpha))
            summary.append(dict(scope=scope, alpha=alpha, pools=len(group), **opts))
    drop = Counter()
    for z in screens.values():
        drop.update(z)
    screen = []
    for k,z in sorted(screens.items()):
        case = cases[k]
        screen.append(dict(key=k,pop=case['pop'],date=case['date'],**z,
                           leave_out_points=drop['points_only']-z['points_only'],
                           leave_out_choose=drop['choose']-z['choose']))
    return detail,summary,screen


def pack(intervals,cells,fee):
    """Dual lower bound. At most fee marked intervals may overlap."""
    chosen = set()
    for t in cells:
        chosen.update(j for j,(a,b) in intervals.items() if a==t)
        active = sorted((intervals[j][1],j) for j in chosen if intervals[j][1]>=t)
        chosen.difference_update(j for _,j in active[fee:])
    return chosen


def solve(spans,fee):
    """Point penalties or flat-fee prices hitting open intervals.

    Endpoints do not improve on neighbouring open cells. Select a midpoint
    between every consecutive pair of clipped boundaries. Encode each
    interval by its first and last eligible cell, both included.
    """
    bounds = sorted({LO,HI}|{v for h in spans.values() for v in h if LO<v<HI})
    cells = tuple((a+b)/2 for a,b in zip(bounds,bounds[1:]))
    intervals = {}
    for j,(lo,hi) in spans.items():
        eligible = [t for t in cells if lo<t<hi]
        assert eligible
        intervals[j] = min(eligible),max(eligible)
    order = sorted(intervals,key=lambda k:(intervals[k][1],k))

    @lru_cache(None)
    def dp(h,last):
        # Skip an interval already covered by the latest price.
        if h==len(order):
            return 0,0,(),()
        j = order[h]
        left,right = intervals[j]
        if left<=last:
            return dp(h+1,last)
        a,n,t,p = dp(h+1,last)
        by_point = a+1,n,t,(j,)+p
        a,n,t,p = dp(h+1,right)
        by_price = a+fee,n+1,(right,)+t,p
        return min(by_price,by_point)

    cost,n,prices_paid,points = dp(0,F(0))
    packed = pack(intervals,cells,fee)
    assert len(packed)==cost==fee*n+len(points)
    assert all(sum(spans[j][0]<t<spans[j][1] for j in packed)<=fee for t in cells)
    assert all(j in points or any(a<t<b for t in prices_paid) for j,(a,b) in spans.items())
    return set(points),prices_paid,packed


def bill(y,lines,p,q):
    return min(p*i+190*q*y[i] for i in lines)


def cross_edge(key,items,y,m):
    """Price unit is the cost of one move. Exact heights are optional.

    A single partially revealed height can invalidate several requests.
    Take the largest required threshold over all requests at a position.
    Test the lower guarantee against every rival at these thresholds.
    """
    mandatory, required, groups = set(), {}, defaultdict(list)
    for z,blocks in items:
        x,u = z['x'],z['U']
        rp = F(z['loss_pence'])
        free = {i for i in m if x<=i<=u}
        port = free.union(map(int,z['pair'].split()))
        turns = list(prices(port,y))
        for edge,part in blocks.items():
            groups[edge].append(part)
            sets,chosen,affected,prior = part
            mandatory.update(chosen)
            for s in sets:
                assert len(s)==1
                mandatory.update(s)
            # Each active pre-window exclusion is proved by x itself.
            assert all(v==x and x in chosen for _,v in prior)
            for j in affected:
                d = max(ceil((bill(y,port,p,q)-p*j-q*rp)/(190*q)) for p,q in turns)
                assert y[j+1]<d<=y[j]
                required[j] = max(required.get(j,0),d)

    parts = [purchase(g) for g in groups.values()]
    assert sum(p['points_all'] for p in parts)==len(required)
    assert sum(p['with_chord'] for p in parts)==len(mandatory)
    low = y.copy()
    for j in set(required)-mandatory:
        low[j] = required[j]
    for z,_ in items:
        x,u = z['x'],z['U']
        rp = F(z['loss_pence'])
        free = {i for i in m if x<=i<=u}
        paid = set(range(x,u+1))-free
        given = free|(mandatory&paid)
        assert set(map(int,z['pair'].split()))<=given
        for pair in combinations(sorted(paid),2):
            alt = free.union(pair)
            assert any(bill(low,alt,p,q)-bill(y,given,p,q)>=q*rp
                       for p,q in prices(alt,low))

    targets, bills = [], []
    for target in ('height','audit'):
        ell = y if target=='height' else low
        spans = {}
        for j in sorted(set(required)-mandatory):
            a = max(F(ell[j]-1-y[i],i-j) for i in m if i>j)
            b = min(F(y[i]-ell[j]+1,j-i) for i in m if i<j)
            assert max(a,LO)<min(b,HI)
            spans[j] = a,b
        for j in sorted(required):
            a,b = spans.get(j,('',''))
            targets.append(dict(key=key,target=target,j=j,height=y[j],
                                threshold=ell[j],mandatory=int(j in mandatory),
                                lower=str(a),upper=str(b)))
        for fee in (1,2,4,8):
            points,rates,packing = solve(spans,fee)
            orders = mandatory|points
            bills.append(dict(key=key,target=target,alpha=fee,windows=len(items),
                points_only=len(required),edges=len(groups),
                edge_bill=sum(min(p['points_all'],p['with_chord']+fee) for p in parts),
                joint_bill=len(orders)+fee*len(rates),fixed=len(mandatory),
                points=len(orders),price_count=len(rates),orders=serialize(orders),
                rates=' '.join(map(str,rates)),dual=serialize(packing)))
    return targets,bills


def construction():
    """All clips strictly inside the (12,19) edge of S62."""
    y = [31-19*j//12 for j in range(13)]
    table, blocks = [], []
    for x in range(1,12):
        b = y[x]-x
        for u in range(x,12):
            # An earlier supplement costs at least x approvals and has
            # turnover y[0]. Include it explicitly if feasible.
            first = y[0]-b
            costs = lambda j,p,q: p*j+190*q*y[j]
            domain = range(x,u+1)
            def loss(pair):
                def excess(p,q):
                    value = bill(y,pair,p,q)
                    if first<=u:
                        value = min(value, p*first+190*q*y[0])
                    return F(value-min(costs(j,p,q) for j in domain),q)
                return max(excess(p,q) for p,q in prices(pair,y))
            best,pair = min((loss(v),v) for v in combinations(domain,min(2,len(domain))))
            table.append(dict(x=x,U=u,b=b,loss=best,pair=serialize(pair)))
            if best:
                # Any pair achieving regret below one move dominates
                # the free predecessor. No earlier plan witnesses a rival
                # gap that these lists do not already witness.
                assert y[0]-y[x]>=2 or x in pair
                row = dict(key='demo',design='inside',pop='constructed',x=x,U=u,b=b,
                           exact=best,best=best,exact_lists=serialize(pair),
                           best_lists=serialize(pair))
                _,_,part = collect('demo',y,[0,12],0,row)
                blocks.append(part[0,12])
    group = purchase(blocks)
    assert len(blocks)==10 and group['points_all']==11 and group['with_chord']==5
    print('Constructed pooled witness order:',group['orders'])
    return table


def main():
    cases = {z['key']:z for z in read('../Release/tables/Cases')}
    curves, menus = defaultdict(list), defaultdict(list)
    for z in read('../Release/tables/Curves'):
        key = z['key']
        assert len(curves[key])==int(z['j'])
        curves[key].append(int(z['moves']))
        if int(z['supported']):
            menus[key].append(int(z['j']))
    tests, main_tests = [], defaultdict(list)
    for z in read('ceilings/Plans'):
        if z['exact']=='0':
            continue
        k = z['key']
        item,_,blocks = collect(k,curves[k],menus[k],int(cases[k]['D']),z)
        if z['design']=='main':
            main_tests[k].append((item,blocks))
        else:
            ((a,c),part), = blocks.items()
            tests.append((k,item['x'],item['U'],a,c,part))
    detail,summary,screen = local(tests,cases)
    targets,bills = [],[]
    for k,items in sorted(main_tests.items()):
        cells,costs = cross_edge(k,items,curves[k],menus[k])
        targets.extend(cells)
        bills.extend(costs)
    example = construction()
    assert len(tests)==455 and len(screen)==22 and len(targets)==162
    for z in summary:
        if z['alpha']==4:
            print(z)
    for z in bills:
        if z['alpha']==4:
            print(z)
    OUT.mkdir(exist_ok=True)
    for name,data in [('Pools',detail),('Sharing',summary),('Screens',screen),
                      ('Intervals',targets),('Global',bills),('Construction',example)]:
        write(name,data)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable Python assertions.')
    main()
