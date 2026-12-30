"""Chronological recalibration from screen sizes and calendar score moments."""
from Model import *
import pandas as pd
from scipy.special import expit,logit
from scipy.optimize import brentq
def fit(x,w,events,sumlog):
    def alpha(b):
        return brentq(lambda a:np.sum(w*expit(a+b*x))-events,-150.,150.)
    def g(b):
        return np.sum(w*x*expit(alpha(b)+b*x))-sumlog
    b=brentq(g,-3.,4.)
    return alpha(1.),alpha(b),b
def coefficients(data):
    # data[t]: aggregated X, frequency and event sufficient statistics by date.
    rows=[]
    for t in sorted(data):
        prev=[k for k in sorted(data) if k+pd.DateOffset(months=8)<t and k>=t-pd.DateOffset(months=44)]
        if not prev:continue
        X=np.concatenate([data[d][0] for d in prev]);w=np.concatenate([data[d][1] for d in prev])
        h=dict(stamp=str(t.date()),last=str(prev[-1].date()),dates=len(prev))
        for l in (0,30,37):
            n=sum(data[d][2][l][0] for d in prev)
            offset,a,b=fit(X,w,n,sum(data[d][2][l][1] for d in prev))
            h.update({f'offset{l}':offset,f'a{l}':a,f'b{l}':b,f'Y{l}':int(n)})
        rows.append(h)
    return pd.DataFrame(rows)
def scoring(s,r,kind):
    x=logit(np.clip(s,1e-9,1-1e-9))
    def direct(l):return expit(r[f'a{l}']+r[f'b{l}']*x)
    if kind=='grade':return s
    if kind=='offset':return expit(x+r.offset0)
    if kind=='slope':return direct(0)
    if kind=='proxy30':return direct(0)*r.Y30/r.Y0
    if kind=='proxy37':return direct(0)*r.Y37/r.Y0
    if kind=='joint30':return direct(30)
    if kind=='joint37':return np.minimum(direct(30),direct(37))
    raise KeyError(kind)
def profile(p):
    return np.rint(p*10**9).astype('int64')
def load():
    pops=pd.read_csv(here/'Linked.csv',dtype={'screen':str}).set_index('screen')
    mom=pd.read_csv(here/'Moments.csv',index_col='stamp')
    u=collections.defaultdict(list)
    for key,meta,items in records():
        h=pops.loc[key];vals=np.array([s for i,s,n in items]);w=np.array([n for i,s,n in items])
        p=vals*h.expected_u/np.sum(vals*w)
        assert p.max()<1 and p.min()>0
        u[h.stamp].append((logit(np.clip(p,1e-9,1-1e-9)),w))
    data={}
    for t,arrays in u.items():
        x,w=[np.concatenate(g) for g in zip(*arrays)]
        y={l:(mom.loc[t,'e'+str(l)],mom.loc[t,'sum'+str(l)]) for l in (0,30,37)}
        data[pd.Timestamp(t)]=(x,w,y)
    return data,pops
def public():
    data,pops=load()
    coef=coefficients(data);coef.to_csv(here/'Roll.csv',index=False)
    co=coef.set_index('stamp')
    outcomes=pd.read_csv(here/'ForecastChecks.csv',dtype={'key':str}).set_index(['key','model'])
    checks=0
    for key,meta,items in records():
        u=pops.loc[key]
        if u.stamp not in co.index:continue
        vals=np.array([s for i,s,n in items]);w=np.array([n for i,s,n in items])
        p=vals*u.expected_u/np.sum(w*vals)
        for kind in ['grade','offset','slope','joint30','joint37','proxy30','proxy37']:
            y=scoring(p,co.loc[u.stamp],kind)
            assert abs((w*y).sum()-outcomes.loc[(key,kind),'expected'])<1e-6
            s=vals if kind=='grade' else profile(y)
            z=Prefix([(i,int(v),n) for (i,_,n),v in zip(items,s)])
            g=z.target();D,R,M=z.limits(g)
            row=outcomes.loc[(key,kind)]
            assert (D,R,M,z.solve(D,z.K,int(meta['b']),g))==tuple(row[c] for c in ('D','R','M','extra'))
            checks+=1
    print('Cross-checked rolling profiles, projections and resource decisions',checks)
if __name__=='__main__':public()

