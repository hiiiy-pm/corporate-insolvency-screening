"""Sharp geometric-prefix losses on the integer allowance grid, in pence.

Enumerate every possible starting cost gap at each reduced price. Take the
farthest maximum slope by direct scans. Store full paths up to the first
minimizer, with horizontal positions relative to x. An empty witness means
the guarantee is exact for every eligible instance at that price.
"""
import csv
from math import gcd
from functools import lru_cache
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'geometry'
SLOTS = 6


def chain(p, s, g):
    """Return all geometric steps before and including gap zero."""
    j = (-g * pow(p, -1, s)) % s
    path = [0]
    while path[-1] < j:
        i = path[-1]
        height = (p * i + g) // s
        drop, run = 0, 1
        for t in range(i + 1, j + 1):
            amount = (p * t + g) // s - height
            if amount * run >= drop * (t - i):
                drop, run = amount, t - i
        path.append(i + run)
    return tuple(path)


@lru_cache(None)
def bounds(p, s):
    """Remove the integer slope before caching. Break ties by smallest g."""
    best = [(0, 0, (0,))] * SLOTS
    for g in range(1, s):
        walk = chain(p, s, g)
        assert (p * walk[-1] + g) % s == 0
        assert len(walk) <= SLOTS
        for k, i in enumerate(walk[:-1]):
            gap = (p * i + g) % s
            if gap > best[k][0]:
                best[k] = (gap, g, walk)
    return best


def records():
    for q in range(1001):
        d = gcd(300 + q, 190)
        p, s = (300 + q) // d, 190 // d
        for k, (gap, g, walk) in enumerate(bounds(p % s, s), 1):
            header = (q, k, p, s, d * gap, g, ' '.join(map(str, walk)))
            if not gap:
                yield header + ('',) * 7
                continue
            w, m = 20 * s * s, 20 * s * p - 1
            x = (pow(p, -1, s) * (g + 1) - 1) % s + 1
            K = 2 * w + m
            def y(i):
                return w + m - m * i // w
            b = y(x) - x
            G = (10 * b + 8) // 9
            assert gcd(w, m) == 1 and w + m <= G <= K and 9 * G // 10 == b
            assert y(x - 1) - (x - 1) > b and y(x) < y(0)
            assert all(y(x) - y(x + t) == (p * t + g) // s for t in range(s))
            j = x + walk[-1]
            def bill(i):
                return (300 + q) * i + 190 * y(i)
            assert bill(x) - bill(j) == d * g and bill(w) >= bill(x)
            assert bill(x + walk[k - 1]) - bill(j) == gap * d
            yield header + (w, m, x, 10 * K, G, b, j)


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    OUT.mkdir(exist_ok=True)
    rows = list(records())
    with (OUT / 'Grid.csv').open('w', encoding='utf8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow('allowance k P s loss g path w m x firms G b first_optimum'.split())
        writer.writerows(rows)
    maxima = [max(r[4] for r in rows if r[1] == k) for k in range(1, SLOTS + 1)]
    assert maxima == [189, 92, 35, 14, 3, 0]
    print('Geometric grid', len(rows), 'bounds,', sum(r[4] > 0 for r in rows),
          'witnesses, worst losses in pence', maxima)


if __name__ == '__main__':
    main()

