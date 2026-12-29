"""Transport of reporting lags and variation of first starts within an active day."""
import pandas as pd,numpy as np
from pathlib import Path
p=Path(__file__).resolve().parent
d=pd.read_csv(p/'CourtLag.csv')
assert (d.lag.between(0,60)&d.dow.between(1,7)).all()
tr=d.query('yr==2025');te=d.query('yr==2026')
rows=[]
for h in [7,14,30]:
 x=tr.eval('lag<=@h').astype(int)
 pooled=np.average(x,weights=tr.n)
 by=tr.assign(hit=x*tr.n).groupby('dow')[['n','hit']].sum()
 # All observed weekday cells use only the earlier year. Marginal fallback if absent.
 pred=te.dow.map(by.hit/by.n).fillna(pooled)
 for model,prob in [('Immediate',np.ones(len(te))),('Pooled',np.repeat(pooled,len(te))),('Weekday',pred.to_numpy())]:
  for m in sorted(te.mo.unique()):
   idx=te.mo==m;w=te.n[idx].to_numpy();y=(te.lag[idx]<=h).to_numpy()*1.
   z=prob[idx]
   rows.append(dict(h=h,month=m,model=model,n=w.sum(),observed=int(y@w),predicted=z@w,sse=(y-z)**2@w,ae=abs((y-z)@w)))
f=pd.DataFrame(rows);f.to_csv(p/'CourtTest.csv',index=False,float_format='%.12g')
q=f.groupby(['h','model']).sum(numeric_only=True);q['brier']=q.sse/q.n;q['mae']=q.ae/6
print(q[['observed','predicted','brier','mae']].round(5).to_string())
# For every date with >=2 scheduled files, count unordered pairs whose waits differ.
res=[]
for release in [2012,2017]:
 h=pd.read_csv(p/f'Pairs{release}.csv');h['date']=pd.to_datetime(h.date)
 for cond in [0,1]:
  n,v=(('started','tail') if cond else ('n','late'))
  fit=h[h.part=='fit'];test=h[h.part=='test']
  threshold=fit[n].median()
  for name,d0 in [('fit',fit),('test',test)]:
   for group,dd in [('all',d0),('small',d0[d0[n]<=threshold]),('large',d0[d0[n]>threshold])]:
    N=dd[n].to_numpy();V=dd[v].to_numpy()
    pairs=(N*(N-1)//2).sum();op=(V*(N-V)).sum()
    res.append(dict(log=release,started=cond,part=name,group=group,cut=threshold,dates=len(dd),n=N.sum(),late=V.sum(),multi=(N>=2).sum(),mixed=((V>0)&(V<N)).sum(),pairs=pairs,discordant=op))
a=pd.DataFrame(res);a.to_csv(p/'WithinDay.csv',index=False)
print(a.query('part=="test" and (log==2012 or group=="all")').to_string(index=False))
# Size at end of day is a descriptive stratum, not an ex ante forecast.
s=pd.read_csv(p/'Later.csv')
p0=pd.read_csv(p/'LaterPairs.csv')
r=pd.read_csv(p/'LaterFlow.csv')
assert (r.n==r.eligible-r.prior-r.train_extra).all() and not r.query("test=='R'").n.sum()
assert len(s.query("sample=='all'"))==360
for typ,n,k,alln,hits in [('A',26350,2637,57,9),('O',2681,271,2,0)]:
 w=s.query("test==@typ and sample=='all'").groupby('policy').sum(numeric_only=True)
 assert len(w)==30 and (w.n==n).all() and (w.k==k).all() and (w.available==alln).all()
 assert (w.loc[['Reopen','Closed'],'hit']==hits).all()
 assert p0.query('test==@typ and policy=="Reopen" and base=="Closed"').swaps.sum()==0
 print(typ,w.loc[['Reopen','Minimum','OnePass','Greedy']].to_string())
print('Input and outcome checks passed')
