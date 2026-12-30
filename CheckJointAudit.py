"""Independent S62 verification. Standard library only, no solver imports.

Test existence of a rival gap via intersections of closed half intervals.
Reconstruct paid budgets, minimum witness sets and point requirements.
Check every reported global price against the entire uncut curve and
bound its optimum by a separate interval depth certificate.
"""
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from itertools import combinations
from math import ceil
from pathlib import Path

E = Path(__file__).resolve().parent/'Evidence'
LO, HI = Q(300,190), Q(1300,190)


def read(p):
    with (E/(p+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)


def table(p):
    return read('Limits/jointaudit/'+p)


def ids(t):
    return set(map(int,t.split()))


def support(y):
    s = []
    for i,h in enumerate(y):
        while len(s)>1:
            a,b = s[-2:]
            if (y[a]-y[b])*(i-b)>=(y[b]-h)*(b-a):
                break
            s.pop()
        s.append(i)
    return s


def rate_interval(i,h,lines,gap,strict=False):
    """Rates where every supplied line exceeds (i,h) by the gap."""
    a,b = 300,1300
    for j,z in lines:
        d = gap+190*(h-z)
        if j>i:
            a = max(a,Q(d,j-i))
        elif j<i:
            b = min(b,Q(d,j-i))
        elif d>0 or (strict and not d):
            return None
    if a<b or (not strict and a==b):
        return a,b
    return None


def witness_sets(y,paid,free,chosen,e,ell=None):
    if ell is None:
        ell = y
    # For each rival line, precompute feasible price intervals by witness.
    # A rival pair is excluded as soon as two intervals for one witness meet.
    offers = {}
    for i in paid-chosen:
        if rate_interval(i,y[i],free,e):
            offers[i] = {}
    for j in paid:
        rivals = free+[(j,ell[j])]
        for i in offers:
            offers[i][j] = rate_interval(i,y[i],rivals,e)
    conditions = set()
    for j,k in combinations(sorted(paid),2):
        T = free+[(j,ell[j]),(k,ell[k])]
        if any(rate_interval(i,y[i],T,e) for i in chosen):
            continue
        acceptable = set()
        for i,z in offers.items():
            a,b = z[j],z[k]
            if a and b and max(a[0],b[0])<=min(a[1],b[1]):
                acceptable.add(i)
        assert acceptable
        conditions.add(frozenset(acceptable))
    return conditions


def inspect(y,menu,D,z):
    x,u,b = (int(z[k]) for k in ('x','U','b'))
    e = Q(z['loss_pence'])
    selected = ids(z['pair'])
    paid = set(range(x,u+1))-set(menu)
    assert selected<=paid and len(selected)==2
    free = [(max(i,y[i]-b-D), y[i]) for i in menu if max(i,y[i]-b-D)<=u]
    S = free+[(i,y[i]) for i in selected]
    assert y[x-1]>x-1+b+D and y[x]<=x+b+D
    # No earlier feasible supplement can improve the witness envelope.
    for j in range(x):
        pos = max(j,y[j]-b-D)
        if pos<=u:
            assert not rate_interval(pos,y[j],S,0,True)
    # Each needed height is the least integer avoiding strict violation.
    demand = {}
    for j in paid:
        h = y[j]
        assert not rate_interval(j,h,S,e,True)
        while not rate_interval(j,h-1,S,e,True):
            h -= 1
        demand[j] = h
        assert h>y[j+1]
    # All pre-window exclusions are free or follow from a necessary query
    # at x. The implication concerns only point-only and main-screen costs.
    prev = max(i for i in menu if i<x)
    assert prev==x-1 or (x in paid and y[x]>x-1+b+D)
    if z['design']=='main':
        assert prev==x-1 or x in selected
    conditions = witness_sets(y,paid,free,selected,e)
    return paid,selected,demand,conditions,free,e


def inside(local,cases):
    groups, screens = defaultdict(list), defaultdict(Counter)
    for k,a,c,x,u,detail in local:
        for scope,h,j in [('separate',x,u),('fixed_x',x,''),('fixed_U','',u),('edge','','')]:
            groups[scope,k,a,c,str(h),str(j)].append(detail)
    prices = defaultdict(list)
    for z in table('Pools'):
        k = z['key']
        group = groups.pop((z['scope'],k,int(z['a']),int(z['c']),z['x'],z['U']))
        assert len(group)==int(z['windows'])
        eligible = set.union(*(t[0] for t in group))
        must = set.union(*(t[1] for t in group))
        needs = set.union(*(t[3] for t in group))
        W = ids(z['chord_orders'])
        assert must<=W<=eligible==ids(z['point_orders'])
        assert all(s&W for s in needs)
        if W!=must:
            for fewer in combinations(sorted(eligible-must),len(W)-len(must)-1):
                assert any(s.isdisjoint(must.union(fewer)) for s in needs)
        p,m,s = len(eligible),len(W),len(must)
        assert (p,m,s)==tuple(int(z[col]) for col in ('points_only','with_chord','executing'))
        prices[z['scope']].append((p,m,s))
        if z['scope']=='separate':
            screens[k].update(points_only=p,choose=min(p,4+m),windows=1,wins=int(p>4+m))
    assert not groups and len(screens)==22
    totals = sum(screens.values(),Counter())
    for z in table('Screens'):
        k = z['key']
        v = screens.pop(k)
        assert all(int(z[col])==q for col,q in v.items())
        assert all(z[col]==cases[k][col] for col in ('pop','date'))
        for col in ('points_only','choose'):
            assert int(z['leave_out_'+col.split('_')[0]])==totals[col]-v[col]
    assert not screens
    combos = {(s,a) for s in prices for a in [1,2,3,4,5,6,8]}
    for z in table('Sharing'):
        t,a = z['scope'],int(z['alpha'])
        combos.remove((t,a))
        r = Counter()
        for p,m,s in prices[t]:
            r.update(pools=1,points_only=p,with_chord=m,choose=min(p,a+m),
                     wins=int(p>a+m),ties=int(p==a+m),executing=s,trust=min(p,a+s))
        assert all(int(z[col])==v for col,v in r.items())
    assert not combos


def main_tests(tests,curves):
    targets = defaultdict(dict)
    for z in table('Intervals'):
        targets[z['key'],z['target']][int(z['j'])] = z
    assert len(targets)==6
    spans = {}
    for (k,tag),rows in targets.items():
        y = curves[k]
        paid = set.union(*(t[0] for t in tests[k]))
        assert paid==rows.keys()
        fixed = set.union(*(t[1] for t in tests[k]))
        for _,_,_,conditions,_,_ in tests[k]:
            fixed.update(next(iter(s)) for s in conditions if len(s)==1)
        assert fixed=={j for j,z in rows.items() if int(z['mandatory'])}
        lower = list(y)
        spans[k,tag] = {}
        for j,z in rows.items():
            assert int(z['height'])==y[j]
            if j not in fixed:
                if tag=='audit':
                    lower[j] = max(t[2][j] for t in tests[k] if j in t[2])
                # Use every original budget, including unsupported ones.
                a = max(Q(lower[j]-1-y[i],i-j) for i in range(j+1,len(y)))
                b = min(Q(y[i]-lower[j]+1,j-i) for i in range(j))
                assert (a,b)==(Q(z['lower']),Q(z['upper']))
                spans[k,tag][j] = a,b
            assert lower[j]==int(z['threshold'])
        # No reliance on exact heights in any unbought rival.
        for domain,executing,_,_,free,gap in tests[k]:
            need = witness_sets(y,domain,free,executing,gap,lower)
            assert all(s&fixed for s in need)
    combos = {(k,tag,fee) for k,tag in targets for fee in [1,2,4,8]}
    for z in table('Global'):
        k,tag,fee = z['key'],z['target'],int(z['alpha'])
        combos.remove((k,tag,fee))
        y = curves[k]
        rows = targets[k,tag]
        fixed = set(rows)-set(spans[k,tag])
        bought = ids(z['orders'])
        prices = list(map(Q,z['rates'].split()))
        assert fixed<=bought<=set(rows) and all(LO<=t<=HI for t in prices)
        replies = {t:min(h+t*i for i,h in enumerate(y)) for t in prices}
        for j in set(rows)-bought:
            assert max(ceil(v-t*j) for t,v in replies.items())>=int(rows[j]['threshold'])
        dual = ids(z['dual'])
        assert dual<=spans[k,tag].keys()
        # No clique of fee+1 open intervals may meet. Process closing
        # events before opening events at a shared threshold.
        events = []
        for j in dual:
            lo,hi = spans[k,tag][j]
            events.extend([(max(lo,LO),1),(min(hi,HI),-1)])
        level = 0
        for price,delta in sorted(events):
            level += delta
            assert 0<=level<=fee
        assert len(dual)+len(fixed)==len(bought)+fee*len(prices)==int(z['joint_bill'])
        assert len(prices)==int(z['price_count']) and len(bought)==int(z['points'])
        menu = support(y)
        pieces = [set(range(a+1,b))&rows.keys() for a,b in zip(menu,menu[1:])]
        assert len([s for s in pieces if s])==int(z['edges'])
        assert sum(min(len(s),fee+len(s&fixed)) for s in pieces)==int(z['edge_bill'])
        assert int(z['windows'])==len(tests[k])
        assert len(rows)==int(z['points_only']) and len(fixed)==int(z['fixed'])
    assert not combos


def sensitivity(curves, local):
    """Compare the scope of a reply and the evidentiary status of a price tie."""
    def interval(y,j,h):
        left=max(Q(h-1-y[i],i-j) for i in range(j+1,len(y)))
        right=min(Q(y[i]-h+1,j-i) for i in range(j))
        return left,right

    def best(spans,strict):
        # Exact set cover by branching on an uncovered position. For small
        # instances this gives a separate check on the interval recursion.
        from functools import lru_cache
        bounds=sorted({LO,HI}|{v for I in spans.values() for v in I if LO<v<HI})
        grid=bounds+[(a+b)/2 for a,b in zip(bounds,bounds[1:])]
        choices={frozenset(j for j,(a,b) in spans.items()
                           if (a<t<b if strict else a<=t<=b)) for t in grid}
        peak=max(map(len,choices),default=0)
        choices=[s for s in choices if len(s)>4 and not any(s<q for q in choices)]
        @lru_cache(None)
        def cost(todo):
            if not todo:return 0
            j=min(todo)
            return min([1+cost(todo-{j})]+[4+cost(todo-s) for s in choices if j in s])
        return peak,cost(frozenset(spans))

    group=defaultdict(list)
    for k,a,c,x,u,t in local:group[k].append(t)
    points=compulsory=peak=0
    for k,g in group.items():
        y=curves[k]
        paid=set.union(*(r[0] for r in g))
        fixed=set.union(*(r[1] for r in g))
        fixed.update(next(iter(s)) for r in g for s in r[3] if len(s)==1)
        assert all(s&fixed for r in g for s in r[3])
        assert all(y[j]==max(r[2][j] for r in g if j in r[2]) for j in paid-fixed)
        h,amt=best({j:interval(y,j,y[j]) for j in paid-fixed},True)
        assert amt==len(paid-fixed)
        points+=len(paid)
        compulsory+=len(fixed)
        peak=max(peak,h)
    assert (points,compulsory,peak)==(299,269,4)
    totals=Counter()
    for z in table('Global'):
        if int(z['alpha'])!=4:continue
        key,mode=z['key'],z['target']
        y=curves[key]
        req={int(r['j']):int(r['threshold']) for r in table('Intervals')
             if r['key']==key and r['target']==mode and int(r['mandatory'])==0}
        fixed=int(z['fixed'])
        spans={j:interval(y,j,h) for j,h in req.items()}
        assert fixed+best(spans,True)[1]==int(z['joint_bill'])
        totals[mode]+=fixed+best(spans,False)[1]
        if key=='A2019' and mode=='audit':
            assert {j for j in req if req[j]<y[j]}=={26,29,41}
            for c in range(4):
                for relaxed in combinations((26,29,41),c):
                    alt={j:interval(y,j,req[j] if j in relaxed else y[j]) for j in req}
                    assert fixed+best(alt,True)[1]==21-int(29 in relaxed)
            paid=next(r for r in table('Global') if r['key']==key and
                      r['target']=='height' and int(r['alpha'])==4)
            order=ids(paid['orders'])-{29}
            prices=list(map(Q,paid['rates'].split()))
            assert len(order)+4*len(prices)==20
            assert all(j in order or any(a<t<b for t in prices) for j,(a,b) in spans.items())
            assert y[29]==2083 and req[29]==2082
    assert totals['height']==totals['audit']==52
    print('S62. Full-frontier positive-window pool 299. Budget 29 is decisive. With paid exclusion of ties, both main bills are 52.')


def construction():
    y = [31-19*i//12 for i in range(13)]
    domain = {(x,u) for x in range(1,12) for u in range(x,12)}
    need,execute,required = set(),set(),set()
    positive = 0
    for z in table('Construction'):
        x,u,b = (int(z[i]) for i in ('x','U','b'))
        domain.remove((x,u))
        assert b==y[x]-x
        e = Q(z['loss'])
        sel = ids(z['pair'])
        free = [(31-b,31)] if 31-b<=u else []
        available = list(range(x,u+1))
        assert sel<=set(available) and len(sel)==min(2,len(available))
        S = free+[(j,y[j]) for j in sel]
        assert all(not rate_interval(i,y[i],S,e,True) for i in available)
        if not e:
            continue
        positive += 1
        t = inspect(y,[0,12],0,dict(z,design='inside',loss_pence=e))
        required.update(t[0])
        execute.update(t[1])
        need.update(t[3])
    assert not domain and positive==10 and len(required)==11
    assert execute=={1,2,3,7} and any(not s&execute for s in need)
    assert all(s&(execute|{4}) for s in need)


def paired_and_operating_band(cases):
    # Same geometry under both regimes. No causal interpretation of the spread.
    miss=defaultdict(set)
    for row in read('Limits/anchor/Transfer'):
        if Q(row['two'])>Q(row['exact']):
            miss[row['design']].add(tuple(row[h] for h in ['w','m','x','U']))
    assert len(miss['transfer'])==31 and len(miss['threshold'])==70
    assert miss['transfer']<miss['threshold']
    def ident(z):return z['key'],z['x'],z['U']
    band={ident(z) for z in read('Limits/ceilings/Plans')
          if z['design']=='inside' and int(z['band'])}
    assert len(band)==343
    sample=[z for z in read('Limits/four/Separate') if z['design']=='inside']
    main=[z for z in sample if ident(z) in band]
    assert len(main)==7 and all(int(z['with_chord'])==3 for z in main)
    assert sum(int(z['points_all']) for z in main)==sum(int(z['choose4_all']) for z in main)==29
    hard=[z for z in sample if int(z['with_chord'])==4]
    assert len(hard)==73 and len({z['key'] for z in hard})==4
    assert all(100*int(z['b'])<85*(int(cases[z['key']]['H'])-int(cases[z['key']]['D'])) for z in hard)
    print('S60–S62 paired changes and the 85–95% capacity band verified.')


def main():
    y = defaultdict(list)
    for z in read('Release/tables/Curves'):
        y[z['key']].append(int(z['moves']))
    cases = {z['key']:z for z in read('Release/tables/Cases')}
    menus = {k:support(v) for k,v in y.items()}
    local,main_group = [],defaultdict(list)
    for z in read('Limits/four/Separate'):
        k = z['key']
        info = inspect(y[k],menus[k],int(cases[k]['D']),z)
        if z['design']=='main':
            main_group[k].append(info)
        else:
            x,u = int(z['x']),int(z['U'])
            a = max(i for i in menus[k] if i<x)
            c = min(i for i in menus[k] if i>x)
            assert c>u
            local.append((k,a,c,x,u,info))
    assert len(local)==455 and sum(map(len,main_group.values()))==5
    inside(local,cases)
    main_tests(main_group,y)
    construction()
    sensitivity(y,local)
    paired_and_operating_band(cases)
    print('S62 partial pools, cost concentration, global price proofs, packing bounds and construction passed.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable Python assertions.')
    main()
