"""Compute individual reach and joint coverage using grouped inputs and independent integer checks."""
from pathlib import Path
import pandas as pd,numpy as np,sys,json
from scipy.optimize import Bounds,LinearConstraint,milp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"Original"/"Code"))
from Screening import roster_bounds
P=Path(__file__).resolve().parent
def prepare():
 from Retest import getcases,events,groups
 hist=[]
 cases=getcases(True)
 for g in groups:
  f=pd.read_parquet(P/f'run2026_{g}_1.parquet')
  le,_=events(f,pd.Timestamp('2026-10-10'),cases,60,77)
  z=f[['cell','s']].assign(early=(le>30).astype(int),outside=(~f.iloc[:,:24].any(axis=1)).astype(int),minimum=f.Minimum.astype(int))
  hist.append(z.groupby(['cell','s','early','outside']).minimum.agg(['size','sum']).reset_index().assign(group=g))
 pd.concat(hist,ignore_index=True).to_csv(P/'OpportunityCells.csv',index=False)
def solve(x,k,d,m,cap,target,restrict=False,required=None):
 n=x['size'].to_numpy().copy();n0=n[x.cell==0].sum()
 if restrict:n[x.outside==1]=0
 lb=np.zeros(len(n))
 if required is not None:lb[required]=1
 A=np.stack([np.ones(len(n)),x.cell==0,x.cell==3,x.cell>=2,x.s])
 r=milp(-x.early.astype(float).to_numpy(),integrality=1,bounds=Bounds(lb,n),constraints=LinearConstraint(A,[k,n0-d,0,m,target],[k,n0,d,cap,np.inf]),options={'mip_rel_gap':0})
 if r.status==2:return -1
 assert r.status==0,r.message
 sel=np.rint(r.x).astype(np.int64)
 assert np.all(sel>=lb) and np.all(sel<=n) and sel.sum()==k and np.dot(sel,x.s)>=target
 assert n0-sel[x.cell==0].sum()<=d and sel[x.cell==3].sum()<=d and m<=sel[x.cell>=2].sum()<=cap
 return int(np.dot(sel,x.early))
def verify():
 df=pd.read_csv(P/'OpportunityCells.csv')
 bench=pd.read_csv(P/'Benchmarks.csv')
 r=[]
 for g,z in df.groupby('group'):
  x=z.reset_index(drop=True);c=bench[(bench.group==g)&(bench.year==2026)].iloc[0]
  k,d,m,b,v=[int(c[n]) for n in ['k','authority','minimum','greedy','target']]
  t=roster_bounds([(a.cell,a.s,a.early,a.size,a.sum,a.size*a.outside) for a in x.itertuples()],k,d,m,b,v)
  missed=x.early.eq(1)&x.outside.eq(1)
  for j,(limit,cap) in enumerate([('min',m),('cap',b)]):
   ok=(x.s.to_numpy()>=t[j][x.cell.to_numpy()])
   for i in x.index[missed]:
    assert ok[i]==(solve(x,k,d,m,cap,v,required=i)>=0)
   r.append(dict(group=g,limit=limit,outside=int(x['size'][missed].sum()),reachable=int(x['size'][missed&ok].sum()),inside_best=solve(x,k,d,m,cap,v,True),full_best=solve(x,k,d,m,cap,v)))
 out=pd.DataFrame(r)
 print(out.to_string(index=False));print(out.groupby('limit').sum(numeric_only=True))
 out.to_csv(P/'Opportunity.csv',index=False)
if __name__=='__main__':
 if 'prepare' in sys.argv:prepare()
 verify()