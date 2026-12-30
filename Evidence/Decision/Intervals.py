"""Finite audit records evaluated on exactly the same simulated histories as Deletion.py."""
import numpy as np
from scipy.stats import beta
from pathlib import Path
def inspect(x,y,r,c,truth,baseline,order,design,dep,technique):
    # Do not advance the random stream that generates the histories.
    # Draw in the natural batch order, then apply the audit permutation.
    rng=np.random.default_rng(9224+100*['French','Diffuse','Clustered'].index(design)+dep)
    ix=order[:,:7]
    sub=lambda a:np.take_along_axis(a,ix,axis=1)
    left,right=sub(x),sub(y)
    results=[]
    for m in (10,50,200):
        # 14 two-sided Clopper-Pearson intervals for 7 policy pairs.
        a=.05/28;j=np.arange(m+1)
        low=np.zeros(m+1);hi=np.ones(m+1)
        low[1:]=beta.ppf(a,j[1:],m-j[1:]+1);hi[:-1]=beta.ppf(1-a,j[:-1]+1,m-j[:-1])
        ur=sub(rng.binomial(m,r));uc=sub(rng.binomial(m,c))
        lower=baseline-(left*hi[ur]).sum(1)+(right*low[uc]).sum(1)-x.sum(1)+left.sum(1)
        upper=baseline-(left*low[ur]).sum(1)+(right*hi[uc]).sum(1)+y.sum(1)-right.sum(1)
        good=lower>1e-10;bad=upper<-1e-10
        assert np.all(lower<=upper+1e-10)
        results.append(dict(design=design,association=dep,method=technique,records=m,histories=len(x),
                            decisive=int(sum(good|bad)),sign_errors=int(sum((good&(truth<=0))|(bad&(truth>=0)))),
                            misses=int(sum((truth<lower-1e-10)|(truth>upper+1e-10))),mean_width=np.mean(upper-lower)))
    return results
