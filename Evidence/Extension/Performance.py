"""Preserve all randomized trial records. Use the 15 s charge for every run without an optimality certificate."""
import pandas as pd, numpy as np
from pathlib import Path
p=Path(__file__).resolve().parent
h=pd.read_csv(p/'Interleaved.csv')
assert len(h)==396 and (h.groupby(['rep','screen','case','method']).size()==1).all()
ids=pd.read_csv(p/'signatures.csv')
ids=ids.merge(h[['screen','case']].drop_duplicates(),left_on=['key','configuration'],right_on=['screen','case'])
assert ids.signature.nunique()==len(ids)==33
assert (h.groupby(['screen','case','method']).size()==3).all()
assert h.query("status==0").groupby(['screen','case']).objective.nunique().eq(1).all()
assert h.query("status==0 and case!='Jitter'").archive_equal.eq(1).all()
h['cert']=h.status.eq(0)
h['t']=np.where(h.cert,h.seconds,15)
h['s1']=(h.seconds<=1)&h.cert
r=h.groupby('method').agg(solved=('cert','sum'),under1=('s1','sum'),median=('t','median'),q25=('t',lambda t:t.quantile(.25)),q75=('t',lambda t:t.quantile(.75)),peak=('peak_mib','max'))
x=h.groupby(['screen','case','method']).t.median().unstack()
y=x.eq(x.min(axis=1),axis=0)
r['fast']=y.sum();print('ties',sum(y.sum(axis=1)>1))
print(r.to_string());print('noncore',x[~y.Core].round(5).to_string())
print('matched',h[h.cert&(h.method!='Core')].groupby(['screen','case']).ngroups)
print('family',h.groupby(['method','case']).cert.sum())
print(h.groupby(['method','status']).size().to_string())
x.to_csv(p/'ByInput.csv');r.to_csv(p/'BySolver.csv')
assert h[h.cert].groupby(['screen','case']).ngroups==33
if (p/'Checked33.csv').exists():
 q=pd.read_csv(p/'Checked33.csv')
 assert (q.improvement=='INFEASIBLE').all()
 print('bound checks',len(q),q.unfixed.min(),q.unfixed.max())
