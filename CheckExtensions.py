"""Stand-alone numerical cross-checks for Online Appendix S39 (standard library).

Run python CheckExtensions.py from the extracted package, without -O.
The only inputs used to recompute candidate performance are released curves
and their support flags. No analysis or simulation module is imported.
"""
from bisect import bisect_left
from collections import defaultdict, Counter
from fractions import Fraction as F
from math import ceil, gcd
from pathlib import Path
import csv

root = Path(__file__).resolve().parent / 'Evidence'
lim = root / 'Limits'


def data(f):
    with f.open(encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def budgets():
    curves = defaultdict(list)
    for row in data(root/'Release/tables/Curves.csv'):
        a = curves[row['pop'],row['key']]
        assert len(a) == int(row['j'])
        a.append((int(row['moves']),int(row['supported'])))
    assert len(curves)==198
    audit = defaultdict(Counter)
    for (pop,key), a in curves.items():
        y = [j[0] for j in a]
        P = [j for j,z in enumerate(a) if z[1]]
        n = len(a)
        D = y[-1]-n+1
        bounds = [D+i-y[i] for i in range(n)]
        assert P[0] == 0 and P[-1] == n-1
        for rate in (0,1000):
            s = audit[pop,rate]
            g = gcd(300+rate,190)
            cost = [(j*(300+rate)+190*v,j) for j,v in enumerate(y)]
            _,j0 = min(cost[i] for i in P)
            for b in range(y[0]-D):
                x = bisect_left(bounds,-b)
                nxt = min(n-1,x+1)
                h = bisect_left(P,x)
                c = P[h]
                # Enumerate the entire feasible suffix, including skipped points.
                exact = min(cost[x:])
                assert sum(v==exact[0] for v,_ in cost[x:])==1
                v = {j0} if j0>=x else {x,nxt,c}
                assert min(cost[j] for j in v)==exact
                s.update(cases=1, terms=len(v))
                gap = min(cost[j] for j in {x,nxt,j0} if j>=x)[0]-exact[0]
                s.update(misses=int(gap>0),loss=gap)
                if j0>=x or c<=x+2:
                    continue
                # Interpolate both endpoint objectives directly in lattice units.
                i = P[h-1]
                for t in range(x+2,min(c,x+190//g)):
                    val = F((c-t)*cost[i][0]+(t-i)*cost[c][0],(c-i)*g)
                    bound = ceil(val)*g
                    assert bound <= cost[t][0]
                    if (bound,t)>=exact:
                        break
                    s.update(lex_extra=1, lex_unresolved=int(t==x+2))
                    if bound < exact[0]:
                        s.update(value_extra=1, value_unresolved=int(t==x+2))
    for z in data(lim/'compact/Bounds.csv'):
        c = audit[z['pop'],int(z['lambda_pence'])]
        for k in ['cases','lex_unresolved','lex_extra','value_unresolved','value_extra']:
            assert int(z[k])==c[k]
    total = sum(audit.values(),Counter())
    assert total==dict(cases=178104, terms=360810, misses=212, loss=9690,
                       value_unresolved=171,value_extra=211,lex_unresolved=283,lex_extra=487)
    print('Checked against all cost suffixes:',dict(total))


def realizable():
    """Realize every unit threshold in guard/Family using the two grades.

    Scale gains by s so each increment is integral. Enumerate counts of low
    entrants for the least feasible number of moves at every cap. Fixed
    upper-bound lists and the responses can match across hidden thresholds.
    """
    used=set()
    for z in data(lim/'guard/Family.csv'):
        m,s,alpha = (int(z[k]) for k in ('m','first_low','alpha'))
        R = m+1
        assert 1<=s<=R
        assert int(z['ideal'])==min(m,s,alpha)
        if (m,s) in used:
            continue
        used.add((m,s))
        K = 2*R+1
        # Weight 2 on all firms, 1 extra for each of K high outsiders,
        # and 1 extra on R low outsiders plus a total unit bonus.
        denom = 20*K+K+R+1
        assert (3*s+1)*10*K < 2*s*denom
        assert K+1==2*(R+1)
        assert K*(19994+19982+8*10003)==120000*K
        assert 19994-19982==12
        for d in range(R+1):
            # For q special low-grade entrants the maximum gain in r moves
            # (scaled by s) is r*s+min(q,s). Use high outsiders to fill.
            r = min(max(q,ceil(F((R+1)*s-min(q,s),s))) for q in range(d+1))
            assert r == R+int(d<s)
            q = d if d>=s else 0
            assert q<=r<=K and r*s+min(q,s)==(R+1)*s
    print('Checked',len(used),'distinct graded threshold instances.')
    for a in range(2,101):
        # Outside a unit block: the coverage rule buys a price even though
        # point 1 and list inheritance suffice. No local shortcut activates.
        m=2*a+2
        t=F(2,m+1)
        P=min(2,(m+1)*t)
        assert sum(P>1+t*i for i in range(1,m+1))>a


def certified():
    # Replay all responses in the separating example with direct rational
    # minimization. Build the current surrogate by checking every chord.
    g = [x for x in data(lim/'selectors/Examples.csv') if x['case']=='no_hull']
    y,u,l = ([int(x[k]) for x in g] for k in ('r','U','L'))
    n=len(y)
    for i in range(n):
        low=min([u[i]]+[ceil(F((b-i)*u[a]+(i-a)*u[b],b-a))
                  for a in range(i) for b in range(i+1,n)])
        assert low==int(g[i]['W'])
    for rule in ('minimum','raw','priority','hull'):
        ub,lb = u.copy(),l.copy()
        rows=[x for x in data(lim/'selectors/Traces.csv')
              if x['case']=='no_hull' and x['policy']==rule]
        for z in rows:
            assert ub!=lb
            j=int(z['returned'])
            if z['price']:
                t=F(z['price'])
                p,d=min((y[i]+i*t,i) for i in range(n))
                assert d==j
                lb=[max(v,ceil(p-i*t)) for i,v in enumerate(lb)]
            else:
                lb[j]=y[j]
            for i in range(j,n):
                ub[i]=min(ub[i],y[j])
        assert ub==lb==y
        assert len(rows)==(3 if rule in ('raw','priority') else 1)
    # Aggregate the local comparisons independently of group summaries.
    for q in data(lim/'selectors/Positions.csv'):
        z=[r for r in data(lim/'selectors/Windows.csv') if r['position']==q['position']]
        assert len(z)==594
        for name in ('minimum','direct','priority','raw','hull'):
            assert sum(int(x[name]) for x in z)==int(q[name])
    # The same integer charge and block length must give the same policy.
    d=defaultdict(list)
    for z in data(lim/'guard/Family.csv'):
        d[int(z['m']),int(z['alpha'])].append(F(int(z['minimax']),int(z['ideal'])))
    for (m,a),vals in d.items():
        assert len(vals)==m+1
        ratio=min([F(m,a)]+[max(1+F(j,a),1+F(int(j<a-1),j)) for j in range(1,a)])
        assert max(vals)==(1 if m<=a or a==1 else ratio)
    assert max(map(max,d.values()))==F(5,3)
    print('Checked example traces, window totals and all block ratios.')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions.')
    budgets()
    realizable()
    certified()
