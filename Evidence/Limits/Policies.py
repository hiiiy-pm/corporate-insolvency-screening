"""Exact random-policy costs and paired archive sensitivity on Y.

Run python -B Limits/Policies.py after Limits/Certify.py from Evidence.
Every policy receives only current bounds. Search records enter only the
transition and cost functions. 'posthoc' is the full-information cover.
The endpoint rule was devised after inspecting Y and is exploratory.
"""
import csv
import gzip
import json
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from math import ceil, comb
from pathlib import Path

from Certify import intervals, get, population

HERE = Path(__file__).resolve().parent
OUT = HERE / 'policies'
SRC = HERE.parent / 'Release'
RULES = ('uniform', 'ascending', 'descending', 'gap', 'longest', 'overlap', 'ties', 'endpoint')


def save(name, rows):
    OUT.mkdir(exist_ok=True)
    with (OUT / (name + '.csv')).open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


@cache
def neighbours(upper, tasks):
    # Cache only features of the currently visible upper bounds.
    ranges = intervals(dict(upper), tasks)
    return {i: {j for j, (a, b) in ranges.items() if max(a, l) < min(b, r)}
            for i, (l, r) in ranges.items()}


def actions(rule, upper, tasks, gaps, turn):
    """No future lines, witnesses, times, counts or final labels are inputs."""
    gap = {d: g for d, g in zip(tasks, gaps) if g}
    pending = tuple(gap)
    if rule == 'uniform':
        return pending
    if rule == 'ascending':
        return pending[:1]
    if rule == 'descending':
        return pending[-1:]
    if rule == 'gap':
        return (max(pending, key=gap.get),)
    if rule == 'longest':
        runs = []
        for d in pending:
            if not runs or d != runs[-1][-1] + 1:
                runs.append([])
            runs[-1].append(d)
        run = max(runs, key=len)
        return (run[(len(run)-1)//2],)
    overlap = neighbours(upper, tasks)
    rank = {d: (len(overlap[d].intersection(gap)), gap[d]) for d in pending}
    best = max(rank.values())
    tied = tuple(d for d in pending if rank[d] == best)
    if rule == 'ties':
        return tied
    if rule == 'overlap':
        return tied[:1]
    if rule == 'endpoint':
        # Alternate smallest/largest cap on successive requests. Reset at each start.
        return tied[-1:] if turn else tied[:1]
    raise ValueError(rule)


def main():
    packets, _, prior, _, bound, _, gain, goal = population()
    starts = get(HERE/'reuse'/'Start.csv')
    lo = {int(z['d']): int(z['lower']) for z in starts}
    hi = {int(z['d']): int(z['upper']) for z in starts}
    assert sorted(hi) == list(range(768, 1011))
    assert all(bound(prior, d) == lo[d] <= hi[d] for d in hi)
    tasks = tuple(sorted(d for d in hi if lo[d] < hi[d]))
    cuts = json.loads(gzip.decompress((SRC/'Cuts.json.gz').read_bytes()))['cuts']
    bank = {v['cap']: v for v in cuts if v['source'] == 'new'}
    receipts = {int(v['d']): v for v in get(SRC/'Receipts.csv') if v['source'] == 'new'}
    last = packets['last']
    w = last['cap']
    assert len(tasks) == 20 and tasks == tuple(sorted(bank))
    assert gain(last, w, lo[w]) >= goal
    after = {d: min(v, lo[w]) if d >= w else v for d, v in hi.items()}
    assert [d for d in hi if after[d] < hi[d]] == [w]
    uppers = tuple(tuple(sorted(v.items())) for v in (hi, after))
    ms, prices, limits = {}, {}, {}
    for d, cut in bank.items():
        r = receipts[d]
        a, b = Q(cut['A']), Q(cut['B'])
        assert int(r['checked']) and Q(r['intercept']) == a and Q(r['slope']) == b
        line = {j: ceil(a-b*j) for j in hi}
        assert all(line[j] <= after[j] for j in hi)
        # State = all remaining gaps, including partial progress at 771.
        # Only the witness changes an upper bound. No line improves lo[w].
        limits[d] = tuple(0 if j == d == w else hi[j]-line[j] for j in tasks)
        assert limits[d][tasks.index(d)] == 0
        duration = 1000 * Q(str(cut['seconds']))
        assert duration.denominator == 1
        ms[d], prices[d] = int(duration), int(cut['terms'])
    initial = tuple(hi[d]-lo[d] for d in tasks)
    terminal = (0,) * len(tasks)
    assert after == {int(z['d']): int(z['new_upper']) for z in get(SRC/'tables'/'Certified.csv')}

    @cache
    def advance(state, d):
        return tuple(min(x, y) for x, y in zip(state, limits[d]))

    def choices(rule, state, turn):
        upper = uppers[int(state[tasks.index(w)] == 0)]
        return actions(rule, upper, tasks, state, turn)

    @cache
    def solve(rule, state, turn=0):
        """Return the exact count mass function, expected archive ms and prices."""
        if state == terminal:
            return (Q(1),), Q(0), Q(0)
        options = choices(rule, state, turn)
        prob = [Q(0)]
        clock = calls = Q(0)
        for d in options:
            child = advance(state, d)
            assert child.count(0) > state.count(0)
            p, t, c = solve(rule, child, 1-turn if rule == 'endpoint' else 0)
            while len(prob) <= len(p):
                prob.append(Q(0))
            for i, mass in enumerate(p, 1):
                prob[i] += mass
            clock += ms[d] + t
            calls += prices[d] + c
        n = len(options)
        assert sum(prob) == n
        return tuple(x/n for x in prob), clock/n, calls/n

    @cache
    def means(rule, state):
        p, t, c = solve(rule, state)
        return sum(i*x for i, x in enumerate(p)), t, c

    @cache
    def hindsight(state):
        """Separate minimum costs for the full-information archive.

        Include every effective record, even at a cap already proved. Inherited
        records cannot change the state twice. Costs are componentwise minima,
        which can in principle be attained by different covers.
        """
        if state == terminal:
            return 0, 0, 0
        candidates = []
        for d in tasks:
            child = advance(state, d)
            if child != state:
                n, t, c = hindsight(child)
                candidates.append((1+n, ms[d]+t, prices[d]+c))
        return tuple(map(min, zip(*candidates)))

    def forward(rule):
        # Accumulate unconditional probabilities by request depth in the
        # forward direction as a separate check of the backward recursions.
        mass = {initial: Q(1)}
        p, requests = [], Counter()
        while mass:
            p.append(mass.pop(terminal, Q(0)))
            successors = Counter()
            for state, q in mass.items():
                options = choices(rule, state, (len(p)-1) % 2)
                for d in options:
                    requests[d] += q/len(options)
                    successors[advance(state, d)] += q/len(options)
            mass = successors
        assert tuple(p) == solve(rule, initial)[0]
        assert all(0 <= q <= 1 for q in requests.values())
        assert requests[w] == 1
        cost = (sum(requests.values()), sum(ms[d]*requests[d] for d in tasks),
                sum(prices[d]*requests[d] for d in tasks))
        assert cost == means(rule, initial)
        return requests

    print('Componentwise minima in hindsight', hindsight(initial))
    references = {r['policy']: r for r in get(HERE/'certify'/'Schedules.csv')}
    summary, distribution, acquisitions = [], [], []
    for rule in ('batch', *RULES, 'posthoc'):
        seq = []
        if rule in ('batch', 'posthoc'):
            seq = list(map(int, references[rule]['sequence'].split()))
            p = (Q(0),)*len(seq) + (Q(1),)
        else:
            p = solve(rule, initial)[0]
            if rule not in ('uniform', 'ties'):
                state = initial
                while state != terminal:
                    d, = choices(rule, state, len(seq) % 2)
                    seq.append(d)
                    state = advance(state, d)
        if seq:
            state = initial
            for d in seq:
                state = advance(state, d)
            assert state == terminal and len(seq) == len(set(seq))
            costs = (len(seq), sum(ms[d] for d in seq), sum(prices[d] for d in seq))
            if rule in references:
                assert costs == tuple(int(references[rule][key]) for key in ('count', 'archive_ms', 'prices'))
            if rule in RULES:
                assert costs == means(rule, initial)
        else:
            costs = means(rule, initial)
        requests = forward(rule) if rule in RULES else Counter(seq)
        for d in tasks:
            acquisitions.append(dict(policy=rule, cap=d, probability=float(requests[d]),
                                     fraction=str(requests[d]), archive_ms=ms[d], prices=prices[d]))
        assert sum(p) == 1 and next(i for i, mass in enumerate(p) if mass) >= 7
        row = dict(policy=rule, count=float(costs[0]), archive_ms=float(costs[1]),
                   prices=float(costs[2]), **{f'p{i}': float(p[i]) if i < len(p) else 0.0
                                             for i in range(7, 12)},
                   sequence=' '.join(map(str, seq)), exact_count=str(costs[0]),
                   exact_ms=str(costs[1]), exact_prices=str(costs[2]))
        summary.append(row)
        for i, mass in enumerate(p):
            if mass:
                distribution.append(dict(policy=rule, count=i, mass=float(mass), fraction=str(mass)))
        print(rule, *costs, seq)
    save('Summary', summary)
    save('Distribution', distribution)
    save('Acquisition', acquisitions)

    # Enumerate every inherited subset by multiplicity, including records
    # that are redundant given others. The order of pointwise minima commutes.
    subsets = Counter({(0, initial): 1})
    for d in tasks:
        more = Counter()
        for (k, state), multiplicity in subsets.items():
            more[k+1, advance(state, d)] += multiplicity
        subsets.update(more)
    assert sum(subsets.values()) == 2**20
    coverage = []
    for k in range(21):
        starts = {s: m for (n, s), m in subsets.items() if n == k}
        total = sum(starts.values())
        assert total == comb(20, k)
        proved = sum((223 + s.count(0))*m for s, m in starts.items())
        best = [sum(hindsight(s)[j]*m for s, m in starts.items())/total for j in range(3)]
        for rule in RULES:
            sums = [Q(0)] * 3
            win = loss = optimal = 0
            for s, m in starts.items():
                values = means(rule, s)
                for j, value in enumerate(values):
                    sums[j] += m*value
                baseline = means('longest', s)[0]
                assert all(x >= y for x, y in zip(values, hindsight(s)))
                optimal += m*(values[0] == hindsight(s)[0])
                win += m*(values[0] < baseline)
                loss += m*(values[0] > baseline)
            n, t, c = (float(x/total) for x in sums)
            coverage.append(dict(known=k, subsets=total, proved=proved/total, policy=rule,
                                 count=n, archive_ms=t, prices=c, states=len(starts),
                                 fewer_than_longest=win, more_than_longest=loss,
                                 min_count=best[0], min_archive_ms=best[1], min_prices=best[2],
                                 mean_count_optimal=optimal, total_count=k+n, total_archive_ms=k*sum(ms.values())/20+t,
                                 total_prices=k*sum(prices.values())/20+c))
    save('Coverage', coverage)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable the checks.')
    main()
