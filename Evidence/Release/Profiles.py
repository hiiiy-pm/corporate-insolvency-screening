"""Independent evaluation of sorted exchange gains and price intervals."""
import numpy as np
def prefix(a):return np.cumsum(np.r_[0,a],dtype=np.int64)
def exact_data(q):
 g=[np.sort(np.repeat(np.array(list(u),dtype=np.int64),np.array(list(u.values()),dtype=int))) for u in q]
 K=len(g[0])+len(g[1]);n=sum(len(x) for x in g)
 sides=[(-g[1],-g[0]),(g[2][::-1],g[3][::-1])]
 arrays=[];best=0;ck=min(K,n-K)
 for inside,outside in sides:
  gain=np.r_[inside,outside]
  ix=np.argsort(-gain,kind='stable')[:ck]
  best=best+gain[ix]
  arrays.append((prefix(gain[ix]),prefix(ix>=len(inside)),prefix(inside),prefix(outside)))
 target=(int(best.clip(min=0).sum())+1)//2
 def benefit(cap,r):
  score=0
  for allv,numext,internal,external in arrays:
   if numext[r]<=cap:score+=int(allv[r])
   elif 0<=r-cap<len(internal):score+=int(external[cap])+int(internal[r-cap])
   else:return -10**25
  return score
 def make(D,goal,M):
  R=int(np.searchsorted(prefix(best.clip(min=0)),goal))
  assert D<=R<=M<=ck
  # Full enumeration of turnovers below the initial cap certifies minimal D, including possible plateaus.
  if D>0:assert max(benefit(D-1,r) for r in range(ck+1))<goal
  assert benefit(D,M)>=goal and (M==0 or benefit(D,M-1)<goal)
  # Scan from the previous optimum down to the last feasible smaller move count.
  moves=[];r=M
  for c in range(D,R+1):
   assert benefit(c,r)>=goal
   while r>R and benefit(c,r-1)>=goal:r-=1
   moves.append(r)
  assert moves[-1]==R
  return np.array(moves,dtype=np.int64)
 return K,n,target,benefit,make
def supported(y):
 # Intersect all pairwise scalar price inequalities. Compare binding slopes by integer cross products.
 n=len(y); ix=np.arange(n); keep=[0]
 for j in range(1,n-1):
  leftnum=y[:j]-y[j];rightnum=y[j]-y[j+1:]
  l=int((leftnum/(j-ix[:j])).argmin())
  r=int((rightnum/(ix[j+1:]-j)).argmax())+j+1
  if int(y[l]-y[j])*(r-j)>=int(y[j]-y[r])*(j-l):keep.append(j)
 if n>1:keep.append(n-1)
 # Certify classifications by comparing every point with the chords between adjacent price points.
 for l,r in zip(keep,keep[1:]):
  assert all(int(y[t]-y[r])*(r-l)>int(y[l]-y[r])*(r-t) for t in range(l+1,r))
 for l,j,r in zip(keep,keep[1:],keep[2:]):
  assert int(y[l]-y[j])*(r-j)>=int(y[j]-y[r])*(j-l)
 return np.array(keep)
def curves(D,y):
 j=np.arange(len(y));P=supported(y)
 # At authorization x a priced plan activated at any j<=x can receive supplementary approvals.
 last=np.maximum.accumulate(np.where(np.isin(j,P),j,0))
 exactreq=y-D-j; amendedreq=y[last]-D-j
 assert (np.diff(exactreq)<0).all() and (np.diff(amendedreq)<0).all()
 def need(b):
  x=np.searchsorted(-exactreq,-b);a=np.searchsorted(-amendedreq,-b)
  c=P[np.searchsorted(-exactreq[P],-b)]
  assert np.all(x<=a) and np.all(a<=c)
  return x,a,c
 return P,need
