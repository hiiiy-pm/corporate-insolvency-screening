"""Independent prefix reduction for the empirical pooled evidence orders.

Run python -B PrefixAudit.py [REPLICATION_ROOT]. No third-party packages,
production solver imports or output files are needed. The default root is
the directory containing this program. The calculation starts with the
grouped curves, execution plans and the S62 audit thresholds for positive
losses. It does not re-estimate forecasts or choose interchangeable witnesses.

Compute all bills before reading pathaudit/Orders.csv. Verify both the
shared-point and the separate-charge optima. Fail if the prefix condition
does not hold: this is a restricted comparator, not a general solver.
"""
import argparse
import csv
from collections import Counter, defaultdict
from fractions import Fraction as F
from math import ceil
from pathlib import Path


LOW, HIGH = F(300, 190), F(1300, 190)
FEES = (1, 2, 4, 8)


def read(root, name):
    with (root / 'Evidence' / (name + '.csv')).open(
            encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def hull(y):
    """Keep all lower-hull points, including collinear ties."""
    indices = []
    for j, value in enumerate(y):
        while len(indices) >= 2:
            a, b = indices[-2:]
            if (y[b] - y[a]) * (j - b) <= (value - y[b]) * (b - a):
                break
            indices.pop()
        indices.append(j)
    return indices


def inputs(root):
    curves, menus = defaultdict(list), defaultdict(list)
    for row in read(root, 'Release/tables/Curves'):
        key, j = row['key'], int(row['j'])
        assert j == len(curves[key])
        curves[key].append(int(row['moves']))
        if int(row['supported']):
            menus[key].append(j)
    plans, targets = defaultdict(dict), defaultdict(dict)
    for row in read(root, 'Limits/ceilings/Plans'):
        if row['design'] == 'main':
            key, j = row['key'], int(row['U'])
            assert j not in plans[key]
            plans[key][j] = F(row['exact']), set(map(int, row['exact_lists'].split()))
    for row in read(root, 'Limits/jointaudit/Intervals'):
        if row['target'] == 'audit':
            key, j = row['key'], int(row['j'])
            assert j not in targets[key] and int(row['height']) == curves[key][j]
            targets[key][j] = int(row['threshold']), bool(int(row['mandatory']))
    for row in read(root, 'Release/tables/Cases'):
        key = row['key']
        y = curves[key]
        assert all(a >= b for a, b in zip(y, y[1:]))
        support = hull(y)
        assert support == menus[key]
        u = int(row['D']) + int(row['b'])
        x = next(j for j, value in enumerate(y) if value <= u + j)
        assert x == int(row['exact'])
        jobs = plans.pop(key)
        assert set(jobs) == set(range(x, len(y)))
        yield key, y, support, u, x, jobs, targets.get(key, {})
    assert not plans


def requirements(y, support, u, x, jobs, targets, scope, evidence):
    """Apply the S62/S65 disclosure rule before testing the prefix property."""
    fixed = set()
    for loss, lists in jobs.values():
        if scope == 'all' or bool(loss) == (scope == 'positive'):
            fixed.update(lists)
    if scope == 'positive':
        fixed.update(j for j, (_, required) in targets.items() if required)
    assert fixed.isdisjoint(support) and (x in support or x in fixed)
    # For U=j with zero loss, the relevant maximum is at the lowest price.
    demand = {}
    best = None
    for j in range(x, len(y)):
        cost = 300 * j + 190 * y[j]
        best = min(cost, best) if best is not None else cost
        demand[j] = ceil(F(best - 300 * j, 190))
    # A job has the point interval [j,end], edge [a,c], and threshold d.
    pending = {}
    for k, (a, c) in enumerate(zip(support, support[1:])):
        right_bound = y[c]
        for j in range(c - 1, a, -1):
            if j in fixed:
                right_bound = y[j]
                continue
            if j < x:
                d = u + j + 1
            elif scope == 'positive':
                if j not in targets:
                    continue
                d = targets[j][0]
            elif jobs[j][0]:
                # The removed positive ceiling is certified at its chord
                # price by the next zero-loss request (S65).
                assert scope == 'zero' and not jobs[j + 1][0]
                assert LOW <= F(y[a] - y[c], c - a) <= HIGH
                d = y[j]
            else:
                d = demand[j]
            bound = right_bound
            if evidence == 'support':
                if k > 0:
                    p = support[k - 1]
                    bound = max(bound, y[a] + ceil(F((y[a] - y[p]) * (j - a), a - p)))
                if k + 2 < len(support):
                    q = support[k + 2]
                    bound = max(bound, y[c] + ceil(F((y[q] - y[c]) * (j - c), q - c)))
            assert bound <= y[j] and d <= y[j]
            if bound < d:
                end = j
                while end + 1 < c and y[end + 1] >= d:
                    end += 1
                pending[j] = (end, a, c, d)
    return fixed, pending


def price_menu(y, support, pending):
    """Use exact open cells. Test the actual lower boundary separately."""
    cuts = {LOW, HIGH}
    intervals = {}
    for j, (_, _, _, d) in pending.items():
        left = max(F(d - 1 - y[i], i - j) for i in support if i > j)
        right = min(F(y[i] - d + 1, j - i) for i in support if i < j)
        intervals[j] = left, right
        if max(left, LOW) < min(right, HIGH):
            cuts.update((max(left, LOW), min(right, HIGH)))
    hits_low = {j for j, (l, r) in intervals.items() if l < LOW < r}
    # Every interval active at both cells is active everywhere in between.
    # A proper superset elsewhere therefore implies a proper superset next
    # door, after consecutive equal cells have been merged.
    cells = []
    cuts = sorted(cuts)
    for start, stop in zip(cuts, cuts[1:]):
        t = (start + stop) / 2
        cover = {j for j, (l, r) in intervals.items() if l < t < r}
        if not cells or cells[-1][1] != cover:
            cells.append((t, cover))
    menu = [(t, cover) for k, (t, cover) in enumerate(cells)
            if cover and not (k and cover < cells[k - 1][1])
            and not (k + 1 < len(cells) and cover < cells[k + 1][1])]
    assert len(menu) <= len(pending)
    return menu, hits_low


def components(pending):
    """Connected components of the intersection graph of point intervals."""
    group, last = [], -1
    for j in sorted(pending):
        if group and j > last:
            yield group
            group = []
        group.append(j)
        last = max(last, pending[j][0])
    if group:
        yield group


def buy_points(ordered, pending, hit):
    """Minimum residual point order by the earliest right endpoint."""
    paid = []
    for j in ordered:
        if j not in hit and (not paid or paid[-1] < j):
            paid.append(pending[j][0])
    return paid


def reduce_to_penalties(y, pending, menu, hits_low):
    """Convert each nonsingleton component independently to prefix penalties.

    Number real prices 1,...,h. Missing a price interval costs one. For an
    overlapping component, the minimum price purchased is the only relevant
    one because all nonempty eligible price intervals contain LOW. Set
    k=h+1 if no price is purchased. Its point bill m(k) is nondecreasing:
    charge m(1) unconditionally and m(i+1)-m(i) copies of [1,i] for i<=h.
    This substitution preserves cost for every price subset. An isolated
    point interval simply costs one if its own price interval is missed.
    """
    shared, separate = [], []
    stats, edges = Counter(), set()
    coverage = [cover for _, cover in menu]
    for group in components(pending):
        penalties = []
        for j in group:
            eligible = [i for i, hit in enumerate(coverage, 1) if j in hit]
            if eligible:
                assert eligible == list(range(eligible[0], eligible[-1] + 1))
                penalties.append((eligible[0], eligible[-1]))
            else:
                penalties.append((1, 0))  # No price can meet this requirement.
        separate.extend(penalties)
        if len(group) == 1:
            shared.extend(penalties)
            continue
        a, c = pending[group[0]][1:3]
        assert all(pending[j][1:3] == (a, c) for j in group)
        assert F(y[a] - y[c], c - a) < LOW, 'Unexpected empirical slope'
        assert all(j in hits_low or r == 0 for j, (_, r) in zip(group, penalties)), (
            'A component contains a nonempty nonprefix price interval', group)
        assert all(l == 1 for l, _ in penalties)
        edges.add((a, c))
        stats['components'] += 1
        stats['overlap'] += len(group)
        stats['low'] += sum(j in hits_low for j in group)
        ordered = sorted(group, key=lambda j: pending[j][0])
        m = [len(buy_points(ordered, pending, hit)) for hit in coverage + [set()]]
        shared.extend([(1, 0)] * m[0])
        for i, (before, after) in enumerate(zip(m, m[1:]), 1):
            assert after >= before
            shared.extend([(1, i)] * (after - before))
    stats['edges'] = len(edges)
    stats['screens'] = int(bool(edges))
    stats['requirements'] = len(pending)
    stats['transferable'] = sum(j < end for j, (end, *_rest) in pending.items())
    return shared, separate, stats


def penalized_intervals(intervals, fee):
    """Exact single-axis DP, checked by an integer packing on that axis.

    Process penalties by last eligible price. If uncovered, skip and pay
    one or buy its right endpoint: moving a new purchase there cannot
    lose coverage of a later interval. A state stores the last price.
    A separate sweep keeps at most 'fee' simultaneous marks. Each price
    can pay for at most 'fee' marks, each missed penalty for at most one.
    These marks apply to the transformed problem, not to the original jobs.
    """
    states = {0: (0, ())}
    for left, right in sorted(intervals, key=lambda q: q[1]):
        updated = {}
        for last, (cost, purchases) in states.items():
            updated[last] = (cost + int(last < left), purchases)
        if right:
            offers = [(cost + fee, purchases + (right,))
                      for last, (cost, purchases) in states.items() if last < left]
            if right in updated:
                offers.append(updated[right])
            if offers:
                updated[right] = min(offers)
        states = updated
    cost, prices = min(states.values())
    marks, active = 0, []
    for left, right in sorted(intervals):
        marks += 1
        if not right:
            continue
        active = [r for r in active if r >= left] + [right]
        if len(active) > fee:
            active.remove(max(active))
            marks -= 1
    assert cost == marks
    return cost, prices


def calculate(root):
    bills, stats, sizes = {}, defaultdict(Counter), Counter()
    for key, y, support, u, x, jobs, targets in inputs(root):
        for scope in ('all', 'zero', 'positive'):
            if scope != 'all' and not any(bool(r) == (scope == 'positive') for r, _ in jobs.values()):
                continue
            for evidence in ('point', 'support'):
                fixed, pending = requirements(y, support, u, x, jobs, targets, scope, evidence)
                menu, hits_low = price_menu(y, support, pending)
                shared, separate, counts = reduce_to_penalties(y, pending, menu, hits_low)
                stats[scope, evidence].update(counts)
                if scope == 'all' and pending:
                    sizes[len(menu)] += len(FEES)
                ordered = sorted(pending, key=lambda j: pending[j][0])
                for fee in FEES:
                    cost, indices = penalized_intervals(shared, fee)
                    independent, _ = penalized_intervals(separate, fee)
                    # Lift the transformed price choice back to actual point
                    # purchases. Re-evaluate each price on the entire curve.
                    covered = set()
                    for i in indices:
                        rate, hits = menu[i - 1]
                        value = min(z + rate * j for j, z in enumerate(y))
                        assert hits == {j for j, (_, _, _, d) in pending.items()
                                        if value - rate * j > d - 1}
                        covered.update(hits)
                    points = buy_points(ordered, pending, covered)
                    assert all(j in covered or any(j <= i <= pending[j][0] for i in points)
                               for j in pending)
                    assert cost == fee * len(indices) + len(points) <= independent
                    tag = key, scope, evidence, fee
                    assert tag not in bills
                    bills[tag] = (len(fixed) + cost, len(fixed) + independent,
                                  len(fixed), len(pending), len(menu))
    return bills, stats, sizes


def compare(root, bills, stats, sizes):
    """Only this final step reads the stored S68 comparison results."""
    totals = defaultdict(Counter)
    for row in read(root, 'Limits/pathaudit/Orders'):
        key, scope, evidence, fee = row['key'], row['scope'], row['evidence'], int(row['alpha'])
        tag = key, scope, evidence, fee
        actual = bills.pop(tag)
        expected = tuple(int(row[k]) for k in ('optimum', 'separate_point', 'fixed', 'requirements', 'h'))
        assert actual == expected, (tag, actual, expected)
        optimum, separate, *_ = actual
        group = totals[scope, evidence, fee]
        group.update(bills=1, optimum=optimum, separate=separate, gains=int(separate > optimum))
        if int(row['greedy']) > optimum:
            group['greedy_gaps'] += 1
            group['gaps_with_gains'] += int(separate > optimum)
    assert not bills
    print('Point-interval components (count each screen once per scope and disclosure)')
    columns = ('requirements', 'transferable', 'overlap', 'low', 'components', 'edges', 'screens')
    print('scope evidence', *columns)
    for group, counts in stats.items():
        print(*group, *(counts[k] for k in columns))
    print('Nonempty full pools by maximal price count:', dict(sorted(sizes.items())))
    print('scope evidence fee bills shared separate cheaper_with_sharing greedy_gaps gaps_with_gains')
    checked = Counter()
    for group, counts in totals.items():
        checked[group[0]] += counts['bills']
        print(*group, *(counts[k] for k in ('bills', 'optimum', 'separate', 'gains',
                                           'greedy_gaps', 'gaps_with_gains')))
    assert checked == {'all': 1584, 'zero': 1584, 'positive': 24}
    print('All shared and separate charges agree:', sum(checked.values()), 'bills', dict(checked))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O so verification assertions are enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', type=Path, default=Path(__file__).resolve().parent)
    package = parser.parse_args().root.resolve()
    compare(package, *calculate(package))
