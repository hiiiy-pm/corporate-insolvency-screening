"""How much of the supported menu is needed for the assigned objective?

Run python -B Limits/Compact.py from Evidence after Transfer, Fine and Release.
All allowances and objective differences are in pence. Prices, frontier values,
and the first feasible index are inputs to the comparison of candidate sets.
A count is a number of distinct feasible budgets after eliminating duplicates.
No list-construction or oracle cost is assigned implicitly to that count.
"""
from bisect import bisect_left
from collections import Counter, defaultdict
from fractions import Fraction as Q
from math import gcd
from pathlib import Path

import numpy as np
import pandas as pd
import Transfer as tr


ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'compact'
RULES = ('X1', 'X1J', 'X1C', 'X1JC', 'XJC', 'Switch')
RATES = (0, 1000)


def write(name, rows):
    tr.save(OUT / (name + '.csv'), rows)


def chain(y, a, b, keep=False):
    """Exact lower envelope on [a,b], optionally retaining collinear points."""
    stack = []
    for j in range(a, b+1):
        while len(stack) >= 2:
            p, q = stack[-2:]
            turn = (y[p]-y[q])*(j-q) - (y[q]-y[j])*(q-p)
            if turn > 0 or (keep and turn == 0):
                break
            stack.pop()
        stack.append(j)
    return stack


def recovery(y, P):
    result = [y[0]]
    for a, c in zip(P, P[1:]):
        result.extend(y[a]-(j-a)*(y[a]-y[c])//(c-a) for j in range(a+1,c+1))
    return result


def suffix(y, P, rate):
    values = [((300+rate)*i + 190*v, i) for i, v in enumerate(y)]
    full = values.copy()
    priced = values.copy()
    support = set(P)
    for i in range(len(y)-2, -1, -1):
        full[i] = min(values[i], full[i+1])
        priced[i] = min(values[i], priced[i+1]) if i in support else priced[i+1]
    assert full[0] == priced[0]
    return values, full, priced, full[0][1]


def intervals(y, x, c, n, out):
    """Find changes of slope for the unrestricted and radius-one minima.

    A strict local loss entails a point below the cost at c. A supporting
    line at c then excludes every point to its right. The loss equals the
    local difference on [x,c], even when the latter is zero.
    """
    if c <= x+2:
        return
    v = chain(y, x, c)
    if not any(i>x+1 and 190*(y[a]-y[i])>300*(i-a) for a,i in zip(v,v[1:-1])):
        return
    reduced = [x,x+1,c]
    # Redundant intersections refine the partition without changing maxima.
    breaks = {Q(0)}
    for choices in (v, reduced, [x,c]):
        for a,i in zip(choices,choices[1:]):
            t = Q(190*(y[a]-y[i]), i-a)-300
            if t >= 0:
                breaks.add(t)
    out.append((n, [(j, y[j]) for j in v], [(j,y[j]) for j in reduced], breaks))


def common(pop, cases):
    """Every knot, every open cell, and a point in the constant zero tail."""
    knots = sorted(set().union(*(t for _,_,_,t in cases)))
    sweep = []
    for a,b in zip(knots,knots[1:]+[knots[-1]+2]):
        for rate in (a,(a+b)/2):
            p = 300*rate.denominator + rate.numerator
            q = 190*rate.denominator
            def best(choices):
                return min(p*j + q*v for j,v in choices)
            loss = count = largest = 0
            for n, full, reduced, _ in cases:
                delta = best(reduced)-best(full)
                assert delta >= 0
                count += n*(delta>0)
                loss += n*delta
                largest = max(largest,delta)
            sweep.append(dict(pop=pop, lambda_pence=rate, knot=int(rate==a),
                              misses=count, loss_pence=Q(loss,rate.denominator),
                              max_pence=Q(largest,rate.denominator)))
    assert sweep[-1]['misses'] == 0
    peak = max(sweep,key=lambda row: row['misses'])
    high = max(sweep,key=lambda row: row['loss_pence'])
    result = dict(pop=pop, union=sum(n for n,*_ in cases),
                  max_misses=peak['misses'], at_pence=peak['lambda_pence'],
                  max_loss_pence=high['loss_pence'], loss_at_pence=high['lambda_pence'],
                  max_single_pence=max(r['max_pence'] for r in sweep))
    return result,sweep


def certificate(y,x,a,c,rate,n,best,feasible_j0,counts):
    """Cheap lower bounds before scanning the residual rounded interval.

    When j0 lies to the left, the scaled chord objective is nondecreasing
    on [x,c]. Values at x,x+1,c are in hand. For the value alone, equality
    with a bound suffices. To certify the preferred tie, unresolved earlier
    indices must also be excluded. The lookahead is valid only on a frontier
    already verified to round from its chords.
    """
    counts['cases'] += n
    if feasible_j0:
        counts['j0_feasible'] += n
        return
    if c<=x+2:
        counts['covered'] += n
        return
    g = gcd(300+rate,190)
    p,s = (300+rate)//g,190//g
    w,m = c-a,y[a]-y[c]
    assert p*w>=s*m
    def lower(i):
        return g*(p*i+s*y[a]-s*m*(i-a)//w)
    counts['chord_tests'] += n
    counts['gap_at_x'] += n*(lower(x)<best[0])
    k = min(c-1,x+s-1)
    for tie in (False,True):
        label = 'lex' if tie else 'value'
        extra = 0
        for j in range(x+2,k+1):
            lb = lower(j)
            if lb>best[0] or (lb==best[0] and (not tie or j>=best[1])):
                break
            exact = y[a]-m*(j-a)//w
            assert exact==y[j] and (g*(p*j+s*exact),j)>=best
            extra += 1
        counts[label+'_unresolved'] += n*(extra>0)
        counts[label+'_extra'] += n*extra
        counts[label+'_max_extra'] = max(counts[label+'_max_extra'],extra)


def compare(pop,key,model,D,H,y,ceiling,by,misses,events,bounds):
    y = list(map(int,y))
    assert y[-1] == D+len(y)-1 and y[-1] <= H
    assert all(u>=v for u,v in zip(y,y[1:]))
    P = chain(y,0,len(y)-1,True)
    rounded = int(recovery(y,P)==y)
    data = {rate:suffix(y,P,rate) for rate in RATES}
    local = {(rate,z):Counter() for rate in RATES for z in RULES}
    h0 = next(i for i,v in enumerate(y) if v<=H)
    # Original revision limits are held fixed when an additional move
    # ceiling makes several x-indices coincide at h0.
    for i in range(1,len(y)):
        lo = y[i]-D-i
        hi = y[i-1]-D-i
        n = hi-lo+1
        x = max(i,h0)
        pos = bisect_left(P,x)
        c = P[pos]
        if model=='grade':
            assert h0 == 0
            intervals(y,x,c,n,events[pop])
        x1 = {x, min(x+1,len(y)-1)}
        for rate,(values,full,priced,j0) in data.items():
            j = {j0} if j0>=x else set()
            assert min(values[i] for i in j | {c}) == priced[x]
            best = full[x]
            # Supplemented plans from below x cannot beat x. This also
            # holds after dropping plans that breach the move ceiling.
            switch = j if j else x1|{c}
            proposals = (x1, x1|j, x1|{c}, x1|j|{c}, {x,c}|j, switch)
            if model=='grade':
                proposal = min(values[k] for k in switch)
                assert rounded
                certificate(y,x,P[pos-1],c,rate,n,proposal,bool(j),bounds[pop,rate])
                assert proposal==best
            for rule, indices in zip(RULES,proposals):
                value, selected = min(values[k] for k in indices)
                if rule=='X1JC':
                    assert (value,selected)==min(priced[x],*map(values.__getitem__,x1))
                if rule=='XJC':
                    assert (value,selected)==min(priced[x],values[x])
                delta = value-best[0]
                assert delta>=0 and (delta or selected>=best[1])
                stats = local[rate,rule]
                stats['cases'] += n
                stats['misses'] += n*(delta>0)
                stats['tie_only'] += n*(not delta and selected>best[1])
                stats['loss_pence'] += n*delta
                stats['max_pence'] = max(stats['max_pence'],delta)
                stats['candidates'] += n*len(indices)
                stats['max_size'] = max(stats['max_size'],len(indices))
                if model=='grade' and rule=='X1J' and delta:
                    misses.append(dict(pop=pop,key=key,lambda_pence=rate,
                                       b_min=lo,b_max=hi,n=n,x=x,j0=j0,c=c,
                                       selected=selected,exact=best[1],
                                       selected_moves=y[selected],exact_moves=y[best[1]],
                                       loss_pence=delta))
    for (rate,rule),s in local.items():
        assert s['cases']==y[0]-D
        by.append(dict(pop=pop,key=key,model=model,ceiling=ceiling,
                       lambda_pence=rate,rule=rule,D=D,move_limit=H,
                       roundable=rounded,first_move_feasible=h0,menu_size=len(P),
                       **{k:s[k] for k in ('cases','misses','tie_only','loss_pence',
                                           'max_pence','candidates','max_size')}))


def summarize(by):
    groups = defaultdict(list)
    fields = ('pop','model','ceiling','lambda_pence','rule')
    for row in by:
        groups[tuple(row[k] for k in fields)].append(row)
    for k,rows in groups.items():
        yield dict(**dict(zip(fields,k)), screens=len(rows),
                   active=sum(r['cases']>0 for r in rows),
                   rounded=sum(r['roundable'] for r in rows),
                   clipped=sum(r['first_move_feasible']>0 for r in rows),
                   miss_screens=sum(r['misses']>0 for r in rows),
                   **{name:sum(r[name] for r in rows) for name in
                      ('cases','misses','tie_only','loss_pence','candidates')},
                   max_pence=max(r['max_pence'] for r in rows),
                   max_size=max(r['max_size'] for r in rows))


def sharp():
    """Direct enumeration, including even denominators and p below s."""
    for s in range(2,101):
        count = even = checked = 0
        for p in range(1,301):
            if gcd(p,s)!=1:
                continue
            u = pow(p,-1,s)
            w = 2*u+3*s
            m, rem = divmod(p*w-2,s)
            assert m>0 and rem==0 and gcd(m,w)==1
            assert w%2 or m%2
            count += 1
            even += not w%2
            # Minimum moves from the scaled gain inequality w*r + m*j
            # >= w*(w+m), computed by integer ceiling division.
            y = [(w*(w+m)-m*j+w-1)//w for j in range(w+1)]
            assert y[-1]==w and y[0]<=2*w+m
            assert chain(y,0,w,True)==[0,w]
            x = u+1
            b = y[x]-x
            assert 0<=b and y[x-1]>x-1+b
            val = [p*j+s*(y[j]-y[0]) for j in range(x,w+1)]
            assert min(val)==1 and val.count(1)==1 and val[s-1]==1
            assert val[-1]==2 and min(val[:s-1])>1 and p*(y[0]-b)>=val[0]
            checked += len(val)
        yield dict(s=s, max_p=300,pairs=count,even_width=even,feasible_positions=checked)


def main():
    if not __debug__:
        raise RuntimeError('Run without -O to retain numerical checks.')
    OUT.mkdir(exist_ok=True)
    by,misses,events,bounds = [],[],defaultdict(list),defaultdict(Counter)
    panels = pd.read_csv(tr.inputs/'Linked.csv',dtype={'screen':str}).set_index('screen')
    coef = pd.read_csv(tr.inputs/'Roll.csv').set_index('stamp')
    prior = defaultdict(list)
    for z in tr.read_csv(ROOT.parent/'Release/tables/Curves.csv'):
        prior[z['key']].append(int(z['moves']))
    for key,meta,items in tr.records():
        u = panels.loc[key]
        old = np.array([v for _,v,_ in items])
        prob = old*u.expected_u/np.dot(old,np.array([n for _,_,n in items]))
        for model in (tr.models if u.stamp in coef.index else ('grade',)):
            if model=='grade':
                scores = old
            else:
                fit = coef.loc[u.stamp]
                assert pd.Timestamp(fit['last'])+pd.DateOffset(months=8)<pd.Timestamp(u.stamp)
                scores = tr.profile(tr.scoring(prob,fit,model))
            z = tr.Prefix([(i,int(v),n) for (i,_,n),v in zip(items,scores)])
            g = z.target()
            D,R,M = z.limits(g)
            y = z.curve(D,R,M,g)
            if model=='grade':
                assert y==prior[key] and M<=int(meta['limit'])
            compare(u['pop'],key,model,D,z.K,y,'K',by,misses,events,bounds)
            if model!='grade':
                compare(u['pop'],key,model,D,int(meta['limit']),y,'original',by,misses,events,bounds)
    stress = defaultdict(list)
    for row in tr.read_csv(ROOT/'fine/StressFrontiers.csv'):
        stress[row['pattern']+'_'+row['m']].append(int(row['r']))
    assert len(stress)==24
    for key,y in stress.items():
        compare('stress',key,'constructed',0,y[0],y,'loose',by,misses,events,bounds)
    certified = tr.read_csv(ROOT.parent/'Release/tables/Certified.csv')
    assert all(z['new_lower']==z['new_upper'] for z in certified)
    y = [int(z['new_upper']) for z in certified]
    compare('Y','Y','certified',int(certified[0]['d']),y[0],y,'loose',by,misses,events,bounds)
    results = list(summarize(by))
    grade = [r for r in results if r['model']=='grade']
    assert sum(r['cases'] for r in grade if r['rule']=='X1J')==178104
    assert sum(r['misses'] for r in grade if r['rule']=='X1J')==sum(r['n'] for r in misses)==212
    assert sum(r['loss_pence'] for r in grade if r['rule']=='X1J')==9690
    assert not any(r['misses'] or r['tie_only'] for r in grade if r['rule']=='X1JC')
    assert not any(r['misses'] or r['tie_only'] or r['max_size']>3 for r in results if r['rule']=='Switch')
    labels = ('cases','j0_feasible','covered','chord_tests','gap_at_x',
              'value_unresolved','value_extra','value_max_extra',
              'lex_unresolved','lex_extra','lex_max_extra')
    write('Bounds',[dict(pop=pop,lambda_pence=rate,**{k:v[k] for k in labels})
                    for (pop,rate),v in sorted(bounds.items())])
    write('Summary',results)
    write('ByScreen',by)
    write('Misses',misses)
    peaks,sweep = [],[]
    for pop in ('history','vintage','both'):
        cases = events[pop] if pop!='both' else events['history']+events['vintage']
        summary,details = common(pop,cases)
        print(summary)
        peaks.append(summary)
        sweep.extend(details)
    assert [(r['union'],r['max_misses']) for r in peaks[:2]]==[(89,35),(40,28)]
    write('Common',peaks)
    write('Sweep',sweep)
    checks = list(sharp())
    assert sum(r['pairs'] for r in checks)==17962
    write('Sharp',checks)
    print('Checked candidate compression, common allowances and rational sharpness.')


if __name__=='__main__':
    main()

