"""Check the finite search for a common resource-cost objective. Standard library only.

Production search sees the supporting points and a given ceiling. The full integer
curve is held back for verification, including comparisons for all feasible ceilings.
All searches compare cost values. Equal values need not return the same list.
"""
import csv
from pathlib import Path
from bisect import bisect_left,bisect_right
from collections import defaultdict
from math import gcd
from itertools import combinations_with_replacement
root=Path(__file__).resolve().parent
out=root/'prices'
out.mkdir(exist_ok=True)
def read(k):
    with (root.parent/'Release'/'tables'/(k+'.csv')).open(encoding='utf-8-sig') as f:
        return [r for r in csv.DictReader(f) if r['pop']=='history']
def save(k,rows):
    with (out/(k+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def hull(y):
    h=[]
    for j,v in enumerate(y):
        while len(h)>1:
            a,c=h[-2:]
            if (y[c]-y[a])*(j-c)<=(v-y[c])*(c-a):break
            h.pop()
        h.append(j)
    return h
class Menu:
    def __init__(self,pts):
        self.P=sorted(pts)
        self.ys=dict(pts)
        a=self.P[0]
        assert a==0
        self.frac=[(pts[a],1)]
        for c in self.P[1:]:
            self.frac.extend(((c-j)*pts[a]+(j-a)*pts[c],c-a) for j in range(a+1,c+1))
            a=c
        self.ceil=[(v+d-1)//d for v,d in self.frac]
    def start(self,D,b):
        return bisect_left(range(len(self.frac)),0,key=lambda j:D+b+j-self.ceil[j])
    def oracle(self,p,r):
        assert p>=0 and r>0 and gcd(p,r)==1
        j0=min(self.P,key=lambda j:p*j+r*self.ys[j])
        def solve(L,U):
            i=max(L,min(U,j0))
            v,d=self.frac[i]
            lb=p*i+(r*v+d-1)//d
            first=p*i+r*self.ceil[i]
            assert 0<=first-lb<r
            if first==lb:return first,1,first-lb,0
            step=1 if i==L else -1
            count=min(U-L+1,r)
            val=first
            for k in range(1,count):
                j=i+step*k
                val=min(val,p*j+r*self.ceil[j])
                if val==lb:break
            return val,(k+1 if count>1 else 1),first-lb,first-val
        return solve
def abstract():
    total=valid=checks=0
    # Arbitrary integer windows, including clipped intervals and flat prices.
    for n in range(1,8):
        for seq in combinations_with_replacement(range(8),n):
            y=seq[::-1];total+=1
            m=Menu({i:y[i] for i in hull(y)})
            if m.ceil!=list(y):continue
            valid+=1
            for p,r in [(0,1),(1,1),(3,2),(2,5),(7,4),(30,19)]:
                solve=m.oracle(p,r)
                for l in range(n):
                    best=10**9
                    for u in range(l,n):
                        best=min(best,p*u+r*y[u])
                        g,nk,_,_=solve(l,u)
                        assert best==g and nk<=r
                        checks+=1
    return dict(sequences=total,roundable=valid,windows=checks)
def main():
    obs=defaultdict(list);points=defaultdict(list)
    for z in read('Curves'):
        k=z['key'];j=int(z['j']);assert len(obs[k])==j
        obs[k].append(int(z['moves']))
        if int(z['supported']):points[k].append(j)
    jobs=[(0,1),(1,1),(3,2),(30,19),(2,1),(5,2),(7,2),(6,1),(29,2)]
    rows=[];emp=[]
    for z in read('Cases'):
        k=z['key'];D=int(z['D']);b=int(z['b']);y=obs[k];P=points[k]
        assert P==hull(y)
        m=Menu({i:y[i] for i in P})
        L=m.start(D,b)
        assert m.ceil==y and L==int(z['exact'])
        for p,r in jobs:
            solve=m.oracle(p,r);best=10**12
            near=extra=steps=clipped=uncertain=gap=mx=nc=0
            n=len(y)-L
            for q in range(L,len(y)):
                best=min(best,p*q+r*y[q])
                val,count,diff,saved=solve(L,q)
                assert best==val and count<=r and 0<=saved<=diff<r
                steps+=count;nc+=int(count>1);mx=max(mx,count)
                gap=max(saved,gap);extra+=int(saved>0)
                if (p,r)==(30,19):
                    emp.append(dict(key=k,q=q,minimum_extra=L,optimum_pence=val*10,
                        checks=count,first_minus_bound_pence=diff*10,first_regret_pence=saved*10))
            rows.append(dict(key=k,p=p,r=r,windows=n,checks=steps,more_than_one=nc,
                             max_checks=mx,first_suboptimal=extra,max_scaled_regret=gap))
    assert len(rows)==184*len(jobs) and len(emp)==57421
    save('CostByScreen',rows);save('CostWindows',emp)
    abstract_check=abstract();save('Enumeration',[abstract_check]);print(abstract_check)
    for p,r in jobs:
        selected=[z for z in rows if z['p']==p and z['r']==r]
        print(p,r,*[sum(z[t] for z in selected) for t in ['windows','checks','more_than_one','first_suboptimal']],
              *[max(z[t] for z in selected) for t in ['max_checks','max_scaled_regret']])
if __name__=='__main__':main()
