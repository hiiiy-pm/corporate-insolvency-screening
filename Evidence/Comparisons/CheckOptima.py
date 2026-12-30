"""Cross-check two score floors per screen using a direct integer model.
Only grouped input, decision tables and an independent integer solver are needed.
"""
import sys,argparse
from pathlib import Path
from ortools.sat.python import cp_model
sys.dont_write_bytecode=True
if not __debug__:raise RuntimeError("Run without -O")
root=Path(__file__).resolve().parent
arg=argparse.ArgumentParser()
arg.add_argument('package',nargs='?',type=Path,default=root.parent.parent)
arg.add_argument('--out',type=Path,default=root/'Data')
opt=arg.parse_args();out=opt.out;ev=opt.package.resolve()/'Evidence'
sys.path.insert(0,str(ev/'Decision'))
from Model import records,save,read_csv
policies={(r['key'],r['rule']):r for r in read_csv(out/'Policies.csv')}
checks=[]
costs=[]
for key,m,data in records():
    D,G,b=map(int,(m['d'],m['limit'],m['b']))
    K=sum(n for c,w,n in data if c<2)
    score0=sum(w*n for c,w,n in data if c<2)
    smax=0;need=K
    for c,w,n in sorted(data,key=lambda e:-e[1]):
        taken=min(n,need);smax+=taken*w;need-=taken
    def optimize(target,bycost=False):
        model=cp_model.CpModel()
        reassignment=model.new_int_var(0,K,'moves')
        extra=model.new_int_var(0,K-D,'additional')
        var=[model.new_int_var(0,n,'') for c,w,n in data]
        model.add(sum(var)==K)
        score=sum(w*v for (c,w,n),v in zip(data,var))
        model.add(reassignment==sum(v for (c,w,n),v in zip(data,var) if c>1))
        model.add(reassignment<=G)
        model.add(sum(n-v for (c,w,n),v in zip(data,var) if c==0)<=D+extra)
        model.add(sum(v for (c,w,n),v in zip(data,var) if c==3)<=D+extra)
        if target is None:
            model.add(extra==0)
            model.add(reassignment==int(m['r_fixed']))
            model.maximize(score)
        else:
            model.add(score>=target)
            model.add(reassignment<=D+b+extra)
            model.minimize((K+1)*(30*extra+19*reassignment)+extra if bycost else (K+1)*extra+reassignment)
        cp=cp_model.CpSolver();cp.parameters.num_search_workers=1
        cp.parameters.random_seed=98;cp.parameters.max_time_in_seconds=30
        assert cp.solve(model)==cp_model.OPTIMAL,key
        return cp.value(extra),cp.value(reassignment),cp.value(score)
    keep=optimize(None)[2]
    assert keep==score0+int(policies[key,'Keep']['gain'])
    for rule,target in [('Exact',(score0+smax+1)//2),('Matched',keep)]:
        extra,moves,_=optimize(target); r=policies[key,rule]
        assert (extra,moves)==(int(r['extra']),int(r['moves'])),key
        checks.append(dict(pop=m['pop'],key=key,rule=rule,score_floor=target,extra=extra,moves=moves,status='optimal'))
    e,t,_=optimize((score0+smax+1)//2,True)
    z=policies[key,'Cost']
    assert (e,t)==(int(z['extra']),int(z['moves'])),key
    costs.append(dict(pop=m['pop'],key=key,extra=e,moves=t,cost=300*e+190*t,status='optimal'))
save(out/'CheckCost.csv',costs)
print(len(costs),'cost-optimal solutions checked')
save(out/'IntegerCheck.csv',checks)
print(len(checks),'matched optima. Additional Keep-score maximizations',len(checks)//2)

