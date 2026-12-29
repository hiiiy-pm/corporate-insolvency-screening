"""Group-level temporal and transfer checks; counts for all 435 pairs share outcomes."""
from Dual import *
def rd(n):return pd.read_csv(root/(n+'.csv'))
ap=rd('Vintage');q=rd('VintageCheck');assert len(q)==14 and q.n.sum()==92951 and q.bad.sum()==0
assert (ap.groupby('key').size()==30).all()
pairs=rd('AllPairs');tab=ap.groupby('policy').sum(numeric_only=True)
day=rd('DailyPairs');assert (day.both_preserve==435).all()
for h,t0 in pairs.groupby('days'):
 assert (t0.expA==t0.common).all()and(t0.expB==t0.common).all()
 a0=tab.loc[t0.a].hit.values;b0=tab.loc[t0.b].hit.values
 assert np.array_equal(t0.gain-t0.loss,a0-b0)
 assert np.array_equal(t0.gain-t0.loss-t0.expA+t0.expB,tab.loc[t0.a]['d'+str(h)].values-tab.loc[t0.b]['d'+str(h)].values)
 assert sum((a0!=b0)&(np.maximum(t0.expA,t0.expB)>np.abs(a0-b0)))==int(day[day.days==h].fall.iloc[0])
p=pairs[pairs.days==1].merge(rd('FitPairs'),on=['a','b'],validate='1:1')
pred=p.intersection*p.edge/p.timely
print('vintage totals',q.sum(numeric_only=True).to_dict())
print('435 actual+conditional prediction',sum(p.common),pred.sum(),pred.mean(),p.common.mean(),((p.common-pred).abs()).mean())
print('prior mean and later share in intersection',p.edge.sum()/p.timely.sum(),p.common.sum()/p.intersection.sum())
print('pairs shift',day.iloc[[0,18,26,-1]].to_string(index=False))
r=rd('RepeatClock')
res=[]
for key,g in r.groupby(['year','activity','observed','h']):
 g=g.set_index('part')
 def probabilities(v):return v[['both_in','first_only','second_only','neither']].to_numpy(float)/v.n
 train=probabilities(g.loc['fit']);test=probabilities(g.loc['test'])
 pr=train[0]+train[1];pc=train[0]+train[2];pp=(pr+pc)/2
 for role,P in [('Common',np.array([pp,0.,0.,1-pp])),('Separate',np.array([pr*pc,pr*(1-pc),(1-pr)*pc,(1-pr)*(1-pc)])),('Joint',train)]:
  res.append(dict(year=key[0],activity=key[1],observed=key[2],h=key[3],model=role,fit=g.loc['fit','n'],test=g.loc['test','n'],actual=test[1]+test[2],predict=P[1]+P[2],brier=1+P@P-2*P@test))
save(res,'Forecast.csv')
print(pd.DataFrame(res).query("h==24").round(6).to_string(index=False))
h0=rd('Horizon')
print(h0.groupby(['amend','window'])[['screens','available','changed','swap','gain','lost','R','C','exp']].sum().to_string())
t=rd('Process').set_index('key').loc[s.index]
assert np.array_equal(normal[1],t.atX.to_numpy()*changed) and np.array_equal(normal[2],t.atY.to_numpy()*changed)
assert (t.appX==t.appY).all() and (t.appX==s.D).all()
assert np.array_equal(normal[1],t.atCommon)
print('same turnover',sum(changed&(t.moveX==t.moveY)),sum(t.atCommon*(t.moveX==t.moveY)))
# Equal-risk transfer and interval checks for measured group means.
for large in [.1,.2,.3]:
 x=normal[1][K>0];x=x[x>0]
 high=prefix(np.r_[x,np.zeros(36-len(x))],large*36,True)
 print('qlarge',large,2-high,2)
b=rd('GapBounds')
print('gap intervals',b[(b.slack==1)&(b.days==0)&(b.pi==.5)].to_string(index=False))
print('crosses',b.groupby(['order','delta']).apply(lambda v:int(((v.low<-1e-9)&(v.high>1e-9)).sum()),include_groups=False))
assert len(rd('DualMC'))==36 and len(rd('DualSummary'))==24
assert int(rd('AuditOrder').query("k==7 and order=='Exposure'").decisive.sum())==13739
