"""Try an alternative tied first-stage list. No event is read until decisions are fixed."""
from Retest import R,loadbook,archived
from pathlib import Path
import pandas as pd,numpy as np
from Screening import entry_oracle
from threadpoolctl import threadpool_limits
root=Path(__file__).resolve().parent
def compare(row):
 k=row.Date
 masks=archived(k,row.Firms)
 inp=next(R(i)/'data'/f'inputs_{k}.parquet' for i in range(83,88) if (R(i)/'data'/f'inputs_{k}.parquet').exists())
 f=pd.read_parquet(inp,columns=['sid','s','cell']).reset_index(drop=True)
 assert np.array_equal(masks.index,f.sid) and np.array_equal(masks.cell,f.cell)
 ab=pd.read_parquet(R(87)/'data'/f'bounds_{k}.parquet')
 inside=masks.iloc[:,2:26].any(axis=1).to_numpy(bool)
 c=masks.Closed.to_numpy(bool);r=masks.Reopen.to_numpy(bool);m=masks.Minimum.to_numpy(bool)
 assert inside.sum()==row.Union and not(c&~inside).any() and len(ab)==len(c)
 cell=f.cell.to_numpy();s=f.s.to_numpy();moving=cell>=2
 v=np.where(m,ab.High,ab.Low);a=v-row.Rate*moving
 excess=int(s[c].sum()-row.Target)
 both=[int((~c&(cell==0)).sum()),int((c&(cell==3)).sum())]
 assert excess>=0 and max(both)<=row.D
 # For each value and quota cell, the lowest selected grade is easiest to remove.
 # Check replacements in panel order. Keep moves, value and all constraints.
 records=dict(screen=k,positive=int(a[c].sum()>a[m].sum()),found=0,first_swaps=0,final_swaps=0,old_entries=int((r&~c).sum()),alt_entries=int((r&~c).sum()),old_out=int((r&~inside).sum()),alt_out=int((r&~inside).sum()),base_gain=0,alt_gain=0,delta_closed=0,delta_reopen=0,warning_swaps=0,repeat_changes=0)
 lookup={}
 for j in np.flatnonzero(c):
  key=(int(v[j]),int(cell[j]))
  if key not in lookup or s[lookup[key]]>s[j]:lookup[key]=j
 alt=None
 for j in np.flatnonzero(inside&~c):
  h=int(cell[j])
  for g in range(2*(h//2),2*(h//2)+2):
   i=lookup.get((int(v[j]),g))
   if i is None or s[i]-s[j]>excess:continue
   if max(both[0]+int(g==0)-int(h==0),both[1]+int(h==3)-int(g==3))>row.D:continue
   alt=c.copy();alt[i]=False;alt[j]=True;break
  if alt is not None:break
 if alt is None:return records
 assert a[alt].sum()==a[c].sum() and moving[alt].sum()==moving[c].sum()
 assert alt.sum()==row.K and s[alt].sum()>=row.Target and not(alt&~inside).any()
 assert max((~alt&(cell==0)).sum(),(alt&(cell==3)).sum())<=row.D
 cfg=dict(k=row.K,d=row.D,rmin=row.M,g=row.G,target=row.Target,rate=row.Rate)
 def second(ref):
  v=np.where(ref,ab.High,ab.Low)
  take,rec=entry_oracle(f,cfg,row.G,np.ones(len(ref),bool),v,35,ref)
  assert rec['status']==0
  w=v-row.Rate*moving
  net=int(w[take].sum()-w[ref].sum())
  assert net>=0
  if net==0:take=ref.copy()
  assert take.sum()==row.K and s[take].sum()>=row.Target and moving[take].sum()<=row.G
  assert bool(net)==bool((take&~inside).any())
  return take,net
 baseline,b0=second(c);new,b1=second(alt)
 ar=np.where(c,ab.High,ab.Low)-row.Rate*moving
 assert ar[baseline].sum()==ar[r].sum() and moving[baseline].sum()==moving[r].sum()
 # Use the new baseline for the paired sensitivity, and record any difference from the archive.
 ev=next(R(i)/'data'/f'event_{k}.parquet' for i in (85,86,87) if (R(i)/'data'/f'event_{k}.parquet').exists())
 hit=pd.read_parquet(ev,columns=['sid','lead']).set_index('sid').reindex(f.sid).lead
 assert hit.notna().all()
 hit=hit.gt(30).to_numpy()
 records.update(found=1,first_swaps=int((alt&~c).sum()),final_swaps=int((new&~baseline).sum()),old_entries=int((baseline&~c).sum()),alt_entries=int((new&~alt).sum()),old_out=int((baseline&~inside).sum()),alt_out=int((new&~inside).sum()),base_gain=b0,alt_gain=b1,delta_closed=int(hit[alt].sum()-hit[c].sum()),delta_reopen=int(hit[new].sum()-hit[baseline].sum()),warning_swaps=int((hit&(new^baseline)).sum()),repeat_changes=int((baseline&~r).sum()))
 return records
if __name__=='__main__':
 scope,_=loadbook()
 with threadpool_limits(limits=1):
  df=pd.DataFrame([compare(r)for r in scope.itertuples()])
 assert len(df)==184
 df.to_csv(root/'Ties.csv',index=False)
 d=df[df.found==1]
 print('ties',len(d));print(d.groupby('positive').sum(numeric_only=True).to_string())
 print('changed gains',sum(d.base_gain!=d.alt_gain),'changed numbers outside',sum(d.old_out!=d.alt_out))
