"""Rebuild the article tables, the paired release comparisons and exact common-order tie distributions."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import hypergeom
from Dual import s,df
p=Path(__file__).resolve().parent
def read(path):return pd.read_csv(p/(path+'.csv'))
def emit(t,name):
    t.to_csv(p/(name+'.csv'),index=False,float_format='%.12g')
def tables():
    a=read('ChannelPaired')
    old=read('ChannelDetails').query('basis=="benchmark" and load==0')
    comb=old.merge(a.query("pop=='history'"),left_on=['key','pct'],right_on=['key','share'],validate='one_to_one')
    assert len(comb)==736 and (comb.reselect==comb.extra).all() and (comb.fixed==comb.frozen).all() and (comb.moves==comb.r_reselect).all()
    late=set(old.loc[100*old.year+old.month>=202510,'key'])
    q=read("FieldCost").query("lag==7")
    t=a[a.key.isin(late)|(a['pop']=='vintage')].merge(q,on=['key','share'],suffixes=('','_old'),validate='one_to_one')
    assert len(t)==120 and (t.common+t.only_fixed==t.at0).all() and (t.common+t.only_reselect==t.ihits).all()
    assert (t.extra==t.immediate).all() and (t.frozen==t.frozen_old).all() and (t.r_reselect==t.imoves).all()
    assert (t.late_fixed==t.old).all()
    groups={'History':a[a['pop']=='history'],'Later':a[a.key.isin(late)],'April':a[a['pop']=='vintage']}
    out=[]
    for nm,t in groups.items():
        for sh,x in t.groupby('share'):
            u=x.sum(numeric_only=True)
            out.append([nm,sh,len(x),u.slots,u.timely,u.d,u.frozen,u.extra,u.d+u.frozen,u.d+u.extra,u.r_fixed,u.r_reselect,u.swaps,u.late_fixed,u.common+u.only_fixed,u.common+u.only_reselect,u.common,u.only_fixed,u.only_reselect,u.old_lo,u.old_hi,u.new_lo,u.new_hi])
    cols='group share screens slots opportunities base extra_fixed extra_reselected total_fixed total_reselected moves_fixed moves_reselected swaps wait fixed reselected both only_fixed only_reselected fixed_lo fixed_hi new_lo new_hi'.split()
    z=pd.DataFrame(out,columns=cols)
    emit(z,"ArticleRelease")
    w=z.query("share==90").set_index('group')
    assert w.loc['History',['extra_fixed','extra_reselected','total_fixed','total_reselected']].tolist()==[4853,461,37417,33025]
    assert w.loc['Later',['both','only_fixed','only_reselected']].tolist()==[297,2,1]
    assert w.loc['April',['both','only_fixed','only_reselected']].tolist()==[18,1,1]
    print(w.to_string())
    b=read('ChannelBlocks')
    dis=[];stats=[]
    for nm in groups:
        xx=b[b.segment!='intake'] if nm=='History' else b[b.segment==('later' if nm=='Later' else 'intake')]
        assert xx.eval('change*count').sum()==0 and (xx.change.abs()*xx['count']).sum()==2*w.at[nm,'swaps']
        law=np.ones(1);offset=0;ex=0.
        for r in xx.itertuples():
            n,e,m=int(r.n),int(r.events),abs(int(r.change))
            ex+=r.count*r.change*e/n
            if e==0:continue
            low=max(0,m-(n-e));high=min(m,e)
            pmf=hypergeom.pmf(np.arange(low,high+1),n,e,m)
            if r.change<0:pmf=pmf[::-1];low=-high
            for _ in range(r.count):law=np.convolve(law,pmf);offset+=low
        idx=np.arange(len(law))+offset
        assert abs(law.sum()-1)<1e-9 and abs(law@idx-ex)<1e-8
        stats.append([nm,ex,law[idx<0].sum(),law[idx==0].sum(),law[idx>0].sum(),min(idx),max(idx)])
        for t,mass in zip(idx,law):dis.append([nm,t,mass])
    stat=pd.DataFrame(stats,columns='group expected loss tie gain minimum maximum'.split())
    emit(stat,'ArticleTie');emit(pd.DataFrame(dis,columns='group difference probability'.split()),'ArticleTieMass')
    print(stat.to_string(index=False))
    totals=read('../Policy_totals').set_index('policy')
    sel=['Greedy','Minimum','Notice','Overlay','OnePass','Floor','Closed','Reopen']
    emit(totals.loc[sel].reset_index(),'ArticlePolicies')
    ta=read('../Update/Tails').set_index(['key','policy'])
    mp=read('../Update/Matched').query('policy=="Reopen" and against=="Closed"').set_index('key')
    rel=read('Contrasts').set_index('policy')
    u,v=[int(totals.loc[x,'Early']) for x in ['Reopen','Closed']]
    def loss(t):return (t.d0-t.d1).astype(int)
    x=loss(ta.xs("Reopen",level=1)).reindex(mp.index)
    y=loss(ta.xs("Closed",level=1)).reindex(mp.index)
    a=loss(ta.xs("Admission",level=1)).reindex(mp.index)
    assert (x[mp.ins>0]==y[mp.ins>0]).all() and mp.ins.sum()==232
    values=[('None',0,0),('Admissions',a.sum(),0),('More moves',x[mp.move_diff>0].sum(),0),
        ('Different batches',x[mp.ins>0].sum(),0),('Both',x[mp.ins>0].sum(),y[mp.ins>0].sum()),
        ('Relative to Minimum',rel.loc['R-M','exposure'],rel.loc['C-M','exposure'])]
    tr=pd.DataFrame([(k,u-i,v-j,u-v-i+j) for k,i,j in values],columns=['trigger','Reopen','Closed','difference'])
    assert list(tr.difference)==[2,2,1,-8,2,2]
    emit(tr,'ArticleTriggers');print(tr.to_string(index=False))
if __name__=='__main__':tables()
