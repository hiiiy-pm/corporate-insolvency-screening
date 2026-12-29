"""External testing of the two-state waiting-time model.
Input DOI 10.4121/uuid:5f3067df-f10b-45da-b98b-86ae4c7a310b.
Usage: python Workflow.py PATH_TO_XES_GZ PATH_TO_Delay_response.csv 2017 (or 2012)
"""
from pathlib import Path
import sys,numpy as np,pandas as pd,gzip,hashlib
from lxml import etree
from datetime import datetime
P=Path(__file__).resolve().parent
def parse(f,activity):
 raw=[];n=0
 with gzip.open(f) as h:
  for _,tr in etree.iterparse(h,events=['end'],tag='{*}trace',load_dtd=False,no_network=True,resolve_entities=False):
   n+=1;s=t=None;cause='censored'
   for e in tr.findall('{*}event'):
    v={a.get('key'):a.get('value') for a in e}
    if v.get('concept:name')!=activity:continue
    trans=v['lifecycle:transition'].lower()
    z=datetime.fromisoformat(v['time:timestamp'])
    if s is None:
     if trans=='schedule':s=z
     continue
    if trans in ('start','schedule','withdraw','complete','ate_abort','pi_abort'):
     cause=trans
     if trans=='start':t=z
     break
   if s is not None:
    wait=(t-s).total_seconds()/3600 if t is not None else np.nan
    raw.append((s.date().isoformat(),cause,wait))
   tr.clear()
   while tr.getprevious() is not None: del tr.getparent()[0]
 print('Complete traces',n,'first validation schedules',len(raw),'sha256',hashlib.sha256(Path(f).read_bytes()).hexdigest())
 a=pd.DataFrame(raw,columns=['date','cause','hours'])
 a.date=pd.to_datetime(a.date)
 assert (a.hours.dropna()>=0).all()
 return a
def fit(a,curve):
 global P
 if activity=='W_Validate application': dates=('2016-01-01','2016-11-30','2016-06-30','2016-07-01')
 else:dates=('2011-10-01','2012-02-29','2011-12-31','2012-01-01')
 a=a[a.date.between(*dates[:2])].copy()
 a['late']=~a.hours.le(24);a['start']=a.hours.notna()
 a['day']=np.minimum(14,np.floor(a.hours/24))
 a['train']=a.date<dates[2]
 a['test']=a.date>=dates[3]
 a=a[a['train']|a.test].copy()
 a['part']=np.where(a['train'],'fit','test')
 a.groupby(['part','cause']).size().rename('n').reset_index().to_csv(P/'WorkflowReasons.csv',index=False)
 d=a.groupby(['part','date']).agg(n=('date','size'),late=('late','sum'),started=('start','sum')).reset_index().sort_values('date')
 d['share']=d.late/d.n;d['high']=(d.share>.25).astype(int);d['weekday']=d.date.dt.weekday
 d.to_csv(P/'WorkflowDaily.csv',index=False)
 hist=a[a['start']].groupby(['part','day']).size().rename('n').reset_index()
 hist.day=hist.day.astype(int)
 z=hist.merge(pd.read_csv(curve),left_on='day',right_on='extra_days',validate='m:1')
 z.to_csv(P/'WorkflowDelay.csv',index=False)
 print('counts',d.groupby('part')[['n','started','late','high']].agg('sum'),'days',d.groupby('part').size())
 for part in ['fit','test']:
  t=z[z.part==part]
  print(part, 'median / p90 of hours for starters',a[(a.part==part)&a.start].hours.quantile([.5,.9]).values,'truncated 14',t[t.day==14].n.sum(),'replayed',np.average(t.Reopen_vs_Minimum,weights=t.n))
 if d[d.part.eq('fit')].high.nunique()==2:summarize(d)
 else: print('No second state in fit. Transition not identifiable.')
def summarize(d):
 d=d.copy().set_index('date')
 cal=d[d.part.eq('fit')]
 state=cal.groupby('high').share.mean().to_numpy()
 prev=cal.high.shift(freq='1D').reindex(cal.index)
 T=pd.crosstab(prev,cal.high,normalize='index').to_numpy()
 print('state means',state,'T',T,'p,rho',T[0,1]/(T[0,1]+T[1,0]),T[1,1]-T[0,1])
 sheets=[];scores=[]
 for lag in (1,2):
  test=d.loc[d.part.eq('test')].copy()
  test['past']=d.high.shift(freq=str(lag)+'D').reindex(test.index)
  test=test.dropna(subset=['past'])
  # At lag 2 use only the state two calendar days earlier. At lag 1 this is an oracle diagnostic.
  ix=test.past.astype(int).to_numpy()
  preds=np.linalg.matrix_power(T,lag)[ix,:]
  by=cal.groupby('weekday')[['high','share']].mean()
  for m,p,q in [('Marginal',np.repeat(cal.high.mean(),len(test)),np.repeat(cal.share.mean(),len(test))),
      ('Weekday',test.weekday.map(by.high).fillna(cal.high.mean()).values,test.weekday.map(by.share).fillna(cal.share.mean()).values),
      ('Markov',preds[:,1],preds@state)]:
   z=test.assign(lag=lag,model=m,prob=p,pred=q)
   sheets.append(z.reset_index())
   scores.append(dict(lag=lag,model=m,days=len(test),high=int(test.high.sum()),brier=np.mean((p-test.high)**2),mae=np.mean(abs(q-test.share)),meanpred=np.mean(q),actual=test.share.mean(),predhigh=np.mean(p)))
 pd.concat(sheets,ignore_index=True).to_csv(P/'WorkflowForecasts.csv',index=False)
 z=pd.DataFrame(scores);z.to_csv(P/'WorkflowScores.csv',index=False);print(z.to_string(index=False))
if __name__=='__main__':
 activity='W_Valideren aanvraag' if sys.argv[3]=='2012' else 'W_Validate application'
 P=P/('BPI'+sys.argv[3]);P.mkdir(exist_ok=True)
 fit(parse(sys.argv[1],activity),sys.argv[2])