"""Fixed-budget secondary problem. Run --measure to replace the one-pass ablation log."""
from Benchmark import *
import pandas as pd
sys.path.insert(0,str(src/'Original/Code'))
from Screening import PricedSelection
def instance(screen,case):
    root=src/'Update/bench_input'
    specs=json.loads((root/'spec.json').read_bytes())
    spec=specs[screen]
    suffix='b' if case=='Floor' else 'a'
    a=np.loadtxt(root/f'{screen}_{suffix}.csv',delimiter=',',skiprows=1,dtype=np.int64,ndmin=2)
    cell,s,v=np.repeat(a[:,:3],a[:,3],axis=0).T.copy()
    if case=='Jitter':
        v=np.maximum(0,v+np.random.default_rng(20261229+list(specs).index(screen)).integers(-250,251,len(v)))
    k,z,d,m,rate=(spec[j] for j in ('k','z','d','m','rate'))
    cap=m if case=='Floor' else spec['g']
    return cell,s,k,z,d,cap,m,(cap-m+1)*(v-rate*(cell>=2))-(cell>=2)
def compute(ins,mode,optimum):
    c,s,k,z,d,h,m,u=ins
    mark=time.perf_counter()
    A=PricedSelection(c,s,k,z,d,h,m)
    ids=np.arange(len(c));fixed=np.array([],int);lb=-10**18
    bound=None
    if mode!='Groups':
        (_,lb,pick),a,b,_=A.support(u)
        _,loss,prices,UB=A.oracle(b*u+a*s,s,True)
        bound=(UB-a*z)//b
        assert lb<=optimum<=bound
        if mode=='Price' or bound<=lb:
            return int(bound==lb),0,len(c),lb,bound,time.perf_counter()-mark
        allowance=UB-a*z-b*(lb+1)
        fixed=np.flatnonzero(loss>allowance)
        ids=np.flatnonzero(abs(loss)<=allowance)
    if len(ids)==0:
        assert lb==optimum
        return 1,0,0,lb,lb,time.perf_counter()-mark
    M=np.stack((c[ids],s[ids],u[ids]),axis=1)
    if mode!='Singles':M,N=np.unique(M,axis=0,return_counts=True)
    else:N=np.ones(len(ids))
    C,S,U=M.T;cf=c[fixed]
    Aeq=np.vstack((np.ones(len(U)),C==0,C==3,C>=2,S))
    low=[k-len(cf),int((c==0).sum())-d-int((cf==0).sum()),-np.inf,-np.inf,z-int(s[fixed].sum())]
    high=[k-len(cf),np.inf,d-int((cf==3).sum()),h-int((cf>=2).sum()),np.inf]
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        res=milp(-U.astype(float),integrality=1,bounds=Bounds(0,N),constraints=LinearConstraint(Aeq,low,high),
            options={'threads':1,'time_limit':2.,'mip_rel_gap':0.,'mip_abs_gap':0.})
    if res.x is not None:
        x=np.rint(res.x).astype('int64')
        assert (x>=0).all() and (x<=N).all() and (Aeq@x>=low).all() and (Aeq@x<=high).all()
        lb=max(lb,int(u[fixed].sum()+x@U))
    proved=res.status in (0,2) or (bound is not None and bound==lb)
    if proved:assert lb==optimum,(lb,optimum)
    return int(proved),len(U),len(ids),lb,bound,time.perf_counter()-mark
def measure():
    import subprocess,concurrent.futures
    t=pd.read_csv(src/'Bilateral/RepeatRace.csv')
    goals=t.query("method=='Core'").groupby(['screen','case']).objective.first()
    tasks=[(k,g,mode) for k,g in goals.items() for mode in ('Groups','Price','Singles','Both')]
    random.Random(58).shuffle(tasks);rows=[]
    def Job(t):
        (k,q),val,method=t
        try:
            raw=subprocess.check_output([sys.executable,'-B',__file__,'--case',str(k),str(q),method,str(int(val))],timeout=9)
            sol,n,f,lb,ub,s=json.loads(raw)
        except subprocess.TimeoutExpired:
            sol,n,f,lb,ub,s=0,None,None,None,None,9.
        return dict(screen=k,case=q,method=method,proved=sol,variables=n,free=f,achieved=lb,price_bound=ub,elapsed=s)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for it,row in enumerate(pool.map(Job,tasks),1):
            rows.append(row)
            if it%12==0:print(it,flush=True)
    save(here/'Ablation.csv',rows)
if __name__=='__main__':
    if '--case' in sys.argv:
        k,q,method,val=sys.argv[2:]
        print(json.dumps(compute(instance(k,q),method,int(val)),default=int))
        sys.exit(0)
    if '--measure' in sys.argv:measure()
    t=pd.read_csv(here/'Ablation.csv');assert len(t)==132
    print(t.groupby('method').agg({'proved':'sum','variables':'median','elapsed':'median'}))
    r=pd.read_csv(src/'Bilateral/RepeatRace.csv')
    w=r.query("method=='Core'").groupby(['screen','case']).objective.first()
    assert all(a.achieved==w[a.screen,a.case] for a in t.itertuples() if a.proved)
    r['limited']=np.where(r.status==0,r.seconds,15.)
    print(r.groupby(['screen','case','method']).limited.median().unstack().median())
