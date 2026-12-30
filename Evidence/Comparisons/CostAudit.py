"""Resource-cost diagnostic only. No value assigned to outcomes. Separate staff; beta=.90.
Units are illustrative. The exact and supported methods may use as many extra approvals
as needed, within the published move ceiling. A cost tie favors fewer approvals.
"""
import sys,argparse
from pathlib import Path
import pandas as pd
sys.dont_write_bytecode=True
if not __debug__:raise RuntimeError("Run without -O")
root=Path(__file__).resolve().parent
arg=argparse.ArgumentParser()
arg.add_argument('package',nargs='?',type=Path,default=root.parent.parent)
arg.add_argument('--out',type=Path,default=root/'Data')
opt=arg.parse_args();out=opt.out;ev=opt.package.resolve()/'Evidence'
sys.path.insert(0,str(ev/'Decision'))
from Model import Prefix,records,hull,save
costs=[(1,2,0),(1,1,0),(300,190,0),(2,1,0),(5,1,0),(10,1,0),(100,1,0),(2,1,1),(2,1,2)]
rows=[]
for key,m,items in records():
    p=Prefix(items);g=p.target();D,R,M=p.limits(g);b=int(m['b'])
    assert M<=int(m['limit'])
    y=p.curve(D,R,M,g);h,_=hull(y)
    x=p.solve(D,int(m['limit']),b,g)
    for a,v,c in costs:
        assert a>=c
        def cost(j):
            u=max(j,y[j]-D-b)
            r=y[j];rev=r-D-u
            assert 0<=rev<=b
            return (a*u+v*r+c*rev,u,r,rev)
        cap=cost(x); ca=min(cost(j) for j in range(x,len(y)));cp=min(cost(j) for j in h)
        assert ca<=cap and ca<=cp and cap[1]==x
        rows.append(dict(pop=m['pop'],key=key,approval=a,move=v,revision=c,
                cap_cost=cap[0],cap_extra=x,cap_moves=cap[2],min_cost=ca[0],cost_extra=ca[1],cost_moves=ca[2],cost_rev=ca[3],
                priced_cost=cp[0],cost_delta=cap[0]-ca[0],support_delta=cp[0]-ca[0],
                cap_losses=int(cap[0]>ca[0]),support_losses=int(cp[0]>ca[0])))
save(out/'CostByScreen.csv',rows)
tab=pd.DataFrame(rows).groupby(['pop','approval','move','revision']).sum(numeric_only=True).reset_index()
tab.to_csv(out/'Costs.csv',index=False,lineterminator='\n')
print(tab.query('pop=="history"').to_string(index=False))

