"""Check the endpoint augmentation by direct envelopes and interval reachability."""
from collections import defaultdict,Counter
from fractions import Fraction as F
from itertools import combinations
from math import gcd

from CheckCeilings import C,T,read,push,requests,value,possible,validate


def key(row):
    return row['design'],row['key'],int(row['x']),int(row['U']),int(row['b'])


def main():
    cases={r['key']:r for r in read(T,'Cases')}
    curves=defaultdict(list)
    for r in read(T,'Curves'):
        curves[r['key']].append(int(r['moves']))
    support=defaultdict(list)
    for k,y in curves.items():
        for j in range(len(y)):
            push(support[k],y,j,True)
    expected={}
    for row in read(C,'Plans'):
        if row['best']!='0':
            expected[key(row)]=F(row['best']),F(row['exact'])
    assert len(expected)==460
    grid={(w,t*w//10) for w in range(50,100) for t in range(5,10)}
    bad=Counter()
    for row in read(C,'Fifth'):
        d,k,x,U,b=key(row)
        four,e=F(row['four']),F(row['exact'])
        if d=='constructed':
            w,m,G=map(int,(row['w'],row['m'],row['G']))
            grid.remove((w,U))
            assert x==w//10 and k=='W'+str(w)
            assert m==next(t for t in range(1,2*w) if 10*t>=19*w and gcd(t,w)==1)
            K=2*w+m
            assert w+m<=G<=K and G==(10*b+8)//9 and 9*G//10==b
            scale=F(12*K,100)/(20*K+G-F(K-G,2)+w+m)
            assert 0<scale*(3+F(m,w))<1
            y=[next(r for r in range(w,w+m+1) if w*r+j*m>=w*(w+m))
               for j in range(w+1)]
            assert b==y[x]-x
            P=[]
            for i in range(w+1):
                push(P,y,i,True)
            assert P==[0,w]
            D=0
        else:
            assert expected.pop(key(row))==(four,e)
            y=curves[k]
            P=support[k]
            D=int(cases[k]['D'])
        part=tuple(y[x:U+1])
        free={(max(j,y[j]-b-D)-x,y[j]) for j in P if max(j,y[j]-b-D)<=U}
        target=set(enumerate(part))
        def loss(budgets):
            return value(free|{(j-x,y[j]) for j in budgets},target)
        if d=='constructed':
            win=list(requests(y,x,b,U))[-1][-1]
            singleton=min(range(x,U+1),key=lambda i:loss((i,)))
            greedy=min(loss((singleton,j)) for j in range(x,U+1))
            assert four==min(greedy,loss(win[:2]),loss((x,U)),loss((win[0],win[-1])))
            assert possible(part,free,e)
            if e:
                assert not possible(part,free,e-F(1,(U-x)*e.denominator))
            if w==75 and U==45:
                assert loss((7,42))==e==50
                validate(part,free,target,(0,F(100,3),F(255,4)),e)
        for name,size in [('right',0),('edge1',1),('edge2',2)]:
            pairs=[(x,U-1)] if size==0 else combinations(
                sorted(set(range(x,x+size+1))|set(range(U-size,U+1))),2)
            result=min((loss(pair),pair) for pair in pairs)
            assert result==(F(row[name]),tuple(map(int,row[name+'_budgets'].split())))
            assert min(result[0],four)>=e
            bad[d,name]+=int(min(result[0],four)>e)
    assert not expected and not grid
    for name in ('right','edge1','edge2'):
        assert bad['inside',name]==bad['main',name]==0
        assert bad['constructed',name]==24
    print('Endpoint checks passed for all positive-loss proposals and 250 constructed windows.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()
