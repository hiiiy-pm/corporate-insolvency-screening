"""Deadline comparisons using the grouped historical records in this package.

Run python -B Limits/Decisions.py from Evidence. Requires Python 3.12, no network.
Writes only to Limits/decisions. All monetary quantities are in pence unless marked.
'Exact' denotes Reselect. Prior and Joint are hypothetical overlapping scenarios.
"""
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path
import csv

root = Path(__file__).resolve().parent
out = root / 'decisions'
out.mkdir(exist_ok=True)
tables = root.parent / 'Release' / 'tables'
comparison = root.parent / 'Comparisons' / 'Data'
orders = ('input', 'tie', 'fine')


def read(stem, source=tables, history=True):
    with (source / (stem + '.csv')).open(encoding='utf-8-sig', newline='') as fp:
        return [v for v in csv.DictReader(fp) if not history or v['pop'] == 'history']


def save(name, rows):
    with (out / (name + '.csv')).open('w', encoding='utf-8', newline='') as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def total(rows, name):
    return sum(row[name] for row in rows)


case = {v['key']: v for v in read('Cases')}
policy, cost, outcome = {}, {}, {}
for z in read('Policies', comparison):
    k, r = z['key'], z['rule']
    e, m, s = [int(z[x]) for x in ('extra', 'moves', 'revisions')]
    assert s == m - int(z['D']) - e
    assert int(z['b']) == int(case[k]['b'])
    cost[k, r] = 300 * e + 190 * m
    policy[k, r] = (e, m, s)
for z in read('Outcomes', comparison):
    outcome[z['key'], z['rule'], z['ordering']] = int(z['warnings'])
rules = sorted(set(r for k, r in policy))
assert len(case) == 184 and len(rules) == 6
assert len(policy) == 184*6 and len(outcome) == 184*6*3
for z in read('Resources', history=False):
    r = z['rule']
    assert sum(cost[k, r] for k in case) == int(z['pence'])
    assert sum(outcome[k, r, 'input'] for k in case) == int(z['warnings'])


def differences():
    rows = []
    for k, z in sorted(case.items(), key=lambda x: (x[1]['date'], x[1]['cohort'])):
        a, x = policy[k, 'Amended'], policy[k, 'Exact']
        de, dm, dr = [j-i for i, j in zip(a, x)]
        p = cost[k, 'Exact'] - cost[k, 'Amended']
        dif = {u: outcome[k, 'Exact', u]-outcome[k, 'Amended', u] for u in orders}
        assert (x[0], a[0], dm, dr, dif['input']) == tuple(int(z[j]) for j in
                ['exact', 'amended', 'added_moves', 'added_revisions', 'warning_diff'])
        assert de <= 0 and dr == dm-de and p == 300*de + 190*dm
        if (de, dm, dr) != (0, 0, 0) or any(dif.values()):
            rows.append(dict(key=k, date=z['date'], cohort=z['cohort'],
                             delta_extra=de, delta_moves=dm, delta_revisions=dr,
                             delta_pence=p, **{'delta_'+u: v for u, v in dif.items()}))
    save('RowsS65', rows)
    six = [v for v in rows if v['delta_extra'] < 0]
    assert [v['key'] for v in rows if v['delta_extra'] == 0] == ['RA2026']
    assert {v['key'] for v in six} == {v['key'] for v in read('Six')}
    labels = ['delta_extra','delta_moves','delta_revisions','delta_input','delta_pence']
    assert [total(six, name) for name in labels] == [-8, 42, 50, 1, 5580]
    assert [total(rows, name) for name in labels] == [-8, 41, 49, 1, 5390]

    assert sum(policy[v['key'], 'Exact'][0] for v in six) == 84
    assert sum(policy[v['key'], 'Amended'][0] for v in six) == 92


# Intersect all pairwise half-lines, retaining ties at a single value if present.
def envelope(keys, u):
    vals = {r: (sum(cost[k, r] for k in keys), sum(outcome[k, r, u] for k in keys))
            for r in rules}
    states = []
    for r, (c, w) in vals.items():
        lo, hi = F(0), None
        for alt_c, alt_w in vals.values():
            if w == alt_w:
                if c > alt_c:
                    hi = F(-1)
                    break
            elif w > alt_w:
                lo = max(lo, F(c-alt_c, w-alt_w))
            else:
                bound = F(c-alt_c, w-alt_w)
                hi = bound if hi is None else min(bound, hi)
        if hi is None or hi >= lo:
            for v in (lo, hi if hi is not None else lo+1):
                assert c-v*w == min(a-v*b for a, b in vals.values())
            states.append(dict(order=u, rule=r, pence=c, warnings=w, from_GBP=float(lo/100),
                               to_GBP=float(hi/100) if hi is not None else ''))
    return sorted(states, key=lambda q: q['from_GBP'])


def omissions():
    tests, summary = [], []
    for kind in ('all', 'date', 'cohort', 'key'):
        groups = ['none'] if kind == 'all' else sorted({z[kind] for z in case.values()})
        for u in orders:
            lost = []
            for skip in groups:
                keys = [k for k, z in case.items() if kind == 'all' or z[kind] != skip]
                states = envelope(keys, u)
                tests.extend(dict(omit=skip, kind=kind, **s) for s in states)
                if 'Exact' not in {s['rule'] for s in states}:
                    lost.append(skip)
            summary.append(dict(kind=kind, order=u, total=len(groups), exclusions=len(lost)))
            if u == 'fine':
                assert lost == groups
            if u != 'fine' and kind != 'all':
                assert lost == [{'date':'2019-04-10','cohort':'Archive','key':'A2019'}[kind]]
    save('LossEnvelope', tests)
    save('Omissions', summary)


# Reconstruct supported indices, keeping every collinear index. At t>=0,
# a supplemented plan uses its smallest feasible number of approvals.
def lower_hull(coords, keep_ties):
    ans = []
    for j, v in sorted(coords):
        if ans and (ans[-1][1] < v or (not keep_ties and ans[-1][1] == v)):
            continue
        while len(ans) > 1:
            (a, l), (b, r) = ans[-2:]
            cross = (l-r)*(j-b) - (r-v)*(b-a)
            if cross > 0 or (keep_ties and cross == 0):
                break
            ans.pop()
        ans.append((j, v))
    return ans


Y, P = defaultdict(list), defaultdict(list)
for z in read('Curves'):
    k, j = z['key'], int(z['j'])
    assert j == len(Y[k])
    Y[k].append(int(z['moves']))
    if int(z['supported']):
        P[k].append(j)
for k, y in Y.items():
    assert [j for j, v in lower_hull(enumerate(y), True)] == P[k]
    assert y[0] <= int(case[k]['H']) and y[-1] == len(y)-1 + int(case[k]['D'])


def price_curve():
    def kinks(points):
        jumps = Counter()
        for (x, y), (i, j) in zip(points, points[1:]):
            assert i > x and y > j
            jumps[F(y-j, i-x)] += i-x
        return jumps

    def price(points, t):
        return min(t*x+y for x, y in points)

    step, pairs, curve = [], {}, Counter()
    for k, z in case.items():
        D, b = int(z['D']), int(z['b'])
        y = Y[k]
        xh = lower_hull([(i, v) for i, v in enumerate(y) if v-D-i <= b], False)
        ah = lower_hull([(max(i, y[i]-D-b), y[i]) for i in P[k]], False)
        assert price(ah, 0) == price(xh, 0)
        cx, ca = kinks(xh), kinks(ah)
        pairs[k] = xh, ah
        for f in sorted(set(cx)|set(ca)):
            if cx[f] != ca[f]:
                step.append(dict(key=k, lambda_ratio=str(f), slope_change=cx[f]-ca[f]))
                curve[f] += cx[f]-ca[f]
    assert {l:v for l,v in curve.items() if v} == {2:2, F(5,2):4, 3:-1, 5:3, 7:-2, F(29,2):2}
    save('CostKinks', step)

    def hinge(t):
        return sum(v*max(F(0), t-l) for l, v in curve.items())

    amounts = []
    for u in [F(0),F(1,2),F(1),F(30,19),F(2),F(5,2),F(3),F(5),F(41,8),F(7),F(10),F(29,2),F(100)]:
        s = [price(a,u)-price(x,u) for x, a in pairs.values()]
        assert min(s) >= 0 and sum(s) == hinge(u)
        amounts.append(dict(price=str(u), value=float(sum(s)), strict=sum(v > 0 for v in s)))
    save('PriceSweep', amounts)
    for z in read('Costs', comparison):
        a, b, c = map(int,(z['approval'],z['move'],z['revision']))
        assert a >= c and hinge(F(a-c,b+c))*(b+c) == int(z['support_delta'])


def cost_match():
    # Exact prefix minima with ties favouring fewer exceptions. The endpoint
    # extension offers one additional assignment, chosen at U=min(q,J).
    grid, summary = [], []
    by_q = defaultdict(list)
    for k, z in case.items():
        D, b = int(z['D']), int(z['b'])
        y = Y[k]
        J = len(y)-1
        f = [300*j + 190*v for j, v in enumerate(y)]
        x = next(j for j in range(J+1) if y[j]-D-j <= b)
        assert x == int(z['exact'])
        event = defaultdict(list)
        for j in P[k]:
            i = max(j, y[j]-D-b)
            if i <= J:
                event[i].append((300*i + 190*y[j], i))
        assert min(event) == int(z['amended'])
        best, restricted = None, None
        for q in range(x, J+1):
            best = min([best, (f[q], q)]) if best else (f[q], q)
            if q in event:
                restricted = min(event[q] + ([restricted] if restricted else []))
            augmented = min(f[q], restricted[0]) if restricted else f[q]
            assert augmented >= best[0] and (restricted is None) == (q < int(z['amended']))
            row = dict(key=k, q=q, X_pence=best[0], X_approvals=best[1],
                       menu_feasible=int(restricted is not None),
                       A_pence=restricted[0] if restricted else None,
                       A_approvals=restricted[1] if restricted else None,
                       endpoint_gap=augmented-best[0])
            grid.append(row)
            if q <= 100:
                by_q[q].append(row)
        for q in range(J+1, 101):
            by_q[q].append(row)
        by_q['NoCap'].append(row)
        assert best[0] == cost[k, 'Cost']
    save('CostPairs', grid)
    assert len(grid) == 57421 and sum(v['endpoint_gap'] > 0 for v in grid) == 24
    assert max(v['endpoint_gap'] for v in grid) == 70
    assert len({v['key'] for v in grid if v['endpoint_gap']}) == 9
    for q in [*range(101), 'NoCap']:
        feasible = by_q[q]
        both = [v for v in feasible if v['menu_feasible']]
        a, x = total(both, 'A_pence'), total(both, 'X_pence')
        summary.append(dict(q=q, X_fit=len(feasible), both_fit=len(both), only_X=len(feasible)-len(both),
                            A_pence_common=a, X_pence_common=x, saved_pence=a-x,
                            endpoint_pence_all=total(feasible,'endpoint_gap'),
                            X_approvals_common=total(both,'X_approvals'), A_approvals_common=total(both,'A_approvals'),
                            strict_common=sum(v['X_pence'] < v['A_pence'] for v in both),
                            endpoint_misses=sum(v['endpoint_gap'] > 0 for v in feasible),
                            endpoint_max_pence=max(v['endpoint_gap'] for v in feasible)))
    assert [summary[q]['saved_pence'] for q in [12,21,22,30,100,-1]] == [2570,10120,11050,8420,500,0]
    save('CostMatch', summary)


def specified_limits():
    """Pair the hard-cap cost comparison with the same rules used in the release tests.

    Recheck all quota rules using only K, current declared revision capacity and
    earlier historical rate data. Direct independent enumeration of all feasible
    integer expenditures and menu assignments (tie-break on approvals).
    """
    cases = {v['key']:v for v in read('Cases',history=False)}
    assert len(cases) == 198
    curves, supports = defaultdict(list), defaultdict(list)
    for v in read('Curves',history=False):
        k, j = v['key'], int(v['j'])
        assert j == len(curves[k])
        curves[k].append(int(v['moves']))
        if int(v['supported']):
            supports[k].append(j)
    grouped = defaultdict(list)
    for z in read('Enforcement', history=False):
        if z['pct'] != '90' or z['pop'] not in ('history','vintage'):
            continue
        k = z['key']
        d, h = z['design'], int(z['level'])
        c = cases[k]
        assert z['pop']==c['pop'] and c['date']==z['date']
        K, D, b = int(c['K']), int(c['D']), int(c['b'])
        if d == 'slots':
            q = h*K//1000
        else:
            prior = [v for v in case.values() if v['date'] < c['date']]
            assert len({v['date'] for v in prior}) >= 10
            fractions = sorted(F(int(v['amended']),int(v['K'])) for v in prior)
            q = int(K*fractions[(h*len(prior)+99)//100-1])
        assert q == int(z['q'])
        group = grouped[z['pop'],d,h]
        y = curves[k]
        upper = min(q,len(y)-1)
        x = [(300*j+190*v,j) for j,v in enumerate(y[:upper+1]) if v-D-j <= b]
        a = []
        for j in supports[k]:
            i = max(j, y[j]-D-b)
            if i <= upper:
                a.append((300*i+190*y[j],i))
        assert bool(x)==bool(int(z['fit_x'])) and bool(a)==bool(int(z['fit_a']))
        gap = 0
        if x:
            aug = min(a + [(300*upper+190*y[upper],upper)])
            gap = aug[0] - min(x)[0]
            assert gap >= 0
        ac, xc = (min(a)[0], min(x)[0]) if a else (0,0)
        assert ac>=xc
        group.append(dict(X_fit=int(bool(x)),both_fit=int(bool(a)),only_X=int(bool(x) and not a),
                          strict_common=int(ac>xc),A_pence_common=ac,X_pence_common=xc,
                          saved_pence=ac-xc,endpoint_pence_all=gap))
    rows = []
    for (p,d,h), values in sorted(grouped.items()):
        rows.append(dict(pop=p,design=d,level=h,n=len(values),
                         **{name:total(values,name) for name in values[0]}))
    assert len(rows)==18
    assert not any(r['endpoint_pence_all'] for r in rows)
    assert not any(r['saved_pence'] for r in rows if r['pop']=='vintage')
    assert max(r['saved_pence'] for r in rows if r['pop']=='history')==10370
    save('SpecifiedLimits', rows)


def trials(k, g, b):
    # g = 4*gamma. Read the precomputed turnover curve. These are count
    # calculations, not timings. The stopped probe rule can miss a feasible
    # lower budget after a failed probe when g exceeds 4.
    y = Y[k]
    D, last, supported = int(case[k]['D']), 0, set(P[k])

    def fits(j, idx):
        return 4*(y[idx]-D) + (g-4)*j <= 4*b

    x = next((j for j in range(len(y)) if fits(j,j)), None)
    a = None
    for j in range(len(y)):
        if j in supported:
            last = j
        if fits(j, last):
            a = j
            break
    assert (x is None) == (a is None)
    outcomes = [a]
    for _ in range(2):
        j = outcomes[-1]
        if not j or not fits(j-1, j-1):
            outcomes.extend([j] * (3-len(outcomes)))
            break
        outcomes.append(j-1)
    return x, outcomes


def empirical_limits():
    caps = read('Capacity')
    rank = {(z['key'],int(z['pct'])): int(z['b']) for z in caps}
    earlier = {}
    for z in caps:
        if int(z['pct']) in (85,89,90,91,95):
            k = z['key']
            earlier.setdefault((int(z['pct']),z['date']),[]).append(
                F(int(z['amended']),int(case[k]['K'])))
    probes, summary = [], []
    for name in ('Joint','PriorOnly'):
        for z in read(name):
            k, q = z['key'], int(z['q'])
            pct = int(z.get('pct',90))
            b = rank[k, pct]
            slots = int(case[k]['K'])
            if name == 'Joint':
                assert q == int(z['rate'])*slots//1000
            else:
                prior = [a for (p,d),a in earlier.items() if p==pct and d<z['date']]
                assert len(prior) >= 10
                values = sorted(f for a in prior for f in a)
                index = (int(z['quantile'])*len(values)+99)//100-1
                assert len(values) == int(z['prior']) and q == int(slots*values[index])
            g = F(z.get('gamma','0'))*4
            assert g.denominator == 1
            x, values = trials(k, int(g), b)
            added = [int(x is not None and x <= q < v) for v in values]
            assert added[0] == int(z.get('gain',z.get('added')))
            assert int(z['fit_x']) == (x is not None and x <= q)
            assert int(z['fit_a']) == (values[0] is not None and values[0] <= q)
            probes.append(dict(scenario=name, key=k, gamma=float(g/4), pct=pct,
                               level=z['rate'] if name=='Joint' else z['quantile'],
                               b=b, q=q, X=x, A=values[0], step1=values[1], step2=values[2],
                               gap0=added[0], gap1=added[1], gap2=added[2]))
    save('ReleaseProbes',probes)
    for name,max_g,counts in [('Joint',1,[3680,5,3,1]),('Joint',2,[5520,7,4,2]),('PriorOnly',0,[3280,7,1,0])]:
        rows = [r for r in probes if r['scenario']==name and r['gamma']<=max_g]
        terms = [sum(r['gap'+str(j)] for r in rows) for j in range(3)]
        assert [len(rows)] + terms == counts
        assert all(r['key']=='RA2026' for r in rows if r['gap2'])
        summary.append(dict(scenario=name, max_gamma=max_g, n=len(rows),
                            gap0=terms[0], gap1=terms[1], gap2=terms[2]))
    save('ReleaseCounts',summary)
    assert sum(int(v['gap'])>2 for v in caps if 85 <= int(v['pct']) <= 95)==4


def delay():
    # The same reference schedule and original warning windows are retained.
    # If a cap fails, Keep supplies the fallback under the same ordering.
    linked = [v for v in read('Linked',root.parent/'Release') if v['goal']=='main']
    waits = {}
    for v in linked:
        k,r,u = v['key'],v['rule'],v['ordering']
        assert int(v['warnings']) == outcome[k,r,u]
        if r=='Keep':
            waits[k,u] = int(v['wait7'])
    grouped = defaultdict(list)
    rows = []
    for z in read('Enforcement'):
        if int(z['pct']) != 90:
            continue
        k = z['key']
        fx,fa = int(z['fit_x']),int(z['fit_a'])
        assert fx >= fa
        x = 'Exact' if fx else 'Keep'
        a = 'Amended' if fa else 'Keep'
        h = 'Amended' if fa else x
        design, level = z['design'], int(z['level'])
        assert (fx,fa) == (policy[k,'Exact'][0] <= int(z['q']), policy[k,'Amended'][0] <= int(z['q']))
        for u in orders:
            wx, wa, wh = [outcome[k,r,u] for r in (x,a,h)]
            lost = outcome[k,'Keep',u] - waits[k,u]
            assert lost >= 0
            xx, aa, hh = wx-(1-fx)*lost, wa-(1-fa)*lost, wh-(1-fx)*lost
            if u=='input':
                assert xx == int(z['warnings_x']) and aa == int(z['warnings_a'])
            assert xx-aa == wx-wa + (fx-fa)*lost
            record = dict(design=design,level=level,order=u,key=k,
                          x_fit=fx,a_fit=fa,switched=fx-fa,unreleased=1-fx,
                          now_x=fx*policy[k,x][0],now_a=fa*policy[k,a][0],now_h=fx*policy[k,h][0],
                          x0=wx,a0=wa,h0=wh,x7=xx,a7=aa,h7=hh,
                          no_hold_delta=wx-wa,seven_days=xx-aa,hold_component=(fx-fa)*lost,
                          switch_only=hh-aa,common_releases=xx-hh)
            rows.append(record)
            grouped[design,level,u].append(record)
    save('Delay',rows)
    summary = []
    for (d,level,u),records in sorted(grouped.items()):
        metrics = {key:total(records,key) for key in list(records[0])[4:]}
        summary.append(dict(design=d,level=level,order=u,n=len(records),**metrics))
        assert metrics['seven_days']==metrics['switch_only']+metrics['common_releases']
        if (d,level)==('slots',2):
            assert [metrics[x] for x in ['switched','no_hold_delta','seven_days','hold_component',
                                         'switch_only','common_releases']]==[2,1,5,4,5,0]
        if (d,level,u)==('slots',2,'input'):
            assert [metrics[x] for x in ['now_a','now_h','now_x','a7','h7','x7']]==[268,306,303,3938,3943,3943]
    assert len(summary) == 27
    save('DelaySummary',summary)


if __name__ == '__main__':
    differences()
    omissions()
    price_curve()
    cost_match()
    specified_limits()
    empirical_limits()
    delay()
    print('Verified paired differences, loss envelopes, costs, ceilings and fallback decisions.')

