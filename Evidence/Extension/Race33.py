"""Four methods on identical ordered profiles. Python 3.12.
Use --run for 396 shuffled trials across 33 distinct inputs in three complete blocks.
"""
import os,sys,time,json,csv,subprocess,random,warnings
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
for env in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[env]='1'
root=Path(__file__).resolve().parent
src=root.parent/'Update/bench_input'
cfg=json.loads((src/'spec.json').read_bytes())
sys.path.insert(0,str(root.parent/'Original/Code'))
methods=('Core','Binary','Grouped','CP')
seconds=15
def worker(key,case,method,rep):
 import numpy as np, scipy, scipy.optimize as opt, psutil, Screening
 if method=="CP":
  from ortools.sat.python import cp_model
 from threadpoolctl import threadpool_limits
 spec=cfg[key];name='b' if case=='Floor' else 'a'
 a=np.loadtxt(src/f'{key}_{name}.csv',delimiter=',',dtype=np.int64,skiprows=1,ndmin=2)
 cell,s,v=np.repeat(a[:,:3],a[:,3],axis=0).T.copy()
 if case=='Jitter':
  seed=20261229+list(cfg).index(key)
  v=np.maximum(0,v+np.random.default_rng(seed).integers(-250,251,len(v)))
 k,z,d,m,rate=(spec[j]for j in ('k','z','d','m','rate'))
 cap=m if name=='b' else spec['g']
 assert len(s)==len(v)==len(cell)
 assert (cell<2).sum()==k
 real=opt.milp
 warnings.filterwarnings('ignore',message='Unrecognized options detected')
 def limited(*args,**kw):
  kw['options'].update(threads=1,mip_abs_gap=0.0)
  return real(*args,**kw)
 opt.milp=limited
 proc=psutil.Process()
 rec=dict(screen=key,case=case,method=method,rep=rep,n=len(v),cap=cap,budget_s=seconds,scipy=scipy.__version__)
 with threadpool_limits(1):
  resident=proc.memory_info().rss/2**20
  print(json.dumps({**rec,'rss0':resident,'pid':os.getpid()}),flush=True)
  start=time.perf_counter()
  if method=='CP':
   obj=(cap-m+1)*(v-rate*(cell>=2))-(cell>=2)
   model=cp_model.CpModel()
   p=len(cell)
   bits=[model.new_bool_var("") for _ in range(p)]
   for idx,sign,limit in [(np.arange(p),'=',k),(np.flatnonzero(cell==0),'>=',max(0,int((cell==0).sum())-d)),(np.flatnonzero(cell==3),'<=',d),(np.flatnonzero(cell>=2),'<=',cap)]:
    lhs=cp_model.LinearExpr.sum([bits[i] for i in idx])
    model.add(lhs==limit if sign=='=' else lhs<=limit if sign=='<=' else lhs>=limit)
   model.add(cp_model.LinearExpr.weighted_sum(bits,s.tolist())>=z)
   model.maximize(cp_model.LinearExpr.weighted_sum(bits,obj.tolist()))
   cp=cp_model.CpSolver()
   cp.parameters.num_search_workers=1
   cp.parameters.random_seed=0
   cp.parameters.max_time_in_seconds=seconds
   cp.parameters.absolute_gap_limit=0
   code=cp.solve(model)
   node=cp.num_branches
   status=0 if code==cp_model.OPTIMAL else 1
   pick=None
   upper=None
   if code in (cp_model.OPTIMAL,cp_model.FEASIBLE):
    pick=np.array([cp.boolean_value(b) for b in bits],dtype=bool)
    calc=int(obj[pick].sum())
    upper=int(np.floor(cp.best_objective_bound+1e-5))
   else:
    assert code==cp_model.UNKNOWN,cp.status_name(code)
  elif method=='Core':
   pick,res=Screening.PricedSelection(cell,s,k,z,d,cap,m).solve(v,rate,seconds)
   upper=res['solver_ub'];status=res['status'];p=res['variables']
   calc=res['achieved'];node=res['mip_nodes']
  else:
   obj=(cap-m+1)*(v-rate*(cell>=2))-(cell>=2)
   if method=='Grouped':
    unique,inv,bounds=np.unique(np.column_stack([cell,s,obj]),axis=0,return_inverse=True,return_counts=True)
    inv=inv.ravel()
    b,q,u=unique.T
   else:
    b,q,u=cell,s,obj;bounds=np.ones(len(cell),dtype=np.int64)
   p=len(b)
   mat=np.vstack([np.ones(p),b==0,b==3,b>=2,q])
   cond=opt.LinearConstraint(mat,[k,max(0,(cell==0).sum()-d),-np.inf,-np.inf,z],[k,np.inf,d,cap,np.inf])
   sol=opt.milp(-u.astype(float),integrality=1,bounds=opt.Bounds(0,bounds),constraints=cond,options=dict(time_limit=seconds,mip_rel_gap=0.0))
   status=sol.status;node=sol.mip_node_count
   upper=int(np.floor(-sol.mip_dual_bound+1e-5)) if sol.mip_dual_bound is not None and np.isfinite(sol.mip_dual_bound) else None
   pick=None
   if sol.x is not None:
    c=np.rint(sol.x).astype(np.int64)
    assert (c>=0).all() and (c<=bounds).all()
    calc=int(c@u)
    if method=='Binary':pick=c.astype(bool)
    else:
     order=np.argsort(inv,kind='stable')
     ranks=np.arange(len(cell))-np.repeat(np.cumsum(bounds)-bounds,bounds)
     pick=np.zeros(len(cell),bool);pick[order]=ranks<np.repeat(c,bounds)
  elapsed=time.perf_counter()-start
  mem=proc.memory_info()
  if hasattr(mem,'peak_wset'):peak=mem.peak_wset/2**20
  else:
   import resource
   peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(2**20 if sys.platform=='darwin' else 1024)
  rec.update(seconds=elapsed,rss0=resident,peak_mib=peak,status=int(status),vars=int(p),nodes=node,bound=upper,feasible=0,objective=None,moves=None,net=None,gap=None,archive_equal=None)
  if pick is not None:
   mv=int((cell[pick]>=2).sum())
   assert pick.sum()==k and m<=mv<=cap and ((cell==0)&~pick).sum()<=d and ((cell==3)&pick).sum()<=d and s[pick].sum()>=z
   net=int(v[pick].sum())-rate*mv
   value=(cap-m+1)*net-mv
   assert value==calc
   rec.update(feasible=1,objective=value,moves=mv,net=net,gap=None if upper is None else max(0,upper-value),archive_equal=int(net==spec[name+'_obj']) if case!='Jitter' else None)
 print(json.dumps(rec,default=int))
def run(out,methods=methods):
 ts=[];rng=random.Random(202612293)
 def sha(k,n):return (src/(k+'_'+n+'.csv')).read_bytes()
 for j in range(1,4):
  jobs=[(key,case,method,j) for case in ('Regular','Floor','Jitter') for key in cfg if not (case=='Floor' and cfg[key]['m']==cfg[key]['g'] and sha(key,'a')==sha(key,'b')) for method in methods]
  assert len(jobs)==132
  rng.shuffle(jobs);ts.extend(jobs)
 def single(arg):
  import psutil
  child=subprocess.Popen([sys.executable,'-B',__file__]+list(map(str,arg)),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf8',errors='replace')
  ready=child.stdout.readline()
  if not ready:raise RuntimeError((arg,child.stderr.read()[-1200:]))
  pre=json.loads(ready)
  deadline=time.perf_counter()+seconds
  proc=psutil.Process(pre.pop('pid'))
  peak=pre['rss0']
  while child.poll() is None:
   try:
    b=proc.memory_info()
    peak=max(peak,getattr(b,'peak_wset',b.rss)/2**20)
   except psutil.NoSuchProcess:break
   if time.perf_counter()>=deadline:
    try:proc.kill()
    except psutil.NoSuchProcess:pass
    break
   time.sleep(.04)
  stdout,stderr=child.communicate()
  if stdout.strip():
   rec=json.loads(stdout.strip().splitlines()[-1])
   if rec['seconds']<=seconds:return rec
   peak=max(peak,rec['peak_mib'])
  elif time.perf_counter()<deadline:raise RuntimeError((arg,stderr[-1000:]))
  pre.update(seconds=seconds,peak_mib=peak,status=9,vars=None,nodes=None,bound=None,feasible=0,objective=None,moves=None,net=None,gap=None,archive_equal=None)
  return pre
 with ThreadPoolExecutor(max_workers=4) as pool,out.open('w',newline='',encoding='utf8')as file:
  for i,row in enumerate(pool.map(single,ts),1):
   if i==1:
    writer=csv.DictWriter(file,fieldnames=list(row));writer.writeheader()
   writer.writerow(row);file.flush()
   if not i%12 or row['status'] or row['gap'] or row['archive_equal']==0:print(i,row['screen'],row['case'],row['method'],row['status'],row['gap'],row['archive_equal'],flush=True)
if __name__=='__main__':
 if len(sys.argv)==5:worker(*sys.argv[1:4],int(sys.argv[4]))
 elif sys.argv[1:]==['--run']:run(root/'Interleaved.csv')
 else:print('Run python Race33.py --run to write Interleaved.csv.')
