"""Read only the grouped replication package. Write diagnostic tables alongside this script.
Use CPython 3.12 with the supplied dependencies, with assertions enabled.
"""
from pathlib import Path
from bisect import bisect_left
from collections import defaultdict
import sys, csv, argparse, statistics
sys.dont_write_bytecode=True
if not __debug__: raise ValueError("Assertions must be enabled")
root=Path(__file__).resolve().parent
arg=argparse.ArgumentParser()
arg.add_argument('package',nargs='?',type=Path,default=root.parent.parent)
arg.add_argument('--out',type=Path,default=root/'Data')
opt=arg.parse_args()
ev=opt.package.resolve()/'Evidence'
sys.path.insert(0,str(ev/'Decision'))
from Model import records,Prefix,hull,from_chord,save
assert Path(sys.modules['Model'].__file__).resolve().parent==ev/'Decision'
out=opt.out; out.mkdir(exist_ok=True,parents=True)
with (ev/'Decision'/'Frontier.csv').open(encoding='utf-8-sig') as f:
    base={r['key']:r for r in csv.DictReader(f)}
def decisions(y,h,D,b,full=False):
    # A release at supported index j can keep that assignment but use extra
    # permissions up to max(j,y[j]-D-b). The first feasible support and the
    # preceding support suffice because y is nonincreasing.
    lo,hi=0,len(y)-1
    while lo<hi:
        mid=(lo+hi)//2
        if y[mid]-D-mid<=b: hi=mid
        else: lo=mid+1
    i=lo; k=bisect_left(h,i); c=h[k]; a=h[max(0,k-1)]
    keep=max(0,y[0]-D-b)
    amend=min(c,max(a,y[a]-D-b))
    assert i==from_chord(y,h,D,b) and i<=amend<=c and amend<=keep
    assert y[i]-D-i<=b and (i==0 or y[i-1]-D-(i-1)>b)
    if i<c: assert a<i and amend-i==min(c-i,y[a]-D-b-i)
    if full:
        assert amend==min(max(j,y[j]-D-b) for j in h)
        assert c==next(j for j in h if y[j]-D-j<=b)
        assert i==next(j for j,v in enumerate(y) if v-D-j<=b)
    return dict(keep=keep,price=c,amended=amend,exact=i,price_gap=c-i,amended_gap=amend-i)
# Additional deterministic datasets for verification, never appended to empirical totals.
theory=[]
for t in range(2,202,2):
    k=t//2; y=[2*t+1-j-j//t for j in range(t+1)]; h,gap=hull(y)
    assert h==[0,t]
    b=t+1; z=decisions(y,h,0,b,True)
    assert z['exact']==k and z['price']==z['amended']==t and z['amended_gap']==k
    assert max(decisions(y,h,0,u)['amended_gap'] for u in range(y[0]))==k
    theory.append(dict(t=t,b=b,vertical_at_optimum='1/2',**z))
save(out/'Examples.csv',theory)
grid=[]; detail=[]; stress=[]; history=[]; each=[]; unit=[]
for key,m,data in records():
    p=Prefix(data); pop=m['pop']; g=p.target(); D,R,M=p.limits(g)
    H=int(m['limit']); assert H>=M
    y=p.curve(D,R,M,g); h,gap=hull(y)
    assert all(a>=c for a,c in zip(y,y[1:]))
    tag=dict(pop=pop,key=key); meta=dict(**tag,K=p.K,D=D,R=R,M=M,H=H)
    for pct in range(101):
        b=pct*(H-D)//100
        z=decisions(y,h,D,b,True)
        assert z['exact']==p.solve(D,H,b,g)
        grid.append(dict(**tag,pct=pct,b=b,**z))
        if pct==90:
            assert b==int(m['b'])
            assert (z['keep'],z['price'],z['exact'])==tuple(int(base[key][c]) for c in ('fixed','priced','direct'))
            history.append(dict(**meta,b=b,**z))
            if key=='2022':
                for j in range(0,17):
                    detail.append(dict(**tag,j=j,d=D+j,moves=y[j],revisions=y[j]-D-j,capacity=b,margin=b-(y[j]-D-j),supported=int(j in h)))
    # Disjoint integer budgets at which the initial solution cannot be released.
    # Use exact integer arithmetic. All supported ties count, including collinear ones.
    rows=[decisions(y,h,D,b,full=(b in (0,M-D-1,(M-D)//2))) for b in range(M-D)]
    def summary(col):
        v=[r[col] for r in rows]
        return [sum(x>0 for x in v),sum(v),max(v,default=0)]
    n,s,u=summary('price_gap'); l,v,w=summary('amended_gap')
    # Approval-gap formula. Count all binding integer capacities, independently of the scan.
    blocks=[(a,c,i) for a,c in zip(h,h[1:]) for i in range(a+1,c)]
    assert l==sum(min(1+y[i-1]-y[i],y[a]-y[i]) for a,c,i in blocks)
    assert n==sum(1+y[i-1]-y[i] for a,c,i in blocks)
    assert u==max((c-i for a,c,i in blocks),default=0)
    # The peak in each interval is attained at b=y[i]-D-i.
    assert w==max((min(c-i,y[a]-y[i]) for a,c in zip(h,h[1:]) for i in range(a+1,c)),default=0)
    worst_b=next((b for b,r in enumerate(rows) if w>0 and r['amended_gap']==w),'')
    each.append(dict(**meta,all_points=len(y),unsupported=len(y)-len(h),binding_budgets=M-D,
        price_hits=n,price_sum=s,price_max=u,amended_hits=l,amended_sum=v,amended_max=w,example_b=worst_b))
    # Equal staff time: an extra permission frees no net capacity on a fixed assignment.
    # Compare among screens where release is feasible with reselection.
    for pct in [50,70,80,90,95,100]:
        b=pct*(H-D)//100
        j=next((j for j,v in enumerate(y) if v-D<=b),None)
        c=next((j for j in h if y[j]-D<=b),None)
        assert (j is None)==(c is None)==(R-D>b)
        unit.append(dict(**tag,pct=pct,b=b,keep_possible=int(M-D<=b),possible=int(j is not None),
                   exact=j,price=c,price_gap=c-j if j is not None else None))
    for pct in [25,50,75,100]:
        target=p.target(pct);d,r,mm=p.limits(target);zz=p.curve(d,r,mm,target);hh,_=hull(zz)
        b=p.K//5; z=decisions(zz,hh,d,b,True)
        assert z['exact']==p.solve(d,p.K,b,target)
        stress.append(dict(**tag,target=pct,K=p.K,D=d,R=r,M=mm,b=b,**z))
def aggregate(rows,group):
    groups=defaultdict(list)
    for row in rows:groups[(row['pop'],row[group])].append(row)
    for (pop,value),xx in sorted(groups.items()):
        sums={s:sum(r[s] for r in xx) for s in ('keep','price','amended','exact','price_gap','amended_gap')}
        yield dict(pop=pop,**{group:value},n=len(xx),binding=sum(r['keep']>0 for r in xx),**sums,
                   price_affected=sum(r['price_gap']>0 for r in xx),amended_affected=sum(r['amended_gap']>0 for r in xx),
                   max_gap=max(r['amended_gap'] for r in xx))
A=list(aggregate(grid,'pct')); B=list(aggregate(stress,'target'))
for name,rows in [('Baseline',history),('April',detail),('Grid',grid),('Capacity',A),('FixedCapacity',stress),('Target',B),('Binding',each),('Shared',unit)]:
    save(out/(name+'.csv'),rows)
for pop in ['history','vintage']:
    xx=[r for r in each if r['pop']==pop]
    print(pop,'n',len(xx),'positive budget ranges',sum(x['binding_budgets']>0 for x in xx))
    print({k:sum(r[k] for r in xx) for k in ('all_points','unsupported','binding_budgets','price_hits','price_sum','amended_hits','amended_sum')})
    for z in ('price','amended'):
        rates=[r[z+'_hits']/r['binding_budgets'] for r in xx if r['binding_budgets']]
        print(z,'any/max/mean rate/median rate',sum(q>0 for q in rates),max(x[z+'_max'] for x in xx),statistics.mean(rates),statistics.median(rates))
    print('largest amended gap',max(xx,key=lambda x:x['amended_max']))
    sub=[r for r in unit if r['pop']==pop and r['pct']==90 and r['possible']]
    print('equal staff time',len(sub),sum(x['keep_possible'] for x in sub),sum(x['exact'] for x in sub),sum(x['price'] for x in sub),sum(x['price_gap']>0 for x in sub))
print('All cross-checks passed.')

