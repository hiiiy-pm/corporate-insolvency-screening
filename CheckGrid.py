"""Audit all integer-price maxima via an independent hull stack on the residues."""
from pathlib import Path
from collections import Counter
from fractions import Fraction as Q
from functools import lru_cache
import csv,math

base=Path(__file__).resolve().parent/'Evidence/Limits/geometry'

@lru_cache(None)
def recover(p,s):
    ans=[(0,0,[0]) for _ in range(6)]
    for g in range(1,s):
        rem=[(p*i+g)%s for i in range(s)]
        z=rem.index(0)
        h=[]
        for i in range(z,-1,-1):
            while len(h)>1:
                a,b=h[-2:]
                if (a-b)*(rem[i]-rem[b])>(b-i)*(rem[b]-rem[a]):
                    break
                h.pop()
            h.append(i)
        h=h[::-1]
        assert len(h)<=6
        for i,j in enumerate(h):
            if rem[j]>ans[i][0]:
                ans[i]=(rem[j],g,h)
    return ans

def main():
    gaps=Counter()
    cases=set()
    bottom={}
    count=0
    with (base/'Grid.csv').open(encoding='utf8',newline='') as source:
        for r in csv.DictReader(source):
            q=int(r['allowance'])
            k=int(r['k'])
            cases.add((q,k))
            rate=Q(300+q,190)
            p,s=rate.as_integer_ratio()
            assert (int(r['P']),int(r['s']))==(p,s)
            v,g,h=recover(p%s,s)[k-1]
            assert g==int(r['g']) and h==list(map(int,r['path'].split()))
            d=190//s
            assert v*d==int(r['loss'])
            if v==0:
                assert r['w']==''
                continue
            count+=1
            m,w,x,n,G,b,j=[int(r[f]) for f in ['m','w','x','firms','G','b','first_optimum']]
            assert w*p-s*m==s and math.gcd(w,m)==1 and m<7*w
            assert n==10*(2*w+m) and w+m<=G<=n//10
            y=lambda i:w+m-m*i//w
            assert 9*G//10==b==y(x)-x<y(x-1)-x+1
            bill=lambda i:(300+q)*i+190*y(i)
            # The bill cannot fall at lag s since the drop in s steps is <= p.
            optimum=min(range(x,x+s),key=bill)
            assert j==optimum==x+h[-1]
            assert y(0)-b>=x and y(0)>y(x)
            assert min([bill(x+i) for i in h[:k]]+[bill(w)])-bill(j)==v*d
            if v*d>gaps[k]:
                gaps[k]=v*d
                bottom[k]=m,w,q
    assert cases=={(i,j) for i in range(1001) for j in range(1,7)} and count==2967
    assert [gaps[k] for k in range(1,7)]==[189,92,35,14,3,0]
    assert all(300*w<190*m<3*190*w for m,w,q in bottom.values())
    print(len(cases),'price and size pairs,',count,'positive witnesses',bottom)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()
