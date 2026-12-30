"""Construct plans for 228 graded problems without any realized event information."""
import sys,json
from pathlib import Path
import pandas as pd,numpy as np
from fractions import Fraction
root=Path(__file__).resolve().parent;d=root/'tables'
sys.path.insert(0,str(root.parent/'Decision'))
from Model import Prefix,hull,records,save
read=lambda f:pd.read_csv(f,dtype={'key':str})
adj=read(root/'Adjacent.csv');ad=read(root/'AdjacentCounts.csv')
mo=read(root/'MonthlyCounts.csv');md=read(root.parent/'Update/MonthlyDecisions.csv')
hist=read(d/'Cases.csv').set_index('key')
def cases():
 for k,v,items in records():
  c=hist.loc[k]
  yield k,c.date,c['pop'],items,int(c.D),int(c.M),int(c.H),None
 for v in adj.itertuples():
  yield v.key,v.date,'april26' if v.key[0]=='A' else 'oct12',list(ad[ad.key==v.key][['cell','score','count']].itertuples(index=False,name=None)),v.D,v.M,v.H,v.target
 for v in md.itertuples():
  yield str(v.month)+'_'+v.group,'2026-%02d-10'%v.month,'monthly',list(mo[(mo.month==v.month)&(mo.group==v.group)][['cell','score','count']].sort_values(['cell','score']).itertuples(index=False,name=None)),v.d,v.rmin,v.g,v.target
info=[];plans=[]
for k,date,pop,items,D,M,H,t in cases():
 p=Prefix(items);goal=p.target()
 if t is not None:assert p.inc+goal==t,(k,t,p.inc+goal)
 assert (p.limits(goal)[::2])==(D,M) and H>=M
 b=9*(H-D)//10
 info.append(dict(pop=pop,key=k,date=date,K=p.K,n=sum(z for c,w,z in items),width=len(p.c[1])+len(p.c[2]),entrants=len(p.c[2]),D=D,M=M,H=H,b=b))
 for name,g in [('main',goal),('protect',p.gain(D,M))]:
  y=p.curve(D,p.moves(p.K,g),M,g);h=hull(y)[0]
  x=p.solve(D,H,b,g)
  a,r,idx=min((max(i,y[i]-D-b),y[i],i) for i in h)
  assert 0<=x<=a<=max(0,M-D-b)
  if k in hist.index and name=='main':
   assert (x,a)==(hist.loc[k].exact,hist.loc[k].amended)
  for rule,prof,app in [('Amended',idx,a),('Exact',x,x)]+([('Keep',0,max(0,M-D-b))] if name=='main' else []):
   plans.append(dict(key=k,pop=pop,date=date,K=p.K,goal=name,rule=rule,profile_cap=prof+D,extra=app,moves=y[prof],revisions=y[prof]-D-app,score=p.inc+p.gain(D+prof,y[prof]),target=p.inc+g))
assert len(info)==228 and len(plans)==1140
save(d/'Design.csv',info);save(d/'Decisions.csv',plans)
i=pd.DataFrame(info);z=pd.DataFrame(plans)
p=z.pivot(index='key',columns=['goal','rule'],values='extra')
j=i.set_index('key');j['keep']=p['main','Keep'];j['amended']=p['main','Amended'];j['exact']=p['main','Exact']
j['diff']=j.amended-j.exact;j['positive']=(j['diff']>0).astype(int)
j['extra_matched']=p['protect','Amended']-p['protect','Exact']
j['bind']=(j.keep>0).astype(int)
j['reductions']=j.keep-j.exact
j['prop']=j.width/j.K
bins=[]
for v in ('K','prop'):
 u=j[j['pop']=='history'][v];mid=u.median()
 j['high_'+v]=j[v]>mid
 for label in ['history','vintage','adjacent']:
  f=j[j['pop']==label] if label!='adjacent' else j[~j['pop'].isin(['history','vintage'])]
  for high,g in f.groupby('high_'+v):
   bins.append(dict(group=label,variable=v,median=mid,above=bool(high),screens=len(g),days=g.date.nunique(),**g[['K','n','bind','keep','amended','exact','positive','diff','extra_matched','reductions']].sum().astype(int).to_dict()))
save(d/'Strata.csv',bins)
print(pd.DataFrame(bins).to_string(index=False))
print(j.groupby('pop')[['K','n','bind','keep','amended','exact','positive','diff','extra_matched']].sum())
# Use the same retrospective menu of slot rates and joint staffing configurations across additional screens.
rows=[]
for key,date,pop,data,D,M,H,t in cases():
 P=Prefix(data);goal=P.target();R=P.moves(P.K,goal);y=P.curve(D,R,M,goal);support=hull(y)[0]
 for m in (0,1,2,4,6,8):
  S=set(support);last=0;X=[];A=[]
  for x,r in enumerate(y):
   if x in S:last=x
   X.append(4*(r-D)+(m-4)*x)
   A.append(4*(y[last]-D)+(m-4)*x if m<=4 else X[x] if x in S else 10**12)
  b=9*(H-D)//10
  for rate in [0,1,2,5,10]:
   cap=rate*P.K//1000
   xi=next((h for h,w in enumerate(X) if w<=4*b and h<=cap),-1)
   ai=next((h for h,w in enumerate(A) if w<=4*b and h<=cap),-1)
   assert ai<0 or 0<=xi<=ai
   rows.append(dict(pop=pop,key=key,date=date,gamma=m/4,rate=rate,q=cap,xx=xi,aa=ai,fit_x=int(xi>=0),fit_a=int(ai>=0),gain=int(xi>=0>ai)))
save(d/'Joint.csv',rows)
js=pd.DataFrame(rows).groupby(['pop','gamma','rate'],as_index=False)[['fit_x','fit_a','gain']].sum()
js.to_csv(d/'JointSummary.csv',index=False)
print(js[js['pop']=='history'].groupby('gamma').gain.max())
