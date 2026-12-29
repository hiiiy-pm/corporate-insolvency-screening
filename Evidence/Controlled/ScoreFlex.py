"""Retrospective scoring only, after Flex.py. The main monthly lock is unchanged."""
from pathlib import Path
import json,hashlib
import numpy as np,pandas as pd
from Retest import getcases,events
from batch import groups
root=Path(__file__).resolve().parent
f=root/'flex'
z=root/'panels_month'
lock=json.loads((z/'SealMonth.json').read_bytes())
assert all(hashlib.sha256((z/p).read_bytes()).hexdigest()==h for p,h in lock['files'].items())
court=getcases(True)
rows=[];inward=set();outward=set()
for m in (8,9,10):
 for g in groups:
  key=f'{m}_{g}';ref=pd.read_parquet(z/f'P{key}.parquet')
  lead,_=events(ref,pd.Timestamp(2026,m,10),court,60,77)
  hit=lead.gt(30)
  for pct in (5,10,15):
   stem=f/f'F{pct}_{key}'
   ls=pd.read_parquet(stem.with_suffix('.parquet'))
   assert ls.index.equals(ref.index)
   tab=pd.read_csv(stem.with_suffix('.csv'))
   for row in tab.itertuples(index=False):
    code=str(row.tier)+str(row.price)
    a=ls['C'+code];b=ls['R'+code]
    assert a.sum()==b.sum()==row.k and (b&~a).sum()==row.changed
    if pct==10 and code=='01':assert a.equals(ref.Closed) and b.equals(ref.Reopen)
    inward.update(ref.index[hit&b&~a].tolist())
    outward.update(ref.index[hit&a&~b].tolist())
    rows.append(dict(**row._asdict(),closed=(a&hit).sum(),reopen=(b&hit).sum(),gain=(hit&b&~a).sum(),lost=(hit&a&~b).sum(),batch_loss=int(row.changed>0)*(b&lead.eq(31)).sum()))
df=pd.DataFrame(rows)
assert len(df)==486 and (df.closed+df.gain-df.lost==df.reopen).all()
df.to_csv(root/'Flex.csv',index=False)
q=df.groupby(['pct','tier','price'])[['k','d','changed','outside','closed_moves','reopen_moves','closed','reopen','gain','lost','batch_loss']].sum()
print(q.to_string())
print('distinct settings',df.drop_duplicates(['screen','pct','d','rate']).shape[0])
print('Distinct timely gains and losses across scenarios',len(inward),len(outward))
