"""S66. Keep the S58 neighborhood under every S64 French tariff.

The unit is a window. Repeated translated French inputs carry their original
multiplicity. All maximum losses use real prices, with exact rational values.
Run after Ceilings.py. No prior solver output selects which windows to test.
"""
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from itertools import combinations
from pathlib import Path

import Anchor
import LogPairs
from Stop import RATES

OUT = Path(__file__).resolve().parent / 'near'
METHODS = ('five', 'plus', 'near', 'inward', 'two', 'union', 'combined')


def inspect(arg, rates):
    """Price every eligible S58 pair, including any executable free line."""
    w, m, x, u = arg
    L, H, B = rates
    n = u-x
    # No part of the comparison uses observed failures or a threshold on loss.
    # If an extreme winner (or the free supplement) suffices for the whole
    # band, every rule contains it.
    if not n or m*x < w or B*(m//w+1) <= L or B*(m//w) >= H:
        return 0, dict.fromkeys(METHODS, 0)
    exact = Anchor.solve(*arg, *rates, method='bisect')[0]
    inward = Anchor.solve(*arg, *rates, method='inward')[0]
    two = Anchor.solve(*arg, *rates, method='two')[0]
    y = [-(m*j//w) for j in range(x,u+1)]
    ref = LogPairs.chain(enumerate(y))
    winners = [z for k,z in enumerate(ref)
               if (not k or B*(ref[k-1][1]-z[1]) > L*(z[0]-ref[k-1][0]))
               and (k+1 == len(ref) or B*(z[1]-ref[k+1][1]) < H*(ref[k+1][0]-z[0]))]
    if len(winners) <= 2:
        assert exact == inward == two == 0
        return 0, dict.fromkeys(METHODS, 0)
    free = [(-y[0],0)] if -y[0] <= n else []

    def score(*ids):
        lines = LogPairs.chain(free+[(i,y[i]) for i in ids])
        points = [(L,1),(H,1)]
        for (i,h),(j,v) in zip(lines,lines[1:]):
            p,d = B*(h-v),j-i
            if L*d < p < H*d:
                points.append((p,d))
        worst = 0
        for p,d in points:
            gap = min(p*i+B*d*h for i,h in lines)-min(p*i+B*d*h for i,h in winners)
            if gap > worst*d:
                worst = Q(gap,d)
        return worst

    # The S54 proposals, then the extra pair from Five and the diagnostic
    # two-step extension. Ties in the greedy seed favor the smaller budget.
    seed = min(range(n+1),key=score)
    greedy = min(score(seed,j) for j in range(n+1) if j != seed)
    four = min(greedy, score(winners[0][0],winners[1][0]),
               score(winners[0][0],winners[-1][0]), score(0,n))
    five = min(four,score(0,n-1))
    plus = min(five,score(0,n-2)) if n >= 3 else five
    ids = sorted(set(range(3)) | set(range(n-2,n+1)))
    near = min(four,min(score(i,j) for i,j in combinations(ids,2)))
    assert exact <= near <= plus <= five and exact <= min(inward,two)
    return exact,dict(five=five,plus=plus,near=near,inward=inward,two=two,
                      union=min(five,inward,two),combined=min(near,inward,two))


def save(name, data):
    with (OUT/(name+'.csv')).open('w', encoding='utf8', newline='') as f:
        builder = csv.DictWriter(f, fieldnames=list(data[0]))
        builder.writeheader()
        builder.writerows(data)


def report():
    groups = defaultdict(list)
    for arg,row,a in LogPairs.frames():
        groups[arg].append((row['key'],a))
    assert len(groups)==41642 and sum(map(len,groups.values()))==93736
    totals, failures = [],[]

    def compare(design, rates, cases):
        common = dict(design=design,L=rates[0],H=rates[1],B=rates[2])
        c = Counter(dict.fromkeys(['windows','positive']+
                    [key+suffix for key in METHODS for suffix in ('_miss','_max')],0))
        for arg,members in cases:
            optimum, ans = inspect(arg,rates)
            q = len(members)
            c['windows'] += q
            c['positive'] += q*int(optimum>0)
            if not max(ans.values()):
                assert not optimum
                continue
            for method,v in ans.items():
                c[method+'_miss'] += q*(v>optimum)
                c[method+'_max'] = max(c[method+'_max'],v-optimum)
            if max(ans.values()) > optimum:
                w,m,x,u = arg
                for screen,a in members:
                    failures.append(dict(**common,key=screen,a=a,w=w,m=m,x=a+x,U=a+u,
                                         exact=optimum,**ans))
        totals.append(dict(**common,**c))
        print(design,rates,*(c[k+'_miss'] for k in METHODS),flush=True)

    for rates in RATES:
        compare('inside',rates,groups.items())
    for name,gen,rates in [('broad',LogPairs.broad,Anchor.FEES),
                           ('transfer',Anchor.transfer,Anchor.FEES),
                           ('threshold',Anchor.transfer,Anchor.LIMIT)]:
        compare(name,rates,((arg,[('',0)]) for arg in gen()))
    OUT.mkdir(exist_ok=True)
    save('Summary', totals)
    save('Misses', failures)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    report()

