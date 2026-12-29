"""Benchmark one unlabelled amendment screen. Use a new process on each repetition.
python Bench.py TRAIN.parquet EVAL.parquet YEAR OUTPUT_PREFIX
Keep row-level outputs private. See Protocol.md.
"""
import os,sys,time,json,hashlib,pathlib,platform
from pathlib import Path
for name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS'): os.environ[name]='1'
import psutil,numpy as np,pandas as pd,scipy.optimize
from threadpoolctl import threadpool_limits
import Screening as alg
from time import perf_counter as timer
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(train,test,year,out):
 training=pd.read_parquet(train)
 x=pd.read_parquet(test)
 x=x[x.stamp.dt.year.eq(int(year))].reset_index(drop=True)
 assert not set(['event','lead','lead30','late','by6','any30']) & set(x)
 assert training.sid.is_unique and x.sid.is_unique and not training.sid.isin(x.sid).any()
 assert x.stamp.nunique()==1 and (x.latest<=x.stamp).all() and x.stamp.dt.month.eq(10).all()
 assert sorted(training.stamp.dt.year.unique())==[2014,2015] and training.stamp.dt.month.eq(10).all()
 p=psutil.Process()
 def peak():
  v=p.memory_info()
  if hasattr(v,'peak_wset'):return v.peak_wset/2**20
  import resource
  return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(2**20 if sys.platform=='darwin' else 1024)
 statuses=[];parts={};state={}
 real=scipy.optimize.milp
 def measured(*a,**kw):
  z=real(*a,**kw);statuses.append(int(z.status));return z
 scipy.optimize.milp=measured
 depth=0
 def intercept(key,group):
  orig=getattr(alg,key)
  def called(*a,**kw):
   nonlocal depth
   depth+=1
   tic=timer()
   r=orig(*a,**kw)
   if depth==1:parts[group]=parts.get(group,0)+timer()-tic
   depth-=1
   if key=='reopen_lists':state['f']=a[0];state['interval']=a[2]
   return r
  setattr(alg,key,called)
 for k in ['fit_grades','timing_factors','annual_corrections','history_weights','direct_warning_fit','error_moments','annual_forecasts','annual_bounds','score_components','warning_values','error_values']:intercept(k,'fit')
 intercept('reopen_lists','entry')
 original=alg.entry_oracle
 durations=[]
 def timed(*a,**kw):
  t=timer();res=original(*a,**kw);durations.append(timer()-t);return res
 alg.entry_oracle=timed
 with threadpool_limits(limits=1):
  rss=p.memory_info().rss/2**20
  start=timer();pol,det=alg.screen_entry(training,x)
  ready=timer()
  f=state['f']
  assert len(pol.columns)==30 and pol.index.is_unique and set(pol.index)==set(x.sid) and not pol.isna().any().any()
  cfg=det['settings'];c=f.cell.to_numpy();g=f.s.to_numpy()
  a=pol.to_numpy(bool)
  assert np.all(a.sum(0)==cfg['k']) and np.all(a.T@g>=cfg['target'])
  auth=np.maximum(a[c==3].sum(0),(~a[c==0]).sum(0));mv=a[c>=2].sum(0)
  assert np.all(auth<=cfg['d']) and np.all(mv>=cfg['rmin']) and np.all(mv<=cfg['g'])
  mask=pol.iloc[:,:24].any(axis=1)
  assert not (pol.Closed&~mask).any() and np.array_equal(f.sid,pol.index)
  assert int((pol.Reopen&~mask).sum())==det['entry']['Reopen']['outside']
  stop=timer();maxmem=peak()
 counts=dict(zip(pol.columns,mv.astype(int).tolist()))
 cols=sorted(pol.columns)
 data=pol[cols].sort_index()
 sig=hashlib.sha256(data.index.to_numpy(dtype='<i8').tobytes()+data.to_numpy(dtype=np.uint8).tobytes()).hexdigest()
 rec=dict(n=len(x),training=len(training),k=int(cfg['k']),authority=int(cfg['d']),minimum=int(cfg['rmin']),greedy=int(cfg['g']),target=int(cfg['target']),rate=int(cfg['rate']),raw_grade_adjustment=int(cfg['adjust']),fit=parts['fit'],proposals=ready-start-parts['fit']-parts['entry'],entry=parts['entry'],closed=durations[0],reopen=durations[1],verification=stop-ready,total=stop-start,baseline_mib=rss,peak_mib=maxmem,milp=len(statuses),nonzero=sum(v!=0 for v in statuses),final_nonzero=sum(int(z.get('status',0))!=0 for z in [*det['records'].values(),*det['entry'].values()]),signature=sig,outsiders=int((pol.Reopen&~mask).sum()),reopen_moves=int(counts['Reopen']),closed_moves=int(counts['Closed']),steps=int(det['entry']['Reopen']['steps']))
 print(Path(out).name,x.shape,round(rec['total'],3),round(maxmem,1),rec['nonzero'],rec['final_nonzero'],sig[:12],flush=True)
 pol.index.name='sid'
 if not Path(out+'.parquet').exists():
  pol.join(f.set_index('sid')[['cell','u','s']]).to_parquet(out+'.parquet')
 Path(out+'.json').write_text(json.dumps(rec,indent=2),encoding='utf-8')
if __name__=='__main__':run(*sys.argv[1:])