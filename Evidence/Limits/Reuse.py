"""Y: replay witnesses at fixed caps and invert all resulting intervals.

No use of the final truth table in search. The answer key is read only for
ex-post diagnostics. All starts use the same original upper and lower bounds.
"""
from pathlib import Path
import csv
from collections import Counter
from Fine import population
here=Path(__file__).resolve().parent
out=here/'reuse'
out.mkdir(exist_ok=True)
def save(name,rows):
    with (out/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def main():
    data,raw,prior,_,bound,_,gain,goal=population()
    initial={int(z['d']):(int(z['old_lower']),int(z['old_upper'])) for z in raw}
    assert list(initial)==list(range(768,1011))
    profiles=data['profiles']
    ids={z['cap']:tuple(tuple(a) for a in z['cuts']) for z in profiles}
    assert len(ids)==42 and len(set(ids.values()))==37
    def search(mode,forward=False):
        steps=[]; counts=Counter(); sources=set(); prev=None
        for d,(l,u) in initial.items():
            assert l==bound(prior,d)
            if forward and prev is not None:u=min(u,prev)
            assert l<=u
            seen=set()
            seq=sorted(profiles,key=lambda z:(abs(z['cap']-d),z['cap']))
            for rank,z in enumerate(seq,1):
                if l==u:break
                if mode=='first' and rank>1 or mode=='three' and rank>3:break
                origin=z['cap']
                counts['read']+=1
                if mode=='unique' and ids[origin] in seen:continue
                seen.add(ids[origin])
                h=len(z['cuts'][0])
                assert h==len(z['cuts'][1])
                if mode=='eligible' and d+h<l:continue
                counts['visits']+=1
                sources.add(origin)
                for r in range(l,min(d+h+1,u) if mode=='eligible' else u):
                    counts['attempts']+=1
                    g=gain(z,d,r)
                    if g is None:
                        counts['rejects']+=1
                        break
                    counts['scores']+=1
                    if g>=goal:
                        u=r
                        break
                if mode=='eligible':break
            prev=u
            steps.append(dict(d=d,lower=l,upper=u))
        counts['origins']=len(sources)
        counts['distinct']=len({ids[o] for o in sources})
        return steps,counts
    start,_=search('eligible',True)
    save('Start',start)
    truth={int(z['d']):int(z['new_upper']) for z in raw}
    with (here.parent/'Release/tables/Resolved.csv').open(encoding='utf-8-sig') as stream:
        targets=list(csv.DictReader(stream))
    summary=[]; capacity=[]; bycap=[]
    for label in ['first','three','all','unique','eligible','forward']:
        steps,c=search('eligible' if label=='forward' else label,label=='forward')
        assert c['scores']+c['rejects']==c['attempts']
        for a in steps:
            assert a['lower']<=truth[a['d']]<=a['upper']
            bycap.append(dict(method=label,**a,opt=truth[a['d']]))
        def inv(field,b):
            return next(t['d'] for t in steps if t[field]-t['d']<=b)
        attained=proven=proof_gain=0
        for t in targets:
            b=int(t['b']); opt=768+int(t['exact'])
            lo=inv('lower',b); up=inv('upper',b)
            assert lo<=opt<=up
            attained+=up==opt
            proven+=lo==up
            proof_gain+=int(t['excess'])>0 and lo==up
            capacity.append(dict(method=label,b=b,lower=lo,upper=up,opt=opt,amended=768+int(t['amended'])))
        rec=dict(method=label,**{i:c[i] for i in ('read','visits','origins','distinct','attempts','rejects','scores')},
                 hit=sum(a['upper']==truth[a['d']] for a in steps),
                 proved=sum(a['lower']==a['upper'] for a in steps),
                 b_hit=attained,b_proved=proven,b_gap_proved=proof_gain)
        print(rec);summary.append(rec)
    save('Summary',summary);save('Budgets',bycap);save('Capacity',capacity)
    assert all((s['hit'],s['proved'],s['b_hit'],s['b_proved'],s['b_gap_proved'])==(242,223,393,373,44) for s in summary[1:])
    assert len(targets)==394 and len(steps)==243
    assert [(r['b'],r['upper'],r['opt']) for r in capacity if r['method']=='forward' and r['upper']>r['opt']]==[(279,793,792)]
if __name__=='__main__':main()
