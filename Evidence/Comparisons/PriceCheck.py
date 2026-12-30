"""Independent finite check of the approval-gap formula. Does not import the package."""
from itertools import product
from fractions import Fraction
import json
if not __debug__: raise RuntimeError("Run without -O")
n=pairs=missing=exposures=largest=0
for t in range(1,7):
 for steps in product(range(5),repeat=t):
  y=[t+sum(steps[i:]) for i in range(t+1)]
  n+=1
  # Solve all optimality inequalities directly for a nonnegative scalar price.
  p=[]
  for j in range(t+1):
   lo=max([Fraction(0)]+[Fraction(y[j]-y[k],k-j) for k in range(j+1,t+1)])
   hi=min([Fraction(max(y)+1)]+[Fraction(y[k]-y[j],j-k) for k in range(j)])
   if lo<=hi:p.append(j)
  assert 0 in p and t in p
  values={i:[] for i in range(t+1)}
  for b in range(1+y[0]):
   pairs+=1
   # Directly search integer authorizations, allowing a price plan at any earlier cap.
   i=next(x for x in range(t+1) if y[x]-x<=b)
   h=next(x for x in range(t+1) if any(j<=x and y[j]-x<=b for j in p))
   if i in p:assert i==h
   else:
    a=max(j for j in p if j<i);c=min(j for j in p if j>i)
    assert h-i==min(c-i,y[a]-b-i)
    values[i].append(h-i)
    exposures+=int(h>i);largest=max(largest,h-i)
  for i,arr in values.items():
   if i in p: continue
   missing+=1
   a=max(j for j in p if j<i);c=min(j for j in p if j>i)
   assert len(arr)==1+y[i-1]-y[i] and sum(v>0 for v in arr)==min(1+y[i-1]-y[i],y[a]-y[i])
   assert max(arr)==min(c-i,y[a]-y[i])
summary=dict(nonincreasing_sequences=n,capacity_tests=pairs,skipped_indices=missing,positive_premiums=exposures,maximum_premium=largest)
assert (n,pairs,missing,exposures,largest)==(19530,356445,60451,115963,4)
print(json.dumps(summary,sort_keys=True))
