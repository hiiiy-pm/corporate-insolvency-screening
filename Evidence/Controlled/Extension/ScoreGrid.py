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
rows=[]
for panel in sorted(z.glob('P*.parquet')):
 key=panel.stem[1:];typ,group=key.split('_')
 F=pd.read_parquet(panel);te=pd.read_parquet(z/f'X{key}.parquet')
 assert len(F)==len(te) and set(F.index)==set(te.sid)
 stamp=te.stamp.iloc[0];end=stamp+(pd.DateOffset(months=6)if typ=='A'else pd.Timedelta(days=60));pub=stamp+(pd.DateOffset(months=8) if typ=='A' else pd.Timedelta(days=77))
 assert pub<=pd.Timestamp('2026-12-28')
 frame=mat[mat.j.gt(stamp)&mat.j.le(end)&mat.pub.le(pub)]
 first=frame.groupby('sid').j.min()
 lead=(first.reindex(F.index)-stamp).dt.days.fillna(0).to_numpy(int)

 for pct in [5,10,15]:
  more=z.parent/'flex'/f'F{pct}_{key}'
  if len(te)==1:
   for tier in range(3):
    for price in [0,1,2]:
     rows.append(dict(screen=key,pct=pct,k=1,tier=tier,d=0,price=price,rate=0,cap=0,minimum=0,changed=0,outside=0,closed_moves=0,reopen_moves=0,closed=int(lead[0]>30),reopen=int(lead[0]>30),gain=0,lost=0,batch_loss=0))
   continue
  ls=pd.read_parquet(more.with_suffix('.parquet'))
  assert set(ls.index)==set(F.index)
  y=pd.Series(lead,index=F.index).reindex(ls.index).to_numpy()
  for ri in pd.read_csv(more.with_suffix('.csv')).itertuples(index=False):
   code=str(ri.tier)+str(ri.price)
   b=ls['C'+code].to_numpy();r=ls['R'+code].to_numpy()
   assert (r&~b).sum()==ri.changed
   rows.append(dict(**ri._asdict(),closed=(b&(y>30)).sum(),reopen=(r&(y>30)).sum(),gain=(r&~b&(y>30)).sum(),lost=(b&~r&(y>30)).sum(),batch_loss=(r&(y==31)).sum()*int(ri.changed>0)))
df=pd.DataFrame(rows);assert len(df)==324
df.to_csv(out/'LaterFlex.csv',index=False)
df['diff']=df.reopen_moves-df.closed_moves;df['test']=df.screen.str[0]
h=df.groupby(['test','pct','tier','price'])[['changed','k','closed','reopen','diff','gain','lost','batch_loss']].sum()
print(h.to_string());print(df.query('gain>0 or lost>0').to_string(index=False))
