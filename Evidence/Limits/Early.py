"""S67. Can the reviewer stop before searching subsets of global prices?

The stopping pass only needs the grouped frontiers and the fixed execution
lists. It has no access to optimal orders. References to S65 below are
confined to a subsequent cross-check and the support-purchase experiment.
Run after PoolAudit.py with assertions enabled.
"""
from collections import defaultdict
import csv
from fractions import Fraction as F
from pathlib import Path

import PoolAudit as pool

OUT = Path(__file__).resolve().parent / 'early'
FIELDS = ('edge', 'one', 'global')


def write(name, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def proposal(need, ends, actions, alpha, high=False):
    """Best marginal reduction in minimum point cost. Reject zero net gains."""
    remaining = set(need)
    prices = []
    while True:
        points = pool.point_only(remaining, ends)
        best = None
        for hits, rate in actions:
            # Removing one requirement can save at most one point.
            if len(hits & remaining) <= alpha:
                continue
            residual = len(pool.point_only(remaining - hits, ends))
            if residual + alpha < len(points):
                choice = (residual, -rate if high else rate, hits, rate)
                if best is None or choice < best:
                    best = choice
        if best is None:
            return tuple(prices), points
        prices.append(best[3])
        remaining -= best[2]


def bound(need, ends, span, alpha):
    """Choose the largest of four feasible packings independently of cost."""
    orders = [sorted(need), sorted(need, reverse=True),
              sorted(need, key=lambda j: (span[j][1] - span[j][0], j)),
              sorted(need, key=lambda j: (ends[j] - j, span[j][1], j))]
    trials = []
    for order in orders:
        kept = []
        for j in order:
            if all(ends[i] < j or ends[j] < i for i in kept):
                kept.append(j)
        marks = set(kept)
        active = []
        for j in sorted(kept, key=span.get):
            lo, hi = span[j]
            if lo >= hi:
                continue
            active = [i for i in active if span[i][1] > lo]
            active.append(j)
            if len(active) > alpha:
                old = max(active, key=lambda i: span[i][1])
                marks.remove(old)
                active.remove(old)
        trials.append(sorted(marks))
    return max(trials, key=len), tuple(map(len, trials))


def decide(need, ends, span, actions, alpha):
    marks, sizes = bound(need, ends, span, alpha)
    assert all(ends[i] < j for i, j in zip(marks, marks[1:]))
    assert all(len(set(marks) & hits) <= alpha for hits, rate in actions)

    rates, extra = proposal(need, ends, actions, alpha)
    upper = alpha*len(rates) + len(extra)
    assert len(marks) <= upper
    if len(marks) == upper:
        final_rates, final_points = rates, extra
    else:
        _, _, (_, _, final_rates, final_points) = pool.purchase(need, ends, actions, alpha)

    # The reversed tie rule is a diagnostic only. Never improve the primary
    # proposal with its result or discard a fallback using its information.
    reverse_rates, reverse_points = proposal(need, ends, actions, alpha, high=True)
    reverse = alpha*len(reverse_rates) + len(reverse_points)
    optimum = alpha*len(final_rates) + len(final_points)
    assert len(marks) <= optimum <= min(upper, reverse)
    for prices, points in ((rates, extra), (reverse_rates, reverse_points),
                           (final_rates, final_points)):
        assert all(any(j <= p <= ends[j] for p in points) or
                   any(span[j][0] < rate < span[j][1] for rate in prices)
                   for j in need)
    return dict(lower=len(marks), greedy=upper, reverse=reverse, optimum=optimum,
                stops=int(len(marks) == upper), fallback=int(len(marks) != upper),
                reverse_miss=int(reverse > optimum), points=len(final_points),
                prices=len(final_rates), marks=pool.join(marks),
                four_bounds=' '.join(map(str, sizes)),
                greedy_prices=' '.join(map(str, rates)), greedy_extra=pool.join(extra),
                reverse_prices=' '.join(map(str, reverse_rates)),
                reverse_extra=pool.join(reverse_points), final_prices=pool.join(final_rates),
                final_extra=pool.join(final_points))


def decisions():
    curves, menus, plans = defaultdict(list), defaultdict(list), defaultdict(dict)
    for row in pool.rows('../Release/tables/Curves'):
        key = row['key']
        assert int(row['j']) == len(curves[key])
        curves[key].append(int(row['moves']))
        if int(row['supported']):
            menus[key].append(int(row['j']))
    cases = {row['key']: row for row in pool.rows('../Release/tables/Cases')}
    for row in pool.rows('ceilings/Plans'):
        if row['design'] == 'main':
            jobs = plans[row['key']]
            j = int(row['U'])
            assert j not in jobs
            jobs[j] = F(row['exact']), set(map(int, row['exact_lists'].split()))
    assert set(curves) == set(plans) == set(cases)
    for key in sorted(plans):
        screen = cases[key]
        y, menu, jobs = curves[key], menus[key], plans[key]
        x = int(screen['exact'])
        u = int(screen['D']) + int(screen['b'])
        assert set(jobs) == set(range(x, len(y)))
        for policy in ('point', 'support'):
            fixed, need = pool.requirements(y, menu, u, x, jobs, {}, 'all', policy)
            ends, span, _, actions, _ = pool.actions(y, menu, need)
            for alpha in pool.FEES:
                record = decide(need, ends, span, actions, alpha)
                for field in ('lower', 'greedy', 'reverse', 'optimum'):
                    record[field] += len(fixed)
                yield dict(evidence=policy, alpha=alpha, key=key, windows=len(jobs),
                           fixed=len(fixed), requirements=len(need), nonempty=int(bool(need)),
                           **record)


def run():
    detail = list(decisions())
    # Access independently computed reference bills only after every decision.
    ref = {(z['key'], z['evidence'], int(z['alpha'])): z
           for z in pool.rows('poolaudit/Screens') if z['scope'] == 'all'}
    assert len(ref) == len(detail) == 198*2*4
    for z in detail:
        row = ref[z['key'], z['evidence'], z['alpha']]
        assert int(row['global']) == z['optimum']
        assert all(int(row[c]) == z[c] for c in ('windows', 'fixed', 'requirements'))
    summary = []
    columns = ('windows', 'fixed', 'requirements', 'nonempty', 'lower', 'greedy',
               'reverse', 'optimum', 'stops', 'fallback', 'reverse_miss', 'points', 'prices')
    for evidence in ('point', 'support'):
        for alpha in pool.FEES:
            rows = [z for z in detail if z['evidence'] == evidence and z['alpha'] == alpha]
            totals = {c: sum(z[c] for z in rows) for c in columns}
            summary.append(dict(evidence=evidence, alpha=alpha, screens=len(rows), **totals))

    # Pay a single fee on a screen only if it strictly reduces the total.
    # The last breakpoint is the largest saving on any one screen and service.
    keys = sorted({key for key, policy, a in ref})
    pairs = {m: [(int(ref[k, 'point', 4][m]), int(ref[k, 'support', 4][m]))
                 for k in keys] for m in FIELDS}
    largest = max(p-s for data in pairs.values() for p, s in data)
    costs = []
    for fee in range(largest+1):
        net = {m: sum(min(p, s+fee) for p, s in pairs[m]) for m in FIELDS}
        take = {m+'_take': sum(p > s+fee for p, s in pairs[m]) for m in FIELDS}
        costs.append(dict(fee=fee, **net, **take, saving=net['one']-net['global']))
    OUT.mkdir(exist_ok=True)
    write('Decisions', detail)
    write('Summary', summary)
    write('Support', costs)
    print('Matched-rights orders:', len(detail), 'subset searches:',
          sum(r['fallback'] for r in detail), 'support fees:', len(costs))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    run()
