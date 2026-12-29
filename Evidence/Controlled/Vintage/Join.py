"""Reconstruct the fully matured April vintage study and non-selective paired diagnostics.
Environment variables and input conventions are documented in Panels.py."""
from Panels import *
from itertools import combinations
import numpy as np,hashlib
out=Path(os.environ['GROUPED'])
seal=json.loads((out/'Seal.json').read_bytes())
assert seal['files']==json.loads((dst/'SealMonth.json').read_bytes())['files']
assert seal['diagnostics']==hashlib.sha256((dst.parent/'Checks.md').read_bytes()).hexdigest()
for fn,h in seal['files'].items():assert hashlib.sha256((dst/fn).read_bytes()).hexdigest()==h
master=json.loads((out.parent/'Original/Data/Research_Data.json').read_bytes())['datasets']
def tbl(n):return pd.DataFrame(master[n]['records'],columns=master[n]['fields'])
pp=sorted(dst.glob('P*.parquet'));assert len(pp)==14
cols=list(pd.read_parquet(pp[0]).columns[:30])
t=pd.Timestamp('2026-04-28');end=t+pd.DateOffset(months=6);pu=t+pd.DateOffset(months=8)
d=duckdb.connect();d.execute("set threads=3;set memory_limit='1800MB'")
files=source('court')+[str(w/'court.parquet')]
code=["Jugement d'ouverture de liquidation judiciaire","Jugement d'ouverture d'une procédure de redressement judiciaire"]
clause="corp and sid>0 and judge>? and judge<=? and judge<=pub and pub<=? and nature in (?,?)"
jud=d.execute('select sid::bigint sid,min(judge::date) j from read_parquet(?,union_by_name=true) where '+clause+' group by sid',[files,t,end,pu,*code]).df()
other=pd.concat([d.execute("select sid::bigint sid,judge::date j from read_parquet(?) where "+clause,[fi,t,end,pu,*code]).df() for fi in files])
alt=other.groupby('sid').j.min();base=jud.set_index('sid').j
print(len(base),len(alt),len(base.index.difference(alt.index)),len(alt.index.difference(base.index)),(base!=alt.reindex(base.index)).sum())
assert np.array_equal(base.sort_index().to_numpy('datetime64[D]'),alt.sort_index().to_numpy('datetime64[D]')) and base.index.sort_values().equals(alt.index.sort_values())
def members(files):return set().union(*(set(pd.read_parquet(p,columns=[]).index)for p in files))
late=[members(fs)for fs in [w.glob('run2026_*_1.parquet'),(w/'r3/work/panels_month').glob('P*.parquet'),(w/'r3/field/panels_month').glob('PO*.parquet')]]
allids=set();study=[];row=[];paired=[];old_data=[]
def both(key,df,day,isfit=False):
 A=df[cols].to_numpy(dtype=np.int32);k=A[:,0].sum()
 assert (A.sum(axis=0)==k).all()
 common=A.T@A;ch=common!=k
 B=A[day>30];H=B.T@B
 def intime(h):
  D=A[(day>30)&(day<=30+h)]
  return D.T@D
 fits=intime(1); rr=cols.index('Reopen');cc=cols.index('Closed')
 if isfit:
  return (H*ch,fits*ch,ch*k)
 data={'key':key,'n':len(A),'slots':k,'events':int(sum(day>0)),'timely':int(sum(day>30)),'outside':int(sum((day>30)&~A[:,:24].any(axis=1)))}
 detail=json.loads((dst/f'L{key}.json').read_bytes())
 study.append({**data,'charges':detail['d'],'rmin':detail['rmin'],'cap':detail['g'],'bad':detail['bad_status'],'agecap':detail['adjust'],**{s:len(st.intersection(df.index))for s,st in zip(['scheduled','monthly','oct12'],late)}})
 for ii,p in enumerate(cols):
  seat=A[:,ii].astype(bool)
  row.append(dict(**data,policy=p,moves=int(sum(seat&(df.cell.to_numpy()>=2))),covered=(seat&(day>0)).sum(),hit=H[ii,ii],edge=fits[ii,ii],**{'d'+str(h):int(sum(seat&(day>30+h)))for h in range(1,31)}))
 for h in range(1,31):
  risk=intime(h)
  for i,l in combinations(range(30),2):
   flag=int(ch[i,l]);paired.append((key,h,cols[i],cols[l],int(k-common[i,l]),flag,H[i,i]-H[i,l],H[l,l]-H[i,l],flag*H[i,l],flag*risk[i,i],flag*risk[l,l],flag*risk[i,l]))
for fi in pp:
 df=pd.read_parquet(fi);assert not allids.intersection(df.index);allids.update(df.index)
 days=(base.reindex(df.index)-t).dt.days.fillna(0).to_numpy(int)
 both(fi.stem[1:],df,days)
assert len(allids)==92951 and not sum(x['bad'] for x in study)
tab=pd.DataFrame(row);tab.to_csv(out/'Vintage.csv',index=False);check=pd.DataFrame(study);check.to_csv(out/'VintageCheck.csv',index=False)
print(check.sum(numeric_only=True),flush=True)
print(tab.groupby('policy')[['moves','hit','edge','d7','d14','d30']].sum().to_string(),flush=True)
pall=pd.DataFrame(paired,columns=['key','days','a','b','swaps','changed','gain','loss','intersection','expA','expB','common'])
cx=pall.groupby(['days','a','b']).sum(numeric_only=True).reset_index()
cx[cx.days.isin([1,2,7,14,30])].to_csv(out/'AllPairs.csv',index=False)
summarized=[]
for h0,u in cx.groupby('days'):
 delta=u.gain-u.loss
 summarized.append(dict(days=h0,any_change=sum(u.swaps>0),unequal=sum(delta!=0),affected=sum(u.common>0),fall=sum(((delta>0)&(u.expA>delta))|((delta<0)&(u.expB>-delta))),erased=sum(((delta>0)&(u.expA==delta))|((delta<0)&(u.expB==-delta))),both_preserve=sum(delta==delta-u.expA+u.expB)))
pd.DataFrame(summarized).to_csv(out/'DailyPairs.csv',index=False)
main=pall[((pall.a.isin(['Minimum','Greedy','Closed','Reopen','OnePass']))&(pall.b.isin(['Minimum','Greedy','Closed','Reopen','OnePass'])))]
main[main.days.isin([1,2,7,14,30])].to_csv(out/'PrimaryPairs.csv',index=False)
for days,x in cx.groupby('days'):
 signed=x.gain-x.loss
 print(days,len(x),(x.swaps>0).sum(),(signed!=0).sum(),(x.common>0).sum(),(((signed>0)&(x.expA>signed))|((signed<0)&(x.expB>-signed))).sum(),flush=True)
print('overlaps',[len(allids&s) for s in late],flush=True)
import shutil
shutil.copy2(dst/'MonthlyFlow.csv',out/'VintageFlow.csv')
g=tbl('Scope');arr=[np.zeros((30,30),int) for _ in range(3)]
def find(tag,k):
 return next(path for i in range(85 if tag=='event'else 83,88)if (path:=folder(i)/f'{tag}_{k}.parquet').exists())
for v in g.itertuples():
 if v.Year>2024:continue
 k=v.Date;inds=pd.read_parquet(find('inputs',k),columns=['sid']).sid
 days=pd.read_parquet(find('event',k),columns=['sid','lead']).set_index('sid').lead.reindex(inds).to_numpy()
 assert not np.isnan(days).any()
 a=folder(87 if k.startswith(('F4','T3')) else 86)
 dd=pd.concat([pd.read_parquet(a/(tag+'_'+k+'.parquet')) for tag in ('lists','extra')]+[pd.read_parquet(folder(87)/('policy_'+k+'.parquet'),columns=['Closed','Reopen','Direct','Mid','FloorClosed','Floor']).rename(columns={'Direct':'OnePass'})],axis=1)
 assert set(cols)==set(dd)
 for j,x in enumerate(both(k,dd,days,True)):arr[j]+=x
print('training screens',sum(g.Year<=2024))
pd.DataFrame([dict(a=cols[i],b=cols[l],timely=arr[0][i,l],edge=arr[1][i,l],slots=arr[2][i,l])for i,l in combinations(range(30),2)]).to_csv(out/'FitPairs.csv',index=False)
