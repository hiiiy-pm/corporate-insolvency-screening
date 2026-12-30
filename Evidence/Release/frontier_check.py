"""Independent decision-region test. Run after audit.py, with identical arguments.
For all 198 screens, compute minimum workload from the original per-budget plans and
prefix-minimize over the authorized increases. Compare to a derived expression and then reverse the counting direction.
"""
import sys,csv,json
from pathlib import Path
from collections import Counter
import pandas as pd,numpy as np
p=Path(sys.argv[2]);rd=lambda n:pd.read_csv(p/(n+'.csv'),dtype={'key':str})
h=rd('Cases').set_index('key');iv=rd('Curves');rows=[]
for key,f in iv.groupby('key'):
 u=h.loc[key]; y=f.moves.to_numpy(); j=f.j.to_numpy(); sup=f.supported.to_numpy().astype(bool)
 assert np.array_equal(j,np.arange(len(y))) and sup[0] and sup[-1]
 T=len(y)-1; D=int(u.D);M=int(u.M);K=int(u.K)
 last=np.maximum.accumulate(np.where(sup,j,0))
 # Direct vertical count of exceptional ceilings for each additional approval limit.
 for c in [0,1,2,3,4,5,6,8,12]:
  # units = quarter revision, c/4=gamma. A plan chosen at i<=x can be implemented with x approvals.
  # For each exact expenditure x, minimize over origins j<=x, then over the allowed expenditures x<=q.
  lo_all=np.minimum.accumulate(y)
  lo_price=np.minimum.accumulate(np.where(sup,y,K+1))
  free=np.minimum.accumulate(4*(lo_all-D)+(c-4)*j)
  price=np.minimum.accumulate(4*(lo_price-D)+(c-4)*j)
  assert np.all(free<=price) and free[-1]==price[-1]
  avail_lo=(free+3)//4;avail_hi=(price+3)//4
  w=avail_hi-avail_lo
  if c<=4:assert np.array_equal(w,y[last]-y)
  b=np.arange(avail_lo[-1],M-D)
  x=np.searchsorted(-free,-4*b);a=np.searchsorted(-price,-4*b)
  assert np.all(a>=x) and int((a-x).sum())==int(w.sum())
  # The price-only restriction affects values, not release when the extra quota is nonbinding.
  assert np.min((4*(y-D)+(c-4)*j)[sup])==np.min(4*(y-D)+(c-4)*j)
  # At the 90% benchmark, independently count the approval ceilings at which only unrestricted selection releases.
  delta=np.sum((avail_lo<=u.b)&(u.b<avail_hi))
  if c==0:assert int(delta)==int(u.gap)
  rows.append(dict(pop=u['pop'],key=key,load=c/4,range_b=len(b),n_pairs=int(len(b)*T),area=int(w.sum()),max_qwidth=int(w.max()),q_affected=int((w>0).sum()),b_affected=int((a>x).sum()),max_premium=int(max(a-x,default=0)),gap90=int(delta),feasible90=int(4*u.b>=free[-1])))
rows=pd.DataFrame(rows);rows.to_csv(p/'FeasibleArea.csv',index=False)
s=rows.groupby(['pop','load'],as_index=False).agg(n=('key','size'),range_b=('range_b','sum'),area=('area','sum'),q_affected=('q_affected','sum'),b_affected=('b_affected','sum'),max_premium=('max_premium','max'),gap90=('gap90','sum'),fit90=('feasible90','sum'))
s.to_csv(p/'AreaSummary.csv',index=False)
print(s.to_string(index=False))
# Test all fixed hard q against the strongest single screen and simultaneous arrival interpretations.
x=h[h['pop']=='history']
u=rd('HardCaps');print('Maximum change by uniform cap',u.groupby('unit').added.max().to_dict())
assert int(x.gap.sum())==int(u[u.unit=='day'].added.sum())==int(u[u.unit=='screen'].added.sum())
v=rd('PriorOnly')
assert (v.fit_x-v.fit_a==v.added).all()
assert len(v)==(164+14)*20 and not v.duplicated(['pct','quantile','key']).any()
print('prior-only quantile diagnostics',len(v))
print('sensitivity',rd('MarginStress').to_string(index=False))
