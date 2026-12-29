"""Bilateral release models. Run in place. Inputs are only grouped R3 records.
Reconstruct all 2,592 distributions. Save lossless inputs and compact summaries.
Use --detail <file> for the full scenario table."""
from pathlib import Path
import json,sys
from itertools import product
import numpy as np,pandas as pd
from scipy.optimize import linprog
root=Path(__file__).resolve().parent
D=json.loads((root.parent/'Original/Data/Research_Data.json').read_bytes())['datasets']
def df(k):return pd.DataFrame(D[k]['records'],columns=D[k]['fields'])
s=df('Scope').sort_values(['Year','Month','Date']).set_index('Date')
m=df('Issued').pivot(index='Date',columns='Policy',values='Moves').reindex(s.index)
f=pd.read_csv(root.parent/'Update/Tails.csv').set_index(['key','policy'])
def at(p,k):return f.xs(p,level=1)[k].loc[s.index].to_numpy(int)
R='Reopen';C='Closed';M='Minimum'
ins=at('Admission','n');changed=ins>0;n=sum(changed);assert n==72
times,inv=np.unique(s.Year*100+s.Month,return_inverse=True);sets=[np.flatnonzero(inv==v)for v in range(len(times))]
def state(a,h):
 cap=(s.M+np.floor(a*(s.G-s.M))).to_numpy()
 def hit(pol):
  good=m[pol].to_numpy()<=cap
  early=at(pol,'d'+str(h))
  return np.where(good,early,at(M,'d'+str(h))),changed*good*(early-at(pol,'d'+str(h+1)))
 r,x=hit(R);c,y=hit(C)
 return np.bincount(inv,weights=r-c).astype(int),x,y
normal=state(1,0)
def high(x):
 v=np.median(x[changed]);al=(x>v).astype(float)
 if sum(changed&(x==v)):al[x==v]=(n/2-al[changed].sum())/sum(changed&(x==v))
 return 2*al-1
K=high(s.K.to_numpy());I=high(ins)
zero=np.zeros(len(K));ones=zero+1
rates={'OnlyR':(.2*ones,zero),'Equal':(.2*ones,.2*ones),'Gap':(.25*ones,.05*ones),'Slots':(.2+.1*K,.2-.1*K),'Names':(.2+.1*I,.2-.1*I),'Pressure':(.1*ones,.1*ones)}
def prop(rule,state):
 if rule=='Pressure'and state:return .45*ones,.20*ones
 return rates[rule]
laws=['separate','paired','opposite','daily']
def atoms(r,c,law):
 p=r*c if law=='separate' else min(r,c)if law=='paired' else max(0,r+c-1)
 return [1-r-c+p,r-p,c-p,p]
def daily(x,y,r,c,law):
 inds=np.flatnonzero((x+y)>0)
 if law=='daily':
  u=np.unique(np.r_[0,r[inds],c[inds],1])
  return [(int(y[c>lo].sum()-x[r>lo].sum()),hi-lo)for lo,hi in zip(u,u[1:])]
 g={0:1.}
 for i in inds:
  h={}
  for z,p in zip([0,-x[i],y[i],y[i]-x[i]],atoms(r[i],c[i],law)):
   if p<1e-15:continue
   for v,t in g.items():h[v+z]=h.get(v+z,0.)+p*t
  g=h
 return list(g.items())
def polynomials(st,rule,code,law):
 base,x,y=st;r,c=prop(rule,code)
 return [[(base[k]+j,p)for j,p in daily(x[idx],y[idx],r[idx],c[idx],law)]for k,idx in enumerate(sets)]
def propagate(k0,k1,pi,alpha):
 a,b={0:1-pi},{0:pi}
 def shift(a,atoms):
  out={}
  for j,p in atoms:
   for i,q in a.items():out[i+j]=out.get(i+j,0.)+p*q
  return out
 for z,w in zip(k0,k1):
  left={};right={}
  for i in a.keys()|b.keys():
   v=a.get(i,0);u=b.get(i,0);mix=(v+u)*(1-alpha)
   left[i]=(1-pi)*mix+alpha*v;right[i]=pi*mix+alpha*u
  a=shift(left,z);b=shift(right,w)
 vals=sorted(a.keys()|b.keys());prob=np.array([a.get(i,0)+b.get(i,0)for i in vals]);vals=np.array(vals)
 assert abs(prob.sum()-1)<2e-12 and min(prob)>-1e-13
 avg=vals@prob
 return dict(mean=avg,sd=np.sqrt(prob@(vals-avg)**2),loss=sum(prob[vals<0]),tie=sum(prob[vals==0]),win=sum(prob[vals>0]))
def prefix(w,t,high):
 w=np.sort(np.asarray(w));w=w[::-1] if high else w
 return np.dot(w,np.clip(t-np.arange(len(w)),0,1))
def gapbounds(a,b,mu,delta,order):
 n=len(a)
 if order:
  assert delta>=0
  upper=np.maximum(a-b,0).sum()+prefix(np.minimum(a,b),n*delta,True)
  lower=np.minimum(a-b,0).sum()+prefix(np.maximum(a,b),n*delta,False)
 else:
  upper=prefix(np.r_[a,b],n*(1+delta),True)-b.sum()
  lower=prefix(np.r_[a,b],n*(1+delta),False)-b.sum()
 return mu-upper,mu-lower
def lpcheck(a,b,mu,delta,order):
 n=len(a);bounds=[]
 for sign in [-1,1]:
  ub=np.c_[-np.eye(n),np.eye(n)] if order else None
  opt=linprog(sign*np.r_[a,-b],A_eq=[np.r_[np.ones(n),-np.ones(n)]],b_eq=[n*delta],A_ub=ub,b_ub=np.zeros(n) if order else None,bounds=(0,1),method='highs')
  assert opt.success
  bounds.append(mu-sign*opt.fun)
 return max(abs(np.array(bounds)-gapbounds(a,b,mu,delta,order)))
def sim(st,rule,law,pi,alpha,seed,N=50000):
 rng=np.random.default_rng(seed);x=rng.random(N)<pi;v=np.zeros(N,int)
 for t,idx in enumerate(sets):
  if t:x=np.where(rng.random(N)<alpha,x,rng.random(N)<pi)
  common=rng.random(N) if law=='daily'else None
  for j,S in enumerate([normal,st]):
   g,h,k=S;r,c=prop(rule,j);v[x==j]+=g[t]
   for i in idx:
    if h[i]+k[i]==0:continue
    u=common if law=='daily' else rng.random(N)
    w=rng.random(N)if law=='separate'else (1-u if law=='opposite'else u)
    v+=(x==j)*((w<c[i])*k[i]-(u<r[i])*h[i])
 return v.mean(),(v<0).mean(),v.std()/np.sqrt(N)
def save(rows,file):
 pd.DataFrame(rows).to_csv(root/file,index=False,float_format='%.11g')
def main():
 full=[];summ=[];cases=[];VAL=[];bounds=[]
 for a,h in product([0,.25,1],[0,14,30,60]):
  st=state(a,h)
  for pi in [.25,.5,.75]:
   mu=(1-pi)*sum(normal[0])+pi*sum(st[0])
   x,y=[((1-pi)*normal[j]+pi*st[j])[changed]for j in [1,2]]
   for delta,order in product([0,.05,.2,.4],[0,1]):
    lo,hi=gapbounds(x,y,mu,delta,order)
    err=lpcheck(x,y,mu,delta,order);assert err<1e-8
    bounds.append(dict(slack=a,days=h,pi=pi,delta=delta,order=order,mu=mu,R=x.sum(),C=y.sum(),low=lo,high=hi,error=err))
  for rule,law in product(rates,laws):
   ker=[polynomials(S,rule,j,law)for j,S in enumerate([normal,st])]
   ex=[]
   for j,(base,x,y) in enumerate([normal,st]):
    r,c=prop(rule,j);ex.append(sum(base)-r@x+c@y)
   for pi,alpha in product([.25,.5,.75],[0,.5,.9]):
    pr=propagate(*ker,pi,alpha)
    err=abs(pr['mean']-((1-pi)*ex[0]+pi*ex[1]));assert err<1e-10
    row=dict(slack=a,days=h,pi=pi,alpha=alpha,rule=rule,law=law,**pr,gap=err)
    full.append(row)
    if (a,h,pi,alpha)in[(1,0,.5,0),(.25,14,.5,.5),(0,60,.75,.9)]:
     cases.append(row)
    if (a,h,pi,alpha)==(.25,14,.5,.5) or ((a,h,pi,alpha)==(0,60,.75,.9) and rule in ('Pressure','Slots','Equal')):
     seed=720124+len(VAL);v,L,se=sim(st,rule,law,pi,alpha,seed)
     VAL.append(dict(**row,seed=seed,sample=v,empirical=L,se=se,errM=abs(v-pr['mean']),errL=abs(L-pr['loss'])))
 d=pd.DataFrame(full)
 if '--detail'in sys.argv: d.to_csv(sys.argv[sys.argv.index('--detail')+1],index=False)
 save(cases,'Cases.csv');save(bounds,'GapBounds.csv');save(VAL,'DualMC.csv')
 for (k,l),df0 in d.groupby(['rule','law']):
  assert len(df0)==108
  summ.append(dict(rule=k,law=l,positive=sum(df0['mean']>1e-8),negative=sum(df0['mean']< -1e-8),minimum=df0['mean'].min(),maximum=df0['mean'].max(),pmin=df0.loss.min(),pmax=df0.loss.max(),meangap=df0.gap.max()))
 save(summ,'DualSummary.csv')
 print(len(d),'runs',d.gap.max(),len(bounds)*2,'LP',max(x['error']for x in bounds),len(VAL),'MC',pd.DataFrame(VAL)[['errM','errL','se']].max().to_dict())
 print(pd.DataFrame(summ).query("law=='separate'").round(4).to_string(index=False))
 print(pd.DataFrame(cases).query('days==0')[['rule','law','mean','sd','loss','tie','win']].round(4).to_string(index=False))
if __name__=='__main__':main()