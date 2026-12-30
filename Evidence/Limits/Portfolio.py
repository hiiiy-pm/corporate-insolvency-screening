"""Audits of Left, First and Hull, from reply records and grouped screens.

Run after Classify.py. The selector uses the retained pattern and the early
sample only. This is a retrospective time split. The comparisons provide
neither a prospectively registered test nor new observations per window.
"""
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from random import Random
import csv

base = Path(__file__).resolve().parent
out = base/'portfolio'
variants = ('priority','raw','hull')
keys = ('pop','key','seed')


def load(name):
    with (base/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def write(name,records):
    with (out/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        sink=csv.DictWriter(f,fieldnames=list(records[0]))
        sink.writeheader()
        sink.writerows(records)


def batch():
    cases=defaultdict(list)
    for z in load('joint/Bounds'):
        k=tuple(z[i] for i in keys)
        assert int(z['i'])==len(cases[k])
        cases[k].append(tuple(int(z[i]) for i in ('r','U','L')))
    assert len(cases)==644
    return [(k,*zip(*tuples)) for k,tuples in cases.items()]


def round_chain(u):
    """Used only for Hull or diagnostics, never to select a First or Left reply."""
    chain=[]
    for j,z in enumerate(u):
        while len(chain)>=2:
            a,c=chain[-2:]
            if (j-c)*(u[a]-u[c])>(c-a)*(u[c]-z):
                break
            chain.pop()
        chain.append(j)
    w=list(u)
    for a,c in zip(chain,chain[1:]):
        for j in range(a+1,c):
            w[j]=u[a]-((u[a]-u[c])*(j-a))//(c-a)
    return w,chain


def choose(u,l,first,policy):
    """Exact strict price intervals by integer cross-products.

    For a proposed value v_i, let z=v_i-1. Every earlier j requires
    t < (u_j-z)/(i-j). Every later j requires t > (z-u_j)/(j-i).
    Only Hull may use vertices instead of all j.
    """
    n=len(u)
    z=u[first]-1
    if (u[first-1]-z)*(n-1-first) <= z-u[-1]:
        return first,0,0
    if policy=='hull':
        v,indices=round_chain(u)
        if v[first]<u[first]:
            return first,0,0
    else:
        v,indices=u,range(n)
    # At denominators <= n-1, integer parts after rescaling by n^2
    # preserve the order of distinct endpoints, including at ties.
    scale=n*n
    cells=[]
    for i in range(first,n-1):
        if l[i]>=v[i]:
            continue
        z=v[i]-1
        x,d,r,h=0,1,u[0]-z,i
        for j in indices:
            if j<i:
                if (u[j]-z)*h<r*(i-j):
                    r,h=u[j]-z,i-j
            elif j>i and (z-u[j])*d>x*(j-i):
                x,d=z-u[j],j-i
                if x*h>=r*d:
                    break
        if x*h<r*d:
            cells.append((i,x*scale//d,r*scale//h,x,d,r,h))
        elif i==first:
            return i,0,0
    if policy=='priority':
        i,_,right,_,_,r,h=min(cells,key=lambda t:t[2])
        _,_,_,x,d,_,_=max((c for c in cells if c[1]<right),key=lambda t:t[1])
        return i,x*h+r*d,2*d*h
    i,_,_,x,d,_,_=max(cells,key=lambda t:t[1])
    return i,x*scale+d,d*scale


def response(y,i,s,t):
    """Point when t=0. Otherwise scan the hidden vector for the smallest minimizer."""
    if not t:
        return i,y[i]
    j=min(range(len(y)),key=lambda k:y[k]*t+k*s)
    return j,y[j]


def simulate(upper,lower,policy,reply,trace=None):
    u,l=list(upper),list(lower)
    n=len(u)
    first=1
    points=prices=0
    while True:
        while first<n and u[first]==l[first]:
            first+=1
        if first>=n:
            return points,prices,tuple(u)
        i,s,t=choose(u,l,first,policy)
        j,yj=reply(i,s,t)
        if trace is not None:
            trace.append((i,Fraction(s,t) if t else None,j,yj))
        if t:
            prices+=1
            for a in range(n):
                l[a]=max(l[a],yj+(s*(j-a)+t-1)//t)
        else:
            points+=1
            l[j]=yj
        while j<n and u[j]>yj:
            u[j]=yj
            j+=1
        assert points+prices<=2*n


def audit():
    import Classify as ref
    expected={tuple(z[k] for k in keys):z for z in load('classify/Replay')}
    records=[]
    for k,y,u,l in batch():
        row=dict(zip(keys,k))
        z=expected.pop(k)
        for name in variants:
            reference=[]
            reply=ref.oracle(y)
            def capture(i,s,t):
                j,v=reply(i,s,t)
                reference.append((i,Fraction(s,t) if t else None,j,v))
                return j,v
            ref.policy(u,l,capture,name,ref.geometry)
            trace=[]
            p,q,ans=simulate(u,l,name,lambda i,s,t:response(y,i,s,t),trace)
            assert y==ans and reference==trace,(k,name)
            assert (p,q)==(int(z[name+'_points']),int(z[name+'_prices']))
            row[name]=len(trace)
        records.append(row)
    assert not expected
    write('TraceAudit',records)
    print('All 644 initial records and three complete traces per record agree.',flush=True)


def shape(y):
    """A jump p can matter only if some d<p has y[d]+d <= y[p]+p."""
    assert all(v>=w for v,w in zip(y,y[1:]))
    jumps=admissible=0
    best=y[0]
    for p in range(1,len(y)):
        if y[p-1]-y[p]>=2:
            jumps+=1
            admissible+=int(best<=y[p]+p)
        best=min(best,y[p]+p)
    return dict(caps=len(y),jumps=jumps,qualifying=admissible)


def structures():
    records=[]
    for name,source,idx,group,field in [
        ('graded','../Release/tables/Curves','j',('pop','key'),'moves'),
        ('stress','fine/StressFrontiers','d',('pattern','m'),'r')]:
        arrays=defaultdict(list)
        for z in load(source):
            a=arrays['_'.join(z[k] for k in group)]
            assert len(a)==int(z[idx])
            a.append(int(z[field]))
        for key,y in arrays.items():
            records.append(dict(sample=name,key=key,**shape(y)))
    arrays={}
    for (pop,k,seed),y,u,l in batch():
        if pop in ('protected','Y'):
            assert arrays.setdefault((pop,k),y)==y
        records.append(dict(sample='replay',key='_'.join((pop,k,seed)),**shape(y)))
    for (pop,k),y in arrays.items():
        records.append(dict(sample=pop,key=k,**shape(y)))
    assert not any(z['qualifying'] for z in records)
    x=[int(z['r']) for z in load('selectors/Examples') if z['case']=='no_hull']
    records.append(dict(sample='eleven',key='no_hull',**shape(x)))
    assert records[-1]['qualifying']==1
    for source in ('graded','stress','protected','Y','replay','eleven'):
        rs=[q for q in records if q['sample']==source]
        print(source,len(rs),*[sum(z[k] for z in rs) for k in ('caps','jumps','qualifying')],flush=True)
    write('Shape',records)


def random_checks():
    """Repeat the seed-614 designs. Track actual large corrections after a discard."""
    import Classify as ref
    summaries={z['sample']:z for z in load('classify/Bounds') if z['shape']=='all'}
    rng=Random(614)
    results=[]
    for mode in ('rounded','unrestricted'):
        count=Counter()
        for trial in range(16000):
            n,m=rng.randint(4,25),rng.randint(2,45)
            y=(m,*sorted([rng.randint(0,m) for _ in range(n-2)],reverse=True),0)
            if mode=='rounded':
                y=tuple(round_chain(y)[0])
            u,l=[m],[m]
            for z in y[1:-1]:
                u.append(rng.choice((z,u[-1],rng.randint(z,u[-1]))))
                l.append(rng.choice((0,z,rng.randint(0,z))))
            u,l=tuple(u+[0]),tuple(l+[0])
            stats=shape(y)
            count.update(starts=1,with_jump=int(stats['jumps']>0),
                         with_pair=int(stats['qualifying']>0),**stats)
            log,answer=ref.policy(u,l,ref.oracle(y),'raw',ref.geometry)
            assert answer==y
            opt,detail=ref.optimum(y,u,l)
            audit=ref.audit(log,y,opt,detail)
            count.update(raw=len(log),minimum=opt,over_two=int(len(log)>2*opt),
                         disc_large=audit['disc_large'])
            if len(log)>2*opt:
                assert audit['disc_large']>0
            if audit['disc_large']:
                assert stats['qualifying']
                # Check the actual jump and preceding witness, independently
                # of the aggregate necessary-condition count.
                cells=detail[1]
                matches=[(i,anchor) for i,(kind,anchor,j,delta) in enumerate(log) if kind=='match']
                hits=0
                for h,(i,a) in enumerate(matches):
                    x,t=cells[a][:2]
                    if not any(max(x,cells[c][0])<min(t,cells[c][1]) for _,c in matches[h+1:]):
                        continue
                    kind,_,p,delta=log[i+1]
                    if delta>=2:
                        assert kind=='point' and y[p-1]-y[p]>=2
                        assert any(y[d]-y[p]<=p-d for d in range(p))
                        hits+=1
                assert hits==audit['disc_large']
        prior=summaries[mode]
        assert all(count[k]==int(prior[k]) for k in ('raw','minimum','disc_large'))
        assert count['over_two']==int(prior['raw_over_two'])
        results.append(dict(sample=mode,**count))
        print(mode,dict(count),flush=True)
    write('Random',results)


def split(pop,date):
    """Labels follow the historical cutoff in the article, chosen after inspection."""
    if pop=='vintage':
        return 'intake'
    assert pop=='history'
    return 'early' if date<='2022-04-10' else 'later'


def distinct():
    cases={z['key']:z for z in load('../Release/tables/Cases')}
    assert len(cases)==198
    records={}
    for z in load('classify/Windows'):
        k=tuple(z[i] for i in ('pop','key','seed','start','caps'))
        s=cases[z['key']]
        assert s['pop']==z['pop']
        row=dict(split=split(z['pop'],s['date']),date=s['date'],
                 pop=z['pop'],key=z['key'],seed=z['seed'],
                 start=int(z['start']),caps=int(z['caps']),minimum=int(z['minimum']))
        for policy in variants:
            for ending in ('','_points','_prices'):
                f=policy+ending
                row[f]=int(z[f])
        assert records.setdefault(k,row)==row
    assert len(records)==4014
    return list(records.values())


def fit(records):
    """Choose the smaller early total. Use First at equality."""
    choice={}
    report=[]
    for seed in ('full','quarter','ends'):
        rows=[z for z in records if z['split']=='early' and z['seed']==seed]
        x,y=[sum(z[p] for z in rows) for p in ('priority','raw')]
        choice[seed]='priority' if x<=y else 'raw'
        report.append(dict(seed=seed,starts=len(rows),priority=x,raw=y,choice=choice[seed]))
    return choice,report


def summarize(records):
    live=[z for z in records if z['minimum']]
    out=dict(screens=len({z['key'] for z in records}),starts=len(records),
             active_screens=len({z['key'] for z in live}),active=len(live),
             minimum=sum(z['minimum'] for z in live))
    for p in (*variants,'mix'):
        out[p]=sum(z[p] for z in live)
        out[p+'_points']=sum(z[p+'_points'] for z in live)
        out[p+'_prices']=sum(z[p+'_prices'] for z in live)
        out[p+'_hits']=sum(z[p]==z['minimum'] for z in live)
        out[p+'_worst']=max((Fraction(z[p],z['minimum']) for z in live),default='')
        assert out[p]==out[p+'_points']+out[p+'_prices']
    out['mix_wins']=sum(z['mix']<z['hull'] for z in live)
    out['mix_ties']=sum(z['mix']==z['hull'] for z in live)
    out['mix_losses']=sum(z['mix']>z['hull'] for z in live)
    out['mix_minus_hull']=out['mix']-out['hull']
    return out


def compare():
    records=distinct()
    choice,early=fit(records)
    write('Selection',early)
    for z in records:
        z['choice']=choice[z['seed']]
        for tail in ('','_points','_prices'):
            z['mix'+tail]=z[z['choice']+tail]
    write('Distinct',records)
    blocks=defaultdict(list)
    for z in records:
        blocks[z['key']].append(z)
    summaries=[]
    prices=[]
    for stage,levels in [('early',('early',)),('later',('later',)),
                         ('intake',('intake',)),('test',('later','intake')),
                         ('all',('early','later','intake'))]:
        group=[z for z in records if z['split'] in levels]
        report=dict(split=stage,**summarize(group))
        effect=Counter()
        for z in group:
            effect[z['key']]+=z['mix']-z['hull']
        report['screen_wins']=sum(x<0 for x in effect.values())
        report['screen_ties']=sum(x==0 for x in effect.values())
        report['screen_losses']=sum(x>0 for x in effect.values())
        report['deleted_min']=effect.total()-max(effect.values())
        report['deleted_max']=effect.total()-min(effect.values())
        assert effect.total()==report['mix_minus_hull']
        summaries.append(report)
        print(stage,dict(report),flush=True)
        # Fixed traces only. This is not an unequal-charge optimization.
        for a in [1,2,3,4,5,8,10,11,16,32]:
            row=dict(split=stage,alpha=a)
            for p in (*variants,'mix'):
                row[p]=report[p+'_points']+a*report[p+'_prices']
            row['mix_minus_hull']=row['mix']-row['hull']
            prices.append(row)
    write('Groups',summaries)
    write('Rates',prices)
    test=summaries[3]
    assert (test['mix'],test['hull'],test['active'],test['screens'])==(24271,24311,832,78)
    sectors=[]
    for key,group in blocks.items():
        z=group[0]
        assert all(x['date']==z['date'] and x['split']==z['split'] for x in group)
        row=dict(split=z['split'],date=z['date'],key=key,**summarize(group))
        row['deleted_test_mix_minus_hull']=(test['mix_minus_hull']-row['mix_minus_hull']
                                           if z['split']!='early' else '')
        sectors.append(row)
    write('ByScreen',sectors)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled.')
    out.mkdir(exist_ok=True)
    compare()
    structures()
    audit()
    random_checks()

