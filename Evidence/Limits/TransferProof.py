"""Joint certification with and without forward reuse of a returned list.

Run after Limits/Joint.py. Counts refer to equal-cost replies. There is no
backward transfer of lower bounds. Only point and rounded price proofs count.
The replay controllers receive starting bounds and a reply function.
"""
from collections import defaultdict
from fractions import Fraction as Q
from functools import lru_cache
from itertools import accumulate, combinations_with_replacement
from math import ceil
from pathlib import Path
import Proof
from Joint import price_reply, representatives
from Model import read_csv, save

base = Path(__file__).resolve().parent
out = base / 'sharing'


def hull(u):
    """Ceiling of the lower convex envelope, using integer cross products."""
    vertices = []
    for j in range(len(u)):
        while len(vertices) >= 2:
            a, b = vertices[-2:]
            if (u[b]-u[a])*(j-b) < (u[j]-u[b])*(b-a):
                break
            vertices.pop()
        vertices.append(j)
    w = [u[0]]
    for a, b in zip(vertices, vertices[1:]):
        w.extend(u[b]+((u[a]-u[b])*(b-i)+b-a-1)//(b-a) for i in range(a+1,b+1))
    assert len(w) == len(u) and all(x <= y for x,y in zip(w,u))
    return w


def request(u, l, naive=False):
    """Choose the next point or price without seeing the true values."""
    pending = [i for i in range(len(u)) if l[i] < u[i]]
    if naive:
        intervals = Proof.intervals(u, pending)
        for i,(a,b) in intervals.items():
            if a >= b:
                return i, None, u[i]
        i,t = Proof.pick(intervals)
        return i,t,u[i]
    w = hull(u)
    i = pending[0]
    if w[i] < u[i]:
        return i,None,u[i]
    intervals = Proof.intervals(w, [k for k in pending if l[k] < w[k]])
    j = max(intervals, key=lambda k:(intervals[k][0],-k))
    a = intervals[j][0]
    t = a+Q(1, len(u)**2)
    assert all(x < t < z for x,z in intervals.values() if z > a)
    assert min(v+t*k for k,v in enumerate(u)) > w[j]-1+t*j
    return j,t,w[j]


def play(u, l, reply, naive=False, fixed=None):
    """Share each list to the right. The only changes to l come from replies."""
    hi, lo = list(accumulate(u, min)), list(l)
    log = []
    while hi != lo:
        if fixed is None:
            i,t,w = request(hi,lo,naive)
        else:
            i,t = fixed[len(log)]
            w = None
        j,v = reply(i,t)
        if t is None:
            assert j == i
            lo[j] = v
            match = False
        else:
            p = v+j*t
            incumbent = min(x+k*t for k,x in enumerate(hi))
            assert p <= incumbent
            match = (p == incumbent)
            lo = [max(x,ceil(p-k*t)) for k,x in enumerate(lo)]
            if match and fixed is None:
                assert lo[i] == w
        improved = hi[j]>v
        hi[j] = v
        hi = list(accumulate(hi,min))
        assert all(x<=z for x,z in zip(lo,hi))
        log.append((i,t,j,w,match,improved,sum(x<z for x,z in zip(lo,hi))))
        assert len(log) <= len(u)
    if fixed is not None:
        assert len(log) == len(fixed)
    return hi, log


def pack(intervals):
    """One point per empty interval, then hit the others in right-end order."""
    calls = [(i,None) for i,(a,b) in intervals.items() if a>=b]
    other = {i:(a,b) for i,(a,b) in intervals.items() if a<b}
    while other:
        i,t = Proof.pick(other)
        calls.append((i,t))
        other = {k:(a,b) for k,(a,b) in other.items() if not a<t<b}
    return calls


def offline(y,u,l):
    wrong = {i for i,v in enumerate(y) if u[i]>v}
    starts = {i for i in wrong if y[i-1]>y[i]}
    proof = Proof.intervals(y,[i for i,v in enumerate(y) if l[i]<v])
    empty = {i for i,(a,b) in proof.items() if a>=b}
    witness = {}
    for i in sorted(wrong):
        a = max(Q(0),max(Q(y[i]-y[k],k-i) for k in range(i+1,len(y))))
        b = min(Q(y[k]-y[i],i-k) for k in range(i))
        witness[i] = (a,b)
    # S36 uses all prices at which i minimizes, before resolving ties.
    # This closed support may be a singleton. Only positive prices count.
    s0 = 0
    for i in wrong-proof.keys():
        a,b = witness[i]
        s0 += not any(a<=b and x<z and a<z and x<b for x,z in proof.values())
    n = len(pack(proof))
    old = max(len(wrong),n+s0)
    separate = len(pack(proof | witness))
    # With forward transfer, only an incorrect plateau start needs a list.
    shared = pack(proof | {i:witness[i] for i in sorted(starts)})
    assert old<=separate and max(n,len(empty|starts))<=len(shared)<=separate
    return n,wrong,s0,old,separate,shared,proof,empty,starts


def audit(y,u,l,meta=None,traces=None):
    """The frontier is used by the reply generator and for ex-post checks only."""
    assert y[0]==u[0]==l[0] and y[-1]==u[-1]==l[-1]
    assert all(b<=v<=a for a,b,v in zip(u,l,y))
    assert all(a>=b for v in (y,u) for a,b in zip(v,v[1:]))
    n,wrong,s0,old,separate,shared,proof,empty,starts = offline(y,u,l)

    def reply(i,t):
        j = i if t is None else price_reply(y,t)[1]
        return j,y[j]

    fixed,off = play(u,l,reply,fixed=shared)
    simple,naive = play(u,l,reply,naive=True)
    answer,seq = play(u,l,reply)
    assert fixed==simple==answer==list(y)
    # A point or a strict price improvement charges E union S'. True
    # nonempty price matches use disjoint proof intervals. A proxy below
    # the target at a match charges a previously uncharged member of E.
    charged, real, proxy, corrected = set(),set(),set(),set()
    labels = []
    for i,t,j,w,match,better,_ in seq:
        if t is None or not match:
            assert j in (empty|starts)-charged
            charged.add(j)
            if better:
                assert j in starts
                corrected.add(j)
            labels.append('point' if t is None else 'improvement')
        elif w==y[i]:
            assert i in proof and i not in empty and i not in real
            a,b = proof[i]
            assert a<t<b
            assert all(proof[k][0]>=b or proof[k][1]<=a for k in real)
            real.add(i)
            labels.append('true_match')
        else:
            assert w<y[i] and i in empty-proxy
            proxy.add(i)
            labels.append('proxy_match')
    assert len(real)<=n-len(empty)
    assert len(seq)==len(charged)+len(real)+len(proxy)
    assert len(shared)<=len(seq)<=n+len(empty|starts)<=2*len(shared)
    assert len(shared)<=len(naive)
    if traces is not None:
        shift = meta['start']
        for name,log in [('offline',off),('naive',naive),('adaptive',seq)]:
            for step,(i,t,j,w,match,better,left) in enumerate(log,1):
                traces.append(dict(**meta,rule=name,step=step,anchor=i+shift,
                    kind='point' if t is None else 'price',price=t,returned=j+shift,
                    value=y[j],proxy=w,improved=int(better),remaining=left,
                    charge=labels[step-1] if name=='adaptive' else ''))
    q = len(shared)
    p = sum(t is None for _,t in shared)
    a = sum(t is None for _,t,*_ in seq)
    b = sum(t is None for _,t,*_ in naive)
    return dict(caps=len(y),proof=n,wrong=len(wrong),s0=s0,old=old,optimum=separate,
        free_optimum=q,free_points=p,free_prices=q-p,naive=len(naive),
        naive_points=b,naive_prices=len(naive)-b,adaptive=len(seq),points=a,
        prices=len(seq)-a,empty=len(empty),roots=len(starts),union=len(empty|starts),
        charged=len(charged),corrections=len(corrected),true_matches=len(real),
        proxy_matches=len(proxy),free_bound=n+len(empty|starts),
        naive_ratio=Q(len(naive),q) if q else '',ratio=Q(len(seq),q) if q else '')


def direct(y,share):
    """Price cells and exact bit-mask set cover. No interval packing is used."""
    n = len(y)

    def lists(j):
        last = n if share else j+1
        return sum(1<<(n+i) for i in range(j,last) if y[i]==y[j])

    masks = {(1<<i)|lists(i) for i in range(1,n-1)}
    for t in representatives(y):
        p,j = price_reply(y,t)
        lows = sum(1<<i for i in range(1,n-1) if ceil(p-t*i)==y[i])
        masks.add(lows|lists(j))

    @lru_cache(None)
    def cover(bits):
        if not bits:
            return 0
        first = bits & -bits
        return 1+min(cover(bits & ~m) for m in masks if m & first)

    def solve(u,l):
        need = sum(1<<i for i in range(n) if y[i]>l[i])
        need |= sum(1<<(n+i) for i in range(n) if y[i]<u[i])
        return cover(need)
    return solve


def summary(group):
    active = [r for r in group if r['optimum']]
    fields = ('proof','wrong','old','optimum','free_optimum','free_points',
              'free_prices','naive','adaptive','points','prices','empty',
              'roots','union','charged','corrections','true_matches',
              'proxy_matches','free_bound')
    return dict(starts=len(group),active=len(active),
        **{f:sum(r[f] for r in active) for f in fields},
        strict_old=sum(r['old']<r['optimum'] for r in active),
        strict_simple=sum(max(r['proof'],r['wrong'])<r['optimum'] for r in active),
        lower_free=sum(r['free_optimum']<r['optimum'] for r in active),
        naive_exact=sum(r['naive_ratio']==1 for r in active),
        naive_over_two=sum(r['naive_ratio']>2 for r in active),
        naive_max=max((r['naive_ratio'] for r in active),default=''),
        exact=sum(r['ratio']==1 for r in active),
        double=sum(r['ratio']==2 for r in active),
        worst=max((r['ratio'] for r in active),default=''))


def replay():
    groups = defaultdict(list)
    for z in read_csv(base/'joint/Bounds.csv'):
        group = groups[z['pop'],z['key'],z['seed']]
        assert int(z['i'])==len(group)
        group.append(tuple(int(z[f]) for f in ('r','U','L')))
    rows,log = [],[]
    sample = defaultdict(list)
    for z in read_csv(base/'joint/Windows.csv'):
        pop,key,seed = k = z['pop'],z['key'],z['seed']
        y,u,l = zip(*groups.pop(k))
        meta = dict(pop=pop,key=key,seed=seed,start=int(z['start']))
        vals = audit(y,u,l,meta,log)
        for f in ('caps','proof','wrong','optimum'):
            assert vals[f]==int(z[f])
        row = dict(**meta,**vals,requests=int(z['requests']))
        sample[pop,seed].append(row)
        rows.append(row)
    assert not groups and len(rows)==644
    totals = summary(rows)
    assert [totals[k] for k in ('active','old','optimum','free_optimum','naive','adaptive')]==[
            408,5254,5268,2673,3437,2722]
    print('Replay',totals)
    save(out/'Windows.csv',rows)
    save(out/'Responses.csv',log)
    save(out/'Summary.csv',[dict(pop=p,seed=s,**summary(g)) for (p,s),g in sample.items()])
    strata = {
        'active':lambda r: True,
        'proof_only':lambda r: not r['wrong'],
        'list_only':lambda r: not r['proof'],
        'both':lambda r: r['proof'] and r['wrong'],
        'above_simple':lambda r: r['optimum']>max(r['proof'],r['wrong']),
        'above_old':lambda r: r['optimum']>r['old'],
        'free_both':lambda r: r['proof'] and r['roots'],
        'naive_over_two':lambda r: r['naive_ratio']>2}
    slices = []
    for name,keep in strata.items():
        group = [z for z in rows if z['optimum'] and keep(z)]
        slices.append(dict(subset=name,**summary(group),
             requests=sum(z['requests'] for z in group),
             exact_original=sum(z['requests']==z['optimum'] for z in group)))
    save(out/'Strata.csv',slices)
    case = [x for x in log if x['key']=='T3O2017' and x['seed']=='ends']
    assert [x['returned'] for x in case if x['rule']=='naive']==[26,24,23,22]
    assert [x['returned'] for x in case if x['rule']=='adaptive']==[22]


def small():
    stats = []
    for n in range(3,8):
        seq = [(4,*reversed(x),0) for x in combinations_with_replacement(range(5),n-2)]
        l = (4,)+(0,)*(n-1)
        rows = []
        for y in seq:
            local = direct(y,False)
            shared = direct(y,True)
            for u in seq:
                if any(a<b for a,b in zip(u,y)):
                    continue
                z = audit(y,u,l)
                assert z['optimum']==local(u,l)
                assert z['free_optimum']==shared(u,l)
                rows.append(z)
        stats.append(dict(length=n,frontiers=len(seq),**summary(rows)))
    totals = {f:sum(z[f] for z in stats) for f in ('frontiers','starts','active',
        'strict_old','old','optimum','free_optimum','naive','adaptive','exact','double')}
    assert list(totals.values())[:7]==[251,7666,7661,2139,26121,28401,20719]
    print('Small enumeration',totals)
    save(out/'Enumeration.csv',stats)


def pair():
    """Verify the two calibrated cases even after forward transfer."""
    instances = defaultdict(list)
    for z in read_csv(base/'joint/Pair.csv'):
        instances[z['instance']].append(tuple(int(z[f]) for f in ('r','upper','lower')))
    rows = []
    args = [tuple(zip(*g)) for g in instances.values()]
    assert len(args)==2 and args[0][1:]==args[1][1:]
    for label,(y,u,l) in zip(instances,args):
        trace = []
        vals = audit(y,u,l,dict(start=0),trace)
        assert vals['free_optimum']==1
        for x in trace:
            if x['rule']!='naive':
                rows.append(dict(instance=label,**x))

    def sufficient(arg,i,t):
        y,u,l = arg
        if t is None:
            j = i
            lower = [y[k] if k==j else z for k,z in enumerate(l)]
        else:
            p,j = price_reply(y,t)
            lower = [max(z,ceil(p-t*k)) for k,z in enumerate(l)]
        upper = list(u)
        upper[j] = y[j]
        return list(accumulate(upper,min))==lower==list(y)

    cuts = sorted({Q(0)}.union(*(representatives(x[0]) for x in args)))
    probes = cuts[1:]+[(a+b)/2 for a,b in zip(cuts,cuts[1:]+[cuts[-1]+1])]
    assert all(not all(sufficient(arg,i,None) for arg in args) for i in range(len(args[0][0])))
    assert all(not all(sufficient(arg,None,t) for arg in args) for t in probes)
    save(out/'Pair.csv',rows)
    print('No single request solves both screening instances with sharing.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable numerical assertions.')
    out.mkdir(exist_ok=True)
    pair()
    replay()
    small()
