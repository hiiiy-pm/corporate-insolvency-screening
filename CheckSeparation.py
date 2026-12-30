"""Separate checks for S41, using only the Python standard library.
Run with assertions enabled from the supplied package. Nothing is written.
"""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import product, accumulate
from math import ceil, log, log1p
from pathlib import Path
from statistics import median
import csv, json

root = Path(__file__).resolve().parent
L = root / 'Evidence' / 'Limits'

def data(name):
    with (L / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)

def witnesses():
    for tag in ('forward','reverse'):
        profiles = [x for x in data('protected/Profiles') if x['case']==tag]
        def vector(col):
            return [Q(x[col])/10**6 for x in profiles]
        counts = [int(x['count']) for x in profiles]
        n = sum(counts)
        def mass(col):
            return sum(k*z for k,z in zip(counts,vector(col)))
        M = mass('u')
        assert M == mass('s') == mass('v1') == mass('v2')
        for j in ('1','2'):
            inc, out, loss = [], [], 0.
            for g,k,u,v in zip(profiles,counts,vector('u'),vector('v'+j)):
                assert 0 < u < 1 and 0 < v < 1
                assert Q(20,21) <= v*(1-u)/(u*(1-v)) <= Q(21,20)
                (inc if int(g['rank'+j]) else out).extend([v]*k)
                loss += k*max(log(u/v)-.005,log1p(-float(u))-log1p(-float(v)))
            assert len(inc)*10 == n and min(inc)-max(out) >= M/(1000*n)
            assert loss < -1.e-7
    # Optimize gain for each hypothetical move count under each quota.
    for z in data('protected/Separation'):
        d = int(z['d'])
        def gain(n):
            h = min(n,d,41)
            if n > h+12:
                return 1700*h+891*(n-h)
            return 1700*h+900*(n-h)
        assert int(z['r']) == next(n for n in range(49) if gain(n)>=38000)
    rows = list(data('protected/Hidden'))
    assert len(rows) == 668
    for z in rows:
        m,k = int(z['m']),int(z['k'])
        H = 4*m+2
        h = H-1-k
        simple = [Q(1,h)]*h + [Q(1,k+1)]*(k+1)
        fixed = [Q(1,h)]*(3*m-1)+[Q(1+(i>k),h) for i in range(m+3,2*m)]
        fixed += [Q(2*m+7-k,6*h)]*6
        for labels in (simple,fixed):
            assert len(labels)==H and max(labels)<Q(1,4)
            assert sum(labels)==2 and sum(labels)+Q(8*m-H,4)==m+Q(3,2)
            pref = [0]+list(accumulate(sorted(labels)))
            for d in range(2*m):
                value = next(j for j in range(H-2,H+1) if pref[j-d]<=j-4*m)
                assert value == H-(d>=k)
                assert d==0 or value*m > H*m-d
        for d in range(k,2*m):
            low = fixed[:3*m-1-2*(d-m-2)] + fixed[3*m-1:3*m-1+d-m-2]
            assert len(low)==H-1-d and sum(low)==1
        q = [int(i) for i in z['cuts'].split()]
        assert k-1 in q and k in q and len(q) <= (m-1).bit_length()
        assert int(z['offline'])==2
    assert len(list(data('protected/Summary')))==31
    print('Two official certificates per profile, both hidden families and all labelled replies passed.')

def left(y, U, low):
    u,l = list(U),list(low)
    logbook = []
    while l!=u:
        opened = [i for i in range(11) if l[i]<u[i]]
        prices = {}
        for i in opened:
            a = max([Q(0)]+[Q(u[i]-1-u[j],j-i) for j in range(i+1,11)])
            b = min(Q(u[j]-u[i]+1,i-j) for j in range(i))
            if a < b:
                prices[i]=a+Q(1,121)
        if opened[0] not in prices:
            i = opened[0]
            l[i] = y[i]
            logbook.append(('point',i))
        else:
            t=max(prices.values())
            cost,i=min((v+j*t,j) for j,v in enumerate(y))
            logbook.append((t,i))
            l=[max(z,ceil(cost-j*t)) for j,z in enumerate(l)]
        u[i]=y[i]
        u=list(accumulate(u,min))
        assert len(logbook)<=6
    assert tuple(l)==tuple(y)
    return logbook

def minimum(y):
    # Need the price that returns cap 4 and proofs at 1 and 5.
    # For each demand intersect all its rational endpoint inequalities.
    # A nonempty group intersection has positive length (right end open).
    intervals=[]
    for i in (1,4,5):
        v=y[i]-(i!=4)
        a=max([Q(0)]+[Q(v-y[j],j-i) for j in range(i+1,11)])
        b=min(Q(y[j]-v,i-j) for j in range(i))
        intervals.append((a,b))
    def meet(z):
        return max(x[0] for x in z) < min(x[1] for x in z)
    if meet(intervals):
        return 1
    if any(meet(intervals[:i]+intervals[i+1:]) for i in range(3)):
        return 2
    return 3

def flag(u,l):
    # Direct existential test without prefix/suffix minima.
    return any(l[d]<u[d] and
               max(l[j]+1,u[-1]+2)<u[j] and
               max(l[p],l[d]+1+d-p,l[j]+1,u[-1]+2)<=u[p]-2
               for p in range(3,len(u)-2) if l[p]+2<=u[p]
               for d in range(1,p-1) if l[d]<u[d] and l[d]+1+d-p<=u[p]-2
               for j in range(p+1,len(u)-1))

def neighbours():
    y,u,l=([int(z[k]) for z in data('protected/Separation') if z['window']=='1'] for k in ('r','U','L'))
    assert minimum(y)==1 and left(y,u,l)==[(Q(856,1089),10),('point',4),(Q(489,605),10)]
    t=Q(611,726)
    price,i=min((v+j*t,j) for j,v in enumerate(y))
    assert i==4 and all(max(ceil(price-t*j),l[j])==v for j,v in enumerate(y))
    c=Counter()
    for a,b,g,h,j,k,m,n in product(*(range(i,i+3) for i in [7,6,6,4,3,2,1,0])):
        y=(9,a,b,g,h,h,j,k,m,n,0)
        if sorted(y,reverse=True)!=list(y) or h+2>g:
            continue
        q=minimum(y)
        for r,s,f in product(range(h+2,g+1),(1,2),(1,2)):
            U=list(y)
            U[4]=U[5]=r
            l=list(y)
            l[1]-=s
            l[4]=l[5]=h-f
            risk=flag(U,l)
            large=len(left(y,U,l))>2*q
            assert not large or (risk and g-h>=2 and a-h<=3)
            c.update(total=1,cleared=int(not risk),excess=int(large))
    assert c==dict(total=5684,cleared=1758,excess=256),c
    print('Eleven-cap trace, protected one-price certificate and abstract neighbours:',dict(c))


def samples():
    curves = defaultdict(list)
    for row in data('../Release/tables/Curves'):
        curves[row['key']].append(int(row['moves']))
    D={x['key']:int(x['D']) for x in data('../Release/tables/Cases')}
    starts=defaultdict(list)
    for row in data('joint/Bounds'):
        starts[row['key'],row['seed']].append((int(row['i']),int(row['U']),int(row['L'])))
    tally=Counter()
    for row in data('screen/Filter'):
        key,seed=row['key'],row['seed']
        if row['group']=='replay':
            _,u,l=zip(*sorted(starts[key,seed]))
        else:
            start,n=int(row['start'])-D[key],int(row['caps'])
            v=curves[key][start:start+n]
            u=list(v)
            for i in range(1,n-1):
                if seed=='ends' or (seed=='quarter' and i%4):
                    u[i]=u[i-1]
            l=[v[0]]+[v[-1]]*(n-1)
        risky=flag(u,l)
        assert risky==(row['choice']=='hull')
        if not risky and row['active']=='1':
            tally[row['group']]+=1
            assert int(row['raw']) <= 2*int(row['minimum'])
    assert tally=={'windows':390,'replay':141}
    designs=list(data('portfolio/Distinct'))
    choose={}
    for seed in ('full','quarter','ends'):
        choose[seed]=min(('priority','raw'),key=lambda method:sum(int(row[method]) for row in designs
              if row['seed']==seed and row['split']=='early'))
    day,screen,pattern=Counter(),Counter(),Counter()
    total=Counter()
    unique={}
    for z in designs:
        method=choose[z['seed']]
        assert z['choice']==method and z['mix']==z[method]
        if z['split']=='early':
            continue
        a,b=int(z[method]),int(z['hull'])
        day[z['date']]+=b-a
        screen[z['key']]+=b-a
        pattern[z['seed']]+=b-a
        total.update(mix=a,hull=b,minimum=int(z['minimum']),active=int(b>0))
        key,seed=z['key'],z['seed']
        start,n=int(z['start'])-D[key],int(z['caps'])
        y=curves[key][start:start+n]
        step={'quarter':4,'full':1,'ends':n}[seed]
        u=tuple(y[i//step*step] for i in range(n-1))+(y[-1],)
        unique.setdefault((key,start,u),(a,b))
    assert pattern=={'full':0,'ends':-2,'quarter':42}
    assert total==dict(mix=24271,hull=24311,minimum=23790,active=832)
    assert (40-max(screen.values()),40-min(screen.values()))==(26,53)
    assert (40-max(day.values()),40-min(day.values()))==(24,50)
    assert len(unique)==1000 and sum(b>0 for a,b in unique.values())==828
    assert sum(b-a for a,b in unique.values())==40
    print('Prior test, time split, screen and date deletions, first design per bound vector passed.')

def edges():
    curves=defaultdict(list)
    support=defaultdict(list)
    for row in data('../Release/tables/Curves'):
        key=row['key']
        curves[key].append(int(row['moves']))
        if int(row['supported']):
            support[key].append(int(row['j']))
    results={(z['key'],z['design'],int(z['p']),int(z['s'])):z for z in data('edgebench/Cases')}
    total=0
    for case in data('../Release/tables/Cases'):
        key=case['key']
        D,H,b=map(int,[case[k] for k in ('D','H','b')])
        y,sup=curves[key],support[key]
        n=len(y)
        vert=[0]+[j for a,j,c in zip(sup,sup[1:],sup[2:])
                  if (y[a]-y[j])*(c-j)!=(y[j]-y[c])*(j-a)]
        if n>1:
            vert.append(n-1)
        need=[i+D-v for i,v in enumerate(y)]
        start=next(i for i,v in enumerate(y) if v<=H)
        x0=bisect_left(need,-b,start)
        all_x=[bisect_left(need,-d,start) for d in range(y[0]-D)]
        for p,s in [(30,19),(130,19),(15,8),(287,156)]:
            val=[(p*j+s*v,j) for j,v in enumerate(y)]
            win=min(val)[1]
            low=list(accumulate(reversed(val),min))[::-1]
            high=list(accumulate(val[x0:],min))
            for mode in ('binding','ceiling'):
                if mode=='binding' and not all_x:
                    continue
                z=results.pop((key,mode,p,s))
                tasks=([(x,n-1,low[x]) for x in all_x] if mode=='binding' else
                       [(x0,q,high[q-x0]) for q in range(x0,n)])
                total+=len(tasks)
                for pts,name in ((sup,'local'),(vert,'vertex_local')):
                    miss=tie=loss=0
                    for x,q,opt in tasks:
                        if win<x:
                            right=min(q,pts[bisect_left(pts,x)])
                            pick=min(val[x],val[min(x+1,q)],val[right])
                        elif win>q:
                            left=max(x,pts[bisect_right(pts,q)-1])
                            pick=min(val[q],val[max(q-1,x)],val[left])
                        else:
                            pick=val[win]
                        miss+=pick[0]>opt[0]
                        loss+=pick[0]-opt[0]
                        tie+=pick[0]==opt[0] and pick!=opt
                    assert (miss,tie)==(int(z[name+'_miss']),int(z[name+'_tie']))
                    if name=='local':
                        assert loss==int(z['local_loss_units'])
    assert not results and total==592224
    print('Separate comparison with full prefix and suffix optima, including earliest ties:',total)

def clocks():
    stats=json.loads((root/'EdgeTimes.txt').read_text())
    for group in stats['empirical']:
        for row in group['times_ms'].values():
            for samples in row.values():
                assert len(samples['raw'])==8 and median(samples['raw'])==samples['median']
    for group in stats['synthetic']:
        for samples in group['times_us'].values():
            assert median(samples['raw'])==samples['median']
    runs=defaultdict(list)
    for line in (root/'RuleTimes.txt').read_text().splitlines():
        x=line.split()
        if line.startswith('round '):
            runs[x[1],x[3]].append(float(x[5]))
        if line.startswith('summary '):
            assert abs(median(runs[x[1],x[2]])-float(x[4]))<.001
    assert len(runs)==5
    print('Archived medians checked against individual runs.')

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    witnesses()
    neighbours()
    samples()
    edges()
    clocks()

