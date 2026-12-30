"""Finite tests for the two release corollaries. Enumerate every plan and permitted supplement."""
from itertools import combinations_with_replacement
from pathlib import Path
from csv import DictWriter
def supported(y,j):
    # compare price thresholds by cross multiplication, including ties
    return all((y[i]-y[j])*(k-j)>=(y[j]-y[k])*(j-i)
               for i in range(j) for k in range(j+1,len(y)))
totals=[]
for g in (0,1,2,3,4,5,6,8):
    units=pairs=diff=hit=allpairs=0
    for J in range(6):
        for t in combinations_with_replacement(range(7),J):
            y=tuple(J+v for v in reversed(t))+(J,)
            P=[j for j in range(J+1) if supported(y,j)]
            def cost(j,x):return 4*(y[j]-x)+g*x
            W=[cost(j,j) for j in range(J+1)]
            assert min(W)==min(W[j] for j in P)
            cx=[];ca=[];area=0
            for q in range(J+1):
                x=min(cost(j,k) for k in range(q+1) for j in range(k+1))
                a=min(cost(j,k) for k in range(q+1) for j in P if j<=k)
                p=max(j for j in P if j<=q)
                assert x<=a
                if g<=4:
                    assert x==cost(q,q) and a==cost(p,q)
                else:
                    assert x==min(W[:q+1]) and a==min(W[j] for j in P if j<=q)
                area+=y[p]-y[q];cx.append(x);ca.append(a)
            sweep=counts=0
            for b in range(y[0]+1):
                X=[q for q,x in enumerate(cx) if x<=4*b]
                A=[q for q,a in enumerate(ca) if a<=4*b]
                assert bool(X)==bool(A)
                if X:sweep+=A[0]-X[0]
                counts+=len(X)-len(A);pairs+=J+1
            assert sweep==counts
            if g<=4:assert counts==area
            units+=1;diff+=int(counts!=area);hit+=int(counts>0);allpairs+=counts
    totals.append(dict(gamma=g/4,profiles=units,tests=pairs,changes=allpairs,profiles_changed=hit,area_violations=diff))
with (Path(__file__).parent/'tables'/'Corollaries.csv').open('w',newline='') as fp:
    w=DictWriter(fp,fieldnames=totals[0].keys());w.writeheader();w.writerows(totals)
print(totals)
