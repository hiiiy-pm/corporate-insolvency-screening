"""Restricted layer. Requires unlabelled panels, frozen masks, and public-archive shards.
See README and the aggregate checks for the distributable layer."""
from pathlib import Path
import numpy as np,pandas as pd,sys,hashlib,json,duckdb
from Prepare import shards
from batch import w,b,groups,paths,R
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
pub=b/'Original/Data/Research_Data.json'
def loadbook():
 data=json.loads(pub.read_bytes())['datasets']
 def frame(k):return pd.DataFrame(data[k]['records'],columns=data[k]['fields'])
 return frame('Scope'),frame('Issued')
def getcases(future=False):
 db=duckdb.connect();db.execute("set threads=3")
 fs=shards('court')+([str(w/'court.parquet')] if future else [])
 horizon="2026-12-28" if future else "2026-12-10"
 p=db.execute("""select sid::bigint sid, judge::date judge, min(pub::date) pub from read_parquet(?,union_by_name=true)
 where corp and judge<=pub and pub<=?::date and sid>0 and nature in (?,?) group by sid,judge::date""",[fs,horizon,"Jugement d'ouverture de liquidation judiciaire","Jugement d'ouverture d'une procédure de redressement judiciaire"]).df()
 db.close()
 return p.sort_values(['sid','judge','pub'])
def events(f,t,judges,days=None,lag=None):
 end=t+pd.DateOffset(months=6) if days is None else t+pd.Timedelta(days=days)
 mature=t+pd.DateOffset(months=8) if lag is None else t+pd.Timedelta(days=lag)
 x=judges.loc[(judges.judge>t)&(judges.judge<=end)&(judges.pub<=mature)]
 x=x.drop_duplicates('sid',keep='first').set_index('sid').reindex(f.index)
 lead=(x.judge-t).dt.days.fillna(0).astype(int)
 delay=(x.pub-x.judge).dt.days
 return lead,delay
def archived(key,idx):
 p=next(R(i)/'data'/f'inputs_{key}.parquet' for i in range(83,88) if (R(i)/'data'/f'inputs_{key}.parquet').exists())
 f=pd.read_parquet(p,columns=['sid','stamp','cell']).reset_index(drop=True)
 assert f.sid.is_unique and len(f)==idx
 a=R(87 if key.startswith(('F4','T3')) else 86)/'data'
 old=pd.concat([pd.read_parquet(a/f'{nm}_{key}.parquet')for nm in ['lists','extra']],axis=1)
 inc=pd.read_parquet(R(87)/'data'/f'policy_{key}.parquet')
 inc=inc[['Closed','Reopen','Direct','Mid','FloorClosed','Floor']].rename(columns={'Direct':'OnePass'})
 f=pd.concat([f,old,inc],axis=1).set_index('sid')
 assert not f.isna().any().any() and f.shape==(idx,32)
 return f
def hist():
 scope,issued=loadbook()
 print('original',len(scope),len(issued))
 cases=getcases()
 results=[];lagrows=[];aud=[];contacts=[];raw=[]
 for row in scope.itertuples():
  if row.Sample not in groups:continue
  k=row.Date;t=pd.Timestamp(row.Year,row.Month,10)
  f=archived(k,row.Firms)
  assert f.stamp.eq(t).all()
  lead,delay=events(f,t,cases)
  assert (lead>0).sum()==row.Events and (lead>30).sum()==row.Early,(k,'outcomes',(lead>0).sum(),row.Events,(lead>30).sum(),row.Early)
  mask=(lead>30)&(lead<=60)
  timeclass='train' if t+pd.DateOffset(months=8)<pd.Timestamp('2024-10-10') else 'held' if t>=pd.Timestamp('2024-10-10') else 'gap'
  raw.append(pd.DataFrame(dict(group=row.Sample,stamp=str(t.date()),part=timeclass,lead=lead[mask].values,delay=delay[mask].astype(int).values)))
  for p in issued[issued.Date.eq(k)].itertuples():
   sel=f[p.Policy].astype(bool)
   mv=(sel&f.cell.ge(2)).sum()
   got=[sel.sum(),mv,(sel&lead.gt(0)).sum(),(sel&lead.gt(30)).sum()]
   assert got==[row.K,p.Moves,p.Events,p.Early],(k,p.Policy,got,p.Moves,p.Events,p.Early)
   aud.append(dict(key=k,policy=p.Policy,selected=got[0],moves=mv,events=got[2],early=got[3]))
   if timeclass=='held':
    results.append(dict(key=k,group=row.Sample,stamp=str(t.date()),policy=p.Policy,n=len(f),k=row.K,moves=mv,events=got[2],early=got[3],short=int((sel&mask&(lead+delay<=77)).sum()),all_short=int((sel&mask).sum())))
  if t==pd.Timestamp('2025-10-10'):
   duplicate=pd.read_parquet(w/f'run2025_{row.Sample}_1.parquet').reindex(f.index)
   assert not duplicate.isna().any().any()
   for name in f.columns[2:]:
    contacts.append(dict(key=k,group=row.Sample,policy=name,switches=int((f[name]&~duplicate[name].astype(bool)).sum()),seats=row.K))
 print('matched',len(aud),len(results),flush=True)
 pd.DataFrame(aud).to_csv(w/'Relink.csv',index=False);pd.DataFrame(results).to_csv(w/'Mature.csv',index=False)
 c=pd.DataFrame(contacts);print('benchmark differences',c.groupby('group').switches.sum(),c[c.switches>0].head(10))
 c.to_csv(w/'BenchmarkAlignment.csv',index=False)
 z=pd.concat(raw,ignore_index=True)
 j=z.groupby(['part','stamp','lead','delay']).size().rename('n').reset_index()
 j.to_csv(w/'VisibilityCounts.csv',index=False)
 print(z.groupby('part').size())
 ref=z[z.part.eq('train')].delay.to_numpy()
 assert len(ref)>0
 for stamp,x in z[z.part.eq('held')].groupby('stamp'):
  for h in (60,77):
   eligible=h-x.lead
   est=np.searchsorted(np.sort(ref),eligible,side='right')/len(ref)
   got=(x.delay<=eligible).sum()
   lagrows.append(dict(stamp=stamp,day=h,eligible=len(x),observed=int(got),expected=est.sum(),instant=len(x),error=abs(est.sum()-got)))
 v=pd.DataFrame(lagrows);print(v.to_string(index=False));v.to_csv(w/'Visibility.csv',index=False)
 print(pd.DataFrame(results).groupby('policy')[['early','short','all_short']].sum().loc[['Reopen','Minimum','Closed','OnePass','Greedy']])
if __name__=='__main__':hist()