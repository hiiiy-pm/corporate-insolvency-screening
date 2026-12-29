"""Local author data only. Export aggregate diagnostics, never identifiers or fitted panels."""
from pathlib import Path
import numpy as np,pandas as pd,duckdb,json,hashlib
from batch import w
g=Path(__file__).resolve().parents[2]/'Extension'
import os
root=Path(os.environ['HISTORY'])
sub=Path(os.environ['R2_LOCKS']);u=g.parent/'Update'
def folder(i):return next(root.glob(str(i)+'_*'))/'data'
def path(prefix,k):return next(folder(i)/(prefix+'_'+k+'.parquet')for i in range(85 if prefix=="event"else 83,88)if(folder(i)/(prefix+'_'+k+'.parquet')).exists())
book=json.loads((g.parent/'Original/Data/Research_Data.json').read_bytes())['datasets']
def tab(k):return pd.DataFrame(book[k]['records'],columns=book[k]['fields'])
heads=tab('Scope')
orig=tab('Issued').set_index(['Date','Policy'])
data=pd.read_csv(u/'Tails.csv').set_index(['key','policy'])
offsets=[int(col[1:]) for col in data if col[0]=='d']
check=json.loads((u/'SealMonth.json').read_bytes())
assert all(hashlib.sha256((sub/nm).read_bytes()).hexdigest()==d for nm,d in check['files'].items())
P={f.stem[1:]:pd.read_parquet(f)for f in sub.glob('P*.parquet')}
ids=pd.Index(np.concatenate([f.index.to_numpy()for f in P.values()]))
assert ids.is_unique and len(ids)==22865
union=set(ids);assert len(P)==18
for key,p in P.items():
 assert union.isdisjoint(pd.read_parquet(sub/('T'+key+'.parquet'),columns=['sid']).sid)
 test=pd.read_parquet(sub/('X'+key+'.parquet'),columns=['sid','stamp','latest'])
 assert len(test)==len(p)and set(test.sid)==set(p.index) and test.stamp.ge(test.latest).all()
octs=pd.concat([pd.read_parquet(f,columns=['Closed','Reopen'])for f in w.glob('run2026_*_1.parquet')])
assert octs.index.is_unique and len(octs)==89852 and union.isdisjoint(octs.index)and (octs.Closed==octs.Reopen).all()
files=pd.read_csv(w/'Index.csv').query("kind=='court'").file
sh=[str((w/name).resolve())for name in files]+[str(w/'court.parquet')]
db=duckdb.connect();db.execute('SET threads=3')
targets=pd.DataFrame([(int(s),pd.Timestamp(2026,int(k.split('_')[0]),10))for k,p in P.items() for s in p.index],columns=['sid','cut'])
shards=' union all '.join("select sid::bigint sid,pub::date pub,judge::date judge,nature,corp from read_parquet(?) where pub::date between date '2026-08-11' and date '2026-12-26'" for name in sh)
cases=db.execute(f"""select a.sid, min((c.judge::date-a.cut::date)) filter (where c.pub::date<=a.cut::date+77) as lead77,
 min((c.judge::date-a.cut::date)) filter(where c.pub::date<=a.cut::date+60) as lead60
 from targets a join ({shards}) c on c.sid=a.sid where c.corp and c.judge<=c.pub and c.judge::date>a.cut::date and c.judge::date<=a.cut::date+60
 and c.nature in (?,?) group by a.sid""",[*sh,"Jugement d'ouverture de liquidation judiciaire","Jugement d'ouverture d'une procédure de redressement judiciaire"]).df().set_index('sid')
ms=pd.read_csv(u/'MonthlyScores.csv').set_index(['month','group','policy'])
q=0;exposed=[]
for key,p in P.items():
 mo,cohort=key.split('_')
 L=cases.reindex(p.index).fillna(0);ch=(p.Closed!=p.Reopen)
 cols=p.columns[:30];z=p[cols].to_numpy(bool)
 ref=ms.loc[[(int(mo),cohort,v)for v in cols]]
 for col,test in [('hits',L.lead77>30),('hits60',L.lead60>30),('covered',L.lead77>0),('at31',L.lead77==31),('moves',p.cell>=2)]:
  assert (z[test.to_numpy(bool)].sum(axis=0)==ref[col].values).all(),(col,key)
 q+=len(cols)
 if ch.any():exposed.append((key,int(ch.sum()),int(L.lead77[ch].sum())))
print('Lock, monthly masked outcomes against raw dates and disjointness',len(check['files']),q,exposed,flush=True)
rows=[];deltas=np.arange(0,121)
total=np.zeros((7,len(deltas)),int)
for j,h in enumerate(heads.itertuples()):
 k=h.Date
 idf=pd.read_parquet(path('inputs',k),columns=['sid','cell'])
 y=pd.read_parquet(path('event',k),columns=['sid','lead','stamp']).set_index('sid').loc[idf.sid]
 assert idf.sid.is_unique and len(y)==h.Firms and not y.lead.isna().any() and y.stamp.eq(pd.Timestamp(h.Year,h.Month,10)).all()
 assert union.isdisjoint(idf.sid)
 ld=y.lead.to_numpy(dtype=int)
 C,R=pd.read_parquet(folder(87)/('policy_'+k+'.parquet'),columns=['Closed','Reopen']).to_numpy(bool).T
 M=pd.read_parquet(folder(87 if k.startswith(('F4','T3'))else 86)/('lists_'+k+'.parquet'),columns=['Minimum']).Minimum.to_numpy(bool)
 def cnt(m):
  histogram=np.bincount(ld[m&(ld>0)],minlength=125)
  return (histogram.sum()-np.cumsum(histogram))[:122]
 for pol,m in [('Reopen',R),('Minimum',M),('Closed',C),('Admission',R&~C)]:
  vals=cnt(m);assert vals[30+np.array(offsets)].tolist()==data.loc[(k,pol),['d'+str(t)for t in offsets]].tolist()
  if pol!='Admission':assert m.sum()==h.K and (m&(idf.cell.to_numpy()>=2)).sum()==orig.at[(k,pol),'Moves']
 cv=cnt(C);rv=cnt(R);joint=cnt(C&R)
 change=bool((R!=C).any())
 total[0]+=rv[deltas];total[1]+=cv[deltas];total[2]+=rv[deltas+int(change)];total[3]+=cnt(M)[deltas]
 total[4]+=joint[deltas]+cnt(R&~C)[deltas+1];total[5]+=rv[deltas+1];total[6]+=(rv[deltas]-rv[deltas+1])*change
 rows.append(dict(key=k,nseat=int(R.sum()),diff=int((R&~C).sum()),flag=int(change),gain=int(rv[30]-cv[30]),loss31=int((rv[30]-rv[31])*change),shared31=int((joint[30]-joint[31])*change)))
 if j%45==0:print(j,flush=True)
pd.DataFrame(rows).to_csv(g/'history_checks.csv',index=False)
out=pd.DataFrame(total.T,columns=['Reopen','Closed','batch_plus1','Minimum','admit_plus1','all_plus1','lossday'])
out.index.name='deadline'
out['before']=out.Reopen-out.Closed;out['after']=out.batch_plus1-out.Closed
out.to_csv(g/'deadlines.csv')
print(out.loc[[14,15,21,28,29,30,31,32,35,42,45,60,90]].to_string(),flush=True)
print(out.query('15<=deadline<=60').groupby(['before','after']).size().to_dict())
