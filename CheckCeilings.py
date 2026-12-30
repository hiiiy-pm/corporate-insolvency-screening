"""Independent checks of Ceilings.py outputs. No experiment imports.

Reconstruct all supported indices from turnover counts. Check candidate rules
and witnesses. Reject smaller positive optima by rational interval coverage,
independently of the line graph and its path labels.
"""
from collections import defaultdict, Counter
import csv
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent / 'Evidence'
T = ROOT/'Release'/'tables'
C = ROOT/'Limits'/'ceilings'
RULES = ('filtered','greedy','ends','prices','best','exact')


def read(folder,name):
    with (folder/(name+'.csv')).open(encoding='utf-8-sig',newline='') as src:
        yield from csv.DictReader(src)


def push(h,y,j,keep_tie):
    while len(h)>1:
        a,b=h[-2:]
        p=(y[a]-y[j])*(b-a)
        q=(y[a]-y[b])*(j-a)
        if p<q or (keep_tie and p==q):
            break
        h.pop()
    h.append(j)


def requests(y,x,b,last):
    """Scan the full feasible segment from x, independent of support clipping."""
    h=[]
    for U in range(x,last+1):
        push(h,y,U,False)
        win=list(h)
        while len(win)>1 and 190*(y[win[0]]-y[win[1]])>=1300*(win[1]-win[0]):
            win.pop(0)
        while len(win)>1 and 190*(y[win[-2]]-y[win[-1]])<=300*(win[-1]-win[-2]):
            win.pop()
        yield x,b,U,win


def generate(y,P,r):
    yield from requests(y,int(r['exact']),int(r['b']),len(y)-1)
    for x in range(1,len(y)):
        if x not in P:
            b=y[x]-int(r['D'])-x
            right=x+1
            while right not in P:
                right+=1
            yield from requests(y,x,b,right-1)


def envelope(lines):
    """Read slopes from high to low in increasing price order."""
    hull=[]
    for i,u in sorted(lines,key=lambda z:(-z[0],z[1])):
        if hull and i==hull[-1][1]:
            continue
        while hull:
            p,j,v=hull[-1]
            t=F(190*(u-v),j-i)
            if t>p:
                break
            hull.pop()
        if hull and t>=1300:
            continue
        hull.append((t if hull else 300,i,u))
    return hull


def value(lines,target):
    eli=envelope(lines)
    risk=0
    for p,i,u in eli+[(1300,*eli[-1][1:])]:
        a,b=p.numerator,p.denominator
        risk=max(risk,F(max(a*(i-j)+190*b*(u-v) for j,v in target),b))
    return risk


def possible(y,free,eps):
    """Least paid intervals to span [300,1300], via endpoint reachability."""
    intervals=[]
    for i,u in sorted(set(enumerate(y))|free):
        lo,hi=300,1300
        for j,v in enumerate(y):
            diff=190*(v-u)+eps
            if i==j:
                if diff<0:
                    lo=2000
                    break
            elif i<j:
                lo=max(lo,diff/(i-j))
            else:
                hi=min(hi,diff/(i-j))
            if hi<lo:
                break
        if hi>=lo:
            intervals.append((hi,lo,int((i,u) not in free)))
    least={300:0}
    for hi,lo,fee in sorted(intervals):
        prev=min((v for r,v in least.items() if r>=lo),default=3)
        least[hi]=min(least.get(hi,3),prev+fee)
    return least.get(1300,3)<=2


def improve(y,free,e):
    """Unrestricted price domains and a free-first scan, without event sampling."""
    domains=[]
    for i,v in set(enumerate(y))|free:
        lo,hi=-1,1001
        for j,w in enumerate(y):
            gap=300*(j-i)+190*(w-v)+e
            if j>i:
                lo=max(lo,-F(gap)/(j-i))
            elif j<i:
                hi=min(hi,F(gap)/(i-j))
            elif gap<=0:
                hi=-1
                break
        if lo<hi:
            domains.append(((i,v) in free,lo,hi,i))
    selected=[]
    witness=[]
    p=0
    while p<=1000:
        applicable=[d for d in domains if d[1]<p<d[2]]
        if not any(f for f,l,h,i in applicable):
            witness.append(p)
            if len(witness)>2:
                return None,tuple(witness)
        priority=any(f for f,l,h,i in applicable)
        end,chosen=min(((-h,i) for f,l,h,i in applicable if f==priority))
        if not priority:
            selected.append(chosen)
        p=-end
    return tuple(sorted(selected)),()


def validate(y,free,target,prices,e):
    assert len(set(prices))==3
    seen=set()
    for t in prices:
        assert 0<=t<=1000
        bound=min((300+t)*j+190*v for j,v in target)+e
        possible={i for i,u in enumerate(y) if (300+t)*i+190*u<bound}
        assert all((300+t)*i+190*u>=bound for i,u in free)
        assert possible and possible.isdisjoint(seen)
        seen.update(possible)


@lru_cache(16384)
def detailed(y,free_lines,win,record,tag,prices,refine,trial,updates):
    free=set(free_lines)
    full=set(enumerate(y))|free
    paid=[i for i,h in enumerate(y) if (i,h) not in free]
    target={(i,y[i]) for i in win}
    def cost(plan):
        return value(free|{(i,y[i]) for i in plan},target)
    out=dict(zip(RULES,record))
    for name,(e,plan) in out.items():
        assert len(plan)<=2 and list(plan)==sorted(set(plan).intersection(paid))
        assert e==cost(plan)
    best_e,sol=out['exact']
    if best_e>0:
        # A candidate's regret maximum occurs at a domain endpoint or a
        # crossing with reduced denominator at most the budget width.
        below=best_e-F(1,best_e.denominator*(len(y)-1))
        assert not possible(y,free,below)
    plan=()
    for _ in range(2):
        if (plan or free) and not cost(plan):
            break
        e,plan=min((cost(plan+(i,)),tuple(sorted(plan+(i,))))
                   for i in paid if i not in plan)
    assert plan==out['greedy'][1]
    e,plan=out['best']
    assert trial[0]==cost(trial[1])
    if tag!='path':
        assert refine==tag and trial==out['best'] and not updates
    if e==0:
        assert tag=='zero' and not prices
        return
    chosen={(i,y[i]) for i in plan}
    forced=len(plan)==2 and all(value(full-{line},target)>e for line in chosen)
    if forced:
        assert tag=='forced' and not prices
        return
    pts={300,1300}
    for lines in [target,free|chosen]+[full-{item} for item in chosen]:
        pts.update(p for p,i,v in envelope(lines))
    # Each item covers consecutive prices. Verify incompatibility using
    # exact rational comparisons to the target at each tested price.
    eligible=[]
    for p in sorted(pts):
        bound=min(p*j+190*v for j,v in target)+e
        good={item for item in full if p*item[0]+190*item[1]<bound}
        if not good.intersection(free):
            eligible.append((p-300,good))
    triple=any(a.isdisjoint(b|c) and b.isdisjoint(c)
               for i,(_,a) in enumerate(eligible)
               for j,(_,b) in enumerate(eligible[i+1:],i+1)
               for _,c in eligible[j+1:])
    assert tag==('triple' if triple else 'path')
    if triple:
        assert len(set(prices))==3
        a,b,c=(dict(eligible)[p] for p in prices)
        assert a.isdisjoint(b|c) and b.isdisjoint(c)
        validate(y,free,target,prices,e)
    else:
        new,proof=improve(y,free,e)
        steps=0
        while new is not None:
            d=cost(new)
            assert d<e
            steps+=1
            if steps==1:
                assert trial==(d,new)
            e=d
            if not e:
                break
            new,proof=improve(y,free,e)
        assert steps==updates and e==out['exact'][0]
        assert refine==('improve' if updates else 'dual')
        assert prices==proof
        if not steps:
            assert trial==out['best']
        if e:
            validate(y,free,target,prices,e)


def check(y,P,case,entry,winners,b,x,U):
    key=case['key']
    D=int(case['D'])
    # Identical coordinates can occur in both sweeps, which have different
    # sampling frames. The caller checks their design labels separately.
    assert (entry['key'],entry['pop'])==(key,case['pop'])
    assert [int(entry[j]) for j in ('b','x','U')]==[b,x,U]
    H=int(case['H'])
    assert int(entry['band'])==int(85*(H-D)//100<=b<=95*(H-D)//100)
    assert y[x]-x-D<=b and (x==0 or y[x-1]-x+1-D>b)
    def new(j):
        if j in P:
            return False
        # Earlier free plans can only match a minimum on the same plateau.
        return not (j==x and x>0 and y[x-1]==y[x]
                    and any(y[i]==y[j] for i in P if i<x))
    need=[j for j in winners if new(j)]
    assert len(need)==int(entry['need'])
    record=[]
    for name in RULES:
        plan=tuple(int(i)-x for i in entry[name+'_lists'].split())
        val=entry[name]
        record.append((F(val) if val!='0' else 0,plan))
    labels=dict(zip(RULES,record))
    for name,jj in [('filtered',need[:2]),('ends',(x,U)),
                    ('prices',(winners[0],winners[-1]))]:
        want=tuple(j-x for j in sorted(set(jj)) if new(j))
        assert labels[name][1]==want
        assert (labels[name][0]==0)==all(j-x in want for j in need)
    assert labels['best']==min(record[:4],key=lambda z:(z[0],len(z[1]),z[1]))
    assert labels['best'][0]>=labels['exact'][0]
    if len(need)<=2:
        assert labels['exact']==(0,tuple(j-x for j in need))
    if len(need)<2:
        assert labels['greedy']==labels['exact']
    trial=(F(entry['trial']),tuple(int(i)-x for i in entry['trial_lists'].split()))
    if not any(v for v,s in record):
        assert trial==labels['best'] and entry['refine']=='zero' and not int(entry['updates'])
        assert entry['stage']=='zero' and not entry['proof']
        return labels
    free=set()
    for j in P:
        t=max(y[j]-b-D,j)
        if t<=U:
            assert t>=x
            free.add((t-x,y[j]-y[x]))
    detailed(tuple(h-y[x] for h in y[x:U+1]),tuple(sorted(free)),
             tuple(j-x for j in winners),tuple(record),entry['stage'],
             tuple(map(F,entry['proof'].split())),entry['refine'],trial,int(entry['updates']))
    return labels


def sequence():
    rows=list(read(C,'Sequence'))
    assert len(rows)==3
    w,m,G,x,U,b=map(int,(rows[0][j] for j in ('w','m','G','x','U','b')))
    K=2*w+m
    assert (w,m,G)==(16,39,55) and w+m<=G<=K and 9*G//10==b
    scale=F(12*K,100)/(20*K+G-F(K-G,2)+w+m)
    assert 0<scale*(3+F(m,w))<1
    y=tuple(next(r for r in range(w+m+1) if w*r+min(r,j)*m>=w*(w+m))
            for j in range(w+1))
    assert x==next(i for i,v in enumerate(y) if v-i<=b)
    assert U<w and y[0]-b<=U
    free={(y[0]-b,y[0])}
    target=set(enumerate(y[x:U+1],x))
    pairs={(i,j):value({(i,y[i]),(j,y[j])}|free,target)
           for i in range(x,U) for j in range(i+1,U+1)}
    greedy=min(range(x,U+1),key=lambda i:value({(i,y[i])}|free,target))
    assert pairs[x,U]==min(pairs[x,U],pairs[2,3],
                           min(v for k,v in pairs.items() if greedy in k))
    for idx,row in enumerate(rows):
        assert [int(row[k]) for k in ('w','m','G','x','U','b','step')]==[w,m,G,x,U,b,idx]
        plan=tuple(map(int,row['lists'].split()))
        e=F(row['max_pence'])
        assert pairs[plan]==e
        part=y[x:U+1]
        local={(i-x,h) for i,h in free}
        updated,proof=improve(part,local,e)
        if idx<2:
            assert tuple(j+x for j in updated)==tuple(map(int,rows[idx+1]['lists'].split()))
        else:
            assert not updated and proof==tuple(map(F,row['proof'].split()))
            validate(part,local,set(enumerate(part)),proof,e)
            assert min(pairs.values())==e


def main():
    sequence()
    curves=defaultdict(list)
    for row in read(T,'Curves'):
        curves[row['key']].append(int(row['moves']))
    data=iter(read(C,'Plans'))
    counts=defaultdict(Counter)
    keys=defaultdict(set)
    wins=defaultdict(set)
    for case in read(T,'Cases'):
        key=case['key']
        y=curves[key]
        h=[]
        for j in range(len(y)):
            push(h,y,j,True)
        P=set(h)
        for i,(x,b,U,w) in enumerate(generate(y,P,case)):
            entry=next(data)
            typ='main' if i<len(y)-int(case['exact']) else 'inside'
            assert entry['design']==typ
            labels=check(y,P,case,entry,w,b,x,U)
            tags=['all',case['pop']]
            if case['pop']=='history':
                tags.append('earlier' if case['date']<='2022-04-30' else 'later')
            if int(entry['need'])>2:
                tags.append('over')
            if int(entry['band']):
                tags.append('band')
            e=labels['exact'][0]
            for t in tags:
                a=(typ,t)
                z=counts[a]
                z['windows']+=1
                keys[a].add(key)
                z[entry['stage']]+=1
                if entry['refine']!=entry['stage']:
                    z[entry['refine']]+=1
                if entry['trial']!='0' and F(entry['trial'])>e:
                    z['trial_gap']+=1
                    z['trial_max_pence']=max(z['trial_max_pence'],F(entry['trial'])-e)
                z['both']+=int(min(labels[j][0] for j in ('greedy','filtered'))>e)
                for j,(v,plan) in labels.items():
                    if v:
                        z[j,'max_pence']=max(z[j,'max_pence'],v)
                        z[j,'positive']+=1
                    if v>e:
                        z[j,'worse']+=1
                        wins[a,j].add(key)
                        z[j,'max_gap_pence']=max(z[j,'max_gap_pence'],v-e)
                        z[j,'solved_at_zero']+=int(not e)
    assert next(data,None) is None
    pending={(a,j) for a in counts for j in RULES}
    for row in read(C,'Summary'):
        a=(row['design'],row['stratum'])
        j=row['rule']
        pending.remove((a,j))
        assert len(keys[a])==int(row['screens'])
        assert len(wins[a,j])==int(row['gap_screens'])
        for k in ['windows','both','zero','forced','triple','path','dual','improve','trial_gap','trial_max_pence']:
            assert counts[a][k]==F(row[k])
        for k in ['worse','positive','max_pence','max_gap_pence','solved_at_zero']:
            assert counts[a][j,k]==F(row[k])
    assert not pending and counts['main','all']['windows']==59004
    assert counts['inside','all']['windows']==93736
    print('Confirmed all 59,004 main and 93,736 within-edge decisions, '
          'including strict-improvement certificates, exact minima and strata.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()
