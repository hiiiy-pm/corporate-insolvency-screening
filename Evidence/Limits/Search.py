"""Witness generation, probe depth and reusable information in graded screening.

python -B Limits/Search.py                  # recheck and summarize frozen clocks
python -B Limits/Search.py --measure path   # new observations in a new directory
All inputs are local grouped grades.
"""
from pathlib import Path
from bisect import bisect_left
from collections import Counter
import argparse, csv, json, math, os, platform, random, statistics, sys, time

here = Path(__file__).resolve().parent
release = here.parent / 'Release'
sys.path.insert(0, str(release))
from Construct import Prefix, build, records
from Model import save, read_csv
import numpy as np
from ortools import __version__ as ortools_version

SEED = 6729
REPS = 9
MENU = ('Amended','Probe1','Probe2','Until','Guided','Round')
METHODS = MENU + ('Direct','Array')
clock = time.perf_counter_ns

def profile(p,D,g):
    M,R = p.moves(D,g),p.moves(p.K,g)
    return tuple(p.curve(D,R,M,g))

def supported(y):
    # All collinear ties survive. A plateau can be settled by a second bisection.
    h = []
    for j,z in enumerate(y):
        while len(h)>1:
            a,c = h[-2:]
            if (y[c]-y[a])*(j-c) <= (z-y[c])*(c-a):
                break
            h.pop()
        h.append(j)
    return tuple(h),tuple(y[j] for j in h)

def intersect(menu,D,b):
    h,t = menu
    pos = bisect_left(range(len(h)),0,key=lambda i:D+h[i]+b-t[i])
    c = h[pos]
    if pos==0:
        return (0,t[0],0),0
    a,v = h[pos-1],t[pos-1]
    den = c-a+v-t[pos]
    lower = a+((v-D-b-a)*(c-a)+den-1)//den
    first = bisect_left(range(pos),-v,key=lambda i:-t[i])
    amend = min((c,t[pos],c),(v-D-b,v,h[first]))
    return amend,lower

def query(method,p,g,D,H,b,cache):
    # The prefix test solves for all members at the proposed exception budget.
    probes = 0
    if method=='Array':
        y = cache
        x = bisect_left(range(len(y)),0,key=lambda j:D+j+b-y[j])
        v,u,cert = y[x],x,True
    elif method=='Direct':
        # Binary search on the affordable range. A move ceiling H is supplied.
        lo,hi = 0,max(H-D-b,0)
        while lo<hi:
            mid = (lo+hi)//2
            cap = D+mid
            if p.crosses(cap,min(H,cap+b),g):
                hi = mid
            else:
                lo = mid+1
        x = u = lo
        v,cert = p.moves(D+x,g),True
    else:
        (x,v,u),lower = intersect(cache,D,b)
        if method=='Round':
            x = lower
        elif method!='Amended':
            limit = {'Probe1':1,'Probe2':2}.get(method,x)
            stop = lower if method=='Guided' else 0
            while x>stop and probes<limit:
                cap = D+x-1
                probes += 1
                if not p.crosses(cap,min(H,cap+b),g):
                    break
                x -= 1
        if method!='Amended':
            u,v = x,p.moves(D+x,g)
        cert = (x==lower)
    gain = build(p,D+u,D+x,v,g,H,b)
    return x,v,u,int(gain),probes,int(cert)

def stored(obj):
    # Logical i64 payload is portable. Count each field even if interned.
    if isinstance(obj,(tuple,list)):
        return sum(map(stored,obj))
    if isinstance(obj,np.ndarray):
        assert obj.dtype.itemsize==8
        return obj.size
    assert -(2**63)<=int(obj)<2**63
    return 1

def one(k,row,data,curves,bench):
    D,H,b,X,A,K = (int(row[n]) for n in ['D','H','b','exact','amended','K'])
    p = Prefix(data)
    g = p.target()
    y = profile(p,D,g)
    h,t = menu = supported(y)
    J = len(y)-1
    assert y[-1]==J+D and y[0]<=H and K==p.K
    assert tuple(curves[0])==y and tuple(curves[1])==h
    assert p.limits(g)==(D,J+D,y[0])
    vals = {m:query(m,p,g,D,H,b,menu if m in MENU else y if m=='Array' else None) for m in METHODS}
    assert A==vals['Amended'][0] and X==vals['Direct'][0]
    for m in METHODS:
        x,v,u,gain,tests,proved = vals[m]
        assert (x==X)==bool(proved)
        assert y[u]==v and x>=X
        if m in ('Amended','Probe1','Probe2','Direct','Round'):
            old = bench[k,('Recover' if m=='Round' else m)]
            assert (x,v,u+D,gain,tests)==tuple(int(old[f]) for f in ['extra','moves','profile_cap','gain','probes'])
        if m not in ('Amended','Probe1'):
            assert vals['Direct'][:4]==vals[m][:4]
    assert vals['Until'][4]==A-X+int(X>0)
    assert vals['Guided'][4]==A-X

    # The largest joint loss over an edge is attained at b*=y[a]-D-c.
    edges = []
    for i,(a,c) in enumerate(zip(h,h[1:])):
        w,m = c-a,y[a]-y[c]
        assert all(y[j]==y[a]-m*(j-a)//w for j in range(a,c))
        assert math.gcd(m,w)==1
        depth = m*w//(m+w)
        B = y[a]-D-c
        assert B>=0
        (x,_,_),opt = intersect(menu,D,B)
        assert x==c and c-opt==depth and opt==p.solve(D,H,B,g)
        # Threshold k=2: depth>2 iff an unrestricted T at j=c-3 can
        # use at most y[a]-3 moves. No smaller budget search is required.
        violates = w>2 and p.crosses(D+c-3,y[a]-3,g)
        assert violates==(depth>2)
        assert depth==max(min(c-j,y[a]-y[j]) for j in range(a,c))
        edges.append(dict(key=k,a=a,c=c,width=w,drop=m,critical_b=B,min_extra=opt,depth=depth,
                          two_fail=int(violates),area=sum(y[a]-y[j] for j in range(a,c))))

    # All integer capacities on the binding range, with actual oracle calls.
    counts = Counter()
    misses = residual = attempts = 0
    for B in range(y[0]-D):
        (x,_,_),opt = intersect(menu,D,B)
        assert y[opt]<=D+opt+B and opt>0 and y[opt-1]>D+opt-1+B
        assert x==min(max(j,v-D-B) for j,v in zip(h,t))
        counts[x-opt] += 1
        for _ in range(2):
            if not x:break
            cap = D+x-1
            attempts += 1
            if not p.crosses(cap,min(H,cap+B),g):break
            x -= 1
        misses += x!=opt
        residual += x-opt
    area = sum(z['area'] for z in edges)
    depth = max((z['depth'] for z in edges),default=0)
    assert depth==max(counts,default=0)
    assert area==sum(i*n for i,n in counts.items())
    assert residual==sum(max(0,i-2)*n for i,n in counts.items())
    assert misses==sum(n for i,n in counts.items() if i>2)
    assert sum(counts.values())==y[0]-D
    record = dict(key=k,main_X=X,main_A=A,depth=depth,area=area,grid=y[0]-D,
                  violations=misses,steps=attempts,residual=residual,
                  max_shortfall=max(0,depth-2),prefix_bytes=8*stored((p.c,p.pools)),
                  array_bytes=8*stored(y),menu_bytes=8*stored(menu),
                  one=counts[1],two=counts[2],zero=counts[0])
    for B in range(85,96):
        (x,_,_),opt = intersect(menu,D,(H-D)*B//100)
        record['excess'+str(B)] = max(x-opt-2,0)

    qs = []
    for q in range(A+1):
        cap = D+min(q,J)
        ok = p.crosses(cap,min(H,cap+b),g)
        assert ok==(q>=X)
        qs.append(dict(key=k,q=q,release=int(ok)))
    return record,edges,vals,qs

def measure(out,jobs):
    out.mkdir(parents=True,exist_ok=False)
    rng = random.Random(SEED)
    log = []
    for rep in range(REPS+1):
        keys = list(jobs)
        rng.shuffle(keys)
        for k in keys:
            data,D,H,b,K = jobs[k]
            t0 = clock()
            p = Prefix(data)
            g = p.target()
            t1 = clock()
            y = profile(p,D,g)
            t2 = clock()
            menu = supported(y)
            t3 = clock()
            methods = list(METHODS)+['Ceiling']
            rng.shuffle(methods)
            q = 2*K//1000
            for m in methods:
                cache = menu if m in MENU else y if m=='Array' else None
                if m=='Ceiling':
                    start = clock()
                    ok = p.crosses(D+q,min(H,D+q+b),g)
                    ns = clock()-start
                    result = (int(ok),0,0,0,0,0)
                else:
                    start = clock()
                    result = query(m,p,g,D,H,b,cache)
                    ns = clock()-start
                if rep:
                    log.append(dict(key=k,rep=rep,method=m,prefix=t1-t0,frontier=t2-t1,
                                    hull=t3-t2,ns=ns,**dict(zip(
                                        ('x','moves','index','gain','probes','proved'),result))))
    save(out/'Observed.csv',log)
    (out/'Host.json').write_text(json.dumps(dict(seed=SEED,repeats=REPS,
       cpu=platform.processor(),system=platform.platform(),python=platform.python_version(),
       numpy=np.__version__,ortools=ortools_version,threads=1,
       unit='ns',clock=time.get_clock_info('perf_counter').implementation),indent=2)+'\n')

def statistics_table(out,jobs,values):
    obs = read_csv(out/'Observed.csv')
    meta = json.loads((out/'Host.json').read_text())
    assert meta['repeats']==REPS and meta['seed']==SEED
    times = {}
    for z in obs:
        k,i,m = z['key'],int(z['rep']),z['method']
        actual = tuple(int(z[f]) for f in ('x','moves','index','gain','probes','proved'))
        if m=='Ceiling':
            expected = (int(2*jobs[k][4]//1000>=values[k]['Direct'][0]),0,0,0,0,0)
        else:
            expected = values[k][m]
        assert expected==actual
        assert (k,i,m) not in times
        times[k,i,m] = tuple(int(z[f]) for f in ('prefix','frontier','hull','ns'))
    assert len(times)==len(jobs)*REPS*(len(METHODS)+1)
    def stats(seq):
        return tuple(round(x/1e6,6) for x in
          (statistics.median(seq),statistics.quantiles(seq,n=10,method='inclusive')[8]))
    rows = []
    for m in METHODS+('Ceiling',):
        prep,querytime,total = [],[],[]
        for k in jobs:
            tasks = [times[k,i,m] for i in range(1,REPS+1)]
            prep_n = 3 if m in MENU else 2 if m=='Array' else 1
            for i,v in enumerate(tasks,1):
                assert times[k,i,'Direct'][:3]==v[:3] and min(v)>0
            prep.append(statistics.median(sum(v[:prep_n]) for v in tasks))
            querytime.append(statistics.median(v[3] for v in tasks))
            total.append(statistics.median(sum(v[:prep_n])+v[3] for v in tasks))
        P,Q,T = map(stats,(prep,querytime,total))
        cols = [sum(values[k][m][i] for k in jobs) if m!='Ceiling' else None for i in (0,4,5)]
        rows.append(dict(method=m,extra=cols[0],probes=cols[1],certified=cols[2],
                         prep=P[0],prep90=P[1],query=Q[0],query90=Q[1],total=T[0],total90=T[1]))
    save(out/'SearchTimes.csv',rows)
    print(*rows,sep='\n')

def extensions(out,curves,history,recs):
    from itertools import product, accumulate
    # Exhaustive finite check of critical capacity with and without rounding.
    # Horizons and step sizes match the earlier price-restriction test.
    synthetic = []
    for J in range(7):
        D = 3
        n = edges = nonround = loose = tied = 0
        for deltas in product(range(5),repeat=J):
            y = [D+J+sum(deltas[i:]) for i in range(J+1)]
            n += 1
            h = supported(y)[0]
            tests = []
            for b in range(y[0]-D+1):
                x = next(j for j,v in enumerate(y) if v-D-j<=b)
                A = min(max(j,y[j]-D-b) for j in h)
                tests.append((x,A))
            for a,c in zip(h,h[1:]):
                w,m = c-a,y[a]-y[c]
                B = y[a]-D-c
                edges += 1
                rounded = all(y[j]==y[a]-(j-a)*m//w for j in range(a,c))
                x,A = tests[B]
                assert a<x<=c and A==c
                K = max(v-u for u,v in tests if a<u<=c)
                upper = m*w//(m+w)
                assert K==A-x and K<=upper and (not rounded or K==upper)
                for k in range(w):
                    assert (K<=k)==(y[c-k-1]>=y[a]-k)
                nonround += not rounded
                loose += K<upper
            tied += any((y[a]-y[c])*(e-c)==(y[c]-y[e])*(c-a)
                        for a,c,e in zip(h,h[1:],h[2:]))
        synthetic.append(dict(horizon=J,profiles=n,edges=edges,failed_rounding_edges=nonround,
                              strict_bound_edges=loose,profiles_with_collinear_ties=tied))
    save(out/'Abstract.csv',synthetic)
    # Five time ratios. Use integer arithmetic in quarters of a revision.
    bykey = {r['key']:r for r in recs}
    staff = []
    for k,(y,h) in curves.items():
        D = int(history[k]['D'])
        J = len(y)-1
        elig = set(h)
        last = list(accumulate((j if j in elig else 0 for j in range(J+1)),max))
        for t in range(5):
            W = [4*(v-D)-(4-t)*j for j,v in enumerate(y)]
            A = [4*(y[last[j]]-D)-(4-t)*j for j in range(J+1)]
            assert W[J]==A[J]==t*J
            gaps = []
            i=a=0
            for b in range(y[0]-D-1,(t*J+3)//4-1,-1):
                while W[i]>4*b:i+=1
                while A[a]>4*b:a+=1
                assert 0<i<=a<=J
                gaps.append(a-i)
            area = []
            for r in range(4):
                v = sum(max(0,y[last[j+r]]-y[j]+(4-t)*j//4-(4-t)*(j+r)//4)
                        for j in range(J-r+1))
                assert v==sum(max(0,x-r) for x in gaps)
                area.append(v)
            wrong = sum(x>2 for x in gaps)
            assert area[0]==bykey[k]['area'] and area[2]-area[3]==wrong
            if t==0:
                assert max(gaps,default=0)==bykey[k]['depth'] and wrong==bykey[k]['violations']
            staff.append(dict(key=k,gamma=t/4,binding=len(gaps),H0=area[0],H1=area[1],
                              H2=area[2],H3=area[3],miss2=wrong,worst=max(gaps,default=0)))
    save(out/'StaffDepth.csv',staff)
    print('Abstract',{f:sum(z[f] for z in synthetic) for f in list(synthetic[0])[1:]})
    for t in range(5):
        subset = [r for r in staff if r['gamma']==t/4]
        print('gamma',t/4,{f:sum(r[f] for r in subset) for f in list(staff[0])[2:-1]},
              'worst',max(r['worst'] for r in subset))

def main():
    par = argparse.ArgumentParser()
    par.add_argument('--measure',type=Path,metavar='NEW_DIRECTORY')
    arg = par.parse_args()
    out = arg.measure or here/'search'
    t = release/'tables'
    history = {r['key']:r for r in read_csv(t/'Cases.csv') if r['pop']=='history'}
    jobs = {}
    for k,r,data in records():
        if k in history:
            row = history[k]
            jobs[k] = (data,*(int(row[n]) for n in ('D','H','b','K')))
    assert len(jobs)==184
    if arg.measure:
        measure(out,jobs)
    curves = {k:([],[]) for k in jobs}
    for row in read_csv(t/'Curves.csv'):
        if row['pop']!='history':continue
        y,h = curves[row['key']]
        assert len(y)==int(row['j'])
        if int(row['supported']):h.append(len(y))
        y.append(int(row['moves']))
    bench = {(z['key'],z['method']):z for z in read_csv(t/'Construction.csv') if z['pop']=='history'}
    values = {}
    recs,edges,qs = [],[],[]
    for k,(data,*_) in jobs.items():
        r,e,vals,q = one(k,history[k],data,curves[k],bench)
        edges.extend(e)
        qs.extend(q)
        recs.append(r)
        values[k] = vals
    save(out/'ByScreen.csv',recs)
    save(out/'ByEdge.csv',edges)
    save(out/'GivenCap.csv',qs)
    def sums(*names):
        return {n:sum(r[n] for r in recs) for n in names}
    print(sums('grid','violations','steps','residual','area','prefix_bytes','array_bytes','menu_bytes'))
    print('Depth',Counter(r['depth'] for r in recs))
    print('Known ceilings',len(qs),'release at 2 per 1000',
          sum(2*jobs[k][4]//1000>=values[k]['Direct'][0] for k in jobs))
    assert sum(z['violations'] for z in recs)==4153 and sum(z['grid'] for z in recs)==85755
    assert sum(z['depth']<=2 for z in recs)==119 and max(z['depth'] for z in recs)==15
    assert sum(r['excess'+str(B)]>0 for r in recs for B in range(85,96))==4
    assert len(qs)==653
    extensions(out,curves,history,recs)
    statistics_table(out,jobs,values)

if __name__=='__main__':
    main()

