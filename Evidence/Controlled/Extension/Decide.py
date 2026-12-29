"""Run before outcome linkage. Adapted from Bench.py. Run in a working copy of Controlled."""
import os,sys,subprocess,json,hashlib,time
from pathlib import Path
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
from concurrent.futures import ThreadPoolExecutor
src=Path(__file__).resolve().parent
z=src/'panels_month'
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def solve(ma,g):
 import Screening as alg
 from Alternate import install
 install(alg)
 import pandas as pd,numpy as np
 from threadpoolctl import threadpool_limits
 key=f'{ma}_{g}';tr=pd.read_parquet(z/f'T{key}.parquet');te=pd.read_parquet(z/f'X{key}.parquet')
 assert not {'event','lead','lead30','late','by6','any30'}&set(te.columns) and tr.sid.is_unique and te.sid.is_unique
 assert not tr.sid.isin(te.sid).any() and te.latest.le(te.stamp).all()
 if len(te)==1:
  # Complete selection is forced. No cutoff or valuation comparison.
  keys=list(pd.read_parquet(z/'PA_Seasoned.parquet').columns[:30])
  masks=pd.DataFrame(True,index=pd.Index(te.sid,name='sid'),columns=keys)
  masks['cell']=0
  masks.to_parquet(z/f'P{key}.parquet')
  (z/f'G{key}.json').write_text('[]',encoding='utf-8')
  (z/f'L{key}.json').write_text(json.dumps(dict(test=ma,group=g,n=1,k=1,d=0,rmin=0,g=0,switches=0,outside=0,bad_status=0,forced=True)),encoding='utf-8')
  return
 saved={};orig=alg.reopen_lists
 def capture(f,prev,ab,cfg,*args,**kw):
  saved['f']=f;saved['ab']=ab
  return orig(f,prev,ab,cfg,*args,**kw)
 alg.reopen_lists=capture
 with threadpool_limits(limits=1):
  masks,detail=alg.screen_entry(tr,te)
 f=saved['f'];cfg=detail['settings'];ab=saved['ab']
 assert np.array_equal(f.sid,masks.index)
 a=masks.to_numpy(bool);cell=f.cell.to_numpy();co=a[cell>=2].sum(axis=0)
 assert a.shape==(len(te),30) and np.all(a.sum(0)==cfg['k']) and (a.T@f.s.to_numpy()>=cfg['target']).all()
 assert (co<=cfg['g']).all() and (co>=cfg['rmin']).all()
 assert (np.maximum(a[cell==3].sum(0),(~a[cell==0]).sum(0))<=cfg['d']).all()
 codes=[int(r.get('status',0))for r in [*detail['records'].values(),*detail['entry'].values()]]
 assert max(codes)==0
 grades=[tuple(map(int,row)) for row in f.assign(old=(f.cell<2).astype(int)).groupby(['u','old']).size().reset_index().itertuples(index=False,name=None)]
 (z/f'G{key}.json').write_text(json.dumps(grades),encoding='utf8')
 info={i:int(cfg[i])for i in ['k','target','rmin','d','g','rate','adjust']}
 info.update(n=len(f),group=g,test=ma,switches=int((masks.Reopen & ~masks.Closed).sum()),outside=int((masks.Reopen & ~masks.iloc[:,:24].any(axis=1)).sum()),bad_status=sum(q!=0 for q in codes))
 masks.index.name='sid'
 for k in ('cell','u','s'):masks[k]=f[k].to_numpy()
 masks['lo']=ab.Low.to_numpy();masks['hi']=ab.High.to_numpy()
 masks.to_parquet(z/f'P{key}.parquet')
 (z/f'L{key}.json').write_text(json.dumps(info),encoding='utf-8')
 print(info,flush=True)
def task(t):
 ma,g=t;key=f'{ma}_{g}'
 p=z/f'L{key}.json'
 if p.exists():return
 out=subprocess.run([sys.executable,'-B',__file__,str(ma),g],capture_output=True,encoding='utf-8',errors='replace')
 (z/f'{key}.log').write_text(out.stdout+out.stderr,encoding='utf-8')
 print(key,out.returncode,(out.stdout+out.stderr)[-550:],flush=True)
if __name__=='__main__':
 if len(sys.argv)>1:solve(sys.argv[1],sys.argv[2])
 else:
  from batch import groups
  assert not (z/'SealMonth.json').exists()
  tasks=[tuple(p.stem[1:].split('_'))for p in sorted(z.glob('X*.parquet'))]
  with ThreadPoolExecutor(max_workers=2)as pool:list(pool.map(task,tasks))
  files=[f'{t}{ma}_{g}.{ext}' for ma,g in tasks for t,ext in [('T','parquet'),('X','parquet'),('P','parquet'),('L','json'),('G','json')]]+['MonthlyFlow.csv']
  hashes={f:digest(z/f) for f in files}
  import datetime as dt
  design=next(i for i in [src/'Design.md',src.parent/'Evidence/Update/Design.md',src.parent/'Update/Design.md'] if i.exists())
  import Screening
  stamp=dict(utc=dt.datetime.now(dt.timezone.utc).isoformat(),files=hashes,programs={f.name:digest(f) for f in [design,Path(__file__),src/'Panels.py',src/'Alternate.py',Path(Screening.__file__)]})
  (z/'SealMonth.json').write_text(json.dumps(stamp,indent=2),encoding='utf-8')
  print(stamp['utc'],'sealed',len(files),flush=True)