"""Trace-driven implementation experiment for the revised manuscript.

Use Python 3.10+, numpy and matplotlib. From any directory run
    python Replay.py [path/to/Research_Data.json]
Grouped records suffice. No solver, inference on firms or downloaded data.
"""
import csv, json, sys, itertools, hashlib, math
from pathlib import Path
from collections import Counter, defaultdict
from fractions import Fraction
import numpy as np

HERE = Path(__file__).resolve().parent
DATA = Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'Original'/'Data'/'Research_Data.json'
source = DATA.read_bytes()
raw = json.loads(source)['datasets']
def rows(k):
    return [dict(zip(raw[k]['fields'],r)) for r in raw[k]['records']]
def save(name,rr):
    with (HERE/(name+'.csv')).open('w',encoding='utf-8',newline='') as stream:
        dw=csv.DictWriter(stream,fieldnames=list(rr[0])); dw.writeheader(); dw.writerows(rr)
scope={r['Date']:r for r in rows('Scope')}
actions={(r['Date'],r['Policy']):r for r in rows('Issued')}
assert len(scope)==184 and len(actions)==5520
def stamp(k):
    t=scope[k]
    return (t['Year'],t['Month'])
dates=sorted(set(map(stamp,scope)))
assert len(dates)==31 and all((y*12+m)-(v*12+w)==6 for (y,m),(v,w) in zip(dates[1:],dates))
A,B,M='Reopen','Closed','Minimum'
pairs=[(A,M),(B,M),(A,B)]
signed=defaultdict(Counter)
for r in rows('ChangedCases'):
    a,b,k=r['Policy'],r['Against'],r['Date']
    assert scope[k]['Sample']==r['Sample']
    assert r['Side'] in ('In','Out')
    signed[k,a,b][r['Days']]+=1 if r['Side']=='In' else -1
def diff(k,a,b,h=30):
    return sum(s for day,s in signed[k,a,b].items() if day>h)
# Not all covered firms are available. Only signed differences are identified.
for k,r in scope.items():
    for a,b in pairs:
        for h,col in [(0,'Events'),(30,'Early')]:
            assert actions[k,a][col]-actions[k,b][col]==diff(k,a,b,h)
    for h in range(185):
        assert diff(k,A,B,h)==diff(k,A,M,h)-diff(k,B,M,h)
    for a in (A,B,M):
        assert r['M']<=actions[k,a]['Moves']<=r['G']
summary=[]
for pol in sorted(set(a for k,a in actions)):
    diffs=[actions[k,pol]['Early']-actions[k,M]['Early'] for k in scope]
    summary.append(dict(policy=pol,**{x:sum(actions[k,pol][x] for k in scope) for x in ['Events','Early','Moves','Novel']},
        wins_vs_min=sum(i>0 for i in diffs),ties_vs_min=diffs.count(0),losses_vs_min=sum(i<0 for i in diffs)))
save('Policy_totals',summary)
print('Trace',hashlib.sha256(source).hexdigest(),len(dates),dates[0],dates[-1])
print([r for r in summary if r['policy'] in (A,B,M,'Greedy','Floor','OnePass','Notice','Overlay')])
def response(k,policy,slack,delay):
    r=scope[k]; extra=actions[k,policy]['Moves']-r['M']
    if extra>math.floor(slack*(r['G']-r['M'])):
        return np.array([0,0,1],dtype=int)
    return np.array([diff(k,policy,M,30+delay),extra,0],dtype=int)
def trace(slack,delay):
    out=np.zeros((len(dates),2,3),dtype=np.int64)
    for k in scope:
        for i,pol in enumerate((A,B)):
            out[dates.index(stamp(k)),i]+=response(k,pol,slack,delay)
    return out
def reward(t):
    return np.concatenate((t,t[:,0:1]-t[:,1:2]),axis=1)
normal=trace(1,0)
# Joint distribution of cumulative signed warnings and the current state.
def exact(pay,p,rho):
    transition=rho*np.eye(2)+(1-rho)*np.array([[1-p,p],[1-p,p]])
    states={(0,int(pay[0,0])):1-p,(1,int(pay[0,1])):p}
    for row in pay[1:]:
        after=defaultdict(float)
        for (last,x),w in states.items():
            for j in range(2):
                after[j,x+int(row[j])]+=w*transition[last,j]
        states=after
    mass=defaultdict(float)
    for (j,x),w in states.items():mass[x]+=w
    assert abs(sum(mass.values())-1)<1e-12
    mean=sum(x*w for x,w in mass.items())
    var=sum(w*(x-mean)**2 for x,w in mass.items())
    assert abs(mean-pay.sum(axis=0)@np.array([1-p,p]))<1e-11
    d=pay[:,1]-pay[:,0]
    cov=p*(1-p)*rho**np.abs(np.subtract.outer(np.arange(len(d)),np.arange(len(d))))
    assert abs(var-d@cov@d)<1e-10
    return mass,mean,math.sqrt(var)
def exhaustive(pay,p,rho):
    agg=Counter()
    for seq in itertools.product(range(2),repeat=len(pay)):
        pr=p if seq[0] else 1-p
        for i,j in zip(seq,seq[1:]):
            pr*=rho*(i==j)+(1-rho)*(p if j else 1-p)
        agg[sum(x[j] for x,j in zip(pay,seq))]+=pr
    return agg
def path(seed,n,p,rho):
    gen=np.random.Generator(np.random.PCG64(seed))
    x=np.zeros((n,len(dates)),dtype=np.int8)
    x[:,0]=gen.random(n)<p
    for t in range(1,len(dates)):
        x[:,t]=gen.random(n)<(rho*x[:,t-1]+(1-rho)*p)
    return x
scenarios=[];laws=[];mc=[]; clocks=[]
n=100000
for pi,rho in itertools.product([.25,.5,.75],[0,.5,.9]):
    seed=20261229
    states=path(seed,n,pi,rho)
    for slack,delay in itertools.product([0,.25,1],[0,14,30,60]):
        stress=trace(slack,delay)
        for j,(a,b) in enumerate(pairs):
            matrix=np.stack([reward(normal)[:,j,:],reward(stress)[:,j,:]],axis=1)
            pay=matrix[:,:,0]
            law,mean,sd=exact(pay,pi,rho)
            neg=sum(w for x,w in law.items() if x<0)
            pos=sum(w for x,w in law.items() if x>0)
            info=dict(policy=a,against=b,p=pi,rho=rho,slack=slack,delay=delay)
            scenarios.append(dict(**info,normal=int(pay[:,0].sum()),stress=int(pay[:,1].sum()),
                expected=mean,sd=sd,loss=neg,tie=law[0],win=pos,
                extra_moves=matrix[:,:,1].sum(axis=0)@np.array([1-pi,pi]),
                fallbacks=matrix[:,:,2].sum(axis=0)@np.array([1-pi,pi])))
            for x,w in sorted(law.items()):
                if w>0:laws.append(dict(**info,net=x,probability=w))
            if pi==.5 and delay==30 and slack in (0,1):
                small=pay[:10]; brute=exhaustive(small,pi,rho); short=exact(small,pi,rho)[0]
                assert max(abs(brute[x]-short[x]) for x in set(brute)|set(short))<1.e-12
                # Simulated rewards are accumulated pathwise with common shocks.
                sample=pay[np.arange(len(pay)),states].sum(axis=1)
                mc.append(dict(**info,n=n,seed=seed,mean_exact=mean,mean_mc=sample.mean(),
                        mcse=sample.std(ddof=1)/np.sqrt(n),loss_exact=neg,loss_mc=(sample<0).mean(),
                        loss_mcse=(sample<0).std(ddof=1)/np.sqrt(n)))
                if j==0:print(scenarios[-1])
for k in range(0,91):
    out=reward(trace(1,k)).sum(axis=0)[:,0]
    clocks.append(dict(extra_days=k,Reopen_vs_Minimum=out[0],Closed_vs_Minimum=out[1],Reopen_vs_Closed=out[2]))
save('Scenarios',scenarios);save('Probability_mass',laws);save('Monte_Carlo',mc);save('Delay_response',clocks)
save('Calendar',[dict(year=y,month=m,screens=sum(stamp(k)==(y,m) for k in scope),
    **{pol+'_'+name:int(t[i,j,0]) for name,t in [('normal',normal),('delay',trace(1,30)),('tight_delay',trace(0,30))] for j,pol in enumerate([A,B])})
    for i,(y,m) in enumerate(dates)])
print('Max MC discrepancies',max(abs(r['mean_exact']-r['mean_mc']) for r in mc),max(abs(r['loss_exact']-r['loss_mc']) for r in mc))
print('MCSE max',max(r['mcse'] for r in mc),max(r['loss_mcse'] for r in mc))
# Check the conditional sensitivity certificate for Second.
pvals=[r for r in rows('Precedence') if r['Sample']=='Second' and r['Early']==1]
assert len(pvals)==12 and sum(r['Blocked'] for r in pvals)==11
assert min(r['Gap'] for r in pvals if r['Blocked'])==1204
assert [r['Date'] for r in pvals if not r['Blocked']]==['QA2022']
r=scope['QA2022']; K,U,N=r['K'],r['Union'],r['Firms']
gap_rows=[]
for v in rows('CommonPrice'):
    q=v['Q']
    if q==0:
        assert v['With'] is None
        continue
    g=v['Best']-int(v['With'])
    aq=min(q,N-U-q)+min(K-q,U-K+q)
    gap_rows.append(dict(q=q,gap=g,a_q=aq,all_limit=str(Fraction(g,2*aq)),outsider_limit=str(Fraction(g,2*q))))
assert min(Fraction(r['all_limit']) for r in gap_rows)==Fraction(271,48)
assert min(Fraction(r['outsider_limit']) for r in gap_rows)==Fraction(271,12)
save('Sensitivity',gap_rows)
print('Bounds',gap_rows)


# A clean cross-policy capacity-only sensitivity study. With zero delay the
# published early counts suffice even when the fallback is changed to Floor.
capacity=[]
for fallback in (M,'Floor'):
    for slack in (0,.25,1):
        for policy in sorted({a for k,a in actions}):
            amounts=np.zeros((len(dates),2),dtype=np.int64)
            rejected=0
            for k,r in scope.items():
                plan=actions[k,policy]
                assert r['M']<=plan['Moves']<=r['G']
                over=plan['Moves']>r['M']+math.floor(slack*(r['G']-r['M']))
                chosen=actions[k,fallback] if over else plan
                assert chosen['Moves']<=r['M']+math.floor(slack*(r['G']-r['M']))
                amounts[dates.index(stamp(k))]+=[plan['Early']-actions[k,M]['Early'],chosen['Early']-actions[k,M]['Early']]
                rejected+=int(over)
            law,avg,sd=exact(amounts,.5,.5)
            capacity.append(dict(policy=policy,fallback=fallback,slack=slack,normal=amounts[:,0].sum(),stressed=amounts[:,1].sum(),fall_back_if_all_stressed=rejected,mean=round(avg,5),sd=round(sd,6),loss=sum(w for x,w in law.items() if x<0)))
save('Capacity_only',capacity)
for r in capacity:
    if r['policy'] in (A,B,'Notice','Greedy') and r['slack']==0:print('Backup',r)
# Explicit positive-gap replacement for the online tie example.
def fixture():
    import itertools
    from math import log
    u=[20000]*6+[10000]*24;v=[19994]*3+[19982]*3+[10003]*24
    assert sum(u)==sum(v) and v[2]-v[3]==12==sum(u)/30000
    assert all(max(x*(10**6-y)/(y*(10**6-x)),y*(10**6-x)/(x*(10**6-y)))<=1.05 for x,y in zip(u,v))
    G=sum(max(log(x/y)-.005,log((10**6-x)/(10**6-y))) for x,y in zip(u,v))
    assert G< -7.4e-7
    primary=[0,5,5,3,8,10,3];lo=[0,7,2,5,8,9,3];hi=[0,9,4,6,14,12,5]
    def score(t,reference):
        return sum(lo[j] for j in t-reference)-sum(hi[j] for j in reference-t)-2*(len(t-{1,2,3})-len(reference-{1,2,3}))
    feasible=[]
    for x in itertools.combinations(range(1,7),3):
        t=set(x);z=sum(primary[i] for i in x);m=len(t-{1,2,3})
        if z>=18 and m<=2:feasible.append(dict(List=''.join(map(str,x)),moves=m,primary=z,from_M=score(t,{1,2,5}),from_B=score(t,{1,3,5})))
    assert len(feasible)==9 and max(w['from_M'] for w in feasible)==2 and max(w['from_B'] for w in feasible)==0
    save('Feasible_example',feasible)
    print('Feasible replacement loss',G)
fixture()