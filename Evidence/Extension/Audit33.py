"""Post-benchmark verification for instances without a completed comparator.
Uses Core's dual prices, rebuilt bounds, and CP-SAT for strict improvement.
These conditional verification calls do not enter the timing comparison.
"""
import sys,json,os
from pathlib import Path
for env in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[env]='1'
import numpy as np,pandas as pd,scipy.optimize
import subprocess
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'Original'/'Code'))
from Screening import PricedSelection
spec=json.loads((root.parent/'Update/bench_input/spec.json').read_bytes())
def audit(key,case,incumbent):
 cfg=spec[key]
 nm='b' if case=='Floor' else 'a'
 a=np.loadtxt(root.parent/f'Update/bench_input/{key}_{nm}.csv',delimiter=',',dtype=np.int64,skiprows=1,ndmin=2)
 c,s,v=np.repeat(a[:,:3],a[:,3],axis=0).T.copy()
 if case=='Jitter':
  v=np.maximum(0,v+np.random.default_rng(20261229+list(spec).index(key)).integers(-250,251,len(v)))
 k,z,d,m,rate=(cfg[i]for i in ('k','z','d','m','rate'))
 cap=m if case=='Floor' else cfg['g']
 l=max(0,int((c==0).sum())-d)
 u=(cap-m+1)*(v-rate*(c>=2))-(c>=2)
 solver=PricedSelection(c,s,k,z,d,cap,m)
 x,r=solver.solve(v,rate,15)
 assert x.sum()==k and (x&(c==0)).sum()>=l and (x&(c==3)).sum()<=d
 assert (x&(c>=2)).sum()<=cap and sum(map(int,s[x]))>=z and sum(map(int,u[x]))==incumbent
 b,p=int(r['den']),int(r['num'])
 t0,t,t2,t3=map(int,[r['p0'],r['p1'],r['p2'],r['p3']])
 assert b>0 and p>=0 and t0<=t<=t2<=t3
 residual=[b*int(i)+p*int(j)-[t0,t,t2,t3][int(h)]for i,j,h in zip(u,s,c)]
 bd=k*t-l*(t-t0)+cap*(t2-t)+d*(t3-t2)-p*z+sum(max(0,a)for a in residual)
 gap=bd-b*(incumbent+1)
 result='dual';items=0
 if gap>=0:
  fixed=np.array([a>gap for a in residual])
  ids=np.array([i for i,a in enumerate(residual) if abs(a)<=gap],dtype=int)
  items=len(ids)
  checks=[]
  for j,arr,lim,op in [('slots',np.ones_like(s),k,'='),('lo',c==0,l,'>='),('far',c==3,d,'<='),('moves',c>=2,cap,'<='),('grade',s,z,'>=')]:
   rhs=lim-sum(map(int,arr[fixed]))
   checks.append([list(map(int,arr[ids])),op,rhs])
  checks.append([list(map(int,u[ids])),">=",incumbent+1-sum(map(int,u[fixed]))])
  sub=subprocess.run([sys.executable,"-B",str(root.parent/"Update/Strict.py")],input=json.dumps(checks),capture_output=True,text=True)
  if sub.returncode:raise RuntimeError((sub.returncode,sub.stderr))
  result=sub.stdout.strip()
 return dict(screen=key,case=case,value=incumbent,num=p,den=b,p0=t0,p1=t,p2=t2,p3=t3,scaled_upper=bd,unfixed=items,improvement=result)
if __name__=='__main__':
 data=pd.read_csv(root/'Interleaved.csv')
 rows=[]
 for (k,v),df in data.loc[data.status.eq(0)].groupby(['screen','case']):
  if df.method.nunique()==1:
   assert set(df.method)=={'Core'} and df.objective.nunique()==1
   row=audit(k,v,int(df.objective.iloc[0]))
   print(row,flush=True)
   rows.append(row)
 pd.DataFrame(rows).to_csv(root/'Checked33.csv',index=False)