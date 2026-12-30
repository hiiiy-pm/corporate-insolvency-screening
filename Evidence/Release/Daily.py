"""Common ceiling scenarios. Report per-date and per-screen outcomes without pooling windows.
A missed deadline delays Keep by seven days. Work and exception ceilings expire at that deadline.
Only immediate extra approvals enter the resource column. Rates are in units per thousand slots.
"""
import pandas as pd
from pathlib import Path
r=Path(__file__).parent; p=r/'tables'
def read(f):return pd.read_csv(f,dtype={'key':str})
w=read(r/'Linked.csv').query("goal=='main' and ordering=='input'").pivot(index='key',columns='rule',values=['warnings','wait7'])
v=read(p/'Joint.csv').query('gamma==0').rename(columns={'xx':'x','aa':'a'});v['design']='slots'
v['level']=v['rate'];v['pct']=90
u=read(p/'PriorOnly.csv');u['design']='earlier';u['level']=u['quantile']
fields=['pop','date','design','level','pct','key','q','fit_x','fit_a','x','a']
z=pd.concat([v[fields],u[fields]],ignore_index=True)
z['n']=1
for m,rule in [('x','Exact'),('a','Amended')]:
 f=z['fit_'+m].eq(1)
 z['now_'+m]=z[m].where(f,0)
 z['blocked_'+m]=(~f).astype(int)
 assert (z.loc[f,m]<=z.loc[f,'q']).all()
 z['warnings_'+m]=z.key.map(w['warnings',rule]).where(f,z.key.map(w['wait7','Keep']))
 assert not z['warnings_'+m].isna().any()
z['trigger']=z.fit_x-z.fit_a
assert z.trigger.isin([0,1]).all()
z['delta']=z.warnings_x-z.warnings_a
assert not z.duplicated(fields[:6]).any()
z.to_csv(p/'Enforcement.csv',index=False)
s=z.groupby(fields[:5],as_index=False)[list(z.columns[11:])+['fit_x','fit_a']].sum()
s.to_csv(p/'Daily.csv',index=False)
t=s.query("pop=='history' and pct==90").groupby(['design','level'])[['fit_x','fit_a','warnings_x','warnings_a','now_x','now_a','delta']].sum()
for (method,level),row in t.iterrows():
 d=read(p/('PriorFallback.csv' if method=='earlier' else 'Fallback.csv')).query("pop=='history'")
 line=d.set_index('quantile' if method=='earlier' else 'rate').loc[level]
 assert row.tolist()[:4]==line[['fit_x','fit_a','warning_x','warning_a']].tolist()
print(t.to_string())
a=read(p/'Joint.csv')
from Dated import cases,Prefix,hull
limits={}
for key,date,pop,data,D,M,H,target in cases():
 m=Prefix(data);goal=m.target()
 y=m.curve(D,m.moves(m.K,goal),M,goal);P=set(hull(y)[0])
 for g in [0,1,2,4,6,8]:
  f=[4*(t-D)+(g-4)*i for i,t in enumerate(y)]
  assert min(f)==min(f[i] for i in P)
  limits[key,g/4]=min(f)<=4*(9*(H-D)//10)
a['staff_only']=[int(not limits[t.key,t.gamma]) for t in a.itertuples()]
a['both_blocked_by_ceiling']=1-a.staff_only-a.fit_x
assert a.both_blocked_by_ceiling.min()==0
a['both_fit']=a.fit_a
a['only_exact']=a.fit_x-a.fit_a
a['x_now']=a.xx.clip(lower=0);a['a_now']=a.aa.clip(lower=0)
u=a.groupby(['pop','date','gamma','rate'],as_index=False)[['staff_only','both_blocked_by_ceiling','both_fit','only_exact','x_now','a_now']].sum()
u.to_csv(p/'DailyStaff.csv',index=False)


