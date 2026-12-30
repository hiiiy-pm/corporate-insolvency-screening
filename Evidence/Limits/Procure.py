"""A local reserve and its certificate, on consecutive support budgets (S51).

Forecasts guide the query sequence. Only endpoint, point and price replies
are accepted evidence. All costs are illustrative point equivalents.
"""
from pathlib import Path
from collections import Counter, defaultdict
import csv
from Precision import prices, cover
from functools import lru_cache

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'procure'
EPS=(0,1,10,25,50,100)
FEES=(0,1,4)
# alpha in quarter points
PRICES=(1,2,4,8,16,32,64)

def read(name):
    with (ROOT/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)

def write(name,rows):
    with (OUT/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def prefix(y,u,tol):
    """Relative coordinates. Last turnover is 0. u is D+b+a-y_c."""
    w=len(y)-1
    first=max(1,-u)
    best=300*w
    for j in range(first,w):
        if best<=300*j+tol:
            return j-first
        # This point is now bought whether or not the reply is feasible.
        if y[j]<=j+u:
            best=min(best,300*j+190*y[j])
    return w-first

def protected(y,u,tol,p,need):
    # Can an equally small reserve also beat the first unproved bound?
    w=len(y)-1
    t=max(1,-u)+p
    if t==w:
        return need
    x=next(i for i in range(w+1) if y[i]<=i+u)
    first=y[0]-u
    assert x<t
    target=y[x:t]+(0,)
    bank=[]
    for j in range(x,t):
        span=prices(target,j-x,y[j],tol)
        if span is not None:
            bank.append((*span,False,j))
    if first<t:
        span=prices(target,first-x,y[0],tol)
        if span is not None:
            bank.append((*span,True,first))
    k=len(cover(bank,0))
    assert need<=k<=need+1
    return k

@lru_cache(None)
def predicted(w,m,u):
    # Forecast uses no interior observations. Confirm each returned value.
    curve=tuple(m-m*j//w for j in range(w+1))
    return curve,tuple(prefix(curve,u,tol) for tol in EPS)

def main():
    OUT.mkdir(exist_ok=True)
    d={r['key']:int(r['D']) for r in read('../Release/tables/Cases')}
    y=defaultdict(list)
    prev={}
    for r in read('../Release/tables/Curves'):
        k=r['key']
        if int(r['supported']):
            if y[k]:prev[k,len(y[k])]=a
            a=len(y[k])
        y[k].append(int(r['moves']))
    stats=defaultdict(Counter)
    plans=[]
    for r in read('slots/Plans'):
        k=r['key']
        b,x,c=map(int,(r['b'],r['x'],r['c']))
        if x==c:
            continue
        a=prev[k,c]
        w,m,u=c-a,y[k][a]-y[k][c],b+d[k]+a-y[k][c]
        assert a<x<c and u<m
        curve,points=predicted(w,m,u)
        # Evaluation only. A mismatch would signal an out-of-model window.
        assert list(curve)==[v-y[k][c] for v in y[k][a:c+1]]
        M=[int(r['need'+str(e)]) for e in EPS]
        tag=['binding',r['pop']]+[s for s in ('band','main') if int(r[s])]
        base=dict(key=k,b=b,a=a,c=c,x=x,u=u,main=r['main'],band=r['band'])
        for j,e in enumerate(EPS):
            p,h=points[j],M[j]
            assert p>=h
            base['checks'+str(e)]=p
            base['keep'+str(e)]=h
            extra=protected(curve,u,e,p,h)-h
            base['extra'+str(e)]=extra
            for label in tag:
                stats[label,e][p,h,extra]+=1
        plans.append(base)
    write('Edges',plans)
    bills=[]
    for (tag,e),counts in sorted(stats.items()):
        for g in FEES:
            for alpha4 in PRICES:
                for h in (0,1,4):
                    n=price=points=ties=store=direct=one=paid=blind=grant=held=0
                    for (p,m,more),f in counts.items():
                        # A single extra point removes the residual proof premium.
                        unit=4*(1+g)
                        chord=alpha4+4*g
                        add=int(more and h>1+g)
                        keep=m+more-add
                        d4=unit*(p+add)+4*h*keep
                        v4=(unit+4*h)*m+chord
                        n+=f
                        store+=f*(m if d4>v4 else keep)
                        held+=f*m
                        direct+=f*d4
                        one+=f*v4
                        paid+=f*min(d4,v4)
                        price+=f*(d4>v4)
                        ties+=f*(d4==v4)
                        points+=f*(m if v4<d4 else p+add)
                        # Cap applies to h=0. After buying the chord, either
                        # finish the prefix or purchase a fresh reserve.
                        cut=chord//unit
                        if not h:
                            blind+=f*(d4 if p<=cut else min(d4+chord,cut*unit+v4))
                    assert paid<=min(direct,one)
                    if not h: assert paid<=blind<=2*paid
                    grant=(1+g+h)*held
                    assert paid==unit*points+chord*price+4*h*store
                    bills.append(dict(design=tag,tolerance=e,alpha=alpha4/4,g=g,h=h,
                      windows=n,price_cheaper=price,ties=ties,points=points,retained=store,
                      points_only=direct/4,chord_only=one/4,
                      choose=paid/4,capped_upper=blind/4 if not h else '',
                      trusted=grant,file_break_even=round((paid/4-grant)/n,6)))
    write('Costs',bills)
    write('Pairs',[dict(design=tag,tolerance=e,checks=p,keep=m,extra=more,windows=f)
                   for (tag,e),ct in sorted(stats.items()) for (p,m,more),f in sorted(ct.items())])
    print('Local windows',len(plans),'distinct forecasts',predicted.cache_info().currsize)
    for z in bills:
        if z['design']=='binding' and z['g']==z['h']==0 and z['alpha'] in (1,8) and z['tolerance'] in (0,100):
            print(z)

if __name__=='__main__':
    if not __debug__: raise SystemExit('Run without -O')
    main()
