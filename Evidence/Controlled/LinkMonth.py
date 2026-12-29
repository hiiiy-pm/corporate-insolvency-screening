"""Link only locked monthly screens. A second query reads the source shards independently."""
import json,pandas as pd,numpy as np,duckdb,sys
from pathlib import Path
import Screening as alg
from Decide import z,digest
from batch import groups,w
from Prepare import shards
from Retest import events,getcases
from Alternate import balance
seal=json.loads((z/'SealMonth.json').read_bytes())
assert all(digest(z/p)==d for p,d in seal['files'].items())
df=getcases(True)
tabs=[];pairs=[];flow=[];codes=[]
db=duckdb.connect()
db.execute("set threads=2")
for month in (8,9,10):
 t=pd.Timestamp(2026,month,10)
 pub=t+pd.Timedelta(days=77)
 q=df[df.pub<=pub]
 fs={g:pd.read_parquet(z/f'P{month}_{g}.parquet')for g in groups}
 keys=pd.concat(fs.values()).reset_index()[['sid']]
 db.register('keys_in',keys)
 audit=db.execute("""select sid,min(judge::date) as judgment from read_parquet(?,union_by_name=true) semi join keys_in using(sid)
 where corp and nature in (?,?) and judge<=pub and judge>? and judge<=? and pub<=? group by sid""",[shards('court')+[str(w/'court.parquet')],"Jugement d'ouverture de liquidation judiciaire","Jugement d'ouverture d'une procédure de redressement judiciaire",t,t+pd.Timedelta(days=60),pub]).df().set_index('sid')
 db.unregister('keys_in')
 for g,f in fs.items():
  meta=json.loads((z/f'L{month}_{g}.json').read_bytes());s=f.cell>=2
  levels=[tuple(a)for a in json.loads((z/f'G{month}_{g}.json').read_bytes())]
  tick=0
  try:check=alg.grade_witness(levels)
  except AssertionError:
   for tick in (1,5,10,20,30,40):
    try:check=balance(levels,tick);break
    except AssertionError:pass
   else:raise RuntimeError('No witness')
  for v,inc,n in levels:codes.append(dict(month=month,group=g,value=v,incumbent=inc,n=n))
  meta.update(tick=tick,loss=float(check[3]))
  flow.append(meta)
  L,_=events(f,t,q,60,77)
  assert np.array_equal((audit.judgment.reindex(f.index)-t).dt.days.fillna(0).to_numpy(),L.to_numpy())
  L60=events(f,t,q,60,60)[0];a=L.gt(30);anycase=L.gt(0);h=L.gt(31)
  outside=~f.iloc[:,:24].any(axis=1)
  for p in f.columns[:30]:
   y=f[p]
   tabs.append(dict(month=month,group=g,policy=p,n=len(f),k=int(y.sum()),moves=(y&s).sum(),outside=(y&outside).sum(),events=anycase.sum(),opportunities=a.sum(),at60=L60.gt(30).sum(),outside_opp=(outside&a).sum(),hits=(y&a).sum(),hits60=(y&L60.gt(30)).sum(),covered=(y&anycase).sum(),at31=(y&L.eq(31)).sum()))
  for p,b in [('Reopen',name)for name in ['Closed','Minimum','OnePass','Greedy','Floor','FloorClosed']]+[('Floor','FloorClosed'),('OnePass','Closed')]:
   y=f[p];k=f[b];plus=y&~k;minus=k&~y
   pairs.append(dict(month=month,group=g,policy=p,against=b,ins=plus.sum(),outs=minus.sum(),gain=(plus&a).sum(),lost=(minus&a).sum(),newmoves=(y&s).sum()-(k&s).sum(),at31=(y&L.eq(31)).sum(),batch_loss=int(plus.any())*(y&L.eq(31)).sum(),admit_loss=(plus&L.eq(31)).sum(),new_any=(plus&anycase).sum(),drop_any=(minus&anycase).sum()))
db.close()
for name,values in [('MonthlyScores',tabs),('MonthlyDecisions',flow),('MonthlyPairs',pairs),('MonthlyGrades',codes)]:
 pd.DataFrame(values).to_csv(z/f'{name}.csv',index=False)
d=pd.DataFrame(tabs);p=pd.DataFrame(pairs)
print(d[d.policy=='Reopen'].groupby('month').sum(numeric_only=True).to_string())
print(d.groupby('policy').sum(numeric_only=True).loc[['Closed','Reopen','Minimum','Greedy','Floor','FloorClosed','OnePass']].to_string())
print(d.groupby('policy').hits.sum().value_counts().to_dict())
print(p.groupby(['policy','against']).sum(numeric_only=True).to_string())
print(pd.DataFrame(flow).query('tick!=0').to_string(index=False))
print(p[(p.policy=='Reopen')&(p.against=='Closed') & (p.ins>0)].to_string(index=False))