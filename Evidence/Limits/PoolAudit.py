"""Pooling all main approval ceilings under two evidence rules.

Run after Ceilings.py and JointAudit.py. Exact arithmetic and standard
library only. Every global optimum includes a packing of the same cost.
Inputs and outputs are grouped by screen, with no access to firm records.
"""
from bisect import bisect_right
from collections import defaultdict
import csv
from fractions import Fraction as F
from math import ceil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT/'poolaudit'
LO, HI = F(300, 190), F(1300, 190)
FEES = (1, 2, 4, 8)


def rows(path):
    with (ROOT/(path+'.csv')).open(encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def save(name, data):
    with (OUT/(name+'.csv')).open('w', encoding='utf8', newline='') as stream:
        w = csv.DictWriter(stream, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)


def join(values):
    return ' '.join(map(str, sorted(values)))


def requirements(y, S, u, x, jobs, positive, scope, evidence):
    """Return compulsory purchases and uncovered integer thresholds."""
    assert x == next(i for i,v in enumerate(y) if v <= u+i)
    fixed = {i for j,(regret,ids) in jobs.items() for i in ids
             if scope == 'all' or bool(regret) == (scope == 'positive')}
    if scope == 'positive':
        fixed.update(j for j,(h,must) in positive.items() if must)
    assert set(S).isdisjoint(fixed) and (x in S or x in fixed)
    paid = set(S) | fixed
    need = {}
    floor = None
    # Earlier budgets: the first feasible list must be justified too.
    for j,v in enumerate(y):
        if j >= x:
            bill = 300*j + 190*v
            floor = min(floor,bill) if floor is not None else bill
        if j in paid:
            continue
        k = bisect_right(S,j)
        a,c = S[k-1:k+1]
        if j < x:
            h = u+j+1
        elif scope == 'positive':
            if j not in positive:
                continue
            h = positive[j][0]
        elif jobs[j][0]:
            # The next, zero-loss request requires the whole height at
            # the original chord rate, even with this ceiling deleted.
            assert scope == 'zero' and not jobs[j+1][0]
            assert LO <= F(y[a]-y[c],c-a) <= HI
            h = v
        else:
            h = ceil(F(floor-300*j,190))
        assert h <= v
        lb = max([y[c]]+[y[i] for i in fixed if j <= i < c])
        if evidence == 'support':
            # Accept verified hull membership, without treating the
            # stored records as a complete enumeration of hull points.
            if k >= 2:
                p = S[k-2]
                lb = max(lb,y[a]+ceil(F((j-a)*(y[a]-y[p]),a-p)))
            if k+1 < len(S):
                q = S[k+1]
                lb = max(lb,y[c]+ceil(F((j-c)*(y[q]-y[c]),q-c)))
        assert lb <= v
        if lb < h:
            need[j] = a,c,h
    return fixed,need


def point_only(remaining,ends):
    """Greedy hitting on budget intervals."""
    order = []
    for j in sorted(remaining,key=lambda h:(ends[h],h)):
        if not order or order[-1] < j:
            order.append(ends[j])
    return tuple(order)


def actions(y,S,need):
    ends,span,blocks = {},{},defaultdict(set)
    for j,(a,c,h) in need.items():
        ends[j] = max(i for i in range(j,c) if y[i]>=h)
        blocks[a,c].add(j)
        left = max(F(h-1-y[i],i-j) for i in S if i>j)
        right = min(F(y[i]-h+1,j-i) for i in S if i<j)
        span[j] = max(LO,left),min(HI,right)
    # Only intervals of strictly positive width matter. Equality of
    # numerical bounds at an integer does not disclose a tie.
    breaks = sorted({LO,HI}|{t for s in span.values() for t in s if LO<t<HI})
    choices = {}
    for l,r in zip(breaks,breaks[1:]):
        t = (l+r)/2
        hit = frozenset(j for j,(lo,hi) in span.items() if lo<t<hi)
        if hit:
            choices.setdefault(hit,t)
    maximal = [(C,t) for C,t in choices.items() if not any(C<D for D in choices)]
    val = min(300*i+190*y[i] for i in S)
    low = {j for j,(_,_,h) in need.items() if val>300*j+190*(h-1)}
    return ends,span,blocks,maximal,low


def purchase(need,ends,choices,fee):
    """Enumerate nondominated price subsets and fill gaps with points."""
    base = point_only(need,ends)
    best = (len(base),0,(),base)
    single = len(base)
    for hits,t in choices:
        single = min(single,fee+len(point_only(need.keys()-hits,ends)))
    def visit(i,remaining,rates):
        nonlocal best
        for k in range(i,len(choices)):
            hits,t = choices[k]
            count = len(rates)+1
            if count*fee>=best[0] or len(remaining & hits)<=fee:
                continue
            new = remaining-hits
            charge = rates+(t,)
            orders = point_only(new,ends)
            best = min(best,(fee*count+len(orders),count,charge,orders))
            visit(k+1,new,charge)
    visit(0,set(need),())
    return len(base),single,best


def packing(Q,ends,span,fee,target):
    # Fix a disjoint set of intervals of eligible points, then retain
    # as many rate intervals as possible with depth at most fee.
    def prune(choices):
        active = []
        marks = set(choices)
        for j in sorted(choices, key=lambda i: span[i]):
            lo, hi = span[j]
            if lo >= hi:
                continue
            active = [i for i in active if span[i][1] > lo] + [j]
            if len(active) > fee:
                i = max(active, key=lambda i: span[i][1])
                marks.remove(i)
                active.remove(i)
        return sorted(marks)
    for order in (sorted(Q), sorted(Q, reverse=True),
                  sorted(Q, key=lambda i: (span[i][1]-span[i][0], i)),
                  sorted(Q, key=lambda i: (ends[i]-i, span[i][1], i))):
        choices = []
        for j in order:
            if all(j > ends[i] or ends[j] < i for i in choices):
                choices.append(j)
        out = prune(choices)
        if len(out) == target:
            return out
    # Rare cases only. A disjoint point packing extends to a maximal
    # one. Branch on a member hitting the earliest finishing interval.
    def complete(prefix,todo):
        if not todo:
            result = prune(prefix)
            return result if len(result) == target else None
        first = min(ends[j] for j in todo)
        for j in todo:
            if j > first:
                break
            result = complete(prefix+[j], [i for i in todo if i > ends[j]])
            if result is not None:
                return result
    out = complete([], sorted(Q))
    assert out is not None
    return out


def report():
    curves,menus = defaultdict(list),defaultdict(list)
    for z in rows('../Release/tables/Curves'):
        key = z['key']
        assert len(curves[key]) == int(z['j'])
        curves[key].append(int(z['moves']))
        if int(z['supported']):
            menus[key].append(int(z['j']))
    case = {z['key']:z for z in rows('../Release/tables/Cases')}
    plans,targets = defaultdict(dict),defaultdict(dict)
    for z in rows('ceilings/Plans'):
        if z['design'] == 'main':
            key = z['key']
            assert int(z['x'])==int(case[key]['exact']) and int(z['b'])==int(case[key]['b'])
            plans[key][int(z['U'])] = F(z['exact']),set(map(int,z['exact_lists'].split()))
    for z in rows('jointaudit/Intervals'):
        if z['target']=='audit':
            targets[z['key']][int(z['j'])] = int(z['threshold']),int(z['mandatory'])
    bills,orders = [],[]
    for key in sorted(plans):
        y,S = curves[key],menus[key]
        job,z = plans[key],case[key]
        x,u = int(z['exact']),int(z['D'])+int(z['b'])
        assert set(job)==set(range(x,len(y)))
        pos = sum(bool(r) for r,_ in job.values())
        all_lists = set().union(*(t for _,t in job.values()))
        assert targets[key].keys()<=all_lists
        for scope,n in [('all',len(job)),('zero',len(job)-pos),('positive',pos)]:
            if not n:
                continue
            for evidence in ('point','support'):
                fixed,need = requirements(y,S,u,x,job,targets[key],scope,evidence)
                ends,span,blocks,choices,low = actions(y,S,need)
                f = len(fixed)
                for fee in FEES:
                    pts,single,(cost,num,rates,paid) = purchase(need,ends,choices,fee)
                    cheap = min(pts,fee+len(point_only(need.keys()-low,ends)))
                    local = 0
                    for (a,c),group in blocks.items():
                        p = len(point_only(group,ends))
                        if p>fee:
                            t = max(LO,min(HI,F(y[a]-y[c],c-a)))
                            value = min(y[i]+t*i for i in S)
                            assert all(ceil(value-t*j)>=need[j][2] for j in group)
                        local += min(p,fee)
                    marks = packing(need,ends,span,fee,cost)
                    assert len(marks)==cost==len(paid)+fee*num
                    assert all(sum(j<=i<=ends[j] for j in marks)<=1 for i in ends.values())
                    assert all(len(set(marks)&C)<=fee for C,t in choices)
                    assert all(any(j<=i<=ends[j] for i in paid) or
                               any(span[j][0]<t<span[j][1] for t in rates) for j in need)
                    assert cost<=single<=cheap<=pts and cost<=local<=pts
                    tag = dict(scope=scope,evidence=evidence,alpha=fee,key=key)
                    stats = dict(pop=z['pop'],windows=n,fixed=f,requirements=len(need),
                                 points=f+pts,edge=f+local,low=f+cheap,one=f+single)
                    stats['global'] = f+cost
                    bills.append(dict(**tag,**stats,vs_edge=int(cost<local),
                                      vs_one=int(cost<single),vs_low=int(cost<cheap)))
                    orders.append(dict(**tag,mandatory=join(fixed),extra=join(paid),
                                       prices=join(rates),marks=join(marks)))
    summary = []
    for scope in ('all','zero','positive'):
        for evidence in ('point','support'):
            for fee in FEES:
                group = [z for z in bills if (z['scope'],z['evidence'],z['alpha'])==(scope,evidence,fee)]
                t = dict(scope=scope,evidence=evidence,alpha=fee,screens=len(group))
                for col in list(bills[0])[5:]:
                    t[col] = sum(z[col] for z in group)
                summary.append(t)
    OUT.mkdir(exist_ok=True)
    save('Summary',summary)
    save('Screens',bills)
    save('Orders',orders)
    print('Pooled covers and matching lower bounds:',len(orders),'screen designs.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable Python assertions.')
    report()

