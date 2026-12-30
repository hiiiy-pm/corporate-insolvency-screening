"""Reconstruct S46 by convex geometry, without the production algorithms.

The three historical trace columns are the frozen counts checked separately by
CheckRetention.py. Here the extra policies are evaluated by static formulas,
and the tariffs, setup, fitted choices and all costs are recomputed.
"""
from collections import Counter, defaultdict
import csv
from pathlib import Path

ROOT=Path(__file__).resolve().parent/'Evidence'/'Limits'
ARMS=['First','Left','Hull','Scan','Sweep']
OTHER=['Guard','Selected','Adaptive','Pattern','BestTrace']
BUNDLES={'base':{'full','h4','ends'},
         'paired':{'full_paired','quarter_paired','ends'},
         'shift':{'full','shift-2','ends'}}


def rows(name):
    with (ROOT/(name+'.csv')).open(encoding='utf-8-sig',newline='') as stream:
        yield from csv.DictReader(stream)


def tag(z):
    return z['key'],int(z['start']),int(z['caps']),z['pattern']


def chain(y):
    # Gift wrapping chooses the furthest equal-slope endpoint.
    i=0
    result=[i]
    while i+1<len(y):
        j=i+1
        for h in range(i+2,len(y)):
            if (y[i]-y[h])*(j-i)>=(y[i]-y[j])*(h-i):
                j=h
        for h in range(i+1,j):
            assert (y[h]-1)*(j-i)<y[i]*(j-h)+y[j]*(h-i)<=y[h]*(j-i)
        result.append(j)
        i=j
    return result


def test_bounds(u,l):
    n=len(u)
    # Direct existence test with independent minima. Early exit on risk.
    for p in range(3,n-2):
        if u[p]<=l[p]+1:
            continue
        if any(l[d]<u[d] and l[d]+1+d<=u[p]+p-2 for d in range(1,p-1)):
            if any(max(l[j]+1,u[-1]+2)<=min(u[j]-1,u[p]-2) for j in range(p+1,n-1)):
                return 'Hull'
    return 'Left'


def group(z):
    return z['pattern'],int(z['short']),int(z['steep'])


def reconstruct():
    info={r['key']:(int(r['K']),int(r['D'])) for r in rows('../Release/tables/Cases')}
    curves=defaultdict(dict)
    for r in rows('../Release/tables/Curves'):
        curves[r['key']][int(r['j'])]=int(r['moves'])
    patterns=set.union(*BUNDLES.values())
    saved={tag(z):z for z in rows('retention/Windows') if z['pattern'] in patterns}
    out=[]
    for z in rows('access/Starts'):
        k,start,n,p=tag(z)
        old=saved.pop(tag(z))
        K,D=info[k]
        y=[curves[k][j+start-D] for j in range(n)]
        keep={0,n-1}
        if p.startswith('full'):
            keep=set(range(n))
        elif p!='ends':
            keep.update(i-2 if p=='shift-2' else i for i in range(4,n-1,4))
        known=keep if 'paired' in p else {0,n-1}
        l=[r if i in known else y[-1] for i,r in enumerate(y)]
        u=[y[0]]*n
        for i in range(n):
            u[i]=y[i] if i in keep else u[i-1]
        open_set={i for i,a in enumerate(l) if a<u[i]}
        assert z['guard']==test_bounds(u,l)
        assert z['selected']==('Left' if p=='ends' else 'First')
        assert all(z[k]==old[k] for k in ('date','split','minimum'))
        assert int(z['slots'])==K and int(z['lists'])==len(keep) and int(z['proofs'])==len(known)
        assert int(z['setup_bytes'])==4*((2+K)*len(keep)+2*len(known))
        assert int(z['short'])==(n<66) and int(z['steep'])==(y[0]-y[-1]>n-2)
        assert int(z['active'])==bool(open_set)
        for a in ARMS[:3]:
            for s in ('_points','_prices'):
                assert z[a+s]==old[a.lower()+s]
        # A scan needs a point iff neither initial evidence nor the
        # previous optimum closes the position.
        scan=sum(y[i-1]>l[i] for i in open_set)
        assert (int(z['Scan_points']),int(z['Scan_prices']))==(scan,0)
        # Price recursion makes one discovery per interior vertex and
        # one confirmation per descending nonunit edge.
        v=chain(y) if open_set else []
        interior=set(v[1:-1])
        checks=sum(y[a]>y[b] and b-a>1 for a,b in zip(v,v[1:]))
        need={i for i in open_set if y[i-1]!=y[i] and i not in keep}
        assert int(z['trusted'])==len(need) and int(z['vertices'])==len(interior)
        assert int(z['confirms'])==checks
        assert int(z['Sweep_prices'])==len(interior)+checks
        assert int(z['Sweep_points'])==len(need-interior)
        out.append(z)
    assert not saved and len(out)==8028
    return out


def calls(z,arm):
    return int(z[arm+'_points']),int(z[arm+'_prices'])


def validate(g):
    early=defaultdict(list)
    for z in g:
        if z['split']=='early' and z['active']=='1' and z['pattern']!='shift-2':
            early[group(z)].append(z)
            early[z['pattern'],-1,-1].append(z)
    rules={}
    for row in rows('access/Rules'):
        key=group(row)
        fee=float(row['tariff'])
        assert int(row['early'])==len(early[key])
        totals=[]
        for a in ARMS:
            p,h=zip(*(calls(z,a) for z in early[key]))
            total=sum(p)+fee*sum(h)
            assert total==float(row[a])
            totals.append(total)
        arm=ARMS[totals.index(min(totals))]
        assert arm==row['choice']
        rules[fee,key]=arm
    assert len(rules)==7*len(early)
    bills={(r['design'],float(r['tariff']),r['arm']):r for r in rows('access/Bills')}
    routes={(r['design'],r['pattern']):r for r in rows('access/Routes')}
    for design,patterns in BUNDLES.items():
        g0=[z for z in g if z['split']!='early' and z['pattern'] in patterns]
        for fee in [0.25,0.5,1,2,4,8,16]:
            counts=defaultdict(dict)
            dates=defaultdict(Counter)
            per=defaultdict(Counter)
            for z in g0:
                if z['active']=='0':
                    continue
                p,short,steep=group(z)
                if p=='shift-2':
                    p='h4'
                arm=rules[fee,(p,-1,-1)]
                arms=dict(zip(ARMS,ARMS))
                arms['Guard']=z['guard']
                arms['Selected']=z['selected']
                arms['Pattern']=arm
                arms['Adaptive']=rules.get((fee,(p,short,steep)),arm)
                costs={a:x+fee*y for a in ARMS for x,y in [calls(z,a)]}
                arms['BestTrace']=min(ARMS,key=costs.get)
                for name,pick in arms.items():
                    x,y=calls(z,pick)
                    counts[name][tag(z)]=(x,y,(x+y)*(int(z['slots'])+2)*4,pick)
                    dates[name][z['date']]+=costs[pick]
                    per[z['pattern']][name]+=costs[pick]
            for name in ARMS+OTHER:
                b=bills.pop((design,fee,name))
                points,prices,data,users=zip(*counts[name].values())
                for col in ('lists','proofs','setup_bytes','minimum','active','vertices','confirms','trusted'):
                    assert int(b[col])==sum(int(z[col]) for z in g0)
                assert float(b['cost'])==sum(points)+fee*sum(prices)
                assert int(b['reply_bytes'])==sum(data)
                assert int(b['points'])==sum(points) and int(b['prices'])==sum(prices)
                assert all(users.count(a)==int(b['use_'+a]) for a in ARMS)
                for base in ('Selected','Hull'):
                    gaps=[sum(dates[name][t]-dates[base][t] for t in dates[base] if t!=omit)
                          for omit in dates[name]]
                    assert (min(gaps),max(gaps))==(float(b[base+'_lo']),float(b[base+'_hi']))
            if fee==1:
                for p in patterns:
                    route=routes.pop((design,p))
                    for k in ('lists','proofs','active','setup_bytes','minimum','trusted',
                              'vertices','confirms','Sweep_points','Sweep_prices'):
                        assert int(route[k])==sum(int(z[k]) for z in g0 if z['pattern']==p)
                    assert int(route['sweep'])==per[p]['Sweep']
                    assert int(route['locations'])==int(route['vertices'])+int(route['Sweep_points'])
                    for a in ('Hull','Selected','Adaptive'):
                        assert int(route[a])==per[p][a]
                        assert route[a+'_cold']==(str(int(route[a])+int(route['lists']))
                            if route['lists']==route['proofs'] else '')
    assert not bills and not routes
    print('Verified 8,028 starts, seven tariffs, three information designs and cold acquisition.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    validate(reconstruct())

