"""Independent audit of the all-price assignment reserve (standard library).

Rebuild gain checks from grade multiplicities. Recover all tied supports by
taking the steepest chord from each exposed point. Partition windows by their
first and last support, convolving the two boundary counts. A window with no
support is solved separately. No production functions or sampled prices.
"""
from pathlib import Path
from collections import Counter, defaultdict
from bisect import bisect_left
from itertools import accumulate
from fractions import Fraction
import csv
import json

root = Path(__file__).resolve().parent / 'Evidence'
tables = root / 'Release' / 'tables'
audit = root / 'Limits' / 'reserve'


def read(path, stem):
    with (path / (stem+'.csv')).open(encoding='utf-8-sig', newline='') as handle:
        yield from csv.DictReader(handle)


def profiles():
    data = json.loads((root / 'Original/Data/Research_Data.json').read_bytes())['datasets']
    def entries(name):
        t = data[name]
        return (dict(zip(t['fields'], row)) for row in t['records'])
    grades = defaultdict(lambda: [Counter() for _ in range(4)])
    for row in entries('PrimaryGroups'):
        g = grades[str(row['Date'])][int(row['Cell'])]
        for word in row['Terms'].split():
            grade, number = map(int, word[1:].split('/')[:2])
            g[grade] += number
    for name in ('TargetGrades', 'IntakeScores'):
        for row in entries(name):
            k = int(row['band'])
            if not int(row['old']):
                k = 3-k
            grades[str(row['Date'])][k][int(row['s'])] += int(row['Count'])
    for row in read(root/'Bilateral', 'IntakeGrades'):
        grades[row['key']][int(row['cell'])][int(row['s'])] += int(row['count'])
    return grades


def check_grades(groups, case, y):
    # Departures save the negative score. At a given turnover independently
    # pick both sides with at most d outside the interchangeable grade.
    cap = int(case['K'])
    D = int(case['D'])
    assert cap == sum(g.total() for g in groups[:2])
    assert int(case['n']) == sum(g.total() for g in groups)
    def side(inside, outside, sign):
        # Top-r score for each allowed number of restricted entries. The
        # maximizer is the unrestricted count clipped to the allowed range.
        def vals(g):
            val = []
            for v in sorted(g, reverse=sign>0):
                val.extend([v*sign] * min(g[v], cap-len(val)))
                if len(val)==cap:
                    break
            return val
        p,q = vals(inside), vals(outside)
        all_scores = sorted(p+q, reverse=True)[:cap]
        left = list(accumulate(p, initial=0))
        right = list(accumulate(q, initial=0))
        unrestricted = list(accumulate(all_scores, initial=0))
        def best(r, d):
            lo = max(0, r-len(p))
            hi = min(r, len(q), d)
            # Discrete concavity in the number of restricted entries.
            if lo>hi:
                return None
            while lo<hi:
                j = (lo+hi)//2
                if q[j] > p[r-j-1]:
                    lo=j+1
                else:
                    hi=j
            score = left[r-lo]+right[lo]
            assert score <= unrestricted[r]
            return score
        return unrestricted, best
    a,leave = side(groups[1], groups[0], -1)
    b,enter = side(groups[2], groups[3], 1)
    target = (max(x+z for x,z in zip(a,b))+1)//2
    def gain(r,d):
        v,w = leave(r,d), enter(r,d)
        return v+w if v is not None and w is not None else -10**100
    # At each cap the sorted allowed gains have nonincreasing increments.
    # Feasible r with infeasible r-1 therefore certifies the first crossing.
    for j,r in enumerate(y):
        assert gain(r,D+j)>=target
        assert r==0 or gain(r-1,D+j)<target
    if D:
        lo,hi = 0,cap
        while lo<hi:
            r=(lo+hi)//2
            if gain(r,D-1)<gain(r+1,D-1):
                lo=r+1
            else:
                hi=r
        assert gain(lo,D-1)<target
    assert next(i for i,(x,z) in enumerate(zip(a,b)) if x+z>=target)==y[-1]


def march(y, x, q):
    """Return strict vertices for positive prices, by selecting largest drop per step."""
    i=x
    yield i
    while y[i]>y[q]:
        t=i+1
        for j in range(i+2,q+1):
            if (y[i]-y[j])*(t-i)>=(y[i]-y[t])*(j-i):
                t=j
        i=t
        yield i


def recover(y):
    # Archive prices include zero and all optimal ties.
    strict=list(march(y,0,len(y)-1))
    supported=set(range(strict[-1],len(y)))
    for i,j in zip(strict,strict[1:]):
        for u in range(i,j):
            if (y[i]-y[u])*(j-i)==(y[i]-y[j])*(u-i):
                supported.add(u)
    return sorted(supported)


def expose(y, held, x, q):
    """Direct rational inequality certificate for every budget in a test window."""
    opt, new = [], []
    for i in range(x,q+1):
        lo=max((Fraction(y[i]-y[j],j-i) for j in range(i+1,q+1)),default=0)
        hi=min((Fraction(y[j]-y[i],i-j) for j in range(x,i)),default=lo+2)
        if lo >= hi:
            continue
        price=Fraction(lo+hi,2)
        assert price>0 and all(y[i]+i*price<y[j]+j*price for j in range(x,q+1) if j!=i)
        opt.append(i)
        # A supported plan can be supplemented only towards a higher cap.
        # If j < i and y[j] == y[i], a strict optimum must have i == x.
        if not any(j<=i and y[j]==y[i] for j in held):
            new.append(i)
    # At a tie the leftmost optimum is a strict optimum after a sufficiently
    # small price increase. Between strict vertices no omitted point lies
    # below their chord and beyond the last vertex all heights are equal.
    assert opt[0]==x and len({y[i] for i in opt})==len(opt)
    for i,j in zip(opt,opt[1:]):
        assert all((y[i]-y[u])*(j-i)<=(y[i]-y[j])*(u-i) for u in range(i+1,j))
    assert y[opt[-1]]==y[q]
    return opt,new

def counts(case, y, support, hardest):
    # At a supported cap s a supporting price separates any winning
    # interval for i<s from any winning interval for j>s. Only outside the
    # first and last supported caps can new strict vertices be necessary.
    n=len(y)
    D,H,b = map(int,(case['D'],case['H'],case['b']))
    assert H>=y[0] and y[-1]==D+n-1
    slack=[D+j-y[j] for j in range(n)]
    xmain=bisect_left(slack,-b)
    assert xmain==int(case['exact'])
    left=[0]*n
    right=[0]*n
    all_pairs=Counter()
    ceilings=Counter()
    for a,c in zip(support,support[1:]):
        for i in range(a+1,c):
            # The old plan at a can supply a list at i if heights match.
            left[i]=len(list(march(y,i,c)))-int(y[i]==y[a])-int(y[c]<y[c-1])
            # If c lies on a plateau it is not the first minimizer of
            # that height and must not be subtracted as a strict vertex.
            right[i]=len(list(march(y,a,i)))-1
            for q in range(i,c):
                k=len(list(march(y,i,q)))-int(y[i]==y[a])
                all_pairs[k]+=1
                if i==xmain:
                    ceilings[k]+=1
                if k>=6:
                    hardest.append((i,q))
    no_support=sum(all_pairs.values())
    # Descend support positions. At s combine all x with first support s
    # and all q >= s. Reuse the histogram of right fragments from above.
    ends=defaultdict(list)
    for z in range(len(support)-1,-1,-1):
        s=support[z]
        stop=support[z+1] if z+1<len(support) else n
        first=support[z-1]+1 if z else 0
        for q in range(s,stop):
            ends[right[q]].append(q)
        starts=defaultdict(list)
        for i in range(first,s+1):
            starts[left[i]].append(i)
        for u,xs in starts.items():
            for v,qs in ends.items():
                k=u+v
                all_pairs[k]+=len(xs)*len(qs)
                if xmain in xs:
                    ceilings[k]+=len(qs)
                if k>=6:
                    hardest.extend((x,q) for x in xs for q in qs)
    assert sum(all_pairs.values())==n*(n+1)//2
    assert sum(ceilings.values())==n-xmain
    binding=Counter(left[bisect_left(slack,-r)] for r in range(y[0]-D))
    return dict(all=all_pairs,main=Counter([left[xmain]]),binding=binding,ceiling=ceilings),no_support


def main():
    grades=profiles()
    budgets=defaultdict(list)
    available=defaultdict(list)
    for row in read(tables,'Curves'):
        key=row['key']
        assert int(row['j'])==len(budgets[key])
        if int(row['supported']):
            available[key].append(len(budgets[key]))
        budgets[key].append(int(row['moves']))
    examples={z['key']:z for z in read(audit,'Examples')}
    results={z['key']:z for z in read(audit,'ByScreen')}
    totals=defaultdict(Counter)
    extreme=[]
    simple=0
    for case in read(tables,'Cases'):
        key=case['key']
        y=budgets[key]
        check_grades(grades.pop(key),case,y)
        held=recover(y)
        assert held==available[key]
        hard=[]
        ct,n=counts(case,y,held,hard)
        simple+=n
        row=results.pop(key)
        assert len(y)==int(row['budgets']) and int(row['main'])==max(ct['main'])
        for design,hist in ct.items():
            for pop in ('both',case['pop']):
                totals[pop,design].update(hist)
            actual=(sum(hist.values()),sum(hist.values())-hist[0],
                    sum(k*v for k,v in hist.items()),max(hist,default=0))
            assert actual == tuple(int(row[design+'_'+m]) for m in ('windows','positive','lists','max')), (key,design)
        z=examples.pop(key)
        x,q=int(z['x']),int(z['q'])
        opt,new=expose(y,held,x,q)
        assert opt==list(map(int,z['vertices'].split()))
        assert new==list(map(int,z['add'].split()))
        assert len(new)==max(ct['all'])==int(z['need'])
        for i,j in hard:
            _,extra=expose(y,held,i,j)
            assert len(extra)==6
            extreme.append((key,i,j,extra))
    assert not grades and not examples and not results
    assert ('12021',53,113,[53,54,57,110,112,113]) in extreme
    assert simple==93736 and len(extreme)==8
    expected={(z['pop'],z['design'],int(z['need'])):int(z['windows']) for z in read(audit,'Counts')}
    assert expected=={(p,d,k):v for (p,d),h in totals.items() for k,v in h.items()}
    for z in read(audit,'Summary'):
        h=totals.pop((z['pop'],z['design']))
        actual=(sum(h.values()),h[0],h[1],h[2],sum(v for k,v in h.items() if k>2),
                max(h),sum(k*v for k,v in h.items()))
        assert actual==tuple(int(z[k]) for k in ('windows','zero','one','two','more','worst','additions'))
        if z['pop']=='both':
            print(z['design'],actual)
    assert not totals
    print('Grade checks, support recovery and all four reserve tables passed.')
    print('Windows without an initial support point:',simple)
    print('Rational witnesses for all reported examples and all eight six-list windows:',extreme)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()
