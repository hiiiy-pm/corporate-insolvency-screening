"""Independent checks of the submitted grouped data. Run with Python 3.12 and the submitted dependencies.
python audit.py "path/to/Replication Package" "path/to/disposable audit outputs"
Original code is not imported. All new scenarios are exploratory, selected after seeing earlier results.
"""
import sys, csv, json, hashlib
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np, pandas as pd
from fractions import Fraction
from bisect import bisect_left
if not __debug__:raise RuntimeError('enable assertions')
rp=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
e=rp/'Evidence'; d=e/'Comparisons'/'Data'
def dataset(n):
 a=raw[n]
 return [dict(zip(a['fields'],q)) for q in a['records']]
def read(name):
 return pd.read_csv(d/(name+'.csv'),dtype={'key':str},keep_default_na=False)
def save(name,obj):
 pd.DataFrame(obj).to_csv(out/(name+'.csv'),encoding='utf-8-sig',index=False)
raw=json.loads((e/'Original/Data/Research_Data.json').read_bytes())['datasets']
scope={str(x['Date']):x for x in dataset('Scope')}
base=read('Baseline').set_index('key'); assignments=read('Policies').set_index(['key','rule'])
outcomes=read('Outcomes').set_index(['key','rule','ordering'])
assert len(scope)==184 and len(base)==198 and base.index.is_unique and assignments.index.is_unique and outcomes.index.is_unique
assert len(assignments)==1188 and len(outcomes)==3396
# Build sorted gains independently. An unrestricted exchange pairs the lowest departing and highest entering grade.
cells=defaultdict(lambda:[Counter() for _ in range(4)])
for x in dataset('PrimaryGroups'):
 for s in x['Terms'].split():
  grade,count=map(int,s[1:].split('/')[:2]); cells[str(x['Date'])][int(x['Cell'])][grade]+=count
for src in ['TargetGrades','IntakeScores']:
 for x in dataset(src):
  band=int(x['band'])
  cells[str(x['Date'])][band if int(x['old']) else 3-band][int(x['s'])]+=int(x['Count'])
for x in csv.DictReader((e/'Bilateral/IntakeGrades.csv').open(encoding='utf-8-sig')):
 cells[x['key']][int(x['cell'])][int(x['s'])]+=int(x['count'])
assert set(cells)==set(base.index)
from Profiles import prefix,exact_data,supported,curves
cases=[];capacity=[];cross=[];bind=[];neighborhood=[];shared=[];front=[]
for key,v in base.iterrows():
 D=int(v.D);M=int(v.M);H=int(v.H);b=int(v.b);K,n,g,value,make=exact_data(cells[key]);tag=v['pop']
 assert K==v.K and b==9*(H-D)//10
 u=scope.get(key,{});stamp=outcomes.loc[(key,'Keep','input'),'stamp']
 if tag=='history':
  assert (u['K'],u['D'],u['M'],u['G'],u['Firms'])==(K,D,M,H,n)
  assert stamp==f"{u['Year']}-{u['Month']:02d}-10"
 info=dict(pop=tag,key=key,cohort=u.get('Sample',key),date=stamp,year=int(stamp[:4]),month=int(stamp[5:7]),K=K,n=n,D=D,M=M,H=H,b=b)
 y=make(D,g,M);P,need=curves(D,y)
 assert y[-1]==v.R
 isup=np.isin(np.arange(len(y)),P)
 front.extend(dict(pop=tag,key=key,j=t,moves=int(score),supported=int(isup[t])) for t,score in enumerate(y))
 x,a,c=(int(i) for i in need(b))
 assert (v.keep,v.exact,v.amended,v.price)==(max(0,M-D-b),x,a,c)
 j=min((int(w) for w in P if w<=a and y[w]-D-a<=b),key=lambda w:(y[w],w))
 assert max(j,int(y[j])-D-b)==a
 for mode,p,m,t in [('Amended',j,y[j],a),('Exact',x,y[x],x),('Supported',c,y[c],c),('Keep',0,M,max(0,M-D-b))]:
  pol=assignments.loc[(key,mode)]
  assert (pol['profile_cap'],pol['moves'],pol['extra'],pol['revisions'],pol['gain'])==(D+p,m,t,m-D-t,value(D+p,m))
  assert value(D+p,m)>=g
 o=outcomes.loc[(key,'Amended','input')];z=outcomes.loc[(key,'Exact','input')]
 assert z['warnings']-o['warnings']==o['lost_x']-o['gained_x']
 cases.append(dict(**info,keep=v.keep,exact=x,amended=a,supported=c,gap=a-x,exact_moves=y[x],amend_moves=y[j],added_moves=y[x]-y[j],added_revisions=y[x]-y[j]+a-x,swap=o['vs_exact'],warning_diff=z['warnings']-o['warnings'],keep_warn=outcomes.loc[(key,'Keep','input'),'warnings'],exact_warn=z['warnings'],amend_warn=o['warnings'],mat_warn=outcomes.loc[(key,'Matched','input'),'warnings'],amount_cut_cap_from=x if x<a else '',through=a-1 if x<a else '',pts=len(y),skip=len(y)-len(P)))
 # Capacity envelopes and a local repair comparator with an authorization probe budget of 1, 2 or 5.
 for kind,budgets in [('beta',np.arange(101)*(H-D)//100),('integers',np.arange(M-D))]:
  xx,aa,cc=need(budgets);gap=aa-xx
  if kind=='beta':
   for pct,b0 in enumerate(budgets):
    capacity.append(dict(pop=tag,key=key,date=stamp,pct=pct,b=b0,keep=max(M-D-b0,0),exact=xx[pct],amended=aa[pct],price=cc[pct],gap=gap[pct]))
  for steps in [0,1,2,5]:
   # Start at Amended. Check one fewer approval with free reselection, descend until infeasible or limit.
   q=aa.copy(); active=q>0; probes=0
   for _ in range(steps):
    ix=np.flatnonzero(active)
    probes+=len(ix); nxt=q[ix]-1
    good=y[nxt]-D-nxt<=budgets[ix]
    active[ix[~good]]=False;q[ix[good]]-=1;active[q==0]=False
   assert np.array_equal(q-xx,np.maximum(gap-steps,0))
   bind.append(dict(pop=tag,key=key,grid=kind,limit=steps,pairs=len(q),probes=probes,affected=int(sum(q>xx)),excess=int(sum(q-xx)),worst=int(max(q-xx,default=0))))
 for delta in [0,1,2,5,10,20]:
  bs=np.arange(max(0,b-delta),b+delta+1)
  i1,i2,_=need(bs);gaps=i2-i1
  neighborhood.append(dict(pop=tag,key=key,delta=delta,low=int(min(gaps)),high=int(max(gaps)),central=a-x,avg=float(np.mean(gaps)),stays_same_cap=int(max(i1)<min(i2))))
 # For equal-time staff, additional authorization on a fixed plan frees no processing time.
 for f in [0,1,2,3,4,5,6,8,12]:
  # gamma=f/4. For gamma<=1 choose the greatest permitted index at each extra budget x.
  step=np.arange(len(y));last=np.maximum.accumulate(np.where(np.isin(step,P),step,0))
  if f<=4:
   der=4*(y-D)+(f-4)*step;dam=4*(y[last]-D)+(f-4)*step
   xx=np.flatnonzero(der<=4*b);aa=np.flatnonzero(dam<=4*b)
  else:
   der=4*(y-D)+(f-4)*step
   xx=np.flatnonzero(der<=4*b);aa=P[der[P]<=4*b]
  lost=int(len(xx)>0 and not len(aa))
  shared.append(dict(pop=tag,key=key,load=f/4,exact_fit=int(len(xx)>0),amended_fit=int(len(aa)>0),only_exact=lost,x=xx[0] if len(xx) else None,amended=aa[0] if len(aa) else None,gap=(aa[0]-xx[0]) if len(aa) else None))
 # A common score floor: maximize Keep at M and raise both alternatives to that same level.
 gm=value(D,M)
 y2=make(D,gm,M);p2,need2=curves(D,y2)
 for mode,decision in [('standard',need),('matched',need2)]:
  for form,bb in [('main',b),('slots',K//5)]:
   x1,a1,c1=map(int,decision(bb))
   cross.append(dict(**info,target=mode,capacity=form,exact=x1,amended=a1,price=c1,gap=a1-x1))
   if mode=='matched' and form=='main':assert x1==assignments.loc[(key,'Matched'),'extra']
for file,rows in [('Curves',front),('Cases',cases),('Capacity',capacity),('LocalRepair',bind),('Staff',shared),('SameFloor',cross),('Sensitivity',neighborhood)]:
 save(file,rows)
new=pd.DataFrame(capacity).sort_values(['key','pct'])
test=read('Grid').sort_values(['key','pct'])
for col in ['key','pct','b','keep','exact','amended','price']:assert np.array_equal(new[col].to_numpy(),test[col].to_numpy()),col
assert len(new)==19998
print('Confirmed',len(new),'benchmark combinations and',len(cases),'profiles')
for tag in ['history','vintage']:
 a=pd.DataFrame(cases);a=a[a['pop']==tag]
 print(tag,a[['K','n','keep','exact','amended','gap','added_moves','added_revisions','swap','warning_diff','pts','skip']].sum().to_dict())
 t=pd.DataFrame(cross);t=t[t['pop']==tag].copy();t['affected']=t.gap>0
 print(t.groupby(['target','capacity'])[['exact','amended','price','gap','affected']].sum())
 t=pd.DataFrame(bind);t=t[t['pop']==tag]
 print(t.groupby(['grid','limit']).agg({'pairs':'sum','probes':'sum','affected':'sum','excess':'sum','worst':'max'}))

