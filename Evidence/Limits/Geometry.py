"""One clipped edge, complete support. Integer pence or rational pence throughout.
Compute the price-filtered rule without reading the optimum. A deletion test
certifies every reported minimax value on the released single-limit design.
"""
from pathlib import Path
import csv
from collections import defaultdict, Counter
from fractions import Fraction as F
from functools import lru_cache
from bisect import bisect_left
from math import gcd
from Precision import read, choices, worst
from Slots import vertices

ROOT = Path(__file__).resolve().parent
OUT = ROOT/'geometry'


def emit(name, records):
    with (OUT/(name+'.csv')).open('w', encoding='utf8', newline='') as f:
        out = None
        for row in records:
            if out is None:
                out = csv.DictWriter(f, fieldnames=list(row))
                out.writeheader()
            out.writerow(row)


def pell(k):
    a,b = 0,1
    for _ in range(k):
        a,b = b,2*b+a
    return a


def stress():
    """Theorem 14. No enumeration of the large constructed populations.
    'lower' uses a specified competitor, so needs no global search.
    """
    for k in range(1,13):
        N = pell(k)
        M = pell(k-1) if k%2 else N-pell(k-1)
        R = [1]
        for h in range(1,k):
            R.append(R[-1]+pell(h)+(pell(h-1) if h%2==0 else 0))
            assert R[h]<=pell(h+1)
        x = (pow(M,-1,N)*R[-1]-1)%N+1
        for scale in (10,100,1000):
            L = N*scale
            w = N*L**3
            m = (2*N+M)*L**3-L*L-1
            theta = F(m,w)
            delta = F(L*L+1,w)
            tau = theta+delta**2
            assert gcd(m,w)==1 and 300<190*tau<1300
            y = lambda j: w+m-m*j//w
            b = y(x)-x
            G = (10*b+8)//9
            K = 2*w+m
            assert w+m<=G<=K and 9*G//10==b
            i=x
            start=[x]
            for j in range(1,k):
                h=k-j
                if h%2:
                    q,A,d,B=pell(j),pell(h),pell(j-1),pell(h+1)
                else:
                    q,A,d,B=pell(j)+pell(j-1),pell(h)+pell(h-1),pell(j),pell(h)
                assert q*B+d*A==N and (q*M+A)%N==(d*M-B)%N==0
                rem=F((i*m)%w,w)
                assert rem==F(R[h],N)-i*delta
                e,n = F(A,N)+q*delta,F(B,N)-d*delta
                assert 0<rem-e<min(e,n)
                i+=q
                start.append(i)
            assert F((i*m)%w,w)==F(1,N)-i*delta
            j=L-1-(L-1-pow(M,-1,N))%N
            assert i<j<w
            score=lambda t: tau*t+y(t)
            free0 = y(0)-b
            assert x<free0<w and score(x)<tau*free0+y(0)
            chosen = min(score(t) for t in start+[w])
            lower=190*(chosen-score(j))
            assert 0<lower<F(190,N)
            yield dict(k=k,N=N,M=M,scale=scale,w=w,m=m,K=K,G=G,b=b,x=x,
                       selected=' '.join(map(str,start)),competitor=j,
                       allowance=190*tau-300,lower=lower,supremum=F(190,N))


def check_steps(curves,menus):
    for key,y in curves.items():
        for a,c in zip(menus[key],menus[key][1:]):
            w=c-a
            rem=lambda i:w*y[i]-(c-i)*y[a]-(i-a)*y[c]
            for i in range(a+1,c):
                chain=vertices(y[i:c+1])
                z=i+chain[1]
                assert 2*rem(z)<rem(i)<w
                for k,v in enumerate(chain,1):
                    assert pell(k)*rem(i+v)<w
                yield dict(key=key,a=a,c=c,i=i,z=z,before=rem(i),after=rem(z),
                           ratio=F(rem(z),rem(i)),positions=len(chain)-1)


@lru_cache(None)
def filtered(y,held):
    chain=vertices(y)
    active=[]
    for t,j in enumerate(chain):
        if t:
            a=chain[t-1]
            if 190*(y[a]-y[j])<=300*(j-a):
                continue
        if t<len(chain)-1:
            b=chain[t+1]
            if 190*(y[j]-y[b])>=1300*(b-j):
                continue
        if (j,y[j]) not in held:
            active.append(j)
    all_lines=set(enumerate(y))|set(held)
    ans=[]
    for k in range(1,5):
        chosen=tuple(active[:k])
        plan=tuple((j,y[j]) for j in chosen)
        loss=worst(y,held+plan)[0]
        cert='zero'
        witnesses=[]
        if loss:
            assert len(plan)==k
            for j in chosen:
                other=tuple(sorted(all_lines-{(j,y[j])}))
                penalty,price=worst(y,other)
                witnesses.append((j,price,penalty))
            cert='forced' if min(row[2] for row in witnesses)>loss else 'open'
        ans.append((chosen,loss,cert,witnesses))
    return ans


def run():
    curves,menus=defaultdict(list),defaultdict(list)
    cases={v['key']:v for v in read('Cases')}
    for v in read('Curves'):
        k=v['key']
        curves[k].append(int(v['moves']))
        if int(v['supported']):
            menus[k].append(int(v['j']))
    emit('Contractions',check_steps(curves,menus))
    emit('Sharp',stress())
    stats=defaultdict(Counter)
    deletes=[]
    def plans():
        with (ROOT/'slots/Plans.csv').open(encoding='utf8',newline='') as f:
            for v in csv.DictReader(f):
                key=v['key']
                x,c,b=map(int,(v['x'],v['c'],v['b']))
                data=choices(curves[key],menus[key],x,c,b+int(cases[key]['D']))
                tags=(['binding',v['pop']] if int(v['binding']) else [])+[
                    tag for tag in ['band','main'] if int(v[tag])]
                row={tag:v[tag] for tag in ('key','b','x','c','binding','band','main')}
                for k,(sel,loss,cert,wit) in enumerate(filtered(*data),1):
                    positions=' '.join(str(x+i) for i in sel)
                    name=str(k)
                    row['lists'+name]=positions
                    row['pence'+name]=loss
                    row['proof'+name]=cert
                    for j,q,p in wit:
                        deletes.append(dict(key=key,b=b,x=x,k=k,deleted=x+j,
                                            allowance=q,exclusion=p,loss=loss))
                    for tag in tags:
                        s=stats[tag,k]
                        s['windows']+=1
                        s[cert]+=1
                        s['lists']+=len(sel)
                        s['max_pence']=max(loss,s['max_pence'])
                        for method in ('greedy','exact'):
                            s[method+'_diff']+=positions!=v[method+name+'_lists']
                            assert F(v[method+name])==loss
                        assert cert!='open'
                yield row
    emit('Filtered',plans())
    emit('Deletion',deletes)
    emit('Summary',(dict(design=tag,slots=k,**{q:s[q] for q in
        'windows zero forced open lists max_pence greedy_diff exact_diff'.split()})
        for (tag,k),s in sorted(stats.items())))
    print('Price-filtered design',stats['binding',2],len(deletes),'deletion witnesses')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    OUT.mkdir(exist_ok=True)
    run()
