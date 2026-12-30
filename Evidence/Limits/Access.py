"""Counterfactual audits of the same graded windows as S42, at fixed prices.

Run after Retention.py.  No firm identifiers, network calls or clock data.
A reply is charged even when it repeats a list or only confirms a price.
The information in a complete trusted hull is separated from a paid sweep.
"""
from collections import Counter, defaultdict
import csv
from pathlib import Path
from Retention import bounds, source
from Screen import risk

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'access'
ARMS = ('First', 'Left', 'Hull', 'Scan', 'Sweep')
RATES = (0.25, 0.5, 1, 2, 4, 8, 16)
BUNDLES = {'base': ('full','h4','ends'),
           'paired': ('full_paired','quarter_paired','ends'),
           'shift': ('full','shift-2','ends')}


def read(name):
    with (ROOT / (name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def save(stem,rows):
    with (OUT/(stem+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def service(y):
    """Smallest minimizer in the *whole* window. Truth stays on server."""
    def ask(numer,denom):
        if denom==0:
            return numer,y[numer]
        assert numer>0 and denom>0
        j=min(range(len(y)),key=lambda h:y[h]*denom+h*numer)
        return j,y[j]
    return ask


def scan(u,l,ask):
    # Solve in increasing order. The last optimum can always be reused.
    solved=[u[0]]
    points=0
    for j in range(1,len(u)):
        v=min(u[j],solved[-1])
        if v>l[j]:
            v=ask(j,0)[1]
            points+=1
        assert l[j]<=v<=u[j]
        solved.append(v)
    return points,tuple(solved)


def sweep(u,l,ask):
    """Discover strict vertices, excluding the known endpoints.

    Charge a positive price for every split and every nontrivial supporting
    chord. Terminal chord prices certify lower bounds between their ends.
    The final loop supplies all still missing lists via point requests.
    """
    n=len(u)
    hi,lo=list(u),list(l)
    work=[(0,n-1)]
    seen={0:u[0],n-1:u[-1]}
    confirm=0
    while work:
        a,b=work.pop()
        rise=seen[a]-seen[b]
        if b-a<2 or not rise:
            continue
        k,v=ask(rise,b-a)
        assert a<=k<b
        if k==a:
            confirm+=1
        else:
            assert k not in seen
            seen[k]=v
            work.extend([(a,k),(k,b)])
        hi[k]=min(hi[k],v)
        for j in range(n):
            lo[j]=max(lo[j],v-rise*(j-k)//(b-a))
    # Vertices are exact from their returns. A constant tail uses l >= y[-1].
    assert all(lo[k]==v for k,v in seen.items())
    points,answer=scan(hi,lo,ask)
    return points,len(seen)-min(2,n),confirm,tuple(lo),answer


def extract():
    cases={z['key']:int(z['K']) for z in read('../Release/tables/Cases')}
    patterns=tuple(dict.fromkeys(p for b in BUNDLES.values() for p in b))
    records={(z['key'],int(z['start']),int(z['caps']),z['pattern']):z
             for z in read('retention/Windows') if z['pattern'] in patterns}
    states=[]
    for meta,y in source():
        n=len(y)
        K=cases[meta['key']]
        ask=service(y)
        for p in patterns:
            z=records.pop((meta['key'],meta['start'],n,p))
            u,l,lists=bounds(y,p)
            proofs=lists if p.endswith('_paired') else min(2,n)
            assert lists==int(z['kept']) and (u!=l)==bool(int(z['minimum']))
            # Features and guard decision are observable before the first request.
            d=dict(**meta,pattern=p,slots=K,lists=lists,proofs=proofs,
                   setup_bytes=(8+4*K)*lists+8*proofs,
                   active=int(u!=l),short=int(n<=65),steep=int(u[0]-u[-1]>=n-1),
                   guard='Hull' if risk(u,l) else 'Left',
                   selected=z['mix_arm'].capitalize(),minimum=int(z['minimum']))
            for arm in ARMS[:3]:
                for field in ('points','prices'):
                    d[arm+'_'+field]=int(z[arm.lower()+'_'+field])
            scans,answer=scan(u,l,ask)
            assert answer==y
            points=vertices=confirm=0
            if d['active']:
                points,vertices,confirm,lower,answer=sweep(u,l,ask)
                assert answer==lower==y
            # With externally attested vertices, every value is known.
            # At equal charges only missing run starts need a reply.
            need=sum(y[j-1]>y[j] and u[j]>y[j] for j in range(1,n))
            assert points<=need<=d['minimum']<=points+vertices+confirm
            assert scans>=d['minimum']
            d.update(Scan_points=scans,Scan_prices=0,Sweep_points=points,
                     Sweep_prices=vertices+confirm,vertices=vertices,
                     confirms=confirm,trusted=need)
            states.append(d)
    assert not records
    save('Starts',states)
    return states


def count(r,arm):
    return r[arm+'_points'],r[arm+'_prices']


def fit(states,rate):
    sums=defaultdict(Counter)
    sizes=Counter()
    for z in states:
        if z['split']!='early' or not z['active'] or z['pattern']=='shift-2':
            continue
        for key in ((z['pattern'],-1,-1),(z['pattern'],z['short'],z['steep'])):
            sizes[key]+=1
            for arm in ARMS:
                a,b=count(z,arm)
                sums[key][arm]+=a+rate*b
    choices={}
    rows=[]
    for key in sorted(sizes):
        p,s,d=key
        arm=min(ARMS,key=sums[key].get)
        choices[key]=arm
        rows.append(dict(tariff=rate,pattern=p,short=s,steep=d,early=sizes[key],
                         **sums[key],choice=arm))
    return choices,rows


def summarize(states):
    bills=[]
    rules=[]
    routes=[]
    for rate in RATES:
        picks,params=fit(states,rate)
        rules.extend(params)
        for design,patterns in BUNDLES.items():
            batch=[z for z in states if z['split']!='early' and z['pattern'] in patterns]
            assert len(batch)==1344
            keys=ARMS+('Selected','Guard','Pattern','Adaptive','BestTrace')
            totals={k:Counter() for k in keys}
            dates={k:Counter() for k in keys}
            fixed=Counter()
            for z in batch:
                for col in ('lists','proofs','active','setup_bytes','vertices',
                            'confirms','trusted','minimum'):
                    fixed[col]+=z[col]
                if not z['active']:
                    continue
                # A shifted test layout keeps the original every-fourth fit.
                p=z['pattern'] if z['pattern']!='shift-2' else 'h4'
                one=picks[p,-1,-1]
                combo=picks.get((p,z['short'],z['steep']),one)
                candidates={a:a for a in ARMS}
                candidates.update(Selected=z['selected'],Guard=z['guard'],Pattern=one,
                                  Adaptive=combo,BestTrace=min(ARMS,key=lambda a:
                                  z[a+'_points']+rate*z[a+'_prices']))
                for k,arm in candidates.items():
                    a,b=count(z,arm)
                    cost=a+rate*b
                    t=totals[k]
                    t['points']+=a
                    t['prices']+=b
                    t['cost']+=cost
                    t['reply_bytes']+=(a+b)*(8+4*z['slots'])
                    t['use_'+arm]+=1
                    dates[k][z['date']]+=cost
            for k,t in totals.items():
                out=dict(design=design,tariff=rate,arm=k,**fixed,
                         points=t['points'],prices=t['prices'],cost=t['cost'],
                         reply_bytes=t['reply_bytes'])
                for a in ARMS:
                    out['use_'+a]=t['use_'+a]
                for baseline in ('Hull','Selected'):
                    delta=t['cost']-totals[baseline]['cost']
                    deletions=[delta-v+dates[baseline][date] for date,v in dates[k].items()]
                    out[baseline+'_lo']=min(deletions)
                    out[baseline+'_hi']=max(deletions)
                bills.append(out)
            if rate==1:
                for p in patterns:
                    g=[z for z in batch if z['pattern']==p]
                    q={k:sum(z[k] for z in g) for k in ('lists','proofs','active','setup_bytes',
                        'minimum','trusted','vertices','confirms','Sweep_points','Sweep_prices')}
                    q['sweep']=q['Sweep_points']+q['Sweep_prices']
                    q['locations']=q['vertices']+q['Sweep_points']
                    for arm in ['Hull','Selected','Adaptive']:
                        def choose(z):
                            if arm=='Selected': return z['selected']
                            if arm=='Hull' or not z['active']: return 'Hull'
                            label=p if p!='shift-2' else 'h4'
                            return picks.get((label,z['short'],z['steep']),picks[label,-1,-1])
                        q[arm]=sum(sum(count(z,choose(z))) for z in g)
                        q[arm+'_cold']=q[arm]+q['lists'] if q['lists']==q['proofs'] else ''
                    routes.append(dict(design=design,pattern=p,**q))
    save('Rules',rules)
    save('Bills',bills)
    save('Routes',routes)
    for row in bills:
        if row['design']=='base' and row['arm']=='Adaptive':
            print(row['tariff'],row['cost'],row['Hull_lo'],row['Hull_hi'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    OUT.mkdir(exist_ok=True)
    summarize(extract())

