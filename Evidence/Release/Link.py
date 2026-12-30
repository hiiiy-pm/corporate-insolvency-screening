"""Optional controlled verification of assignment outcomes. No IDs leave this process.
Arguments: historical folders root, April 28 panels, April 26 / October 12 panels,
monthly panels, archive index, late court input, destination CSV."""
import sys,json,pandas as pd,numpy as np,duckdb,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent;ev=root.parent
archive,april,ao,month,index,late,out=map(Path,sys.argv[1:])
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return pd.read_csv(path,dtype={'key':str})
def seal(p):return json.loads(p.read_bytes())['files']
plans=read(root/'tables/Decisions.csv')
inputs={p.stem[7:]:p for i in range(83,88) for p in archive.glob(str(i)+'_*/data/inputs_*.parquet')}
events={p.stem[6:]:p for i in range(85,88) for p in archive.glob(str(i)+'_*/data/event_*.parquet')}
assert set(inputs)==set(events) and len(inputs)==184
files=[];known=set(read(ev/'Controlled/ArchiveIndex.csv').query("kind=='court'").sha256)
for t in read(index).query("kind=='court'").itertuples():
 f=index.parent/t.file
 assert digest(f)==t.sha256 and t.sha256 in known
 files.append(str(f))
assert len(files)==18
assert digest(late)=='d6684deedf778b9ceb9043d8fdc2993537c36c4994456b83885bf3dce52e07c4'
files.append(str(late));print('court increment',digest(late),flush=True)
db=duckdb.connect();db.execute('SET threads=2')
sql="""select sid::bigint sid, judge::date j,min(pub::date) p from read_parquet(?,union_by_name=true)
where sid>0 and corp and nature in (?,?) and judge<=pub and judge::date>date '2026-04-26'
and judge::date<=date '2026-12-11' and pub::date<=date '2026-12-28' group by 1,2"""
law=["Jugement d'ouverture de liquidation judiciaire","Jugement d'ouverture d'une procédure de redressement judiciaire"]
allcourt=pd.concat([db.execute(sql,[f,*law]).df() for f in files],ignore_index=True)
db.close()
locks={'vintage':(april,seal(ev/'Bilateral/Seal.json')),'monthly':(month,seal(ev/'Update/SealMonth.json'))}
locks['april26']=locks['oct12']=(ao,seal(ev/'Extension/Lock.json'))
records=[];ids={};sets={};labels={}
for key,grp in plans.groupby('key'):
 pop=grp['pop'].iloc[0];dt=pd.Timestamp(str(grp.date.iloc[0])).as_unit('ns')
 if pop=='history':
  a=pd.read_parquet(inputs[key],columns=['sid','s','cell','tie','fine']).set_index('sid')
 else:
  folder,hashes=locks[pop];file=folder/('P'+key+'.parquet')
  assert digest(file)==hashes[file.name]
  a=pd.read_parquet(file)
  if 's' not in a:
   assert len(a)==1
   a['s']=0;a['cell']=1
  sids=set(map(int,a.index))
  sets[key]=sids;labels[key]=pop
 assert a.index.is_unique
 grade=a.s.to_numpy(dtype='int64');cell=a.cell.to_numpy(int);sched=cell<2
 keys={'input':None}
 if pop=='history':keys.update(tie=a.tie.to_numpy(),fine=a.fine.to_numpy())
 masks={}
 for ordering,aux in keys.items():
  orders=[]
  for inside in (True,False):
   sign=1 if inside else -1;ids=np.flatnonzero(sched==inside)
   far=np.isin(cell[ids],[0,3]).astype(int)
   values=ids if aux is None else (sign*aux[ids] if ordering=='fine' else aux[ids])
   rank=np.lexsort((ids,values,far,sign*grade[ids]))
   orders.append((ids[rank],far[rank],np.cumsum(far[rank])))
  for row in grp.itertuples():
   T=sched.copy();S=sched.copy()
   for k,(idx,far,count) in enumerate(orders):
    cut=idx[(count<=row.profile_cap)|(far==0)][:row.moves]
    assert len(cut)==row.moves
    T[cut]=bool(k)
    selected=cut[np.isin(cell[cut],[1,2])][:row.revisions]
    assert len(selected)==row.revisions
    S[selected]=bool(k)
   assert T.sum()==S.sum()==row.K and grade[T].sum()==row.score and row.score>=row.target
   assert (T&~S).sum()==row.moves-row.revisions
   masks[ordering,row.goal,row.rule]=T
 if pop=='history':
  tab=pd.read_parquet(events[key],columns=['sid','lead']).set_index('sid').lead
  assert tab.index.is_unique and a.index.isin(tab.index).all()
  lead=tab.reindex(a.index).fillna(0).to_numpy(int)
 else:
  full=pop in ('april26','vintage')
  end=dt+(pd.DateOffset(months=6) if full else pd.DateOffset(days=60))
  pub=dt+(pd.DateOffset(months=8) if full else pd.DateOffset(days=77))
  first=allcourt[allcourt.j.gt(dt)&allcourt.j.le(end)&allcourt.p.le(pub)].groupby('sid').j.min()
  lead=(first.reindex(a.index)-dt).dt.days.fillna(0).to_numpy(int)
 for ordering in keys:
  for row in grp.itertuples():
   T=masks[ordering,row.goal,row.rule];F=masks[ordering,'main','Keep'];X=masks[ordering,row.goal,'Exact']
   records.append(dict(key=key,pop=pop,goal=row.goal,rule=row.rule,ordering=ordering,openings=int((T&(lead>0)).sum()),warnings=int((T&(lead>30)).sum()),wait7=int((T&(lead>37)).sum()),vskeep=int((T&~F).sum()),lost=int((F&~T&(lead>30)).sum()),gained=int((T&~F&(lead>30)).sum()),vsx=int((T&~X).sum()),lost_x=int((X&~T&(lead>30)).sum()),gained_x=int((T&~X&(lead>30)).sum()),opportunities=int((lead>30).sum())))
pops={k:[s for key,s in sets.items() if labels[key]==k] for k in sorted(set(labels.values()))}
ov=[]
for k,zs in pops.items():
 assert len(set.union(*zs))==sum(len(s) for s in zs)
 for j,ys in pops.items():
  if k<j:ov.append(dict(a=k,b=j,overlap=len(set.union(*zs)&set.union(*ys))))
print(ov)
pd.DataFrame(ov).to_csv(out.parent/'Overlap.csv',index=False)
z=pd.DataFrame(records);assert len(z)==2980
print(z.query("ordering=='input'").groupby(['pop','goal','rule'])[['warnings','wait7','opportunities','lost_x','gained_x']].sum().to_string())
z.to_csv(out,index=False,lineterminator='\n')
