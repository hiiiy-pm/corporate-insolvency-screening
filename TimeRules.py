"""Repeat the rule timing diagnostic and print the raw observations.

From the replication root use python -B TimeRules.py > MyRuleTimes.txt.
Original rule policies on 644 starts and the retained-pattern selector on
the retrospective test. All arms use the same simulation engine. No oracle
geometry, precomputed intervals, inter-query cache or cross-start cache.
Input records and the test arm for each seed are set up before timed replay.
"""
from collections import defaultdict
from pathlib import Path
from statistics import median
from time import perf_counter_ns
import gc
import platform
import sys
import tracemalloc

sys.path.insert(0,str(Path(__file__).resolve().parent/'Evidence/Limits'))
import Portfolio as P


def test_inputs():
    metadata={row['key']:row for row in P.load('../Release/tables/Cases')}
    arrays=defaultdict(list)
    for z in P.load('../Release/tables/Curves'):
        q=arrays[z['key']]
        assert len(q)==int(z['j'])
        q.append(int(z['moves']))
    tests=[]
    for z in P.load('portfolio/Distinct'):
        if z['split']=='early':
            continue
        seed=z['seed']
        n=int(z['caps'])
        start=int(z['start'])-int(metadata[z['key']]['D'])
        y=tuple(arrays[z['key']][start:start+n])
        k={'full':1,'ends':n,'quarter':4}[seed]
        upper=tuple(y[i-i%k] for i in range(n-1))+(y[-1],)
        lower=(y[0],)+(y[-1],)*(n-1)
        tests.append(((z['pop'],z['key'],seed),y,upper,lower))
    assert len(tests)==1344
    return tests


def replay(records,policy,selector):
    points=prices=0
    for (_,_,seed),y,u,l in records:
        name=selector[seed] if policy=='mix' else policy
        p,q,solution=P.simulate(u,l,name,lambda i,s,t:P.response(y,i,s,t))
        assert solution==y
        points+=p
        prices+=q
    return points,prices


def check_clock(batch,records,targets,selector,repeats):
    methods=list(targets)
    print('workload',batch,'starts',len(records),'active',sum(u!=l for _,y,u,l in records),
          'max_caps',max(len(y) for _,y,u,l in records),flush=True)
    for m in methods:
        assert replay(records,m,selector)==targets[m]
    times=defaultdict(list)
    assert repeats % len(methods)==0
    for r in range(repeats):
        j=r%len(methods)
        for m in methods[j:]+methods[:j]:
            gc.collect()
            t=perf_counter_ns()
            counts=replay(records,m,selector)
            ms=(perf_counter_ns()-t)/1e6
            assert counts==targets[m]
            times[m].append(ms)
            print('round',batch,r+1,m,'elapsed_ms',ms,'points',counts[0],'prices',counts[1],flush=True)
    for m in methods:
        print('summary',batch,m,'median_ms',median(times[m]),'min_ms',min(times[m]),
              'max_ms',max(times[m]),flush=True)


def check_space(batch,records,methods,selector):
    for m in methods:
        gc.collect()
        tracemalloc.start()
        p,q=replay(records,m,selector)
        current,peak=tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print('memory',batch,m,'starts',len(records),'peak_traced_bytes',peak,
              'points',p,'prices',q,flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled.')
    print('Python',platform.python_version(),platform.system(),platform.machine())
    print('Wall time after one warm-up. Order rotates. Each call starts without cached intervals.')
    print('Reply simulation and bounds updates included. No external service or individual list creation.')
    print('Memory measured separately with tracemalloc. Excludes preloaded inputs and interpreter.')
    t=perf_counter_ns()
    original=P.batch()
    print('read_original_ms',(perf_counter_ns()-t)/1e6)
    t=perf_counter_ns()
    test=test_inputs()
    print('read_test_ms',(perf_counter_ns()-t)/1e6)
    records=P.distinct()
    t=perf_counter_ns()
    selection,training=P.fit(records)
    print('fit_once_ms',(perf_counter_ns()-t)/1e6,'selection',selection)
    primary={'priority':(1734,1017),'raw':(1730,996),'hull':(1730,992)}
    validation={'mix':(18887,5384),'hull':(18868,5443)}
    check_clock('original',original,primary,selection,12)
    check_space('original',original,primary,selection)
    check_clock('test',test,validation,selection,8)
    # The memory stress panel covers the most active test at each seed
    # for which the actual window length is 257. Break ties by file order.
    widest=[z for z in test if len(z[1])==257]
    def open_count(z):
        return sum(x>y for x,y in zip(z[2],z[3]))
    panel=[max((z for z in widest if z[0][2]==seed),key=open_count)
           for seed in sorted(selection)]
    print('257-cap panel',[(z[0],open_count(z)) for z in panel],flush=True)
    check_space('panel257',panel,validation,selection)

