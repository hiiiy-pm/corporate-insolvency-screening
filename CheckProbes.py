"""Online Appendix S45. Reprice actual lists returned by two point probes.

No input is read from the price-sensitivity program. The grouped frontiers
give the menu and each point reply. All computations use integers or rational
pence, with the same hard feasibility limits and no second approval ceiling.
"""
import csv
from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
from pathlib import Path

TABLES = Path(__file__).resolve().parent / 'Evidence' / 'Release' / 'tables'
DESIGNS = ('main', 'binding', 'band')
RULES = ('Menu', 'P2', 'BothReplies', 'P2andBoth')


def tables(name):
    with (TABLES / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


@lru_cache(maxsize=32768)
def excess(y, candidates):
    # Each line costs t*j + 190*turnover, with t the whole approval
    # charge. A linear piece minus the unrestricted envelope is convex.
    breaks = {Fraction(300), Fraction(1300)}
    for (j, r), (k, s) in combinations(candidates, 2):
        if k != j:
            t = Fraction(190*(r-s), k-j)
            if 300 < t < 1300:
                breaks.add(t)
    best = Fraction(0)
    for t in breaks:
        h, d = t.numerator, t.denominator
        bill = min(h*j + 190*d*r for j, r in candidates)
        target = min(h*j + 190*d*r for j, r in enumerate(y))
        assert bill >= target
        best = max(best, Fraction(bill-target, d))
    return best


def main():
    curves, support = defaultdict(list), defaultdict(set)
    for row in tables('Curves'):
        key, j = row['key'], int(row['j'])
        assert len(curves[key]) == j
        curves[key].append(int(row['moves']))
        if int(row['supported']):
            support[key].add(j)

    totals, calls, missing = Counter(), Counter(), Counter()
    misses, worst = Counter(), Counter()
    for row in tables('Cases'):
        key = row['key']
        y, menu = curves[key], support[key]
        D, H, B = map(int, (row['D'], row['H'], row['b']))
        assert {0, len(y)-1} <= menu
        x = len(y)-1
        for b in range(max(B+1, y[0]-D)):
            tags = []
            if b == B:
                tags.append('main')
            if b < y[0]-D:
                tags.append('binding')
                if 85*(H-D)//100 <= b <= 95*(H-D)//100:
                    tags.append('band')
            if not tags:
                continue
            while x and y[x-1] <= b+D+x-1:
                x -= 1
            if x in menu:
                c = x
            else:
                c = next(j for j in range(x+1, len(y)) if j in menu)
            # For x <= j <= c, if an earlier plan beats c then c also
            # beats the entire suffix. Otherwise a free supported plan
            # attains the optimum. Supplementation of the last earlier
            # support dominates that of every support further left.
            free = {(c, y[c])}
            if x and x != c:
                a = next(j for j in range(x-1, -1, -1) if j in menu)
                u = y[a]-D-b
                if u <= c:
                    free.add((u, y[a]))
            start = min(j for j, _ in free)
            j = start
            paid = set()
            probes = 0
            while probes < 2 and j > 0:
                probes += 1
                if y[j-1] > b+D+j-1:
                    break
                j -= 1
                paid.add((j, y[j]))
            assert j == max(x, start-2)
            final = {(j, y[j])}
            need = not final.issubset(free | paid)
            assert not need or (j == x == start and not paid)
            for tag in tags:
                totals[tag] += 1
                calls[tag] += probes
                missing[tag] += need
            if c == x:
                continue
            for rule, offers in zip(RULES, (free, free | final, free | paid,
                                            free | paid | final)):
                normalized = tuple(sorted((i-x, r-y[x]) for i, r in offers))
                gap = excess(tuple(r-y[x] for r in y[x:c+1]), normalized)
                for tag in tags:
                    misses[tag, rule] += gap > 0
                    worst[tag, rule] = max(worst[tag, rule], gap)
                if 'main' in tags and rule == 'BothReplies' and gap:
                    assert (key, x, y[x], gap) == ('RA2026', 5, 340, 190)
                    assert (x, 341) in free
    # Expected misses and worst single-case weighted excesses in pence.
    expected = {
        'main': (198, 106, 1, [6, 0, 1, 0], [1650, 0, 190, 0]),
        'binding': (89052, 106717, 2469, [19507, 5031, 7307, 4933],
                    [31290, 25530, 25530, 25530]),
        'band': (6692, 7551, 118, [594, 68, 153, 67], [3460, 1460, 1460, 1460])
    }
    print('Design, comparisons, probes, final lists absent after probes')
    print('Rule, misses, maximum weighted excess in pence')
    for tag in DESIGNS:
        output = (totals[tag], calls[tag], missing[tag],
                  [misses[tag, rule] for rule in RULES],
                  [worst[tag, rule] for rule in RULES])
        assert output == expected[tag], (tag, output)
        print(tag, *output[:3], sep=', ')
        for rule in RULES:
            print('  '+rule, misses[tag, rule], worst[tag, rule], sep=', ')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()
