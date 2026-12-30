"""Independent checks for S42. No production imports or output files.

Reconstruct the window population, list positions and initial proof states.
Check the selection and paired statistics, including ratio denominators,
date and screen exclusions and prices. Replay short changed starts by direct
pairwise inequalities and all chords. Check the archived timing records.
"""
from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import accumulate
from math import ceil, isclose
from pathlib import Path
from statistics import median
import csv
import json

ROOT = Path(__file__).resolve().parent
BASE = ROOT / 'Evidence' / 'Limits'
RULES = ['first','left','hull']
ALL = RULES + ['mix','trained']
TERMS = ('','_points','_prices')
SPLITS = {'early','later','intake','test'}
BASELINE = ('full','h4','ends')

def records(name):
    with (BASE / (name+'.csv')).open(encoding='utf-8-sig',newline='') as stream:
        yield from csv.DictReader(stream)

def table(name):
    return list(records('retention/'+name))

def caps(z):
    return z['key'],int(z['start']),int(z['caps'])

def bounds(y,pattern):
    n=len(y)
    positions={0,n-1}
    if pattern.startswith('full'):
        positions.update(range(n))
    elif pattern!='ends':
        gap=int(pattern[1:]) if pattern[0]=='h' else 4
        delta=int(pattern[5:]) if pattern.startswith('shift') else 0
        for j in range(1,n-1):
            if j%gap==0:
                positions.add(j+delta if 1<=j+delta<=n-2 else j)
        assert len(positions)==len({*range(0,n,gap),n-1})
    known=positions if '_' in pattern else {0,n-1}
    # Prefix minimum, including when an earlier plateau has no stored copy.
    u=list(accumulate((x if j in positions else y[0] for j,x in enumerate(y)),min))
    l=[x if j in known else y[-1] for j,x in enumerate(y)]
    if pattern.endswith('propagated'):
        l=list(accumulate(reversed(l),max))[::-1]
    return len(positions),u,l

def interval(y,i,z):
    # y[j]+p*j >= z+p*i, with strictness at right endpoint.
    a=max([F(0)]+[F(z-y[j],j-i) for j in range(i+1,len(y))])
    b=min(F(y[j]-z,i-j) for j in range(i))
    return a,b

def offline(y,u,l):
    # Pack from the largest left endpoint, in reverse price order.
    need=[]
    for i in range(1,len(y)-1):
        start=y[i]<y[i-1] and u[i]>y[i]
        if start or l[i]<y[i]:
            need.append(interval(y,i,y[i] if start else y[i]-1))
    count=0
    edge=None
    for a,b in sorted(need,reverse=True):
        if b<=a:
            count+=1
        elif edge is None or b<=edge:
            edge=a
            count+=1
    return count

def replay(y,u,l,rule):
    n=len(y)
    p=q=0
    while u!=l:
        opened=[i for i in range(n) if u[i]>l[i]]
        first=opened[0]
        a,b=interval(u,first,u[first]-1)
        if b<=a:
            j=first
            p+=1
            l[j]=y[j]
        else:
            live=[]
            for i in opened:
                # Enumerate every chord, without forming the vertex set.
                h=u[i]
                if rule=='hull':
                    h=min([h]+[u[r]-((u[r]-u[s])*(i-r))//(s-r)
                                for r in range(i) for s in range(i+1,n)])
                if l[i]<h:
                    a,b=interval(u,i,h-1)
                    if a<b:
                        live.append((a,b))
            if rule=='first':
                right=min(b for a,b in live)
                t=(right+max(a for a,b in live if a<right))/2
            else:
                t=max(a for a,b in live)+F(1,n*n)
            q+=1
            optimum,j=min((v+t*i,i) for i,v in enumerate(y))
            l=[max(v,ceil(optimum-i*t)) for i,v in enumerate(l)]
        u=[min(v,y[j]) if i>=j else v for i,v in enumerate(u)]
        assert p+q<=2*n
    assert u==y
    return p,q

def windows():
    prior={caps(z) for z in records('classify/Windows')}
    cases={z['key']:z for z in records('../Release/tables/Cases')}
    truth=defaultdict(dict)
    for z in records('../Release/tables/Curves'):
        truth[z['key']][int(z['j'])+int(cases[z['key']]['D'])]=int(z['moves'])
    data=table('Windows')
    assert len(prior)==1338 and len(data)==20070
    seen=set()
    sample=Counter()
    groups=defaultdict(list)
    for z in data:
        k,i,n=caps(z)
        a=z['pattern']
        tag=(caps(z),a)
        assert tag not in seen and tag[0] in prior
        seen.add(tag)
        date=cases[k]['date']
        split=('intake' if cases[k]['pop']=='vintage' else
               'early' if date<='2022-04-10' else 'later')
        assert date==z['date'] and split==z['split']
        for key in ['kept','minimum','changed_from_h4']+[r+t for r in ALL for t in TERMS]:
            z[key]=int(z[key])
        y=[truth[k][j] for j in range(i,i+n)]
        kept,u,l=bounds(y,a)
        assert kept==z['kept'] and (z['minimum']==0)==(l==u)
        assert (u!=bounds(y,'h4')[1])==z['changed_from_h4']
        for r in ALL:
            assert z[r]==z[r+'_points']+z[r+'_prices']>=z['minimum']
            assert bool(z[r])==bool(z['minimum'])
        groups[a].append(z)
        # At most two active short starts in each pattern and period.
        if n<=33 and u!=l and sample[a,split]<2:
            sample[a,split]+=1
            assert z['minimum']==offline(y,u,l)
            for r in RULES:
                assert replay(y,u[:],l[:],r)==(z[r+'_points'],z[r+'_prices']),tag
    assert len(groups)==15 and all(len(g)==1338 for g in groups.values())
    assert sum(sample.values())>=40
    print('Reconstructed',len(data),'starts. Direct rational replay and offline checks:',sum(sample.values()))
    return groups

def fit(grps):
    for x in table('Choices'):
        name=x['pattern']
        train=[z for z in grps[name] if z['split']=='early']
        costs={r:sum(z[r] for z in train) for r in RULES}
        assert len(train)==int(x['early'])==890 and all(int(x[k])==costs[k] for k in RULES)
        three=min(costs,key=costs.get)
        two='left' if name=='ends' else 'first'
        if name in BASELINE:
            assert two==min(RULES[:2],key=costs.get)
            assert costs[three]==costs['hull']
        for z in grps[name]:
            for lab,choice in [('trained',three),('mix',two)]:
                assert choice==x[lab]==z[lab+'_arm']
                assert all(z[lab+t]==z[choice+t] for t in TERMS)
    cut=table('Cutoffs')
    assert len(cut)==23 and {z['cutoff'] for z in cut}=={z['date'] for z in grps['full'] if z['split']=='early'}
    for item in cut:
        point=item['cutoff']
        subset=[z for z in grps['full'] if z['date']<=point]
        assert len(subset)*3==int(item['starts']) and len({z['key'] for z in subset})==int(item['screens'])
        for lab,arms in [('two',RULES[:2]),('three',RULES)]:
            total=0
            for name in BASELINE:
                group=grps[name]
                choice=min(arms,key=lambda r:sum(z[r] for z in group if z['date']<=point))
                assert item[lab+'_'+name]==choice
                total+=sum(z[choice] for z in group if z['split']!='early')
            assert total==int(item[lab+'_test'])


def ratio(strval,exact):
    if exact is None:
        assert strval==''
    else:
        assert abs(exact-F(strval))<=F(51,10**12),(strval,exact)

def summary(c,rows):
    live=[z for z in rows if z['minimum']]
    denom=sum(z['minimum'] for z in live)
    screens=defaultdict(list)
    for z in live:
        screens[z['key']].append(z)
    assert int(c['starts'])==len(rows) and int(c['minimum'])==denom
    assert int(c['active'])==len(live) and int(c['active_screens'])==len(screens)
    assert int(c['screens'])==len({z['key'] for z in rows})
    assert int(c['dates'])==len({z['date'] for z in rows})
    assert int(c['lists_kept'])==sum(z['kept'] for z in rows)
    if 'pattern' in c:
        assert int(c['different_bounds'])==sum(z['changed_from_h4'] for z in rows)
    for r in ALL:
        for t in TERMS:
            assert int(c[r+t])==sum(z[r+t] for z in rows)
        ratios=sorted(F(z[r],z['minimum']) for z in live)
        assert int(c[r+'_hits'])==ratios.count(1)
        macro=[F(sum(z[r] for z in g),sum(z['minimum'] for z in g)) for g in screens.values()]
        ratio(c[r+'_pooled'],F(int(c[r]),denom) if denom else None)
        ratio(c[r+'_mean'],sum(ratios)/len(live) if live else None)
        ratio(c[r+'_p95'],ratios[ceil(F(19,20)*len(live))-1] if live else None)
        ratio(c[r+'_worst'],max(ratios,default=None))
        ratio(c[r+'_screen_mean'],sum(macro)/len(macro) if macro else None)
    for field,label in [('mix','mix_minus_hull'),('trained','trained_minus_hull')]:
        assert int(c[label])==int(c[field])-int(c['hull'])
    for tag in ['point','price']:
        assert int(c[tag+'_delta'])==int(c['mix_'+tag+'s'])-int(c['hull_'+tag+'s'])
    wins=Counter((z['mix']>z['hull'])-(z['mix']<z['hull']) for z in live)
    assert [int(c[k]) for k in ('wins','ties','losses')]==[wins[i] for i in [-1,0,1]]

def compare(groups):
    tests={}
    dates={(z['design'],z['date']):z for z in table('Dates')}
    for fname,key,num in [('Patterns','pattern',15),('Summary','design',12)]:
        data=table(fname)
        assert len(data)==len({(z[key],z['split']) for z in data})==num*len(SPLITS)
        for c in data:
            name,sp=c[key],c['split']
            if key=='pattern':
                arms=[name]
            elif name in ('paired','propagated'):
                arms=['full_paired','quarter_'+name,'ends']
            else:
                arms=['full',name,'ends']
            assert sp in SPLITS
            rows=[z for p in arms for z in groups[p] if
                  z['split']==sp or sp=='test' and z['split'] in ('later','intake')]
            summary(c,rows)
            if key=='pattern':
                continue
            if sp=='test':
                tests[name]=c
            for field,label in [('date','date'),('key','screen')]:
                delta=Counter()
                for z in rows:
                    delta[z[field]]+=z['mix']-z['hull']
                total=sum(delta.values())
                outside={d:total-v for d,v in delta.items()}
                for fun in [min,max]:
                    value=str(fun(outside.values())) if len(delta)>1 else ''
                    assert value==c['deleted_'+label+'_'+fun.__name__]
                if field=='date' and sp=='test':
                    for d,v in outside.items():
                        x=dates.pop((name,d))
                        assert int(x['after_deletion'])==v and int(x['mix_minus_hull'])==delta[d]
    assert not dates
    assert len(tests)==12
    for z in table('Rates'):
        c=tests[z['design']]
        alpha=F(z['alpha'])
        for a in ALL:
            assert F(z[a])==int(c[a+'_points'])+alpha*int(c[a+'_prices'])
        assert F(z['mix_minus_hull'])==F(z['mix'])-F(z['hull'])
        assert z['point_delta']==c['point_delta'] and z['price_delta']==c['price_delta']
        dp,dq=int(z['point_delta']),int(z['price_delta'])
        assert z['equal_rate']==(str(F(-dp,dq)) if dq and dp*dq<=0 else '')
    for name,diff in [('h4',-40),('shift-2',9),('paired',-8),('propagated',-8),('h16',14)]:
        assert int(tests[name]['mix_minus_hull'])==diff
    for name,c in tests.items():
        if name[:1]!='h':
            assert c['lists_kept']==tests['h4']['lists_kept']=='56404'
    print('Checked 15 patterns and 12 designs, two selectors, all cutoffs, rates, tails and deletions.')
    return tests['h4']

def timing(baseline):
    report=json.loads((ROOT/'EqualTimes.txt').read_text())
    ledger=defaultdict(Counter)
    ids=set()
    for z in records('equalwork/Identity'):
        key=(z['sample'],z['rule'])
        token=(key,z['index'])
        assert token not in ids and z['identical']=='1'
        ids.add(token)
        if z['rule']=='Mix':
            assert z['chosen']==report['prior'][z['seed']]
        else:
            assert z['chosen']==z['rule']
        assert int(z['total'])==int(z['points'])+int(z['prices'])
        ledger[key].update(starts=1,active=int(int(z['total'])>0),
                           points=int(z['points']),prices=int(z['prices']),total=int(z['total']))
    assert len(ids)==644*3+1344*4
    for z in records('equalwork/Summary'):
        key=z['sample'],z['rule']
        assert all(v==int(z[k]) for k,v in ledger[key].items())
        if key[0]=='test':
            assert int(z['total'])==int(baseline[key[1].lower()])
    for name in ['original','test']:
        d=report[name]
        orders=d['sequences']
        stats=d['clocks']
        assert len(orders)==2*len(stats)
        assert all(set(seq)==set(stats) for seq in orders)
        for slot in zip(*orders):
            assert set(Counter(slot).values())=={2}
        pairs=Counter(pair for seq in orders for pair in zip(seq,seq[1:]))
        assert len(pairs)==len(stats)*(len(stats)-1) and set(pairs.values())=={2}
        base=stats['Hull_V']
        for variant,x in stats.items():
            rule=variant.split('_')[0]
            summary=ledger[name,rule]
            assert all(x[k]==summary[k] for k in ['points','prices'])
            assert all(d[k]==summary[k] for k in ['active','starts'])
            raw=x['raw_ms']
            assert len(raw)==len(orders) and min(raw)>0
            assert [min(raw),median(raw),max(raw)]==[x[k] for k in ('min_ms','median_ms','max_ms')]
            delta=d['relative_to_Hull_V'][variant]
            diff=median(raw)-median(base['raw_ms'])
            assert isclose(diff,delta['fixed_ms'])
            assert delta['wins_by_round']==sum(a<b for a,b in zip(raw,base['raw_ms']))
            for k in ['point','price']:
                assert delta[k+'_delta']==x[k+'s']-base[k+'s']
            count=summary['total']-ledger[name,'Hull']['total']
            cross=delta['equal_delay_crossing_ms']
            if count:
                assert isclose(-diff/count,cross)
            else:
                assert cross is None
            assert d['memory'][variant]['peak_bytes']>0
            assert all(d['memory'][variant][k]==d['memory'][rule+'_V'][k] for k in ('points','prices'))
        print(name, 'balanced orders, median milliseconds:',{r:round(x['median_ms'],4) for r,x in stats.items()})


def storage_cost():
    # Lower envelope of all five rules at six periodic retention rates.
    # Enumerate price inequalities, keeping equality at a breakpoint.
    lines=[(int(z[rule]),int(z['lists_kept']),rule,z['design'])
           for z in table('Summary') if z['split']=='test' and z['design'].startswith('h')
           for rule in ALL]
    assert len(lines)==30
    active={}
    for v,u,rule,design in lines:
        if any(b<v and a==u for b,a,_,_ in lines):
            continue
        left=max([F(0)]+[F(v-b,a-u) for b,a,_,_ in lines if a>u])
        right=min([F(b-v,u-a) for b,a,_,_ in lines if a<u],default=None)
        if right is None or left<=right:
            active[rule,design]=(left,right)
    x,y=F(835,3226),F(115,442)
    assert active=={('trained','h2'):(0,x), ('trained','h5'):(x,y),
                    ('hull','h16'):(y,None), ('trained','h16'):(y,None)}
    print('Per-record cost envelope, equal reply charges:',active)

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    g=windows()
    fit(g)
    timing(compare(g))
    storage_cost()
