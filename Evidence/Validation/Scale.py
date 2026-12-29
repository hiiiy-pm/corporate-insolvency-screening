"""Two successive optimization calls on replicated grouped designs."""
from pathlib import Path
import json,os,sys,time,subprocess
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import pandas as pd,numpy as np,psutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"Original"/"Code"))
from Screening import entry_oracle,PricedSelection
from threadpoolctl import threadpool_limits
p=Path(__file__).resolve().parent
def measure(key,a,r):
 orig=json.loads((p/'ScaleConfig.json').read_text())[key]
 cfg={k:(v*a if k!='rate' else v) for k,v in orig.items()}
 d=pd.read_csv(p/f'Scale_{key}.csv')
 f=d.loc[d.index.repeat(d.n*a)].reset_index(drop=True)
 inside=f.inside.to_numpy(bool);start=f.ref.to_numpy(bool)
 mv=f.cell.to_numpy()>=2;limit=int(cfg['g'])
 # Recompute the implied lower bound for each replicated pool. Integer slack pools across copies.
 def feasible(r):
  obj=PricedSelection(f.cell,f.s,cfg['k'],cfg['target'],cfg['d'],r,0)
  ix=obj.oracle(obj.s,obj.s)
  return int(obj.s[ix].sum())>=cfg['target']
 lo=-1;hi=cfg['rmin']
 assert feasible(hi)
 while hi-lo>1:
  mid=(hi+lo)//2
  if feasible(mid):hi=mid
  else:lo=mid
 cfg['rmin']=hi
 assert hi<=orig['rmin']*a
 def stage(ref,domain):
  v=np.where(ref,f.High,f.Low).astype(np.int64)
  sol,rec=entry_oracle(f,cfg,limit,domain,v,35,ref)
  inc=int(v[sol].sum()-v[ref].sum()-cfg['rate']*(int((sol&mv).sum())-int((ref&mv).sum())))
  assert inc>=0 and f.s[sol].sum()>=cfg['target'] and sol.sum()==cfg['k']
  assert (sol&mv).sum()<=limit and not (sol&~domain).any()
  return sol if inc else ref,rec['status'],inc
 with threadpool_limits(1):
  n=len(f)
  t=time.perf_counter()
  a1,s1,h1=stage(start,inside);t1=time.perf_counter()
  a2,s2,h2=stage(a1,np.ones(n,bool));t2=time.perf_counter()
 mm=psutil.Process().memory_info()
 if hasattr(mm,'peak_wset'):peak=mm.peak_wset/2**20
 else:
  import resource
  peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(2**20 if sys.platform=='darwin' else 1024)
 print(json.dumps(dict(key=key,factor=a,rep=r,n=n,closed=t1-t,reopen=t2-t1,total=t2-t,peak=peak,recomputed=hi,naive=orig["rmin"]*a,status1=int(s1),status2=int(s2),gain1=h1,gain2=h2,outside=int((a2&~inside).sum()))))
if __name__=='__main__':
 if len(sys.argv)>1:measure(sys.argv[1],*map(int,sys.argv[2:]))
 else:
  from concurrent.futures import ThreadPoolExecutor
  def single(a):
   key,f,r=a
   result=subprocess.run([sys.executable,__file__,key,str(f),str(r)],capture_output=True,text=True,encoding="utf8",errors="replace")
   if result.returncode!=0:
    print('error',key,f,r,result.stderr[-400:],flush=True)
    return dict(key=key,factor=f,rep=r,status1=-1,status2=-1)
   rec=json.loads(result.stdout.splitlines()[-1]);print(rec,flush=True)
   return rec
  with ThreadPoolExecutor(max_workers=2)as pool:
   records=list(pool.map(single,[(k,f,r)for f in [1,2,4,8] for r in [1,2,3] for k in ['SO2025','BO2025']]))
  pd.DataFrame(records).to_csv(p/'Scaling.csv',index=False)