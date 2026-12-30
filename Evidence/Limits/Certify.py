"""Retrospective adaptive certification on Y. Run after Reuse.py.

A request opens one saved search at a cap. It supplies the affine inequality,
and at 792 a grouped feasible list. Seconds are charged from the archive, not
measured here. The policy sees only the current upper and lower bounds.
"""
import argparse
import csv
from statistics import median
from time import perf_counter_ns
import gzip
import json
from fractions import Fraction as Q
from itertools import combinations
from math import ceil
from pathlib import Path
from Fine import get, population

base = Path(__file__).resolve().parent
src = base.parent / 'Release'
out = base / 'certify'


def save(name, rows):
    out.mkdir(exist_ok=True)
    with (out / (name + '.csv')).open('w', newline='', encoding='utf8') as fd:
        w = csv.DictWriter(fd, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def intervals(upper, pending):
    """Real slopes compatible with certifying U[d] from below. All d interior here."""
    return {d: (max(Q(upper[d]-1-v, j-d) for j, v in upper.items() if j > d),
                min(Q(v+1-upper[d], d-j) for j, v in upper.items() if j < d))
            for d in pending}


def disjoint_family(ranges):
    # Stab just below the least upper endpoint, preserving strict inequalities.
    remaining = set(ranges)
    records = []
    while remaining:
        d = min(remaining, key=lambda j: (ranges[j][1], j))
        right = ranges[d][1]
        group = {j for j in remaining if ranges[j][0] < right}
        slope = (right + max(ranges[j][0] for j in group)) / 2
        assert all(ranges[j][0] < slope < ranges[j][1] for j in group)
        records.append(dict(d=d, left=str(ranges[d][0]), right=str(right),
                            abstract_slope=str(slope), covers=' '.join(map(str, sorted(group)))))
        remaining -= group
    assert all(ranges[i['d']][1] <= ranges[j['d']][0] for i, j in combinations(records, 2))
    return records


def choose(policy, lower, upper):
    pending = sorted(d for d in upper if lower[d] < upper[d])
    if policy == 'ascending':
        return pending[0]
    if policy == 'descending':
        return pending[-1]
    if policy == 'longest':
        runs = []
        for d in pending:
            if not runs or runs[-1][-1]+1 != d:
                runs.append([])
            runs[-1].append(d)
        run = max(runs, key=len)
        return run[(len(run)-1)//2]
    if policy == 'overlap':
        ranges = intervals(upper, pending)

        def priority(d):
            a, b = ranges[d]
            n = sum(max(a, c) < min(b, e) for c, e in ranges.values())
            return n, upper[d]-lower[d], -d

        return max(pending, key=priority)
    raise ValueError(policy)


def main(repetitions=0):
    packets, _, prior, _, bound, _, gain, goal = population()
    starts = get(base/'reuse'/'Start.csv')
    initial_lo = {int(v['d']): int(v['lower']) for v in starts}
    initial_hi = {int(v['d']): int(v['upper']) for v in starts}
    caps = sorted(initial_hi)
    assert caps == list(range(768, 1011))
    assert all(initial_lo[d] == bound(prior, d) <= initial_hi[d] for d in caps)
    tasks = [d for d in caps if initial_lo[d] < initial_hi[d]]
    cuts = json.loads(gzip.decompress((src/'Cuts.json.gz').read_bytes()))['cuts']
    bank = {v['cap']: v for v in cuts if v['source'] == 'new'}
    assert len(tasks) == 20 and sorted(bank) == tasks
    receipts = {int(v['d']): v for v in get(src/'Receipts.csv') if v['source'] == 'new'}
    last = packets['last']
    assert last['cap'] == 792

    def charge(d):
        ms = Q(str(bank[d]['seconds'])) * 1000
        assert ms.denominator == 1
        return int(ms)

    def line(d):
        v, check = bank[d], receipts[d]
        a, b = Q(v['A']), Q(v['B'])
        assert int(check['checked']) and a == Q(check['intercept']) and b == Q(check['slope'])
        return {j: ceil(a-b*j) for j in caps}

    def decisions(x):
        # r_d - d strictly decreases. Intersect the 394 revision budgets in one pass.
        j = caps[-1]
        ans = {}
        for b in range(394):
            while j > caps[0] and x[j-1] - j + 1 <= b:
                j -= 1
            assert x[j] - j <= b
            ans[b] = j
        return ans

    trace, summary = [], []

    def simulate(policy, schedule=None):
        lo, hi = dict(initial_lo), dict(initial_hi)
        requested = []
        ms = prices = 0

        def log(d):
            dl, du = decisions(lo), decisions(hi)
            assert all(dl[b] <= du[b] for b in dl)
            row = dict(policy=policy, count=len(requested), request=d,
                       archive_ms=ms, prices=prices, caps_proved=sum(lo[i] == hi[i] for i in caps),
                       budgets_proved=sum(dl[b] == du[b] for b in dl),
                       residual=sum(hi[i]-lo[i] for i in caps))
            trace.append(row)
            return row

        row = log(0)
        while (len(requested) < len(schedule) if schedule is not None else lo != hi):
            d = schedule[len(requested)] if schedule is not None else choose(policy, lo, hi)
            assert d not in requested
            requested.append(d)
            ms += charge(d)
            prices += bank[d]['terms']
            new = line(d)
            lo = {j: max(lo[j], new[j]) for j in caps}
            if d == last['cap']:
                assert gain(last, d, lo[d]) >= goal
                for j in caps:
                    if j >= d:
                        hi[j] = min(hi[j], lo[d])
            assert lo[d] == hi[d] and all(lo[j] <= hi[j] for j in caps)
            row = log(d)
        assert lo == hi
        summary.append({k: v for k, v in row.items() if k != 'request'} |
                       {'sequence': ' '.join(map(str, requested))})
        return lo

    # All choices above depend only on currently exposed bounds. No access to final labels.
    solutions = [simulate(rule) for rule in ['ascending', 'descending', 'longest', 'overlap']]
    optimum = simulate('batch', tasks)
    assert all(s == optimum for s in solutions)
    assert optimum == {int(z['d']): int(z['new_upper']) for z in get(src/'tables'/'Certified.csv')}

    # Retrospective lower bound for any envelope of valid affine lines over this cap domain.
    affected = [d for d in tasks if initial_lo[d] < optimum[d]]
    assert len(affected) == 19
    ranges = intervals(optimum, affected)
    records = disjoint_family(ranges)
    size = len(records)
    assert size == 6
    save('SlopePacking', records)
    save('Intervals', [dict(d=d, left=str(left), right=str(right)) for d, (left,right) in ranges.items()])

    # Relax a cut that splits a grouped score block to the END of that block.
    # This enlarges the substitution set. A negative margin still rules out that list.
    K = 12223
    L = set(range(K))
    ends = [sorted(end for end, _ in side) for side in packets['blocks']]
    d0 = last['cap']
    tests = []
    for d in tasks:
        S = set(bank[d]['proof']['sel'])
        assert len(S) == K
        limits = [sorted(K-i for i in L-S), sorted(i-K+1 for i in S-L)]
        relaxed = [[next(x for x in ends[j] if x >= t) for t in vals] for j, vals in enumerate(limits)]
        if d == d0:
            assert limits == relaxed == last['cuts']
        score = gain({'cuts': relaxed}, d0, optimum[d0])
        assert (d == d0) == (score is not None and score >= goal)
        tests.append(dict(d=d, substitutions=len(limits[0]), relaxed=int(relaxed != limits),
                          enough_slots=int(score is not None), margin='NA' if score is None else score-goal))
    save('WitnessCheck', tests)

    # Only the search at d0 supplies the witness. Its bound covers no required increase.
    masks = {}
    for d in tasks:
        values = line(d)
        assert all(values[i] <= optimum[i] for i in caps)
        masks[d] = sum(1 << t for t, i in enumerate(affected) if values[i] == optimum[i])
    assert masks[d0] == 0
    full = (1 << len(affected)) - 1
    covers = []
    for chosen in combinations([d for d in tasks if masks[d]], size):
        mask = 0
        for d in chosen:
            mask |= masks[d]
        if mask == full:
            covers.append((sum(charge(d) for d in chosen), chosen))
    assert covers
    ms, selected = min(covers)
    assert simulate('posthoc', sorted((*selected, d0))) == optimum
    assert len(covers) and ms == 98975 and ms+charge(d0) == 121914
    save('Schedules', summary)
    save('Progress', trace)
    print('Slope packing', records)
    print('Minimum-cardinality covers, before adding witness', len(covers))
    for row in summary:
        print(row)

    # Optional wall time for the public replay, with loaded data. Includes scheduling,
    # witness matching, line arithmetic, tracing and intermediate budget checks.
    # Never add these durations to archived search charges as if measured together.
    if repetitions:
        print('Grouped replay only, milliseconds, median of', repetitions, 'repetitions.')
        plans = [(row['policy'], list(map(int, row['sequence'].split()))
                  if row['policy'] in ('batch', 'posthoc') else None) for row in summary]
        times = {rule: [] for rule, _ in plans}
        for i in range(repetitions):
            start = i % len(plans)
            for rule, schedule in plans[start:] + plans[:start]:
                t = perf_counter_ns()
                result = simulate(rule, schedule)
                times[rule].append((perf_counter_ns()-t) / 1e6)
                assert result == optimum
                trace.clear()
                summary.clear()
        for rule, values in times.items():
            print(rule, round(median(values), 3), 'raw', values)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--measure', type=int, default=0, metavar='REPEATS',
                        help='Also print in-memory grouped replay timings, with the ordinary run as warmup')
    options = parser.parse_args()
    if options.measure < 0:
        parser.error('Specify a nonnegative repeat count')
    main(options.measure)

