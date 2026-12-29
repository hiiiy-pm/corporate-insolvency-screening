"""Recompute paper quantities from public grouped evidence, without access to firm identities."""
from pathlib import Path
import json,sys,hashlib
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent
def table(f):return pd.read_csv(P/(f+'.csv'))
def all_tests():
 freeze=json.loads((P/'Freeze.json').read_text())
 assert hashlib.sha256((P/'Protocol.md').read_bytes()).hexdigest()==freeze['files']['Protocol.md']
 a=table('Benchmarks')
 assert len(a)==36 and a.groupby(['year','group']).signature.nunique().max()==1 and a.nonzero.sum()==a.final_nonzero.sum()==0
 assert np.allclose(a.total,a.fit+a.proposals+a.entry+a.verification,atol=1e-7)
 for g,z in freeze['groups'].items():
  assert a[(a.year==2026)&a.group.eq(g)].signature.eq(z['digest']).all()
 assert table('BenchmarkAlignment').switches.sum()==0
 print('Decision repeats and alignment verified, MILPs',a.milp.sum())
 print('Stage shares (including verification)',a[['fit','proposals','entry','verification']].sum()/a.total.sum())
 b=table('Scaling')
 assert b.shape[0]==24 and b.status1.eq(0).all() and b.status2.eq(0).all()
 assert (b.naive>=b.recomputed).all() and b.groupby(['key','factor']).gain2.nunique().max()==1
 print('Scaled checks',b.n.max(),b.peak.max())
 n=table('NewDate')
 m=table('NewPairs')
 z=n.set_index(['group','policy'])
 for r in m.itertuples():
  p=z.loc[(r.group,'Reopen')];q=z.loc[(r.group,r.against)]
  assert r.ins==r.outs and r.added-r.lost==p.selected_early-q.selected_early
  assert r.any_plus-r.any_minus==p.selected_events-q.selected_events and p.moves-q.moves==r.moves
  assert r.added_fresh-r.lost_fresh==p.new_hit-q.new_hit
 y=table('NewLeads')
 for tag in ['Closed','Reopen','OnePass','Greedy','Minimum']:
  by=y[y.day>30].groupby('group')[tag].sum()
  assert (by==z.xs(tag,level=1).selected_early.sort_index()).all()
 assert len(n)==180 and n[n.policy=='Reopen'].n.sum()==89852
 assert y.n.sum()==138 and y.loc[y.day>30,'n'].sum()==84
 print('New court links',y.n.sum(),'eligible',y.loc[y.day>30,'n'].sum())
 rr=table('Relink')
 data=json.loads((P.parent/'Original/Data/Research_Data.json').read_bytes())['datasets']['Issued']
 issued=pd.DataFrame(data['records'],columns=data['fields'])
 align=rr.merge(issued,left_on=['key','policy'],right_on=['Date','Policy'],validate='1:1')
 assert len(align)==3780
 for col in ['early','events','moves']:assert align[col].eq(align[col.title()]).all()
 hit=table('Mature').groupby('policy')[['early','short','all_short']].sum()
 print('Mature comparison',hit.loc[['Reopen','Minimum','Closed','OnePass','Greedy']].to_string())
 x=table('VisibilityCounts')
 cal=x[x.part.eq('train')];v=table('Visibility')
 lag=np.repeat(cal.delay.to_numpy(),cal.n.to_numpy())
 metrics=[]
 for h in [60,77]:
  for day,d in x[x.part.eq('held')].groupby('stamp'):
   lead=np.repeat(d.lead.to_numpy(),d.n.to_numpy());delay=np.repeat(d.delay.to_numpy(),d.n.to_numpy())
   obs=(lead+delay<=h).astype(int)
   pred=(lag[None,:]+lead[:,None]<=h).mean(axis=1)
   q=v[(v.stamp==day)&(v.day==h)].iloc[0]
   assert np.isclose(pred.sum(),q.expected) and obs.sum()==q.observed
   for label,z0 in [('Instant',np.ones_like(lead)),('Median',1.0*(lead+np.median(lag)<=h)),('Distribution',pred)]:
    metrics.append(dict(stamp=day,day=h,model=label,n=len(lead),observed=obs.sum(),forecast=z0.sum(),absolute=abs(z0.sum()-obs.sum()),sse=((z0-obs)**2).sum()))
 d=pd.DataFrame(metrics);d.to_csv(P/'VisibilityScores.csv',index=False)
 print(d.groupby(['day','model']).agg({'absolute':'mean','forecast':'sum','sse':lambda t:t.sum()/310}).round(6))
 for year in ['2012','2017']:
  t=table('BPI'+year+'/WorkflowDaily')
  assert np.allclose(t.late/t.n,t.share) and (t.high==(t.share>.25)).all()
  if year=='2012':
   q=table('BPI2012/WorkflowForecasts');s=table('BPI2012/WorkflowScores')
   for r in s.itertuples():
    sub=q[q.lag.eq(r.lag)&q.model.eq(r.model)]
    assert abs(((sub.high-sub.prob)**2).mean()-r.brier)<1e-9 and abs((sub.share-sub.pred).abs().mean()-r.mae)<1e-9
  else:assert t.late.sum()==0
 print('All grouped cross-checks passed.')
if __name__=='__main__':all_tests()