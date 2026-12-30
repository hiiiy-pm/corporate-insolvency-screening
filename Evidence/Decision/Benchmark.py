"""Measure from grouped grades to the minimum extra permissions. Work in a disposable copy."""
import os,sys
for k in ('MKL_NUM_THREADS','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
from Model import *
import math,random,time,platform,warnings
from scipy.optimize import milp, Bounds, LinearConstraint
from ortools.sat.python import cp_model
def solve(data,D,H,b,mode):
    # No known optimum enters a model or solver. Rebuild the halfway target.
    if mode=='Prefix':
        p=Prefix(data);return 'optimal',p.solve(D,H,b,p.target()),None
    if mode=='Sweep':
        p=Prefix(data);g=p.target();R=p.moves(p.K,g);M=p.moves(D,g)
        y=p.curve(D,R,M,g);ix,_=hull(y)
        return 'optimal',from_chord(y,ix,D,b),None
    if mode=='Binary':
        data=[(c,v,1) for c,v,n in data for _ in range(n)]
    c,v,n=np.asarray(data,dtype=np.int64).T
    K=sum(int(z) for j,w,z in data if j<2)
    s0=sum(w*z for j,w,z in data if j<2);left=K;high=0
    for _,w,num in sorted(data,key=lambda a:-a[1]):
        q=min(left,num);high+=q*w;left-=q
        if not left:break
    floor=(s0+high+1)//2
    n0=int(n[c==0].sum())
    if mode=='CP':
        model=cp_model.CpModel();x=model.new_int_var(0,K-D,'x')
        var=[model.new_int_var(0,a,'') for a in n]
        model.add(sum(var)==K);model.add(sum(int(w)*z for w,z in zip(v,var))>=floor)
        S=lambda fn:sum(z for a,z in zip(c,var) if fn(a))
        r=S(lambda a:a>=2)
        model.add(r<=H);model.add(r<=D+x+b)
        model.add(n0-S(lambda a:a==0)<=D+x);model.add(S(lambda a:a==3)<=D+x)
        model.minimize(x);solver=cp_model.CpSolver()
        cfg=solver.parameters;cfg.num_search_workers=1;cfg.random_seed=61;cfg.max_time_in_seconds=2.
        result=solver.solve(model)
        ok=result in (cp_model.FEASIBLE,cp_model.OPTIMAL)
        return ('optimal' if result==cp_model.OPTIMAL else 'limit'),(solver.value(x) if ok else None),solver.best_objective_bound
    # Independent grouped MILP, disaggregated binary assignment, or relaxation.
    A=np.column_stack((np.stack([np.ones(len(c)),v,c>=2,c>=2,c==0,c==3]),[0,0,0,-1,1,-1]))
    low=[K,floor,-np.inf,-np.inf,n0-D,-np.inf];upp=[K,np.inf,H,D+b,np.inf,D]
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore',message='Unrecognized options.*')
        res=milp(np.r_[np.zeros(len(c)),1.],integrality=0 if mode=='LP' else 1,
            bounds=Bounds(0,np.r_[n,K-D]),constraints=LinearConstraint(A,low,upp),
            options={'threads':1,'time_limit':2.,'mip_rel_gap':0.})
    val=None if res.fun is None else (math.ceil(res.fun-1e-7) if mode=='LP' else round(res.fun))
    return ('optimal' if res.success else 'limit'),val,(res.fun if mode=='LP' else getattr(res,'mip_dual_bound',None))
def run(reps):
    import scipy,ortools
    data=list(records());random.Random(123).shuffle(data)
    tasks=[];results=[]
    for key,r,items in data:
        n=sum(z for i,v,z in items)
        for mode in ['Prefix','Sweep','MILP','LP','CP']+(['Binary'] if n<=2000 else []):
            for trial in range(1,reps+1):tasks.append((key,r,items,mode,trial,n))
    random.Random(784).shuffle(tasks)
    for j,(key,r,items,mode,trial,n) in enumerate(tasks):
        d,h,b=map(int,(r['d'],r['limit'],r['b']))
        start=time.perf_counter_ns()
        stat,val,bound=solve(items,d,h,b,mode)
        ns=time.perf_counter_ns()-start
        optimum=int(r['extra'])
        if stat=='optimal' and val!=optimum:raise AssertionError((key,mode,val,bound,optimum))
        results.append(dict(key=key,pop=r['pop'],n=n,groups=len(items),method=mode,trial=trial,status=stat,
                            extra=val,bound=bound,reference=optimum,elapsed_ns=ns))
        if not (j+1)%250:print(j+1,len(tasks),flush=True)
    save(here/'Times.csv',results)
    (here/'Machine.json').write_text(json.dumps(dict(cpu=platform.processor(),system=platform.platform(),python=platform.python_version(),
        scipy=scipy.__version__,ortools=ortools.__version__,numpy=np.__version__,order_seed=784,threads=1,seconds_limit=2,repetitions=reps),indent=2))
def summarize():
    import pandas as pd
    df=pd.read_csv(here/'Times.csv',dtype={'key':str})
    ref={k:int(v['extra']) for k,v,_ in records()}
    assert (df.reference==df.key.map(ref)).all() and not df.duplicated(['method','key','trial']).any()
    assert (df.query('status=="optimal"').extra==df.query('status=="optimal"').reference).all()
    for (name,g) in df.groupby('method'):
        z=g.query('status=="optimal"')
        print(name,len(g),len(z),g.key.nunique(),'repeat medians ms / all trials',
            g.groupby('key').elapsed_ns.median().quantile([.5,.9,1]).values/1e6,
            'small',g.query('n<=2000').groupby('key').elapsed_ns.median().median()/1e6)
if __name__=='__main__':
    if '--measure' in sys.argv:run(3)
    summarize()
