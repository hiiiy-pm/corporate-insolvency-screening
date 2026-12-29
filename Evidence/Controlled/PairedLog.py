"""Recompute deidentified aggregates. python PairedLog.py <2012.xes.gz> <2017.xes.gz>
No identifiers or timestamps are exported. Times use UTC; application is the unit."""
from pathlib import Path
import gzip,sys
import pandas as pd,numpy as np
from lxml import etree as et
from datetime import datetime,timezone
out=Path(__file__).resolve().parents[1]/'Bilateral'
def ts(x):return datetime.fromisoformat(x.replace('Z','+00:00')).astimezone(timezone.utc).timestamp()
def mat(file,year):
 rows=[];n=0
 with gzip.open(file,'rb') as f:
  for _,tr in et.iterparse(f,events=('end',),tag='{*}trace'):
   n+=1;offers={};tasks=[];mail=[];act='W_Valideren aanvraag'if year==2012 else 'W_Validate application'
   for ev in tr:
    if not ev.tag.endswith('event'):continue
    u={it.get('key'):it.get('value') for it in ev}
    a=u['concept:name'];lc=u['lifecycle:transition'].lower();t=ts(u['time:timestamp'])
    if a==act:
     if lc=='schedule':tasks.append([t,None])
     if lc=='start'and tasks and tasks[-1][1]is None and t>=tasks[-1][0]:tasks[-1][1]=t
    if year==2017 and a.startswith('O_')and 'OfferID'in u:
     key=u['OfferID']
     if a=='O_Created' and key not in offers:offers[key]=[t,None]
     if a.startswith('O_Sent')and key in offers and offers[key][1]is None and t>=offers[key][0]:offers[key][1]=t
   for family,L in [('Validation',tasks),('Offer',list(offers.values()))]:
    if not L:continue
    L=sorted(L,key=lambda x:x[0])
    rows.append((family,len(L),*L[0],*(L[1] if len(L)>1 else [None,None])))
   tr.clear()
   while tr.getprevious()is not None:del tr.getparent()[0]
 print(year,'applications',n,flush=True)
 return pd.DataFrame(rows,columns=['activity','size','a','b','c','d'])
ans=[]
for yr,file in zip([2012,2017],sys.argv[1:]):
 x=mat(file,yr)
 for name,z in x.groupby('activity'):
  d=z[z['size']>=2].sort_values(['a','c']);print(yr,name,len(z),len(d), 'no end',d.b.isna().sum(),d.d.isna().sum(),flush=True)
  cutoff=ts('2012-01-01T00:00:00+00:00' if yr==2012 else '2016-07-01T00:00:00+00:00')
  end=ts('2012-03-01T00:00:00+00:00' if yr==2012 else '2016-12-01T00:00:00+00:00')
  for split,sel in [('fit',(d.c+86400<cutoff)),('test',(d.a>=cutoff)&(d.c<end))]:
   xx=d[sel]
   for both in (0,1):
    y=xx.dropna()if both else xx
    for h in [1,8,24]:
     r=(y.b-y.a<=h*3600);s=(y.d-y.c<=h*3600)
     A=dict(year=yr,activity=name,part=split,observed=both,h=h,ever=len(z),paired=len(d),n=len(y),first_missing=y.b.isna().sum(),second_missing=y.d.isna().sum(),both_in=(r&s).sum(),first_only=(r&~s).sum(),second_only=(s&~r).sum(),neither=(~r&~s).sum(),same_start=(y.a==y.c).sum())
     assert sum(A[k] for k in ['both_in','first_only','second_only','neither'])==len(y)
     ans.append(A)
df=pd.DataFrame(ans);df.to_csv(out/'RepeatClock.csv',index=False)
print(df.query('h==24').to_string(index=False))