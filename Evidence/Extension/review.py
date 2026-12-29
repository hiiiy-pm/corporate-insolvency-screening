"""Independent checks of the earlier grouped archive. Run from Evidence."""
from pathlib import Path
from functools import lru_cache
import numpy as np, pandas as pd,json
from scipy.stats import hypergeom
g=Path(__file__).resolve().parent
e=g.parent;u=e/'Update';v=e/'Validation'
def read(f):return pd.read_csv(u/(f+'.csv'))
book=json.loads((e/'Original/Data/Research_Data.json').read_bytes())['datasets']
def tab(k):return pd.DataFrame(book[k]['records'],columns=book[k]['fields'])
s=tab('Scope').set_index('Date');keys=s.index
moves=tab('Issued').pivot(index='Date',columns='Policy',values='Moves').reindex(keys)
t=read('Tails')
def vals(pol,col):return t.query('policy==@pol').set_index('key').loc[keys,col].to_numpy(int)
adm=vals('Admission','n');changed=adm>0
months,ix=np.unique([f'{int(z.Year):04}-{int(z.Month):02}' for z in s.itertuples()],return_inverse=True)
assert len(months)==31 and changed.sum()==72
history=pd.read_csv(g/'history_checks.csv').set_index('key').reindex(keys)
assert (history['diff']==adm).all() and (history.nseat==s.K).all()
assert np.array_equal(history.gain,vals('Reopen','d0')-vals('Closed','d0'))
assert np.array_equal(history.loss31,changed*(vals('Reopen','d0')-vals('Reopen','d1')))
assert (history.loss31==history.shared31).all()
a=history.assign(month=months[ix]).groupby('month').sum()
a['direct']=a.gain.cumsum();a['held']=(a.gain-a.loss31).cumsum()
a.to_csv(g/'timeline.csv');print(a.query('gain!=0 or loss31!=0').to_string())
q=history.query('flag==1').sort_values('nseat')
omit=a[['gain','loss31']].copy()
omit['remaining']=2-omit.gain;omit['loss']=10-omit.loss31
omit['net']=omit.remaining-omit.loss;omit['break_even']=omit.remaining/omit.loss
omit.to_csv(g/'omissions.csv')
print('delete 1',omit.net.min(),omit.net.max(),omit.break_even.min(),omit.break_even.max())
print('periods',a.iloc[:20,:5].sum().to_dict(),a.iloc[20:,:5].sum().to_dict())
print('groups',q.nseat.iloc[35:37].to_list(),q.loss31.iloc[:36].sum(),q.loss31.iloc[36:].sum(),q.loss31.value_counts().to_dict())
print('hold small more',2-.3*q.loss31.iloc[:36].sum()-.1*q.loss31.iloc[36:].sum())
d=pd.read_csv(g/'deadlines.csv').query('15<=deadline<=60').copy()
assert (d.before==2).all() and (d.after<0).all()
print('extreme deadlines',d[d.lossday.isin([d.lossday.min(),d.lossday.max()])].deadline.tolist(),d.lossday.min(),d.lossday.max())
ll=np.sort(q.loss31.to_numpy());make=lambda seq:2-np.r_[0,seq.cumsum()]
bounds=pd.DataFrame(dict(qbar=np.arange(73)/72,lo=make(ll[::-1]),hi=make(ll)))
bounds.to_csv(g/'bounds.csv',index=False)
print('attainable at 20%',*[np.interp(.2,bounds.qbar,bounds[co])for co in ('lo','hi')])
f=read('MonthlyScores').query("policy=='Reopen'");mass=np.array([1.])
for z in f.itertuples():
 mass=np.convolve(mass,hypergeom.pmf(np.arange(z.opportunities+1),z.n,z.opportunities,z.k))
monthlevel=f.groupby('month')[['n','k','opportunities','hits','outside_opp']].sum()
ma=read('MonthlyScores')
assert (ma.query("policy=='Closed'").groupby('month').hits.sum()==monthlevel.hits).all()
pairs=read('MonthlyPairs').query("policy=='Reopen' and against=='Closed'")
assert not pairs[['gain','lost','new_any','drop_any']].to_numpy().any()
monthlevel['swaps']=pairs.groupby('month').ins.sum()
# Reopen entrant counts verified separately with the paired masks.
assert monthlevel.swaps.tolist()==[1,1,0]
monthlevel.to_csv(g/'monthly.csv')
print('uniform random within strata',mass@np.arange(len(mass)),sum(mass[:2]))
print(f.groupby('month')[['n','k','opportunities','hits','outside_opp']].sum())
ss=pd.concat([read('Solvers'),read('SolversCP')],ignore_index=True)
ss[['screen','case','method','rep','seconds','status']].to_csv(g/'times.csv',index=False)
bf=u/'bench_input'
spec=json.loads((bf/'spec.json').read_bytes())
same=[k for k,z in spec.items()if z['m']==z['g']and (bf/(k+'_a.csv')).read_bytes()==(bf/(k+'_b.csv')).read_bytes()]
print('same',same)
for budget in [False,True]:
 for merge in [False,True]:
  m=ss.copy()
  if budget:m.loc[m.status!=0,'seconds']=15
  if merge:m.loc[m.screen.isin(same)&(m.case=='Floor'),'case']='Regular'
  x=m.groupby(['screen','case','method']).seconds.median().unstack()
  win=x.idxmin(axis=1)
  print('cap,merge',budget,merge,win.value_counts().to_dict(),'ties',(x.eq(x.min(axis=1),axis=0).sum(1)>1).sum(),x[win!='Core'].round(5))
  if merge and budget:x.to_csv(g/'medians33.csv')
print('within 1s',ss.query("status==0 and seconds<=1").groupby('method').size().to_dict())
obj=ss.query('status==0').groupby(['screen','case']).objective.nunique()
assert obj.max()==1 and len(obj)==36
print('matched on',ss.query("status==0 and method!='Core'").groupby(['screen','case']).ngroups)
vis=pd.read_csv(v/'VisibilityScores.csv').query('day==60')
print('visibility',vis.groupby('model').agg({'n':'sum','observed':'sum','forecast':'sum','absolute':'mean','sse':'sum'}))
wf=pd.read_csv(v/'BPI2012/WorkflowForecasts.csv')
print('brier',wf.query('lag==2').assign(err=(wf.high-wf.prob)**2).groupby('model').agg({'err':'mean','high':'sum','n':'size'}))
# Characteristic function on roots of unity, independent of the sparse recurrence in R2.
N=2048;domain=np.rint(np.fft.fftfreq(N)*N).astype(int);z=np.exp(2j*np.pi*np.arange(N)/N)
@lru_cache(None)
def tail(pol,h):return vals(pol,'d'+str(h))
@lru_cache(None)
def law(rule,l,slack,h,mode,pr):
 cf=[];support=0;rr=[];cc=[];ll=[]
 for state in (0,1):
  cap=(s.M+np.floor((slack if state else 1)*(s.G-s.M))).to_numpy()
  hh=h*state;fb=tail('Minimum',hh);ok=moves.Reopen.to_numpy()<=cap
  R=np.where(ok,tail('Reopen',hh),fb);C=np.where(moves.Closed.to_numpy()<=cap,tail('Closed',hh),fb)
  pol='Admission' if rule=='admit' else 'Reopen'
  L=(tail(pol,hh)-tail(pol,hh+l))*ok*(changed if rule!='all' else True)
  net=np.bincount(ix,weights=R-C).astype(int)
  support+=abs(net).sum()+L.sum()
  rr.append(R.sum());cc.append(C.sum());ll.append(L.sum())
  f=z[None,:]**net[:,None]
  if mode=='date':
   f*=1-pr+pr*z[None,:]**(-np.bincount(ix,weights=L).astype(int)[:,None])
  else:
   for j in np.flatnonzero(L):f[ix[j]]*=1-pr+pr*z**(-L[j])
  cf.append(f)
 assert support<N//2
 return cf,np.array(rr),np.array(cc),np.array(ll)
deltas=[]
for name in ['Conditional','RandomDelay']:
 errors=[]
 for t0 in read(name).itertuples():
  p=t0.p;rho=t0.rho;pr=getattr(t0,'q',1.)
  (f0,f1),rr,cc,ll=law(t0.rule,t0.extra,t0.slack,t0.delay,getattr(t0,'dependence','batch'),pr)
  a0,a1=(1-p)*f0[0],p*f1[0]
  for j in range(1,len(f0)):
   mix=(a0+a1)*(1-rho)
   a0,a1=(rho*a0+(1-p)*mix)*f0[j],(rho*a1+p*mix)*f1[j]
  pm=np.fft.fft(a0+a1).real/N
  assert pm.min()>-1e-12 and abs(pm.sum()-1)<1e-12
  pm[abs(pm)<1e-14]=0
  mu=pm@domain;sd=np.sqrt(pm@((domain-mu)**2))
  pi=np.array([1-p,p]);loss=pi@ll;mu0=pi@(rr-cc)
  numbers=dict(expected=mu,sd=sd,loss=pm[domain<0].sum(),tie=pm[0],win=pm[domain>0].sum(),reopen=pi@(rr-pr*ll),closed=pi@cc,slope=-loss,normal=rr[0]-cc[0]-pr*ll[0],stress=rr[1]-cc[1]-pr*ll[1])
  if not np.isnan(t0.threshold):numbers['threshold']=mu0/loss
  errors.append({key:abs(getattr(t0,key)-value)for key,value in numbers.items()})
 zerr=pd.DataFrame(errors).max()
 print(name,len(errors),zerr.to_dict());assert zerr.max()<1e-7
 deltas.append(zerr.rename(name))
pd.DataFrame(deltas).to_csv(g/'maxdiff.csv')
z0=read('RandomDelay')
print('distinct',z0[['expected','slope']].drop_duplicates().shape,len(z0.threshold.dropna().unique()))
print(z0.query("p==0.5 and rho==0.5 and slack==0.25 and delay==14").to_string(index=False))
