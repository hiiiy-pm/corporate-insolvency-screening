"""S60. Check comparisons by direct pricing on expanded clips.

Reconstruct the French inputs from the grouped records. For each candidate
envelope use both endpoint prices and every in-range intersection. Include the
executable predecessor in every price comparison. The only import of the
solver is as a black box for the additional boundary test.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from itertools import combinations, product
from math import gcd
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent/'Evidence'
LIM = ROOT/'Limits'
FOLDER = LIM/'anchor'
sys.path.insert(0,str(LIM))


def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)


class Explicit:
    def __init__(self,Y,L,H,B):
        self.Y,self.L,self.H,self.B = Y,L,H,B
        self.N = len(Y)
        self.I = range(len(Y))
        self.free = [(-Y[0],0)] if -Y[0]<len(Y) else []
        self.a = [L*i+B*h for i,h in enumerate(Y)]
        self.b = [H*i+B*h for i,h in enumerate(Y)]
        self.lo,self.hi = min(self.a),min(self.b)

    def risk(self,*positions):
        lines = [(i,self.Y[i]) for i in positions]+self.free
        B,L,H = self.B,self.L,self.H
        worst = max(min(L*i+B*h for i,h in lines)-self.lo,
                    min(H*i+B*h for i,h in lines)-self.hi)
        for (i,y),(j,z) in combinations(lines,2):
            p,d = B*(y-z),j-i
            if d<0:
                p,d = -p,-d
            if L*d < p < H*d:
                gap = min(p*k+B*d*u for k,u in lines)-min(
                    p*k+B*d*u for k,u in enumerate(self.Y))
                if gap>worst*d:
                    worst = Q(gap,d)
        return worst

    def audit(self,e,selection):
        if selection is not None:
            assert len(selection)<=2 and self.risk(*selection)==e
        if e==0:
            return
        if self.free:
            assert self.free[0][0]*self.L-self.lo>=e
            assert self.free[0][0]*self.H-self.hi>=e
        # A better pair has to have a line improving strictly at each end.
        # If a single line meets both tests it would improve everywhere by
        # convexity of its regret. Include repeated indices to detect that.
        low = [i for i in self.I if self.a[i]-self.lo<e]
        high = [i for i in self.I if self.b[i]-self.hi<e]
        assert all(self.risk(i,j)>=e for i,j in product(low,high))

    def five(self):
        if not self.Y[0]:
            return 0
        first = max(i for i in self.I if self.b[i]==self.hi)
        last = min(i for i in self.I if self.a[i]==self.lo)
        if first>=last:
            return 0
        opt = self.risk(first,last)
        if opt==0:
            return 0
        # Next active line by steepest drop and farthest index at a tie.
        nxt = max(range(first+1,self.N),
                  key=lambda i:(Q(self.Y[first]-self.Y[i],i-first),i))
        seed = min(self.I,key=self.risk)
        return min(opt,self.risk(first,nxt),self.risk(0,self.N-1),
                   self.risk(0,self.N-2),
                   min(self.risk(seed,j) for j in self.I if j!=seed))

    def compare(self,p,e):
        labels = ('one','inward','two','walk','bisect')
        if not self.Y[0]:
            assert e==0
            return dict.fromkeys(labels,(0,0))
        left = self.H>=self.B*(p+2)
        t,prices = (0,self.a) if left else (self.N-1,self.b)
        opp = self.b if left else self.a
        assert all(opp[j]>=opp[t]+self.B for j in self.I if j!=t)
        if prices[t]==min(prices):
            assert self.risk(t)==e==0
            return dict.fromkeys(labels,(0,1))
        def order(i):
            return prices[i],abs(i-t)
        a = min(self.I,key=order)
        v = self.risk(t,a)
        out = dict(one=(v,1),inward=(v,1))
        k = min((j for j in self.I if abs(j-t)<abs(a-t)),key=order)
        if prices[k]<min(prices[t],prices[a]+self.B):
            out['inward'] = min(v,self.risk(t,k)),2

        # Pareto test by direct comparison, without modular arithmetic.
        pool = [i for i in self.I if prices[i]<min(prices[t],prices[a]+self.B)]
        def dominates(i,j):
            return order(i)<order(j) and (prices[t]-prices[i])*abs(t-j)>=(
                   prices[t]-prices[j])*abs(t-i)
        f = sorted([j for j in pool if not any(dominates(i,j) for i in pool)],key=order)
        losses = [self.risk(t,j) for j in f]
        assert min(losses)==e
        out['two'] = min(losses[:2]),min(2,len(f))
        # Crossing is the first index whose total loss equals endpoint loss.
        # Reconstruct the number of midpoint comparisons from its rank.
        k = next((q for q,j in enumerate(f) if losses[q]==prices[j]-prices[a]),len(f))
        steps,first,n = 0,0,len(f)
        while n:
            steps += 1
            if k<=first+n//2:
                n //= 2
            else:
                first += n//2+1
                n -= n//2+1
        out['walk'] = e,min(k+1,len(f))
        out['bisect'] = e,steps
        return out


def compare():
    totals = defaultdict(Counter)
    def verify(tags,w,m,x,U,Y,e,lists,tariff=(300,1300,190),row=None):
        assert Y==[-(j*m//w) for j in range(x,U+1)]
        z = Explicit(Y,*tariff)
        z.audit(e,[int(i)-x for i in lists.split()])
        five = z.five()
        values = z.compare(m//w,e)
        if row:
            assert Q(row['five'])==five
        for tag in tags:
            c = totals[tag]
            c['windows']+=1
            c['positive']+=int(e>0)
            c['five_miss']+=int(five>e)
            c['five_max']=max(c['five_max'],five-e)
            for k,(v,n) in values.items():
                if row:
                    assert v==Q(row[k]) and n==int(row[k+'_checks'])
                assert v>=e
                c[k+'_miss']+=int(v>e)
                c[k+'_max']=max(c[k+'_max'],v-e)
                c[k+'_checks']+=n
                c[k+'_limit']=max(c[k+'_limit'],n)

    files=ROOT/'Release'/'tables'
    dates={r['key']:r['date'] for r in read(files/'Capacity.csv') if r['pct']=='90'}
    curves=defaultdict(list)
    support=defaultdict(list)
    for r in read(files/'Curves.csv'):
        curves[r['key']].append(int(r['moves']))
        if int(r['supported']):
            support[r['key']].append(int(r['j']))
    for r in read(LIM/'ceilings'/'Plans.csv'):
        if r['design']!='inside':
            continue
        name,x,U = r['key'],int(r['x']),int(r['U'])
        h = support[name]
        i = bisect_right(h,x)
        a,c = h[i-1:i+1]
        y = curves[name]
        tag = 'intake' if r['pop']=='vintage' else (
              'later' if dates[name]>'2022-04-30' else 'early')
        lst = ' '.join(str(int(q)-a) for q in r['exact_lists'].split())
        verify(('inside',tag),c-a,y[a]-y[c],x-a,U-a,
               [v-y[a] for v in y[x:U+1]],Q(r['exact']),lst)
    print('French windows and date split verified.',flush=True)
    for tag,file in [('broad',LIM/'logpairs'/'Stress.csv'),('local',LIM/'ceilings'/'Fifth.csv')]:
        for r in read(file):
            if tag=='local' and r['design']!='constructed':
                continue
            w,m,x,U = [int(r[k]) for k in ('w','m','x','U')]
            y = [-(i*m//w) for i in range(x,U+1)]
            if tag=='local':
                lines = Explicit(y,300,1300,190)
                lines.audit(Q(r['exact']),None)
                ls = next((str(x+i)+' '+str(x+j) for i,j in product(lines.I,repeat=2)
                           if lines.a[i]-lines.lo<=Q(r['exact'])
                           and lines.b[j]-lines.hi<=Q(r['exact'])
                           and lines.risk(i,j)==Q(r['exact'])))
            else:
                ls = r['lists']
            verify((tag,),w,m,x,U,y,Q(r['exact']),ls)
    used = set()
    for r in read(FOLDER/'Transfer.csv'):
        w,m,x,U,L,H,B = [int(r[k]) for k in ('w','m','x','U','L','H','B')]
        assert w in (23,41,103) and gcd(m,w)==1 and 301*w<=190*m<=870*w
        assert (x,U) in ((w//13,2*w//5),(w//5,4*w//5),(w//3,6*w//7))
        assert (L,H,B)==((300,1300,190) if r['design']=='transfer' else (301,870,190))
        assert int(r['G'])==w+m and int(r['b'])==w+m-m*x//w-x
        used.add((w,m,x,U,L))
        verify((r['design'],),w,m,x,U,[-(i*m//w) for i in range(x,U+1)],
               Q(r['exact']),r['lists'],(L,H,B),r)
    assert len(used)==2946
    for r in read(FOLDER/'Summary.csv'):
        c = totals.pop(r['design'])
        assert c and set(c)==set(r)-{'design'}
        for k in c:
            assert Q(r[k])==c[k],(r['design'],k,c[k],r[k])
    assert not totals
    print('All candidate comparisons verified.',flush=True)

def boundary():
    from Anchor import solve
    for r in read(FOLDER/'Family.csv'):
        B,L,H,w,m,x,U = (int(r[k]) for k in ('B','L','H','w','m','x','U'))
        assert H-L==3*B-2 and gcd(m,w)==1 and U==2*x
        assert int(r['b'])==w+m-m*x//w-x and int(r['G'])==w+m
        z = Explicit([-(m*i//w) for i in range(x,U+1)],L,H,B)
        assert not z.free
        assert z.risk(0,U-x)==Q(r['outer'])>Q(r['inside'])
        assert z.risk(1,U-x-1)==Q(r['inside'])==Q(r['optimum'])==B-1
        z.audit(B-1,[1,U-x-1])
    total=0
    for r in read(FOLDER/'Boundary.csv'):
        B,L,H,delta=(int(r[k]) for k in ('B','L','H','delta'))
        assert H-L==3*B-1+delta
        c = Counter()
        for w in range(3,12):
            for m in range(1,6*w):
                if gcd(m,w)!=1:
                    continue
                for x in range(1,w):
                    for U in range(x,w):
                        e,ls,n=solve(w,m,x,U,L,H,B)
                        z = Explicit([-(m*i//w) for i in range(x,U+1)],L,H,B)
                        z.audit(e,[i-x for i in ls])
                        c['windows']+=1
                        c['positive']+=int(e>0)
                        c['max_checks']=max(c['max_checks'],n)
        assert all(c[k]==int(r[k]) for k in c)
        total+=c['windows']
    assert total==137376
    print('Integer boundary and eight counterexamples verified.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    compare()
    boundary()
