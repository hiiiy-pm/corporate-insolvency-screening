"""Distribution under common shocks and extra waits. No linkage or fitted model needed."""
import numpy as np,pandas as pd,json,itertools,functools,math
from pathlib import Path
from collections import defaultdict
R=Path(__file__).resolve().parent
E=R.parent
book=json.loads((E/'Original/Data/Research_Data.json').read_bytes())['datasets']
def data(k):return pd.DataFrame(book[k]['records'],columns=book[k]['fields'])
sc=data('Scope').set_index('Date')
issued=data('Issued').set_index(['Date','Policy'])
tails=pd.read_csv(R/'Tails.csv').set_index(['key','policy'])
mat=pd.read_csv(R/'Matched.csv')
old=pd.read_csv(E/'Scenarios.csv').query('policy=="Reopen" and against=="Closed"')
assert len(old)==108 and tails.index.is_unique and len(tails)==736
cal=sorted(tails.month.unique())
A,B,M,N='Reopen','Closed','Minimum','Admission'
assert len(cal)==31
for k,row in sc.iterrows():
 y=tails.loc[k]
 assert y.month.eq(f'{row.Year}-{row.Month:02}').all()
 assert (np.diff(y.filter(regex='^d[0-9]+$').values,axis=1)<=0).all()
 for name in (A,B,M):
  assert y.at[name,'n']==row.K and y.at[name,'d0']==issued.at[(k,name),'Early']
 assert y.at[N,'n']==int(mat[(mat.key==k)&(mat.policy==A)&(mat.against==B)].ins.iloc[0])
def read(k,n,t):return int(tails.at[(k,n),f'd{t}'])
@functools.lru_cache(None)
def steps(a,h,l,rule):
 dates={t:[0,0,[]]for t in cal}
 for k,s in sc.iterrows():
  cap=s.M+math.floor(a*(s.G-s.M))
  on=issued.at[(k,A),'Moves']<=cap
  x=A if on else M
  y=B if issued.at[(k,B),'Moves']<=cap else M
  month=tails.at[(k,A),'month']
  d=dates[month];d[0]+=read(k,x,h);d[1]+=read(k,y,h)
  if on and (rule=='all' or tails.at[(k,N),'n']>0):
   name=N if rule=='admit' else A
   drop=read(k,name,h)-read(k,name,h+l)
   if drop:d[2].append(drop)
 return list(dates.values())
def branches(row,q,kind):
 r,c,b=row;net=r-c
 if q==0 or not b:return {net:1.0}
 if q==1:return {net-sum(b):1.0}
 if kind=='date':return {net:1-q,net-sum(b):q}
 poly={net:1}
 for j in b:
  nxt=defaultdict(float)
  for a,p in poly.items():nxt[a]+=p*(1-q);nxt[a-j]+=p*q
  poly=nxt
 return poly
def exact(gs,p,rho,q,kind):
 # Each date's reward polynomial is conditional on its common capacity state.
 d={(0,0):1-p,(1,0):p}
 for t in range(len(cal)):
  pol=[branches(ss[t],q,kind)for ss in gs]
  nxt=defaultdict(float)
  for (i,k),v in d.items():
   z=rho*i+(1-rho)*p
   for j,pr in enumerate((1-z,z)):
    if not pr:continue
    for m,r in pol[j].items():
     nxt[j,k+m]+=v*pr*r
  d=nxt
 pm=defaultdict(float)
 for (j,k),v in d.items():pm[k]+=v
 assert abs(sum(pm.values())-1)<1e-10
 return dict(pm)
def summary(gs,p,rho,q,kind):
 pm=exact(gs,p,rho,q,kind)
 agg=np.array([[sum(a for a,b,d in g),sum(b for a,b,d in g),sum(sum(d)for a,b,d in g)] for g in gs])
 r,c,drop=np.array([1-p,p])@agg
 net=r-c-q*drop
 assert np.isclose(net,sum(k*v for k,v in pm.items()),atol=1e-10,rtol=0)
 return dict(normal=agg[0,0]-agg[0,1]-q*agg[0,2],stress=agg[1,0]-agg[1,1]-q*agg[1,2],
             reopen=r-q*drop,closed=c,expected=net,slope=-drop,threshold=(r-c)/drop if drop else None,
             sd=sum((k-net)**2*v for k,v in pm.items())**.5,loss=sum(v for k,v in pm.items() if k<0),tie=pm.get(0,0),win=sum(v for k,v in pm.items() if k>0))
def monte(gs,p,rho,q,kind,seed,num=100000):
 rng=np.random.default_rng(seed)
 st=rng.random(num)<p
 sums=np.zeros(num,dtype=int)
 for t in range(len(cal)):
  if t:st=np.where(rng.random(num)<rho,st,rng.random(num)<p)
  for i in (0,1):
   ix=st==i
   r,c,loss=gs[i][t];sums[ix]+=r-c
   if q==1:sums[ix]-=sum(loss)
   elif kind=='date':sums[ix]-=sum(loss)*(rng.random(ix.sum())<q)
   else:
    for n in loss:sums[ix]-=n*(rng.random(ix.sum())<q)
 return dict(sim_mean=sums.mean(),sim_loss=(sums<0).mean(),sim_tie=(sums==0).mean(),sim_win=(sums>0).mean())
if __name__=='__main__':
 fixed=[];randomwait=[];ver=[];norm=[];border=[]
 for rule,l in itertools.product(['admit','batch','all'],(0,1,2,3,7)):
  g=steps(1,0,l,rule)
  for m,(r,c,b) in zip(cal,g):norm.append(dict(month=m,rule=rule,extra=l,reopen=r-sum(b),closed=c,drop=sum(b),batches=len(b)))
  for z in old.itertuples():
   gs=[g,steps(z.slack,int(z.delay),l,rule)]
   conf=dict(rule=rule,extra=l,p=z.p,rho=z.rho,slack=z.slack,delay=z.delay)
   rec=summary(gs,z.p,z.rho,1,'batch')
   fixed.append({**conf,**rec})
   if l==0:
    assert max(abs(rec[k]-getattr(z,k))for k in ('expected','sd','loss','tie','win'))<1e-9
   if rule=='batch' and l==1:
    for kind in ('batch','date'):
     y=summary(gs,z.p,z.rho,.2,kind)
     randomwait.append(dict(**conf,dependence=kind,q=.2,**y))
   if rule=='batch' and l in [0,1,3] and z.slack in [0,1] and z.p==.5 and z.rho in [0,.9] and z.delay==30:
    for q,kind in ([(1,'batch'),(.2,'batch'),(.2,'date')] if l==1 else [(1,'batch')]):
     y=summary(gs,z.p,z.rho,q,kind)
     seed=932171+len(ver)
     res=monte(gs,z.p,z.rho,q,kind,seed)
     ver.append(dict(**conf,dependence=kind,q=q,seed=seed,n=100000,**y,**res))
 for l in [1,2,3,7]:
  g=steps(1,0,l,'batch')
  for q in [0,.05,.1,.15,.2,.25,.5,.75,1]:
   for kind in ['batch','date']:
    border.append(dict(extra=l,q=q,dependence=kind,**summary([g,g],0,0,q,kind)))
 for name,rows in [('Conditional',fixed),('RandomDelay',randomwait),('ChecksMC',ver),('Normal',norm),('Risk',border)]:
  pd.DataFrame(rows).to_csv(R/(name+'.csv'),index=False,float_format='%.12g')
 a=pd.DataFrame(fixed)
 print(a.groupby(['rule','extra'])[['expected','loss','win','threshold']].agg(['min','max']).round(6).to_string())
 print(pd.DataFrame(border).query('extra==1 and q==0.2').to_string(index=False))
 print(pd.DataFrame(randomwait).groupby('dependence')[['expected','loss','win']].agg(['min','max']).to_string())
 df=pd.DataFrame(ver);print('checks',len(df),'mean',abs(df.expected-df.sim_mean).max(),'prob',max(abs(df[k]-df['sim_'+k]).max()for k in ('loss','tie','win')))
 d=pd.DataFrame(norm)
 print(d.groupby(['rule','extra'])[['reopen','closed','drop','batches']].sum())