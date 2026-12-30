"""Independent replay of shortest paths, greedy restarts and arc certificates.

No production imports. Rebuild interval data from grouped curves, verify
every label inequality by a disjoint packing in decreasing left-end order,
then verify attainment by the recorded prices and points. Compare with
enumeration only after certification.
"""
from collections import defaultdict
from fractions import Fraction as F
from itertools import combinations
from math import ceil
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parent
early = run_path(str(ROOT/'CheckEarly.py'))
audit, read = early['audit'], early['read']
LO, HI = early['lo'], early['hi']


def table(name):
    return read('Limits/pathaudit/'+name)


def vals(row,col,kind=int):
    return list(map(kind,row[col].split()))


def eligible(y,S,Q):
    # Empty price intervals can have different signed widths if all
    # points are used. Compute the S67 order on menu representatives,
    # test the actual purchases against every integer height.
    signed = {}
    for j,(d,edge,end,l,r) in Q.items():
        u = max([LO]+[F(d-1-y[i],i-j) for i in S if i>j])
        v = min([HI]+[F(y[i]-d+1,j-i) for i in S if i<j])
        assert (l,r)==(u,v) or (l>=r and u>=v)
        signed[j] = d,edge,end,u,v
    menu = early['cells'](signed)
    assert set(menu.values())==set(early['cells'](Q).values())
    return signed,menu


def path(row,Q,menu,y,fee,fixed,trace):
    prices = sorted(menu)
    h = len(prices)
    assert int(row['h'])==h and vals(row,'rates',F)==prices
    assert int(row['active'])==sum(len(C)>fee for C in menu.values())
    assert int(row['arcs'])==(h+1)*(h+2)//2
    nodes = [LO-1]+prices+[HI+1]
    labels,prev = vals(row,'labels'),vals(row,'predecessors')
    assert len(labels)==len(prev)==len(nodes) and labels[0]==0 and prev[0]==-1
    assert all(0<=prev[k]<k for k in range(1,h+2))
    assert int(row['optimum'])==len(fixed)+labels[-1]
    centers = {}
    for j,(_, (a,c), _,l,r) in Q.items():
        centers[j] = min(HI,max(LO,F(y[a]-y[c],c-a)))
        assert l>=r or l<=centers[j]<=r
    route = vals(row,'path')
    assert route[0]==0 and route[-1]==h+1
    assert all(0<=i<k<=h+1 and prev[k]==i for i,k in zip(route,route[1:]))
    assert vals(row,'prices',F)==[nodes[k] for k in route[1:-1]]
    if trace is not None:
        assert [(int(t['i']),int(t['k'])) for t in trace]==list(zip(route,route[1:]))
        records = {(int(t['i']),int(t['k'])):t for t in trace}
    paid = set()
    ordered = sorted(Q,reverse=True)
    for i,k in combinations(range(h+2),2):
        jobs = [j for j in ordered if nodes[i]<=centers[j]<nodes[k]]
        remaining = [j for j in jobs if j not in menu.get(nodes[i],())
                     and j not in menu.get(nodes[k],())]
        # Repeatedly take the largest left endpoint still unhit.
        witnesses = []
        for j in remaining:
            if not witnesses or Q[j][2]<witnesses[-1]:
                witnesses.append(j)
        weight = len(witnesses)+(fee if k<=h else 0)
        assert labels[k]-labels[i]<=weight
        if prev[k]==i:
            assert labels[k]-labels[i]==weight
        if trace is not None and (i,k) in records:
            arc = records[i,k]
            assert vals(arc,'jobs')==jobs[::-1] and vals(arc,'remaining')==remaining[::-1]
            assert int(arc['weight'])==weight
            points = audit['as_set'](arc['extra'])
            assert len(points)==len(witnesses)
            assert all(any(j<=p<=Q[j][2] for p in points) for j in remaining)
            assert paid.isdisjoint(points)
            paid.update(points)
    if trace is not None:
        assert paid==audit['as_set'](row['extra'])


def verify(row,y,Q,signed,menu,fixed,trace):
    alpha = int(row['alpha'])
    assert int(row['fixed'])==len(fixed) and int(row['requirements'])==len(Q)
    assert audit['as_set'](row['mandatory'])==fixed
    path(row,Q,menu,y,alpha,fixed,trace)
    # Price subsets give an independent reference with one point per miss.
    if all(end==j for j,(_,_,end,_,_) in Q.items()):
        assert row['separate_point']==row['optimum']
    else:
        costs = [len(Q)]
        for k in range(1,len(menu)+1):
            if alpha*k>=min(costs):
                break
            costs.extend(alpha*k+len(set(Q)-set().union(*rs)) for rs in combinations(menu.values(),k))
        assert len(fixed)+min(costs)==int(row['separate_point'])
    early['check_marks'](signed,row,alpha,fixed)
    final = dict(row,chosen_prices=row['prices'],chosen_extra=row['extra'])
    early['check_order'](Q,y,final,alpha,'chosen','optimum',fixed)
    early['check_order'](Q,y,row,alpha,'greedy','greedy',fixed)
    early['check_greedy'](Q,menu,row,alpha,'greedy')
    early['check_order'](Q,y,row,alpha,'reverse','reverse',fixed)
    early['check_greedy'](Q,menu,row,alpha,'reverse')
    lb,cost,opt = (int(row[c]) for c in ('lower','greedy','optimum'))
    ordered = vals(row,'greedy_prices',F)
    retry = cost>lb and bool(ordered)
    assert int(row['retry'])==int(retry)
    if retry:
        ban = F(row['ban'])
        assert ordered[-1]==ban
        allowed = {t:C for t,C in menu.items() if t!=ban}
        restart = dict(row,greedy_prices=row['retry_prices'],greedy_extra=row['retry_extra'])
        early['check_greedy'](Q,allowed,restart,alpha,'greedy')
        early['check_order'](Q,y,row,alpha,'retry','retry_bill',fixed)
        cost = min(cost,int(row['retry_bill']))
    else:
        assert all(not row[c] for c in ('ban','retry_bill','retry_prices','retry_extra'))
    assert lb<=opt<=cost==int(row['repaired'])


def examples(traces):
    cases = {r['key']:r for r in table('Examples')}
    assert len(cases)==6
    for k in range(1,7):
        if k<=5:
            key = 'blocks'+str(k)
            vertices = {24*k:0}
            for s in range(k):
                a = 24*(k-1-s)
                for j,h in [(0,58),(11,31),(16,19)]:
                    vertices[a+j] = vertices[a+24]+h+s*(24-j)
        else:
            key,vertices = 'loose',{0:20,19:0}
        y,S = [],sorted(vertices)
        for a,c in zip(S,S[1:]):
            y.extend(ceil(F((c-j)*vertices[a]+(j-a)*vertices[c],c-a)) for j in range(a,c))
        y.append(0)
        assert list(audit['JOINT']['support'](y))==S
        targets = ({j:v for j,v in enumerate(y) if j not in S}
                   if k<=5 else {2:16,4:15,5:13})
        Q = {}
        for j,d in targets.items():
            a,c = max(i for i in S if i<j), min(i for i in S if i>j)
            end = max(i for i in range(j,c) if y[i]>=d)
            left = max([LO]+[F(d-1-v,i-j) for i,v in enumerate(y) if i>j])
            right = min([HI]+[F(v-d+1,j-i) for i,v in enumerate(y) if i<j])
            Q[j] = d,(a,c),end,left,right
        signed,menu = eligible(y,S,Q)
        row = cases.pop(key)
        tag = key,'constructed','point',1
        assert audit['fields'](row)==tag
        verify(row,y,Q,signed,menu,set(),traces.pop(tag))
        if k==1:
            data = list(table('Counterexample'))
            assert len(data)==len(menu)==4
            for index,r in enumerate(data,1):
                t = F(r['rate'])
                assert t==sorted(menu)[index-1] and int(r['index'])==index
                assert audit['as_set'](r['covered'])==menu[t]
                assert audit['as_set'](r['missing'])==Q.keys()-menu[t]
                for col,seq in [('path','prices'),('greedy','greedy_prices'),('retry','retry_prices')]:
                    order = vals(row,seq,F)
                    assert int(r[col+'_step'])==(order.index(t)+1 if t in order else 0)
        if k<=5:
            assert int(row['optimum'])==2*k and int(row['repaired'])==3*k
            assert int(row['retry_bill'])==3*k+1
        else:
            buys = list(menu.values())+[{j for j in Q if j<=i<=Q[j][2]} for i in range(len(y))]
            assert max(map(len,buys))==2
            assert all(any({a,b}<=C for C in buys) for a,b in combinations(Q,2))
            assert int(row['optimum'])==2 and int(row['lower'])==1
    assert not cases


def scale():
    rows = list(table('Scale'))
    assert [int(r['h']) for r in rows]==[2,4,8,16,32,64,128]
    for row in rows:
        h,w = int(row['h']),int(row['width'])
        assert w==4*h and int(row['subsets'])==2**h and int(row['alpha'])==1
        # Reconstruct only the vertices and requested points. Slopes
        # exceed two, so the point intervals here must be singletons.
        y,Q = {h*w:0},{}
        for s in range(h):
            a,c = w*(h-1-s),w*(h-s)
            y[a] = y[c]+2*w+8*s+1
            for j in (a+w//2,a+w//2+1):
                v = ceil(F(y[a]*(c-j)+y[c]*(j-a),w))
                Q[j] = v,(a,c),j,HI,LO
        signed,menu = eligible_sparse(y,Q)
        assert len(menu)==h and len(Q)==int(row['requirements'])==2*h
        # A single purchase covers at most two requests and the path
        # attains this lower bound. Check all distance inequalities.
        assert all(len(C)==2 for C in menu.values())
        assert set.union(set(),*menu.values())==set(Q)
        assert int(row['optimum'])==h and not row['extra']
        path(row,signed,menu,y,1,set(),None)


def eligible_sparse(vertices,Q):
    signed = {}
    for j,(d,edge,end,l,r) in Q.items():
        u = max([LO]+[F(d-1-v,i-j) for i,v in vertices.items() if i>j])
        v = min([HI]+[F(z-d+1,j-i) for i,z in vertices.items() if i<j])
        signed[j] = d,edge,end,u,v
    return signed,early['cells'](signed)


def summary(orders):
    by = defaultdict(list)
    for z in orders:
        by[audit['fields'](z)[1:]].append(z)
    for row in table('Summary'):
        group = by.pop((row['scope'],row['evidence'],int(row['alpha'])))
        relevant = [z for z in group if int(z['requirements'])>0]
        assert int(row['screens'])==len(group) and int(row['nonempty'])==len(relevant)
        for col in ('h','active'):
            assert int(row['max_'+col])==max(int(z[col]) for z in group)
        for col,rule in [('direct','greedy'),('certified','repaired')]:
            assert int(row[col])==sum(z[rule]==z['lower'] for z in relevant)
        for col in ('fixed','requirements','lower','greedy','retry','repaired','reverse','separate_point','optimum','arcs'):
            assert int(row[col])==sum(int(z[col]) for z in group)
    assert not by


def main():
    traces = defaultdict(list)
    for z in table('Arcs'):
        traces[audit['fields'](z)].append(z)
    examples(traces)
    scale()
    cases = {z['key']:z for z in read('Release/tables/Cases')}
    curves,plans = defaultdict(list),defaultdict(dict)
    for z in read('Release/tables/Curves'):
        assert int(z['j'])==len(curves[z['key']])
        curves[z['key']].append(int(z['moves']))
    for z in read('Limits/ceilings/Plans'):
        if z['design']=='main':
            plans[z['key']][int(z['U'])] = F(z['exact']),audit['as_set'](z['exact_lists'])
    rows = list(table('Orders'))
    indexed = {audit['fields'](r):r for r in rows}
    assert len(indexed)==len(rows)==3192
    transferrable_count = 0
    for key,y in curves.items():
        S = audit['JOINT']['support'](y)
        for scope,policy,n,fixed,Q in audit['prepare'](y,S,cases[key],plans[key]):
            signed,menu = eligible(y,S,Q)
            for fee in audit['FEES']:
                transferrable_count += int(any(end!=j for j,(_,_,end,_,_) in Q.items()))
                idx = key,scope,policy,fee
                verify(indexed.pop(idx),y,Q,signed,menu,fixed,traces.pop(idx))
    assert not indexed and not traces
    assert transferrable_count == 584
    assert sum(int(z['retry']) for z in rows) == 6
    assert sum(int(z['arcs']) for z in rows) == 12408
    for z in rows:
        assert int(z['optimum']) == int(z['lower']) == min(int(z['repaired']), int(z['reverse']))
    summary(rows)
    enum = {audit['fields'](z):z['global'] for z in read('Limits/poolaudit/Screens')}
    for z in rows:
        assert z['optimum']==enum.pop(audit['fields'](z))
    assert not enum
    main_rows = [z for z in rows if z['scope']=='all']
    assert len(main_rows)==1584 and sum(int(r['retry']) for r in main_rows)==2
    assert all(z['lower']==z['repaired']==z['optimum'] for z in main_rows)
    print('Verified',len(rows),'pooled paths,',sum(int(z['arcs']) for z in rows),
          'arc inequalities, all restarts, six stress tests and seven scale checks.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()
