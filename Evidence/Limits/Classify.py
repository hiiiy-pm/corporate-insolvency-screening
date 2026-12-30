"""Forward certification. Independent check of priority, raw and envelope pricing.

Run after Selector.py. Only the oracle and ex-post audit read the unknown curve.
Intervals use exact integer arithmetic. Unit cost per point or price, irrespective
of the amount of arithmetic. No backward propagation in any row of this study.
"""
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from random import Random
from Selector import read_csv, save

base = Path(__file__).resolve().parent
out = base/'classify'
policies = ('priority','raw','hull')


def envelope(u):
    """Strict vertices and rounded hull ordinates, with collinear ties removed."""
    v = []
    for i,z in enumerate(u):
        while len(v)>1:
            a,b = v[-2],v[-1]
            if (u[a]-u[b])*(i-b) > (u[b]-z)*(b-a):
                break
            v.pop()
        v.append(i)
    w = []
    for a,b in zip(v,v[1:]):
        step,length = u[a]-u[b],b-a
        w.extend(u[a]-step*k//length for k in range(length))
    return v,tuple(w+[u[-1]])


def geometry(u):
    """Exact I_i for rounded hull heights and J_i for missing run starts.

    The linear minimand attains its minimum on a hull vertex. All finite
    endpoints have denominator at most n-1. Floor(n^2 * t) preserves their
    strict order and their equality. Prices themselves use the original pairs.
    """
    n = len(u)
    scale = n*n
    v,w = envelope(u)
    intervals = [None]*n
    replies = [None]*n
    for a,i,b in zip(v,v[1:],v[2:]):
        replies[i] = ((u[i]-u[b])*scale//(b-i),(u[a]-u[i])*scale//(i-a))
    # A nonvertex cannot be selected under the smallest-index tie rule.
    for i in range(1,n-1):
        z = w[i]-1
        x,d = 0,1
        r,h = u[0]-z,i
        for j in v:
            if j<i:
                if (u[j]-z)*h < r*(i-j):
                    r,h = u[j]-z,i-j
            elif j>i and (z-u[j])*d > x*(j-i):
                x,d = z-u[j],j-i
        intervals[i] = (x*scale//d,r*scale//h,x,d,r,h)
    return w,intervals,replies


def optimum(y,u,l):
    w,cells,replies = geometry(y)
    need = set()
    empty,set_start = set(),set()
    pack = []
    for i in range(1,len(y)-1):
        proof = l[i]<y[i]
        start = u[i]>y[i] and y[i-1]>y[i]
        if not (proof or start):
            continue
        if proof and y[i]>w[i]:
            empty.add(i)
        if start:
            set_start.add(i)
        cell = replies[i] if start else (None if i in empty else cells[i])
        if cell is None:
            need.add(i)
        else:
            a,b = cell[:2]
            pack.append((b,a))
    k = len(need)
    end = 0
    for b,a in sorted(pack):
        if a>=end:
            k += 1
            end = b
    return k,(w,cells,need,empty,set_start)


def oracle(y):
    vertices,_ = envelope(y)
    def reply(i,s,t):
        if t==0:
            return i,y[i]
        j = min(vertices,key=lambda k:y[k]*t+k*s)
        return j,y[j]
    return reply


def policy(u,l,reply,which,lookup):
    """Policy uses bounds only. t=0 denotes a point, else price s/t."""
    log = []
    l = list(l)
    n = len(u)
    scale = n*n
    first = 1
    while True:
        while first<n and l[first]==u[first]:
            first += 1
        if first==n:
            return log,tuple(l)
        assert l[first]<u[first] and first<n-1
        # Cheap sufficient test for an empty I_first(U) via one chord.
        i = first
        z = u[i]-1
        if (u[i-1]-z)*(n-1-i) <= z-u[-1]:
            point = True
        else:
            w,cells,_ = lookup(u)
            point = w[first]<u[first]
        if point:
            s,t=0,0
        elif which=='priority':
            valid = [j for j in range(first,n-1) if l[j]<u[j]==w[j]]
            i = min(valid,key=lambda j:cells[j][1])
            _,b,_,_,r,h = cells[i]
            a = max((cells[j] for j in valid if cells[j][0]<b),key=lambda c:c[0])
            x,d = a[2:4]
            s,t = x*h+r*d,2*d*h
        else:
            best = -1
            for j in range(first,n-1):
                if l[j]<w[j] and (which=='hull' or u[j]==w[j]) and cells[j][0]>best:
                    best = cells[j][0]
                    i = j
            x,d = cells[i][2:4]
            s,t = x*scale+d,d*scale
        j,yj = reply(i,s,t)
        if point:
            kind='point'
            l[j]=yj
        else:
            p = yj*t+s*j
            if p==u[j]*t+s*j:
                kind='match'
            else:
                # A returned list previously missing at j can also tie P_U
                # at a breakpoint. Raw/hull prices avoid every breakpoint.
                kind='drop' if which!='priority' or p<min(v*t+s*k for k,v in enumerate(u)) else 'match'
            for k in range(n):
                a = yj-s*(k-j)//t
                if l[k]<a:
                    l[k]=a
        delta = u[j]-yj
        if delta:
            hi = list(u)
            k = j
            while k<n and hi[k]>yj:
                hi[k]=yj
                k += 1
            u = tuple(hi)
        log.append((kind,i,j,delta))
        assert len(log)<=n


def audit(log,y,offline,detail):
    """Check disjointness, point charges and the sharper excess bound pathwise."""
    w,cells,forced,empty,starts = detail
    rounded = w==y
    other = set()
    matches = []
    discarded = []
    kept = []
    for k,(kind,i,j,delta) in enumerate(log):
        if kind!='match':
            assert j not in other and j in (starts if delta else empty)
            if kind=='drop':
                assert delta>0
            if kind=='point' and delta<=1:
                assert j in forced
            other.add(j)
        else:
            assert i not in starts and i not in empty and y[i]==w[i]
            matches.append((k,i))
    for m,(k,i) in enumerate(matches):
        a,b = cells[i][:2]
        if any(max(a,cells[j][0])<min(b,cells[j][1]) for _,j in matches[m+1:]):
            label,g,_,delta = log[k+1]
            assert label=='point' and (not rounded or delta==1)
            discarded.append(delta)
        else:
            kept.append(i)
    # Needed proofs at retained positions are disjoint from one another.
    assert all(i not in forced for i in kept)
    assert len(kept)+len(forced)<=offline
    assert len(other)<=len(empty|starts)<=offline
    big=sum(d>=2 for d in discarded)
    assert len(discarded)<=len(other)
    assert len(log)<=len(other)+offline+big
    assert len(log)<=3*offline and (not rounded or len(log)<=2*offline)
    return dict(rounded=int(rounded),mandatory=len(empty|starts),forced=len(forced),
                other=len(other),kept=len(kept),discarded=len(discarded),
                disc_zero=discarded.count(0),disc_one=discarded.count(1),disc_large=big)


def solve(y,u,l):
    assert y[0]==l[0]==u[0] and y[-1]==l[-1]==u[-1]
    assert all(a<=b<=c for a,b,c in zip(l,y,u))
    assert all(a>=b for f in (u,y) for a,b in zip(f,f[1:]))
    minimum,detail = optimum(y,u,l)
    results = dict(minimum=minimum)
    lookup = lru_cache(maxsize=512)(geometry)
    reply = oracle(y)
    for name in policies:
        log,answer = policy(u,l,reply,name,lookup)
        assert answer==y and len(log)>=minimum
        points = sum(k=='point' for k,_,_,_ in log)
        results.update({name:len(log),name+'_points':points,name+'_prices':len(log)-points})
        if name=='raw':
            results.update(audit(log,y,minimum,detail))
    lookup.cache_clear()
    assert results['hull']<=2*minimum
    return results


def summary(rows):
    active = [z for z in rows if z['minimum']]
    results = dict(starts=len(rows),active=len(active),minimum=sum(z['minimum'] for z in rows))
    for p in policies:
        for item in (p,p+'_prices',p+'_points'):
            results[item] = sum(z[item] for z in active)
        rates = [Fraction(z[p],z['minimum']) for z in active]
        results[p+'_exact'] = rates.count(1)
        results[p+'_over_two'] = sum(v>2 for v in rates)
        results[p+'_worst'] = max(rates,default='')
    for p in ('raw','priority'):
        results['hull_wins_'+p] = sum(z['hull']<z[p] for z in active)
        results['hull_ties_'+p] = sum(z['hull']==z[p] for z in active)
        results['hull_losses_'+p] = sum(z['hull']>z[p] for z in active)
    for field in ('mandatory','forced','other','kept','discarded','disc_zero','disc_one','disc_large'):
        results[field]=sum(z[field] for z in active)
    return results


def compare(z,prior):
    for p in ('minimum',*policies):
        assert z[p]==int(prior[p]),(z,prior,p)


def audit_families():
    groups = defaultdict(list)
    for z in read_csv(base/'selectors/Short.csv'):
        y,u = [tuple(map(int,z[key].split())) for key in ('r','U')]
        row = solve(y,u,(4,)+(0,)*(len(y)-1))
        compare(row,z)
        groups['short'].append(row)
    arrays = defaultdict(list)
    for z in read_csv(base/'joint/Bounds.csv'):
        group = arrays[z['pop'],z['key'],z['seed']]
        assert int(z['i'])==len(group)
        group.append(tuple(int(z[f]) for f in ('r','U','L')))
    records = []
    for z in read_csv(base/'selectors/Ablation.csv'):
        k = z['pop'],z['key'],z['seed']
        row = solve(*zip(*arrays.pop(k)))
        compare(row,z)
        groups['replay'].append(row)
        records.append(dict(pop=k[0],key=k[1],seed=k[2],**row))
    assert not arrays and len(records)==644 and len(groups['short'])==7666
    save(out/'Replay.csv',records)
    sample = [z for z in read_csv(base/'selectors/Examples.csv') if z['case']=='no_hull']
    y,u,l = zip(*(tuple(int(z[f]) for f in ('r','U','L')) for z in sample))
    row = solve(y,u,l)
    assert len(y)==11 and row['raw']==3 and row['minimum']==1
    groups['eleven'].append(row)
    for instance in ('A','B'):
        sample = [z for z in read_csv(base/'joint/Pair.csv') if z['instance']==instance]
        y,u,l = zip(*(tuple(int(z[f]) for f in ('r','upper','lower')) for z in sample))
        groups['pair'].append(solve(y,u,l))
    rng = Random(614)
    for mode in ('rounded','unrestricted'):
        for k in range(16000):
            n,m = rng.randint(4,25),rng.randint(2,45)
            y = (m,*sorted([rng.randint(0,m) for _ in range(n-2)],reverse=True),0)
            if mode=='rounded':
                y = envelope(y)[1]
            u,l = [m],[m]
            for x in y[1:-1]:
                u.append(rng.choice([x,u[-1],rng.randint(x,u[-1])]))
                l.append(rng.choice([0,x,rng.randint(0,x)]))
            u,l = tuple(u+[0]),tuple(l+[0])
            groups[mode].append(solve(y,u,l))
    totals = []
    for name,rows in groups.items():
        for label,kind in [('all',None),('rounded',1),('other',0)]:
            subset = [z for z in rows if kind is None or z['rounded']==kind]
            if subset:
                result = dict(sample=name,shape=label,**summary(subset))
                print(name,label,*[result[f] for f in ('active','minimum','raw','hull','discarded','disc_large')],flush=True)
                totals.append(result)
    save(out/'Bounds.csv',totals)


def windows():
    data = defaultdict(list)
    for z in read_csv(base.parent/'Release/tables/Curves.csv'):
        group = data[z['key']]
        assert len(group)==int(z['j'])
        group.append(int(z['moves']))
    prior = {(z['key'],z['seed'],z['position']):z for z in read_csv(base/'selectors/Windows.csv')}
    positions = defaultdict(list)
    strata = defaultdict(list)
    rows = []
    for width in (33,65,129,257):
        cache = lru_cache(maxsize=4096)(solve)
        for z in read_csv(base.parent/'Release/tables/Cases.csv'):
            pop,key = z['pop'],z['key']
            curve = data[key]
            end = max(0,len(curve)-width)
            near = max(0,min(end,int(z['amended'])-width//2))
            for position,start in [('centre',end//2),('left',0),('amended',near),('right',end)]:
                y = tuple(curve[start:start+width])
                n = len(y)
                l = (y[0],)+(y[-1],)*(n-1)
                for seed,h in [('full',1),('quarter',4),('ends',n)]:
                    u = tuple(y[i-i%h] for i in range(n-1))+(y[-1],)
                    score = cache(y,u,l)
                    row = dict(width=width,pop=pop,key=key,seed=seed,position=position,
                               start=int(z['D'])+start,caps=n,**score)
                    if width==33:
                        compare(row,prior.pop((key,seed,position)))
                    positions[width,position].append(row)
                    strata[width,position,pop,seed].append(row)
                    rows.append(row)
        print(width,cache.cache_info(),flush=True)
        for (w,p),g in positions.items():
            if w==width:
                report = summary(g)
                print(w,p,*[report[f] for f in ('active','minimum','priority','raw','hull','hull_wins_raw','hull_losses_raw')],flush=True)
        cache.cache_clear()
    assert not prior and len(rows)==9504
    save(out/'Windows.csv',rows)
    save(out/'Widths.csv',[dict(width=w,position=p,**summary(g)) for (w,p),g in positions.items()])
    save(out/'Strata.csv',[dict(width=w,position=p,pop=a,seed=b,**summary(g)) for (w,p,a,b),g in strata.items()])


if __name__=='__main__':
    out.mkdir(exist_ok=True)
    audit_families()
    windows()

