"""Controlled export: aggregate counts only; never export identifiers or row masks."""
from pathlib import Path
from Retest import R,archived,loadbook
import pandas as pd,numpy as np
scope,issued=loadbook()
root=Path(__file__).resolve().parent
check=[];frames=[];diffs=[];pool={};audit=[]
for row in scope.itertuples():
 k=row.Date
 f=archived(k,row.Firms)
 path=next(R(i)/'data'/f'event_{k}.parquet' for i in (85,86,87) if (R(i)/'data'/f'event_{k}.parquet').exists())
 a=pd.read_parquet(path,columns=['sid','lead','stamp']).set_index('sid').reindex(f.index)
 assert a.stamp.eq(pd.Timestamp(row.Year,row.Month,10)).all() and a.lead.notna().all()
 ok=a.lead.gt(30)
 names=issued[issued.Date==k].set_index('Policy')
 ft=f[names.index].to_numpy(bool)
 assert (ft.sum(0)==row.K).all() and (ft[ok].sum(0)==names.Early).all()
 assert (ft[a.lead.gt(0)].sum(0)==names.Events).all() and (ft[f.cell.ge(2)].sum(0)==names.Moves).all()
 ids=f.Reopen & ~f.Closed
 for x,y in [('Reopen','Closed'),('OnePass','Closed'),('Reopen','OnePass'),('Floor','FloorClosed'),('Reopen','Minimum'),('Reopen','Overlay'),('Reopen','Fixed')]:
  ins=f[x]&~f[y];outs=f[y]&~f[x]
  diffs.append(dict(key=k,policy=x,against=y,ins=ins.sum(),outs=outs.sum(),gain=(ins&ok).sum(),lost=(outs&ok).sum(),move_diff=names.at[x,'Moves']-names.at[y,'Moves']))
 for policy in ['Minimum','Closed','Reopen','Admission']:
  mask=f[policy] if policy!='Admission' else ids
  h={d:int((mask&a.lead.gt(30+d)).sum())for d in sorted({d+j for d in [0,14,30,60] for j in [0,1,2,3,7]})}
  frames.append(dict(key=k,month=f'{row.Year}-{row.Month:02d}',policy=policy,n=int(mask.sum()),**{'d'+str(t):i for t,i in h.items()}))
 v=a[['stamp','lead']].copy()
 v['r']=f.Reopen;v['c']=f.Closed
 v['judgment']=v.stamp+pd.to_timedelta(v.lead,unit='D')
 audit.append(v[ok])
assert len(frames)==184*4
pd.DataFrame(frames).to_csv(root/'Tails.csv',index=False)
d=pd.DataFrame(diffs);d.to_csv(root/'Matched.csv',index=False)
print(d.groupby(['policy','against']).sum(numeric_only=True))
v=pd.concat(audit).reset_index().groupby(['sid','judgment'])[['r','c']].max()
print(len(v),v.sum())
