"""Sensitivity of the release rule, using only grouped inputs. Run from Evidence.
The original D approvals already have capacity. A further x consume p*x/q units
of the revision desk's budget. At p/q=1 both operations cost one unit each.
Every screening decision keeps its own resources. Missing values mean infeasible.
"""
from Rescue import Profile, s, g, root
from functools import lru_cache
from itertools import combinations
import numpy as np
import pandas as pd
from math import ceil

def first(d,R,m,cap,cost,fixed=False):
    p,q=cost
    upper=m if fixed else R
    def fits(v):
        w=m if fixed else moves(v)
        return q*(w-v)+p*(v-d)<=q*cap
    if not fits(upper):return None
    lo=d-1;hi=upper
    while hi-lo>1:
        v=(lo+hi)//2
        if fits(v):hi=v
        else:lo=v
    assert fits(hi) and (hi==d or not fits(hi-1))
    return hi-d

def run():
    global moves
    by=[];trace=[]
    for key,sc in s.iterrows():
        prof=Profile(g[key],int(sc.K))
        K,D,M,G=map(int,[sc.K,sc.D,sc.M,sc.G])
        @lru_cache(None)
        def moves(v):
            return prof.evaluate(v,G,K,0)[0]
        R=moves(K)
        assert D<=R<=M<=G and moves(D)==M and moves(R)==R
        budgets=[('benchmark',pc,pc*(G-D)//100)for pc in (80,90,95,100)]+[('seats',pc,pc*K//100)for pc in (10,20,30)]
        for lab,pc,b in budgets:
            for p,q in ((0,1),(1,2),(1,1)):
                x=first(D,R,M,b,(p,q),True)
                y=first(D,R,M,b,(p,q),False)
                if x is not None: assert y is not None and 0<=y<=x
                if p==q:assert (y is None)==(R-D>b) and (x is None)==(M-D>b)
                if p==0:assert x==max(M-D-b,0)
                by.append((str(key),int(sc.Year),int(sc.Month),sc.Sample,K,D,M,R,G,lab,pc,b,p/q,int(M-D>b),x,y,None if y is None else moves(D+y),None if y is None else moves(D+y)-D-y))
        if str(key)=='2022' and sc.Sample=='Known':
            for x in range(0,327):
                r=moves(min(D+x,R));trace.append((x,D+x,M-D-x,r,max(0,r-D-x),90*(G-D)//100))
    cols='key year month cohort seats d m R G basis pct b load over fixed reselect moves revisions'.split()
    z=pd.DataFrame(by,columns=cols)
    j=z.query("load==0 and basis=='benchmark'").copy()
    ref=pd.read_csv(root/'Capacity.csv').query('lag==7')
    u=j.merge(ref,left_on=['key','pct'],right_on=['key','share'],validate='one_to_one',suffixes=('','_original'))
    assert len(u)==len(ref)==736 and (u.reselect==u.immediate).all() and (u.fixed==u.frozen).all() and (u.moves==u.imoves).all()
    for a in cols[-4:]:z[a]=z[a].astype('Int64')
    z.to_csv(root/'ChannelDetails.csv',index=False)
    T=pd.DataFrame(trace,columns='extra exceptions fixed_revisions moves revisions b'.split())
    assert len(T)==327
    T.to_csv(root/'ChannelExample.csv',index=False)
    records=[]
    for (l,pc,k),v in z.groupby(['basis','pct','load']):
        ok=v.fixed.notna();oo=v.reselect.notna()
        assert (ok<=oo).all()
        records.append((l,pc,k,len(v),v.over.sum(),ok.sum(),oo.sum(),(oo&~ok).sum(),(~oo).sum(),v.loc[ok,'fixed'].sum(),v.loc[ok,'reselect'].sum(),(v.loc[ok,'fixed']>v.loc[ok,'reselect']).sum(),v.loc[oo,'reselect'].sum()))
    op=pd.DataFrame(records,columns='basis pct load n over fixed_ok opt_ok rescued neither fixed_both opt_both save_both opt_all_feasible'.split())
    op.to_csv(root/'ChannelSummary.csv',index=False)
    print(op.to_string(index=False));print(T.iloc[[0,11,12,326]].to_string(index=False))
    a=z.query("basis=='benchmark' and pct==90 and load==0").copy()
    a['saved']=a.fixed-a.reselect
    print('totals',a[['d','fixed','reselect','saved']].sum().to_dict())
    print('medians',a[a.over==1][['fixed','reselect','saved']].median().to_dict())
    print('top10',a.saved.nlargest(10).sum())
    print('trials by year',a.groupby('year').saved.sum().to_dict())
    for by in ['year','cohort']:
        o=a.groupby(by)[['fixed','reselect','saved']].sum()
        keep=a[['fixed','reselect','saved']].sum()-o
        rg=100*keep.saved/keep.fixed
        print('omit',by,len(o),min(rg),max(rg),o.saved.idxmax(),o.saved.max())
    print('later',a.loc[(100*a.year+a.month)>=202510,['d','fixed','reselect','saved']].sum().to_dict())

def exhaustive():
    global moves
    rng=np.random.default_rng(29573);count=0;cases=0
    for k in range(2,6):
        n=2*k;opts=list(map(frozenset,combinations(range(n),k)));L=opts[0]
        for _ in range(25):
            # A union of two principal ideals, with no assumption of a cutoff block.
            tops=[sorted(opts[int(rng.integers(len(opts)))])for _ in range(2)]
            f=[S for S in opts if any(all(i<=j for i,j in zip(sorted(S),t))for t in tops)]
            score=rng.integers(0,40,n)
            z=(sum(score[:k])+sum(sorted(score)[-k:])+1)//2
            T=[A for A in opts if score[list(A)].sum()>=z]
            r,u,a=map(np.array,zip(*[(len(A-L),len(S-L),len(A-S)) for A in T for S in f]))
            R=int(min(r))
            for D in range(int(min(a)),R+1):
                def moves(x):return int(min(r[a<=x]))
                M=moves(D);W=next(A for A in T if len(A-L)==M and min(len(A-S)for S in f)<=D)
                U=np.array([len(S-L)for S in f]);A=np.array([len(W-S)for S in f])
                for b in range(k+1):
                    for p,q in ((0,1),(1,2),(1,1)):
                        for fixed,V,H in ((False,u,a),(True,U,A)):
                            x=np.maximum(H-D,0)
                            ok=q*V+p*x<=b*q
                            truth=int(min(x[ok]))if ok.any()else None
                            assert truth==first(D,R,M,b,(p,q),fixed)
                            count+=1
            cases+=1
    print('direct checks',cases,count)
    return count
if __name__=='__main__':run();exhaustive()
