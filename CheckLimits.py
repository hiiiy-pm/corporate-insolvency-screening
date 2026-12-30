"""Secondary checks for S37. Python standard library, no experiment imports.
Run from the package root with assertions enabled.
"""
import csv
from collections import defaultdict
from fractions import Fraction as Q
from functools import lru_cache
from pathlib import Path

if not __debug__:
    raise SystemExit('Run with assertions enabled.')
root = Path(__file__).resolve().parent/'Evidence'


def read(path):
    with (root/path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def grouped(z):
    return z['pop'],z['key'],z['seed']


def joint():
    """Cover in right-endpoint order, independently of the column recursion."""
    initial=defaultdict(list)
    for z in read('Limits/joint/Bounds.csv'):
        initial[grouped(z)].append(z)
    expected={(grouped(z),int(z['alpha'])):z for z in read('Limits/charges/Windows.csv')}
    ref={grouped(z):int(z['optimum']) for z in read('Limits/joint/Windows.csv')}
    assert len(initial)==644 and len(expected)==5796
    for name,rows in initial.items():
        rows.sort(key=lambda z:int(z['i']))
        Y=[int(z['r']) for z in rows]
        ranges=[]
        forced=0
        for i,v in enumerate(rows):
            l,u=int(v['L']),int(v['U'])
            assert l<=Y[i]<=u
            if l==u:continue
            # A left tie can be used only by the least minimizing cap.
            # Every right endpoint is excluded. A rightward perturbation
            # preserves all hits, so keep just the numeric boundaries.
            t=int(Y[i]==u)
            lower=max([Q(0)]+[Q(Y[i]-Y[j]-t,j-i) for j in range(i+1,len(Y))])
            upper=min(Q(Y[j]+t-Y[i],i-j) for j in range(i))
            if lower>=upper:
                forced+=1
            else:
                ranges.append((upper,lower))
        ranges.sort()
        for alpha in (1,2,3,4,5,8,10,16,32):
            @lru_cache(None)
            def solve(i,last):
                if i==len(ranges):return 0,0
                b,a=ranges[i]
                if a<last:return solve(i+1,last)
                # Pay for this cap alone or put a price just below b.
                x,n=solve(i+1,last)
                y,m=solve(i+1,b)
                return min((1+x,n),(alpha+y,m+1))
            cost,k=solve(0,Q(0))
            cost+=forced
            entry=expected[name,alpha]
            assert (cost,k)==(int(entry['cost']),int(entry['prices']))
            if alpha==1:assert cost==ref[name]
    print('All 5,796 weighted optima and 644 joint minima agree.')


def tail():
    """Rebuild exact failure regions from the primitive cap curves."""
    curves=defaultdict(list)
    for z in read('Release/tables/Curves.csv'):
        h=curves[z['pop'],z['key']]
        assert len(h)==int(z['j'])
        h.append((int(z['moves']),int(z['supported'])))
    regions=defaultdict(list)
    for (pop,key),arr in curves.items():
        c=len(arr)-1
        for i in range(c-1,-1,-1):
            if arr[i][1]:
                c=i
                continue
            for j in range(i+1,c):
                lo=Q(190*(arr[j][0]-arr[c][0]),c-j)-300
                hi=Q(190*(arr[i][0]-arr[j][0]),j-i)-300
                if max(0,lo)<hi:
                    regions[pop].append((lo,hi))
    def components(intervals):
        parts=[]
        for a,b in sorted(intervals):
            if parts and a<parts[-1][1]:
                parts[-1][1]=max(parts[-1][1],b)
            else:parts.append([a,b])
        return parts
    for pop,end in [('history',650),('vintage',460)]:
        intervals=components(regions[pop])
        assert intervals[-1][1]==end
        assert intervals[0][0]<0
        reported=[(Q(r['lambda_left_open']),Q(r['lambda_right_open']))
                  for r in read('Limits/choices/GapRanges.csv') if r['pop']==pop]
        assert components(reported)==intervals
        print(pop,'smallest tail threshold in pence',end)


def archive():
    """Check the proof requirement against the published Y frontier."""
    Y={int(z['d']):int(z['new_upper']) for z in read('Release/tables/Certified.csv')}
    receipt={int(v['d']):(Q(v['intercept']),Q(v['slope']),int(v['nodes'])) for v in read('Release/Receipts.csv')}
    for z in read('Limits/inherited/ProofCost.csv'):
        open_caps=set(map(int,z['unresolved'].split()))
        prices=list(map(Q,z['prices'].split()))
        caps=list(map(int,z['packing'].split()))
        assert len(open_caps)==int(z['open'])
        assert len(prices)==len(caps)==int(z['ideal'])
        pending=open_caps.copy()
        for p in prices:
            m=min(Y[i]+p*i for i in Y)
            pending={i for i in pending if m<=Y[i]-1+p*i}
        assert not pending
        lower=Q(0)
        for i in caps:
            assert i in open_caps
            a=max(Q(Y[i]-Y[j]-1,j-i) for j in Y if j>i)
            b=min(Q(Y[j]-Y[i]+1,i-j) for j in Y if j<i)
            assert lower<=max(0,a)<b
            lower=b
        for tag in ('by_size','by_nodes'):
            bank=list(map(int,z[tag].split()))
            if tag=='by_size':assert len(bank)==int(z['archive'])
            else:assert sum(receipt[i][2] for i in bank)==int(z['nodes'])
            assert all(max(receipt[i][0]-d*receipt[i][1] for i in bank)>Y[d]-1 for d in open_caps)
    print('All inherited price packings and selected archive covers checked.')


if __name__=='__main__':
    joint()
    tail()
    archive()

