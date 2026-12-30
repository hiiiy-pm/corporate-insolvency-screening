"""Optional timing of two-slot plan selection on reconstructed clipped edges.
Run after the supplied replay. Input reading, list generation, proof purchases
and subsequent regret evaluation are outside the clock. No solution cache.
"""
from collections import defaultdict
import csv
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns
sys.path.insert(0,str(Path(__file__).resolve().parent/'Evidence/Limits'))
import Slots as s

def load():
    curves=defaultdict(list)
    caps=defaultdict(list)
    for r in s.read('Curves'):
        k=r['key']
        curves[k].append(int(r['moves']))
        if int(r['supported']):caps[k].append(int(r['j']))
    d={r['key']:int(r['D']) for r in s.read('Cases')}
    with (s.OUT/'Plans.csv').open(encoding='utf8',newline='') as f:
        for row in csv.DictReader(f):
            k=row['key']
            x,c,b=map(int,(row['x'],row['c'],row['b']))
            if x==c:continue
            y,free=s.choices(curves[k],caps[k],x,c,b+d[k])
            ids=tuple(tuple(int(j)-x for j in row[q+'2_lists'].split())
                      for q in ('adjacent','geometry','exact'))
            yield (y,frozenset(free)),ids

def pair(y,held):
    return tuple(j for j in range(min(2,len(y)-1)) if (j,y[j]) not in held)

def geometric(y,held):
    z=1
    for j in range(2,len(y)):
        if (y[0]-y[j])*z>=(y[0]-y[z])*j:
            z=j
    return tuple(j for j in (0,z) if (j,y[j]) not in held)

def exact(y,held):
    data=s.graph(y,held,s.vertices(y))
    return s.path(y,held,data,2)[2][1]

def main():
    inputs,plans=zip(*load())
    assert len(inputs)==27449
    funcs=[pair,geometric,exact]
    for i,method in enumerate(funcs):
        assert all(method(*a)==p[i] for a,p in zip(inputs,plans))
    raw=defaultdict(list)
    for k in range(6):
        order=funcs[k%3:]+funcs[:k%3]
        for method in order:
            start=perf_counter_ns()
            a=sum(len(method(*row)) for row in inputs)
            elapsed=(perf_counter_ns()-start)/1e6
            assert a==[39966,24387,20210][funcs.index(method)]
            raw[method.__name__].append(round(elapsed,4))
    for method,t in raw.items():
        print(method,'median ms',round(median(t),3),'raw',t)

if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions.')
    main()
