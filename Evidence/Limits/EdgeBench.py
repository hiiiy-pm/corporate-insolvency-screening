"""Costs from the same support records, with and without collinear points.

Inputs to all solvers are stored supported pairs. Full curves serve only as
a reference in audit(). The dense method builds its own array and answer
tables from vertices. All optimization and comparison arithmetic is integer.
"""
import csv
from bisect import bisect_left
from collections import Counter, defaultdict
from fractions import Fraction
from math import gcd
from pathlib import Path

from Euclid import Chain, exact, read, TABLES

OUT = Path(__file__).resolve().parent / 'edgebench'
RATES = (0, 1000, Fraction(225, 4), Fraction(3865, 78))
METHODS = ('Euclid', 'GcdEuclid', 'GcdScan', 'Table')


def save(name, records):
    with (OUT / (name + '.csv')).open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=records[0])
        writer.writeheader()
        writer.writerows(records)


def price(rate):
    r = Fraction(300 + rate) / 190
    return r.numerator, r.denominator


def inputs():
    support = defaultdict(list)
    for x in read(TABLES / 'Curves.csv'):
        if int(x['supported']):
            support[x['key']].append((int(x['j']), int(x['moves'])))
    for z in read(TABLES / 'Cases.csv'):
        key = z['key']
        D, H, b = [int(z[k]) for k in ('D', 'H', 'b')]
        yield (z['pop'], key, D, H, b, tuple(support[key]))


def vertices(points):
    out = []
    for j, y in points:
        while len(out) > 1:
            (a, u), (c, v) = out[-2:]
            left, right = (u-v)*(j-c), (v-y)*(c-a)
            assert left >= right
            if left > right:
                break
            out.pop()
        out.append((j, y))
    return out


def restore(ends):
    """Rebuild support, including collinear ties, without a support bitmap."""
    yield ends[0]
    for (a, u), (c, v) in zip(ends, ends[1:]):
        g = gcd(c-a, u-v)
        for t in range(1, g+1):
            yield a+t*((c-a)//g), u-t*((u-v)//g)


def shorten(edge, j0):
    """Recover just the primitive edge at the projection, in constant space."""
    a, c, y, w, m, l, h, checks = edge
    if not w:
        return edge
    g = gcd(w, m)
    if g == 1:
        return edge
    width, drop = w//g, m//g
    i = l if j0 < l else h
    rank, residue = divmod(i-a, width)
    v = y-rank*drop
    if residue == 0:
        return i, i, v, 0, 0, i, i, checks
    u = a+rank*width
    return u, u+width, v, width, drop, max(u, l), min(u+width, h), checks


def local(edge, j0, p, s):
    """Three or fewer values, including both ends and one neighbour."""
    a, _, y, w, m, l, h, _ = edge
    if not w:
        return p*a+s*y, a
    ids = {l, h}
    if l < h:
        ids.add(l+1 if j0 < l else h-1)
    return min((p*j+s*(y-m*(j-a)//w), j) for j in ids)


def scan(edge, j0, p, s):
    """Exact scan. Bound ties can be ignored only on an increasing scan."""
    a, _, y, w, m, l, h, _ = edge
    if not w:
        return (p*a+s*y, a), 1
    inc = j0 < l
    i = l if inc else h
    best = (p*i+s*(y-m*(i-a)//w), i)
    size = min(s, h-l+1) if inc else h-l+1
    terms = 1
    for shift in range(1, size):
        j = i+shift if inc else i-shift
        bound = p*j+s*y-s*m*(j-a)//w
        if bound > best[0] or (bound == best[0] and inc):
            break
        best = min(best, (p*j+s*(y-m*(j-a)//w), j))
        terms += 1
    return best, terms


class Dense:
    """Reconstruct turnover and cache minima for one price and one design.

    With a variable revision budget all queries concern suffixes. With
    a second ceiling only, they share a left endpoint and concern prefixes.
    """
    def __init__(self, ends, D, H, b, mode, p, s):
        y = [ends[0][1]]
        for (a, u), (c, v) in zip(ends, ends[1:]):
            y.extend(u-(u-v)*i//(c-a) for i in range(1, c-a+1))
        self.y = y
        self.slack = [D+j-v for j, v in enumerate(y)]
        self.start = next(j for j, v in enumerate(y) if v <= H)
        self.x = self.first(b)
        self.suffix = mode == 'binding'
        q = [None]*len(y)
        best = None
        order = range(len(y)-1, -1, -1) if self.suffix else range(self.x, len(y))
        for j in order:
            z = (p*j+s*y[j], j)
            if best is None or z < best:
                best = z
            q[j] = best
        self.results = q

    def first(self, b):
        return bisect_left(self.slack, -b, self.start)

    def query(self, limit):
        return self.results[self.first(limit)] if self.suffix else self.results[limit]

    def stream(self):
        """One pass in revision order, avoiding repeated bisection."""
        if self.suffix:
            j = len(self.y)-1
            for b in range(-self.slack[0]):
                while j > self.start and self.slack[j-1] >= -b:
                    j -= 1
                yield self.results[j]
        else:
            for j in range(self.x, len(self.y)):
                yield self.results[j]


class Sparse:
    def __init__(self, ends, D, H, b, mode, p, s, method):
        self.chain = Chain(ends)
        self.D, self.H, self.p, self.s = D, H, p, s
        self.opt = self.chain.unrestricted(p, s)
        self.last = self.chain.j[-1]
        self.stop = self.chain.y[0]-D
        self.x = None if mode == 'binding' else self.chain.first(D, b, H)[0]
        self.method = method

    def query(self, limit):
        if self.x is None:
            i = self.chain.first(self.D, limit, self.H)[0]
            edge = self.chain.clipped(i, self.last, self.opt)
        else:
            edge = self.chain.clipped(self.x, limit, self.opt)
        if self.method != 'Euclid':
            edge = shorten(edge, self.opt[0])
        if self.method == 'GcdScan':
            return scan(edge, self.opt[0], self.p, self.s)[0]
        return exact(edge, self.p, self.s)[0]

    def stream(self):
        limits = range(self.stop) if self.x is None else range(self.x, self.last+1)
        for limit in limits:
            yield self.query(limit)


def prepare(row, mode, p, s, method):
    _, _, D, H, b, support = row
    ends = vertices(support)
    if method == 'Table':
        return Dense(ends, D, H, b, mode, p, s)
    return Sparse(ends, D, H, b, mode, p, s, method)


def merge(counts, record):
    for field, v in record.items():
        if field.startswith('max_'):
            counts[field] = max(counts[field], v)
        else:
            counts[field] += v


def compare(stats, x, q, opt, chain, p, s, expected, unique):
    edge = chain.clipped(x, q, opt)
    reduced = shorten(edge, opt[0])
    strict, d0 = exact(edge, p, s)
    refined, d1 = exact(reduced, p, s)
    checked, terms = scan(reduced, opt[0], p, s)
    assert strict == refined == checked == expected
    # Candidate loss for a far vertex and for the recovered nearest support.
    raw = local(edge, opt[0], p, s)
    close = local(reduced, opt[0], p, s)
    assert raw >= expected and close >= expected
    stats['pairs'] += 1
    stats['distinct_limits'] += unique
    stats['vertex_local_miss'] += raw[0] > expected[0]
    stats['vertex_local_tie'] += raw[0] == expected[0] and raw != expected
    stats['local_loss_units'] += close[0]-expected[0]
    stats['local_miss'] += close[0] > expected[0]
    stats['distinct_miss'] += unique and close[0] > expected[0]
    stats['local_tie'] += close[0] == expected[0] and close != expected
    stats['strict_calls'] += d0 > 0
    stats['strict_levels'] += d0
    stats['reduced_calls'] += d1 > 0
    stats['reduced_levels'] += d1
    stats['scan_terms'] += terms
    stats['max_terms'] = max(stats['max_terms'], terms)
    stats['max_strict_levels'] = max(stats['max_strict_levels'], d0)
    stats['max_reduced_levels'] = max(stats['max_reduced_levels'], d1)
    if d1:
        stats['single'] += terms == 1
        stats['two'] += terms == 2
        stats['more'] += terms > 2


def audit():
    truth = defaultdict(list)
    for z in read(TABLES / 'Curves.csv'):
        truth[z['key']].append(int(z['moves']))
    totals, by_screen, geometry = defaultdict(Counter), [], []
    for pop, key, D, H, b, support in inputs():
        y = truth[key]
        ends = vertices(support)
        assert tuple(restore(ends)) == support
        links = list(zip(ends, ends[1:]))
        geometry.append(dict(pop=pop, key=key, budgets=len(y), support=len(support),
                             vertices=len(ends), max_width=max((c-a for (a, _), (c, _) in links), default=0),
                             max_drop=max((u-v for (_, u), (_, v) in links), default=0)))
        chain = Chain(ends)
        lengths = len(y)
        jmax = lengths-1
        starts = [chain.first(D, d, H)[0] for d in range(y[0]-D)]
        xmain = chain.first(D, b, H)[0]
        for rate in RATES:
            p, s = price(rate)
            opt = chain.unrestricted(p, s)
            values = [(p*j+s*val, j) for j, val in enumerate(y)]
            assert min(values)[1] == opt[0]
            for mode in ('binding', 'ceiling'):
                table = Dense(ends, D, H, b, mode, p, s)
                assert table.y == y and table.x == xmain
                out = iter(table.stream())
                stats = Counter()
                if mode == 'binding':
                    reference = list(values)
                    for j in range(jmax-1, -1, -1):
                        reference[j] = min(reference[j], reference[j+1])
                    for d, x in enumerate(starts):
                        assert table.first(d) == x
                        assert table.query(d) == next(out) == reference[x]
                        compare(stats, x, jmax, opt, chain, p, s, reference[x], d==0 or x!=starts[d-1])
                else:
                    expected = values[xmain]
                    for q in range(xmain, lengths):
                        expected = min(expected, values[q])
                        assert table.query(q) == next(out) == expected
                        compare(stats, xmain, q, opt, chain, p, s, expected, True)
                assert next(out, None) is None
                if not stats['pairs']:
                    continue
                stats['screens'] = 1
                stats['affected'] = int(bool(stats['local_miss']))
                stats['max_edge_width'] = geometry[-1]['max_width']
                by_screen.append((pop, mode, rate, key, stats))
                for sample in (pop, 'all'):
                    merge(totals[sample, mode, rate], stats)
    assert tuple(sum(z[k] for z in geometry) for k in ('budgets', 'support', 'vertices')) == (59490, 42466, 3535)
    assert totals['all', 'binding', 0]['distinct_limits'] == 59292
    assert totals['all', 'binding', 0]['vertex_local_miss'] == 60
    assert totals['all', 'binding', Fraction(225,4)]['distinct_miss'] == 22
    pooled = totals['all','binding',0] + totals['all','binding',1000]
    assert (pooled['strict_calls'], pooled['reduced_calls'], pooled['single'], pooled['two'],
            pooled['scan_terms']) == (134469,47940,44420,3182,182323)
    fields = sorted(set().union(*(set(c) for c in totals.values())))
    def make(pop, mode, rate, key, stats):
        p, s = price(rate)
        return dict(pop=pop, design=mode, lambda_pence=rate, key=key, p=p, s=s,
                    loss_pence=Fraction(190*stats['local_loss_units'],s),
                    **{k:stats[k] for k in fields})
    save('Geometry', geometry)
    save('Cases', [make(*row) for row in by_screen])
    save('Summary', [make(*k, 'all', v) for k,v in totals.items()])


def sharp(order, family):
    a, s = 0, 1
    for _ in range(order-1):
        a, s = s, s+a
    p = s+a if family == 'Fibonacci' else 2*s+1
    u = pow(p,-1,s)
    w = 2*u+3*s
    m = (p*w-2)//s
    x = u+1
    edge = (0, w, m+w, w, m, x, w, 0)
    return p, s, edge


def scale():
    out = []
    for order in (5,7,9,10,12,15,20,25,30,35,40,50,60,70,80,90,93):
        for family in ('Fibonacci','Linear'):
            p, s, edge = sharp(order, family)
            _, w, y, _, m, x, _, _ = edge
            answer, levels = exact(edge,p,s)
            assert answer == (s*y+1, x+s-1)
            # The chord lower bound stays at one above s*y through x+s-1.
            # The unique optimum is at the last position of the s-term window.
            assert 0 < 2*x <= 2*(x+s-1) < w
            if order <= 25:
                assert scan(edge,0,p,s) == (answer,s)
            out.append(dict(family=family,order=order,p=p,s=s,width=w,drop=m,
                            x=x,argmin=answer[1],scan_terms=s,levels=levels,direct=int(order<=25)))
    save('Scale',out)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled.')
    OUT.mkdir(exist_ok=True)
    scale()
    audit()
    print('Vertices, recovered support, chord scan, Euclidean and table answers checked.')

