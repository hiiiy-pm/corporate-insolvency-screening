"""S64. Stopping diagnostics, exact streaming scan and French tariff tests.

All rates are endpoint charges in pence. Losses use the continuous interval.
The --timing option only prints measurements and leaves every CSV unchanged.
"""
import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from pathlib import Path

from Euclid import floor_min
import Anchor
import LogPairs as pairs

OUT = Path(__file__).resolve().parent / 'stop'
RATES = [(300+d, 1300+d, 190) for d in (-50,-30,-10,-5,-3,-2,-1,0,1,2,3,5,10,30,50)]
RATES += [(300,1300,b) for b in (180,200,250)]


def solve(w,m,x,U,L,H,B,method='stream',detail=False):
    """Prune builds all records. Stream prunes the generator itself.

    Use strict '>' at the next gap to retain tied scores. The returned
    choice matches Walk's tie rule on the surviving records. A singleton
    counts once, the free decision counts zero, as in S60. In detail mode
    Prune also reports the pool size and third gap before any pruning.
    """
    assert 0<x<=U<w and m>0 and L>=B>0 and H-L>=3*B-1
    assert method in ('prune','stream','inward','two','walk','bisect') and (not detail or method=='prune')
    if m*x < w:
        return (0,(),0,0,None) if detail else (0,(),0)
    if H >= B*(m//w+2):
        anchor,t,direction = x,L,1
    else:
        anchor,t,direction = U,H,-1
    i,_ = floor_min(t*w+direction,-w*B,m,m*x,w,U-x)
    v = t*(x+i)-B*(m*(x+i)//w)
    A = t*anchor-B*(m*anchor//w)-v
    if not A:
        return (0,(anchor,),1,1,None) if detail else (0,(anchor,),1)
    best = None
    checked = 0
    num,den = 0,1
    records = []
    if method=='inward':
        j0=x+i
        records.append((0,j0))
        if abs(j0-anchor)>1:
            start,end = (x,j0-1) if direction==1 else (j0+1,U)
            ii,_ = floor_min(t*w+direction,-w*B,m,m*start,w,end-start)
            j = start+ii
            gap = t*j-B*(m*j//w)-v
            if gap<min(A,B):
                records.append((gap,j))
    else:
        source = pairs.representatives(w,m,x,U,t,B,direction==1,v)
        if method!='stream':
            for gap,j in source:
                i = abs(j-anchor)
                if (A-gap)*den>i*num:
                    records.append((gap,j))
                    if method=='two' and len(records)==2:
                        break
                    num,den=A-gap,i
    left,right=0,len(records)
    while method=='stream' or left<right:
        if method=='stream':
            item=next(source,None)
            if item is None:
                break
            gap,j=item
            if best is not None and gap>best[0]:
                break
            i = abs(j-anchor)
            if (A-gap)*den<=i*num:
                continue
            num,den=A-gap,i
        else:
            mid=(left+right)//2 if method=='bisect' else left
            gap,j = records[mid]
            if method=='prune' and best is not None and gap>best[0]:
                break
        a,c = (anchor,j) if anchor<j else (j,anchor)
        s = c-a
        p = B*(m*c//w-m*a//w)
        assert L*s<p<H*s
        k,_ = floor_min(p,-B*s,m,m*x,w,U-x)
        z = p*(a-x-k)+B*s*(m*(x+k)//w-m*a//w)
        result = max(gap,Q(z,s)),(a,c)
        best = result if best is None else min(best,result)
        checked += 1
        if method=='bisect':
            if gap*s>=z:
                right=mid
            else:
                left=mid+1
        elif method in ('walk','stream','prune') and gap*s>=z:
            break
        else:
            left+=1
    if detail:
        return *best,checked,len(records),records[2][0] if len(records)>2 else None
    return *best,checked


def save(name,rows):
    with (OUT/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def designs(inside):
    extra = list(Anchor.transfer())
    return [('inside',inside,Anchor.FEES),('broad',list(pairs.broad()),Anchor.FEES),
            ('transfer',extra,Anchor.FEES),('threshold',extra,Anchor.LIMIT)]


def diagnose(frames):
    edges = defaultdict(Counter)
    summary = []
    for tag,jobs,fees in designs([a for a,_,_ in frames]):
        c = Counter(dict.fromkeys(('windows','positive','free','one_record',
            'two_records','truncated','max_records','two_miss','zero_margin',
            'two_checks','walk_checks','bisect_checks','prune_checks',
            'stream_checks','walk_max','bisect_max','stream_max'),0))
        margins = []
        for ix,arg in enumerate(jobs):
            e,p,u,n,g = solve(*arg,*fees,method='prune',detail=True)
            assert solve(*arg,*fees)==(e,p,u)
            t,_,v = Anchor.solve(*arg,*fees,method='two')
            w,r,h = Anchor.solve(*arg,*fees,method='walk')
            b,_,j = Anchor.solve(*arg,*fees,method='bisect')
            for method in ('inward','two','walk','bisect'):
                assert solve(*arg,*fees,method=method)==Anchor.solve(*arg,*fees,method=method)
            assert e==w==b<=t and p==r and u<=h
            assert (t>e)==(n>2 and g<t)
            if n>2:
                margins.append(g-t)
                if tag=='inside':
                    _,row,a = frames[ix]
                    rec=edges[row['key'],a,a+arg[0]]
                    rec['windows']+=1
                    rec['band']+=int(row['band'])
                    rec['two_miss']+=int(t>e)
                    if 'min_margin' not in rec or g-t<rec['min_margin']:
                        rec['min_margin']=g-t
            c['windows']+=1
            c['positive']+=int(e>0)
            c[('free','one_record','two_records','truncated')[min(n,3)]]+=1
            c['max_records']=max(c['max_records'],n)
            c['two_miss']+=int(t>e)
            c['zero_margin']+=int(n>2 and g==t)
            c['two_checks']+=v
            c['walk_checks']+=h
            c['bisect_checks']+=j
            c['prune_checks']+=u
            c['stream_checks']+=u
            c['walk_max']=max(c['walk_max'],h)
            c['bisect_max']=max(c['bisect_max'],j)
            c['stream_max']=max(c['stream_max'],u)
        summary.append(dict(design=tag,**c,min_margin=min(margins)))
        print(summary[-1],flush=True)
    save('Summary',summary)
    save('Edges',[dict(key=k,a=a,c=b,**edges[k,a,b]) for k,a,b in sorted(edges)])


def repricing(frames):
    # Equivalent translated clips are solved once per price regime. The
    # weights in Reprice are windows. Timing passes never use this cache.
    groups = defaultdict(list)
    for arg,row,a in frames:
        groups[arg].append((row,a))
    totals, misses = [],[]
    for L,H,B in RATES:
        c=Counter(dict.fromkeys(('windows','positive','truncated','five_miss',
            'inward_miss','two_miss','union_miss','union_max','two_max',
            'inward_max','five_max','band_windows','band_positive',
            'band_truncated','band_union','band_two','band_inward',
            'band_five','intake_two','intake_union'),0))
        screens,edges=set(),set()
        for arg,items in groups.items():
            fees=arg+(L,H,B)
            q=len(items)
            band=sum(int(r['band']) for r,_ in items)
            c['windows']+=q
            c['band_windows']+=band
            e,p,_,n,g = solve(*fees,method='prune',detail=True)
            assert solve(*fees)[0]==e
            c['truncated']+=q*(n>2)
            c['band_truncated']+=band*(n>2)
            if e==0:
                # Two, Inward and Five all include the two extreme winners
                # when the envelope has at most two active lines.
                assert n<=2
                continue
            c['positive']+=q
            c['band_positive']+=band
            t,tp,_=Anchor.solve(*fees,method='two')
            i,ip,_=Anchor.solve(*fees,method='inward')
            f=Anchor.five_alt(*fees)
            union=min(t,i,f)
            assert e<=union and (t>e)==(n>2 and g<t)
            for key,z in [('two',t),('inward',i),('five',f),('union',union)]:
                c[key+'_miss']+=q*(z>e)
                c['band_'+key]+=band*(z>e)
                c[key+'_max']=max(c[key+'_max'],z-e)
            if max(t,i,f)==e:
                continue
            for row,a in items:
                group=row['key']
                if row['pop']!='history':
                    c['intake_two']+=int(t>e)
                    c['intake_union']+=int(union>e)
                if t>e:
                    screens.add(group)
                    edges.add((group,a))
                def absolute(ids):
                    return ' '.join(str(a+j) for j in ids)
                misses.append(dict(L=L,H=H,B=B,key=group,a=a,w=arg[0],m=arg[1],
                    x=row['x'],U=row['U'],b=row['b'],band=row['band'],
                    records=n,g3='' if g is None else g,exact=e,lists=absolute(p),
                    five=f,inward=i,inward_lists=absolute(ip),two=t,
                    two_lists=absolute(tp),union_excess=union-e))
        totals.append(dict(L=L,H=H,B=B,**c,two_screens=len(screens),two_edges=len(edges)))
        print(L,H,B,c['positive'],c['two_miss'],c['union_miss'],flush=True)
    save('Reprice',totals)
    save('Misses',misses)


def timing():
    import gc
    import json
    import platform
    import sys
    from statistics import median
    from time import perf_counter_ns
    print(json.dumps(dict(platform=platform.platform(),python=sys.version,
                          processor=platform.processor())),flush=True)
    for name,jobs,rates in designs([a for a,_,_ in pairs.frames()]):
        methods=['inward','two','walk','bisect','prune','stream']
        test=[j+rates for j in jobs]
        runs=defaultdict(list)
        for k in range(len(methods)):
            for method in methods[k:]+methods[:k]:
                fn=solve
                for arg in test[:min(1000,len(test))]:
                    fn(*arg,method=method)
                gc.collect()
                start=perf_counter_ns()
                for arg in test:
                    fn(*arg,method=method)
                runs[method].append((perf_counter_ns()-start)/1e6)
        print(json.dumps(dict(design=name,windows=len(test),ms=runs,
                     median_ms={k:median(v) for k,v in runs.items()})),flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing',action='store_true')
    if parser.parse_args().timing:
        timing()
    else:
        OUT.mkdir(exist_ok=True)
        frames=list(pairs.frames())
        diagnose(frames)
        repricing(frames)
