"""Transfer of budget-search guarantees to new scores and a firm-disjoint intake.

Run python -B Limits/Transfer.py from Evidence. All decisions use grouped grades,
aggregate risk totals and past-only rolling fits. No contemporaneous
outcomes enter any score update or decision. The earlier decision fields are
used for validation only.
"""
from pathlib import Path
from bisect import bisect_left
from collections import Counter
import sys
import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
inputs = here.parent / "Decision"
out = here / "transfer"
sys.path.insert(0, str(inputs))
from Model import Prefix, hull, records, read_csv, save
from Forecast import scoring, profile
models = ("grade", "offset", "slope", "proxy30", "joint30")


def fit_probe(p, g, D, H, b, start):
    """Execute both membership tests when possible. No access to the optimum."""
    u = start
    for _ in range(2):
        d = D + u - 1
        if d < D or not p.crosses(d, min(H, d+b), g):
            break
        u -= 1
    return u


def compare(p, g, D, H, b, y, h, rule):
    # The same complete price menu is supplied under both move ceilings.
    # Drop infeasible assignments, keeping the additional approval index j
    # relative to each scoring rule's own D. Bills exclude the common 300*D.
    if H < y[-1]:
        assert not p.crosses(p.K, H, g)
        return dict(rule=rule, H=H, feasible=0, X='', A='', P2='', gap='', residual='',
                    x_pence='', a_pence='', saved_pence='')
    feasible = [(j, v) for j, v in enumerate(y) if v <= min(H, D+j+b)]
    menu = [(max(j, y[j]-D-b), y[j]) for j in h if y[j] <= H]
    X, A = feasible[0][0], min(menu)[0]
    assert X <= A and p.crosses(D+X, min(H, D+X+b), g)
    assert not X or not p.crosses(D+X-1, min(H, D+X-1+b), g)
    P2 = fit_probe(p, g, D, H, b, A)
    assert P2 == max(A-2, X)
    if P2 > X:
        # Exactly the approval ceilings where the tested plan is too expensive.
        assert all(p.crosses(D+q, min(H, D+q+b), g) for q in range(X,P2))
    xcost = min(300*j + 190*v for j, v in feasible)
    acost = min(300*j + 190*v for j, v in menu)
    assert acost >= xcost
    return dict(rule=rule, H=H, feasible=1, X=X, A=A, P2=P2, gap=A-X,
                residual=P2-X, x_pence=xcost, a_pence=acost, saved_pence=acost-xcost)


def capacities(p, g, D, H, y, h, info, grid):
    """Check the critical-capacity prediction against all binding capacities."""
    edges = []
    for a, c in zip(h, h[1:]):
        w, m = c-a, y[a]-y[c]
        k = m*w//(m+w)
        B = y[a]-D-c
        assert B >= 0 and y[c-k] <= D+c-k+B < y[c-k-1]+1
        assert all(y[i] == y[a]-m*(i-a)//w for i in range(a,c))
        edges.append((k, B, a, c))
    depth, critical, a, c = max(edges, default=(0,0,0,0))
    # Integer enumeration, by direct inversion of the recorded turnover values.
    req = [D+j-v for j,v in enumerate(y)]
    priced = [req[j] for j in h]
    counts = Counter()
    near_misses = band = band_misses = ''
    if info['model'] == 'grade':
        def failed(b):
            x = bisect_left(req, -b)
            t = bisect_left(priced, -b)
            A = min(h[t], y[h[t-1]]-D-b) if t else 0
            return int(fit_probe(p, g, D, H, b, A) > x)
        near = [(H-D)*i//100 for i in range(85,96)]
        near_misses = sum(map(failed,near))
        band = near[-1]-near[0]+1
        band_misses = sum(map(failed,range(near[0],near[-1]+1)))
    for b in range(y[0]-D):
        x = bisect_left(req,-b)
        t = bisect_left(priced,-b)
        A = min(h[t], y[h[t-1]]-D-b)
        assert x > 0 and t > 0 and x <= A
        counts[A-x] += 1
        if info['pop'] == 'vintage' and info['model'] == 'grade':
            assert A == min(max(j,y[j]-D-b) for j in h)
            assert x == p.solve(D, H, b, g)
            P2 = fit_probe(p, g, D, H, b, A)
            assert P2 == max(A-2, x)
            grid.append(dict(**info, b=b, A=A, P2=P2, X=x, residual=P2-x))
    assert depth == max(counts, default=0)
    return dict(**info, D=D, depth=depth, critical_b=critical, a=a, c=c, ya=y[a], yc=y[c],
                grid=sum(counts.values()), misses=sum(n for i,n in counts.items() if i>2),
                residual=sum(max(0,i-2)*n for i,n in counts.items()),
                pct_misses=near_misses, band=band, band_misses=band_misses)


def main():
    pop = pd.read_csv(inputs/'Linked.csv', dtype={'screen':str}).set_index('screen')
    coef = pd.read_csv(inputs/'Roll.csv').set_index('stamp')
    check = pd.read_csv(inputs/'ForecastChecks.csv', dtype={'key':str}).set_index(['key','model'])
    base = {r['key']:r for r in read_csv(here.parent/'Release/tables/Cases.csv')}
    grid, depths, decisions, archive, summary = [], [], [], [], []
    for key, meta, items in records():
        u = pop.loc[key]
        b, H = int(meta['b']), int(meta['limit'])
        old = np.array([v for _,v,_ in items])
        freq = np.array([n for _,_,n in items])
        prob = old * u.expected_u / np.dot(old, freq)
        mature = u.stamp in coef.index
        if mature:
            r = coef.loc[u.stamp]
            assert pd.Timestamp(r['last']) + pd.DateOffset(months=8) < pd.Timestamp(u.stamp)
        for model in (models if mature else ('grade',)):
            s = old if model == 'grade' else profile(scoring(prob, r, model))
            # Score ties are allowed, reversals are not.
            assert np.all(np.diff(s[np.argsort(old)]) >= 0)
            z = Prefix([(i, int(v), n) for (i,_,n),v in zip(items,s)])
            g = z.target()
            D,R,M = z.limits(g)
            y = z.curve(D,R,M,g)
            h = hull(y)[0]
            info = dict(pop=u['pop'], key=key, model=model)
            depths.append(capacities(z,g,D,H,y,h,info,grid))
            loose = compare(z,g,D,z.K,b,y,h,'K')
            limited = compare(z,g,D,H,b,y,h,'original')
            if M <= H:
                assert dict(limited,rule='K',H=z.K) == loose
            if model == 'grade':
                assert (D,M,H,b,loose['X'],loose['A']) == tuple(
                    int(base[key][n]) for n in ('D','M','H','b','exact','amended'))
            if not mature:
                continue
            ref = check.loc[key,model]
            assert (D,R,M,loose['X']) == tuple(int(ref[n]) for n in ('D','R','M','extra'))
            for ans in (loose,limited):
                decisions.append(dict(**info,date=u.stamp,last=r['last'],K=z.K,D=D,R=R,M=M,b=b,
                                      above_H=int(M>H),**ans))
            if key=='A2016' and model in ('grade','offset'):
                assert len(set(s)) == len(set(old))
                for j,v in enumerate(y):
                    archive.append(dict(**info, j=j,moves=v,revisions=v-D-j,
                                        supported=int(j in h), b=b))
    assert len(depths) == 198+4*194 and len(decisions) == 194*5*2
    assert len(grid)==3297 and sum(e['residual']>0 for e in grid)==655
    assert {e['key'] for e in grid if e['residual']} == {'C_6'}
    assert sum(e['residual'] for e in grid)==3206
    safe = {(r['key'],r['model']):r['depth']<=2 for r in depths}
    for group in ('history','vintage'):
        subset = [v for v in depths if v['pop']==group and v['model']=='grade']
        result = (sum(z['grid'] for z in subset), sum(z['misses'] for z in subset),
                  sum(z['residual'] for z in subset), max(z['depth'] for z in subset))
        assert result == ((85755,4153,10380,15) if group=='history' else (3297,655,3206,25))
        print(group, result, '85-95% misses:', sum(r['pct_misses'] for r in subset),
              'all integer b in that band:',sum(r['band_misses'] for r in subset),
              'of',sum(r['band'] for r in subset))
        assert sum(r['pct_misses'] for r in subset) == (4 if group=='history' else 0)
        graded = {r['key'] for r in subset if (r['key'], 'offset') in safe}
        robust = {key for key in graded if all(safe[key,m] for m in models)}
        assert len(robust) == (105 if group=='history' else 12)
        print('Two steps suffice over all capacities and scores:',len(robust),'of',len(graded))
        for model in models:
            lost = sum(safe[k,'grade'] and not safe[k,model] for k in graded)
            gained = sum(not safe[k,'grade'] and safe[k,model] for k in graded)
            coverage = sum(safe[k,model] for k in graded)
            if group=='history' and model=='offset':
                assert (lost,gained,coverage)==(5,5,117)
            for rule in ('K','original'):
                rows = [x for x in decisions if (x['pop'],x['model'],x['rule'])==(group,model,rule)]
                f = [v for v in rows if v['feasible']]
                totals = {k:sum(v[k] for v in f) for k in ('A','X','P2','gap','residual','saved_pence')}
                summary.append(dict(pop=group,model=model,rule=rule,N=len(rows),feasible=len(f),
                                    above_H=sum(v['above_H'] for v in rows),
                                    missed=sum(v['residual']>0 for v in f), **totals,
                                    K_guaranteed=coverage,K_lost=lost,K_gained=gained))
    assert all(v['saved_pence']==0 for v in summary)
    failures = [r for r in decisions if r['residual']]
    assert len(failures) == 2
    for r in failures:
        assert (r['key'],r['model'],r['b'],r['A'],r['P2'],r['X']) == ('A2016','offset',1127,23,21,20)
    assert [(r['j'],r['moves']) for r in archive if r['model']=='offset'
            and r['supported'] and 18<=r['j']<=23] == [(18,1622),(23,1609)]
    print(pd.DataFrame(summary).to_string(index=False))
    out.mkdir(exist_ok=True)
    for name, rows in [('Calibrations',decisions),('Summary',summary),('Depth',depths),
                       ('IntakeGrid',grid),('Archive',archive)]:
        save(out/(name+'.csv'),rows)


if __name__ == '__main__':
    main()

