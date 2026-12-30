"""Rebuild release tables and sensitivity results. All exports are grouped."""
from Model import *
import pandas as pd
def read(name):
    return pd.read_csv(here/(name+'.csv'),dtype={'key':str,'screen':str})
def block(f):
    return [('History',f[f['pop']=='history']),('Later',f[(f['pop']=='history')&(f.stamp>='2025-10-01')]),('April',f[f['pop']=='vintage'])]
def main():
    L=read('Linked').rename(columns={'screen':'key'})
    F=read('Frontier')
    A=pd.read_csv(src/'Bilateral/ChannelPaired.csv',dtype={'key':str}).query("share==90")
    t=L.merge(A,on=['pop','key','timely','swaps','common'],validate='one_to_one').merge(F,on=['pop','key','b'],validate='one_to_one')
    assert len(t)==198 and t.match.eq(1).all() and (t.extra==t.direct).all() and (t.frozen==t.fixed).all()
    assert (t.fixed_only==t.only_fixed).all() and (t.new_only==t.only_reselect).all() and (t.wait==t.late_fixed).all()
    assert (t.K==t.slots).all() and (t.M==t.r_fixed).all() and (t.D==t.d).all()
    t['keep']=t.common+t.fixed_only;t['select']=t.common+t.new_only;t['change']=t['select']-t.keep
    t['keep_rev']=t.r_fixed-t.D-t.fixed;t['flex_rev']=t.r_reselect-t.D-t.direct
    t['saved']=t.fixed-t.direct;t['keep_total']=t.D+t.fixed;t['flex_total']=t.D+t.direct
    t['year']=t.stamp.str[:4]
    cols='firms K D fixed direct keep_total flex_total r_fixed r_reselect keep_rev flex_rev expected_F expected_T observed_F observed_T keep select common fixed_only new_only change wait swaps saved'.split()
    summary=pd.DataFrame([{'segment':s,'n':len(g),**g[cols].sum().to_dict()} for s,g in block(t)])
    summary.to_csv(here/'Release.csv',index=False)
    print(summary.round(3).to_string(index=False))
    h=t[t['pop']=='history'].copy()
    h.groupby('year')[['firms','events','expected_u']+cols[1:]].sum().to_csv(here/'Years.csv')
    assert (h.groupby('year').expected_u.sum()>h.groupby('year').events.sum()).all()
    dates=h.groupby('stamp').change.sum()
    print('dates',dates.value_counts().to_dict(),'positive, equal, negative',sum(dates>0),sum(dates==0),sum(dates<0))
    print('C_6 savings',t.loc[t.key=='C_6','saved'].sum())
    book=json.loads((src/'Original/Data/Research_Data.json').read_bytes())['datasets']['Scope']
    meta=pd.DataFrame(book['records'],columns=book['fields']).set_index('Date')
    h['cohort']=h.key.map(meta.Sample);assert h.cohort.notna().all()
    drop=[]
    for k in ['year','cohort','stamp']:
        for v,g in h.groupby(k):
            drop.append(dict(unit=k,omit=v,change=h.change.sum()-g.change.sum(),savings=h.saved.sum()-g.saved.sum()))
    pd.DataFrame(drop).to_csv(here/'Omit.csv',index=False)
    print('Stress',read('Strength').query("pop=='history'").groupby('pct')[['fixed','flex','fixed_unit','flex_unit']].sum())
    a=read('ForecastChecks');D=read('ByDate');rows=[]
    for name,g in block(a):
        for label,y in g.groupby('model'):
            q=D[(D.model==label)&D.stamp.isin(y.stamp)]
            assert y.events.sum()==q.events.sum() and abs(y.expected.sum()-q.expected.sum())<1.e-5
            fields='n K events expected expected_top observed_top D R M fixed extra moves keep_hits flex_hits keep_early flex_early fixed_caps fixed_cap_moves'.split()
            out=y[fields].sum().to_dict()
            rows.append(dict(segment=name,model=label,screens=len(y),dates=len(q),**out,
                OE=out['events']/out['expected'],topOE=out['observed_top']/out['expected_top'],
                recall=out['observed_top']/out['events'],**q[['AP','brier','offset','intercept','slope']].mean().to_dict()))
    report=pd.DataFrame(rows)
    report.to_csv(here/'ForecastTable.csv',index=False)
    print(report.query("segment=='History'")[['model','screens','OE','topOE','recall','AP','brier','offset','intercept','slope']].round(6).to_string(index=False))
    print(report.query("segment!='History' and model in ['grade','slope','joint30']")[['segment','model','OE','fixed','extra','keep_early','flex_early']].round(4).to_string(index=False))
    print(read('MatureWait').query('over==1').groupby(['method','pop'])[['over','delayed_keep','delayed_any']].sum())
    u=read('Thresholds').query("pop=='history' and (lead==30 or wait==0)").groupby(['lead','wait'])[['queued','keep','select']].sum()
    print(u)
    audit=read('Finite').groupby(['method','records'])[['histories','decisive','sign_errors','misses']].sum()
    assert len(audit)==9 and audit.histories.eq(18000).all()
    print(audit)
    # Two-sided sign balance is descriptive. Years are not assumed independent.
    assert len(read('Recurrence'))==1 and read('Recurrence').net.item()==h.change.sum()
    assert read('Times').shape[0]==3117 and F.checks.sum()==74294
if __name__=='__main__':main()
