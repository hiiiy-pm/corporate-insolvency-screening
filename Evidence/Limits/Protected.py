"""Exact certificates for the protected instances of Theorems 11 and 12.

No input files or production solution routines are needed. Scores in the
input tables are millionths. Loss tests use dimensionless probability units.
Only the two official vectors are subject to the odds, separation and
uniform log-loss tests. All calculations use integers and fractions.
"""
import csv
from fractions import Fraction as Q
from functools import lru_cache
from itertools import accumulate
from math import ceil
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'protected'
M = 10**6
RHO = Q(1, 200)
ODDS = Q(21, 20)


def save(stem, rows):
    with (OUT / (stem + '.csv')).open('w', encoding='utf-8', newline='') as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)


def upper(x):
    return 21*x/(20+x)


def lower(x):
    return 20*x/(21-x)


def certify(case, groups, K):
    """Check the two ranks, their admissibility and the two possible quotas."""
    total = sum(g['count'] for g in groups)
    assert total == 10*K
    def mass(field):
        return sum(g['count']*g[field] for g in groups)
    original = mass('u')
    assert mass('s') == original
    gap = Q(original, 1000*total)
    rows = []
    for j in (1, 2):
        col = 'v'+str(j)
        assert mass(col) == original
        order = sorted(groups, key=lambda g: g[col], reverse=True)
        included = 0
        for index, g in enumerate(order):
            included += g['count']
            if included >= K:
                break
        assert included == K
        actual = order[index][col]-order[index+1][col]
        assert actual >= gap
        assert all(g['rank'+str(j)] == int(i <= index) for i,g in enumerate(order))
        worst = 1
        loss = 0
        for g in groups:
            x = Q(g['u'], M)
            y = Q(g[col], M)
            assert 0 < x < 1 and 0 < y < 1 and 0 < g['s'] < M
            ratio = y*(1-x)/(x*(1-y))
            worst = max(worst, ratio, 1/ratio)
            # If the non-event branch dominates, use its tangent bound only.
            # Otherwise upper-bound both log branches by log(z) <= z-1.
            non_event = (y-x)/(1-y)
            bound = (non_event if ratio*(1+RHO+RHO**2/2) >= 1
                     else max(non_event, x/y-1-RHO))
            loss += g['count']*bound
        assert worst <= ODDS and loss < 0
        rows.append(dict(case=case, witness=j, firms=total, slots=K, mass=original,
                         min_gap=gap, actual_gap=actual, max_odds=worst,
                         loss_upper=loss))
    u = {g['group'][0]: Q(g['u'], M) for g in groups}
    assert upper(u['E']) < lower(u['C'])  # E cannot enter an official list.
    if 'Z' in u:
        assert lower(u['Z']) > upper(u['A'])
        assert upper(u['C']) < lower(u['A'])+gap/M
        # Every official list contains Z. Any one containing C retains all A.
    else:
        # Tangent minorants for the loss after subtracting nu times net mass.
        # One omission from A already forces a positive uniform loss.
        nu = Q(1029, 1000)
        floor = 0
        for g in groups:
            x = Q(g['u'], M)
            slope = 1/(1-x)-nu
            floor += g['count']*slope*(-RHO*x if slope>=0 else upper(x)-x)
        omitted = (1/u['A']+nu)*(u['A']-upper(u['C'])+gap/M)-RHO
        assert floor < 0 and omitted+floor > 0
    return rows


def group(case, name, count, u, s, v1, v2, rank1, rank2):
    return dict(case=case,group=name,count=count,u=u,s=s,v1=v1,v2=v2,
                rank1=rank1,rank2=rank2)


def forward_inputs():
    f = 'forward'
    return [group(f,'A',36,30000,20000,29855,29855,0,1),
            group(f,'B_in',12,29660,20000,29517,29517,0,0),
            group(f,'B_out',48,29660,20891,29864,29517,1,0),
            group(f,'C_first',12,28300,20900,28200,29526,0,1),
            group(f,'C_other',36,28300,20900,28200,28200,0,0),
            group(f,'E_rich',41,200,21700,200+Q(324,56),208,0,0),
            group(f,'E_rest',295,200,Q(429532,295),200+Q(324,56),208,0,0)]


def forward():
    # No official C: at most d entrants from C and E together. B is next best.
    # With official C: all 36 A retained; at most 12+d entrants, at most d E.
    # Below 16 even 15 E and 12 C fail. At and above 16 the best score
    # with d exceptions from E and C otherwise is attained by witness 2.
    best = 41*1700 + 7*900
    assert best == 76000 and 15*1700+12*900 < best//2
    records = []
    for d in range(24):
        def gain(turnover, c_official):
            exceptions = min(d,turnover)
            return 1700*exceptions + (turnover-exceptions)*(900 if c_official else 891)
        without = next(i for i in range(49) if 2*gain(i,False)>=best)
        with_c = next((i for i in range(13+d) if 2*gain(i,True)>=best),None)
        assert (with_c is None) == (d<16)
        r = without if with_c is None else min(with_c, without)
        assert r >= d and (d<16 or r-d<=12)
        # Independent enumeration of all improving entrant compositions.
        minimum = min(b+c+h for h in range(d+1) for c in range(49-h)
                      for b in range(49-h-c) if 2*(891*b+900*c+1700*h)>=best
                      and (h+c<=d or b+c+h<=12+d))
        # The relaxed union lower bound is attained by a B-only or C-only repair.
        assert minimum == r
        records.append(dict(d=d,without_C=without,with_C_bound=with_c,r=r,
                            B=max(0,r-d) if d<16 else 0,C=0 if d<16 else r-d,
                            E=d,gain=gain(r,d>=16),U=30 if d in (16,17) else r,
                            L=r-int(d in (13,16,17)),window=int(12<=d<=22)))
    q = records[12:23]
    y,u,l = ([row[z] for row in q] for z in ('r','U','L'))
    assert [v-23 for v in y] == [9,8,7,7,5,5,4,3,2,1,0]
    assert u[4]==u[5]==y[3] and l[1]==y[2] and l[4]==l[5]==y[6]
    return records, traces(y,u,l)


def traces(y, initial, lower_bounds):
    """Standalone rational replay, enumerating every chord and every price line."""
    n = len(y)
    def interval(v,i):
        lo = max([Q(0)]+[Q(v[i]-1-v[j],j-i) for j in range(i+1,n)])
        hi = min(Q(v[j]-v[i]+1,i-j) for j in range(i))
        return lo,hi

    def choose(u,l,policy):
        opened = [i for i in range(n) if l[i]<u[i]]
        if policy=='minimum':
            return 4,Q(11,12)  # One missing list. One reply is sufficient.
        cells = {i:interval(u,i) for i in opened}
        valid = {i:x for i,x in cells.items() if x[0]<x[1]}
        for i in (opened if policy=='direct' else opened[:1]):
            if i not in valid:
                return i,None
        if policy in ('direct','priority'):
            i = min(valid,key=lambda h:(valid[h][1],h))
            b = valid[i][1]
            return i,(b+max(a for a,_ in valid.values() if a<b))/2
        if policy=='hull':
            v = [min([u[i]] + [ceil(Q((j-i)*u[h]+(i-h)*u[j],j-h))
                     for h in range(i) for j in range(i+1,n)]) for i in range(n)]
            valid = {i:interval(v,i) for i in opened if l[i]<v[i]}
        i = max(valid,key=lambda h:(valid[h][0],-h))
        return i,valid[i][0]+Q(1,n*n)

    out = []
    for policy,wanted in [('minimum',1),('direct',2),('priority',3),('raw',3),('hull',1)]:
        u,l = initial[:],lower_bounds[:]
        for step in range(1,wanted+1):
            assert u!=l
            i,t = choose(u,l,policy)
            if t is None:
                j = i
                l[i] = y[i]
            else:
                p,j = min((x+t*k,k) for k,x in enumerate(y))
                l = [max(x,ceil(p-t*k)) for k,x in enumerate(l)]
            u[j] = y[j]
            u = list(accumulate(u,min))
            assert all(a<=b<=c for a,b,c in zip(l,y,u))
            out.append(dict(policy=policy,step=step,anchor=i+12,
                            kind='point' if t is None else 'price',price=t,
                            returned=j+12,value=y[j],remaining=sum(a<b for a,b in zip(l,u)),
                            proof13=l[1],proof16=l[4],proof17=l[5]))
        assert u==l==y
    assert out[-1]['price']==Q(611,726) and out[-1]['returned']==16
    assert out[-4]['price']==Q(856,1089) and out[-4]['returned']==22
    return out



def reverse_inputs(m,k):
    f = 'reverse'
    L = 4*m+1-k
    def near(tag,n,e):
        return group(f,'B_'+tag,n,27850,28616+50*(1-e),29190,27850,1,0)
    return [group(f,'Z',80*m,900000,900000,899560,899560,1,1),
            group(f,'A',6*m,30000,28616,29090,30000,0,1),
            group(f,'B_in',2*m,27850,28616,27850,27850,0,0),
            near('basic',3*m-1,Q(1,L)),near('special_low_loss',k-m-2,Q(1,L)),
            near('special_high_loss',2*m-1-k,Q(2,L)),
            near('padding',6,Q(2*m+7-k,6*L)),near('other',4*m-2,Q(1,4)),
            group(f,'C_first',2*m,27340,28666,27340,28660,0,1),
            group(f,'C_other',6*m,27340,28666,27340,27340,0,0),
            group(f,'E',776*m,1200,1200-(10314-Q(75,m))/776,
                  1200+Q(29940,776),1200+Q(32560,776),0,0)]


@lru_cache(None)
def tree(n,left,right):
    """Worst number of point replies, including compulsory exterior checks.

    left and right flag an uncut exterior gap. Any redundant test can be
    postponed to the leaf needing it. Prices cannot cut an interior gap.
    """
    if n==1:
        return left+right
    return 1+min(max(tree(i,left,0),tree(n-i,0,right)) for i in range(1,n))


def hidden(m,k):
    """A chosen witness for each point. Secondary score maximization is absent."""
    L = 4*m+1-k
    A = 4*m+2
    groups = reverse_inputs(m,k)
    # S34's two feasible vectors are unchanged at every scale and threshold.
    assert sum(g['count']*(g['s']-g['u']) for g in groups)==0
    assert 0 < groups[-1]['s'] < 28616
    # Integer units of 1/(12L). Basic, special (ordered by h), padding, other.
    e = [12]*(3*m-1) + [12 if h<=k else 24 for h in range(m+3,2*m)]
    e += [2*(2*m+7-k)]*6 + [3*L]*(4*m-2)
    assert len(e)==8*m and min(e)==12 and sum(e[:A])==24*L
    assert max(e[:A])<min(e[A:]) and sum(e)==(12*m+18)*L
    assert [g['s'] for g in groups[3:8] for _ in range(g['count'])] == [
        28616+50*(1-Q(x,12*L)) for x in e]
    loss = [0]+list(accumulate(sorted(e)))
    special = [0]+list(accumulate(e[3*m-1:4*m-4]))
    # Z is mandatory for official lists; putting Z back into an assignment
    # cannot reduce its score or increase its number of moves or exceptions.
    # Outside Z, 8m C firms maximize total gain, giving 4m as the half target
    # in units of 50. If any C is official then at d<2m fewer than 4m moves
    # are available. Otherwise at most d C can enter the assignment.
    y = []
    for d in range(2*m):
        # Best near score from sorted losses; verify the first feasible r.
        r = next(j for j in range(4*m,A+1) if (j-4*m)*12*L>=loss[j-d])
        assert r == A-int(d>=k)
        assert (A-r)*m<d or d==0  # strict separation above the price chord
        y.append(r)
        if d>=k:
            # Take d C, the following basic prefix and special labels
            # b_{m+3},...,b_d. This identity depends on d only, as does
            # the score. Earlier high replies always use the first A B labels.
            h = d-m-2
            basic = 3*m-1-2*h
            assert basic+h+d == r and 0<=basic<=3*m-1
            assert 12*basic+special[h] == 12*L
    y.append(4*m)
    # Prices never return an interior position. The best rounded chord at
    # k-1 cannot prove its high value; cap k requires its own low list.
    assert ceil(A-Q(k-1,m))==A-1
    def replay(cuts):
        hi = [A]*(2*m)+[4*m]
        lo = [A]+[A-1]*(2*m-1)+[4*m]
        for j in cuts:
            hi[j] = lo[j] = y[j]
            hi = list(accumulate(hi,min))
            lo = list(reversed(list(accumulate(reversed(lo),max))))
        return hi,lo
    assert replay([k-1,k])==(y,y)
    for j in [k-1,k]:
        assert replay([j])!=(y,y)
    # Add two dummy thresholds to force the two boundary checks, even at
    # either extreme of the actual threshold set.
    lo,hi = m+1,2*m
    cuts = []
    while lo<hi:
        j = (lo+hi)//2
        cuts.append(j)
        if y[j]==A:
            lo = j+1
        else:
            hi = j
    assert lo==k and {k-1,k}<=set(cuts) and replay(cuts)==(y,y)
    return dict(m=m,k=k,L=L,labels_high=A,thresholds=m-2,offline=2,queries=len(cuts),
                low_witnesses=2*m-k,prices_at_endpoints=1,cuts=' '.join(map(str,cuts)))


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    OUT.mkdir(exist_ok=True)
    # Record one scale and threshold for each profile. All other cases are
    # generated by reverse_inputs. Its official vectors scale linearly.
    f,g = forward_inputs(),reverse_inputs(8,12)
    save('Profiles',f+g)
    save('Checks',certify('forward',f,48)+certify('reverse',g,704))
    front,path = forward()
    save('Separation',front)
    save('Traces',path)
    raw,summary = [],[]
    for m in [*range(4,32),48,64,128]:
        costs = []
        for k in range(m+2,2*m):
            row = hidden(m,k)
            raw.append(row)
            costs.append(row['queries'])
        optimum = tree(m-2,1,1)
        assert max(costs)==optimum==(m-1).bit_length()
        summary.append(dict(m=m,firms=880*m,caps=2*m+1,thresholds=m-2,
                            offline=2,bits=(m-3).bit_length(),bisection_worst=max(costs),
                            bisection_min=min(costs),ratio=Q(optimum,2),minimax=optimum))
    assert len(raw)==668 and len(summary)==31
    save('Hidden',raw)
    save('Summary',summary)
    print('Protected separation verified. Reverse thresholds:',len(raw),
          'sizes:',len(summary),'largest:',summary[-1])


if __name__=='__main__':
    main()

