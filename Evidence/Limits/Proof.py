"""Point and price queries, Online Appendix S36.
The controller sees only U,L and exact responses, never the reference vector.
All instances are replays of disclosed arrays, not measurements of solver time.
"""
from fractions import Fraction as Q
from itertools import combinations_with_replacement, groupby
from math import ceil
from pathlib import Path
import sys
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent/'Decision'))
from Model import records, Prefix, read_csv, save

out = root/'proofs'


def intervals(U, P):
    # Comparisons by cross products. The endpoints of the domain are known.
    res = {}
    for i in P:
        a,b = 0,1
        c,f = U[0]+1-U[i],i
        for j in range(1,i):
            z = U[j]+1-U[i]
            if z*f < c*(i-j):
                c,f = z,i-j
        for j in range(i+1,len(U)):
            z = U[i]-1-U[j]
            if z*b > a*(j-i):
                a,b = z,j-i
        res[i] = Q(a,b),Q(c,f)
    return res


def pick(I):
    i = min(I, key=lambda j:(I[j][1],j))
    b = I[i][1]
    x = max(a for a,_ in I.values() if a < b)
    return i,(b+x)/2


def packing(Y,L):
    I = intervals(Y,[i for i,v in enumerate(Y) if L[i]<v])
    empty = [i for i,(a,b) in I.items() if a>=b]
    for i in empty:
        del I[i]
    n = 0
    while I:
        i,t = pick(I)
        n += 1
        assert all(a<t<b for a,b in I.values() if a<I[i][1])
        I = {j:(a,b) for j,(a,b) in I.items() if a>=I[i][1]}
    return len(empty),n


def run(U,L,query):
    # query(i,None) supplies the exact value at i.
    # query(i,t) supplies a minimizing index and its exact value at price t.
    U,L = list(U),list(L)
    log = []
    while U != L:
        P = [i for i,u in enumerate(U) if u>L[i]]
        I = intervals(U,P)
        empty = [j for j,(a,b) in I.items() if a>=b]
        i,t = (empty[0],None) if empty else pick(I)
        j,v = query(i,t)
        old = U[j]
        if t is None:
            assert i==j
            U[j] = L[j] = v
            a = None
            progress = old>v
        else:
            a = v+t*j
            known = min(u+t*k for k,u in enumerate(U))
            assert a<=known
            progress = a<known
            if progress:
                assert v<old
                U[j] = v
            L = [max(x,ceil(a-t*k)) for k,x in enumerate(L)]
            assert progress or all(L[k]==U[k] for k,(s,f) in I.items() if s<t<f)
        assert all(x<=y for x,y in zip(L,U))
        log.append(dict(step=len(log)+1,kind='point' if t is None else 'price',
                        target=i,slope=str(t),intercept=str(a),reply=j,previous=old,value=v,
                        improved=int(progress),remaining=sum(x<y for x,y in zip(L,U))))
    return U,log


def check(Y,U,L,brute=False):
    assert Y[0]==U[0]==L[0] and Y[-1]==U[-1]==L[-1]
    assert all(l<=y<=u for l,y,u in zip(L,Y,U))

    def oracle(i,t):
        j = i if t is None else min(range(len(Y)), key=lambda k:Y[k]*t.denominator+t.numerator*k)
        return j,Y[j]

    result,log = run(U,L,oracle)
    assert result==list(Y)
    ne,np = packing(Y,L)
    s = sum(x>y for x,y in zip(U,Y))
    n = len(log)
    improve = sum(x['improved'] for x in log)
    assert n-improve<=ne+np<=n and improve<=s
    if not s:
        assert n==ne+np
    if brute:
        # Independent set cover on all cells of the line arrangement, with singletons.
        m = len(Y)
        slopes = {Q(0)}
        for i in range(m):
            for j in range(i+1,m):
                slopes.update(Q(Y[i]-Y[j]+k,j-i) for k in (-1,0,1) if Y[i]-Y[j]+k>0)
        z = sorted(slopes)
        sets = [1<<i for i in range(1,m-1)]
        for a,b in zip(z,z[1:]+[z[-1]+1]):
            t = (a+b)/2
            p = min(v+t*j for j,v in enumerate(Y))
            sets.append(sum(1<<i for i in range(1,m-1) if ceil(p-t*i)==Y[i]))
        mask = sum(1<<i for i in range(1,m-1) if L[i]<Y[i])
        seen = {0}
        it = 0
        while mask not in seen:
            seen.update({(x|y)&mask for x in seen for y in sets})
            it += 1
        assert it==ne+np
    return dict(caps=len(Y),open=sum(x>y for x,y in zip(U,L)),wrong=s,
                empty=ne,packing=np,minimum=ne+np,points=sum(x['kind']=='point' for x in log),
                prices=sum(x['kind']=='price' for x in log),improvements=improve,requests=n,slack=ne+np+s-n),log


def main():
    out.mkdir(exist_ok=True)
    runs,steps,small = [],[],[]

    def test(pop,key,d,Y):
        # Densities of initially correct incumbents. A tighter feasible list can be reused.
        L = [Y[0]]+[Y[-1]]*(len(Y)-1)
        for stride in (1,4,len(Y)):
            u = [Y[i-i%stride] for i in range(len(Y))]
            u[-1] = Y[-1]
            z,log = check(Y,u,L)
            runs.append(dict(pop=pop,key=key,start=d,seed=('full','quarter','ends')[len(runs)%3],**z))

    for key,row,items in records():
        p = Prefix(items)
        g = p.target()
        D,R,M = p.limits(g)
        # At most 33 consecutive budgets centered in the available interval.
        left = D+max(0,(R-D-32)//2)
        Y = [p.moves(d,g) for d in range(left,min(left+33,R+1))]
        test(row['pop'],key,left,Y)
    for (pattern,m),grp in groupby(read_csv(root/'fine/StressFrontiers.csv'),lambda z:(z['pattern'],int(z['m']))):
        if m<=16:
            test('protected',pattern+'_'+str(m),0,[int(z['r']) for z in grp])
    ref = {int(z['d']):int(z['new_upper']) for z in read_csv(root.parent/'Release/tables/Certified.csv')}
    Y = [ref[i] for i in range(768,1011)]
    prior = read_csv(root/'reuse/Start.csv')
    assert [int(v['d']) for v in prior]==list(range(768,1011))
    L = [int(v['lower']) for v in prior]
    for tag,u in [('first',[int(v['upper']) for v in prior]),('repaired',Y)]:
        z,log = check(Y,u,L)
        runs.append(dict(pop='Y',key='Y',start=768,seed=tag,**z))
        steps.extend(dict(seed=tag,**x) for x in log)
    for m in range(3,8):
        n = k = nmax = 0
        for y in combinations_with_replacement(range(5),m):
            if y[0]!=0 or y[-1]!=4:
                continue
            Y = list(reversed(y))
            L = [4]+[0]*(m-1)
            z,_ = check(Y,Y,L,True)
            k += 1
            for a in combinations_with_replacement(range(5),m-2):
                U = [4]+list(reversed(a))+[0]
                if all(x>=y for x,y in zip(U,Y)):
                    z,_ = check(Y,U,L)
                    n += 1
                    nmax += z['slack']==0
        small.append(dict(length=m,frontiers=k,starts=n,tight=nmax))
    save(out/'Windows.csv',runs)
    save(out/'Steps.csv',steps)
    save(out/'Enumeration.csv',small)
    for (g,s),values in groupby(sorted(runs,key=lambda z:(z['pop'],z['seed'])),lambda z:(z['pop'],z['seed'])):
        rows = list(values)
        print(g,s,len(rows),*[str(k)+'='+str(sum(v[k] for v in rows)) for k in z],
              'nontrivial',sum(v['minimum']>0 for v in rows))
    print(small)


if __name__=='__main__':
    main()

