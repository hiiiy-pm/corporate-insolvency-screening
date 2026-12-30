"""Information ablations on Y and timed repeated requests on grouped screens.

Run from Evidence with python -B Limits/Acquisition.py to verify the frozen
observations and regenerate all tables. Add --measure NEW_DIRECTORY for a
fresh timing experiment. The new directory must not already exist.
"""
import argparse
import csv
import gzip
import json
import platform
import random
import sys
from collections import Counter
from fractions import Fraction
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter_ns as clock

from Fine import get, population, src
from Search import Prefix, profile, query, records, supported, np, ortools_version

OUT = Path(__file__).resolve().parent / 'acquisition'
SEED, REPS = 16817, 9
METHODS = ('Direct', 'Array', 'Round')
BATCH = (1, 2, 4, 8, 16, 32)


def write(path, rows):
    with path.open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def workloads():
    cases = {t['key']: t for t in get(src/'tables'/'Cases.csv') if t['pop']=='history'}
    jobs = {}
    rng = random.Random(SEED)
    for k, _, data in records():
        if k not in cases:
            continue
        D,H,b = [int(cases[k][s]) for s in ('D','H','b')]
        # One main request, then cycles through shuffled binding capacities.
        p = Prefix(data)
        cap = max(1, p.moves(D,p.target())-D)
        seq = [b]
        while len(seq)<BATCH[-1]:
            pool = list(range(cap))
            rng.shuffle(pool)
            seq.extend(pool)
        jobs[k] = data,D,H,tuple(seq[:BATCH[-1]])
    assert len(jobs)==184
    return jobs


def batch(job, method):
    data,D,H,seq = job
    start = clock()
    p = Prefix(data)
    g = p.target()
    cache = None
    if method!='Direct':
        cache = profile(p,D,g)
    if method=='Round':
        cache = supported(cache)
    ready = clock()
    events = []
    for b in seq:
        x,r,u,gain,tests,cert = query(method,p,g,D,H,b,cache)
        elapsed = clock()-ready
        events.append((b,x,r,u,gain,tests,cert,elapsed))
    return ready-start,events


def measure(out,jobs):
    out.mkdir(parents=True,exist_ok=False)
    rng = random.Random(SEED+1)
    log = []
    for rep in range(REPS+1):
        keys = list(jobs)
        rng.shuffle(keys)
        for k in keys:
            methods = list(METHODS)
            rng.shuffle(methods)
            for i,method in enumerate(methods):
                prep,events = batch(jobs[k],method)
                if rep:
                    for n,event in enumerate(events,1):
                        log.append(dict(key=k,rep=rep,order=i,method=method,n=n,prep=prep,
                                        **dict(zip(('b','x','moves','index','gain','tests','proved','elapsed'),event))))
        print('Timed batches',rep,flush=True)
    write(out/'Observed.txt',log)
    meta = dict(seed=SEED,repeats=REPS,cpu=platform.processor(),system=platform.platform(),
                python=platform.python_version(),numpy=np.__version__,ortools=ortools_version,
                threads=1,unit='ns',clock=__import__('time').get_clock_info('perf_counter').implementation)
    (out/'Host.txt').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8')



def screen_replay(out):
    data,raw,prior,new,bound,_,gain,goal = population()
    upper = {int(t['d']):int(t['old_upper']) for t in raw}
    caps = list(range(768,1011))
    assert list(upper)==caps
    seed = data['profiles']
    assert len(seed)==42
    first = {d:bound(prior,d) for d in caps}
    assert list(first.values())==[int(z['old_lower']) for z in raw]
    full = {d:max(first[d],bound(new,d)) for d in caps}
    floor = dict.fromkeys(caps,1010)
    stages = {}
    def replay(name,lo,hi,bank,extra=False):
        # Sorted lazily when there is an open interval. Stop after the
        # first length-eligible record, even if no improvement is found.
        counts=Counter()
        origins=set()
        state=[]
        prev=hi[caps[0]]
        for d in caps:
            l,u = lo[d],min(hi[d],prev)
            begin=u
            read=scores=source=0
            if l<u and bank:
                counts['sorts']+=1
                for s in sorted(bank,key=lambda z:(abs(z['cap']-d),z['cap'])):
                    read+=1
                    h = len(s['cuts'][0])
                    assert h==len(s['cuts'][1])
                    if h+d<l:
                        continue
                    counts['visits']+=1
                    source=s['cap']
                    origins.add(source)
                    for r in range(l,min(u,d+h+1)):
                        scores+=1
                        if gain(s,d,r)>=goal:
                            u=r
                            break
                    break
            addition=0
            if extra and d==data['last']['cap'] and u>l:
                addition=1
                if gain(data['last'],d,l)>=goal:
                    u=l
            counts.update(read=read,scores=scores+addition,extra=addition)
            assert l<=u
            prev=u
            state.append(dict(method=name,d=d,lower=l,before=begin,read=read,
                              source=source,scores=scores,addition=addition,upper=u))
        stats=dict(bank=len(bank),sorts=counts['sorts'],keys=counts['sorts']*len(bank),
                   lengths=counts['read'],visits=counts['visits'],origins=len(origins),
                   scores=counts['scores'],extra=counts['extra'])
        stages[name]=(stats,state)

    replay('Base',floor,upper,[])
    replay('Lines',first,upper,[])
    replay('Seeds',floor,upper,seed)
    replay('Joint',first,upper,seed)
    replay('JointPlus',first,upper,seed,True)
    replay('Refined',full,upper,seed)
    replay('RefinedPlus',full,upper,seed,True)

    # Only the explicitly retrospective menu arms receive information
    # derived from the final answer key. All collinear price ties retained.
    truth={int(t['d']):int(t['new_upper']) for t in raw}
    h,v=supported(list(truth.values()))
    h=[768+j for j in h]
    assert len(h)==177
    low,high={},{}
    for a,c,x,y in zip(h,h[1:],v,v[1:]):
        for d in range(a,c):
            low[d]=ceil(Fraction((c-d)*x+(d-a)*y,c-a))
            high[d]=x
    low[h[-1]]=high[h[-1]]=v[-1]
    subset=[s for s in seed if s['cap'] in h]
    assert len(subset)==24
    for s in subset:
        # Availability check, outside the replay counters.
        d=s['cap']
        assert gain(s,d,high[d])>=goal
    replay('Menu',low,high,[])
    replay('MenuSeeds',low,high,subset)
    assert low==full==truth
    # A second factorial separates feasible menu values from supporting
    # chords. Repeat it with the same 42 records and the supported subset.
    factors=[]
    for bank in (seed,subset):
        for chord,lb in [(0,first),(1,low)]:
            for feasible,ub in [(0,upper),(1,high)]:
                name=f'Menu_{len(bank)}_{chord}_{feasible}'
                replay(name,lb,ub,bank)
                factors.append(dict(method=name,chords=chord,menu_upper=feasible))

    targets=get(src/'tables'/'Resolved.csv')
    assert [int(t['b']) for t in targets]==list(range(394))
    scores,bycap,requests=[],[],[]
    for method,(stats,state) in stages.items():
        cnt=Counter()
        for t in state:
            z=truth[t['d']]
            assert t['lower']<=z<=t['upper']
            cnt.update(tight=t['lower']==z,hit=t['upper']==z,proved=t['lower']==t['upper'],
                       regret=t['upper']-z,width=t['upper']-t['lower'])
            bycap.append(dict(**t,target=z))
        for b,t in enumerate(targets):
            def inv(side):
                return next(s['d']-768 for s in state if s[side]-s['d']<=b)
            x=int(t['exact'])
            l,u=inv('lower'),inv('upper')
            assert l<=x<=u
            if method=='Menu':
                assert u==int(t['amended'])
            cnt.update(b_hit=x==u,b_proved=l==u,b_excess=u-x,b_width=u-l,
                       b_gap_proved=int(t['excess'])>0 and l==u)
            requests.append(dict(method=method,b=b,lower=l,upper=u,exact=x,amended=int(t['amended'])))
        assert cnt['regret']==cnt['b_excess'] and cnt['width']==cnt['b_width']
        scores.append(dict(method=method,**stats,**cnt))
        print(method,stats,dict(cnt),flush=True)
    assert first[792]==truth[792]
    assert scores[1]['tight']==224
    assert [r['scores'] for r in scores if r['method'] in ('Joint','MenuSeeds')]==[68,23]
    assert (scores[3]['hit'],scores[3]['proved'],scores[3]['b_hit'],scores[3]['b_proved'])==(242,223,393,373)
    assert scores[-1]['proved']==scores[6]['proved']==243
    by_method={t['method']:t for t in scores}
    for entry in factors:
        entry.update(by_method[entry['method']])
    for a,b in zip(factors[:4],factors[4:]):
        for field in ('scores','hit','proved','b_hit','b_proved','b_excess'):
            assert a[field]==b[field]
    assert [a['scores'] for a in factors[:4]]==[68,43,48,23]
    write(out/'MenuFactorial.csv',factors)
    write(out/'Contrast.csv',scores[:-len(factors)])
    write(out/'Budgets.csv',bycap)
    write(out/'Capacity.csv',requests)
    write(out/'Menu.csv',[dict(d=d,moves=r,retained=int(d in {s['cap'] for s in subset})) for d,r in zip(h,v)])
    trees=json.loads(gzip.decompress((src/'Cuts.json.gz').read_bytes()))['cuts']
    ledger=[]
    for t in sorted(trees,key=lambda r:r['cap']):
        old=t['source']=='prior'
        if old:
            assert t['seconds']==t['terms']==0
        ledger.append(dict(source=t['source'],d=t['cap'],nodes=len(t['proof']['tree']),
                           terms='' if old else t['terms'],seconds='' if old else t['seconds']))
    receipts={(r['source'],int(r['d'])):int(r['nodes']) for r in get(src/'Receipts.csv') if int(r['checked'])}
    assert receipts=={(t['source'],t['d']):t['nodes'] for t in ledger}
    write(out/'Ledger.csv',ledger)


def compare(out,jobs):
    meta=json.loads((out/'Host.txt').read_text())
    assert (meta['seed'],meta['repeats'],meta['unit'])==(SEED,REPS,'ns')
    observations = get(out/'Observed.txt')
    times = {}
    orders = {}
    for t in observations:
        key=t['key'],int(t['rep']),t['method']
        n=int(t['n'])
        events=times.setdefault(key,[])
        row=tuple(int(t[f]) for f in ('b','x','moves','index','gain','tests','proved','elapsed'))
        prep=int(t['prep'])
        assert n==len(events)+1 and prep>0 and row[-1]>0
        assert not events or (row[-1]>events[-1][1][-1] and prep==events[-1][0])
        events.append((prep,row))
        assert orders.setdefault(key,int(t['order']))==int(t['order'])
    assert len(times)==len(jobs)*REPS*len(METHODS)
    assert len(observations)==len(times)*BATCH[-1]
    reps=range(1,REPS+1)
    ns=range(1,BATCH[-1]+1)
    per_screen=[]
    pool=Counter()
    distinct=Counter()
    unique_keys=0
    for k,job in jobs.items():
        check={m:batch(job,m)[1] for m in METHODS}
        no_repeats=len(set(job[3]))==BATCH[-1]
        unique_keys+=no_repeats
        for i in reps:
            assert sorted(orders[k,i,m] for m in METHODS)==[0,1,2]
            for m in METHODS:
                assert len(times[k,i,m])==BATCH[-1]
                for n,(setup,event) in enumerate(times[k,i,m],1):
                    assert event[:-1]==check[m][n-1][:-1]==check['Direct'][n-1][:-1]
                    assert event[6] and event[0]==job[3][n-1]
                    pool.update({(i,m,n,'total'):setup+event[-1],(i,m,n,'run'):event[-1]})
                    if no_repeats:
                        distinct[i,m,n]+=setup+event[-1]
        for n in ns:
            def cold(i,m):
                setup,event=times[k,i,m][n-1]
                return setup+event[-1]
            for m in METHODS:
                diffs=[cold(i,m)-cold(i,'Direct') for i in reps]
                per_screen.append(dict(key=k,n=n,unique=len(set(job[3][:n])),method=m,
                    total_ns=median(cold(i,m) for i in reps),
                    paired_delta_ns=median(diffs),wins=sum(t<0 for t in diffs)))
    summary=[]
    for n in ns:
        for m in METHODS:
            group=[t for t in per_screen if t['n']==n and t['method']==m]
            totals=[pool[i,m,n,'total'] for i in reps]
            delta=[t-pool[i,'Direct',n,'total'] for t,i in zip(totals,reps)]
            warm=[pool[i,m,n,'run'] for i in reps]
            unique_delta=[distinct[i,m,n]-distinct[i,'Direct',n] for i in reps]
            row=dict(n=n,method=m,unique=sum(t['unique'] for t in group),
                total_ms=median(totals)/1e6,run_ms=median(warm)/1e6,
                paired_delta_ms=median(delta)/1e6,min_delta_ms=min(delta)/1e6,max_delta_ms=max(delta)/1e6,
                faster_reps=sum(v<0 for v in delta),
                faster_screens=sum(t['paired_delta_ns']<0 for t in group),
                distinct_screens=unique_keys,distinct_delta_ms=median(unique_delta)/1e6,
                distinct_wins=sum(t<0 for t in unique_delta))
            summary.append(row)
            if n in BATCH:
                print(row)
    write(out/'Batch.csv',summary)
    write(out/'ByScreen.csv',per_screen)
    write(out/'Repeats.csv',[dict(rep=i,n=n,method=m,total_ns=pool[i,m,n,'total'],
                        query_ns=pool[i,m,n,'run']) for i in reps for n in ns for m in METHODS])
    for m in METHODS[1:]:
        print(m,'lower paired median at', [r['n'] for r in summary
                    if r['method']==m and r['paired_delta_ms']<0])
        print(m,'on screens with no repeats', [r['n'] for r in summary
                    if r['method']==m and r['distinct_delta_ms']<0])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Keep assertions enabled.')
    parser=argparse.ArgumentParser()
    parser.add_argument('--measure',type=Path,metavar='NEW_DIRECTORY')
    arg=parser.parse_args()
    dest=arg.measure or OUT
    jobs=workloads()
    if arg.measure:
        measure(dest,jobs)
    screen_replay(dest)
    compare(dest,jobs)

