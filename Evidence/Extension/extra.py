"""Verify equal optimization inputs, confirm partial-identification bounds by LP and check reporting totals."""
from pathlib import Path
import numpy as np, pandas as pd, json, hashlib
from scipy.optimize import linprog
g=Path(__file__).resolve().parent
u=g.parent/'Update'
y=u/'bench_input'
spec=json.loads((y/'spec.json').read_bytes())
rows=[]
for i,(key,c)in enumerate(spec.items()):
 for lab in ['Regular','Floor','Jitter']:
  v=np.loadtxt(y/(key+('_b.csv'if lab=='Floor'else '_a.csv')),skiprows=1,dtype=np.int64,delimiter=',',ndmin=2)
  cell,s,val=np.repeat(v[:,:3],v[:,3],axis=0).T.copy()
  if lab=='Jitter':val=np.maximum(0,val+np.random.default_rng(20261229+i).integers(-250,251,len(val)))
  cap=c['m'if lab=='Floor'else'g']
  inputs=np.array([c[k]for k in ['k','z','d','m','rate']]+[cap],dtype='<i8')
  obj=(cap-c['m']+1)*(val-(cell>=2)*c['rate'])-(cell>=2).astype(int)
  order=np.lexsort((obj,s,cell))
  co=np.column_stack([cell,s,obj])[order].astype('<i8')
  unique=hashlib.sha256(inputs.tobytes()+co.tobytes()).hexdigest()
  rows.append(dict(key=key,configuration=lab,cap=cap,signature=unique))
r=pd.DataFrame(rows);print('unique signatures',r.signature.nunique())
print(r[r.duplicated('signature',keep=False)][['key','configuration','cap']].to_string(index=False))
assert r.signature.nunique()==33
r.to_csv(g/'signatures.csv',index=False)
ll=pd.read_csv(g/'history_checks.csv').query("flag==1").loss31.to_numpy()
b=pd.read_csv(g/'bounds.csv')
for j in range(73):
 for sign,field in [(1,'hi'),(-1,'lo')]:
  sol=linprog(ll*sign,A_eq=np.ones((1,len(ll))),b_eq=[j],bounds=(0,1),method='highs')
  assert sol.success and abs(2-sol.fun*sign-b.at[j,field])<1e-9
print('LP checks',len(b)*2)
for weights in [ll, pd.read_csv(g/'timeline.csv').loss31.to_numpy()]:
 prob=np.array([1.])
 for amt in weights[weights>0]:
  one=np.zeros(amt+1);one[0]=.8;one[-1]=.2
  prob=np.convolve(prob,one)
 print('win tie loss',sum(prob[:2]),prob[2],sum(prob[3:]))
data=pd.read_csv(u/'Matched.csv').groupby(['policy','against'])[['ins','outs','gain','lost','move_diff']].sum()
data.to_csv(g/'paired.csv');print(data)
allf=pd.read_csv(u/'Flex.csv')
print(allf.query('gain>0')[['screen','pct','tier','price','closed_moves','reopen_moves','gain']])
assert pd.read_csv(u/'Audit.csv').improvement.eq('INFEASIBLE').sum()==8
