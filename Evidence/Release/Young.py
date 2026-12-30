"""Reuse certified earlier-substitution ideals over all 243 Y budgets.
All bounds and gains use integers. Wall-clock measurements are separated from the grouped replay.
"""
import sys,json,csv,heapq,time
from pathlib import Path
import pandas as pd
root=Path(__file__).resolve().parent;out=root/'tables'
def save(n,r):pd.DataFrame(r).to_csv(out/(n+'.csv'),index=False)
packet=json.loads((root/'Seeds.json').read_bytes())
goal=packet['goal']
v=json.loads((root.parent/'Original/Data/Research_Data.json').read_bytes())['datasets']['Envelope']
ev=[dict(zip(v['fields'],t)) for t in v['records']]
assert len(ev)==243 and len(packet['profiles'])==42
from fractions import Fraction as F
from math import ceil
lines=[(F(t['intercept']),F(t['slope'])) for t in packet['profiles']]
for row in ev:
 assert max([1010]+[ceil(a-row['approval_cap']*s) for a,s in lines])==row['lower_moves']
cells=[]
for side in packet['blocks']:
 a=[];last=0
 for end,parts in side:
  assert end>=last
  for weight,multiplicity in parts:a.extend([weight]*multiplicity)
  assert len(a)==end or end==side[-1][0]
  last=end
 order=sorted(range(len(a)),key=lambda i:-a[i])[:1161]
 cells.append((a,order))
def gain(c,r,d):
 h=r-d
 if h>len(c['cuts'][0]):return None
 total=0
 for (a,order),bounds in zip(cells,c['cuts']):
  pool=[];used=set();i=0
  for cap in (bounds[-h:] if h else []):
   while i<cap:
    heapq.heappush(pool,(-a[i],i));i+=1
   val,pos=heapq.heappop(pool);used.add(pos);total-=val
  j=0
  for i in order:
   if i in used:continue
   total+=a[i];j+=1
   if j==d:break
  assert j==d and len(used)==h
 return total
def run():
 rows=[];trace=[];times=[]
 for z in ev:
  d=z['approval_cap'];low=z['lower_moves'];upper=z['feasible_moves']
  assert 1010<=low<=upper
  t=time.perf_counter_ns()
  seeds=sorted(packet['profiles'],key=lambda q:(abs(q['cap']-d),q['cap']))
  best=upper;cnt=0;profile=0;slack='';calls=0
  for seed in seeds:
   if best==low:break
   cnt+=1
   for r in range(low,best):
    calls+=1
    score=gain(seed,r,d)
    if score is None:break
    if score>=goal:
     best=r;profile=seed['cap'];slack=score-goal
     break
   trace.append(dict(d=d,seed=seed['cap'],index=cnt,calls=calls,best=best,lower=low))
  times.append(dict(d=d,n=cnt,calls=calls,ns=time.perf_counter_ns()-t))
  rows.append(dict(d=d,lower=low,before=upper,after=best,closed=int(low==best),calls=calls,profiles=cnt,witness=profile,slack=slack))
  if d%25==0:print(d,best-low,calls,flush=True)
 return rows,trace,times
def summary():
 y=pd.read_csv(out/'Young.csv');tr=pd.read_csv(out/'YoungSteps.csv')
 assert (y['after']<=y.before).all() and (y['after']>=y.lower).all()
 # Carry over any improved feasible plan to looser caps.
 profiles=[];answers=[]
 for f in [0,1,3,5,10,20,42]:
  hi=y.before.copy()
  newest=tr[tr['index']<=f].groupby('d').best.min()
  hi=pd.Series([int(newest.get(g.d,g.before)) for g in y.itertuples()]).cummin()
  assert (hi>=y.lower).all()
  widths=[]
  for b in range(394):
   lower=int(y.d[y.lower-y.d<=b].min());upper=int(y.d[hi-y.d<=b].min())
   widths.append(upper-lower)
   answers.append(dict(profiles=f,b=b,low=lower,high=upper,width=upper-lower))
  assert sum(widths)==int((hi-y.lower).sum())
  profiles.append(dict(limit=f,closed=int(sum(hi==y.lower)),improved=int(sum(hi<y.before)),maxmove=int((hi-y.lower).max()),area=sum(widths),exact=sum(v==0 for v in widths),one=sum(v<=1 for v in widths),maxapproval=max(widths)))
  if f==42:y['propagated']=hi
 save('YoungSummary',profiles);save('YoungInverse',answers)
 print(pd.DataFrame(profiles).to_string(index=False))
 print('direct',y.closed.sum(),'remaining',y.d[y.propagated>y.lower].to_list()[:38])
 print('max time',pd.read_csv(root/'YoungTimes.csv').ns.max()/1e6)
if __name__=='__main__':
 rows,tr,times=run()
 save('Young',rows);save('YoungSteps',tr)
 if '--measure' in sys.argv:pd.DataFrame(times).to_csv(root/'YoungTimes.csv',index=False)
 summary()


