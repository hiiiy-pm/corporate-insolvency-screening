"""Sharp losses of consecutive reserve lists. All prices and losses in pence.

No input data. The large witnesses are stored parametrically. For them a
positive lower bound excludes a lower cost anywhere on the remaining edge.
The three small witnesses also admit full enumeration.
"""
import csv
from math import gcd
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'penny'


def write(name, fields, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf8', newline='') as f:
        out = csv.writer(f)
        out.writerow(fields.split())
        out.writerows(rows)


def gaps(P, s, k):
    """Return the longest clockwise spacing and its starting index."""
    if k >= s - 1:
        return 1, 0
    order = sorted(((i * P) % s, i) for i in range(k + 1))
    return max((v - u, i) for (u, i), (v, _) in
               zip(order, order[1:] + [(s, 0)]))


def witness(P, s):
    # w = 1 mod (s+1), P*w = 1 mod s. The two classes are coprime.
    w = 1 + (s + 1) * ((pow(P, -1, s) - 1) % s)
    bound = max(2 * s * (s + 1), 90 * s)
    w += (1 + (bound - w) // (s * (s + 1))) * s * (s + 1)
    m = (P * w - s - 1) // s
    assert P * w - s * m == s + 1 and gcd(m, w) == 1 and w > bound
    return w, m


def profile(w, m, x):
    K = 2 * w + m
    b = w + m - (m * x) // w - x
    G = (10 * b + 8) // 9
    assert 0 < m <= 8 * w and w + m <= G <= K and 9 * G // 10 == b
    return 10 * K, G, b


def bounds():
    for q in range(1001):
        d = gcd(300 + q, 190)
        P, s = (300 + q) // d, 190 // d
        for k in range(5):
            H, i = gaps(P, s, k)
            loss = d * (H - 1)
            if loss == 0:
                yield (q, k, P, s, H, loss) + ('',) * 7
                continue
            w, m = witness(P, s)
            x = s - i
            firms, G, b = profile(w, m, x)
            # Positive for every 1 <= j <= w. One is the global minimum
            # as soon as it occurs among the next s positions.
            def f(j):
                return P * j - s * (m * j // w)
            jstar = x + (pow(P, -1, s) - x) % s
            assert x + k < jstar < 2 * s and f(jstar) == 1
            assert f(w) == s + 1
            assert min(f(j) for j in range(x, x + k + 1)) == H
            yield q, k, P, s, H, loss, w, m, x, firms, G, b, jstar


def examples():
    for q, w, m, x in [(0, 715, 1128, 19), (1000, 697, 4768, 19),
                       (81, 2311, 4633, 209)]:
        firms, G, b = profile(w, m, x)
        y = [w + m - m * j // w for j in range(w + 1)]
        assert gcd(w, m) == 1
        assert next(j for j, r in enumerate(y) if r - j <= b) == x
        # Compute the full price-supported menu from the lower hull.
        stack = []
        for j in range(w + 1):
            while len(stack) > 1:
                a, c = stack[-2:]
                if (y[c] - y[a]) * (j - c) <= (y[j] - y[c]) * (c - a):
                    break
                stack.pop()
            stack.append(j)
        assert stack == [0, w]
        cost = [(300 + q) * j + 190 * r for j, r in enumerate(y)]
        best = min(cost[x:])
        optima = [j for j in range(x, w + 1) if cost[j] == best]
        assert len(optima) == 1
        added = y[0] - b
        amended = (300 + q) * added + 190 * y[0]
        regrets = [v - best for v in (amended, cost[w], cost[x], cost[x + 1])]
        yield (q, w, m, firms, G, b, x, optima[0], best, added, *regrets, min(regrets))


def main():
    OUT.mkdir(exist_ok=True)
    rows = list(bounds())
    small = list(examples())
    write('Bounds', 'allowance k P s H loss width drop x firms G b first_optimum', rows)
    write('Examples', 'allowance width drop firms G b x optimum cost amended_cap '
          'amended_gap right_gap x_gap next_gap loss', small)
    print('Consecutive reserves:', len(rows), 'bounds,', sum(r[5] > 0 for r in rows),
          'witnesses,', len(small), 'enumerated examples.')


if __name__ == '__main__':
    main()

