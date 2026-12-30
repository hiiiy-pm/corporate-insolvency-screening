"""Independent finite checks for S36, using standard Python only.

Run python CheckCertificates.py in the package root. No search policy or
simulation module is imported. The published Y frontier and records are inputs.
These checks cannot establish the validity of the confidential source forecasts.
"""
import csv
from fractions import Fraction as Q
from itertools import combinations
from pathlib import Path
from math import ceil
if not __debug__:
    raise SystemExit("Use Python without -O.")
base = Path(__file__).resolve().parent/'Evidence'


def rows(name):
    with (base/name).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def cover(family,target):
    level = {frozenset()}
    for k in range(len(target)+1):
        if target in level:
            return k
        level = {x | y for x in level for y in family if y-x}
    raise ValueError("No cover")


r = {int(z['d']):int(z['new_upper']) for z in rows("Release/tables/Certified.csv")}
prior = rows("Limits/reuse/Start.csv")
L,U = ({int(z['d']):int(z[name]) for z in prior} for name in ("lower","upper"))
assert set(r)==set(L)==set(U)==set(range(768,1011))
assert all(L[i]<=r[i]<=U[i] for i in r)
B = frozenset(i for i in r if L[i]<r[i])
S = {i for i in r if U[i]>r[i]}
assert len(B)==19 and S=={792} and not S&B
# Every constraint required for 792 to minimize the priced objective.
d = 792
left = max(Q(r[d]-r[i],i-d) for i in r if i>d)
right = min(Q(r[i]-r[d],d-i) for i in r if i<d)
assert (left,right)==(Q(7,4),Q(2))
# For t in J_792, P(t)=r[792]+792*t. A linear expression has
# its maximum at one endpoint. Test BOTH endpoints of this closed interval.
assert all(max(r[d]+(d-i)*t for t in (left,right))<=r[i]-1 for i in B)
print("Only missing witness at",d,"can be priced on",left,"through",right,
      "and no such price closes a missing lower bound.")
# Enumerate the cells where the ceil test can change status. Avoid constructing
# floating-point intervals. Interval endpoints themselves cannot add coverage.
cuts = {Q(0)}
for i in B:
    for j in r:
        if i!=j:
            x = Q(r[i]-1-r[j],j-i)
            if x>0:
                cuts.add(x)
cuts = sorted(cuts)
family = set()
for low,high in zip(cuts,cuts[1:]+[cuts[-1]+1]):
    t = (low+high)/2
    m,n = t.numerator,t.denominator
    P = min(v*n+m*j for j,v in r.items())
    family.add(frozenset(i for i in B if P-m*i>(r[i]-1)*n))
family.update(frozenset([i]) for i in B)
minimal = cover([x for x in family if not any(x<y for y in family)],B)
assert minimal==6
for tag,start,expected in [('first',U,7),('repaired',r,6)]:
    trace = [v for v in rows("Limits/proofs/Steps.csv") if v['seed']==tag]
    lo,hi = L.copy(),start.copy()
    for v in trace:
        assert v["kind"]=="price"
        t = Q(v["slope"])
        j = int(v["reply"])+768
        price = min(x+i*t for i,x in r.items())
        assert r[j]+j*t==price==Q(v["intercept"])+768*t
        assert int(v["value"])==r[j] and int(v["previous"])==hi[j]
        hi[j] = r[j]
        lo = {i:max(x,ceil(price-t*i)) for i,x in lo.items()}
        assert sum(lo[i]<hi[i] for i in r)==int(v["remaining"])
    assert lo==hi==r and len(trace)==expected
bank = {}
for v in rows("Release/Receipts.csv"):
    if v['source']!='new':
        continue
    a,t = Q(v['intercept']),Q(v['slope'])
    assert all(a-t*i<=r[i] for i in r) and v['checked']=='1'
    bank[int(v['d'])] = frozenset(i for i in B if ceil(a-t*i)==r[i])
assert len(bank)==20 and not bank[d] and cover(bank.values(),B)==minimal
witness = {int(z['d']) for z in rows('Limits/certify/WitnessCheck.csv')
           if z['enough_slots']=='1' and int(z['margin'])>=0}
assert witness==S
assert frozenset().union(*(bank[i] for i in [771,774,776,785,877,887]))==B
print("Six lower certificates plus a separate witness. Both sets of seven responses checked.")

