"""Link first eligible rulings twice, only after verification of the allocation lock."""
from pathlib import Path
import numpy as np,pandas as pd,json,hashlib,duckdb,os
from batch import w,groups
from Prepare import shards
from Decide import z,digest
from Alternate import balance
import Screening as alg
out=Path(__file__).resolve().parents[2]/'Extension'
check=json.loads((z/'SealMonth.json').read_bytes())
assert len(check['files'])==61
for key,h in check['files'].items():assert digest(z/key)==h
late=set().union(*[set(pd.read_parquet(w/f'run2026_{grp}_1.parquet',columns=[]).index)for grp in groups])
monthroot=Path(os.environ.get('MONTHLY_PANELS', w/'panels_month'))
monthly=set().union(*[set(pd.read_parquet(p,columns=[]).index)for p in monthroot.glob('P*.parquet')])
assert len(monthly)==22865 and len(late)==89852
fn=shards('court')+[str(w/'court.parquet')]
db=duckdb.connect()
db.execute("SET threads=2")
union=' union all '.join("select sid::bigint sid,judge::date j,pub::date p,nature,corp from read_parquet(?) where pub::date>=date '2026-04-27' and pub::date<=date '2026-12-28'"for _ in fn)
mat=db.execute("select sid,j,min(p) pub from ("+union+") where j<=p and corp and nature in (?,?) group by 1,2",[*fn,"Jugement d'ouverture de liquidation judiciaire","Jugement d'ouverture d'une procédure de redressement judiciaire"]).df()
tabs=[];pairs=[];checks=[];sub=[];tails=[]
for panel in sorted(z.glob('P*.parquet')):
 key=panel.stem[1:];typ,group=key.split('_')
 F=pd.read_parquet(panel);te=pd.read_parquet(z/f'X{key}.parquet')
 assert len(F)==len(te) and set(F.index)==set(te.sid)
 stamp=te.stamp.iloc[0];end=stamp+(pd.DateOffset(months=6)if typ=='A'else pd.Timedelta(days=60));pub=stamp+(pd.DateOffset(months=8) if typ=='A' else pd.Timedelta(days=77))
 assert pub<=pd.Timestamp('2026-12-28')
 frame=mat[mat.j.gt(stamp)&mat.j.le(end)&mat.pub.le(pub)]
 first=frame.groupby('sid').j.min()
 lead=(first.reindex(F.index)-stamp).dt.days.fillna(0).to_numpy(int)
 targets=te[['sid']];db.register('xxx',targets)
 # Second linkage directly against each shard with no precomputed weekly bins.
 raw=db.execute('select sid,min(j) judge from ('+union+') semi join xxx using(sid) where j>? and j<=? and j<=p and p<=? and corp and nature in (?,?) group by sid',[*fn,stamp,end,pub,"Jugement d'ouverture de liquidation judiciaire","Jugement d'ouverture d'une procédure de redressement judiciaire"]).df()
 db.unregister('xxx')
 assert np.array_equal(lead,(raw.set_index('sid').judge.reindex(F.index)-stamp).dt.days.fillna(0).to_numpy(int))
 assert not monthly.intersection(F.index)
 if typ=='O':assert not late.intersection(F.index)
 info=json.loads((z/f'L{key}.json').read_bytes())
 tick=0
 if len(te)>1:
  gr=json.loads((z/f'G{key}.json').read_bytes())
  try:check1=alg.grade_witness(gr)
  except AssertionError:
   for tick in (1,5,10,20,30,40):
    try:check1=balance(gr,tick);break
    except AssertionError:pass
   else:raise
 info.update(overlapOct=len(late.intersection(F.index)),overlapMonth=len(monthly.intersection(F.index)),balance=tick)
 checks.append(info)
 outside=~F.iloc[:,:24].any(axis=1).to_numpy()
 for setname,valid in [('all',np.ones(len(F),bool)),('other',~F.index.isin(late))]:
  w30=(lead>30)&valid
  for policy in F.columns[:30]:
   sel=F[policy].to_numpy()&valid; term=(F.cell.to_numpy()>=2)
   sub.append(dict(test=typ,group=group,sample=setname,policy=policy,n=valid.sum(),k=sel.sum(),moves=(sel&term).sum(),events=((lead>0)&valid).sum(),available=w30.sum(),outside_events=(outside&w30).sum(),hit=(sel&w30).sum(),covered=(sel&(lead>0)).sum(),edge=(sel&(lead==31)).sum()))
 for name,base in [('Reopen','Closed'),('OnePass','Closed'),('Reopen','OnePass'),('Reopen','Minimum'),('Greedy','Minimum'),('Floor','FloorClosed')]:
  a,b=F[name].to_numpy(bool),F[base].to_numpy(bool);win=a&~b;defeat=b&~a
  pairs.append(dict(test=typ,group=group,policy=name,base=base,swaps=win.sum(),gain=(win&(lead>30)).sum(),loss=(defeat&(lead>30)).sum(),batch=int((a&(lead==31)).sum())*int(win.any()),new=(win&(lead==31)).sum()))
 for pol in ['Reopen','Closed','Minimum','OnePass']:
  tails.append(dict(key=key,policy=pol,**{'d'+str(j):int((F[pol].to_numpy()&(lead>30+j)).sum())for j in [0,1,2,3,7,14,30]}))
for name,v in [('Later',sub),('LaterPairs',pairs),('LaterChecks',checks),('LaterTails',tails)]:pd.DataFrame(v).to_csv(out/(name+'.csv'),index=False)
for file,tag in [('MonthlyFlow.csv','LaterFlow.csv'),('SealMonth.json','Lock.json')]:
 (out/tag).write_bytes((z/file).read_bytes())
print(pd.DataFrame(sub).query("policy in ['Reopen','Closed','Minimum','Greedy','OnePass']").groupby(['test','sample','policy']).sum(numeric_only=True))
print(pd.DataFrame(pairs).groupby(['test','policy','base']).sum(numeric_only=True))
print('counts',pd.DataFrame(checks)[['group','test','balance','overlapOct']])
