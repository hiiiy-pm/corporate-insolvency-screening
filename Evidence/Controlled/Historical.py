"""Independent checks on the local research archive. Reads only; exports screen counts. No IDs or row-level traces are written. Python 3.12, pandas, duckdb, numpy, pyarrow.
Usage: python Historical.py <prepared_archive> <historical_root> <path_to_Evidence> <new_output_directory>.
The archive consists of the raw DILA index, dated amendments, the author's earlier test panels, evaluation inputs and stored masks. It is not part of the public supplement."""
from pathlib import Path
import sys,json,hashlib
import pandas as pd,numpy as np,duckdb
w,root,e,out=map(Path,sys.argv[1:])
out.mkdir(exist_ok=True,parents=True)
pnl=w/'r3/field/panels_month';mo=w/'r3/work/panels_month'
def fno(i):return next(root.glob(f'{i}_*'))/'data'
paths=[fno(i) for i in range(83,88)]
def find(tag,k):return next(q/f'{tag}_{k}.parquet'for q in (paths[2:]if tag=='event' else paths) if(q/f'{tag}_{k}.parquet').is_file())
book=json.loads((e/'Original/Data/Research_Data.json').read_bytes())['datasets']
def tab(n):return pd.DataFrame(book[n]['records'],columns=book[n]['fields'])
sc=tab('Scope');iss=tab('Issued').set_index(['Date','Policy'])
ind=pd.read_csv(w/'Index.csv')
files=[str((w/p).resolve()) for p in ind[ind.kind=='court'].file]+[str(w/'court.parquet')]
db=duckdb.connect()
db.execute("set threads=3; set memory_limit='1400MB'")
# Use each file's native types to avoid an implicit conversion at concatenation.
q=' UNION ALL '.join('SELECT sid::BIGINT k, judge::DATE j,pub::DATE p, nature n FROM read_parquet(?) WHERE corp AND sid>0 AND judge<=pub'for _ in files)
ev=db.execute("SELECT k, j, min(p) p FROM ("+q+") where n IN (?,?) and p <= '2026-12-28' group by k,j order by j",files+["Jugement d'ouverture de liquidation judiciaire","Jugement d'ouverture d'une procédure de redressement judiciaire"]).df()
db.close()
def lead(ind,t,short=False):
 end=t+(pd.Timedelta(60,unit="D")if short else pd.DateOffset(months=6))
 cap=t+(pd.Timedelta(77,unit="D")if short else pd.DateOffset(months=8))
 y=ev[ev.j.gt(t)&ev.j.le(end)&ev.p.le(cap)].drop_duplicates('k',keep='first').set_index('k')
 return (y.j.reindex(ind)-t).dt.days.fillna(0).to_numpy(dtype=int)

# Article totals only. Reconstruct both long and short windows. Only grouped records leave this layer.
def info(name,X,Y,arr,cell,init,days):
 a=arr[X];b=arr[Y];r=a&~b;s=b&~a;op=days>30;edge=days==31;ch=r.any()
 def exc(m):return max((m&(cell==3)).sum(),(~m&(cell==0)).sum())
 def test(m):return int((m&edge).sum())
 mx=(a!=init).any();my=(b!=init).any()
 return dict(policy=name,cases=int(r.sum()),net=int((r&op).sum()-(s&op).sum()),plus=(r&op).sum(),minus=(s&op).sum(),atX=test(a),atY=test(b),atXchanged=int(ch)*test(a),atYchanged=int(ch)*test(b),atNew=test(r),atCommon=test(a&b)*int(ch),atCommonMoved=test(a&b&(cell>=2))*int(ch),atNewToL=test(a&(cell>=2))*int(ch),atMinNew=test(a&~init)*int(ch),appX=exc(a),appY=exc(b),trigX=int(mx),trigY=int(my),moveX=(a&(cell>=2)).sum(),moveY=(b&(cell>=2)).sum(),xLead=(a&op).sum(),yLead=(b&op).sum(),nL=(days==31).sum(),hitsL=test(a&b&init)*int(ch))
names=[('R-C','Reopen','Closed'),('P-C','OnePass','Closed'),('R-P','Reopen','OnePass'),('R-M','Reopen','Minimum'),('C-M','Closed','Minimum'),('F-FC','Floor','FloorClosed')]
allnew=set();hist=set();allrows=[];rec=[];cases=[];periods=[]; windows=[]
for v in sc.itertuples():
 k=v.Date;day=pd.Timestamp(int(v.Year),int(v.Month),10);F=pd.read_parquet(find('inputs',k),columns=['sid','cell','stamp']);assert F.sid.is_unique and (F.stamp==day).all()
 inds=pd.Index(F.sid);hist.update(allnew.intersection(inds))
 T=pd.read_parquet(find('event',k),columns=['sid','lead','stamp']).set_index('sid').loc[inds]
 assert T.lead.notna().all() and T.stamp.eq(day).all()
 days=T.lead.to_numpy(dtype=int);fresh=lead(inds,day)
 a=paths[-1 if k.startswith(('F4','T3'))else -2]
 dd=pd.concat([pd.read_parquet(a/(tag+'_'+k+'.parquet')) for tag in ('lists','extra')]+[pd.read_parquet(paths[-1]/('policy_'+k+'.parquet'),columns=['Closed','Reopen','Direct','Mid','FloorClosed','Floor']).rename(columns={'Direct':'OnePass'})],axis=1)
 assert len(dd)==len(inds)==v.Firms and dd.shape[1]==dd.columns.nunique()==30
 arr={m:dd[m].to_numpy(dtype=bool)for m in dd};cell=F.cell.to_numpy()
 for m,y in arr.items():
  r=iss.loc[k,m];assert y.sum()==v.K and (y&(days>30)).sum()==r.Early and (y&(days>0)).sum()==r.Events and (y&(cell>=2)).sum()==r.Moves
 rec.append(dict(key=k,cohort=v.Sample,ym=day.strftime('%Y-%m'),mismatch=(days!=fresh).sum(),earlyMismatch=((days>30)!=(fresh>30)).sum(),openMismatch=((days>0)!=(fresh>0)).sum()))
 agg=dict(key=k,cohort=v.Sample,ym=day.strftime('%Y-%m'),K=v.K,n=v.Firms,cap=v.G,m=v.M,deal=v.D)
 for label,X,Y in names:allrows.append({**agg,**info(label,X,Y,arr,cell,arr['Minimum'],days)})
 R=arr['Reopen'];C=arr['Closed'];delta=(R!=C).any()
 short=lead(inds,day,True)
 for tag,arr0 in [('6m',days),('60/77',short)]:
  elig=arr0>30
  k0=max(0,7-day.weekday())if day.weekday()>4 else 0
  k1=k0+(3 if day.weekday()==4 else 1)
  windows.append(dict(**agg,window=tag,swap=(R&~C).sum(),changed=int(delta),available=elig.sum(),R=(R&elig).sum(),C=(C&elig).sum(),gain=(R&~C&elig).sum(),lost=(~R&C&elig).sum(),exp=int(delta)*(R&(arr0==31)).sum(),new=int(delta)*(R&~C&(arr0==31)).sum(),weekday=day.weekday(),start=k0,waited=k1,bizR=(R&(arr0>30+k0)).sum(),bizC=(C&(arr0>30+k0)).sum(),bizWaitR=(R&(arr0>30+(k1 if delta else k0))).sum(),bizLossY=int(delta)*(C&(arr0>30+k0)&(arr0<=30+k1)).sum()))
 for lag in range(1,32):
  x=(days>30)&(days<=30+lag)
  periods.append(dict(key=k,wait=lag,changed=int(delta),expX=(x&R).sum(),expY=(x&C).sum(),expNew=(x&R&~C).sum(),expMoved=(x&R&(cell>=2)).sum(),expBoth=(x&R&C).sum()))
 keys=(days>30);cases.append(pd.DataFrame(dict(firm=inds.to_numpy()[keys],julian=day.toordinal()+days[keys],x=R[keys],y=C[keys],z=R[keys]&(days[keys]>30+int(delta)))))

assert sum(t['mismatch'] for t in rec)==0
W=pd.DataFrame(windows);F=pd.DataFrame(allrows)
C=F.query("policy=='R-C'").copy()
assert (C.appX==C.appY).all() and (C.appX==C.deal).all()
Q=F.groupby('policy').agg(ins=('cases','sum'),changed=('cases',lambda a:sum(a>0)),gain=('plus','sum'),loss=('minus','sum'),exposure=('atXchanged','sum'),common=('atCommon','sum'),fresh=('atNew','sum')).reset_index()
Q.to_csv(out/'Contrasts.csv',index=False)
C[['key','atX','atY','atNew','atCommon','atCommonMoved','appX','appY','trigX','trigY','moveX','moveY']].to_csv(out/'Process.csv',index=False)
W['block']=np.where(W.ym<='2024-10','fit',np.where(W.ym=='2025-04','gap','late'))
W['amend']=W.cohort.isin(['Legacy','Seasoned','Recent','Second','Third','Frequent'])
W['screens']=1
W.groupby(['block','amend','window'])[['screens','n','K','available','changed','swap','gain','lost','R','C','exp','new']].sum().reset_index().to_csv(out/'Horizon.csv',index=False)
F2=pd.DataFrame(periods);F2[F2.changed==1].groupby('wait')[['expX','expY','expBoth','expNew','expMoved']].sum().reset_index().to_csv(out/'Durations.csv',index=False)
print(Q.to_string(index=False))
print(W.groupby(['window','block'])[['n','screens','K','available','changed','swap','R','C','exp','gain','lost']].sum().to_string())
