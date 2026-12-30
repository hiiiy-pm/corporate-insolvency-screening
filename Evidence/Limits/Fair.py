"""S50. Replay S38/S39 at the seven S46 tariffs and refit on early windows.

No timing, randomization or new data. The only private input of a policy is
its own stream of replies. Identical observable prefixes are batched for
speed. The optimum and a retrospective eight-trace choice use hindsight.
"""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import accumulate
from pathlib import Path
import csv

from Access import ARMS, RATES, read
from Charges import best
from Classify import envelope, geometry
import Guard
from Retention import bounds, source
from Tariff import service

OUT = Path(__file__).resolve().parent / 'fair'
EIGHT = ARMS + ('Tariff', 'Guard', 'Minimax')
FITS = {'Adaptive': ARMS, 'Six': EIGHT[:6], 'Eight': EIGHT}
PAT = {'Adaptive': 'Pattern', 'Six': 'Pattern6', 'Eight': 'Pattern8'}
ARMSET = EIGHT + ('Solo', 'Selected', *FITS, *PAT.values(), 'Trace8', 'Offline')


def save(name, rows):
    with (OUT/(name+'.csv')).open('w', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def columns(y, hi, lo):
    """Build open-cell price masks for the local, reusable-list protocol.

    For an unheld first list use its return interval. Otherwise require
    only the proof interval. A point covers one residual task. The rank
    encoding from Classify preserves strict order and ties. Inputs here
    have a rounded true frontier and known endpoints.
    """
    w, proof, supply = geometry(y)
    assert tuple(y) == w and hi[0] == lo[0] and hi[-1] == lo[-1]
    tasks = 0
    events = Counter()
    for j in range(1, len(y)-1):
        missing = y[j-1] > y[j] and hi[j] > y[j]
        if not missing and lo[j] == y[j]:
            continue
        cell = supply[j] if missing else proof[j]
        tasks += 1
        if cell:
            a, b = cell[:2]
            assert a < b
            events[a] ^= 1 << j
            events[b] ^= 1 << j
    mask = 0
    masks = []
    for rank in sorted(events):
        mask ^= events[rank]
        if mask:
            masks.append(mask)
    assert not mask
    return tasks, masks


def offer(hi, active):
    """Return the midpoint of the first maximum-coverage cell, if any.

    A strict vertex is sufficient for every supporting inequality.
    U_i above the rounded envelope cannot be proved by any price.
    """
    vertices, w = envelope(hi)
    diff = Counter()
    exact = {}
    scale = len(hi)**2
    for i in active:
        if w[i] != hi[i]:
            continue
        z = hi[i]-1
        r, s, t, v = 0, 1, hi[0]-z, i
        for j in vertices:
            if j < i and (hi[j]-z)*v < t*(i-j):
                t, v = hi[j]-z, i-j
            if j > i and (z-hi[j])*s > r*(j-i):
                r, s = z-hi[j], j-i
        a, b = scale*r//s, scale*t//v
        assert a < b
        diff[a] += 1
        diff[b] -= 1
        exact[a] = (r, s)
        exact[b] = (t, v)
    keys = sorted(diff)
    top = level = 0
    price = None
    for a, b in zip(keys, keys[1:]):
        level += diff[a]
        if level > top:
            top = level
            price = (a, b)
    if price is not None:
        price = sum(Fraction(*exact[i]) for i in price)/2
    return top, price


def play(upper, lower, ask):
    """Run the three adaptive price policies, plus a singleton ablation.

    Branch only on different next actions. A policy that enters the S39
    restricted minimax game commits to it for the rest of that window.
    Return point/price counts and the fully certified vector for checking.
    """
    tasks = [(a, arm) for a in RATES for arm in (*EIGHT[5:], 'Solo')]
    answers = {}
    agenda = [(upper, lower, tasks, 0, 0)]
    while agenda:
        u, l, group, pts, pr = agenda.pop()
        if u == l:
            for k in group:
                answers[k] = (pts, pr, u)
            continue
        active = tuple(i for i, v in enumerate(u) if v > l[i])
        assert active
        one = len(active) == 1
        guard = max(u[i] for i in active)-min(l[i] for i in active) == 1
        local = guard and Guard.block(u, l, active)
        gain, price = (0, None)
        if any(len(active) > a and (not one or t == 'Solo') for a, t in group):
            gain, price = offer(u, active)
        by_point, by_price = [], []
        for a, arm in group:
            if a > 1 and arm == 'Minimax' and local:
                v, n, m, _, _ = Guard.run(u, l, a, 'minimax', ask)
                answers[a, arm] = (pts+n, pr+m, tuple(v))
            elif (a > 1 and arm == 'Guard' and guard) or gain <= a or (one and arm != 'Solo'):
                by_point.append((a, arm))
            else:
                by_price.append((a, arm))
        for selected, t in ((by_point, None), (by_price, price)):
            if not selected:
                continue
            j, value = ask(active[0] if t is None else None, t)
            upper = list(u)
            upper[j] = value
            upper = tuple(accumulate(upper, min))
            if t is None:
                lower = l[:j] + (value,) + l[j+1:]
            else:
                x, d = t.numerator, t.denominator
                lower = tuple(max(z, value-(i-j)*x//d) for i, z in enumerate(l))
            assert all(x <= v for x, v in zip(lower, upper))
            assert sum(x < v for x, v in zip(lower, upper)) < len(active)
            agenda.append((upper, lower, selected, pts+(t is None), pr+(t is not None)))
    return answers


def counts(z, arm):
    return z[arm+'_points'], z[arm+'_prices']


def cost(z, arm):
    p, q = counts(z, arm)
    return p+z['tariff']*q


def tag(z):
    return z['key'], int(z['start']), int(z['caps']), z['pattern']


def replay():
    patterns = ('full', 'h4', 'ends')
    data = {tag(z): z for z in read('access/Starts') if z['pattern'] in patterns}
    result = defaultdict(list)
    for serial, (meta, y) in enumerate(source(), 1):
        if serial % 200 == 0:
            print('Replayed', serial, 'windows', flush=True)
        for pattern in patterns:
            row = data.pop((meta['key'], meta['start'], len(y), pattern))
            for key in row:
                if key not in ('key', 'date', 'split', 'pattern', 'guard', 'selected'):
                    row[key] = int(row[key])
            hi, lo, _ = bounds(y, pattern)
            traces = play(hi, lo, service(y))
            n, masks = columns(y, hi, lo)
            for a in RATES:
                z = dict(row, tariff=a)
                for arm in (*EIGHT[5:], 'Solo'):
                    p, q, final = traces[a, arm]
                    assert final == y
                    z[arm+'_points'], z[arm+'_prices'] = p, q
                ideal, q, p = best(n, masks, a)
                assert ideal == p + a*q and int(p) == p
                z.update(Offline_points=int(p), Offline_prices=q)
                assert all(cost(z, t) >= ideal for t in (*EIGHT, 'Solo'))
                if a == 1:
                    assert z['minimum'] == ideal
                result[a].append(z)
    assert not data
    return result


def select(group):
    # Charge every trial on the training subset. No test count enters
    # a selector, except for the explicitly retrospective Trace8 column.
    totals = defaultdict(Counter)
    for z in group:
        if z['split'] != 'early' or not z['active']:
            continue
        for feature in ((z['pattern'], -1, -1), (z['pattern'], z['short'], z['steep'])):
            for arm in EIGHT:
                totals[feature][arm] += cost(z, arm)
    for z in group:
        p = z['pattern']
        one = totals[p, -1, -1]
        cell = totals.get((p, z['short'], z['steep']), one)
        chosen = dict(Selected=z['selected'])
        for name, arms in FITS.items():
            chosen[name] = min(arms, key=cell.get)
            chosen[PAT[name]] = min(arms, key=one.get)
        chosen['Trace8'] = min(EIGHT, key=lambda t: cost(z, t))
        for name, arm in chosen.items():
            z[name+'_choice'] = arm if z['active'] else ''
            z[name+'_points'], z[name+'_prices'] = counts(z, arm)


def results(rate, group):
    test = [z for z in group if z['split'] != 'early']
    active = [z for z in test if z['active']]
    assert len(test) == 1344 and len(active) == 832
    dates = sorted({z['date'] for z in active})
    assert len(dates) == 9
    for name in ARMSET:
        p, q = map(sum, zip(*(counts(z, name) for z in active)))
        rb = sum(sum(counts(z, name))*(8+4*z['slots']) for z in active)
        opt = sum(cost(z, 'Offline') for z in active)
        r = dict(tariff=rate, arm=name, points=p, prices=q, cost=p+rate*q,
                 reply_bytes=rb, optimum=opt,
                 exact=sum(cost(z, name) == cost(z, 'Offline') for z in active))
        choice = Counter(z.get(name+'_choice', name) for z in active)
        for arm in EIGHT:
            r['use_'+arm] = choice[arm]
        yield r


def pairs(rate, group):
    test = [z for z in group if z['split'] != 'early' and z['active']]
    for arm, other in [('Tariff', 'Adaptive'), ('Minimax', 'Tariff'), ('Guard', 'Tariff'),
                       ('Six', 'Adaptive'), ('Eight', 'Adaptive'), ('Six', 'Tariff'),
                       ('Eight', 'Minimax'), ('Eight', 'Pattern8'), ('Eight', 'Six'),
                       ('Eight', 'Hull'), ('Solo', 'Tariff'), ('Eight', 'Offline')]:
        for date in ['all']+sorted({z['date'] for z in test}):
            deltas = [cost(z, arm)-cost(z, other) for z in test if date in ('all', z['date'])]
            yield dict(tariff=rate, arm=arm, other=other, date=date, n=len(deltas),
                       win=sum(v < 0 for v in deltas), tie=deltas.count(0),
                       loss=sum(v > 0 for v in deltas), total=sum(deltas),
                       smallest=min(deltas), largest=max(deltas))


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    OUT.mkdir(exist_ok=True)
    table = replay()
    summary, dates, windows = [], [], []
    for rate in RATES:
        group = table[rate]
        select(group)
        windows.extend(group)
        summary.extend(results(rate, group))
        dates.extend(pairs(rate, group))
    for arm in ARMSET:
        print(arm, [z['cost'] for z in summary if z['arm'] == arm])
    save('Windows', windows)
    save('Summary', summary)
    save('Pairs', dates)


if __name__ == '__main__':
    main()

