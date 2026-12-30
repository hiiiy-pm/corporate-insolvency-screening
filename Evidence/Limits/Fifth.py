"""Post hoc endpoint checks after inspecting the four-rule disagreements.

Keep the two sampling frames separate. The best-of-four portfolio cannot be
improved in the zero-loss windows, so evaluate additional candidates only in
the remaining data windows. Also test a local family around a counterexample.
"""
import csv
from itertools import combinations
from math import gcd
from fractions import Fraction as F
from collections import Counter, defaultdict

import Ceilings as C
from Precision import choices, read


def budgets(y):
    """One added proposal and all pairs within one or two of either end."""
    z=len(y)-1
    yield 'right',[(0,z-1)]
    for size in (1,2):
        points=[i for i in range(z+1) if min(i,z-i)<=size]
        yield 'edge'+str(size),list(combinations(points,2))


def compare(design,key,x,U,b,w,m,G,y,held,prior,exact):
    active=C.active(y)
    target=tuple((j,y[j]) for j in active)
    data=dict(design=design,key=key,x=x,U=U,b=b,w=w,m=m,G=G,
              four=prior,exact=exact)
    for name,pairs in budgets(y):
        def score(sel):
            lines=held+tuple((i,y[i]) for i in sel)
            return C.score(lines,target)
        loss,sel=min((score(pair),pair) for pair in pairs)
        assert loss>=exact
        data[name]=loss
        data[name+'_budgets']=' '.join(str(i+x) for i in sel)
    assert prior>=exact
    return data


def frames():
    cases={row['key']:row for row in read('Cases')}
    curves,menus=defaultdict(list),defaultdict(list)
    for r in read('Curves'):
        k=r['key']
        curves[k].append(int(r['moves']))
        if int(r['supported']):
            menus[k].append(int(r['j']))
    with (C.OUT/'Plans.csv').open(encoding='utf8',newline='') as stream:
        for row in csv.DictReader(stream):
            if row['best']=='0':
                continue
            k=row['key']
            x,U,b=map(int,(row['x'],row['U'],row['b']))
            y,held=choices(curves[k],menus[k],x,U,b+int(cases[k]['D']))
            yield compare(row['design'],k,x,U,b,'','','',y,held,F(row['best']),F(row['exact']))
    # This deterministic neighbourhood was chosen after finding the w=75 case.
    for w in range(50,100):
        m=next(i for i in range((19*w+9)//10,2*w) if gcd(i,w)==1)
        x=w//10
        Y=[w+m-m*j//w for j in range(w+1)]
        b=Y[x]-x
        G=(10*b+8)//9
        assert w+m<=G<=2*w+m and 9*G//10==b
        for t in range(5,10):
            U=t*w//10
            y,held=choices(Y,[0,w],x,U,b)
            result=C.solve(y,held)[1]
            yield compare('constructed','W'+str(w),x,U,b,w,m,G,y,held,
                          result['best'][0],result['exact'][0])


def main():
    counts=defaultdict(Counter)
    with (C.OUT/'Fifth.csv').open('w',encoding='utf8',newline='') as f:
        writer=None
        for row in frames():
            if writer is None:
                writer=csv.DictWriter(f,fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
            z=counts[row['design']]
            e=row['exact']
            z['tested']+=1
            z['four']+=int(row['four']>e)
            for method in ['right','edge1','edge2']:
                z[method]+=int(min(row['four'],row[method])>e)
    for design,z in sorted(counts.items()):
        print(design,dict(z))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()
