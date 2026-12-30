"""Additional checks on local choice in S36. Python standard library, no solvers."""
import csv
from collections import defaultdict, Counter
from fractions import Fraction
from itertools import combinations
from pathlib import Path

if not __debug__:
    raise SystemExit("Keep numerical assertions enabled.")
src = Path(__file__).resolve().parent/'Evidence/Comparisons/Data'


def read(name):
    with (src/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


priority = ('Exact','Amended','Supported','Cost','Keep','Matched')
scores = {(z['pop'],z['key'],z['rule'],z['ordering']):int(z['warnings']) for z in read('Outcomes')}
resources = defaultdict(dict)
for z in read('Policies'):
    resources[z['pop'],z['key']][z['rule']] = (int(z['extra']),int(z['moves']))

counts = Counter()
for (pop,key),v in sorted(resources.items()):
    assert set(v)==set(priority)
    orders = ('input','tie','fine') if pop=='history' else ('input',)

    def vector(rule):
        return v[rule]+tuple(scores[pop,key,rule,i] for i in orders)

    def choice(price,rules):
        def cost(rule):
            e,m = v[rule]
            return (300+price)*e+190*m,e
        return min(rules,key=cost)

    # Prices in pence. The pairwise crossings split the nonnegative line
    # into regions with constant rankings. Test both boundaries and interiors.
    cuts = {Fraction(0)}
    for (e,m),(f,n) in combinations(v.values(),2):
        if e!=f:
            p = Fraction(190*(n-m),e-f)-300
            if p>0:
                cuts.add(p)
    cuts = sorted(cuts)
    for a,b in zip(cuts,cuts[1:]+[cuts[-1]+2]):
        for p in (a,(a+b)/2):
            assert vector(choice(p,priority))==vector(choice(p,priority[1:])),(pop,key,p)
    # The preferred resource vector is covered even before varying prices.
    alternative = min(('Amended','Matched'),key=lambda rule:v[rule])
    assert vector(alternative)==vector('Exact')
    counts[pop,alternative]+=1
print("Screens matching Reselect on resources and available warning counts",dict(counts))
assert counts==Counter({('history','Amended'):177,('history','Matched'):7,('vintage','Amended'):14})
print("Removing the Reselect proposal alone leaves these totals unchanged for every nonnegative allowance.")

