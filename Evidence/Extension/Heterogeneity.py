"""Exact finite-horizon distribution for unequal hold risks. Rebuilds all aggregate R3 tables."""
import numpy as np,pandas as pd, json
from pathlib import Path
from functools import lru_cache
from itertools import product
from scipy.optimize import linprog
g=Path(__file__).resolve().parent
u=g.parent/'Update'
book=json.loads((g.parent/'Original/Data/Research_Data.json').read_bytes())['datasets']
def tab(s):return pd.DataFrame(book[s]['records'],columns=book[s]['fields'])
s=tab('Scope').set_index('Date')
m=tab('Issued').pivot(index='Date',columns='Policy',values='Moves').reindex(s.index)
t=pd.read_csv(u/'Tails.csv').set_index(['key','policy'])
def take(name,field):return t.xs(name,level=1).loc[s.index,field].to_numpy(int)
eligible=take('Admission','n')>0
ks=s.K.to_numpy(int)
cut=np.median(ks[eligible]);large=ks>cut
assert len(ks)==184 and eligible.sum()==72 and (large&eligible).sum()==36
dates,j=np.unique([f'{x.Year:04d}-{x.Month:02d}'for x in s.itertuples()],return_inverse=True)
assert len(dates)==31
def totals(r):return np.bincount(j,weights=r,minlength=len(dates))
@lru_cache(None)
def values(a,h):
 cap=(s.M+np.floor(a*(s.G-s.M))).to_numpy(int)
 r=m.Reopen.to_numpy()<=cap;c=m.Closed.to_numpy()<=cap
 fb=take('Minimum','d'+str(h));rv=take('Reopen','d'+str(h));cv=take('Closed','d'+str(h))
 loss=(rv-take('Reopen','d'+str(h+1)))*eligible*r
 base=totals(np.where(r,rv,fb)-np.where(c,cv,fb)).astype(int)
 return base,loss
def pmf(p,L,same):
 if not len(L):return np.ones(1)
 if not same:
  z=np.ones(1)
  for pp,ll in zip(p,L):
   b=np.zeros(ll+1);b[0]=1-pp;b[-1]=pp;z=np.convolve(z,b)
  return z
 v=np.unique(np.r_[0,p,1])
 c=np.zeros(L.sum()+1)
 for x,y in zip(v,v[1:]):c[L[p>(x+y)/2].sum()]+=y-x
 return c
def risks(d):
 return np.where(large,.2+d,.2-d)
@lru_cache(None)
def mono(d,a,h,same):
 base,L=values(a,h);p=risks(d);arr=[];var=[];expect=[]
 for i,x in enumerate(base):
  mask=(j==i)&(L>0)
  b=pmf(p[mask],L[mask],same)
  dist=np.arange(len(b));mu=dist@b
  var.append(((dist-mu)**2)@b);expect.append(x-mu)
  arr.append([(int(x-r),v) for r,v in enumerate(b)if v>1e-14])
  assert abs(p[mask]@L[mask]-mu)<1e-11 and abs(b.sum()-1)<1e-11
 return arr,np.array(expect),np.array(var)
def full(p,r,d,a,h,same):
 ini=mono(d,1,0,same);st=mono(d,a,h,same)
 seq=[[ini[0][i],st[0][i]]for i in range(31)]
 weights=[1-p,p];state=[{0:1-p},{0:p}]
 for i,gains in enumerate(seq):
  new=[{},{}]
  for target in (0,1):
   for source in (0,1):
    pr=(1-r)*weights[target]+r*(target==source)
    for x,mass in state[source].items():
     for change,b in gains[target]:
      tot=x+change
      new[target][tot]=new[target].get(tot,0)+pr*b*mass
  state=new
 hist={i:state[0].get(i,0)+state[1].get(i,0) for i in sorted(set(state[0])|set(state[1]))}
 mean=sum(k*v for k,v in hist.items())
 var=sum(v*(k-mean)**2 for k,v in hist.items())
 c=st[1]-ini[1]
 ana=ini[2].sum()*(1-p)+st[2].sum()*p+p*(1-p)*c@(r**np.abs(np.subtract.outer(np.arange(31),np.arange(31))))@c
 assert abs(ana-var)<1e-9 and abs(mean-ini[1].sum()-p*c.sum())<1e-9 and abs(sum(hist.values())-1)<1e-11
 return dict(mean=mean,sd=np.sqrt(var),loss=sum(v for k,v in hist.items()if k<0),tie=hist.get(0,0),win=sum(v for k,v in hist.items()if k>0)),hist
def extreme(values,budget):
 # Minimum and maximum loss for an unweighted total. Uniform 0-1 box.
 ll=np.sort(values)
 def f(w):
  n=int(np.floor(budget));return w[:n].sum()+((budget-n)*w[n] if n<len(w)else 0)
 return f(ll),f(ll[::-1])
def mc(p,r,d,a,h,same,seed,n=100000):
 gen=np.random.default_rng(seed);wait=risks(d)
 xs=gen.random(n)<p;v=np.zeros(n,int);aa,bb=values(1,0);cc,dd=values(a,h)
 for i in range(31):
  if i:xs=np.where(gen.random(n)<r,xs,gen.random(n)<p)
  v+=np.where(xs,cc[i],aa[i])
  common=gen.random(n)
  for k in np.flatnonzero((j==i)&((dd>0)|(bb>0))):
   v-=(np.where(xs,dd[k],bb[k]) * ((common if same else gen.random(n))<wait[k]))
 return v.mean(),(v<0).mean(),v.std()/np.sqrt(n)
rows=[];verify=[];base=[];env=[];normal=[]
B,L=values(1,0)
for prob,a,h in product([.25,.5,.75],[0,.25,1],[0,14,30,60]):
 C,D=values(a,h)
 w=L*(1-prob)+D*prob
 assert w[~eligible].sum()==0
 before=(1-prob)*B.sum()+prob*C.sum()
 for eta in [0,.05,.1,.2,.8]:
  lower=max(0,.2-eta);upper=min(1,.2+eta)
  if eta==0:lo=hi=.2*w.sum()
  else:
   minimum,maximum=extreme(w[eligible],72*(.2-lower)/(upper-lower))
   lo=lower*w.sum()+(upper-lower)*minimum;hi=lower*w.sum()+(upper-lower)*maximum
  for sign,ans in [(1,lo),(-1,hi)]:
   val=linprog(w[eligible]*sign,A_eq=np.ones((1,72)),b_eq=[14.4],bounds=(lower,upper))
   assert val.success and abs(val.fun*sign-ans)<1e-8
  env.append(dict(pi=prob,slack=a,days=h,radius=eta,baseline=before,slope=w.sum(),low=before-hi,high=before-lo))
 for r,d,same in product([0,.5,.9],[-.2,-.1,0.,.1,.2],[False,True]):
  par=dict(pi=prob,alpha=r,slack=a,days=h,delta=d,shared=int(same))
  v,hist=full(prob,r,d,a,h,same)
  assert abs(v['mean']-before+risks(d)@w)<1e-9
  rows.append({**par,**v})
  if (prob,r,a,h) in [(.5,.5,.25,14),(.75,.9,0,60)] and d in (-.1,0,.1):
   seed=310000+len(verify)
   mu,l,se=mc(prob,r,d,a,h,same,seed)
   verify.append({**par,'seed':seed,'mean':mu,'mean_err':mu-v['mean'],'se':se,'loss':l,'loss_err':l-v['loss']})
for d,same in product([-.2,-.1,0.,.1,.2],[False,True]):
 stat,hist=full(0,0,d,1,0,same)
 normal.append(dict(delta=d,shared=int(same),**stat))
 for val,mass in hist.items():base.append(dict(delta=d,shared=int(same),net=val,mass=mass))
 # Hold probabilities use only the median split of fixed capacity. L never enters q.
G=pd.DataFrame(rows);Y=pd.DataFrame(env);N=pd.DataFrame(normal)
p0=G.query('delta==0').sort_values(['pi','alpha','slack','days','shared'])
r0=pd.read_csv(u/'RandomDelay.csv');r0['shared']=(r0.dependence=='date').astype(int);r0=r0.sort_values(['p','rho','slack','delay','shared'])
assert np.allclose(p0[['mean','sd','win','loss','tie']].to_numpy(),r0[['expected','sd','win','loss','tie']].to_numpy(),atol=1e-9,rtol=0)
for fn,x0 in [('Hetero',G),('Envelope',Y),('NormalRates',N),('NormalMass',base),('IndependentMC',verify)]:
 pd.DataFrame(x0).to_csv(g/(fn+'.csv'),index=False,float_format='%.12g')
print('median',cut,'normal',N.round(5).to_string(index=False))
print('normalized',G.query('shared==0').groupby('delta')['mean'].agg(['min','max',lambda v:(v>1e-7).sum(),lambda v:(v< -1e-7).sum()]))
print('envelopes by radius',Y.assign(positive=Y.low>1e-7,negative=Y.high< -1e-7,both=(Y.low< -1e-7)&(Y.high>1e-7)).groupby('radius')[['positive','negative','both']].sum())
print('MC',pd.DataFrame(verify)[['mean_err','loss_err','se']].abs().max())
