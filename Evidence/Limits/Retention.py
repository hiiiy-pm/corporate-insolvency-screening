"""Retention experiments on the same graded windows as Portfolio.py.

No new cohorts or ground-truth observations.  Run after Portfolio.py.
For each window, construct incumbent lists/proofs; the online policies see
only those bounds and their own replies.  The offline calculation and the
mock service may see the complete curve.  Classify uses a common envelope
to accelerate the three policies, never to round a First or Left target.
"""
from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from itertools import accumulate
from math import ceil, fsum
from pathlib import Path
import csv

import Classify as C
import Portfolio as P

OUT = Path(__file__).resolve().parent/'retention'
POLICIES = ('first','left','hull')
ARMS = POLICIES+('mix','trained')
SPLITS = ('early','later','intake','test')
STEPS = (2,3,4,5,8,16)
SHIFTS = (-2,-1,1,2)
# Build once per information state. A policy never sees the contents
# of this cache, which is used only to replay identical experiments.
PERIODIC = ['h'+str(h) for h in STEPS]+[f'shift{i:+d}' for i in SHIFTS]
DESIGNS = PERIODIC+['paired','propagated']
PATTERNS = ['full','ends']+PERIODIC+['full_paired','quarter_paired','quarter_propagated']


def save(stem,rows):
    with (OUT/(stem+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def bounds(y,pattern):
    n=len(y)
    h,shift=4,0
    if pattern.startswith('full'):
        h=1
    elif pattern=='ends':
        h=n
    elif pattern.startswith('h'):
        h=int(pattern[1:])
    elif pattern.startswith('shift'):
        shift=int(pattern[5:])
    internal=range(h,n-1,h)
    indices={0,n-1}
    for i in internal:
        indices.add(i+shift if 0<i+shift<n-1 else i)
    assert len(indices)==min(2,n)+len(internal)
    u=[]
    for j,v in enumerate(y):
        u.append(v if j in indices else u[-1])
    linked=pattern.endswith(('_paired','_propagated'))
    l=tuple(v if j==0 or (linked and j in indices) else y[-1] for j,v in enumerate(y))
    if pattern.endswith('_propagated'):
        l=tuple(accumulate(l[::-1],max))[::-1]
    return tuple(u),l,len(indices)


def source():
    cases={z['key']:int(z['D']) for z in P.load('../Release/tables/Cases')}
    curves=defaultdict(list)
    for z in P.load('../Release/tables/Curves'):
        seq=curves[z['key']]
        assert len(seq)==int(z['j'])
        seq.append(int(z['moves']))
    for z in P.load('portfolio/Distinct'):
        if z['seed']!='quarter':
            continue
        key=z['key']
        offset=int(z['start'])-cases[key]
        n=int(z['caps'])
        y=tuple(curves[key][offset:offset+n])
        assert len(y)==n and C.envelope(y)[1]==y
        yield dict(split=z['split'],date=z['date'],key=key,start=int(z['start']),caps=n),y


def solve(y,u,l,lookup,reply):
    if u==l:
        return dict(minimum=0,**{p+k:0 for p in POLICIES for k in ('','_points','_prices')})
    minimum,_=C.optimum(y,u,l)
    res=dict(minimum=minimum)
    for name,policy in zip(POLICIES,C.policies):
        log,answer=C.policy(u,l,reply,policy,lookup)
        n=len(log)
        assert answer==y and n>=minimum
        if name!='first':
            assert n<=2*minimum   # all these graded windows are rounded
        points=sum(item[0]=='point' for item in log)
        res.update({name:n,name+'_points':points,name+'_prices':n-points})
    return res


def replay():
    reference={(z['key'],int(z['start']),int(z['caps']),dict(full='full',ends='ends',quarter='h4')[z['seed']]):z
               for z in P.load('portfolio/Distinct')}
    bypattern=defaultdict(list)
    count=0
    for record,y in source():
        count+=1
        # Geometry is shared only for exactly equal upper vectors.
        lookup=lru_cache(maxsize=256)(C.geometry)
        reply=C.oracle(y)
        cache={}
        baseline=bounds(y,'h4')[0]
        for pattern in PATTERNS:
            u,l,kept=bounds(y,pattern)
            if (u,l) not in cache:
                cache[u,l]=solve(y,u,l,lookup,reply)
            row=dict(**record,pattern=pattern,kept=kept,
                     changed_from_h4=int(u!=baseline),**cache[u,l])
            bypattern[pattern].append(row)
            if pattern in ('h4','full','ends'):
                z=reference.pop((row['key'],row['start'],row['caps'],pattern))
                assert int(z['minimum'])==row['minimum']
                for p,r in zip(POLICIES,C.policies):
                    for ending in ('','_points','_prices'):
                        assert row[p+ending]==int(z[r+ending])
        lookup.cache_clear()
        if count%300==0:
            print('Checked',count,'of 1338 windows',flush=True)
    assert count==1338 and not reference
    return bypattern


def choose(bypattern):
    # mix is the frozen S41 selector. Use First on all periodic variants,
    # preserving the h4 decision. The three-arm comparison fits anew from
    # the early rows of each pattern, with ties ordered First, Left, Hull.
    choices=[]
    for pattern,records in bypattern.items():
        early=[r for r in records if r['split']=='early']
        totals={p:sum(z[p] for z in early) for p in POLICIES}
        trained=min(POLICIES,key=totals.get)
        mix='left' if pattern=='ends' else 'first'
        if pattern in ('full','h4','ends'):
            assert mix==min(POLICIES[:2],key=totals.get)
            assert totals[trained]==totals['hull']
        choices.append(dict(pattern=pattern,early=len(early),**totals,mix=mix,trained=trained))
        for z in records:
            for label,arm in [('mix',mix),('trained',trained)]:
                z[label+'_arm']=arm
                for tail in ('','_points','_prices'):
                    z[label+tail]=z[arm+tail]
    save('Choices',choices)


def bundle(design):
    if design in PERIODIC:
        return ('full',design,'ends')
    return ('full_paired','quarter_'+design,'ends')


def select(rows,split):
    return [z for z in rows if z['split']==split or (split=='test' and z['split']!='early')]


def decimal(x):
    return f'{float(x):.10f}'


def summarize(records):
    live=[z for z in records if z['minimum']>0]
    grouped=defaultdict(list)
    for z in live:
        grouped[z['key']].append(z)
    optimum=sum(z['minimum'] for z in live)
    result=dict(starts=len(records),active=len(live),screens=len({z['key'] for z in records}),
                active_screens=len(grouped),dates=len({z['date'] for z in records}),
                lists_kept=sum(z['kept'] for z in records),minimum=optimum)
    for arm in ARMS:
        total=sum(z[arm] for z in live)
        points=sum(z[arm+'_points'] for z in live)
        prices=sum(z[arm+'_prices'] for z in live)
        assert total==points+prices
        ratios=sorted(z[arm]/z['minimum'] for z in live)
        screen_ratios=[sum(z[arm] for z in g)/sum(z['minimum'] for z in g) for g in grouped.values()]
        result.update({arm:total,arm+'_points':points,arm+'_prices':prices,
                       arm+'_pooled':decimal(total/optimum) if live else '',
                       arm+'_mean':decimal(fsum(ratios)/len(live)) if live else '',
                       arm+'_p95':decimal(ratios[(95*len(live)-1)//100]) if live else '',
                       arm+'_worst':decimal(ratios[-1]) if live else '',
                       arm+'_hits':ratios.count(1),
                       arm+'_screen_mean':decimal(fsum(screen_ratios)/len(grouped)) if live else ''})
    result['mix_minus_hull']=result['mix']-result['hull']
    result['trained_minus_hull']=result['trained']-result['hull']
    result['point_delta']=result['mix_points']-result['hull_points']
    result['price_delta']=result['mix_prices']-result['hull_prices']
    result['wins']=sum(z['mix']<z['hull'] for z in live)
    result['ties']=sum(z['mix']==z['hull'] for z in live)
    result['losses']=len(live)-result['wins']-result['ties']
    return result


def present(bypattern):
    patterns=[]
    effects=[]
    for pattern,records in bypattern.items():
        for split in SPLITS:
            sample=select(records,split)
            patterns.append(dict(pattern=pattern,split=split,
                                 different_bounds=sum(z['changed_from_h4'] for z in sample),
                                 **summarize(sample)))
    save('Patterns',patterns)
    out=[]
    costs=[]
    for design in DESIGNS:
        rows=[z for p in bundle(design) for z in bypattern[p]]
        for split in SPLITS:
            g=select(rows,split)
            q=dict(design=design,split=split,**summarize(g))
            bydate=Counter()
            byscreen=Counter()
            for z in g:
                delta=z['mix']-z['hull']
                bydate[z['date']]+=delta
                byscreen[z['key']]+=delta
            assert sum(bydate.values())==q['mix_minus_hull']
            for level,totals in [('date',bydate),('screen',byscreen)]:
                q['deleted_'+level+'_min']=q['mix_minus_hull']-max(totals.values()) if len(totals)>1 else ''
                q['deleted_'+level+'_max']=q['mix_minus_hull']-min(totals.values()) if len(totals)>1 else ''
            out.append(q)
            if split!='test':
                continue
            for stamp,delta in sorted(bydate.items()):
                effects.append(dict(design=design,date=stamp,mix_minus_hull=delta,
                                    after_deletion=q['mix_minus_hull']-delta))
            dp,dq=q['point_delta'],q['price_delta']
            equal=Fraction(-dp,dq) if dq else None
            # Equal charge and fixed traces only. For a measured extra local time
            # a, the end-to-end difference is a + dp*point_ms + dq*price_ms.
            for alpha in (Fraction(1,4),Fraction(1,2),1,2,3,5,8,10,16,32):
                charges={p:q[p+'_points']+alpha*q[p+'_prices'] for p in ARMS}
                costs.append(dict(design=design,alpha=alpha,point_delta=dp,price_delta=dq,
                                  equal_rate=equal if equal is not None and equal>=0 else '',
                                  **charges,mix_minus_hull=charges['mix']-charges['hull']))
            print(design,'matched minimum, selected, Hull, three-arm, delta',
                  *[q[k] for k in ('minimum','mix','hull','trained','mix_minus_hull')],flush=True)
    test={z['design']:z for z in out if z['split']=='test'}
    for name,delta in [('h4',-40),('paired',-8),('propagated',-8),('shift-2',9),
                       ('shift-1',-33),('shift+1',-40),('shift+2',-12),('h16',14)]:
        assert test[name]['mix_minus_hull']==delta
    for design in DESIGNS:
        if design not in ('h2','h3','h5','h8','h16'):
            assert test[design]['lists_kept']==test['h4']['lists_kept']
    assert test['h4']['trained']==test['h4']['hull']==24311
    assert test['h4']['active']==832 and test['paired']['active']==556
    save('Summary',out)
    save('Dates',effects)
    save('Rates',costs)


def cutoffs(by):
    """Retrospective cutoffs. A fixed test (dates after April 2022) for all fits.
    No later date is admitted to train either selector. Cumulative totals only."""
    dates=sorted({x['date'] for x in by['h4'] if x['split']=='early'})
    rows=[]
    for date in dates:
        group=[x for pattern in bundle('h4') for x in by[pattern] if x['split']=='early' and x['date']<=date]
        r=dict(cutoff=date,starts=len(group),screens=len({x['key'] for x in group}))
        for label,arms in [('two',POLICIES[:2]),('three',POLICIES)]:
            total=0
            for pattern in bundle('h4'):
                prior=[x for x in group if x['pattern']==pattern]
                chosen=min(arms,key=lambda p:sum(x[p] for x in prior))
                r[label+'_'+pattern]=chosen
                total+=sum(x[chosen] for x in select(by[pattern],'test'))
            r[label+'_test']=total
        rows.append(r)
    assert rows[-1]['two_test']==24271 and rows[-1]['three_test']==24311
    save('Cutoffs',rows)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    OUT.mkdir(exist_ok=True)
    data=replay()
    choose(data)
    save('Windows',[z for part in data.values() for z in part])
    present(data)
    cutoffs(data)

