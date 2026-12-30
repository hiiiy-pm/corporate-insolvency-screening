"""Parametric probability certificates and exact maximum-score disclosures.

The arithmetic uses integer counts and rational scores in millionths.
No very large array of firms is materialized. Run with assertions enabled.
Uses the official witness validator and query rules from the same directory.
"""
import csv
from fractions import Fraction as F
from math import ceil
from pathlib import Path

import Protected as W
import Portfolio as P

ROOT = Path(__file__).resolve().parent / 'disclosure'


def write(name, rows):
    with (ROOT / (name+'.csv')).open('w', encoding='utf8', newline='') as f:
        sink = csv.DictWriter(f, fieldnames=list(rows[0]))
        sink.writeheader()
        sink.writerows(rows)


def offline(y, l):
    # Only cap 16 lacks its first list. Intersect its return prices with
    # price proofs at 17 and, if still open, 13. Right endpoints are open.
    obligations = []
    for i in [4, 5, 1]:
        if i != 4 and l[i] == y[i]:
            continue
        h = y[i] - int(i != 4)
        a = max([F(0)] + [F(h-y[j], j-i) for j in range(i+1, len(y))])
        b = min(F(y[j]-h, i-j) for j in range(i))
        obligations.append((a, b))
    def joint(items):
        return max(a for a,b in items) < min(b for a,b in items)
    if joint(obligations):
        return 1
    if len(obligations)==2 or any(joint(obligations[:i]+obligations[i+1:]) for i in range(3)):
        return 2
    return 3


def window(q):
    # Across this range all required near counts fit the 48 places even at d=0.
    assert 792 <= q <= 900
    groups = W.forward_inputs()
    groups[2]['s'] = 20000+q
    groups[-1]['s'] = (429532+48*(891-q))/295
    assert groups[-1]['s'] < 20000
    W.certify('parameter',groups,48)
    assert 41*1700+7*max(900,q)==76000
    assert 15*1700+12*900 < 38000
    y = []
    for d in range(12,23):
        gain = q if d<16 else 900
        need = 38000-1700*d
        r = d+ceil(need/gain)
        # Independent quota calculation, taking the better of the two
        # official families. The first can include no C, the second at
        # most 12 official outsiders. Both bounds are attained.
        def best(z):
            e = min(d,z)
            return 1700*e+(z-e)*(900 if z-e<=12 else q)
        assert r==next(z for z in range(49) if best(z)>=38000)
        y.append(r)
    u, l = y[:], y[:]
    u[4] = u[5] = y[3]
    l[1], l[4], l[5] = y[2], y[6], y[6]
    assert u[4]>y[4]==y[5] and l[4]<y[4] and u[1]==y[1]
    optimum = offline(y,l)
    costs = []
    for name in ('priority','raw','hull'):
        a,b,answer = P.simulate(u,l,name,lambda i,s,t: P.response(y,i,s,t))
        assert answer==tuple(y)
        costs.append(a+b)
    first,left,hull = costs
    assert optimum<=min(costs) and left<=3*optimum and hull<=2*optimum
    center = y==[32,31,30,30,28,28,27,26,25,24,23]
    assert center == (F(1775,2)<=q<F(12500,14))
    if center:
        assert costs==[3,3,1] and optimum==1
    return dict(q=q,balance=groups[-1]['s'],r12=y[0],r13=y[1],r14=y[2],r15=y[3],
                r16=y[4],r17=y[5],r18=y[6],r19=y[7],r20=y[8],r21=y[9],r22=y[10],
                U16=u[4],U17=u[5],L13=l[1],L16=l[4],L17=l[5],minimum=optimum,
                first=first,left=left,hull=hull,center=int(center))


def parametric():
    rows = [window(F(q)) for q in range(792,901)]
    cuts = sorted({F(792),F(900)} | {F(38000-1700*d,c) for d in range(12,16)
                                      for c in range(1,49) if 792*c<38000-1700*d<900*c})
    intervals = []
    for a,b in zip(cuts,cuts[1:]):
        base = window(a)
        nxt = window((a+b)/2)
        assert all(base[k]==nxt[k] for k in base if k not in ('q','balance'))
        intervals.append(dict(begin=a,end=b,closed_right=0,
                              **{k:v for k,v in base.items() if k not in ('q','balance')}))
    right = window(F(900))
    assert all(right[k]==intervals[-1][k] for k in right if k not in ('q','balance'))
    intervals[-1]['closed_right']=1
    write('Parameter',rows)
    write('Regions',intervals)
    print('Parameter grid',len(rows),'exact regions',len(intervals),
          'Left over twice the minimum',sum(r['left']>2*r['minimum'] for r in rows))


def leak(m,k):
    # Maximum aggregate score over ALL turnover minimizers, independent
    # of the particular witness chosen in the older constructions.
    d = 2*m-1
    h = 4*m+2
    L = 4*m+1-k
    old = [F(1,L)]*L+[F(1,k+1)]*(k+1)
    alt = [F(1,L)]*(3*m-1)+[F(1+(i>k),L) for i in range(m+3,2*m)]
    alt += [F(2*m+7-k,6*L)]*6
    maxima = []
    for e in (old,alt):
        assert len(e)==h and sum(e)==2 and max(e)<F(1,4)
        loss = sorted(e)
        assert sum(loss[:4*m-d])>0
        gain = 50*(h-1-sum(loss[:h-1-d]))
        assert gain==200*m+50*(1-F(2*m+2,L))
        maxima.append(gain)
    recovered = 4*m+1-F(2*m+2)/(1-(maxima[0]-200*m)/50)
    assert recovered==k
    return dict(m=m,k=k,cap=d,turnover=h-1,near=h-1-d,original_gain=maxima[0],
                labelled_gain=maxima[1],recovered_k=recovered,
                diagnostic_plus_boundary=len({d,k-1,k}))


def protected_scale(m):
    M = 10*m*9**m
    J,N = 2*M+2*m+2,2*M+m
    total = 1+F(m*9**m,N)+F(8*M-J,4)
    base = W.reverse_inputs(M, m+2)
    # B outsiders differ only in challenger score. Collapse their scores to
    # the exact mean for the mass check. The two official vectors coincide
    # on this whole group and do not depend on k or the challenger.
    near = base[3].copy()
    near.update(count=8*M,s=28616+50*(1-total/(8*M)))
    groups = base[:3]+[near]+base[8:]
    groups[-1]['s'] = 1200-(10364-50*total/M)/776
    assert 0<groups[-1]['s']<28616
    W.certify('shifted',groups,88*M)
    return M,J,N,total,groups[-1]['s']


def shifted(m,k,M,J,N,total,common):
    H,L = 4*M+2,J-1-k
    start = 2*M-2*m
    # Prefix loss in units of 1/N on the entire range needed by the search.
    # Before L every increment is one, so only the short tail is expanded.
    assert 2*M+2<=L<N<J<8*M and J==H-start
    tail = [N+m*3**(j-2*M-2) for j in range(L+1,J+1)]
    def prefix(j):
        assert 0<=j<=J
        return j if j<=L else tail[j-L-1]
    increments = [1]+[prefix(j)-prefix(j-1) for j in range(L+1,J+1)]
    assert sorted(increments)==increments and min(increments)==1
    assert 4*max(increments)<N and prefix(J)<2*N
    assert F(prefix(J),N)+F(8*M-J,4)==total
    # Every outsider B gain is in (37.5,50), and C gains 50. Under the
    # second official witness with C, at most 2M+d moves are possible.
    # This falls short below d=2M. Under the first witness, C uses a slot
    # for each exception. Thus the best solution of size r uses d C and
    # the first r-d B. Retain Z and the earliest 8M-r scheduled firms.
    y = []
    for i in range(2*m+1):
        d = start+i
        if d==2*M:
            # First 4M C, first 4M A, Z. The second witness has 2M C.
            r,c,b,gainN = 4*M,4*M,0,4*M*N
        else:
            assert 2*M+d<4*M and 0<d<4*M
            r = next(z for z in range(4*M,H+1) if (z-4*M)*N>=prefix(z-d))
            c,b = d,r-d
            gainN = r*N-prefix(b)
            assert 0<b<=8*M and c+b==r and gainN>=4*M*N
            if i<k:
                assert b>=L+2 and gainN==H*N-(N+m*3**(2*m-i))
            else:
                assert b<=L and gainN==(H-1)*N-b
            if i:
                assert r*m>H*m-i
        assert r==H-int(i>=k)-int(i==2*m)
        # At a common cap and outcome the exact maximum total, labelled
        # prefixes and counts coincide across all thresholds. Z, A and
        # official witness selection are fixed by the same reply.
        label = (b,c,8*M-r,gainN)
        assert common.setdefault((i,r),label)==label
        y.append(r)
    # Positive prices return one endpoint, irrespective of k.
    assert ceil(H-F(k-1,m))==H-1 and y[k-1]==H and y[k]==H-1
    a,b = m+1,2*m
    cuts = []
    while a<b:
        i = (a+b)//2
        cuts.append(i)
        if y[i]==H:
            a=i+1
        else:
            b=i
    assert a==k and {k-1,k}<=set(cuts)
    # The two boundary checks propagate to the entire interval.
    assert all(y[i]==y[k-1] for i in range(k))
    assert all(y[i]==y[k] for i in range(k,2*m))
    return dict(m=m,k=k,L=L,first_cap=start,last_cap=2*M,bridge_loss=F(increments[1],N),
                end_prefix_loss=F(prefix(J),N),caps=len(y),offline=2,queries=len(cuts),
                cuts=' '.join(map(str,cuts)),max_score_checked=len(y))


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    ROOT.mkdir(exist_ok=True)
    parametric()
    old,new,summary=[],[],[]
    for m in [*range(4,32),48,64,128]:
        M,J,N,total,score = protected_scale(m)
        common = {}
        gains = set()
        worst=0
        for k in range(m+2,2*m):
            row = leak(m,k)
            gains.add(row['original_gain'])
            old.append(row)
            detail = shifted(m,k,M,J,N,total,common)
            worst=max(worst,detail['queries'])
            new.append(detail)
        assert len(gains)==m-2 and len(common)==(2*m+1)+(m-3)
        assert worst==W.tree(m-2,1,1)==(m-1).bit_length()
        summary.append(dict(m=m,M=M,firms=880*M,caps=2*m+1,thresholds=m-2,
                            old_distinct_gains=len(gains),new_cap_value_pairs=len(common),
                            checked_replies=(m-2)*(2*m+1),total_loss=total,E=score,
                            offline=2,minimax=worst,ratio=F(worst,2)))
    assert len(old)==len(new)==668 and len(summary)==31
    write('Diagnostic',old)
    write('Shifted',new)
    write('Summary',summary)
    print('Exact maximum-score disclosure:',len(old),'thresholds,',
          sum(z['checked_replies'] for z in summary),'shifted replies,',
          len(summary),'sizes, largest worst depth',summary[-1]['minimax'])


if __name__=='__main__':
    main()

