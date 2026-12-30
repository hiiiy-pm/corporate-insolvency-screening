"""Online Appendix S37. Joint verification with one returned list per request.

Only the offline comparison and the reply generator see the true frontier.
The adaptive controller in Proof.run receives initial bounds and replies.
Run after Proof.py. All query arithmetic uses integers and rational numbers.
"""
from collections import defaultdict
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations_with_replacement
from math import ceil
from pathlib import Path
import Proof
from Model import records, Prefix, read_csv, save

base = Path(__file__).resolve().parent
out = base/'joint'


def price_reply(y,t):
    """Smallest cap among tied minimizers. Use local indices for the intercept."""
    a,j = min((t.denominator*v+t.numerator*i,i) for i,v in enumerate(y))
    return Q(a,t.denominator),j


def cover(y,u,l):
    """Offline optimum by interval packing and a matching set of requests."""
    price_sets = {}
    calls = []
    for i,v in enumerate(y):
        assert l[i] <= v <= u[i]
        if l[i] == u[i]:
            continue
        assert 0 < i < len(y)-1
        # A returned witness is mandatory exactly when u[i]>v. Its price
        # interval is contained in the price interval for the lower proof.
        margin = int(u[i]==v)
        a = max(Q(0),max(Q(v-y[j]-margin,j-i) for j in range(i+1,len(y))))
        b = min(Q(y[j]-v+margin,i-j) for j in range(i))
        if a>=b:
            calls.append((i,None))
        else:
            price_sets[i] = a,b
    # Every right endpoint is excluded. A price just below the smallest
    # right endpoint works whether a smaller left endpoint is open or closed.
    last = Q(0)
    while price_sets:
        d = min(price_sets,key=lambda i:(price_sets[i][1],i))
        a,b = price_sets[d]
        assert a>=last
        t = (b+max(z for z,_ in price_sets.values() if z<b))/2
        calls.append((d,t))
        last = b
        price_sets = {i:(x,y1) for i,(x,y1) in price_sets.items() if x>=b}
    return calls


def verify(y,u,l,calls,meta=None):
    """Replay the selected point and price responses directly against the target."""
    hi,lo = list(u),list(l)
    log = []
    for d,t in calls:
        if t is None:
            j,a = d,None
            lo[d] = y[d]
        else:
            a,j = price_reply(y,t)
            lo = [max(old,ceil(a-i*t)) for i,old in enumerate(lo)]
        hi[j] = y[j]
        assert hi[d]==lo[d]==y[d]
        if meta is not None:
            start = meta['start']
            log.append(dict(**meta,step=len(log)+1,anchor=d+start,
                            kind='point' if t is None else 'price',price=t,
                            intercept=None if t is None else a+t*start,
                            returned=j+start,value=y[j],
                            remaining=sum(v<w for v,w in zip(lo,hi))))
    assert hi==lo==list(y)
    return log


def representatives(y):
    """Prices at and between all contact and rounding transitions."""
    cuts = {Q(0)}
    for j in range(len(y)):
        for i in range(j):
            cuts.update(Q(y[i]-y[j]+k,j-i) for k in (-1,0,1) if y[i]-y[j]+k>0)
    seq = sorted(cuts)
    return seq[1:]+[(a+b)/2 for a,b in zip(seq,seq[1:]+[seq[-1]+1])]


def direct(y):
    """An independent finite set-cover oracle with separate lower and upper bits."""
    n = len(y)
    masks = {(1<<i)|(1<<(n+i)) for i in range(1,n-1)}
    for t in representatives(y):
        a,j = price_reply(y,t)
        m = sum(1<<i for i in range(1,n-1) if ceil(a-i*t)==y[i])
        masks.add(m | (1<<(n+j)))

    @lru_cache(maxsize=None)
    def minimum(target):
        if not target:
            return 0
        first = target & -target
        return 1+min(minimum(target & ~m) for m in masks if m & first)

    def solve(u,l):
        low = sum(1<<i for i in range(1,n-1) if y[i]>l[i])
        high = sum(1<<(n+i) for i in range(1,n-1) if y[i]<u[i])
        return minimum(low|high)
    return solve


def enumeration():
    rows = []
    for n in range(3,8):
        k = starts = opt = requested = matched = twice = same = 0
        inner = [list(reversed(v)) for v in combinations_with_replacement(range(5),n-2)]
        l = [4]+[0]*(n-1)
        for values in inner:
            y = [4]+values+[0]
            k += 1
            exact = direct(y)
            for w in inner:
                u = [4]+w+[0]
                if any(a<b for a,b in zip(u,y)):
                    continue
                calls = cover(y,u,l)
                verify(y,u,l,calls)
                optimum = exact(u,l)
                assert optimum==len(calls)
                obs,_ = Proof.check(y,u,l)
                actual = obs['requests']
                assert optimum<=actual<=2*optimum
                starts += 1
                opt += optimum
                requested += actual
                same += optimum==0
                matched += actual==optimum
                twice += actual==2*optimum and optimum>0
        rows.append(dict(length=n,frontiers=k,starts=starts,zero=same,optimal=matched,
                         double=twice,optimum=opt,requests=requested))
    totals = {p:sum(z[p] for z in rows) for p in ('frontiers','starts','zero','optimal','double')}
    assert list(totals.values())==[251,7666,5,6256,68]
    print('Complete small search',totals)
    save(out/'Enumeration.csv',rows)


def protected_pair():
    """Two 80-firm problems sharing published bounds, initial lists and scores."""
    scale = 10**6
    # In millionths. Any selected eight of the fourteen high firms can be
    # assigned the corrected probabilities listed here by permutation.
    groups = [(8,20000,20006),(6,20000,19981),(66,10000,10001)]
    total = sum(n*x for n,x,_ in groups)
    assert total==sum(n*y for n,_,y in groups)==940000
    assert 20006-19981>=Q(total,80000)
    upper = 0
    for n,x,y in groups:
        odds_ratio = Q(y*(scale-x),x*(scale-y))
        assert Q(20,21)<=odds_ratio<=Q(21,20)
        # log(1/odds_ratio)<=1/odds_ratio-1<=rho, so non-events bind.
        assert 1/odds_ratio-1<=Q(1,200)
        upper += n*Q(y-x,scale-y)
    assert upper<0
    assert Q(20000,980000)/Q(10000,990000)>Q(21,20)**2
    inputs,rows = [],[]
    l,u = [6,4,4,4,4],[6,6,5,5,4]
    common = [(6,0),(6,0),(3,2),(3,2),(0,4)]
    one = []
    for label,near,far,t,truth in [
        ('A',[30]*4+[21]*2,[42]*7,Q(2,5),[6,5,5,5,4]),
        ('B',[38,28]+[24]*4,[42]*5+[38]*2,Q(3,5),[6,6,5,4,4])]:
        s = [18000]*8+[18000+x for x in near+far]
        s += [Q(total-sum(s),59)]*59
        assert len(s)==80 and sum(s)==total and 0<min(s)<18000 and max(s)<scale
        risk = [(x,y) for n,x,y in groups for _ in range(n)]
        inputs.extend(dict(instance=label,firm=i+1,scheduled=int(i<8),u_million=x,
                           v_example_million=v,s_million=s[i]) for i,(x,v) in enumerate(risk))
        target = Q(sum(sorted(s,reverse=True)[:8])-8*18000,2)
        assert target==162
        values = [sum(near[:i])+sum(far[:j]) for i,j in common]
        assert values==[162,162,174,174,168]
        assert all(i+j==u[d] and j<=d for d,(i,j) in enumerate(common))
        # All remaining outsiders have negative gain. For each possible count
        # of near/far changes, the best score takes the corresponding prefixes.
        y = [min(i+j for i in range(7) for j in range(min(7,d)+1)
                 if i+j<=8 and sum(near[:i])+sum(far[:j])>=target) for d in range(9)]
        assert y==truth+[4]*4
        y = y[:5]
        a,k = price_reply(y,t)
        assert [i for i,v in enumerate(y) if u[i]>v]==[k]
        assert sum(y[i]+t*i==a for i in range(5))==1
        assert [ceil(a-i*t) for i in range(5)]==y
        assert len(cover(y,u,l))==direct(y)(u,l)==1
        assert sum(l[i]<y[i] for i in range(5))>1
        for d,(i,j) in enumerate(common):
            rows.append(dict(instance=label,d=d,lower=l[d],upper=u[d],r=y[d],near=i,
                             far=j,gain=values[d],price=t,returned=k,rounded=ceil(a-d*t)))
        one.append(y)
    # Every singleton fails and one price cannot work on both inputs.
    # Partition the price axis using the combined transition set, including
    # the actual endpoints to account for the deterministic tie convention.
    cuts = sorted({Q(0)}.union(*(representatives(y) for y in one)))
    for x in cuts[1:]+[(a+b)/2 for a,b in zip(cuts,cuts[1:]+[cuts[-1]+1])]:
        good = []
        for y in one:
            a,j = price_reply(y,x)
            good.append(all(max(l[i],ceil(a-x*i))==v and (i==j or u[i]==v)
                            for i,v in enumerate(y)))
        assert sum(good)<=1
    save(out/'PairInputs.csv',inputs)
    save(out/'Pair.csv',rows)
    print('Two indistinguishable problems verified. Rational upper bound on loss:',upper)


def frontiers():
    curves = defaultdict(list)
    for key,row,items in records():
        p = Prefix(items)
        g = p.target()
        D,R,M = p.limits(g)
        a = D+max(0,(R-D-32)//2)
        curves[row['pop'],key,a] = [p.moves(i,g) for i in range(a,min(a+33,R+1))]
    for z in read_csv(base/'fine/StressFrontiers.csv'):
        if int(z['m'])<=16:
            curves['protected',z['pattern']+'_'+z['m'],0].append(int(z['r']))
    y = {int(z['d']):int(z['new_upper']) for z in read_csv(base.parent/'Release/tables/Certified.csv')}
    curves['Y','Y',768] = [y[j] for j in range(768,1011)]
    return curves


def windows():
    curves = frontiers()
    prior = read_csv(base/'reuse/Start.csv')
    assert [int(z['d']) for z in prior]==list(range(768,1011))
    rows,log,extremes,bounds = [],[],[],[]
    groups = defaultdict(list)
    for z in read_csv(base/'proofs/Windows.csv'):
        pop,key,start,seed = z['pop'],z['key'],int(z['start']),z['seed']
        y = curves[pop,key,start]
        m = len(y)
        if pop=='Y':
            l = [int(b['lower']) for b in prior]
            u = [int(b['upper']) for b in prior] if seed=='first' else y
        else:
            l = [y[0]]+[y[-1]]*(m-1)
            step = {'full':1,'quarter':4,'ends':m}[seed]
            u = [y[i-i%step] for i in range(m)]
            u[-1] = y[-1]
        assert m==int(z['caps'])
        meta = dict(pop=pop,key=key,start=start,seed=seed)
        bounds.extend(dict(pop=pop,key=key,seed=seed,i=i,r=y[i],L=l[i],U=u[i]) for i in range(m))
        obs,trace = Proof.check(y,u,l)
        assert all(obs[k]==int(z[k]) for k in obs)
        calls = cover(y,u,l)
        log.extend(verify(y,u,l,calls,meta))
        price = sum(t is not None for _,t in calls)
        size = len(calls)
        N,s,n = obs['minimum'],obs['wrong'],obs['requests']
        assert max(N,s)<=size<=n<=N+s<=2*size
        row = dict(**meta,caps=m,proof=N,wrong=s,forced=size-price,prices=price,
                   optimum=size,requests=n,ratio=Q(n,size) if size else '')
        rows.append(row)
        groups[pop,seed].append(row)
        if size and n==2*size:
            assert pop=='history' and seed=='quarter' and size==1
            t = {'TA2017':Q(3,25),'RO2019':Q(3,50)}[key]
            a,j = price_reply(y,t)
            assert j==3 and sum(v+i*t==a for i,v in enumerate(y))==1
            verify(y,u,l,[(j,t)])
            extremes.append(dict(**meta,stop=start+m-1,correction=j+start,
                                 all_price=t,first=trace[0]['slope'],second=trace[1]['slope'],
                                 proofs=sum(x<v for x,v in zip(l,y))))
    assert len(rows)==644 and len(extremes)==2
    summary = []
    for (pop,seed),group in groups.items():
        active = [row for row in group if row['optimum']]
        fields = ('proof','wrong','forced','prices','optimum','requests')
        summary.append(dict(pop=pop,seed=seed,runs=len(group),active=len(active),
                            **{f:sum(row[f] for row in active) for f in fields},
                            optimal=sum(row['ratio']==1 for row in active),
                            double=sum(row['ratio']==2 for row in active),
                            max_ratio=max(row['ratio'] for row in active)))
        print(summary[-1])
    assert [sum(row[f] for row in summary) for f in ('active','optimum','requests','optimal','double')]==[408,5268,5363,330,2]
    save(out/'Summary.csv',summary)
    save(out/'Windows.csv',rows)
    save(out/'Responses.csv',log)
    save(out/'Extremes.csv',extremes)
    save(out/'Bounds.csv',bounds)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable numerical assertions.')
    out.mkdir(exist_ok=True)
    protected_pair()
    windows()
    enumeration()

