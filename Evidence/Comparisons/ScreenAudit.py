"""Additional score-preserving and price-based comparisons. Reads only the grouped package.
Run after CapacityAudit.py. No realized outcome enters any policy.
"""
from pathlib import Path
import sys,argparse,csv
from bisect import bisect_left
sys.dont_write_bytecode=True
if not __debug__:raise RuntimeError("Run without -O")
root=Path(__file__).resolve().parent
arg=argparse.ArgumentParser()
arg.add_argument('package',nargs='?',type=Path,default=root.parent.parent)
arg.add_argument('--out',type=Path,default=root/'Data')
opt=arg.parse_args();out=opt.out;ev=opt.package.resolve()/'Evidence'
sys.path.insert(0,str(ev/'Decision'))
from Model import Prefix,records,hull,save,read_csv
bases={r['key']:r for r in read_csv(out/'Baseline.csv')}
rows=[]
for key,m,items in records():
    p=Prefix(items); g=p.target()
    D,R,M=p.limits(g);b=int(m['b']);H=int(m['limit'])
    y=p.curve(D,R,M,g);h,_=hull(y)
    x=p.solve(D,H,b,g)
    # Match the score of the best assignment with M changes at cap D.
    gf=p.gain(D,M)
    assert gf>=g
    D1,R1,M1=p.limits(gf)
    assert (D1,M1)==(D,M)
    xp=p.solve(D,H,b,gf)
    mp=p.moves(D+xp,gf)
    u=max(M-D-b,0)
    assert x<=xp<=u and mp<=M
    c=h[bisect_left(h,x)]
    # Favor lower turnover and then the earliest profile in a tie for approvals.
    cost,jmoves,j=min((max(j,y[j]-D-b),y[j],j) for j in h)
    assert (u,x,c,cost)==tuple(int(bases[key][k]) for k in ('keep','exact','price','amended'))
    # A profile identifies a selected assignment. Extra permissions can cover
    # missing revisions but do not change that assignment.
    jc=min(range(x,len(y)),key=lambda i:(300*i+190*y[i],i))
    menu=[('Keep',0,M,u),('Supported',c,y[c],c),('Amended',j,jmoves,cost),
          ('Exact',x,y[x],x),('Matched',xp,mp,xp),('Cost',jc,y[jc],jc)]
    for rule,profile,moves,extra in menu:
        gain=p.gain(D+profile,moves)
        assert gain>=g and 0<=moves-D-extra<=b and moves<=H and profile<=extra
        if rule=='Matched':assert gain>=gf
        rows.append(dict(pop=m['pop'],key=key,rule=rule,D=D,b=b,K=p.K,profile_cap=D+profile,extra=extra,
                      moves=moves,revisions=moves-D-extra,scheduled=p.inc,target_gain=g,
                      gain=gain,keep_gain=gf,gain_vs_keep=gain-gf))
save(out/'Policies.csv',rows)
for pop in ['history','vintage']:
    for label in ['Keep','Supported','Amended','Exact','Matched','Cost']:
        a=[r for r in rows if r['pop']==pop and r['rule']==label]
        print(pop,label,len(a),{k:sum(x[k] for x in a) for k in ('extra','moves','revisions')},'below Keep',sum(x['gain_vs_keep']<0 for x in a))

