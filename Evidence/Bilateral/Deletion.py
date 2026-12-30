"""Known-truth information deletion and finite-log tests.
Only grouped exposures are required. Synthetic applications are exchangeable rows.
Case records are generated in memory and discarded. No calibration to the sign of an outcome."""
from Dual import *
sys.path.insert(0,str(root.parent/"Decision"))
from Intervals import inspect as inspect_pairs
from scipy.special import expit
def compress(y,z):
 return y.mean(axis=1,keepdims=True)+0*z
def sign(x):return (x>1e-10).astype(int)-(x< -1e-10).astype(int)
def make_bounds(w,r,group):
 v=np.empty_like(r);low=np.zeros(len(w));high=low.copy()
 for k in np.unique(group):
  mask=group==k;z=w[:,mask];p=r[:,mask];t=p.sum(axis=1)
  z=np.sort(z,axis=1);items=np.clip(t[:,None]-np.arange(z.shape[1]),0,1)
  low+=(z*items).sum(axis=1);high+=(z[:,::-1]*items).sum(axis=1)
  v[:,mask]=p.mean(axis=1,keepdims=True)
 return (v*w).sum(axis=1),low,high
def main():
 D=2000;seed=4282026;rand=np.random.default_rng(seed)
 finite=[];out=[];audit=[];bb=[];diagnostic=[];checks=[]
 for label in ['French','Diffuse','Clustered']:
  for dependence in [-1,0,1]:
   N=int(n)
   if label=='French':
    x=np.tile(normal[1][changed],(D,1));y=x.copy()
    q=np.tile(K[changed],(D,1))
    uniq=np.zeros_like(x);uniC=uniq.copy()
    b=np.full(D,2,dtype=float)
   else:
    q=np.tile(np.r_[-np.ones(N//2),np.ones(N//2)],(D,1))
    means=(1+.45*q)*(10/N)
    if label=='Clustered':
     # Randomly activate 1/5 of the screens, preserving marginal average intensity.
     means*=5*(rand.random(means.shape)<.20)
    common=rand.poisson(means)
    uniq=rand.poisson(.018,size=(D,N));uniC=rand.poisson(.018,size=(D,N))
    x=common+uniq;y=common+uniC
    b=rand.poisson(3,D)-rand.poisson(1,D)+uniq.sum(axis=1)-uniC.sum(axis=1)
   # A latent phase variable drives both exposure and waiting in the sensitivity design.
   f=rand.normal(size=(D,1));noise=rand.normal(size=(D,N))
   base=.45*q+.42*noise
   tilt=dependence*((x+y)>0)*1.3
   r=expit(-1.05+base+tilt+.8*f+.5*rand.normal(size=(D,N)))
   c=expit(-1.35+base-tilt-.8*f+.5*rand.normal(size=(D,N)))
   # Direct expectation over individual exposed records, paired at the case level.
   ix,jx=np.where(x);iy,jy=np.where(y)
   costR=np.bincount(np.repeat(ix,x[ix,jx]),weights=np.repeat(r[ix,jx],x[ix,jx]),minlength=D)
   costC=np.bincount(np.repeat(iy,y[iy,jy]),weights=np.repeat(c[iy,jy],y[iy,jy]),minlength=D)
   truth=b-costR+costC
   def record(tag,est,lo=None,hi=None):
    rev=sign(est)*sign(truth)<0
    bad=(sign(est)>0)!=(sign(truth)>0)
    err=abs(est-truth)
    out.append(dict(design=label,dependence=dependence,method=tag,reps=D,positive=sum(truth>1e-10),negative=sum(truth< -1e-10),mae=np.mean(err),worst=np.max(err),opposite=sum(rev),wrong=sum(bad),regret=np.mean(abs(truth)*bad)))
    if lo is not None:
     assert np.all(lo<=truth+1e-10) and np.all(hi>=truth-1e-10)
     yes=lo>1e-10;no=hi< -1e-10
     bb.append(dict(design=label,dependence=dependence,method=tag,reps=D,identified=sum(yes|no),error=sum(yes&(truth<=0))+sum(no&(truth>=0)),width=np.mean(hi-lo)))
   record('Substitutions',b-(r*uniq).sum(1)+(c*uniC).sum(1))
   for tag,group in [('Averages',np.zeros(N)),('Size',q[0]),('Exposure',None)]:
    if group is None:
     est=b-(r*x).sum(1)+(c*y).sum(1);record(tag,est,est,est)
     assert abs(est-truth).max()<1e-10
    else:
     ea,la,ha=make_bounds(x,r,group);eb,lb,hb=make_bounds(y,c,group)
     record(tag,b-ea+eb,b-ha+lb,b-la+hb)
   # Independent archival observations per batch per strategy. Assess sign decisions, not coverage.
   for count in [10,50,200]:
    rp=rand.binomial(count,r)/count;cp=rand.binomial(count,c)/count
    record('Logs'+str(count),b-(rp*x).sum(1)+(cp*y).sum(1))
   # Retrospective acquisition of exact pairs. Independent auxiliary RNG, identical tie ranks.
   rng2=np.random.default_rng(seed+100+len(diagnostic))
   ties=rng2.random((D,N))
   for technique,key in [('Exposure',x+y),('Size',q),('Uniform',0*q)]:
    order=np.argsort(-(key+ties*.1),axis=1)
    finite.extend(inspect_pairs(x,y,r,c,truth,b,order,label,dependence,technique))
    def pick(a):return np.take_along_axis(a,order,axis=1).cumsum(axis=1)
    ca=pick(x);cb=pick(y);exact=pick(r*x-c*y)
    for k in [3,7,14,28]:
     lo=b-exact[:,k-1]-x.sum(1)+ca[:,k-1];hi=b-exact[:,k-1]+y.sum(1)-cb[:,k-1]
     assert ((lo<=truth+1e-10)&(hi>=truth-1e-10)).all()
     audit.append(dict(design=label,dependence=dependence,order=technique,k=k,n=D,decisive=sum((lo>1e-10)|(hi< -1e-10)),width=np.mean(hi-lo)))
   diagnostic.append(dict(design=label,dependence=dependence,seed=seed,n=D,average=truth.mean(),minimum=truth.min(),maximum=truth.max(),pp=r.mean(),pc=c.mean()))
   for i in range(10):
    for order in [0,1]:
     for delta in ([0,.17,.7] if order else [-.25,.17,.7]):
      checks.append(lpcheck(x[i],y[i],b[i],delta,order))
 pd.DataFrame(finite).to_csv(root.parent/'Decision'/'Finite.csv',index=False)
 save(audit,'AuditOrder.csv');print(pd.DataFrame(audit).groupby(['order','k']).agg({'decisive':'sum','width':'mean'}));save(out,'Deleted.csv');save(bb,'Partial.csv');save(diagnostic,'Design.csv')
 assert max(checks)<1e-8
 print('synthetic LP endpoints',len(checks)*2,max(checks))
 for cols,z in [(['reps','opposite','wrong','mae','regret','worst'],out),(['reps','identified','width','error'],bb)]:
  d=pd.DataFrame(z);group=d.groupby('method')[cols].agg({k:('mean'if k in ['width','regret','mae']else 'max' if k=='worst' else 'sum')for k in cols})
  print(group.round(5).to_string())
 print(pd.DataFrame(out).query("method=='Averages'").round(3).to_string(index=False))
if __name__=='__main__':main()