"""Outcome linkage for the decisions in Freeze.json. No re-fitting."""
from Retest import *
def link():
 freeze=json.loads((w/'Freeze.json').read_text(encoding='utf8'))
 assert all(digest(w/k)==v for k,v in freeze['files'].items())
 t=pd.Timestamp('2026-10-10');df=getcases(True)
 fs={g:pd.read_parquet(w/f'run2026_{g}_1.parquet')for g in groups}
 all_index=pd.concat(fs.values()).index
 assert all_index.is_unique
 hist=set();compared=0
 for i in range(83,88):
  for p in (R(i)/'data').glob('inputs_*.parquet'):
   ix=pd.read_parquet(p,columns=['sid']).sid
   hist.update(all_index.intersection(ix));compared+=1
 assert compared==184
 print('previously represented',len(hist),flush=True)
 y=[];pout=[];histogram=[]
 fit=pd.read_csv(w/'VisibilityCounts.csv');fit=fit[fit.part.eq('train')]
 for g,f in fs.items():
  leads,delay=events(f,t,df,60,77)
  audit=df.query("judge>'2026-10-10' and judge<='2026-12-09' and pub<='2026-12-26'").groupby('sid').judge.min()
  assert ((audit.reindex(f.index)-t).dt.days.fillna(0)==leads).all()
  aa=[events(f,t,df,60,h)[0]for h in [60,79]]
  z=leads.gt(30);ev=leads.gt(0);new=~f.index.isin(hist)
  old=f.iloc[:,:24].any(axis=1);mv=f.cell.ge(2)
  for nm in f.columns[:30]:
   a=f[nm]
   y.append(dict(group=g,policy=nm,n=len(f),k=a.sum(),new=new.sum(),moves=(a&mv).sum(),outside=(a&~old).sum(),all_events=ev.sum(),all_early=z.sum(),selected_events=(a&ev).sum(),selected_early=(a&z).sum(),new_early=(z&new).sum(),new_hit=(a&z&new).sum(),new_selected=(a&new).sum(),h60=(a&aa[0].gt(30)).sum(),h79=(a&aa[1].gt(30)).sum(),visible60=aa[0].gt(30).sum(),visible79=aa[1].gt(30).sum()))
  for against in ['Closed','OnePass','Minimum','Greedy']:
   a=f.Reopen;b=f[against]
   pout.append(dict(group=g,against=against,ins=(a&~b).sum(),outs=(b&~a).sum(),moves=int((a&mv).sum())-int((b&mv).sum()),added=(a&~b&z).sum(),lost=(b&~a&z).sum(),any_plus=(a&~b&ev).sum(),any_minus=(b&~a&ev).sum(),added_fresh=(a&~b&z&new).sum(),lost_fresh=(b&~a&z&new).sum(),outside_early=(z&~old).sum(),novel=(a&~old&z).sum()))
  for d in range(1,61):
   part=leads.eq(d)
   histogram.append(dict(group=g,day=d,n=part.sum(),at60=(part&(delay<=60-d)).sum(),**{nm:(f[nm]&part).sum()for nm in ['Reopen','Minimum','Closed','Greedy','OnePass']}))
 out=pd.DataFrame(y);paired=pd.DataFrame(pout);h=pd.DataFrame(histogram)
 print(out.query('policy=="Reopen"').to_string(index=False));print(out.groupby('policy').sum(numeric_only=True).loc[['Closed','Reopen','OnePass','Minimum','Greedy']].to_string())
 print(paired.groupby('against').sum(numeric_only=True).to_string())
 print(paired.query('against=="Closed"').to_string(index=False))
 out.to_csv(w/'NewDate.csv',index=False);paired.to_csv(w/'NewPairs.csv',index=False)
 h.to_csv(w/'NewLeads.csv',index=False)
 assert out.groupby('group').n.first().sum()==len(all_index)
 print('date visibility conditional on observed by 77',sum(r.n*fit.loc[fit.delay<=60-r.day,'n'].sum()/fit.n.sum() for r in h.itertuples() if r.day>30))
if __name__=='__main__':link()