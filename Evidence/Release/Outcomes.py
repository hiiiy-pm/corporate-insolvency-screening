"""Check aggregate event records and compare common enforcement and common targets."""
from pathlib import Path
import pandas as pd,numpy as np
p=Path(__file__).resolve().parent;d=p/'tables'
read=lambda f:pd.read_csv(f,dtype={'key':str})
l=read(p/'Linked.csv')
r=read(d/'Decisions.csv')
z=l.merge(r,on=['pop','key','goal','rule'],validate='m:1')
assert len(z)==2980 and not z.duplicated(['key','goal','rule','ordering']).any()
old=read(p.parent/'Comparisons/Data/Outcomes.csv')
a=z[(z['pop'].isin(['history','vintage']))&((z.goal=='main')|(z.rule=='Exact'))].copy()
a.loc[a.goal=='protect','rule']='Matched'
c=a.merge(old,on=['pop','key','ordering','rule'],suffixes=('','_prev'),validate='1:1')
assert len(c)==(184*3+14)*4
for field in ('warnings','openings','lost','gained'):assert (c[field]==c[field+'_prev']).all()
assert (c.vskeep==c.vs_keep).all()
ref=z[z.rule=='Exact'][['key','goal','ordering','warnings']].rename(columns={'warnings':'x'})
g=z.merge(ref,validate='m:1')
assert (g.warnings+g.lost_x-g.gained_x==g.x).all()
h=z.groupby(['pop','ordering','goal','rule'],as_index=False)[['extra','moves','revisions','warnings','wait7','lost','gained','opportunities','vskeep','vsx']].sum()
h.to_csv(d/'OutcomeSummary.csv',index=False)
print(h.query("pop=='history' and ordering=='input'").to_string(index=False))
piv=z.query("goal=='main' and ordering=='input'").pivot(index='key',columns=['rule'],values=['warnings','wait7'])
def runs(t,settings,label):
 for key,method in [('x','Exact'),('a','Amended')]:
  t['warning_'+key]=np.where(t['fit_'+key]==1,t.key.map(piv['warnings',method]),t.key.map(piv['wait7','Keep']))
 t['change']=t.warning_x-t.warning_a
 s=t.groupby(settings,as_index=False)[['fit_x','fit_a','warning_x','warning_a','change']].sum()
 s.to_csv(d/(label+'.csv'),index=False)
 print(s.query("pop=='history'").head(6).to_string(index=False))
runs(read(d/'Joint.csv').query('gamma==0').copy(),['pop','rate'],'Fallback')
runs(read(d/'PriorOnly.csv').query('pct==90').copy(),['pop','quantile'],'PriorFallback')
print('new cases',z.query("pop=='vintage' and key!='C_6' and goal=='main'").groupby('rule')[['warnings','extra']].sum())
print('Unit = screen by date.')

