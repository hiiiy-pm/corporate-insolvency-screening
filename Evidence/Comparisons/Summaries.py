"""Recreate tables from aggregate exports. Controlled records are not needed here."""
from pathlib import Path
import argparse
import numpy as np,pandas as pd
if not __debug__:raise RuntimeError("Run without -O")
parser=argparse.ArgumentParser()
parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent/'Data')
out=parser.parse_args().out
def df(name):
    return pd.read_csv(out/(name+'.csv'),dtype={'key':str})
def save(v,name):
    v.to_csv(out/(name+'.csv'),index=False,float_format='%.10g',lineterminator='\n')
p=df('Policies')
o=df('Outcomes')
check=df('IntegerCheck')
f=p.merge(check,on=['pop','key','rule'],suffixes=('','_cp'),validate='1:1')
assert len(f)==396 and (f.status=='optimal').all() and (f.extra==f.extra_cp).all() and (f.moves==f.moves_cp).all()
t=o.merge(p,on=['pop','key','rule'],validate='m:1')
assert len(p)==1188 and len(t)==3396
cost=df('CostByScreen').query('approval==300 and move==190 and revision==0').set_index('key')
cmp=p.query('rule=="Cost"').set_index('key').sort_index()
assert np.array_equal(cmp[['extra','moves','revisions']].values,cost.sort_index()[['cost_extra','cost_moves','cost_rev']].values)
t['net']=t.gained-t.lost
t['low']=(t.gain_vs_keep<0).astype(int)
t['higher']=(t.gain_vs_keep>0).astype(int)
t['different']=(t.vs_exact>0).astype(int)
t['changed']=(t.vs_keep>0).astype(int)
kk=t.set_index(['pop','key','ordering','rule'])
for label in ['Keep','Exact']:
    before=kk.xs(label,level='rule').warnings
    delta=t.warnings-t.set_index(['pop','key','ordering']).index.map(before)
    assert (delta==(t.net if label=='Keep' else t.gained_x-t.lost_x)).all()
main=t[(t['pop']=='history')&(t.ordering=='input')]
later=t[(t['pop']=='history')&(t.stamp>='2025-10-01')].copy()
later['pop']='later_subset'
cols='extra moves revisions low higher score openings warnings lost gained net vs_keep changed vs_exact different lost_x gained_x'.split()
report=pd.concat([t,later]).groupby(['pop','ordering','rule'])[cols].sum().reset_index()
save(report,'Summary')
print(report[(report.ordering=='input')&(report['pop']!='vintage')].round(5).to_string(index=False))
ex=main[main.rule=='Exact'].set_index('key')
cc=main.copy()
cc['status']=np.sign(cc.key.map(ex.gain_vs_keep)).map({-1:'below',0:'equal',1:'above'})
cc['one']=1
strata=cc.groupby(['status','rule'])[['one']+cols].sum().reset_index()
save(strata,'Strata')
print(strata.loc[strata.rule.isin(['Keep','Exact','Matched']),['status','rule','one','extra','score','net','lost','gained','different']].round(6).to_string(index=False))
print('Matched additional approvals', (cc.loc[cc.rule=='Matched'].set_index('key').extra-ex.extra).value_counts().to_dict())
a=df('Capacity');b=df('Binding');g=df('Grid')
for pop in ['history','vintage']:
    r=b.query('pop==@pop and binding_budgets>0')
    v=g.query('pop==@pop and pct==90')
    print(pop,'any amended premium',sum(r.amended_hits>0),'nonbinding at 90%',sum(v.keep==0))
    print('capacity-pairs share',r.amended_hits.sum()/r.binding_budgets.sum(),'equal screen weight',(r.amended_hits/r.binding_budgets).mean())
    print('common budget at 90% - exact feasible / amended fails',[(i,int(((v.exact<=i)&(v.amended>i)).sum())) for i in range(0,25) if ((v.exact<=i)&(v.amended>i)).any()])
    print('any premium in 101 percentages',g.query('pop==@pop and amended_gap>0').key.nunique())
    assert (v.keep>=v.amended).all() and (v.amended>=v.exact).all()

