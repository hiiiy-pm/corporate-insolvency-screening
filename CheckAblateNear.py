"""Independent ablation check of the S66 neighborhoods.

Reconstruct clips from the S66 inputs, without importing AblateNear or
its optimizers. Use full price scans, endpoint ties and explicit pair
intersections. Start the optimality test from a feasible Near proposal.
Strictly improving pairs must undercut its loss at both price endpoints.
"""
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import combinations, product

from CheckAnchor import Explicit, LIM, read
from CheckNear import french, constructed, index

OUT = LIM/'ablate'
NAMES = ('local','base','greedy','nogreedy','nobase','four','near')


def recompute(y,fees):
    z = Explicit(y,*fees)
    n = len(y)-1
    if not y[0] or not n:
        return 0, dict.fromkeys(NAMES, (0,int(y[0] != 0)))
    high = max(i for i in z.I if z.b[i] == z.hi)
    low = min(i for i in z.I if z.a[i] == z.lo)
    assert high <= low
    # The next active winner follows the steepest available drop.
    if high == low:
        hull = {(high,), (0,n)}
    else:
        j = max(range(high+1,n+1), key=lambda i:(Q(y[high]-y[i],i-high),i))
        assert j <= low
        hull = {(high,j), (high,low), (0,n)}
    local = {(i,j) for i,j in combinations(z.I,2)
             if (i<=2 or i>=n-2) and (j<=2 or j>=n-2)}
    seed = min(z.I,key=z.risk)
    singles = {(i,) for i in z.I}
    greedy = {(i,j) for i,j in combinations(z.I,2) if i == seed or j == seed}
    # Count distinct proposals, with a single pass for every greedy seed.
    scans = singles | greedy
    work = (len(local), len(hull), len(scans), len(local|hull),
            len(local|scans), len(hull|scans), len(local|hull|scans))
    vals = {pair:z.risk(*pair) for pair in local|hull|greedy}
    l,h,g = (min(vals[p] for p in menu) for menu in (local,hull,greedy))
    proposed = min(l,h,g)
    selected = (l,h,g,min(l,h),min(l,g),min(h,g),proposed)
    # Include repeated indices to test singletons. If a free line can
    # undercut the bound at one end, test the whole Cartesian product.
    exact = proposed
    if proposed:
        L,H,B = fees
        if any(min(L*i+B*v-z.lo,H*i+B*v-z.hi)<proposed for i,v in z.free):
            x = u = z.I
        else:
            x = [i for i in z.I if z.a[i]-z.lo<proposed]
            u = [j for j in z.I if z.b[j]-z.hi<proposed]
        for i,j in product(x,u):
            exact = min(exact,z.risk(i,j))
    return exact, dict(zip(NAMES,zip(selected,work)))


def main():
    frames = constructed()
    frames['inside'] = french()
    settings = {('inside',300+d,1300+d,190) for d in
                (0,1,-1,2,-2,3,-3,5,-5,10,-10,30,-30,50,-50)}
    settings |= {('inside',300,1300,b) for b in (180,200,250)}
    settings |= {('broad',300,1300,190),('transfer',300,1300,190),('threshold',301,870,190)}
    recorded = {}
    for row in read(OUT/'Misses.csv'):
        frame = (row['key'],)+tuple(int(row[k]) for k in ('a','w','m','x','U'))
        key = index(row),frame
        assert key not in recorded
        recorded[key] = row
    reference = {index(r):r for r in read(LIM/'near'/'Summary.csv')}
    totals = defaultdict(Counter)
    for row in read(OUT/'Summary.csv'):
        label = index(row)
        settings.remove(label)
        name,*fees = label
        counts = Counter()
        for (_,y),members in frames[name].items():
            e,data = recompute(y,fees)
            q = len(members)
            counts['windows'] += q
            counts['positive'] += q*(e>0)
            for rule,(v,w) in data.items():
                assert v>=e
                counts[rule+'_miss'] += q*(v>e)
                counts[rule+'_zero'] += q*(v>e and e==0)
                counts[rule+'_max'] = max(counts[rule+'_max'],v-e)
                counts[rule+'_scores'] += q*w
                counts[rule+'_positive_scores'] += q*w*(e>0)
            if any(v>e for v,w in data.values()):
                for frame in members:
                    hit = recorded.pop((label,frame))
                    assert Q(hit['exact'])==e
                    assert all(Q(hit[k])==v for k,(v,w) in data.items())
        assert set(row)-{'L','H','B','design'} == set(counts)
        for field,v in counts.items():
            assert Q(row[field])==v, (label,field,row[field],v)
            if field.endswith('_max'):
                totals[name][field] = max(totals[name][field],v)
            else:
                totals[name][field] += v
        old = reference.pop(label)
        assert all(row[field]==old[field] for field in ('windows','positive','near_miss','near_max'))
    assert not recorded and not settings and not reference
    for row in read(OUT/'Totals.csv'):
        expected = totals.pop(row.pop('design'))
        assert dict(expected)=={k:Q(v) for k,v in row.items()}
    assert not totals
    print('Verified all seven ablations, exact values, excess losses and distinct proposal counts.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()

