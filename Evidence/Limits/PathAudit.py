"""Shortest paths and a single greedy restart for the pooled audit.

Run with assertions enabled after PoolAudit.py and Early.py. The path,
greedy restart and labels use no saved optimal bill or order. S65 and
S67 reference tables are read only after all decisions have been made.
Use CheckPathAudit.py in the package root for an independent replay.

Rates are exact fractions of the move price. Positions 1,...,h index
'rates' in ascending order. Nodes 0 and h+1 are sentinels. Labels exclude
compulsory payments. All bill columns include them. In Arcs.csv, 'jobs'
lists every requirement assigned to a chosen arc and 'remaining' removes
both endpoint coverages. A blank retry_bill indicates no second run.
"""
from bisect import bisect_right
from collections import defaultdict
import csv
from fractions import Fraction as F
from pathlib import Path

import Early
import PoolAudit as pool

OUT = Path(__file__).resolve().parent / 'pathaudit'


def sequence(values):
    return ' '.join(map(str, values))


def write(name, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def shortest(y, need, ends, choices, alpha, upper=pool.HI):
    """All arc relaxations, then recover one minimum-cost order.

    For fixed clipped edge slopes, a gap [i,k) between selected rates
    owns precisely the jobs whose slope ranks lie in [i,k). Index by
    right point endpoint once. Each arc costs one linear pass at most.
    """
    nodes = sorted((t, C) for C, t in choices)
    rates = [t for t, C in nodes]
    hits = [frozenset()] + [C for t, C in nodes] + [frozenset()]
    sink = len(rates) + 1
    ranked = []
    for j in sorted(need, key=lambda u: (ends[u], u)):
        a, c, _ = need[j]
        anchor = max(pool.LO, min(upper, F(y[a]-y[c], c-a)))
        ranked.append((j, bisect_right(rates, anchor)))

    def gap(i, k, trace=False):
        points, jobs, remaining = [], [], []
        for j, rank in ranked:
            if i <= rank < k:
                if trace:
                    jobs.append(j)
                if j in hits[i] or j in hits[k]:
                    continue
                if trace:
                    remaining.append(j)
                if not points or points[-1] < j:
                    points.append(ends[j])
        return points, jobs, remaining

    # Tie breaks prefer fewer rates and then an earlier predecessor.
    labels, count, pred = [0], [0], [-1]
    for k in range(1, sink+1):
        pay = int(k != sink)
        value, visits, prev = min(
            (labels[i] + alpha*pay + len(gap(i, k)[0]), count[i]+pay, i)
            for i in range(k))
        labels.append(value)
        count.append(visits)
        pred.append(prev)
    path = [sink]
    while path[-1]:
        path.append(pred[path[-1]])
    path.reverse()
    paid = [rates[k-1] for k in path[1:-1]]
    extra, trace = [], []
    for i, k in zip(path, path[1:]):
        points, jobs, remaining = gap(i, k, trace=True)
        extra.extend(points)
        trace.append(dict(i=i, k=k, jobs=pool.join(jobs), remaining=pool.join(remaining),
                          extra=pool.join(points), weight=labels[k]-labels[i]))
    assert len(extra)+alpha*len(paid) == labels[-1]
    info = dict(h=len(rates), active=sum(len(C)>alpha for C, t in choices),
                arcs=sink*(sink+1)//2, rates=sequence(rates), labels=sequence(labels),
                predecessors=sequence(pred), path=sequence(path),
                prices=sequence(paid), extra=pool.join(extra))
    return labels[-1], info, trace


def decide(tag, y, fixed, need, ends, span, choices, upper=pool.HI):
    """Attempt one restart only after a failed primary stopping test."""
    alpha = tag['alpha']
    f = len(fixed)
    marks, passes = Early.bound(need, ends, span, alpha)
    lower = f+len(marks)
    initial, points = Early.proposal(need, ends, choices, alpha)
    greedy = f+len(points)+alpha*len(initial)
    retry = int(greedy > lower and bool(initial))
    banned, second, more, bill = '', (), (), ''
    repaired = greedy
    if retry:
        banned = initial[-1]
        # Ban one representative, keeping the original maximal cells.
        reduced = [(C, t) for C, t in choices if t != banned]
        second, more = Early.proposal(need, ends, reduced, alpha)
        bill = f+len(more)+alpha*len(second)
        repaired = min(bill, greedy)
    # Never use the alternate tie rule to select or change a restart.
    high, other = Early.proposal(need, ends, choices, alpha, high=True)
    reverse = f+len(other)+alpha*len(high)
    cost, info, arcs = shortest(y, need, ends, choices, alpha, upper)
    assert lower <= f+cost <= min(repaired,reverse)
    # Charge each price miss separately to isolate within-edge point sharing.
    stand = shortest(y, need, {j:j for j in need}, choices, alpha, upper)[0]
    assert stand >= cost
    row = dict(**tag, separate_point=f+stand, fixed=f, requirements=len(need), mandatory=pool.join(fixed),
               lower=lower, marks=pool.join(marks), four_bounds=sequence(passes), greedy=greedy,
               greedy_prices=sequence(initial), greedy_extra=pool.join(points),
               retry=retry, ban=banned, retry_bill=bill, retry_prices=sequence(second),
               retry_extra=pool.join(more), repaired=repaired, reverse=reverse,
               reverse_prices=sequence(high), reverse_extra=pool.join(other),
               optimum=f+cost, **info)
    return row, [dict(**tag, **a) for a in arcs]


def grouped():
    curves, menus = defaultdict(list), defaultdict(list)
    for z in pool.rows('../Release/tables/Curves'):
        key = z['key']
        y = curves[key]
        assert len(y) == int(z['j'])
        y.append(int(z['moves']))
        if int(z['supported']):
            menus[key].append(int(z['j']))
    cases = {z['key']:z for z in pool.rows('../Release/tables/Cases')}
    plans, targets = defaultdict(dict), defaultdict(dict)
    for z in pool.rows('ceilings/Plans'):
        if z['design'] == 'main':
            plans[z['key']][int(z['U'])] = F(z['exact']), set(map(int,z['exact_lists'].split()))
    for z in pool.rows('jointaudit/Intervals'):
        if z['target'] == 'audit':
            targets[z['key']][int(z['j'])] = int(z['threshold']), int(z['mandatory'])
    for key in sorted(plans):
        y, S, z = curves[key], menus[key], cases[key]
        x, u = int(z['exact']), int(z['D'])+int(z['b'])
        jobs = plans[key]
        assert set(jobs) == set(range(x, len(y)))
        pos = sum(bool(r) for r, ids in jobs.values())
        for scope, n in [('all',len(jobs)), ('zero',len(jobs)-pos), ('positive',pos)]:
            if not n:
                continue
            for evidence in ('point','support'):
                fixed, need = pool.requirements(y, S, u, x, jobs, targets[key], scope, evidence)
                ends, span, _, choices, _ = pool.actions(y, S, need)
                for alpha in pool.FEES:
                    tag = dict(key=key, scope=scope, evidence=evidence, alpha=alpha)
                    yield decide(tag, y, fixed, need, ends, span, choices)


def blocks(k):
    """Construct a threshold instance, not a population or a release policy.

    The three edges of each block fall by 27, 12 and 19 units over
    widths 11, 5 and 8, plus an integer slope offset per block. The
    five-block family fits the unmodified price band.
    """
    edges = [(m+s*w, w) for s in reversed(range(k))
             for m,w in [(27,11),(12,5),(19,8)]]
    y = [sum(m for m,w in edges)]
    menu, need = [0], {}
    for m,w in edges:
        a = len(y)-1
        y.extend(y[a]-m*d//w for d in range(1,w+1))
        menu.append(a+w)
        for j in range(a+1,a+w):
            need[j] = a,a+w,y[j]
    return y,menu,need


def case_table(row, need, choices):
    def step(name, rate):
        selected = list(map(F, row[name].split()))
        return 1+selected.index(rate) if rate in selected else 0
    return [dict(index=i, rate=t, missing=pool.join(need.keys()-C), covered=pool.join(C),
                 greedy_step=step('greedy_prices',t), retry_step=step('retry_prices',t),
                 path_step=step('prices',t))
            for i,(t,C) in enumerate(sorted((t,C) for C,t in choices),1)]


def examples():
    out, trace = [], []
    for k in range(1,6):
        tag = dict(key='blocks'+str(k), scope='constructed', evidence='point', alpha=1)
        y, S, need = blocks(k)
        ends, span, _, choices, _ = pool.actions(y, S, need)
        row, arcs = decide(tag, y, set(), need, ends, span, choices)
        assert (row['h'],row['requirements']) == (4*k,21*k)
        assert row['lower'] == row['optimum'] == 2*k
        assert row['greedy'] == row['repaired'] == 3*k
        if k == 1:
            write('Counterexample',case_table(row,need,choices))
        out.append(row)
        trace.extend(arcs)
    # Each pair admits a common purchase. No purchase covers all three.
    # Thus even the largest integral mark set misses the minimum bill.
    y = [20-j for j in range(19)] + [0]
    need = {2:(0,19,16), 4:(0,19,15), 5:(0,19,13)}
    tag = dict(key='loose', scope='constructed', evidence='point', alpha=1)
    ends, span, _, choices, _ = pool.actions(y, [0,19], need)
    row, arcs = decide(tag, y, set(), need, ends, span, choices)
    assert row['lower'] == 1 and row['greedy'] == row['optimum'] == 2
    out.append(row)
    trace.extend(arcs)
    write('Examples',out)
    return trace


def scale():
    """Disjoint blocks with known optimum; subset counts are not runtimes."""
    for h in (2,4,8,16,32,64,128):
        w = 4*h
        falls = [2*w+8*s+1 for s in reversed(range(h))]
        y, S, need = [sum(falls)], [0], {}
        for m in falls:
            a = len(y)-1
            y.extend(y[a]-m*d//w for d in range(1,w+1))
            S.append(a+w)
            for j in (a+w//2, a+w//2+1):
                need[j] = a,a+w,y[j]
        ends, span, _, choices, _ = pool.actions(y, S, need)
        cost, info, _ = shortest(y, need, ends, choices, 1)
        assert all(ends[j]==j for j in need)
        assert cost == info['h'] == h
        assert all(len(C)==2 for C, t in choices)
        yield dict(width=w, requirements=2*h, alpha=1, subsets=2**h, optimum=cost, **info)


def summary(rows):
    groups = defaultdict(list)
    for z in rows:
        groups[z['scope'],z['evidence'],z['alpha']].append(z)
    for (scope,evidence,alpha), group in groups.items():
        sums = {c: sum(z[c] for z in group)
                for c in ('fixed','requirements','lower','greedy','retry','repaired','reverse','separate_point','optimum','arcs')}
        yield dict(scope=scope,evidence=evidence,alpha=alpha,screens=len(group),
                   nonempty=sum(bool(z['requirements']) for z in group),
                   max_h=max(z['h'] for z in group),max_active=max(z['active'] for z in group),
                   direct=sum(z['greedy']==z['lower'] and z['requirements']>0 for z in group),
                   certified=sum(z['repaired']==z['lower'] and z['requirements']>0 for z in group),
                   **sums)


def run():
    OUT.mkdir(exist_ok=True)
    arcs = examples()
    write('Scale',list(scale()))
    orders = []
    for row, trace in grouped():
        orders.append(row)
        arcs.extend(trace)
    # Benchmark results are read only after the purchasing decisions.
    ref = {(z['key'],z['scope'],z['evidence'],int(z['alpha'])):int(z['global'])
           for z in pool.rows('poolaudit/Screens')}
    early = {(z['key'],z['evidence'],int(z['alpha'])):z
             for z in pool.rows('early/Decisions')}
    for z in orders:
        k, scope, e, a = z['key'],z['scope'],z['evidence'],z['alpha']
        assert z['optimum'] == ref.pop((k,scope,e,a))
        if scope == 'all':
            prior = early.pop((k,e,a))
            for field in ('lower','greedy','optimum','greedy_prices','greedy_extra','marks',
                          'reverse','reverse_prices','reverse_extra'):
                assert str(z[field]) == prior[field]
    assert not ref and not early
    write('Orders',orders)
    write('Arcs',arcs)
    write('Summary',list(summary(orders)))
    main = [z for z in orders if z['scope']=='all']
    print('Path orders:',len(orders),'main:',len(main),'restarts:',sum(z['retry'] for z in main),
          'uncertified after restart:',sum(z['repaired']!=z['lower'] for z in main))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    run()
