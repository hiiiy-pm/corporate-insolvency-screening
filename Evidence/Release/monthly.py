"""Post hoc resource-only check. MonthlyCounts.csv is an identifier-free cell by candidate-grade aggregate.
Use extract.py with the 18 original prediction panels for optional verification of its provenance.
"""
import sys
from pathlib import Path
from collections import Counter
import numpy as np, pandas as pd
src=Path(__file__).parent
rp,out=map(Path,sys.argv[1:])
from Profiles import exact_data,curves
gs=pd.read_csv(src/'MonthlyCounts.csv')
records=[];caps=[];full=[]
for v in pd.read_csv(rp/'Evidence/Update/MonthlyDecisions.csv').itertuples():
 q=[Counter() for j in range(4)]
 for t in gs[(gs.month==v.month)&(gs.group==v.group)].itertuples():q[t.cell][t.score]+=t.count
 K,n,goal,f,make=exact_data(q)
 inc=sum(c*s for z in q[:2] for s,c in z.items())
 assert (K,n,goal)==(v.k,v.n,v.target-inc), (v.group,v.month,goal,v.target-inc)
 D=v.d;M=v.rmin;H=v.g
 y=make(D,goal,M);P,need=curves(D,y)
 info=dict(date=f'2026-{v.month:02d}-10',group=v.group,n=n,K=K,D=D,M=M,H=H,R=int(y[-1]),points=len(y),supported_points=len(P))
 assert H>=M
 for pct in range(101):
  b=(H-D)*pct//100
  x,aa,su=map(int,need(b));w=dict(**info,pct=pct,b=b,keep=max(0,M-D-b),supported=su,amended=aa,exact=x,gap=aa-x)
  caps.append(w)
  if pct==90:records.append(w)
 for b in range(M-D):
  x,aa,su=map(int,need(b))
  full.append(dict(**info,b=b,amended=aa,exact=x,gap=aa-x))
assert len(records)==18 and sum(t['n'] for t in records)==22865
def write(n,rows):
 z=pd.DataFrame(rows);z.to_csv(out/(n+'.csv'),index=False);return z
res=write('Monthly90',records)
print(res.to_string(index=False))
print(res[['n','K','keep','supported','amended','exact','gap']].sum())
grid=write('MonthlyGrid',caps).groupby('pct').gap.sum()
print(grid[grid>0].to_dict())
i=write('MonthlyAll',full).gap
print('every b',len(i),int((i>0).sum()),i.max(),i.sum())
