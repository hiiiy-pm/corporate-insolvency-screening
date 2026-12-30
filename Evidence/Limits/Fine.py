"""Proof checks, constructive stress tests and a budgeted replay on population Y.
Run python -B Limits/Fine.py from Evidence. Add --measure only for new clocks.
Timers report a grouped replay, excluding the controlled generation of cuts.
"""
from pathlib import Path
from fractions import Fraction as Q
from itertools import accumulate
from bisect import bisect_left
from time import perf_counter_ns as now
from statistics import median
from collections import Counter
from math import ceil
import argparse, csv, json, random, heapq
root=Path(__file__).resolve().parent
out=root/'fine'
src=root.parent/'Release'
def get(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(name,rows):
    with (out/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

# Values are millionths unless a division by B is explicit.
B=10**6
u=[30000,29660,28300,200]
cnt=[6,10,8,56]
rho=Q(1,200)
M=sum(x*k for x,k in zip(u,cnt))
g=Q(M,80000)
def odds(x):return Q(x,B-x)
def high(x):return Q(21*x,20*B+x)
def low(x):return Q(20*x,21*B-x)
def verify(rows,scale,official):
    assert sum(n*p for i,n,p,t in rows)==M*scale
    assert [sum(n for i,n,p,t in rows if i==j) for j in range(4)]==[k*scale for k in cnt]
    ratios=[odds(p)/odds(u[i]) for i,n,p,t in rows]
    assert min(ratios)>=Q(20,21) and max(ratios)<=Q(21,20)
    if not official:return
    assert sum(n*t for i,n,p,t in rows)==8*scale
    assert min(p for i,n,p,t in rows if t)-max(p for i,n,p,t in rows if not t)==9>=g
    assert min(ratios)>=1/(1+rho+rho*rho/2)
    return sum(n*Q(p-u[i],B-p) for i,n,p,t in rows)
def proof():
    assert M==714200 and high(u[-1])<low(u[2])
    one=verify([(0,6,29855,0),(1,8,29864,1),(1,2,29517,0),(2,8,28200,0),(3,56,200+Q(324,56),0)],1,True)
    two=verify([(0,6,29855,1),(1,10,29517,0),(2,2,29526,1),(2,6,28200,0),(3,56,208,0)],1,True)
    assert one<Q(-838,10**8) and two<Q(-1298,10**8)
    # Minimize the maximum of the two affine lower tangents, using an
    # easier split at p=(1-rho)*u for the first three groups.
    nu=Q(1029,1000)
    total=0
    for i,x in enumerate(u):
        p=Q(x,B)
        h=1/(1-p)-nu
        if i<3:assert h>0;total-=cnt[i]*h*rho*p
        else:assert h<0;total+=cnt[i]*h*(high(x)-p)
    top=Q(u[0],B);cap=high(u[2])-g/B
    omitted=1-cap/top-rho+nu*(top-cap)
    assert total>Q(-20324,10**9) and omitted>Q(6542,10**6) and -total*320<omitted
    print('Witness loss bounds',float(one),float(two),'baseline and penalty',float(total),float(omitted))
    save('Rational',[dict(witness_B=str(one),witness_C=str(two),base=str(total),omission=str(omitted),ratio=str(-total/omitted))])

def instances():
    for m in [1,4,8,16,64,256]:
        for tag in ('flat','split30','split60','paired'):
            rng=random.Random(70131+m)
            a=[rng.randrange(1,61) if tag=='paired' else {'flat':0,'split30':30,'split60':60}[tag] for _ in range(4*m)]
            w=[300+sign*x for x in a for sign in (1,-1)]
            verify([(0,6*m,29000,0),(1,2*m,29000,0),(2,8*m,29600,0),(3,56*m,Q(11000,56),0)]+
                   [(1,n,29000+x,0) for x,n in Counter(w).items()],m,False)
            assert min(w)>=240 and max(w)<=360 and sum(w)==2400*m
            yield tag,m,w
def evaluate(m,w):
    val=sorted(w,reverse=True)
    target=sum(val)
    sums=list(accumulate(val,initial=0))
    def query(j):
        if j>=2*m:
            return 4*m
        # C in S implies r <= 2m+j < 4m. Otherwise use j slots on C.
        return j+bisect_left(sums,target-600*j)
    # Independent score scans at exact r. A C-free witness can contain
    # all retained scheduled firms, all chosen B and j extra scheduled firms.
    rows=[]
    for j in range(4*m+1):
        r=query(j)
        if j<2*m:
            k=r-j
            assert j<=r and k>=1 and sum(val[:k])+600*j>=target>sum(val[:k-1])+600*j
            assert (8*m-r)+k+j==8*m and (j==0 or r>8*m-2*j)
            assert j==0 or 600*j+sum(val[:8*m-3*j])<target
            if min(val)==max(val):assert r==8*m-j
        else:assert 600*(r-1)<target==600*r
        rows.append(r)
    hull=[]
    for j,r in enumerate(rows):
        while len(hull)>1:
            a,c=hull[-2:]
            if (rows[c]-rows[a])*(j-c)<=(r-rows[c])*(c-a):break
            hull.pop()
        hull.append(j)
    assert hull==[0]+list(range(2*m,4*m+1))
    assert all(u>=v for u,v in zip(rows,rows[1:]))
    return rows,query
def synthetic():
    front=[];tasks=[];search=[];checks=[]
    for tag,m,w in instances():
        vals,query=evaluate(m,w)
        if m==8 and tag in ('flat','split60'):assert vals[8]==(56 if tag=='flat' else 52)
        for d,r in enumerate(vals):
            h=max(8*m-2*d,4*m)
            front.append(dict(pattern=tag,m=m,d=d,r=r,h=h,above=r-h,supported=int(h==r)))
        if m<=8:
            # Independent relaxation. Ignore the official ranking but limit
            # C changes to the approval count. The other branch drops no A,
            # so r<4m precludes the target. Enumerate B and C counts by DP.
            best={0:0}
            for x in w:
                nxt=best.copy()
                for k,gain in best.items():nxt[k+1]=max(nxt.get(k+1,-1),gain+x)
                best=nxt
            for d in range(2*m):
                lower=min(k+c for k,v in best.items() for c in range(d+1) if k+c<=8*m and v+600*c>=2400*m)
                assert lower==vals[d]
                checks.append(dict(pattern=tag,m=m,d=d,minimum=lower))
        for b in range(8*m+1):
            x=next(j for j,r in enumerate(vals) if r-j<=b)
            a=min(2*m,8*m-b)
            lb=max(0,ceil(Q(8*m-b,3))) if b>=2*m else 4*m-b
            if b<2*m:a=4*m-b  # plateau with a supported point at every index
            assert lb<=x<=a
            assert query(x)-x<=b and (x==0 or query(x-1)-(x-1)>b)
            tasks.append(dict(pattern=tag,m=m,b=b,x=x,amended=a,hull=lb,miss2=max(a-x-2,0)))
            # Compare decision calls at identical target and stopping bound.
            if b!=6*m:continue
            for method in ('walk','bisect'):
                lo,hi=lb,a
                n=0
                hit=0 if hi==x else None
                record={}
                while lo<hi:
                    if n in (0,1,2,4,8,16,32,64,128,256):record[n]=(lo,hi)
                    d=hi-1 if method=='walk' else (hi+lo)//2
                    n+=1
                    if query(d)-d<=b:hi=d
                    else:lo=d+1
                    if hi==x and hit is None:hit=n
                assert lo==hi==x and hit is not None
                search.append(dict(pattern=tag,m=m,b=b,method=method,initial=a,lb=lb,x=x,first_fit=0,first_hit=hit,first_proof=n,
                                   **{f'gap_{k}':record.get(k,(x,x))[1]-record.get(k,(x,x))[0] for k in [0,1,2,4,8,16,32,64,128,256]}))
    save('StressDP',checks);save('StressFrontiers',front);save('StressTasks',tasks);save('StressSearch',search)
    print('Synthetic',len(front),len(tasks),sum(r['miss2']>0 for r in tasks),max(r['above'] for r in front))
    print([(r['m'],r['pattern'],r['method'],r['x'],r['first_hit'],r['first_proof']) for r in search if r['m'] in (8,64,256)])

def population():
    data=json.loads((src/'Seeds.json').read_bytes())
    final=get(src/'tables'/'Certified.csv')
    goal=data['goal']
    pools=[]
    for side in data['blocks']:
        v=[]
        for end,counts in side:
            for gain,n in counts:v.extend([gain]*n)
            assert len(v)==end or end==side[-1][0]
        pools.append((v,sorted(range(len(v)),key=lambda k:-v[k])))
    def gain(z,d,r):
        h=r-d
        assert h>=0
        if h>len(z['cuts'][0]):return None
        tot=0
        for (v,order),tops in zip(pools,z['cuts']):
            stack=[];selected=set();start=0
            for stop in tops[len(tops)-h:]:
                for k in range(start,stop):heapq.heappush(stack,(-v[k],k))
                start=stop
                neg,k=heapq.heappop(stack);tot-=neg;selected.add(k)
            assert len(selected)==h
            left=d
            for k in order:
                if k not in selected:
                    tot+=v[k];left-=1
                    if not left:break
            assert not left
        return tot
    cuts=get(src/'Receipts.csv')
    certified=[(Q(z['intercept']),Q(z['slope'])) for z in cuts if z['source']=='new']
    prior=[(Q(z['intercept']),Q(z['slope'])) for z in cuts if z['source']=='prior']
    assert len(certified)==20 and len(prior)==42 and len(final)==243
    def bound(lines,d):return max([1010]+[ceil(a-d*b) for a,b in lines])
    # Stop after a live work limit, with no transfer of incumbents between caps.
    def run(d,old,upper,mode):
        lo=old
        calls=visits=0
        marks=[('given',0,0,0,lo,upper,0)]
        t=now()
        seq=sorted(data['profiles'],key=lambda s:(abs(s['cap']-d),s['cap']))
        def tick(stage,origin=0):
            marks.append((stage,origin,visits,calls,lo,upper,now()-t))
        if mode=='bounds_first':
            lo=max(lo,bound(certified,d));tick('bounds')
        limit=3 if mode=='stop3' else 42
        for seed in seq[:limit]:
            if upper==lo:break
            visits+=1
            for r in range(lo,upper):
                calls+=1
                g=gain(seed,d,r)
                if g is None:break
                if g>=goal:
                    upper=r;break
            tick('ordinary',seed['cap'])
        if mode!='bounds_first' and upper!=lo:
            lo=max(lo,bound(certified,d));tick('bounds')
        if upper!=lo and d==data['last']['cap']:
            calls+=1
            if gain(data['last'],d,lo)>=goal:upper=lo
            tick('extra',d)
        return marks
    return data,final,prior,certified,bound,run,gain,goal
def yreplay(measure):
    data,final,prior,certified,bound,run,gain,goal=population()
    details=[];curves=[];timings=[];witnesses=[]
    modes=('seeds_first','bounds_first','stop3')
    comparisons=[]
    for z in final:
        d=int(z['d']);low=int(z['old_lower']);upper=int(z['old_upper'])
        optimum=int(z['new_upper'])
        assert bound(prior,d)==low<=optimum<=upper
        assert max(low,bound(certified,d))==optimum==int(z['new_lower'])
        # Validate at least one ranking witness for the final value at each cap.
        pool=sorted(data['profiles'],key=lambda q:(abs(q['cap']-d),q['cap']))+[data['last']]
        for candidate in pool:
            score=gain(candidate,d,optimum)
            if score is not None and score>=goal:
                witnesses.append(dict(d=d,origin=candidate['cap'],r=optimum,margin=score-goal))
                break
        else:raise AssertionError(('missing witness',d))
        for mode in modes:
            marks=run(d,low,upper,mode)
            _,_,visits,calls,l,h,_=marks[-1]
            assert l==h==optimum and all(x[4]<=optimum<=x[5] for x in marks)
            hit=next(k for k,x in enumerate(marks) if x[5]==optimum)
            proof=next(k for k,x in enumerate(marks) if x[4]==x[5])
            details.append(dict(d=d,method=mode,optimum=optimum,first_fit=0,first_hit=hit,first_proof=proof,
                                calls_at_hit=marks[hit][3],calls_at_proof=marks[proof][3],visits=visits,calls=calls))
            for j,(stage,seed,n,c,lo,hi,_) in enumerate(marks):
                curves.append(dict(d=d,method=mode,event=j,stage=stage,seed=seed,visits=n,calls=c,lower=lo,upper=hi,
                                   gap=hi-lo,hit=int(hi==optimum),proof=int(lo==hi)))
            # No newly acquired profile or bound can be used at a stop preceding its arrival.
            if mode=='seeds_first':
                stage1=[x for x in marks if x[0] in ('given','ordinary')]
                for k in (0,1,3,42):
                    rec=stage1[min(k,len(stage1)-1)]
                    comparisons.append((d,str(k),rec[2],rec[3],rec[4],rec[5],optimum))
                post=next((x for x in marks if x[0]=='bounds'),stage1[-1])
                comparisons.append((d,'42+lower',post[2],post[3],post[4],post[5],optimum))
                comparisons.append((d,'42+lower+extra',visits,calls,l,h,optimum))
                comparisons.append((d,'lower_only',0,0,bound(prior+certified,d),upper,optimum))
            if measure:
                samples=[]
                for rep in range(5):
                    q=run(d,low,upper,mode)
                    assert [x[:6] for x in q]==[x[:6] for x in marks]
                    samples.append((q[hit][-1],q[proof][-1]))
                timings.append(dict(d=d,method=mode,feasible_ns=0,hit_ns=median(u for u,v in samples),proof_ns=median(v for u,v in samples)))
    summary=[]
    for stage in ('0','1','3','42','lower_only','42+lower','42+lower+extra'):
        s=[x for x in comparisons if x[1]==stage]
        assert len(s)==243
        summary.append(dict(stage=stage,visits=sum(x[2] for x in s),calls=sum(x[3] for x in s),
                            hits=sum(x[5]==x[6] for x in s),proved=sum(x[4]==x[5] for x in s),
                            maxgap=max(x[5]-x[4] for x in s),sumgap=sum(x[5]-x[4] for x in s)))
    assert summary[-1]['proved']==243
    save('YWitness',witnesses);save('YTrace',curves);save('YStopping',details);save('YAblation',summary)
    if measure:save('YObserved',timings)
    clocks=get(out/'YObserved.csv')
    assert len(clocks)==len(details)
    for q,z in zip(clocks,details):
        assert q['method']==z['method'] and int(q['d'])==z['d']
        assert int(q['feasible_ns'])==0<=int(q['hit_ns'])<=int(q['proof_ns'])
        assert (int(q['hit_ns'])==0)==(z['first_hit']==0)
        assert (int(q['proof_ns'])==0)==(z['first_proof']==0)
    report=[]
    for mode in modes:
        a=[x for x in details if x['method']==mode]
        c=[x for x in clocks if x['method']==mode]
        report.append(dict(method=mode,total_calls=sum(x['calls'] for x in a),visits=sum(x['visits'] for x in a),
                           initial_hit=sum(x['first_hit']==0 for x in a),first_hit_ns=median(int(x['hit_ns']) for x in c),
                           proof_ns=median(int(x['proof_ns']) for x in c),first_hit_p90_ns=sorted(int(x['hit_ns']) for x in c)[218],
                           proof_p90_ns=sorted(int(x['proof_ns']) for x in c)[218]))
    save('YClocks',report)
    print(summary,report,sep='\n')
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions must be enabled.')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--measure',action='store_true',help='replace frozen grouped timing medians')
    args=parser.parse_args()
    out.mkdir(exist_ok=True)
    proof();synthetic();yreplay(args.measure)

