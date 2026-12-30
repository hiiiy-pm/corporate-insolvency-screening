"""Repeat balanced rule timings. From this directory run
python -B TimeEqual.py > NewEqualTimes.txt

All methods use the same simulated oracle. V computes W and all vertices
at each eligible step and tests intervals against vertices. D tests intervals
against all indices. Only Hull uses W to select the query under either engine.
"""
import csv
import gc
import json
import platform
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns
import tracemalloc

base = Path(__file__).resolve().parent
sys.path.insert(0,str(base/'Evidence/Limits'))
import EqualWork as E


def replay(records, rule, vertices, prior):
    points = prices = 0
    for z,y,u,l in records:
        arm = prior[z['seed']] if rule == 'Mix' else rule
        p,q,ans = E.simulate(y,u,l,arm,vertices)
        assert ans == y
        points += p
        prices += q
    return points, prices


def orders(names):
    # An even Williams square followed by its reversal. Each treatment
    # appears twice in each position with each ordered neighbour pair twice.
    n = len(names)
    assert n % 2 == 0
    steps = [0]+[(i+1)//2 if i%2 else -i//2 for i in range(1,n)]
    schedule = [[names[(s+r)%n] for s in steps] for r in range(n)]
    schedule += [row[::-1] for row in schedule]
    assert all(sum(order[i]==a for order in schedule)==2 for i in range(n) for a in names)
    assert all(sum(any((x,y)==(a,b) for x,y in zip(order,order[1:])) for order in schedule)==2
               for a in names for b in names if a!=b)
    return schedule


def peak(records, name, prior):
    arm, method = name.split('_')
    gc.collect()
    tracemalloc.start()
    result = replay(records,arm,method=='V',prior)
    high = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return dict(peak_bytes=high,points=result[0],prices=result[1])


def measure(batch, records, prior, rules, targets):
    names = [arm+'_'+v for arm in rules for v in ('D','V')]
    order = orders(names)
    params = {n:(records,n.split('_')[0],n.endswith('_V'),prior) for n in names}
    stats = {n:dict(raw_ms=[]) for n in names}
    for n in names:
        assert replay(*params[n]) == targets[batch,params[n][1]]
    for i, schedule in enumerate(order):
        for n in schedule:
            gc.collect()
            tic = perf_counter_ns()
            result = replay(*params[n])
            elapsed = (perf_counter_ns()-tic)/1e6
            assert result == targets[batch,params[n][1]]
            stats[n]['raw_ms'].append(elapsed)
        print(batch, 'round',i+1,'of',len(order),file=sys.stderr,flush=True)
    for n in names:
        a = stats[n]
        a['median_ms'] = median(a['raw_ms'])
        a['min_ms'],a['max_ms'] = min(a['raw_ms']),max(a['raw_ms'])
        a['points'],a['prices'] = targets[batch,params[n][1]]
        print(n,a['median_ms'],file=sys.stderr,flush=True)
    # Exercise all 644 original starts, and the first maximum-open window
    # of width 257 per retention pattern for the larger memory panel.
    space = records
    if batch == 'test':
        widest = [z for z in records if len(z[1])==257]
        space = [max((z for z in widest if z[0]['seed']==s),
                     key=lambda z:sum(a!=b for a,b in zip(z[2],z[3]))) for s in sorted(prior)]
    mem = {name:peak(space,name,prior) for name in names}
    diffs = {}
    ref = stats['Hull_V']
    for n in names:
        a = stats[n]
        extra = a['median_ms']-ref['median_ms']
        dp = a['points']-ref['points']
        dq = a['prices']-ref['prices']
        diffs[n] = dict(fixed_ms=extra,point_delta=dp,price_delta=dq,
                        wins_by_round=sum(u<v for u,v in zip(a['raw_ms'],ref['raw_ms'])),
                        equal_delay_crossing_ms=(-extra/(dp+dq) if dp+dq else None))
    return dict(workload=batch,starts=len(records),active=sum(u!=l for z,y,u,l in records),
                sequences=order,clocks=stats,relative_to_Hull_V=diffs,
                memory_starts=len(space),memory=mem)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    with (E.OUT/'Summary.csv').open(encoding='utf8',newline='') as f:
        targets={(z['sample'],z['rule']):(int(z['points']),int(z['prices'])) for z in csv.DictReader(f)}
    prior = E.select()
    report = dict(python=sys.version,system=platform.platform(),processor=platform.processor(),
                  gc_enabled=gc.isenabled(),prior=prior,
                  protocol='Wall clock, one untimed warm-up per variant. Reading, fitting and allocation tracing excluded. One prepared start at a time. No stored intervals. Timings include reply simulation without remote latency or individual list generation. Peak traced Python allocation measured separately after loading inputs. Signed equal-delay roots below zero indicate no nonnegative crossing.',
                  original=measure('original',E.original_inputs(),prior,E.RULES,targets),
                  test=measure('test',E.test_inputs(),prior,('Mix','Hull'),targets))
    print(json.dumps(report,indent=2))

