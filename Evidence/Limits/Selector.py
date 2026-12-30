"""Proof-selector ablation, window sensitivity and backward proof transfer.

Run after TransferProof.py. Only replay bounds and oracle replies reach the
policies. The hindsight schedules and comparisons use the true local frontier.
Integer bounds and rational prices throughout. All indices in example traces
are local and zero-based. Point queries and price queries each cost one.
"""
from collections import defaultdict
from fractions import Fraction as Q
from functools import lru_cache
from itertools import accumulate, combinations_with_replacement
from math import ceil
from pathlib import Path

import Proof
import TransferProof as shared
from Joint import price_reply, representatives
from Model import read_csv, save

base = Path(__file__).resolve().parent
out = base/'selectors'


def close(l):
    """When admissible, propagate lower bounds from larger caps to smaller."""
    return list(accumulate(reversed(l), max))[::-1]


def choose(u, l, policy):
    if policy in ('hull','back_hull'):
        i,t,_ = shared.request(u,l)
        return i,t
    pending = [i for i in range(len(u)) if l[i]<u[i]]
    cells = Proof.intervals(u,pending)
    if policy=='direct':
        for i,(a,b) in cells.items():
            if a>=b:
                return i,None
        return Proof.pick(cells)
    first = pending[0]
    valid = {i:(a,b) for i,(a,b) in cells.items() if a<b}
    if first not in valid:
        return first,None
    if policy=='priority':
        return Proof.pick(valid)
    assert policy=='raw'
    j = max(valid, key=lambda i:(valid[i][0],-i))
    t = valid[j][0]+Q(1,len(u)**2)
    assert valid[j][0]<t<valid[j][1]
    return j,t


def run(u, l, reply, policy, schedule=None):
    back = policy in ('back_hull','back_min')
    hi = list(accumulate(u,min))
    lo = close(l) if back else list(l)
    log = []
    while hi!=lo:
        i,t = choose(hi,lo,policy) if schedule is None else schedule[len(log)]
        j,v = reply(i,t)
        if t is None:
            assert i==j
            lo[j] = v
        else:
            p = v+t*j
            lo = [max(x,ceil(p-t*k)) for k,x in enumerate(lo)]
        hi[j] = v
        hi = list(accumulate(hi,min))
        if back:
            lo = close(lo)
        assert all(x<=y for x,y in zip(lo,hi))
        log.append(dict(policy=policy,step=len(log)+1,anchor=i,
                        kind='point' if t is None else 'price',price=t,
                        returned=j,value=v,remaining=sum(x<y for x,y in zip(lo,hi))))
        assert len(log)<=len(u)
    if schedule is not None:
        assert len(log)==len(schedule)
    return hi,log


def plan(y, u, l, back):
    """Offline schedule. A run needs its first missing list and its last proof."""
    requirements = {}
    if back:
        l = close(l)
    for i,v in enumerate(y):
        if l[i]<v and (not back or y[i+1]<v):
            requirements[i] = 1
        if u[i]>v and y[i-1]>v:
            requirements[i] = 0
    cells = {}
    for i,slack in sorted(requirements.items()):
        # An unavailable list at i subsumes a proof at the same index.
        a = max([Q(0)]+[Q(y[i]-v-slack,j-i) for j,v in enumerate(y) if j>i])
        b = min(Q(v-y[i]+slack,i-j) for j,v in enumerate(y) if j<i)
        cells[i] = a,b
    return shared.pack(cells)


def masks(y, back):
    """Independent set cover of actual replies at all breakpoints and cells."""
    n = len(y)
    def bits(j,lo):
        if back:
            lo = close(lo)
        return (sum(1<<i for i in range(n) if lo[i]==y[i]) |
                sum(1<<(n+i) for i in range(j,n) if y[j]==y[i]))
    columns = set()
    for j in range(n):
        lo = [min(y)-1]*n
        lo[j] = y[j]
        columns.add(bits(j,lo))
    for t in representatives(y):
        p,j = price_reply(y,t)
        columns.add(bits(j,[ceil(p-t*i) for i in range(n)]))

    @lru_cache(None)
    def best(remaining):
        if not remaining:
            return 0
        first = remaining & -remaining
        return 1+min(best(remaining & ~c) for c in columns if c & first)

    def solve(u,l):
        lo = close(l) if back else l
        need = sum(1<<i for i in range(n) if y[i]>lo[i])
        need |= sum(1<<(n+i) for i in range(n) if y[i]<u[i])
        return best(need)
    return solve


def evaluate(y,u,l,back=False,example=None):
    y,u,l = list(y),list(u),list(l)
    assert y[0]==u[0]==l[0] and y[-1]==u[-1]==l[-1]
    assert all(x<=v<=z for x,v,z in zip(l,y,u))
    assert all(a>=b for seq in (u,y) for a,b in zip(seq,seq[1:]))

    def reply(i,t):
        j = i if t is None else price_reply(y,t)[1]
        return j,y[j]

    policies = ['minimum','direct','priority','raw','hull']
    if back:
        policies.extend(['back_min','back_hull'])
    row = {}
    for name in policies:
        fixed = None
        if name in ('minimum','back_min'):
            fixed = plan(y,u,l,name=='back_min')
        answer,log = run(u,l,reply,name,fixed)
        assert answer==y
        if example is not None:
            example.extend(log)
        row[name] = len(log)
    assert row['minimum']<=min(row[p] for p in policies[1:5])
    assert row['hull']<=2*row['minimum']
    if back:
        assert row['back_min']<=min(row['minimum'],row['back_hull'])
    return row


def total(rows):
    active = [z for z in rows if z['minimum']]
    record = dict(starts=len(rows),active=len(active))
    for p in ('minimum','direct','priority','raw','hull','back_min','back_hull'):
        if p not in rows[0]:
            continue
        record[p] = sum(z[p] for z in rows)
        if p in ('minimum','back_min'):
            continue
        baseline = 'back_min' if p=='back_hull' else 'minimum'
        ratios = [Q(z[p],z[baseline]) for z in rows if z[baseline]]
        record[p+'_exact'] = ratios.count(1)
        record[p+'_over_two'] = sum(q>2 for q in ratios)
        record[p+'_worst'] = max(ratios,default='')
    record.update(hull_better=sum(z['hull']<z['raw'] for z in active),
                  hull_worse=sum(z['hull']>z['raw'] for z in active))
    if 'back_min' in rows[0]:
        record['back_saves'] = sum(z['back_min']<z['minimum'] for z in active)
    return record


def replay():
    arrays = defaultdict(list)
    for z in read_csv(base/'joint/Bounds.csv'):
        group = arrays[z['pop'],z['key'],z['seed']]
        assert len(group)==int(z['i'])
        group.append(tuple(int(z[f]) for f in ('r','U','L')))
    samples = defaultdict(list)
    rows = []
    for z in read_csv(base/'sharing/Windows.csv'):
        pop,key,seed = k = z['pop'],z['key'],z['seed']
        y,u,l = zip(*arrays[k])
        scores = evaluate(y,u,l,True)
        for name,prior in [('minimum','free_optimum'),('direct','naive'),('hull','adaptive')]:
            assert scores[name]==int(z[prior])
        row = dict(pop=pop,key=key,seed=seed,start=int(z['start']),caps=len(y),**scores)
        samples[pop].append(row)
        rows.append(row)
    assert len(arrays)==len(rows)==644
    totals = total(rows)
    print('Selectors',totals,flush=True)
    save(out/'Ablation.csv',rows)
    save(out/'Groups.csv',[dict(pop=p,**total(g)) for p,g in samples.items()]
         +[dict(pop='all',**totals)])
    return arrays


def windows(arrays):
    curves = defaultdict(list)
    for z in read_csv(base.parent/'Release/tables/Curves.csv'):
        curve = curves[z['key']]
        assert len(curve)==int(z['j'])
        curve.append(int(z['moves']))
    groups = defaultdict(list)
    rows = []
    for z in read_csv(base.parent/'Release/tables/Cases.csv'):
        pop,key = z['pop'],z['key']
        values = curves.pop(key)
        end = max(0,len(values)-33)
        near = max(0,min(end,int(z['amended'])-16))
        for position,start in [('centre',end//2),('left',0),('amended',near),('right',end)]:
            y = values[start:start+33]
            n = len(y)
            l = [y[0]]+[y[-1]]*(n-1)
            for seed,h in [('full',1),('quarter',4),('ends',n)]:
                u = [y[i-i%h] for i in range(n)]
                u[-1] = y[-1]
                if position=='centre':
                    assert arrays[pop,key,seed]==list(zip(y,u,l))
                row = dict(pop=pop,key=key,seed=seed,position=position,
                           start=int(z['D'])+start,caps=n,**evaluate(y,u,l))
                groups[position].append(row)
                rows.append(row)
    assert not curves and len(rows)==2376
    totals = [dict(position=p,**total(g)) for p,g in groups.items()]
    print('Windows',totals,flush=True)
    save(out/'Windows.csv',rows)
    save(out/'Positions.csv',totals)


def enumeration():
    rows = []
    for n in range(3,8):
        seq = [(4,*reversed(v),0) for v in combinations_with_replacement(range(5),n-2)]
        l = (4,)+(0,)*(n-1)
        for y in seq:
            check = masks(y,True)
            for u in seq:
                if any(x<v for x,v in zip(u,y)):
                    continue
                vals = evaluate(y,u,l,True)
                assert vals['back_min']==check(u,l)
                rows.append(dict(length=n,r=' '.join(map(str,y)),U=' '.join(map(str,u)),**vals))
    assert len(rows)==7666
    totals = total(rows)
    print('Short',totals,flush=True)
    save(out/'Short.csv',rows)
    save(out/'Enumeration.csv',[dict(length=i,**total([r for r in rows if r['length']==i]))
         for i in range(3,8)]+[dict(length='all',**totals)])


def hidden():
    """Threshold family for the protocol with backward proof propagation.

    The reply at a cap is the exact count plus a list with no additional
    information. Each pair (cap, count) uses a common label across instances.
    Prices see the endpoints only. Equivalent non-splitting point checks
    can be postponed until identification of k.
    """
    rows = []
    for h in range(1,9):
        m = (1<<h)+1
        top = 2*(m+1)
        u = [top]*(m+1)+[0]
        l = [top]+[top-1]*m+[0]

        @lru_cache(None)
        def minimax(a,b):
            # For surviving thresholds [a,b], a-1 was checked if a>2, and
            # b was checked if b<m. Otherwise a boundary check can be due.
            if a==b:
                return int(a==2)+int(b==m)
            return 1+min(max(minimax(a,i),minimax(i+1,b)) for i in range(a,b))

        worst = minimax(2,m)
        assert worst==h+1
        counts = []
        for k in range(2,m+1):
            y = [top]*k+[top-1]*(m-k+1)+[0]
            # Interior values are strictly above the integer endpoint
            # chord. No price can return an interior list or lift its proof.
            assert all(top-2*i<l[i]<=y[i] for i in range(1,m+1))

            def reply(i,t):
                assert t is None
                return i,y[i]

            chosen = [(k-1,None),(k,None)]
            if h<=3:
                assert masks(y,True)(u,l)==2
            assert run(u,l,reply,'back_min',chosen)[0]==y
            a,b = 2,m
            probes = []
            while a<b:
                i = (a+b)//2
                probes.append((i,None))
                if reply(i,None)[1]==top:
                    a = i+1
                else:
                    b = i
            assert a==k and len(probes)==h
            if a==2:
                probes.append((1,None))
            if a==m:
                probes.append((m,None))
            assert all(z in probes for z in chosen)
            assert run(u,l,reply,'back_min',probes)[0]==y
            counts.append(len(probes))
        assert len(counts)==2**h and max(counts)==worst and counts.count(worst)==2
        rows.append(dict(h=h,m=m,caps=len(u),A=top,first_k=2,last_k=m,
                         instances=len(counts),minimum_per_instance=2,bit_bound=h,
                         minimax=worst,bisection_worst=max(counts),
                         bisection_total=sum(counts),extra_checks=counts.count(worst),
                         worst_ratio=Q(worst,2)))
    save(out/'Hidden.csv',rows)


def examples():
    cases = {
        'no_hull':([9,8,7,7,5,5,4,3,2,1,0],
                   [9,8,7,7,7,7,4,3,2,1,0],
                   [9,7,7,7,4,4,4,3,2,1,0]),
        'backward':([8,8,8,8,4],[8,8,8,8,4],[8,4,4,4,4])}
    logs,inputs = [],[]
    for label,(y,u,l) in cases.items():
        log = []
        val = evaluate(y,u,l,True,log)
        assert val['minimum']==masks(y,False)(u,l)
        assert val['back_min']==masks(y,True)(u,l)
        if label=='no_hull':
            assert val['priority']==val['raw']==3 and val['hull']==val['minimum']==1
        else:
            assert val['back_hull']==3 and val['back_min']==1
        w = shared.hull(u)
        inputs.extend(dict(case=label,i=i,r=y[i],U=u[i],L=l[i],W=w[i]) for i in range(len(y)))
        logs.extend(dict(case=label,**z) for z in log)
    save(out/'Examples.csv',inputs)
    save(out/'Traces.csv',logs)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable numerical assertions.')
    out.mkdir(exist_ok=True)
    examples()
    hidden()
    windows(replay())
    enumeration()

