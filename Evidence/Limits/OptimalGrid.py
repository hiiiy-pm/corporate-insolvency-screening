"""Arbitrary k-place reserves, one clipped endpoint and whole-penny allowances.

All finite comparisons are integer calculations. Explicit lower-bound
examples use the two-grade probability construction in the appendix.
Continuous examples use exact fractions without expanding their populations.
The only observed inputs are Release/tables/Cases.csv and Curves.csv.
"""
import csv
from collections import Counter, defaultdict
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations
from math import gcd
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'optimum'
SOURCE = ROOT.parent / 'Release' / 'tables'
# Offset 380 forces the initial budget in a complete residue problem.
# Integer offsets 191..379 are redundant once it is present.
OFFSETS = np.array([*range(191), 380], dtype=np.int64)
RATES = np.arange(300, 1301, dtype=np.int64)


def joined(seq):
    return ' '.join(map(str, seq))


def read(folder, name):
    with (folder / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def write(name, records):
    with (OUT / (name + '.csv')).open('w', newline='', encoding='utf8') as f:
        out = None
        for row in records:
            if out is None:
                out = csv.DictWriter(f, fieldnames=list(row))
                out.writeheader()
            out.writerow(row)


def decision(loss, free, k, radius):
    """Return either a feasible cover or k+1 incompatible price indices.

    Each row of loss is convex in price. At the leftmost uncovered price
    take the eligible row reaching farthest right. Free rows are always
    available. The packing uses the first uncovered price at each purchase.
    """
    uncovered = np.flatnonzero(free > radius) if free is not None else None
    start = 0
    chosen, packing = [], []
    while start < loss.shape[1]:
        if uncovered is not None:
            a = int(np.searchsorted(uncovered, start))
            if a == len(uncovered):
                break
            start = int(uncovered[a])
        packing.append(start)
        if len(packing) > k:
            return None, packing
        options = np.flatnonzero(loss[:, start] <= radius)
        assert len(options)
        ok = loss[options, start:] <= radius
        reach = ok.sum(axis=1)
        best = int(reach.argmax())
        chosen.append(int(options[best]))
        start += int(reach[best])
    return tuple(sorted(chosen)), None


def optimize(loss, free, prefix):
    """Use the prefix as a feasible upper bound. Prove or improve it."""
    k = len(prefix)
    costs = loss[list(prefix)].min(axis=0) if k else free
    if free is not None:
        costs = np.minimum(costs, free)
    hi = base = int(costs.max())
    if not hi:
        return base, 0, prefix, ()
    assert k
    best = prefix
    lo, witness = -1, ()
    while hi > lo+1:
        mid = hi-1 if lo == -1 and hi == base else (lo+hi)//2
        proposed, failed = decision(loss, free, k, mid)
        if failed:
            lo, witness = mid, failed
        else:
            hi, best = mid, proposed
    assert (hi == 0 and not witness) or len(witness) == k+1
    return base, hi, best, witness


def continuous():
    """A finite lower bound for all k-place reserves, in pence."""
    P = [0, 1]
    for _ in range(12):
        P.append(2*P[-1]+P[-2])
    for k in range(1, 13):
        A = P[k]
        B = P[k-1] if k % 2 else A-P[k-1]
        T = 1 + sum(P[h] + (P[h-1] if h % 2 == 0 else 0) for h in range(1, k))
        x = (pow(B, -1, A)*T-1) % A+1
        path = [x]
        for j in range(1, k):
            step = P[j] + (P[j-1] if (k-j) % 2 == 0 else 0)
            path.append(path[-1]+step)
        for scale in (10, 100, 1000):
            M = scale*A
            H = A*M*M
            w = A*H**3
            m = (2*A+B)*H**3-H**2-1
            assert gcd(m, w) == 1
            y = lambda i: w+m-m*i//w
            b = y(x)-x
            G = (10*b+8)//9
            assert w+m <= G <= 2*w+m and 9*G//10 == b
            theta = Q(m, w)
            delta = Q(H**2+1, w)
            eta = Q(1, A*M)
            t0 = 2+Q(B, A)
            assert theta+delta == t0
            i = path[-1]
            assert t0*i+y(i)-y(0) == Q(1, A)
            assert all(t0*j+y(j)-y(0) >= Q(2, A) for j in path[:-1])
            # A portfolio beating 1/A - i*eta must include a budget <= i+M
            # at t0+eta in addition to the forced prefix.
            v = H-1-(H-1-pow(B, -1, A)) % A
            assert i+M < v < w
            rate = theta+delta**2
            assert 300 < 190*rate < 190*(t0+eta) < 1300
            competitor = rate*v+y(v)-y(0)
            assert 0 <= competitor <= A*delta+delta/A
            assert w*delta**2 >= Q(1, A)
            penalty = max(i*eta, (i+M)*delta+competitor)
            lower = Q(190, A)-190*penalty
            assert lower > 0
            yield dict(k=k, scale=scale, A=A, B=B, H=H, w=w, m=m, G=G,
                       x=x, vertices=joined(path), v=v, allowance_high=190*(t0+eta)-300,
                       allowance_low=190*rate-300, lower_pence=lower, supremum_pence=Q(190, A))


def profiles(winners, stats, worst):
    for q in range(190):
        d = gcd(300+q, 190)
        P, s = (300+q)//d, 190//d
        for g in range(1, s):
            J = (-g*pow(P, -1, s)) % s
            j = np.arange(J+1, dtype=np.int64)[:, None]
            bill = d*((P*j+g) % s) + j*OFFSETS
            ids = tuple(map(int, np.unique(bill.argmin(axis=0))))
            assert ids[0] == 0 and ids[-1] == J
            winners[len(ids)] += 1
            loss = bill-bill.min(axis=0)
            row = dict(q=q, d=d, P=P, s=s, g=g, J=J, winners=joined(ids))
            for k in range(1, 5):
                if k >= len(ids):
                    e = opt = 0
                    sol, cert = ids, ()
                else:
                    e, opt, sol, cert = optimize(loss, None, ids[:k])
                # A stronger restriction than a fixed prefix: optimize over
                # every subset of grid winners. Monotonicity in k means that
                # only full subsets need testing. Offset 380 forces index 0.
                if e > opt:
                    restricted = min(int(loss[[0, *sub]].min(axis=0).max())
                                     for sub in combinations(ids[1:], k-1))
                else:
                    restricted = e
                assert opt <= restricted <= e
                witness = tuple(int(OFFSETS[i]) for i in cert)
                row.update({'prefix'+str(k): e, 'winner_only'+str(k): restricted,
                            'optimum'+str(k): opt,
                            'chosen'+str(k): joined(sol), 'packing'+str(k): joined(witness)})
                stats[k]['prefix'] = max(stats[k]['prefix'], e)
                stats[k]['optimum'] = max(stats[k]['optimum'], opt)
                stats[k]['improved'] += opt < e
                stats[k]['restricted'] = max(stats[k]['restricted'], restricted)
                stats[k]['need_other'] += opt < restricted
                if opt and (k not in worst or opt > worst[k][0]):
                    worst[k] = opt, q, P, s, g, witness
            yield row


def examples(worst):
    for k in sorted(worst):
        loss, q, P, s, g, witness = worst[k]
        # A short realizing edge. At q the right endpoint must cost at
        # least loss pence more than the best executable line.
        d = 190//s
        J = (-g*pow(P, -1, s)) % s
        x = (pow(P, -1, s)*(g+1)-1) % s+1
        h = 1+(loss+d-1)//d
        required = h*max(x+J, d)
        w = required+1+(h*pow(P, -1, s)-required-1) % s
        while gcd(w, (P*w-h)//s) != 1:
            w += s
        m = (P*w-h)//s
        assert P*w-m*s == h and h*(x+J) < w
        b = w+m-(m*x//w)-x
        G = (10*b+8)//9
        assert gcd(w, m) == 1 and w+m <= G <= 2*w+m and 9*G//10 == b
        assert 190 < w and 300+q-1 < Q(190*m, w) < 300+q
        # Traverse every feasible budget, including positions beyond J.
        j = np.arange(x, w+1, dtype=np.int64)
        height = w+m-m*j//w
        used = np.zeros(len(j), dtype=bool)
        counts = []
        for t in witness:
            rate = 300+q+t
            costs = rate*j+190*height
            target = int(costs.min())
            good = costs < target+loss
            assert good.any() and not good[-1] and not np.any(used & good)
            assert rate*(w+m-b)+190*(w+m) >= target+loss
            used |= good
            counts.append(int(good.sum()))
        yield dict(k=k, loss_pence=loss, q=q, g=g, P=P, s=s, w=w, m=m, x=x, G=G,
                   b=b, firms=10*(2*w+m), allowances=joined(q+t for t in witness),
                   qualifying_counts=joined(counts))


def bounds(stats, winners):
    # Independently generated in Grid.py, S53.
    geo = Counter()
    for row in read(ROOT/'geometry', 'Grid'):
        k = int(row['k'])
        geo[k] = max(geo[k], int(row['loss']))
    for k in range(1, 7):
        yield dict(k=k, geometric_pence=geo[k], winner_pence=stats[k]['prefix'],
                   optimal_pence=stats[k]['optimum'], phases=sum(winners.values()),
                   improved=stats[k]['improved'], exactly_k_winners=winners[k],
                   winner_only_pence=stats[k]['restricted'], need_nonwinner=stats[k]['need_other'])


@lru_cache(None)
def replay(y, extra):
    """Clipped edge with the free right endpoint and possible prior list."""
    qty = np.arange(len(y), dtype=np.int64)[:, None]
    costs = qty*RATES+190*np.asarray(y, dtype=np.int64)[:, None]
    target = costs.min(axis=0)
    free = costs[-1]-target
    held = {len(y)-1}
    if extra is not None:
        i, a = extra
        free = np.minimum(free, RATES*i+190*a-target)
        if y[i] == a:
            held.add(i)
    assert np.all(free >= 0)
    ids = tuple(int(v) for v in np.unique(costs.argmin(axis=0)) if v not in held)
    assert len(ids) <= 5
    loss = costs-target
    out = []
    for k in range(1, 6):
        if len(ids) <= k:
            out.append((0, 0, len(ids)))
        else:
            base, opt, sol, _ = optimize(loss, free, ids[:k])
            out.append((base, opt, k))
    return out


def screens():
    y, support = defaultdict(list), defaultdict(set)
    for row in read(SOURCE, 'Curves'):
        z, j = row['key'], int(row['j'])
        assert j == len(y[z])
        y[z].append(int(row['moves']))
        if int(row['supported']):
            support[z].add(j)
    for row in read(SOURCE, 'Cases'):
        z = row['key']
        values, stats = y[z], defaultdict(Counter)
        for a, c in zip(sorted(support[z]), sorted(support[z])[1:]):
            for x in range(a+1, c+1):
                h = tuple(t-values[x] for t in values[x:c+1])
                # u is the sum of the initial approvals and the revision limit.
                for u in range(values[x]-x, values[x-1]-x+1):
                    t = values[a]-u
                    assert t >= x
                    extra = (t-x, values[a]-values[x]) if t <= c else None
                    for k, (base, opt, n) in enumerate(replay(h, extra), 1):
                        s = stats[k]
                        s['windows'] += 1
                        s['positive'] += opt > 0
                        s['winner_lists'] += n
                        s['improved'] += opt < base
                        s['worst_winner'] = max(s['worst_winner'], base)
                        s['worst_optimal'] = max(s['worst_optimal'], opt)
        for k in sorted(stats):
            yield dict(pop=row['pop'], key=z, k=k, **stats[k])


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    OUT.mkdir(exist_ok=True)
    write('Continuous', continuous())
    winners, stats, worst = Counter(), defaultdict(Counter), {}
    write('States', profiles(winners, stats, worst))
    write('Witnesses', examples(worst))
    assert sum(winners.values()) == 21419 and max(winners) == 5
    result = list(bounds(stats, winners))
    assert [z['winner_pence'] for z in result] == [189, 92, 35, 14, 0, 0]
    assert [z['optimal_pence'] for z in result] == [189, 84, 29, 10, 0, 0]
    assert [z['winner_only_pence'] for z in result] == [189, 92, 35, 10, 0, 0]
    write('Bounds', result)
    trials = list(screens())
    assert len(trials) == 5*187 and sum(t['windows'] for t in trials) == 5*89052
    write('Screens', trials)
    print('Penny maxima, k=1..6:', [z['optimal_pence'] for z in result])
    for k in range(1, 6):
        records = [v for v in trials if v['k'] == k]
        print(k, 'places, positive, improvements, prefix lists, worst pence:',
              sum(z['positive'] for z in records), sum(z['improved'] for z in records),
              sum(z['winner_lists'] for z in records), max(z['worst_optimal'] for z in records))


if __name__ == '__main__':
    main()

