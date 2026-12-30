"""Proposal deletions and supported menus under a common cost (S37).

Run python -B Limits/Choices.py from Evidence. Uses only the standard library.
All prices and costs are in pence. No warnings are imputed to new proposals.
"""
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from pathlib import Path

root = Path(__file__).resolve().parent
out = root / 'choices'
src = root.parent / 'Release/tables'
data = root.parent / 'Comparisons/Data'
POPS = ('history', 'vintage')
ALLOW = (0, 1000)


def read(folder, name):
    with (folder / (name+'.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with (out / (name+'.csv')).open('w', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def bill(i, y):
    return 300*i + 190*y


def deletions():
    # Keep the relative tie priorities of the original six candidates.
    rules = ('Exact','Amended','Supported','Cost','Keep','Matched')
    sets = [rules, rules[1:], rules[1:-1], ('Amended','Supported','Keep')]
    offers = defaultdict(dict)
    for z in read(data, 'Policies'):
        offers[z['pop'],z['key']][z['rule']] = int(z['extra']),int(z['moves'])
    assert len(offers)==198 and all(set(v)==set(rules) for v in offers.values())
    chosen = []
    for (pop,key),v in sorted(offers.items()):
        def order(rule):
            i,y = v[rule]
            return bill(i,y)+1000*i, i
        for pool in sets:
            r = min(pool,key=order)
            i,y = v[r]
            chosen.append(dict(pop=pop,key=key,nplans=len(pool),rule=r,extra=i,moves=y,
                               bill_pence=bill(i,y),objective_pence=order(r)[0]))
    observed = {(z['pop'],z['key'],z['rule'],z['ordering']):int(z['warnings'])
                for z in read(data, 'Outcomes')}
    for row in chosen:
        pop = row['pop']
        for o in ('input','tie','fine'):
            row[o] = observed[pop,row['key'],row['rule'],o] if pop=='history' or o=='input' else ''
    write('Selected',chosen)
    result = []
    for pop in POPS:
        for pool in sets:
            sub = [z for z in chosen if z['pop']==pop and z['nplans']==len(pool)]
            r = dict(pop=pop,nplans=len(pool))
            for k in ('extra','moves','bill_pence','objective_pence','input','tie','fine'):
                r[k] = sum(z[k] for z in sub) if sub[0][k]!='' else ''
            print('selection',r)
            result.append(r)
    assert [z['bill_pence'] for z in result]==[21698450,21698450,21697320,21707630]+4*[644950]
    assert [z['extra'] for z in result]==[467,467,474,471]+4*[25]
    assert [z['input'] for z in result]==[3960,3960,3959,3959]+4*[19]
    write('Removal',result)
    return offers


def vertices(points, keep_ties=False):
    # Lower convex chain, omitting points with the same abscissa and higher cost.
    h = []
    for x,y in sorted(points):
        if h and h[-1][0]==x:
            continue
        while len(h)>=2:
            (a,u),(b,v) = h[-2:]
            turn = (b-a)*(y-v)-(v-u)*(x-b)
            if turn>0 or (turn==0 and keep_ties):
                break
            h.pop()
        h.append((x,y))
    return h


def choose(points,lp):
    return min(((300+lp)*x+190*m,x,m) for x,m in points)


def main_capacity(y,P,D,b,meta,row,offers,main,ceilings):
    menu = [(max(j,v-D-b),v) for j,v in enumerate(y) if j in P]
    x = next(j for j,v in enumerate(y) if v<=D+b+j)
    assert x==int(row['exact'])
    assert min(menu)==offers['Amended']
    assert (x,y[x])==offers['Exact']
    # Reconstruct the tested cap with at most two successful unit reductions.
    p2 = min(menu)[0]
    for _ in range(2):
        if p2 and y[p2-1]<=D+b+p2-1:
            p2 -= 1
        else:
            break
    assert p2==x
    plus = menu+[(p2,y[p2])]
    full = [(j,y[j]) for j in range(x,len(y))]
    # On these particular screens all lower extreme vertices coincide,
    # a stronger check than matching two posted prices.
    assert vertices(plus)==vertices(full)
    for lp in ALLOW:
        baseline = choose(full,lp)
        if lp==0:
            assert baseline[1:]==offers['Cost']
        for rule,points in (('Menu',menu),('Plus',plus),('Full',full)):
            best,i,m = choose(points,lp)
            assert best>=baseline[0]
            main.append(dict(**meta,rule=rule,lambda_pence=lp,extra=i,moves=m,
                             bill_pence=bill(i,m),objective_pence=best,gap_pence=best-baseline[0],
                             need_start=int(x not in P),menu_vertex_gap=int(vertices(menu)!=vertices(full))))
        # At a ceiling q retain only feasible offers. Compare adding the
        # minimum budget x, the upper endpoint q, and both, to the same menu.
        at = {}
        for j,m in menu:
            assert j>=x
            val = (300+lp)*j+190*m
            at[j] = min(at.get(j,val),val)
        first = (300+lp)*x+190*y[x]
        running = first
        restricted = None
        for q in range(x,len(y)):
            last = (300+lp)*q+190*y[q]
            running = min(running,last)
            if q in at:
                restricted = at[q] if restricted is None else min(restricted, at[q])
            low = min(first,restricted) if restricted is not None else first
            high = min(last,restricted) if restricted is not None else last
            assert min(low,high)>=running
            ceilings.append(dict(**meta,lambda_pence=lp,q=q,x=x,optimum_pence=running,
                                 menu_gap='' if restricted is None else restricted-running,
                                 low_gap=low-running,high_gap=high-running,both_gap=min(low,high)-running))


def suffix(y,P,lp):
    # Independent minimization from the right for each of the two flat charges.
    full = restricted = None
    cost = 300+lp
    ans,low,high = ([0]*len(y) for _ in range(3))
    for j in reversed(range(len(y))):
        u = cost*j+190*y[j]
        full = min(full,u) if full is not None else u
        if j in P:
            restricted = min(restricted,u) if restricted is not None else u
        ans[j] = min(restricted,u)-full
        low[j],high[j] = full,restricted
    return ans,low,high


def grid(y,P,D,b0,H,meta,summary,ranges):
    sortedP = sorted(P)
    direct = [suffix(y,P,lp) for lp in ALLOW]
    agg = Counter()
    for x in range(1,len(y)):
        lo,hi = y[x]-D-x,y[x-1]-D-x
        assert 0<=lo<=hi
        n = hi-lo+1
        agg['capacities']+=n
        k = bisect_left(sortedP,x)
        a,c = sortedP[k-1],sortedP[k]
        # Regret peaks at the x versus c crossing, or at zero allowance if
        # the crossing is negative. Costs are exact rationals at the peak.
        peak = max(Q(0), Q(190*(y[x]-y[c]),c-x)-300) if c!=x else Q(0)
        def gap(lp):
            p = 300+lp
            v,j = min((p*j+190*y[j],j) for j in range(x,c+1))
            return (min(p*x+190*y[x],p*c+190*y[c])-v,j)
        (g0,j0),(g10,j10) = [gap(lp) for lp in ALLOW]
        assert [g0,g10]==[t[0][x] for t in direct]
        # A second comparison gives the extra candidate just two probes,
        # then minimizes turnover at the budget reached. Simulate one
        # feasible plan for each binding b, without access to x in the tests.
        for b in range(lo,hi+1):
            band = 85*(H-D)//100 <= b <= 95*(H-D)//100
            agg['band'] += int(band)
            j = min(c,y[a]-D-b)
            for _ in range(2):
                if j and y[j-1]<=D+b+j-1:
                    j -= 1
                else:
                    break
            assert j>=x and y[j]<=D+b+j
            agg['budget_misses'] += int(j>x)
            for idx,(lp,tag) in enumerate(((0,0),(1000,10))):
                _,full,restricted = direct[idx]
                cost = (300+lp)*j+190*y[j]
                err = min(cost,restricted[x])-full[x]
                assert err>=0 and (j>x or err==(g0,g10)[idx])
                agg['two_'+str(tag)] += int(err>0)
                agg['band_two_'+str(tag)] += int(band and err>0)
                agg['band_min_'+str(tag)] += int(band and (g0,g10)[idx]>0)
                agg['two_max_'+str(tag)] = max(agg['two_max_'+str(tag)],err)
                agg['two_more_'+str(tag)] += int(err>(g0,g10)[idx])
                agg['two_less_'+str(tag)] += int(err<(g0,g10)[idx])
        worst,jstar = gap(peak)
        assert worst>=max(g0,g10)>=0
        if not worst:
            continue
        # The full failure interval is a union of strict intervals, each
        # containing the x versus c crossing in the unrestricted price line.
        live = []
        for j in range(x+1,c):
            left = Q(190*(y[j]-y[c]),c-j)-300
            right = Q(190*(y[x]-y[j]),j-x)-300
            if left<right and right>0:
                live.append((left,right))
        a = min(z[0] for z in live)
        t = max(z[1] for z in live)
        assert a<peak<t and (a<0)==(g0>0) and (a<1000<t)==(g10>0)
        assert gap(t)[0]==0 and (a<0 or gap(a)[0]==0)
        assert not lo<=b0<=hi
        # Directly evaluate the solution indexed by every feasible j at
        # the adverse price, without using the crossing formula.
        price = 300*peak.denominator+peak.numerator
        costs = [price*j+190*peak.denominator*y[j] for j in range(x,len(y))]
        assert min(costs[0],min(costs[k-x] for k in sortedP if k>=x))-min(costs)==worst*peak.denominator
        agg['fail_any']+=n
        for lp,g in ((0,g0),(10,g10)):
            agg['fail_'+str(lp)]+=n*(g>0)
            agg['max_'+str(lp)+'_pence']=max(agg['max_'+str(lp)+'_pence'],g)
        agg['max_any_pence']=max(agg['max_any_pence'],worst)
        ranges.append(dict(**meta,b_min=lo,b_max=hi,x=x,c=c,lambda_left_open=a,lambda_right_open=t,
                           peak_pence=peak,peak_j=jstar,max_gap_pence=worst,gap_0=g0,best_local_0=j0,
                           gap_10=g10,best_local_10=j10))
    assert agg['capacities']==y[0]-D
    fields = ('capacities','fail_0','fail_10','fail_any','max_0_pence','max_10_pence','max_any_pence',
              'budget_misses','two_0','two_10','two_max_0','two_max_10','two_more_0','two_less_0','two_more_10','two_less_10',
              'band','band_two_0','band_two_10','band_min_0','band_min_10')
    summary.append(dict(**meta,**{k:agg[k] for k in fields}))


def main():
    if not __debug__:
        raise RuntimeError('Keep assertions enabled.')
    out.mkdir(exist_ok=True)
    offers = deletions()
    curves = defaultdict(list)
    support = defaultdict(set)
    for z in read(src,'Curves'):
        k = z['pop'],z['key']
        j = int(z['j'])
        assert len(curves[k])==j
        curves[k].append(int(z['moves']))
        if int(z['supported']):
            support[k].add(j)
    main_rows,summary,ranges,ceilings,aggregates = [],[],[],[],[]
    for z in read(src,'Cases'):
        k = z['pop'],z['key']
        meta = dict(pop=k[0],key=k[1])
        y,P = curves[k],support[k]
        D,b = int(z['D']),int(z['b'])
        assert y[0]<=int(z['H']) and all(a>=c for a,c in zip(y,y[1:]))
        assert vertices(enumerate(y),True)==[(j,y[j]) for j in sorted(P)]
        main_capacity(y,P,D,b,meta,z,offers[k],main_rows,ceilings)
        grid(y,P,D,b,int(z['H']),meta,summary,ranges)
    write('Main',main_rows)
    write('Grid',summary)
    write('GapRanges',ranges)
    for pop in POPS:
        ss = [z for z in summary if z['pop']==pop]
        counts = [sum(z[a] for z in ss) for a in ('capacities','fail_0','fail_10','fail_any')]
        print(pop,'85 to 95 binding only',[(k,sum(v[k] for v in ss)) for k in ['band','band_two_0','band_two_10','band_min_0','band_min_10']])
        print(pop,'P2 controls',[(k,sum(v[k] for v in ss)) for k in ['budget_misses','two_0','two_10','two_more_0','two_less_0','two_more_10','two_less_10']])
        assert sum(v['budget_misses'] for v in ss)==(4153 if pop=='history' else 655)
        print(pop,'binding, gaps at 0, 10 and some allowance',counts)
        assert counts==([85755,242,0,564] if pop=='history' else [3297,46,0,139])
        for field in ['fail_0','fail_any']:
            print(pop,field,'screens',sum(z[field]>0 for z in ss))
        print(pop,'max gap in pence',max(z['max_0_pence'] for z in ss),max(z['max_any_pence'] for z in ss))
        for lp in ALLOW:
            for rule in ['Menu','Plus','Full']:
                sel = [z for z in main_rows if z['pop']==pop and z['rule']==rule and z['lambda_pence']==lp]
                print(pop,lp,rule,*[sum(z[a] for z in sel) for a in ('extra','moves','bill_pence','objective_pence','gap_pence')],sum(z['gap_pence']>0 for z in sel))
            ss = [z for z in ceilings if z['pop']==pop and z['lambda_pence']==lp]
            for rule in ('menu','low','high','both'):
                gaps = [z[rule+'_gap'] for z in ss if z[rule+'_gap']!='']
                report = dict(pop=pop,lambda_pence=lp,rule=rule,ceilings=len(ss),infeasible=len(ss)-len(gaps),
                              gaps=sum(x>0 for x in gaps),max_pence=max(gaps),total_pence=sum(gaps))
                print(report)
                aggregates.append(report)
    # In the original historical experiment the upper endpoint benchmark
    # was checked independently, with no additional allowance.
    lookup = {(z['key'],int(z['q'])):int(z['endpoint_gap']) for z in read(root/'decisions','CostPairs')}
    assert all(lookup[z['key'],z['q']]==z['high_gap'] for z in ceilings if z['pop']=='history' and not z['lambda_pence'])
    write('Ceilings',aggregates)


if __name__=='__main__':
    main()

