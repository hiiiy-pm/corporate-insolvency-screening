"""S66. Independent replay of the enlarged neighborhood comparison.

Uses CheckAnchor.Explicit, which prices individual lines at both endpoints and
every intersection and includes the free supplement. This script imports no
search algorithm. It rebuilds the set of clips, including all zero-loss rows.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import combinations, product

from CheckAnchor import Explicit, ROOT, LIM, read

OUT = LIM/'near'
RULES = ('five','plus','near','inward','two','union','combined')


def french():
    heights,support = defaultdict(list),defaultdict(list)
    for row in read(ROOT/'Release'/'tables'/'Curves.csv'):
        k = row['key']
        assert len(heights[k]) == int(row['j'])
        heights[k].append(int(row['moves']))
        if int(row['supported']):
            support[k].append(int(row['j']))
    groups = defaultdict(list)
    for row in read(LIM/'ceilings'/'Plans.csv'):
        if row['design'] != 'inside':
            continue
        k,x,u = row['key'],int(row['x']),int(row['U'])
        i = bisect_right(support[k],x)
        a,c = support[k][i-1:i+1]
        y = heights[k]
        w,m = c-a,y[a]-y[c]
        assert a < x <= u < c
        clip = tuple(z-y[a] for z in y[x:u+1])
        assert clip == tuple(-(m*(j-a)//w) for j in range(x,u+1))
        # Same relative heights preserve the location and price of the
        # supplement. Include the integer slope for the anchor tie rule.
        groups[m//w,clip].append((k,a,w,m,x,u))
    assert sum(map(len,groups.values())) == 93736
    return groups


def constructed():
    groups = defaultdict(lambda:defaultdict(list))
    for path in (LIM/'logpairs'/'Stress.csv', LIM/'anchor'/'Transfer.csv'):
        for r in read(path):
            name = r.get('design','broad')
            w,m,x,u = (int(r[k]) for k in ('w','m','x','U'))
            data = tuple(-(i*m//w) for i in range(x,u+1))
            groups[name][m//w,data].append(('',0,w,m,x,u))
    assert {k:sum(map(len,v.values())) for k,v in groups.items()} == {
        'broad':4052, 'transfer':1473, 'threshold':1473}
    return groups


def independent(p,heights,fees):
    zero = {name:0 for name in ('exact',)+RULES}
    if not heights[0]:
        return zero
    z = Explicit(heights,*fees)
    n = len(heights)-1
    high = max(i for i in z.I if z.b[i] == z.hi)
    low = min(i for i in z.I if z.a[i] == z.lo)
    # All methods include the two extreme price winners when these suffice.
    if high >= low:
        assert z.a[high] == z.lo and z.b[high] == z.hi
        return zero
    bound = z.risk(high,low)
    if not bound:
        return zero
    # Any improvement over the displayed pair needs a strict improvement
    # relative to its maximum loss at both endpoints. A sufficiently cheap
    # free line would void this reduction, so fall back to all pairs then.
    L,H,B = fees
    if any(min(L*i+B*h-z.lo,H*i+B*h-z.hi)<bound for i,h in z.free):
        left = right = z.I
    else:
        left = [j for j in z.I if z.a[j]-z.lo<bound]
        right = [j for j in z.I if z.b[j]-z.hi<bound]
    exact = min(bound,min((z.risk(i,j) for i,j in product(left,right)), default=bound))
    f = z.five()
    plus = min(f,z.risk(0,n-2)) if n>2 else f
    close = [i for i in z.I if i<=2 or i>=n-2]
    local = min(z.risk(i,j) for i,j in combinations(close,2))
    near = min(f,local)
    scores = z.compare(p,exact)
    t,i = scores['two'][0],scores['inward'][0]
    assert exact <= near <= plus <= f and exact <= min(t,i)
    return dict(exact=exact, five=f, plus=plus, near=near, inward=i, two=t,
                union=min(f,i,t), combined=min(near,i,t))


def index(row):
    return (row['design'],) + tuple(int(row[k]) for k in ('L','H','B'))



def example():
    """Enumerate all 595 distinct pairs in the S66.2 construction."""
    y = [-(462*j//103) for j in range(7,42)]
    z = Explicit(y,301,870,190)
    assert z.free == [(31,0)]
    results = sorted((z.risk(i,j),7+i,7+j) for i,j in combinations(z.I,2))
    assert len(results)==595 and results[0]==(Q(1710,13),15,41)
    assert results[1][0]>results[0][0] and all(z.risk(i)>results[0][0] for i in z.I)
    best = 0
    records = []
    for i in sorted(range(34),key=lambda i:(z.b[i],-i)):
        saving = z.b[34]-z.b[i]
        ratio = Q(saving,34-i)
        gap = z.b[i]-z.hi
        if gap<190 and ratio>best:
            records.append((7+i,gap,z.risk(i,34)))
            best = ratio
    assert [v[0] for v in records]==[7,9,11,13,15,17,19]
    assert records[2][1]==60 and min(v[2] for v in records[:2])==Q(285,2)


def main():
    example()
    grids = constructed()
    grids['inside'] = french()
    shifts = {0,1,2,3,5,10,30,50}
    specs = {('inside',300+d,1300+d,190) for d in shifts | {-d for d in shifts}}
    specs |= {('inside',300,1300,b) for b in (180,200,250)}
    specs |= {('broad',300,1300,190),('transfer',300,1300,190),('threshold',301,870,190)}
    exceptions = {}
    for r in read(OUT/'Misses.csv'):
        frame = (r['key'],) + tuple(int(r[s]) for s in ('a','w','m','x','U'))
        k = index(r),frame
        assert k not in exceptions
        exceptions[k] = r
    prior = {tuple(int(r[k]) for k in ('L','H','B')):r
             for r in read(LIM/'stop'/'Reprice.csv')}
    for row in read(OUT/'Summary.csv'):
        label = index(row)
        specs.remove(label)
        name,*rates = label
        counts = Counter()
        for (p,clip),frames in grids[name].items():
            costs = independent(p,clip,rates)
            multiplicity = len(frames)
            counts['windows'] += multiplicity
            optimum = costs['exact']
            counts['positive'] += multiplicity*int(optimum>0)
            if not max(costs.values()):
                continue
            for rule in RULES:
                gap = costs[rule]-optimum
                assert gap >= 0
                counts[rule+'_miss'] += multiplicity*int(gap>0)
                counts[rule+'_max'] = max(counts[rule+'_max'],gap)
            if max(costs.values())>optimum:
                for frame in frames:
                    failure = exceptions.pop((label,frame))
                    assert all(Q(failure[k])==v for k,v in costs.items())
        if name=='inside':
            old = prior.pop(tuple(rates))
            assert all(row[k]==old[k] for k in row.keys()&old.keys())
        for k in set(row)-{'design','L','H','B'}:
            assert Q(row[k])==counts[k], (label,k,row[k],counts[k])
    assert not specs and not prior and not exceptions
    print('S66 neighborhood comparison verified at all 18 French settings and on three grids.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()

