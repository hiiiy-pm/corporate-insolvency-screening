"""Independent checks for the sharp consecutive-list bounds.

Use all translations of the price residues rather than cyclic spacings.
Check the probability witness by rational inequalities. In the compact
examples recover every turnover by a monotone two-grade search.
"""
import csv
from fractions import Fraction as F
from math import gcd
from pathlib import Path

BASE = Path(__file__).resolve().parent / 'Evidence' / 'Limits' / 'penny'


def rows(name):
    with (BASE / (name + '.csv')).open(encoding='utf8', newline='') as stream:
        for row in csv.DictReader(stream):
            yield {k: int(v) if v else None for k, v in row.items()}


def official():
    # Multiplicities are in units of K. The required gap is attained exactly.
    groups = [(1, F(1, 50), F(19994, 10**6)),
              (1, F(1, 50), F(19982, 10**6)),
              (8, F(1, 100), F(10003, 10**6))]
    M = sum(n * u for n, u, v in groups)
    assert sum(n * v for n, u, v in groups) == M == F(3, 25)
    assert groups[0][2] - max(g[2] for g in groups[1:]) == M / 10000
    assert F(99, 49) > F(21, 20) ** 2
    penalty = 0
    for n, u, v in groups:
        assert F(20, 21) < v * (1 - u) / (u * (1 - v)) < F(21, 20)
        penalty += n * max(u / v - 1 - F(1, 200), (1 - u) / (1 - v) - 1)
    assert penalty < 0


def profile(row):
    w, m, G, b = [row[t] for t in ('width', 'drop', 'G', 'b')]
    K = row['firms'] // 10
    assert K == 2 * w + m and row['firms'] == 10 * K
    assert gcd(w, m) == 1 and 0 < m <= 8 * w and K - w <= G <= K
    assert b == 9 * G // 10 and G == (10 * b + 8) // 9
    weights = [(K, 2), (G, 3), (K - G, F(3, 2)),
               (w, 3 + F(m, w)), (8 * K - w, 2)]
    assert sum(n for n, z in weights) == 10 * K
    scale = F(3 * K, 25) / sum(n * z for n, z in weights)
    assert all(0 < z * scale < 1 for n, z in weights)
    assert sum(n * z * scale for n, z in weights) == F(3 * K, 25)
    assert (w * (1 + F(m, w)) + (K - w)) / 2 == K - w
    return w, m, G, b


def gain(r, j, w, m, G):
    # Exact maximal gain in units of 1/w for r <= K-w moves.
    low = min(r, j, w)
    return low * (w + m) + min(G, r - low) * w


official()
limits = {}
witnesses = 0
for row in rows('Bounds'):
    q, k, P, s = [row[t] for t in ('allowance', 'k', 'P', 's')]
    a = 300 + q
    assert F(P, s) == F(a, 190) and gcd(P, s) == 1
    # Optimize the least nonnegative gap over every possible shift,
    # expressed directly in pence. The unknown optimum is a multiple of d.
    d = gcd(190, a)
    tight = max(min((h + i * a) % 190 for i in range(k + 1))
                for h in range(0, 190, d))
    assert row['loss'] == tight == (row['H'] - 1) * d
    assert (q, k) not in limits
    limits[q, k] = tight
    if not tight:
        assert all(row[t] is None for t in
                   ('x', 'width', 'drop', 'firms', 'G', 'b', 'first_optimum'))
        continue
    witnesses += 1
    w, m, G, b = profile(row)
    x = row['x']
    # Any position j>0 costs at least (a-190*m/w)*j above budget
    # zero, and the difference is a multiple of d.
    assert a * w > 190 * m and x > 0 and x + s <= w
    target = w * (w + m)
    assert gain(b + x - 1, x - 1, w, m, G) < target
    assert gain(b + x - 1, x, w, m, G) < target <= gain(b + x, x, w, m, G)
    values = []
    for j in range(x, x + s):
        r = -((j * (w + m) - target) // w) + j
        assert gain(r - 1, j, w, m, G) < target <= gain(r, j, w, m, G)
        values.append(a * j + 190 * (r - w - m))
    assert min(values) == d and row['first_optimum'] == x + values.index(d)
    endpoints = [a * (w + m - b), a * w - 190 * m]
    assert min(values[:k + 1] + endpoints) - d == tight

assert len(limits) == 5005 and witnesses == 4938
for k in range(5):
    assert max(limits[q, k] for q in range(1001)) == limits[81, k] == 189 - k

small = list(rows('Examples'))
assert [(r['allowance'], r['width'], r['drop'], r['x']) for r in small] == [
    (0, 715, 1128, 19), (1000, 697, 4768, 19), (81, 2311, 4633, 209)]
for row in small:
    w, m, G, b = profile(row)
    target = (w + m) * w
    q = row['allowance']
    a = 300 + q
    y, r = {}, 0
    for j in range(w, -1, -1):
        while gain(r, j, w, m, G) < target:
            r += 1
            assert r <= G
        y[j] = r
    assert (y[0], y[w]) == (w + m, w)
    assert all(w * y[i] > (w - i) * y[0] + i * y[w] for i in range(1, w))
    x = min(j for j in y if y[j] - j <= b)
    costs = {j: a * j + 190 * v for j, v in y.items() if v - j <= b}
    best = min(costs.values())
    assert x == row['x'] and row['cost'] == best
    assert [j for j in costs if costs[j] == best] == [row['optimum']]
    assert row['amended_cap'] == y[0] - b
    amendments = a * (y[0] - b) + 190 * y[0]
    gaps = [v - best for v in (amendments, costs[w], costs[x], costs[x + 1])]
    assert gaps == [row[t] for t in ('amended_gap', 'right_gap', 'x_gap', 'next_gap')]
    assert min(gaps) == limits[q, 1] == row['loss']

print('Verified 5,005 price bounds, 4,938 protected constructions and three full searches.')
