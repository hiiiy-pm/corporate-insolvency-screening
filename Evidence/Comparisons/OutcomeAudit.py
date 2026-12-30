"""Optional controlled replay. Run ScreenAudit.py first. Never exports identifiers.
Pass the historical archive, the 14 prepared April panel folder, the extract
index CSV, the late court extract and, optionally, the replication package.
"""
from pathlib import Path
import argparse,csv,sys,hashlib,json
import numpy as np, pandas as pd, duckdb
if not __debug__:raise RuntimeError("Run without -O")
root=Path(__file__).resolve().parent
arg=argparse.ArgumentParser()
for k in ['archive','panels','index','late']:arg.add_argument(k,type=Path)
arg.add_argument('package',nargs='?',type=Path,default=root.parent.parent)
arg.add_argument('--out',type=Path,default=root/'Data')
opt=arg.parse_args();out=opt.out;ev=opt.package.resolve()/'Evidence'
def table(path):
    with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def bykey(*a):return {r['screen']:r for r in table(ev.joinpath(*a))}
ref=bykey('Decision','Linked.csv')
sel=pd.read_csv(out/'Policies.csv',dtype={'key':str})
assert len(sel)==1188 and sel.key.nunique()==198
inputs={p.stem[7:]:p for i in range(83,88) for p in opt.archive.glob(str(i)+'_*/data/inputs_*.parquet')}
events={p.stem[6:]:p for i in range(85,88) for p in opt.archive.glob(str(i)+'_*/data/event_*.parquet')}
assert set(inputs)==set(events) and len(inputs)==184
seals=json.loads((ev/'Bilateral'/'Seal.json').read_bytes())['files']
court=[x for x in table(opt.index) if x['kind']=='court']
known={r['sha256'] for r in table(ev/'Controlled'/'ArchiveIndex.csv') if r['kind']=='court'}
fs=[]
for c in court:
    f=(opt.index.parent/c['file']).resolve()
    assert digest(f)==c['sha256'] and c['sha256'] in known
    fs.append(str(f))
assert len(fs)==18
fs.append(str(opt.late))
con=duckdb.connect();con.execute('set threads=3')
types=["Jugement d'ouverture de liquidation judiciaire","Jugement d'ouverture d'une procédure de redressement judiciaire"]
q="""select sid::bigint sid, min(judge::date) jd from read_parquet(?,union_by_name=true)
where sid>0 and corp and nature in (?,?) and judge<=pub and judge::date>date '2026-04-28'
and judge::date<=date '2026-10-28' and pub::date<=date '2026-12-28' group by 1"""
leads=pd.concat([con.execute(q,[f]+types).df() for f in fs],ignore_index=True).groupby('sid').min()
april=(pd.to_datetime(leads.jd)-pd.Timestamp('2026-04-28')).dt.days
con.close()
records=[]
for key,frame in sel.groupby('key',sort=True):
    check=ref[key];hist=check['pop']=='history'
    if hist:
        a=pd.read_parquet(inputs[key],columns=['sid','s','u','cell','tie','fine']).set_index('sid')
    else:
        f=opt.panels/('P'+key+'.parquet')
        assert digest(f)==seals[f.name]
        a=pd.read_parquet(f)
    assert a.index.is_unique and len(a)==int(check['firms'])
    grade=a.s.to_numpy(dtype='int64');cell=a.cell.to_numpy(int);sched=cell<2
    keys={'input':None}
    if hist: keys.update(tie=a.tie.to_numpy(),fine=a.fine.to_numpy())
    masks={}
    for ordering,aux in keys.items():
        order=[]
        for inside in (True,False):
            sign=1 if inside else -1
            ids=np.flatnonzero(sched==inside)
            far=np.isin(cell[ids],[0,3]).astype(int)
            values=(ids if aux is None else (sign*aux[ids] if ordering=='fine' else aux[ids]))
            rank=np.lexsort((ids,values,far,sign*grade[ids]))
            order.append((ids[rank],far[rank],np.cumsum(far[rank])))
        for s in frame.itertuples():
            mask=sched.copy()
            for ix,(ids,far,index) in enumerate(order):
                cut=ids[(index<=s.profile_cap)|(far==0)][:s.moves]
                assert len(cut)==s.moves
                mask[cut]=bool(ix)
            assert mask.sum()==s.K and int(grade[mask].sum())==s.scheduled+s.gain
            masks[ordering,s.rule]=mask
    # Only after assigning all lists, join their realized outcomes.
    if hist:
        old=pd.read_parquet(events[key],columns=['sid','lead']).set_index('sid').lead
        assert old.index.is_unique and a.index.isin(old.index).all()
        tt=old.reindex(a.index).fillna(0).to_numpy(int)
    else:tt=april.reindex(a.index).fillna(0).to_numpy(int)
    timely=tt>30
    assert int(timely.sum())==int(check['timely']) and int((tt>0).sum())==int(check['events'])
    for ordering in keys:
        f=masks[ordering,'Keep'];x=masks[ordering,'Exact']
        if ordering=='input':
            assert [int(np.sum(v&timely)) for v in (f&x,f&~x,x&~f)]==[int(check[s]) for s in ('common','fixed_only','new_only')]
            assert np.sum(f&~x)==int(check['swaps'])
        else:
            assert [int(np.sum(v&timely)) for v in (f,x)]==[int(float(check[ordering+s])) for s in ('_fixed','_new')]
        for s in frame.itertuples():
            mask=masks[ordering,s.rule]
            score=float(grade[mask].sum())*float(a.u.sum())/1e6/float(grade.sum())
            if s.rule=='Keep': assert abs(score-float(check['expected_F']))<1.e-6
            if s.rule=='Exact':assert abs(score-float(check['expected_T']))<1.e-6
            records.append(dict(pop=s.pop,key=key,stamp=check['stamp'],ordering=ordering,rule=s.rule,
                   score=round(score,12),openings=int((mask&(tt>0)).sum()),warnings=int((mask&timely).sum()),
                   vs_keep=int((mask&~f).sum()),lost=int((f&~mask&timely).sum()),gained=int((mask&~f&timely).sum()),
                   vs_exact=int((mask&~x).sum()),lost_x=int((x&~mask&timely).sum()),gained_x=int((mask&~x&timely).sum())))
z=pd.DataFrame(records)
print(z.groupby(['pop','ordering','rule'])[['score','openings','warnings','vs_keep','lost','gained','vs_exact','lost_x','gained_x']].sum().round(3).to_string())
z.to_csv(out/'Outcomes.csv',index=False,lineterminator='\n')
print('Verified all 198 cases against linked outcomes. Aggregates only.')

