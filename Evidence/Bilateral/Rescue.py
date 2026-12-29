"""Release-aware resource test on all 184 grouped profiles. No firm inputs.
A grade-point target is held fixed in each screen. New timing inputs are stress assumptions.
Direct exhaustive verification on small problems does not call the quota oracle."""
from Dual import s,df,root
import pandas as pd,numpy as np
from collections import defaultdict
from itertools import combinations
from math import comb
from time import perf_counter
g=defaultdict(list)
for row in df('PrimaryGroups').itertuples():
 for w in row.Terms.split():
  a,n,e,t=map(int,w[1:].split('/'));g[row.Date].append((row.Cell,a,n))
for name in ['TargetGrades','IntakeScores']:
 for r in df(name).itertuples():g[r.Date].append((r.band if r.old else 3-r.band,r.s,r.Count))
assert set(g)==set(s.index)
lag=pd.read_csv(root/'LeadFit.csv',index_col='day')
rates={i:(int(x.scheduled*lag.outside[0]),int(x.outside*lag.scheduled[0])) for i,x in lag.iterrows()}
base=rates[0][0];assert base==rates[0][1]
class Profile:
 def __init__(self,items,k):
  self.k=k
  self.raw=[]
  for side in range(2):
   sig=2*side-1
   near=1+side;far=3*side
   q=sorted([(sig*u,int(cell==far),n)for cell,u,n in items if cell in (near,far)],key=lambda t:(-t[0],t[1]))
   a=np.repeat([v for v,x,n in q],[n for v,x,n in q]);x=np.repeat([x for v,x,n in q],[n for v,x,n in q]).astype(bool)
   pre=lambda v:np.cumsum(np.r_[0,v[:k]],dtype=np.int64)
   assert len(a)>=k and (side or len(a)==k)
   self.raw.append((pre(a),pre(x),pre(a[~x]),pre(a[x])))
  self.initial=-int(self.raw[0][0][-1])
  self.target=2*self.initial+int(np.max(self.raw[0][0]+self.raw[1][0]))
 def curve(self,d):
  a,b=self.raw;z=min(self.k,d+len(a[2])-1,d+len(b[2])-1)
  def side(t):
   total,f,near,far=t
   ans=total[:z+1].copy();i=np.searchsorted(f,d,side='right')
   if i<=z:ans[i:]=far[d]+near[i-d:z+1-d]
   return ans
  return self.initial+side(a),side(b)
 def evaluate(self,d,cap,fast,h):
  keep,admit=self.curve(d);rmax=min(cap,len(keep)-1)
  best=[]
  for lag,allow in [(0,min(rmax,fast+d)),(h,rmax)]:
   p,q=rates[lag];score=keep[:allow+1]*p+admit[:allow+1]*q
   r=np.flatnonzero(2*score>=self.target*base)
   if len(r):best.append((int(r[0]),lag))
  return min(best,default=(None,None))
 def rescue(self,d,cap,fast,h):
  r,t=self.evaluate(d,cap,fast,h)
  if r is not None:return 0,r,t
  lo=d;hi=cap
  assert self.evaluate(hi,cap,fast,h)[0] is not None
  while hi-lo>1:
   mid=(lo+hi)//2
   if self.evaluate(mid,cap,fast,h)[0] is None:lo=mid
   else:hi=mid
  assert lo==hi-1 and self.evaluate(lo,cap,fast,h)[0] is None
  return hi-d,*self.evaluate(hi,cap,fast,h)
def brute():
 rng=np.random.default_rng(122916)
 trials=compares=0
 for k in range(2,7):
  for _ in range(100):
   n=2*k
   left=int(rng.integers(k));right=int(rng.integers(k+1,n+1))
   z=rng.integers(1,1000,size=n);items=[(0 if i<left else 1 if i<k else 2 if i<right else 3,int(w),1)for i,w in enumerate(z)]
   p=Profile(items,k)
   S=[set(range(left))|set(t)for t in combinations(range(left,right),k-left)]
   moves=np.arange(k+1);terms=[]
   zz=np.asarray(list(combinations(range(n),k)));rev=(zz>=k).sum(1)
   low=(z[zz]*(zz<k)).sum(1);out=z[zz].sum(1)-low
   assert p.target==sum(z[:k])+max(z[zz].sum(1))
   for i,x in enumerate(S):
    u=len(x-set(range(k)));e=k-np.isin(zz,list(x)).sum(1);terms.append((u,e))
   for h in [1,7,14]:
    d=int(rng.integers(0,k+1));cap=int(rng.integers(0,k+1));fast=int(rng.integers(0,k+1))
    best=[];p0,q0=rates[h]
    for u,e in terms:
     value=(low+out)*base if u<=fast else p0*low+q0*out
     use=rev[(e<=d)&(rev<=cap)&(2*value>=p.target*base)]
     if len(use):best.append(min(use))
    assert min(best,default=None)==p.evaluate(d,cap,fast,h)[0]
    trials+=1;compares+=len(S)*len(rev)
 print('exhaustive',trials,compares)
def main():
 tic=perf_counter();res=[]
 for key,r in s.iterrows():
  p=Profile(g[key],r.K)
  assert sum(n for a,b,n in g[key])==r.Firms
  assert p.evaluate(r.D,r.G,r.K,0)[0]==r.M,(key,p.target,r.Target)
  assert r.D==0 or p.evaluate(r.D-1,r.K,r.K,0)[0] is None
  for pc in [80,90,95,100]:
   fast=(int(r.G)-int(r.D))*pc//100
   for h in [1,7,14]:
    added,best,t=p.rescue(int(r.D),int(r.G),fast,h)
    assert best<=r.G and best>=0
    # Explicit immediate-only predicate, independent of the delayed score.
    def inst(u):
     v=p.evaluate(u,int(r.G),fast,0)[0]
     return v is not None and v<=u+fast
    lo=int(r.D)-1;hi=int(r.D)+max(0,int(r.M-r.D-fast))
    assert inst(hi)
    while hi-lo>1:
     mid=(lo+hi)//2
     if inst(mid):hi=mid
     else:lo=mid
    now=hi-int(r.D);rnow=p.evaluate(hi,int(r.G),fast,0)[0]
    assert added<=now<=max(0,r.M-r.D-fast)
    res.append(dict(key=key,ym=100*r.Year+r.Month,share=pc,lag=h,approvals=r.D,moves=r.M,limit=r.G,revision_limit=fast,queue=int(r.M-r.D>fast),frozen=max(0,r.M-r.D-fast),immediate=now,imoves=rnow,extra=added,restored=best,wait=t))
 y=pd.DataFrame(res)
 y.to_csv(root/'Capacity.csv',index=False)
 print(len(y),'profiles x designs',perf_counter()-tic)
 for sample in [y,y[y.ym>=202510]]:
  print(sample.groupby(['share','lag']).agg(queued=('queue','sum'),failed=('extra',lambda r:sum(r>0)),total=('extra','sum'),worst=('extra','max'),residual=('wait',lambda r:sum(r>0)),moves=('restored','sum')).to_string())
 brute()
if __name__=='__main__':main()