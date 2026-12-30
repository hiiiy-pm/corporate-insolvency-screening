"""Use only the sorted supported index/count pairs for the computation. Other rows serve as checks.
Separate timing/certification of a constructive plan is outside this diagnostic.
"""
import sys
from pathlib import Path
import pandas as pd,numpy as np
out=Path(sys.argv[2])
read=lambda n:pd.read_csv(out/(n+'.csv'),dtype={'key':str})
y=read('Curves'); c=read('Cases').set_index('key')
v=read('Staff').set_index(['key','load'])
res=[]
def recover(idx,values):
 # Evaluate ceiling of linearly interpolated moves with integer numerators.
 t=np.arange(idx[-1]+1);loc=np.searchsorted(idx,t)
 end=idx[loc];lower=np.maximum(loc-1,0);start=idx[lower];width=end-start
 safe=np.maximum(1,width)
 est=values[lower]+((values[loc]-values[lower])*(t-start)+safe-1)//safe
 return t,est,end==t
for key,h in y.groupby('key'):
 a=c.loc[key];support=h[h.supported==1]
 t,r,ok=recover(support.j.to_numpy(),support.moves.to_numpy())
 assert np.array_equal(h.j.to_numpy(),t) and np.array_equal(h.moves.to_numpy(),r)
 def check(bset,g,label):
  bound=4*(r-a.D)+(g-4)*t
  req=np.minimum.accumulate(bound)
  ind=np.searchsorted(-req,-4*bset)
  fit=ind<len(t)
  ip=ind[fit]
  res.append(dict(pop=a['pop'],key=key,setting=label,gamma=g/4,n=len(bset),fits=int(fit.sum()),needs_new_plan=int(sum(~ok[ip])),extra=int(ip.sum())))
  return ind
 for g in [0,1,2,3,4,5,6,8,12]:
  k=check(np.array([a.b]),g,'base')[0]
  check(np.arange(a.M-a.D),g,'grid')
  s=v.loc[(key,g/4)]
  assert (k<len(t))==bool(s.exact_fit) and (k>=len(t) or k==s.x)
  if g==0:assert (not ok[k])==(a.supported>a.exact)
z=pd.DataFrame(res)
z.to_csv(out/'FromMenu.csv',index=False)
s=z.groupby(['pop','setting','gamma'],as_index=False)[['n','fits','needs_new_plan','extra']].sum()
s.to_csv(out/'MenuSummary.csv',index=False)
print(s[s['pop']=='history'].to_string(index=False))
print('checked points',len(y),len(y[y.supported==0]))
