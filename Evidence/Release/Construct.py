"""Matched output timing and feasible witnesses. Run with --measure on a disposable copy.
All list positions are anonymous labels in the expanded grouped instance.
"""
from pathlib import Path
import sys,os,time,random,json,platform
for k0 in ('MKL_NUM_THREADS','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k0]='1'
from bisect import bisect_left
from ortools.sat.python import cp_model
import pandas as pd,numpy as np
import ortools
root=Path(__file__).resolve().parent;dest=root/'tables'
sys.path.insert(0,str(root.parent/'Decision'))
from Model import Prefix,records,hull,save,from_chord
def build(p,cap,actual,r,target,H,b):
    # Use the same deterministic maximum-grade tie rule for all solvers.
    c=p.c;K=p.K; start=np.cumsum([0]+[len(a) for a in c]); n=start[-1]
    L=np.arange(n)<K;T=L.copy();S=L.copy();h=r-actual
    assert 0<=h<=b and r<=H and cap<=actual<=r
    for near,far,incoming in [(1,0,False),(2,3,True)]:
        def pos(j):
            a=np.arange(start[j],start[j+1])
            return a[::-1] if incoming else a
        # Prefix counts already resolve equal gains in favor of near positions.
        nf=min(cap,int(p.pools[int(incoming)][1][r]))
        T[pos(far)[:nf]]=incoming
        selected=pos(near)[:r-nf]
        T[selected]=incoming
        S[selected[:h]]=incoming
    delta=int(sum(int(a[T[start[j]:start[j+1]]].sum()) for j,a in enumerate(c)))-p.inc
    assert delta==p.gain(cap,r)>=target
    assert T.sum()==S.sum()==K and (T&~L).sum()==r and (T&~S).sum()==actual and (S&~L).sum()==h
    assert np.array_equal(S[:start[1]],L[:start[1]]) and not S[start[3]:].any()
    return delta
def cp(data,D,H,b):
    k=sum(n for c,v,n in data if c<2)
    inc=sum(v*n for c,v,n in data if c<2)
    left=k;best=0
    for c,v,n in sorted(data,key=lambda t:-t[1]):
        h=min(left,n);best+=h*v;left-=h
    model=cp_model.CpModel()
    x=model.new_int_var(0,k-D,'x')
    var=[model.new_int_var(0,n,'') for c,v,n in data]
    m=model.new_int_var(0,H,'m')
    model.add(sum(var)==k)
    model.add(m==sum(a for a,(c,v,n) in zip(var,data) if c>=2))
    model.add(sum(n-a for a,(c,v,n) in zip(var,data) if c==0)<=D+x)
    model.add(sum(a for a,(c,v,n) in zip(var,data) if c==3)<=D+x)
    model.add(m<=D+x+b)
    model.add(sum(v*a for a,(c,v,n) in zip(var,data))>=(inc+best+1)//2)
    model.minimize(x*(k+1)+m)
    solver=cp_model.CpSolver();solver.parameters.random_seed=12;solver.parameters.num_search_workers=1
    solver.parameters.max_time_in_seconds=15
    assert solver.solve(model)==cp_model.OPTIMAL
    return solver.value(x),solver.value(m)
def prepare(data,D):
    p=Prefix(data);goal=p.target()
    y=p.curve(D,p.moves(p.K,goal),p.moves(D,goal),goal)
    h=hull(y)[0]
    return p,goal,h,[y[j] for j in h]
def run(data,D,H,b,method,context=None):
    probes=0;cert=False;lower=False
    if method in ('Direct','CP'):
        if method=='CP':x,r=cp(data,D,H,b)
        p=Prefix(data);goal=p.target()
        if method=='Direct':
            x=p.solve(D,H,b,goal);r=p.moves(D+x,goal)
        prof=x;cert=True;lower=True
    else:
        p,goal,h,m=context if context is not None else prepare(data,D)
        pos=bisect_left(range(len(h)),0,key=lambda t:D+h[t]+b-m[t])
        if method=='Recover':
            if pos==0:x=0
            else:
                a,c=h[pos-1:pos+1];l,v=m[pos-1:pos+1];den=c-a+l-v
                x=a+((l-D-b-a)*(c-a)+den-1)//den
            prof=x;r=p.moves(D+x,goal);cert=True;lower=True
        else:
            # Find the best priced assignment with supplementary permissions.
            x,r,prof=min((max(j,t-D-b),t,j) for j,t in zip(h,m))
            cert=(x==0)
            lower=cert
            if method!='Amended':
                for _ in range(int(method[-1])):
                    if x==0:break
                    probes+=1;d=D+x-1
                    if not p.crosses(d,min(H,d+b),goal):
                        cert=True;break
                    x-=1;cert=x==0
                # Reselect at the returned cap, including ties in the number of approvals.
                prof=x;r=p.moves(D+x,goal)
                lower=cert
    score=build(p,D+prof,D+x,r,goal,H,b)
    return dict(extra=int(x),moves=int(r),gain=int(score),profile_cap=int(D+prof),
                certified=int(lower),probes=probes)
def measure():
    jobs={k:(z,*[int(rec[s]) for s in ('d','limit','b')]) for k,rec,z in records()}
    tasks=[];logs=[];rng=random.Random(5068)
    for repeat in range(1,4):
        keys=list(jobs);rng.shuffle(keys)
        for k in keys:
            data,D,H,b=jobs[k]
            tasks=[('cold',m) for m in ['CP','Direct','Recover','Amended','Probe1','Probe2']]
            tasks+=[('cached',m) for m in ['Recover','Amended','Probe1','Probe2','Direct']]
            rng.shuffle(tasks)
            start=time.perf_counter_ns()
            ctx=prepare(data,D)
            setup=time.perf_counter_ns()-start
            for regime,m in tasks:
                start=time.perf_counter_ns()
                if regime=='cached' and m=='Direct':
                    p,g=ctx[:2];x=p.solve(D,H,b,g);r=p.moves(D+x,g)
                    s=build(p,D+x,D+x,r,g,H,b)
                    z=dict(extra=x,moves=r,gain=s,profile_cap=x+D,certified=1,probes=0)
                else:z=run(data,D,H,b,m,ctx if regime=='cached' else None)
                elapsed=time.perf_counter_ns()-start
                logs.append(dict(key=k,trial=repeat,regime=regime,method=m,ns=elapsed,setup_ns=setup,**z))
        print('completed',repeat,len(logs),flush=True)
    save(root/'TrialTimes.csv',logs)
    (root/'Timing.json').write_text(json.dumps(dict(architecture=platform.processor(),platform=platform.platform(),
       python=platform.python_version(),numpy=np.__version__,ortools=ortools.__version__,seed=5068,trials=3,threads=1),indent=2))
def verify():
    logs=pd.read_csv(root/'TrialTimes.csv',dtype={'key':str})
    assert len(logs)==198*3*11 and not logs.duplicated(['key','method','regime','trial']).any()
    cases=pd.read_csv(dest/'Cases.csv',dtype={'key':str}).set_index('key')
    rows=[]
    for k,rec,data in records():
        D,H,b=map(int,[rec['d'],rec['limit'],rec['b']]);r=cases.loc[k]
        for mode in ['Direct','Recover','Amended','Probe1','Probe2','CP']:
            x=run(data,D,H,b,mode)
            if mode=='Amended':assert (x['extra'],x['moves'])==(r.amended,r.amend_moves)
            elif mode.startswith('Probe'):assert x['extra']==max(r.amended-int(mode[-1]),r.exact)
            else:assert (x['extra'],x['moves'])==(r.exact,r.exact_moves)
            if x['certified']:assert x['extra']==r.exact and x['moves']==r.exact_moves
            rows.append(dict(key=k,method=mode,pop=r['pop'],**x))
    a=pd.DataFrame(rows);save(dest/'Construction.csv',rows)
    z=logs.merge(a,on=['key','method'],suffixes=('','_fresh'),validate='m:1')
    for c in ('extra','moves','profile_cap','gain','certified','probes'):assert (z[c]==z[c+'_fresh']).all()
    med=z.groupby(['pop','method','regime','key'],as_index=False).ns.median()
    pack=[]
    for sample,keys in [('all',cases.index),('history',cases.query("pop=='history'").index),('residual',cases.query("pop=='history' and gap>0").index)]:
        for (regime,mode),q in med[med.key.isin(keys)].groupby(['regime','method']):
            v=a[(a.method==mode)&a.key.isin(keys)]
            pack.append(dict(sample=sample,mode=mode,regime=regime,n=len(q),ms=q.ns.median()/1e6,p90=q.ns.quantile(.9)/1e6,extra=v.extra.sum(),moves=v.moves.sum(),probes=v.probes.sum(),cert=v.certified.sum()))
    save(dest/'ConstructionTime.csv',pack)
    print(pd.DataFrame(pack).query("sample=='history'").to_string(index=False))
if __name__=='__main__':
    if not __debug__:raise RuntimeError('keep assertions enabled')
    if '--measure' in sys.argv:measure()
    verify()
