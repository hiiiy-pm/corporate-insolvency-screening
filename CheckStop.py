"""S64 audit. Rebuild every clip and price all undominated candidates directly.

The endpoint bill is evaluated for every budget, without Euclidean search,
modular representatives or the stopping shortcut. Check every observed failure
by enumerating all pairs, including the executable predecessor.
"""
from bisect import bisect_right
from collections import Counter,defaultdict
from fractions import Fraction as Q
from itertools import combinations
import json
from statistics import median

from CheckAnchor import Explicit, ROOT, LIM, read
from Stop import solve

FOLDER = LIM/'stop'


def french():
    y,p=defaultdict(list),defaultdict(list)
    for r in read(ROOT/'Release'/'tables'/'Curves.csv'):
        y[r['key']].append(int(r['moves']))
        if int(r['supported']):
            p[r['key']].append(int(r['j']))
    g=defaultdict(list)
    for r in read(LIM/'ceilings'/'Plans.csv'):
        if r['design']!='inside':
            continue
        k,x,u=r['key'],int(r['x']),int(r['U'])
        t=bisect_right(p[k],x)
        a,c=p[k][t-1:t+1]
        w,m=c-a,y[k][a]-y[k][c]
        assert all(y[k][j]-y[k][a]==-(m*(j-a)//w) for j in range(x,u+1))
        g[w,m,x-a,u-a].append((r,a))
    return g


def direct(arg,fees):
    w,m,x,u=arg
    L,H,B=fees
    if x*m<w:
        return 0,0,None,0,0,0,0,0,0
    z=Explicit([-(m*i//w) for i in range(x,u+1)],L,H,B)
    ref=0 if H>=B*(m//w+2) else u-x
    bills=z.a if ref==0 else z.b
    baseline=min(bills)
    if baseline==bills[ref]:
        return 0,1,None,0,0,0,1,1,1
    order=lambda h:(bills[h],abs(h-ref))
    ranked=sorted([i for i in z.I if bills[i]<min(baseline+B,bills[ref])],key=order)
    # A later equal bill can never improve the ratio.
    candidates=[]
    for i in ranked:
        d=abs(i-ref)
        if all((bills[ref]-bills[h])*d < (bills[ref]-bills[i])*abs(h-ref)
               for h in candidates):
            candidates.append(i)
    loss=[z.risk(ref,i) for i in candidates]
    gaps=[bills[i]-baseline for i in candidates]
    n=len(loss)
    e,t=min(loss),min(loss[:2])
    g=gaps[2] if n>=3 else None
    for k in range(1,n):
        assert (e<min(loss[:k]))==(gaps[k]<min(loss[:k]))
    cross=next((k for k,c in enumerate(loss) if c==gaps[k]),n)
    walk=min(n,cross+1)
    stop=next((k for k in range(1,walk) if gaps[k]>min(loss[:k])),walk)
    start,end=0,n
    bis=0
    while start<end:
        bis+=1
        pivot=(start+end)//2
        if cross>pivot:
            start=pivot+1
        else:
            end=pivot
    if e:
        z.audit(e,None)
    j0=candidates[0]
    j1=min((j for j in z.I if abs(j-ref)<abs(j0-ref)),key=order)
    inward=min(loss[0],z.risk(ref,j1)) if j1 in ranked else loss[0]
    five=z.five()
    assert e<=min(inward,five)
    if max(five,inward,t)>e:
        assert e==min(z.risk(v,j) for v,j in combinations(z.I,2))
    return e,n,g,t,inward,five,walk,bis,stop


def compare(row,c,skip):
    assert not set(c)-set(row)
    for k in set(row)-set(skip):
        assert Q(row[k])==c[k],(k,row[k],c[k])


def tests(groups):
    summary={r['design']:r for r in read(FOLDER/'Summary.csv')}
    designs=defaultdict(dict)
    for g,rr in groups.items():
        designs['inside'][g]=len(rr)
    for f in (LIM/'logpairs'/'Stress.csv',LIM/'anchor'/'Transfer.csv'):
        for r in read(f):
            g=tuple(int(r[k]) for k in ('w','m','x','U'))
            designs[r.get('design','broad')][g]=1
    assert set(summary)==set(designs)
    edge=defaultdict(Counter)
    for name,grid in designs.items():
        fees=(301,870,190) if name=='threshold' else (300,1300,190)
        c=Counter()
        margins=[]
        for arg,num in grid.items():
            e,n,g,t,_,_,walk,bis,stop=direct(arg,fees)
            val,sel,checks=solve(*arg,*fees)
            assert (val,checks)==(e,stop)
            if name=='inside':
                assert all(Q(r['exact'])==e for r,_ in groups[arg])
            c['windows']+=num
            c['positive']+=num*(e>0)
            c['max_records']=max(c['max_records'],n)
            c[('free','one_record','two_records','truncated')[min(n,3)]]+=num
            c['two_checks']+=num*min(2,n)
            for method,v in (('walk',walk),('bisect',bis),('stream',stop)):
                c[method+'_checks']+=num*v
                c[method+'_max']=max(c[method+'_max'],v)
            c['prune_checks']+=num*stop
            if g is not None:
                margins.append(g-t)
                c['zero_margin']+=num*(g==t)
                c['two_miss']+=num*(t>e)
                if name=='inside':
                    for r,a in groups[arg]:
                        el=edge[r['key'],a,a+arg[0]]
                        el['windows']+=1
                        el['band']+=int(r['band'])
                        el['two_miss']+=int(t>e)
                        el['min_margin']=min(el.get('min_margin',g-t),g-t)
        c['min_margin']=min(margins)
        compare(summary[name],c,['design'])
    for r in read(FOLDER/'Edges.csv'):
        rec=edge.pop((r['key'],int(r['a']),int(r['c'])))
        compare(r,rec,['key','a','c'])
    assert not edge
    logs=[json.loads(s) for s in (ROOT.parent/'StopTimes.txt').read_text('utf-8-sig').splitlines()]
    assert [z['design'] for z in logs[1:]]==list(summary)
    for z in logs[1:]:
        assert z['windows']==int(summary[z['design']]['windows'])
        assert len(z['ms'])==6 and all(len(v)==6 and min(v)>0 for v in z['ms'].values())
        assert z['median_ms']=={k:median(v) for k,v in z['ms'].items()}
    print('All four designs, candidate records, early exits and timing summaries verified.',flush=True)


def sensitivity(groups):
    omitted={}
    rate=lambda r:tuple(int(r[k]) for k in ('L','H','B'))
    for r in read(FOLDER/'Misses.csv'):
        key=(rate(r),r['key'],r['x'],r['U'])
        assert key not in omitted
        omitted[key]=r
    seen=set()
    for r in read(FOLDER/'Reprice.csv'):
        rates=rate(r)
        assert rates not in seen
        seen.add(rates)
        c=Counter()
        screens,edges=set(),set()
        for arg,units in groups.items():
            e,n,g,t,i,f,*_=direct(arg,rates)
            assert solve(*arg,*rates)[0]==e
            union=min(t,i,f)
            q=len(units)
            band=sum(int(rr['band']) for rr,_ in units)
            for k,v in (('windows',True),('positive',e>0),('truncated',n>2)):
                c[k]+=q*v
                c['band_'+k]+=band*v
            for k,v in (('five',f),('two',t),('inward',i),('union',union)):
                c[k+'_miss']+=q*(v>e)
                c[k+'_max']=max(c[k+'_max'],v-e)
                c['band_'+k]+=band*(v>e)
            if max(t,i,f)==e:
                continue
            w,m,x,u=arg
            obj=Explicit([-(m*j//w) for j in range(x,u+1)],*rates)
            for rr,a in units:
                if rr['pop']=='vintage':
                    c['intake_two']+=int(t>e)
                    c['intake_union']+=int(union>e)
                if t>e:
                    screens.add(rr['key'])
                    edges.add((rr['key'],a))
                item=omitted.pop((rates,rr['key'],rr['x'],rr['U']))
                assert [int(item[k]) for k in ('a','w','m','records')]==[a,w,m,n]
                assert item['band']==rr['band'] and item['b']==rr['b']
                assert item['g3']==('' if g is None else str(g))
                assert Q(item['union_excess'])==union-e and Q(item['five'])==f
                for k,label,val in (('exact','lists',e),('two','two_lists',t),('inward','inward_lists',i)):
                    pair=[int(v)-x-a for v in item[label].split()]
                    assert len(pair)==2 and all(j in obj.I for j in pair)
                    assert Q(item[k])==obj.risk(*pair)==val
        c['two_screens'],c['two_edges']=len(screens),len(edges)
        compare(r,c,['L','H','B'])
    assert not omitted
    shifts={0,1,2,3,5,10,30,50}
    assert seen=={(300+k,1300+k,190) for k in shifts|{-z for z in shifts}}|{
        (300,1300,k) for k in (180,200,250)}
    print('All 18 French tariffs and all union failures verified by direct pricing.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    groups=french()
    tests(groups)
    sensitivity(groups)
