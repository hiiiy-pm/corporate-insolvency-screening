"""Section S38. Online point and price choices at stated relative charges.

The offer calculation sees current bounds only. Each price earns credit for
the caps it would certify IF the incumbent envelope were exact. This is a
prospective comparison, not a guaranteed return. The true frontier enters
only through a reply function or during offline scoring. No timing claims.
"""
from collections import Counter, defaultdict
from fractions import Fraction as Q
from functools import lru_cache
from itertools import accumulate
from pathlib import Path
import csv
import Charges
from Proof import intervals

base = Path(__file__).resolve().parent
out = base/'tariff'
charges = (1,2,3,4,5,8,10,11,16,32)


def save(name, rows):
    with (out/name).open('w',encoding='utf8',newline='') as f:
        w = csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def identity(z):
    return z['pop'], z['key'], z['seed']


def service(y):
    def reply(i, t):
        if t is None:
            return i,y[i]
        a,b = t.numerator,t.denominator
        j = min(range(len(y)),key=lambda k:b*y[k]+a*k)
        return j,y[j]
    return reply


@lru_cache(maxsize=65536)
def offer(u, active):
    """Maximum predicted simultaneous closures. Examine only open cells."""
    if len(active)<=1:
        return 0,None
    events = Counter()
    for left,right in intervals(u,active).values():
        if left<right:
            events[left]+=1
            events[right]-=1
    v=peak=0
    t=None
    cuts=sorted(events)
    for a,b in zip(cuts,cuts[1:]):
        v+=events[a]
        if v>peak:
            peak,t=v,(a+b)/2
    return peak,t


def desk(hi,lo,alpha,share,reply):
    u,l=list(hi),list(lo)
    prices=points=shortfall=0
    while True:
        active=tuple(i for i,v in enumerate(u) if v>l[i])
        if not active:
            return u,prices,points,shortfall
        gain,t=(0,None) if len(active)<=alpha else offer(tuple(u),active)
        if gain<=alpha:
            i,v=reply(active[0],None)
            u[i]=l[i]=v
            points+=1
        else:
            j,v=reply(None,t)
            a,b=t.numerator,t.denominator
            h=b*v+a*j
            shortfall+=int(h<min(b*z+a*i for i,z in enumerate(u)))
            u[j]=v
            l=[max(z,(h-a*i+b-1)//b) for i,z in enumerate(l)]
            prices+=1
        if share:
            u=list(accumulate(u,min))
        assert all(x<=y for x,y in zip(l,u))
        assert sum(x<y for x,y in zip(l,u))<len(active)


def main():
    out.mkdir(exist_ok=True)
    data=defaultdict(list)
    for z in Charges.read('joint/Bounds.csv'):
        data[identity(z)].append(z)
    assert len(data)==644
    old={identity(z):z for z in Charges.read('proofs/Windows.csv')}
    prior={(identity(z),int(z['alpha'])):z for z in Charges.read('charges/Windows.csv')}
    shared={identity(z):z for z in Charges.read('sharing/Windows.csv')}
    assert data.keys()==old.keys()==shared.keys()
    totals=defaultdict(Counter)
    results=[]
    for k,rows in sorted(data.items()):
        assert [int(row['i']) for row in rows]==list(range(len(rows)))
        y,l,u=([int(z[f]) for z in rows] for f in ('r','L','U'))
        assert u==list(accumulate(u,min))
        reply=service(y)
        for share in (False,True):
            mode='reuse' if share else 'separate'
            # In hindsight only missing first lists of constant blocks require
            # a witness. All other remaining obligations are lower proofs.
            targets=[v if share and i and y[i]==y[i-1] else u[i] for i,v in enumerate(y)]
            n,columns=Charges.columns(y,l,targets)
            base_points=int((shared if share else old)[k]['points'])
            base_prices=int((shared if share else old)[k]['prices'])
            final,npr,np,_=desk(u,l,len(u),share,reply)
            assert final==y and npr==0 and np==n
            for a in charges:
                ideal,ni,pi=Charges.best(n,columns,a)
                assert ideal==ni*a+pi
                if not share and (k,a) in prior:
                    assert ideal==int(prior[k,a]['cost'])
                if a==1 and share:
                    assert ideal==int(shared[k]['free_optimum'])
                out_y,n_pr,n_pt,short=desk(u,l,a,share,reply)
                assert out_y==y
                adaptive=a*n_pr+n_pt
                fixed=a*base_prices+base_points
                assert min(adaptive,fixed,n)>=ideal
                z=dict(pop=k[0],key=k[1],seed=k[2],mode=mode,alpha=a,points_only=n,
                       ideal=ideal,ideal_prices=ni,ideal_points=pi,unit_rule=fixed,
                       tariff_rule=adaptive,prices=n_pr,points=n_pt,shortfall=short)
                results.append(z)
                totals[mode,a].update(dict(runs=1,active=int(n>0),points_only=n,ideal=ideal,
                    unit_rule=fixed,tariff_rule=adaptive,prices=n_pr,points=n_pt,
                    shortfall=short,below_unit=int(adaptive<fixed),above_unit=int(adaptive>fixed),
                    equal_ideal=int(ideal==adaptive and n>0),above_points=int(adaptive>n),
                    unit_above_points=int(fixed>n)))
    assert len(results)==12880
    summary=[dict(mode=m,alpha=a,**z) for (m,a),z in sorted(totals.items())]
    save('Windows.csv',results)
    save('Summary.csv',summary)
    for z in summary:
        if z['alpha'] in (1,2,4,8,11,32):
            print(z)


if __name__=='__main__':
    main()

