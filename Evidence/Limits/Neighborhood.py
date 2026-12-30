"""Optimal local radii and the cost of two budget tests.

Run python -B Limits/Neighborhood.py from Evidence. All costs are in pence.
No second approval ceiling is imposed. The comparison uses the full menu
with supplementation, plus the stated minimum-turnover candidate(s).
A capacity is one scenario on an existing screen, not a new observation.
"""
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from itertools import combinations_with_replacement
from math import gcd
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / 'Release' / 'tables'
OUT = ROOT / 'neighborhood'
POPS = ('history', 'vintage')
WINDOWS = ('all', 'band')
ALLOW = (0, 1000)
RULES = ('P2', 'X', 'X1')


def read(name):
    with (SOURCE / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def save(name, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def hull(y, x, c, keep=False):
    """Lower chain on [x,c]. Retain collinear points for the original menu."""
    chain = []
    for i in range(x, c + 1):
        while len(chain) >= 2:
            a, b = chain[-2:]
            change = (i-b)*(y[a]-y[b]) - (b-a)*(y[b]-y[i])
            if change > 0 or (keep and not change):
                break
            chain.pop()
        chain.append(i)
    return chain


def recover(y, support):
    """Ceiling of each supporting chord. The recoverable counts are checked."""
    values = [y[0]]
    for a, c in zip(support, support[1:]):
        for j in range(a+1, c+1):
            values.append(y[a] - ((j-a)*(y[a]-y[c]))//(c-a))
    return values


def radius(y, x, c):
    """Farthest strictly necessary interior vertex over all nonnegative rates."""
    v = hull(y, x, c)
    winner = None
    for a, i, d in zip(v, v[1:], v[2:]):
        if 190*(y[a]-y[i]) > 300*(i-a):
            winner = (a, i, d)
    if winner is None:
        return 0, None
    a, i, d = winner
    lower = Q(190*(y[i]-y[d]), d-i)-300
    upper = Q(190*(y[a]-y[i]), i-a)-300
    assert upper > max(0, lower)
    return i-x, (lower, upper)


def direct_radius(y, x, support):
    """Independent pairwise test on the entire feasible suffix, without a hull."""
    needed = 0
    for i in range(x+1, len(y)-1):
        if i in support:
            continue
        low = max(Q(190*(y[i]-y[j]), j-i) for j in range(i+1, len(y)))
        high = min(Q(190*(y[j]-y[i]), i-j) for j in range(x, i))
        if high > max(300, low):
            needed = i-x
    return needed


def finite_test():
    """Check every suffix on short monotone integer sequences, including ties."""
    rows = []
    for n in range(1, 8):
        sequences = suffixes = count = rounded = 0
        for a in combinations_with_replacement(range(8), n):
            sequences += 1
            y = a[::-1]
            P = hull(y, 0, n-1, keep=True)
            rounded += tuple(recover(y, P)) == y
            for x in range(n):
                suffixes += 1
                c = P[bisect_left(P, x)]
                k, _ = radius(y, x, c)
                assert k == direct_radius(y, x, P)
                count += k > 0
        rows.append(dict(length=n, sequences=sequences, roundable=rounded,
                         suffixes=suffixes, positive_radius=count))
    return rows


def sharpness():
    """Interchangeable cutoffs attaining s-1. Probabilities use millionths."""
    # The same three cells occur K, K, 8K times for every construction.
    cells = [(20000, 19994, 1), (20000, 19982, 1), (10000, 10003, 8)]
    scale = 10**6
    assert sum((v-u)*n for u, v, n in cells) == 0
    assert 19994-19982 == Q(sum(u*n for u, _, n in cells), 10*1000)
    assert Q(20000, 980000)*Q(20, 21) > Q(10000, 990000)*Q(21, 20)
    for u, v, _ in cells:
        odds = Q(v*(scale-u), u*(scale-v))
        assert Q(20, 21) <= odds <= Q(21, 20)
        assert 1/odds-1 < Q(5, 1000)  # non-event branch dominates
    assert sum(n*Q(v-u, scale-v) for u, v, n in cells) < 0
    rows = []
    for p, s in [(30, 19), (130, 19)] + [(2*s+1, s) for s in range(3, 52, 2)]:
        u = pow(p, -1, s)
        w = 2*u + 3*s
        m = (p*w-2)//s
        assert p*w-s*m == 2 and gcd(w, m) == 1 and w % 2
        K = 2*w + m
        base = Q(2*w+m, w)
        far = Q(w+m, w)
        assert K-w + w*far == 2*(w+m)
        multiplier = Q(12*K, 100)/(10*K*base + K + w*far)
        assert (base + far)*multiplier < Q(24, 1000)
        y = [w+m - m*j//w for j in range(w+1)]
        assert y[0] <= K and (w-1)*far < w+m == w*far
        assert all(y[j]-1+Q(j*m,w) < w+m <= y[j]+Q(j*m,w)
                   and j <= y[j] <= K for j in range(w+1))
        assert hull(y, 0, w, True) == [0, w]
        assert recover(y, [0, w]) == y
        x = u+1
        b = y[x]-x
        assert b >= 0 and y[x-1]-(x-1) > b
        values = {j: p*j + s*y[j] - s*(w+m) for j in range(x, w+1)}
        assert values[w] == 2 and min(values.values()) == 1
        assert [j for j in values if values[j] == 1] == [x+s-1]
        # The menu at zero requires more approvals after supplementation.
        assert p*(y[0]-b) + s*y[0] >= p*x + s*y[x]
        rows.append(dict(p=p, s=s, u=u, w=w, m=m, K=K, b=b, x=x,
                         best=x+s-1, required_radius=s-1, value_gap_pence=Q(190, s)))
    return rows


def minima(y, support, rate):
    """Backward exhaustive values. Ties favor fewer approvals."""
    unit = 300+rate
    values = [(unit*j+190*m, j) for j, m in enumerate(y)]
    allowed = set(support)
    full, menu = [None]*len(y), [None]*len(y)
    full[-1] = menu[-1] = values[-1]
    for j in range(len(y)-2, -1, -1):
        full[j] = min(values[j], full[j+1])
        menu[j] = min(values[j], menu[j+1]) if j in allowed else menu[j+1]
    return values, full, menu


def count(stat, proposal, best, rate):
    """Loss is proposal minus optimum. Bill change uses optimum minus proposal."""
    error = proposal[0]-best[0]
    saved = proposal[1]-best[1]
    change = rate*saved-error
    assert error >= 0
    stat['cases'] += 1
    stat['misses'] += error > 0
    stat['full_objective'] += best[0]
    stat['loss'] += error
    stat['approvals_saved'] += saved
    stat['bill_change'] += change
    stat['bill_up'] += change > 0
    stat['bill_up_misses'] += error > 0 and change > 0
    stat['max_loss'] = max(stat['max_loss'], error)


def screen(z, y, P, by, radii, witnesses):
    pop, key = z['pop'], z['key']
    D, H = int(z['D']), int(z['H'])
    assert P == hull(y, 0, len(y)-1, True)
    assert y[0] <= H and all(a >= c for a, c in zip(y, y[1:]))
    # Recover each minimum budget directly by binary search on rounded chords.
    reconstructed = recover(y, P)
    assert reconstructed == y
    switch = [j+D-v for j, v in enumerate(reconstructed)]
    assert switch[-1] == 0
    costs = {rate: minima(y, P, rate) for rate in ALLOW}
    local = {(window, rate, rule): Counter() for window in WINDOWS
             for rate in ALLOW for rule in RULES}
    which = {window: Counter() for window in WINDOWS}
    band_lo, band_hi = 85*(H-D)//100, 95*(H-D)//100
    for x in range(1, len(y)):
        pos = bisect_left(P, x)
        a, c = P[pos-1], P[pos]
        lo, hi = y[x]-D-x, y[x-1]-D-x
        k, interval = radius(y, x, c)
        which['all'][k] += hi-lo+1
        which['band'][k] += max(0, min(hi,band_hi)-max(lo,band_lo)+1)
        if k > 0:
            lower, upper = interval
            # Exhibit a price for which any smaller consecutive radius fails.
            rate = (max(0, lower)+upper)/2
            p = 300*rate.denominator + rate.numerator
            q = 190*rate.denominator
            target = p*(x+k) + q*y[x+k]
            alt = min(p*j+q*y[j] for j in range(x,len(y)) if j != x+k)
            assert alt > target
            witnesses.append(dict(pop=pop, key=key, b_min=lo, b_max=hi, x=x, c=c,
                                  required_radius=k, last_necessary=x+k,
                                  lambda_lower_open=lower, lambda_upper_open=upper,
                                  example_lambda=rate, margin_pence=Q(alt-target,rate.denominator)))
        for b in range(lo, hi+1):
            assert bisect_left(switch, -b) == x
            # All supported plans to the left are dominated by the nearest
            # such plan after allowing extra approvals. The other plans
            # compete via the supported suffix. Their minimum budget is c.
            amended = y[a]-D-b
            assert amended >= x
            j = min(amended, c)
            for _ in range(2):
                if j and y[j-1] <= D+b+j-1:
                    j -= 1
                else:
                    break
            assert j == max(x,min(amended,c)-2)
            band = band_lo <= b <= band_hi
            for rate in ALLOW:
                values, full, menu = costs[rate]
                best = full[x]
                priced = min(menu[x], ((300+rate)*amended+190*y[a],amended))
                probe = min(priced, values[j])
                first = min(priced, values[x])
                extra = min(first, values[min(x+1,len(y)-1)])
                assert extra == best
                for tag, choice in zip(RULES,(probe,first,extra)):
                    count(local['all',rate,tag],choice,best,rate)
                    if band:
                        count(local['band',rate,tag],choice,best,rate)
    assert sum(which['all'].values()) == y[0]-D
    for (window,rate,rule), stats in local.items():
        if not stats['cases']:
            continue
        assert stats['cases'] == sum(which[window].values())
        by.append(dict(pop=pop, key=key, window=window, lambda_pence=rate, rule=rule, **stats))
    for window, hist in which.items():
        for k, n in hist.items():
            if n:
                radii[pop,window,key,k] = n

def summaries(by, radii):
    costs, reach = [], []
    fields = ('cases', 'misses', 'full_objective', 'loss', 'approvals_saved',
              'bill_change', 'bill_up', 'bill_up_misses')
    largest = max(k for pop, window, key, k in radii)
    for pop in POPS:
        for window in WINDOWS:
            d = [(key,k,n) for (s,t,key,k),n in radii.items() if (s,t) == (pop,window)]
            sizes = Counter()
            for key,k,n in d:
                sizes[key] += n
            for k0 in range(largest+1):
                missed = Counter()
                for key,k,n in d:
                    if k > k0:
                        missed[key] += n
                reach.append(dict(pop=pop, window=window, radius=k0, screens=len(sizes),
                                  cases=sum(sizes.values()), miss_screens=len(missed),
                                  misses=sum(missed.values()), equal_screen_share=round(
                                      sum(missed[key]/n for key,n in sizes.items())/len(sizes),10)))
            for rate in ALLOW:
                for rule in RULES:
                    f = [r for r in by if (r['pop'], r['window'], r['lambda_pence'], r['rule'])
                         == (pop,window,rate,rule)]
                    totals = {k:sum(r[k] for r in f) for k in fields}
                    assert len(f) == len(sizes) and totals['cases'] == sum(sizes.values())
                    assert rate*totals['approvals_saved']-totals['bill_change'] == totals['loss']
                    top = max(f,key=lambda r:r['misses'])
                    costs.append(dict(pop=pop, window=window, lambda_pence=rate, rule=rule,
                                      screens=len(f), miss_screens=sum(r['misses']>0 for r in f),
                                      **totals, max_loss=max(r['max_loss'] for r in f),
                                      most_misses_key=top['key'] if top['misses'] else '',
                                      most_misses=top['misses'], mean_loss=round(
                                          totals['loss']/totals['cases'],10),
                                      equal_screen_share=round(
                                          sum(r['misses']/r['cases'] for r in f)/len(f),10),
                                      equal_screen_mean_loss=round(
                                          sum(r['loss']/r['cases'] for r in f)/len(f),10)))
    return costs, reach


def example(y, P, D, b, rate):
    """A strict failure with one extra neighbor at an intermediate charge."""
    x = next(i for i,v in enumerate(y) if v <= D+b+i)
    priced = [(max(i,y[i]-D-b),y[i]) for i in P]
    points = list(enumerate(y))
    candidates = {'Menu': priced, 'X1': priced + points[x:x+2], 'Full': points[x:]}
    rows = []
    for rule, plans in candidates.items():
        cost, j, m = min(((300+rate)*a+190*v,a,v) for a,v in plans)
        rows.append(dict(pop='history', key='12021', D=D, b=b, lambda_pence=rate,
                         x=x, rule=rule, extra=j, moves=m, objective_pence=cost))
    assert [t['objective_pence'] for t in rows] == [540010,540000,539980]
    return rows


def main():
    if not __debug__:
        raise RuntimeError('Use Python with assertions enabled.')
    OUT.mkdir(exist_ok=True)
    y, P = defaultdict(list), defaultdict(list)
    cases = read('Cases')
    assert len(cases) == len({(z['pop'],z['key']) for z in cases}) == 198
    for z in read('Curves'):
        k = z['pop'], z['key']
        j = int(z['j'])
        assert j == len(y[k])
        y[k].append(int(z['moves']))
        if int(z['supported']):
            P[k].append(j)
    by, radii, witnesses = [], {}, []
    for z in cases:
        k = z['pop'], z['key']
        screen(z, y[k], P[k], by, radii, witnesses)
        if k == ('history','12021'):
            save('Example', example(y[k], P[k], int(z['D']), 802, 200))
    costs, reach = summaries(by, radii)
    assert [z['misses'] for z in reach if z['window']=='all'] == [564,89,36,14,0,139,40,15,6,0]
    assert [z['misses'] for z in costs if z['rule']=='P2'] == [3158,4120,0,64,393,647,0,0]
    assert [z['misses'] for z in costs if z['rule']=='X'] == [242,0,0,0,46,0,0,0]
    assert all(z['misses']==0 for z in costs if z['rule']=='X1')
    save('Radius', reach)
    save('Costs', costs)
    save('ByScreen', by)
    save('Vertices', witnesses)
    save('Sharp', sharpness())
    save('Finite', finite_test())
    for z in costs:
        if z['rule']=='P2':
            print(z['pop'],z['window'],z['lambda_pence'],
                  'misses, cases, loss, saved, bill change',
                  *[z[k] for k in ('misses','cases','loss','approvals_saved','bill_change')])
    print('Verified the local radius, sharp examples and cost decompositions.')


if __name__ == '__main__':
    main()
