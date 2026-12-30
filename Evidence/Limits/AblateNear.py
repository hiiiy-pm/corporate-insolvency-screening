"""Factorial ablation of Near for all S66 price bands and clips.

Run from the replication package after Ceilings.py. Monetary values are
exact pence. Multiplicity is restored *after* computing on identical clips.
No test restricts the sample to positive losses or prior heuristic misses.
"""
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from itertools import combinations
from pathlib import Path

import Anchor
import LogPairs
from Stop import RATES

OUT = Path(__file__).resolve().parent/'ablate'
# L = endpoint neighborhoods, B = three non-greedy Four proposals,
# G = full-window singleton scan followed by one partner scan.
METHODS = dict(local='L', base='B', greedy='G', nogreedy='LB',
               nobase='LG', four='BG', near='LBG')


def ablate(y, arg, fees):
    """Score one paid list or pair at endpoints and retained-line switches.

    scores is a design count. Each method counts unique singleton and
    pair proposals once per clip, without stopping on a zero. A free
    solution needs no score. A one-position paid clip counts once.
    """
    L, H, B = fees
    n = len(y)-1
    if not y[0] or not n:
        return 0, {k:(0, int(y[0] != 0)) for k in METHODS}
    hull = LogPairs.chain(enumerate(y))
    active = [j for k,(j,v) in enumerate(hull)
              if (not k or B*(hull[k-1][1]-v) > L*(j-hull[k-1][0]))
              and (k+1 == len(hull) or B*(v-hull[k+1][1]) < H*(hull[k+1][0]-j))]
    held = [(-y[0],0)] if -y[0] <= n else []
    cache = {}

    def risk(proposal):
        if proposal in cache:
            return cache[proposal]
        lines = LogPairs.chain(held+[(j,y[j]) for j in proposal])
        prices = [(L,1),(H,1)]
        for (i,h),(j,v) in zip(lines,lines[1:]):
            p,d = B*(h-v),j-i
            if L*d < p < H*d:
                prices.append((p,d))
        loss = 0
        for p,d in prices:
            difference = min(p*j+B*d*h for j,h in lines)-min(p*j+B*d*y[j] for j in active)
            if difference > d*loss:
                loss = Q(difference,d)
        cache[proposal] = loss
        return loss

    ids = [j for j in range(n+1) if min(j,n-j) <= 2]
    local = set(combinations(ids,2))
    base = {(0,n), tuple(active[:2]), tuple(sorted({active[0],active[-1]}))}
    # A sole active line is the unique best singleton (before endpoint ties).
    # Otherwise break ties towards the smaller position.
    seed = active[0] if len(active) == 1 else min(range(n+1),key=lambda i:risk((i,)))
    singles = {(j,) for j in range(n+1)}
    greedy = {tuple(sorted((seed,j))) for j in range(n+1) if j != seed}
    menus = dict(L=local, B=base, G=greedy)
    if len(active) == 1:
        assert seed in (0,n)
        # The active line occurs in all three menus.
        values = dict.fromkeys(menus, 0)
        optimum = 0
    else:
        values = {letter:min(map(risk,menu)) for letter,menu in menus.items()}
        optimum = Anchor.solve(*arg,*fees,method='bisect')[0]
    result = {}
    for name,letters in METHODS.items():
        best = min(values[ch] for ch in letters)
        proposals = set().union(*(menus[ch] for ch in letters))
        if 'G' in letters:
            proposals.update(singles)
        assert best >= optimum
        result[name] = best, len(proposals)
    return optimum, result


def write(name, data):
    with (OUT/(name+'.csv')).open('w',encoding='utf-8',newline='') as file:
        writer = csv.DictWriter(file,fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def combine(target, values):
    for key,value in values.items():
        if key.endswith('_max'):
            target[key] = max(target[key],value)
        else:
            target[key] += value


def compare(name, source, tariffs, summary, totals, failures):
    # Relative heights encode both the feasible lines and the free predecessor.
    groups = defaultdict(list)
    for arg,key,a in source:
        w,m,x,u = arg
        y = tuple(-(m*j//w) for j in range(x,u+1))
        groups[y].append((arg,key,a))
    for fees in tariffs:
        labels = dict(design=name,L=fees[0],H=fees[1],B=fees[2])
        counts = Counter()
        for y,instances in groups.items():
            q = len(instances)
            optimum,data = ablate(y,instances[0][0],fees)
            counts['windows'] += q
            counts['positive'] += q*(optimum>0)
            for method,(value,work) in data.items():
                gap = value-optimum
                counts[method+'_miss'] += q*(gap>0)
                counts[method+'_zero'] += q*(gap>0 and optimum==0)
                counts[method+'_max'] = max(counts[method+'_max'],gap)
                counts[method+'_scores'] += q*work
                counts[method+'_positive_scores'] += q*work*(optimum>0)
            if any(value>optimum for value,work in data.values()):
                for (w,m,x,u),key,a in instances:
                    failures.append(dict(**labels,key=key,a=a,w=w,m=m,x=x+a,U=u+a,
                                         exact=optimum,**{k:v[0] for k,v in data.items()}))
        summary.append(dict(**labels,**counts))
        combine(totals[name],counts)
        print(name,fees,*(counts[k+'_miss'] for k in METHODS),flush=True)


def main():
    summary,totals,failures = [],defaultdict(Counter),[]
    compare('inside',((arg,row['key'],a) for arg,row,a in LogPairs.frames()),
            RATES,summary,totals,failures)
    for name,generate,fees in [('broad',LogPairs.broad,Anchor.FEES),
                               ('transfer',Anchor.transfer,Anchor.FEES),
                               ('threshold',Anchor.transfer,Anchor.LIMIT)]:
        compare(name,((arg,'',0) for arg in generate()),[fees],summary,totals,failures)
    OUT.mkdir(exist_ok=True)
    write('Summary', summary)
    write('Totals', [dict(design=key,**c) for key,c in totals.items()])
    write('Misses', failures)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()

