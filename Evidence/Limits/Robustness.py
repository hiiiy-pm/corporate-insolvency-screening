"""Score perturbations, fixed authorization tests and pre-issue choices.

Run python -B Limits/Robustness.py from Evidence. Reads the grouped score inputs,
past date totals, original budgets, pre-issue allocations and historical outcomes.
No outcome is used to choose a rule. The transfer results supply audit checks only.
"""
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.special import expit, logit

here = Path(__file__).resolve().parent
evidence = here.parent
out = here / 'robustness'
sys.path.insert(0, str(evidence / 'Decision'))
from Forecast import load, profile, scoring
from Model import Prefix, hull, records, read_csv, save
from Transfer import models, compare


def refits(data, co):
    rows = []
    for t in sorted(data):
        window = [d for d in sorted(data)
                  if t-pd.DateOffset(months=44) <= d and d+pd.DateOffset(months=8) < t]
        if not window:
            continue
        date = str(t.date())
        assert co.loc[date, 'dates'] == len(window)
        for omitted in [None] + (window if len(window) > 1 else []):
            kept = [d for d in window if d != omitted]
            x, w = [np.concatenate([data[d][j] for d in kept]) for j in (0, 1)]
            n = sum(data[d][2][0][0] for d in kept)
            a = brentq(lambda z: np.sum(w*expit(z+x))-n, -150., 150.)
            if omitted is None:
                assert abs(a-co.loc[date, 'offset0']) < 1e-8
            rows.append(dict(date=date, omit=str(omitted.date()) if omitted else '',
                             last=str(kept[-1].date()), dates=len(kept), events=int(n),
                             offset=a))
    return rows


def gate(row, p, g, rate, base):
    # For a fixed allowance, use only answers already known to a two-step search.
    # A failed step certifies every lower rejection. After two successes the
    # remaining interval is [D,D+P2). Test the actual ceiling there at most once.
    D, H, b, A, P = [row[k] for k in ('D', 'H', 'b', 'A', 'P2')]
    cap = base['D']+rate*p.K//1000 if rate is not None else base['cap']
    check = int(D <= cap < D+P and A-P == 2)
    initial = int(cap >= D+P)
    accepted = initial or (check and p.crosses(cap, min(H, cap+b), g))
    # Independent audit using the full feasibility curve and direct membership.
    exact = int(cap >= D+row['X'])
    assert accepted == exact == p.crosses(cap, min(H, cap+b), g)
    amended = int(cap >= D+A)
    grade = int(cap >= base['D']+base['X'])
    assert amended <= initial <= exact
    return dict(pop=row['pop'], model=row['model'], rate=rate, key=row['key'],
                omit=row['omit'], cap=cap, grade_D=base['D'], D=D, H=H, b=b,
                X=exact, A=amended, P2=initial, flips=int(exact != grade),
                gained=int(exact > grade), lost=int(exact < grade),
                miss_A=exact-amended, miss_P2=exact-initial, checks=check,
                repairs=int(accepted)-initial)


def summaries(rows):
    groups = {}
    for r in rows:
        ix = (r['pop'], r['model'], r['rate'])
        totals = groups.setdefault(ix, Counter())
        totals.update({k: r[k] for k in ('X', 'A', 'P2', 'flips', 'gained', 'lost',
                                        'miss_A', 'miss_P2', 'checks', 'repairs')})
        totals['n'] += 1
    return [dict(pop=pop, model=model, rate=rate, n=totals.pop('n'), **totals)
            for (pop, model, rate), totals in sorted(groups.items())]


def rerun():
    data, pop = load()
    co = pd.read_csv(evidence/'Decision'/'Roll.csv').set_index('stamp')
    fits = refits(data, co)
    audit = {(r['key'],r['model']):r for r in read_csv(here/'transfer'/'Calibrations.csv')
             if r['rule']=='original'}
    save(out/'Refits.csv', fits)
    details, gates, deletions, dgates, stress = [], [], [], [], []
    for key, meta, items in records():
        u = pop.loc[key]
        if u.stamp not in co.index:
            continue
        c = co.loc[u.stamp]
        b, H = int(meta['b']), int(meta['limit'])
        old = np.array([v for _,v,_ in items])
        freq = np.array([n for _,_,n in items])
        prob = old*u.expected_u/np.dot(old, freq)
        logodds = logit(np.clip(prob, 1e-9, 1-1e-9))
        ref = [r for r in fits if r['date']==u.stamp]
        assert len(ref)==(1 if c.dates==1 else 1+c.dates)
        base = {}
        variants = [(m, '', c.offset0 if m=='offset' else '',
                     old if m=='grade' else profile(scoring(prob, c, m))) for m in models]
        variants.extend(('delete', r['omit'], r['offset'], profile(expit(logodds+r['offset'])))
                        for r in ref if r['omit'])
        for model, omit, offset, s in variants:
            assert np.all(np.diff(s[np.argsort(old)])>=0)
            p = Prefix([(i,int(v),n) for (i,_,n),v in zip(items,s)])
            g = p.target()
            D,R,M = p.limits(g)
            y = p.curve(D,R,M,g)
            h = hull(y)[0]
            ans = compare(p,g,D,H,b,y,h,'original')
            assert ans['feasible']
            loose = compare(p,g,D,p.K,b,y,h,'K') if M>H else ans
            if model == 'grade':
                base = dict(D=D, X=ans['X'])
            row = dict(pop=u['pop'],key=key,date=u.stamp,model=model,omit=omit,offset=offset,
                       K=p.K,b=b,grade_D=base['D'],D=D,R=R,M=M,**ans,
                       loose_X=loose['X'],loose_A=loose['A'],loose_P2=loose['P2'])
            if not omit:
                source = audit[key,model]
                for k in ('D','R','M','H','b','X','A','P2'):
                    assert int(source[k])==row[k]
                details.append(row)
            if model=='delete' or (model=='offset' and len(ref)>1):
                deletions.append(row)
            # All nontrivial inclusive approval budgets, independent of the rate grid.
            # These counts are stress tests. They are not a distribution of requests.
            for cap in range(D,D+ans['A']+1):
                stress.append(gate(row,p,g,None,dict(base,cap=cap)))
            dest = dgates if omit else gates
            dest.extend(gate(row,p,g,rate,base) for rate in range(1,6))
    assert len(details)==194*5
    assert Counter((r['pop'],bool(r['omit'])) for r in deletions) == {
        ('history',False):178, ('history',True):1048,
        ('vintage',False):14, ('vintage',True):84}
    misses = {(r['key'],r['omit']) for r in deletions if r['P2']>r['X']}
    assert misses=={('A2016',''), ('2025','2021-10-10'), ('2025','2023-10-10'),
                    ('2025','2024-04-10')}
    assert all(r['X']==r['loose_X'] and r['P2']==r['loose_P2'] for r in deletions)
    assert sum(r['repairs'] for r in gates+dgates)==0
    assert sum(r['repairs'] for r in stress)==4
    assert sum(r['checks'] for r in gates if r['rate']==2)==3
    print(pd.DataFrame(summaries(stress)).to_string(index=False))
    for name, rows in [('Stress',stress),('StressSummary',summaries(stress)),('Profiles',details),('Fixed',gates),('FixedSummary',summaries(gates)),
                       ('Deletion',deletions),('DeletedFixed',dgates),
                       ('DeletedSummary',summaries(dgates))]:
        save(out/(name+'.csv'),rows)
    print(pd.DataFrame([r for r in summaries(gates) if r['rate']==2]+summaries(dgates)).to_string(index=False))
    print(Counter((r['pop'],bool(r['omit'])) for r in deletions))
    print([(r['key'],r['omit'],r['D'],r['grade_D'],r['X'],r['P2']) for r in deletions if r['residual']])


def envelope(portfolio, orders, pop):
    """Intersect half-lines in the warning value v. Scarcity is not billed."""
    rows = []
    for order in orders:
        for r in portfolio:
            lo, hi = F(0), None
            for other in portfolio:
                c, w = r['pence']-other['pence'], r[order]-other[order]
                if w > 0:
                    lo = max(lo, F(c,w))
                elif w < 0:
                    hi = F(c,w) if hi is None else min(hi, F(c,w))
                elif c > 0:
                    hi = -1
                    break
            if hi is None or hi>=lo:
                for v in (lo, hi if hi is not None else lo+1):
                    assert r['pence']-v*r[order] == min(a['pence']-v*a[order] for a in portfolio)
                rows.append(dict(order=order, rule=r['rule'], pence=r['pence'], warnings=r[order],
                                 from_GBP=float(lo/100), to_GBP='' if hi is None else float(hi/100),
                                 pop=pop, lower_pence=str(lo), upper_pence='' if hi is None else str(hi)))
    return sorted(rows,key=lambda z: (z['order'],z['from_GBP']))


def plans(resources, choices, keys, label):
    # All lambda >= 0. Ties prefer fewer approvals, then the first rule listed.
    events = {F(0)}
    for k in keys:
        for a in choices:
            for b in choices:
                p, q = resources[k,a], resources[k,b]
                if p['extra'] > q['extra'] and p['pence'] < q['pence']:
                    events.add(F(q['pence']-p['pence'], p['extra']-q['extra']))
    previous = None
    ans = []
    for price in sorted(events):
        def priority(k,r):
            e = resources[k,r]['extra']
            return (resources[k,r]['pence'] + price*e, e)
        selection = {k:min(choices, key=lambda r:priority(k,r)) for k in keys}
        if selection != previous:
            if ans:
                ans[-1]['to_pence'] = str(price)
            rule = label+str(price)
            if label=='Mix' and all(v=='Exact' for v in selection.values()):
                rule = 'MixX'
            ans.append(dict(rule=rule, from_pence=str(price), to_pence='', selection=selection))
            previous = selection
    return ans


def money():
    src = evidence/'Comparisons'/'Data'
    order6 = ('Exact','Amended','Supported','Cost','Keep','Matched')
    resources, groups = {}, {'history':set(), 'vintage':set()}
    for z in read_csv(src/'Policies.csv'):
        k, r = z['key'], z['rule']
        groups[z['pop']].add(k)
        e,m,s = [int(z[t]) for t in ('extra','moves','revisions')]
        assert s==m-e-int(z['D'])
        resources[k,r] = dict(extra=e,moves=m,revisions=s,pence=300*e+190*m)
    assert len(resources)==198*6
    menus, full, log = {}, {}, []
    for pop, ks in groups.items():
        keys = sorted(ks)
        fixed = [dict(rule=r, from_pence='', to_pence='', selection={k:r for k in keys}) for r in order6]
        menus[pop] = fixed + plans(resources,order6[:2],keys,'Mix')
        full[pop] = plans(resources,order6,keys,'All')
        for plan in menus[pop][6:]+full[pop]:
            for k,r in plan['selection'].items():
                log.append(dict(pop=pop, key=k, rule=plan['rule'], chosen=r, **resources[k,r]))
    save(out/'Selections.csv',log)
    # Only now attach realized warning counts. Barring the common approval
    # minimum, bills include moves and extra approvals with no revision charge.
    warnings = {(z['key'],z['rule'],z['ordering']):int(z['warnings'])
                for z in read_csv(src/'Outcomes.csv')}

    def totals(plan):
        selection = plan['selection']
        sums = {field:sum(resources[k,r][field] for k,r in selection.items())
                for field in ('extra','moves','revisions','pence')}
        counts = {o:sum(warnings[k,r,o] for k,r in selection.items()) if o in orders else ''
                  for o in ('input','tie','fine')}
        return dict(rule=plan['rule'], from_pence=plan['from_pence'], to_pence=plan['to_pence'],
                    **sums, **counts, pop=pop)

    portfolio, env, expanded, env6 = [], [], [], []
    for pop in groups:
        orders = ('input','tie','fine') if pop=='history' else ('input',)
        pair = [totals(plan) for plan in menus[pop]]
        # The upper interval of Mix is identically X. Do not double-count it.
        kept = [r for r in pair if r['rule']!='MixX']
        six = [totals(plan) for plan in full[pop]]
        portfolio.extend(pair)
        expanded.extend(six)
        env.extend(envelope(kept,orders,pop))
        env6.extend(envelope(kept+six,orders,pop))
    assert Counter(r['pop'] for r in expanded)=={'history':90, 'vintage':6}
    def at_ten(rows,pop):
        result, = [r for r in rows if r['pop']==pop and r['from_pence']!=''
                   and F(r['from_pence'])<=1000 and (not r['to_pence'] or F(r['to_pence'])>1000)]
        return [result[k] for k in ('extra','pence','input','tie','fine')]
    assert at_ten(portfolio,'history')==[463,21710170,3960,3967,3948]
    assert at_ten(expanded,'history')==[467,21698450,3960,3967,3948]
    assert at_ten(expanded,'vintage')==at_ten(portfolio,'vintage')==[25,644950,19,'','']
    assert not any(r['rule']=='Exact' and r['pop']=='history' for r in env+env6)
    assert all(r['rule'] not in ('Mix0','Mix80','Mix650') for r in env6)
    for name,rows in [('Portfolio',portfolio),('Envelope',env),('AllSix',expanded),
                      ('ExpandedEnvelope',env6)]:
        save(out/(name+'.csv'),rows)
    print(pd.DataFrame(portfolio).to_string(index=False))
    print(pd.DataFrame(env).to_string(index=False))



if __name__ == '__main__':
    out.mkdir(exist_ok=True)
    rerun()
    money()
