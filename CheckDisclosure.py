"""Independent checks of the two protected families and the disclosure boundary.

Run with python -B CheckDisclosure.py. Only the Python standard library and
the submitted CSV exports are read. All comparisons use exact rationals.
"""
from fractions import Fraction as Q
from itertools import accumulate, combinations, product
from math import ceil
from pathlib import Path
import csv

D = Path(__file__).resolve().parent / 'Evidence' / 'Limits' / 'disclosure'
SCALE = 10**6
RHO = Q(1, 200)


def data(stem):
    with (D / (stem + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def log_upper(a, b):
    # log(a/b) = 2 atanh(t). Bound the absolute remainder after the cubic.
    t = (a-b)/(a+b)
    return 2*(t+t**3/3+abs(t)**5/(5*(1-t*t)))


def box(x):
    return 20*x/(21-x), 21*x/(20+x)


def official(counts, initial, witnesses):
    u = [Q(v,SCALE) for v in initial]
    mass = sum(n*x for n,x in zip(counts,u))
    gap = mass/(1000*sum(counts))
    for scores, ids in witnesses:
        selected = [i for i in range(len(u)) if i in ids]
        assert 10*sum(counts[i] for i in selected) == sum(counts)
        v = [Q(z,SCALE) for z in scores]
        assert sum(n*y for n,y in zip(counts,v)) == mass
        assert min(v[i] for i in selected)-max(y for i,y in enumerate(v) if i not in ids) >= gap
        loss = 0
        for n,x,y in zip(counts,u,v):
            lo,hi = box(x)
            assert 0 < lo <= y <= hi < 1
            loss += n*max(log_upper(x,y)-RHO,log_upper(1-x,1-y))
        assert loss < 0
    lo,hi = zip(*(box(x) for x in u))
    assert hi[-1] < min(lo[:-1])
    if initial[0] == 900000:
        assert lo[0] > max(hi[1:]) and hi[5] < lo[1]+gap
    else:
        # A C member on the official list caps the forecast of an omitted A.
        # Subtract the same multiple of net mass, which is zero, then minimize
        # a pair of tangent lines over each feasible box by direct intersection.
        nu = Q(1029,1000)
        total = 0
        for i,x in enumerate(u):
            aa,bb = -1/x-nu,1/(1-x)-nu
            def bound(left,right):
                assert left<=right
                turn = min(max(RHO/(aa-bb),left-x),right-x)
                return min(max(aa*t-RHO,bb*t) for t in (left-x,turn,right-x))
            total += counts[i]*bound(lo[i],hi[i])
            if i == 0:
                total += bound(lo[i],hi[3]-gap)-bound(lo[i],hi[i])
        assert total > 0
    return SCALE*mass


def price_lines(y):
    return {Q(y[i]-y[j],j-i) for i,j in combinations(range(len(y)),2)} | {Q(0)}


def offline(y,low):
    # Every change in a returned index or a price-proof obligation lies on
    # one of these cuts. Enumerate cells and ties, then solve set cover.
    cuts = price_lines(y)
    for i in (1,4,5):
        cuts.update(Q(y[i]-1-v,j-i) for j,v in enumerate(y) if j!=i)
    cuts = sorted(t for t in cuts if t>=0)
    prices = cuts[1:]+[(a+b)/2 for a,b in zip(cuts,cuts[1:])]+[cuts[-1]+1]
    # Bits represent a list at 4, proofs at 4,5,1. A point supplies its
    # own proof and an improved list only if the index is 4.
    options = {3,4,8}
    needed = 7 if low[1]==y[1] else 15
    for t in prices:
        cost,j = min((v+i*t,i) for i,v in enumerate(y))
        mask = int(j==4)
        for bit,i in ((2,4),(4,5),(8,1)):
            if ceil(cost-t*i)==y[i]:
                mask |= bit
        options.add(mask)
    seen = {0}
    for size in range(1,4):
        seen = {a|b for a,b in product(seen,options)}
        if any(x & needed == needed for x in seen):
            return size
    raise AssertionError('No certificate')


def online(y,upper,lower,rule):
    u,l = list(upper),list(lower)
    idx = range(len(u))
    for step in range(1,12):
        opened = [i for i in idx if u[i]>l[i]]
        if not opened:
            assert l==u==y
            return step-1
        # Recover the rounded envelope from the dual at all crossings.
        target = u[:]
        if rule=='hull':
            lines = [(t,min(v+t*j for j,v in enumerate(u))) for t in price_lines(u)]
            for i in opened:
                target[i]=ceil(max(h-t*i for t,h in lines))
        cells = {}
        for i in opened:
            if target[i]<=l[i]:
                continue
            intercept = target[i]-1
            roots = {j:Q(intercept-v,j-i) for j,v in enumerate(u) if j!=i}
            a = max([Q(0)]+[z for j,z in roots.items() if j>i])
            b = min(z for j,z in roots.items() if j<i)
            if a<b:
                cells[i]=(a,b)
        j = opened[0]
        if j not in cells or target[j]<u[j]:
            l[j]=y[j]
        else:
            if rule=='first':
                right=min(b for a,b in cells.values())
                t=(right+max(a for a,b in cells.values() if a<right))/2
            else:
                t=max(a for a,b in cells.values())+Q(1,len(y)**2)
            cost,j=min((z+t*i,i) for i,z in enumerate(y))
            l=[max(z,ceil(cost-t*i)) for i,z in enumerate(l)]
        u[j]=y[j]
        u=list(accumulate(u,min))
    raise AssertionError('Unexpectedly long trace')


def forward():
    mass = official([36,12,48,12,36,336],[30000,29660,29660,28300,28300,200],[
        ([29855,29517,29864,28200,28200,Q(2881,14)],{2}),
        ([29855,29517,29517,29526,28200,208],{0,3})])
    # Enumerate outsider counts. If C is official, use at most d+12 moves.
    # If not, every entrant from C and E consumes an exception. For a fixed
    # total and E count use as much C as possible since q<=900.
    need = {}
    for d in range(12,23):
        bounds=[]
        for z in range(49):
            q=Q(901)
            for h in range(min(z,d)+1):
                c=z-h if z<=d+12 else d-h
                b=z-h-c
                deficit=38000-1700*h-900*c
                if deficit<=0:
                    q=Q(0)
                    break
                if b:
                    q=min(q,Q(deficit,b))
            bounds.append(q)
        need[d]=bounds
    def values(q):
        return [next(n for n,t in enumerate(b) if t<=q) for b in need.values()]
    regions = data('Regions')
    # Each threshold suffices on a closed left endpoint. Compress the
    # staircase only where the actual optimum changes.
    allcuts = sorted({Q(792),Q(900)}|{t for b in need.values() for t in b if 792<t<900})
    keep=[]
    for q in allcuts:
        y=values(q)
        if not keep or y!=keep[-1][1]:
            keep.append((q,y))
    assert len(keep)==len(regions)==11
    violations=[]
    for i,((q,y),row) in enumerate(zip(keep,regions)):
        right=keep[i+1][0] if i+1<len(keep) else Q(900)
        assert (q,right,int(i+1==len(keep)))==(Q(row['begin']),Q(row['end']),int(row['closed_right']))
        # Explicitly attainable, with d rich E entrants and just one
        # of the two other types admitted by its official witness.
        for d,r in enumerate(y,12):
            assert 1700*d+(r-d)*(q if d<16 else 900)>=38000
            assert 0<=r-d<=(48 if d<16 else 12)
            assert int(row['r'+str(d)])==r
        u,l=y[:],y[:]
        u[4]=u[5]=y[3]
        l[1]=y[2]
        l[4]=l[5]=y[6]
        costs=[offline(y,l)]+[online(y,u,l,p) for p in ('first','left','hull')]
        assert costs==[int(row[c]) for c in ('minimum','first','left','hull')]
        if costs[2]>2*costs[0]:
            violations.append((q,right))
    assert violations==[(Q(1775,2),Q(6250,7))]
    grid=data('Parameter')
    assert [int(z['q']) for z in grid]==list(range(792,901))
    for row in grid:
        q=int(row['q'])
        assert mass==48*20000+48*(20000+q)+48*20900+41*21700+295*Q(row['balance'])
        region=next(r for r in regions if Q(r['begin'])<=q<Q(r['end']) or q==900 and int(r['closed_right']))
        assert all(region[c]==v for c,v in row.items() if c not in ('q','balance'))
    print('Continuous parameter range, 11 regions, 109 integer settings and reply costs passed.')


def depth(genuine):
    # For a depth budget, maximize the number of genuine thresholds
    # distinguishable with each pair of outstanding exterior checks.
    cap={(a,b):int(a+b==0) for a,b in product((0,1),repeat=2)}
    for t in range(1,100):
        larger={}
        for a,b in cap:
            left,right=cap[a,0],cap[0,b]
            split=left+right if left and right else 0
            larger[a,b]=max(int(t>=a+b),split,cap[a,b],
                            cap[0,b] if a else 0,cap[a,0] if b else 0)
        cap=larger
        if cap[1,1]>=genuine:
            return t
    raise AssertionError('Depth outside check range')


def shifted():
    unit=official([80,6,2,8,2,6,776],[900000,30000,27850,27850,27340,27340,1200],[
        ([899560,29090,27850,29190,27340,27340,1200+Q(29940,776)],{0,3}),
        ([899560,30000,27850,27850,28660,27340,1200+Q(32560,776)],{0,1,4})])
    # The group totals above scale uniformly by M. The two orderings and
    # the required gaps are unchanged, and both loss bounds scale by M.
    old={(int(x['m']),int(x['k'])):x for x in data('Diagnostic')}
    new={(int(x['m']),int(x['k'])):x for x in data('Shifted')}
    sums=data('Summary')
    assert len(old)==len(new)==668 and [int(x['m']) for x in sums]==list(range(4,32))+[48,64,128]
    checked=0
    for row in sums:
        m=int(row['m'])
        M=10*m*9**m
        assert (M,880*M)==(int(row['M']),int(row['firms']))
        H=4*M+2
        N=2*M+m
        start=2*M-2*m
        J=H-start
        res=Q(row['E'])
        losses=Q(row['total_loss'])
        assert 0<res<28616
        assert M*unit==M*(80*900000+8*(28616+2*28666)+776*res)-50*losses
        # Build the nonconstant part backwards, dividing the excess over
        # one by three at every step. All prefix totals are scaled by N.
        end=N+m*9**m
        table={J:end}
        for j in range(J,2*M+2,-1):
            q,r=divmod(table[j]-N,3)
            assert not r
            table[j-1]=N+q
        assert Q(end,N)+Q(8*M-J,4)==losses
        common={}
        diagnostic=set()
        worst=0
        for k in range(m+2,2*m):
            newer=new.pop((m,k))
            older=old.pop((m,k))
            # The earlier families have enough outside B at minimum
            # shortfall to cover all B in the diagnostic assignment.
            base=4*m+1-k
            assert min(base,3*m-1)>=2*m+2
            assert base>=k+1 and 2*m+7-k>=6 and base>4
            excess=50*Q(base-2*m-2,base)
            gain=200*m+excess
            assert Q(older['labelled_gain'])==gain==Q(older['original_gain'])
            assert int(older['recovered_k'])==k and gain not in diagnostic
            diagnostic.add(gain)
            assert int(older['diagnostic_plus_boundary'])==(2 if k==2*m-1 else 3)
            L=4*M+1-(start+k)
            assert int(newer['L'])==L and int(newer['first_cap'])==start
            assert int(newer['last_cap'])==2*M and int(newer['offline'])==2
            # Uniform prefix, explicit bridge and short tail, then
            # constant loss 1/4. Hence the prefix is optimal for every
            # count and ties can use the same earliest labels.
            def loss(b):
                return b if b<=L else table[b]
            increments=[1]+[loss(j)-loss(j-1) for j in range(L+1,J+1)]
            assert all(0<a<=b for a,b in zip(increments,increments[1:]))
            assert increments[-1]*4<N and J<8*M
            assert Q(increments[1],N)==Q(newer['bridge_loss'])
            assert Q(end,N)==Q(newer['end_prefix_loss'])
            truth=[]
            for i in range(2*m+1):
                d=start+i
                if d==2*M:
                    # Official C witness and 2M extra C. The global upper
                    # bound of one gain unit per move is attained.
                    r,b,c,score=4*M,0,4*M,4*M*N
                else:
                    # A missing Z could be restored for fewer moves. With
                    # official C fewer than 4M moves are possible. Otherwise
                    # all C are exceptions and every C beats every B.
                    # E loses score. For turnover t the best gain uses d C
                    # and t-d B. Below 4M moves even all C would fail.
                    assert d+2*M<4*M
                    def best(t):
                        return t*N-loss(t-d)
                    assert best(H-2)<4*M*N<=best(H)
                    r=H-1 if best(H-1)>=4*M*N else H
                    b,c,score=r-d,d,best(r)
                    assert (i>=k)==(b<=L)
                    assert 0<b<=8*M and 0<=8*M-r<=6*M
                assert r==H-(i>=k)-(i==2*m)
                # The labels are exactly the Z block, the first 8M-r A,
                # the first b outside B and the first c C. Include the
                # baseline in the aggregate, in N-scaled millionths.
                total=(80*M*900000+8*M*28616)*N+50*score
                ans=(8*M-r,b,c,total)
                assert common.setdefault((i,r),ans)==ans
                truth.append(r)
                checked+=1
                if 0<i<2*m:
                    # A strict interior gap at the price where the two
                    # endpoint lines intersect excludes every other price.
                    assert i+m*r>m*H
            assert ceil(Q(H*m-(k-1),m))==H-1
            cuts=list(map(int,newer['cuts'].split()))
            candidates=list(range(m+1,2*m+1))
            for i in cuts:
                assert 0<i<2*m
                candidates=[q for q in candidates if (i<q)==(truth[i]==H)]
            assert candidates==[k] and {k-1,k}<=set(cuts)
            assert len(cuts)==int(newer['queries'])
            worst=max(worst,len(cuts))
        assert len(diagnostic)==m-2 and len(common)==int(row['new_cap_value_pairs'])
        assert depth(m-2)==worst==int(row['minimax'])==(m-1).bit_length()
        assert Q(row['ratio'])==Q(worst,2)
        assert int(row['checked_replies'])==(m-2)*(2*m+1)
    assert not old and not new and checked==64120
    print('Baseline diagnostic, shifted maximum-score replies, labels, protected vectors and depth passed.')
    print('31 scales, 668 thresholds and',checked,'point replies.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    forward()
    shifted()

