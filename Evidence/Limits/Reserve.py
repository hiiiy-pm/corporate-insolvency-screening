"""Smallest additions to a supplemented menu for every positive price.

All arithmetic uses integers. For each left endpoint extend the strict lower
chain one right endpoint at a time, ignoring later copies of the same height.
No prices are sampled. These are nested design windows on the same screens.
"""
from pathlib import Path
from collections import Counter,defaultdict
from bisect import bisect_left
import csv

base=Path(__file__).resolve().parent
out=base/'reserve'

def read(stem):
    with (base.parent/'Release'/'tables'/(stem+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)

def write(stem,rows):
    with (out/(stem+'.csv')).open('w',encoding='utf8',newline='') as f:
        q=csv.DictWriter(f,fieldnames=rows[0].keys())
        q.writeheader()
        q.writerows(rows)

def screen(z,y,sup,dist,extreme):
    key,pop=z['key'],z['pop']
    D,H,b=[int(z[k]) for k in ['D','H','b']]
    n=len(y)
    assert y[0]<=H and sup[0] and sup[-1] and y[-1]==D+n-1
    assert all(a>=c for a,c in zip(y,y[1:]))
    xmain=bisect_left([j+D-v for j,v in enumerate(y)],-b)
    assert xmain==int(z['exact'])
    # For each x>0 these many integer revision budgets first become feasible at x.
    counts={'all':Counter(),'binding':Counter(),'ceiling':Counter(),'main':Counter()}
    chosen=0
    last_supported=0
    for x in range(n):
        if sup[x]:
            last_supported=x
        # A plan from a cheaper approval cap can tie at x after supplementation.
        covered=(y[last_supported]==y[x])
        chain=[x]
        missing=int(not covered)
        hist=counts['all']
        best=-1
        for q in range(x,n):
            if y[q]!=y[chain[-1]]:
                while len(chain)>=2:
                    i,j=chain[-2:]
                    if (y[i]-y[j])*(q-j)>(y[j]-y[q])*(j-i):
                        break
                    chain.pop()
                    missing-=1-sup[j]
                chain.append(q)
                missing+=1-sup[q]
            hist[missing]+=1
            if x==xmain:
                counts['ceiling'][missing]+=1
            if missing>best:
                best=missing
                if missing>extreme.get('need',-1):
                    extreme.update(pop=pop,key=key,x=x,q=q,need=missing,
                      add=' '.join(str(j) for j in chain if not sup[j] and (j!=x or not covered)),
                      vertices=' '.join(map(str,chain)))
        if x:
            counts['binding'][missing]+=1+y[x-1]-y[x]
        if x==xmain:
            counts['main'][missing]+=1
            chosen=missing
    assert sum(counts['all'].values())==n*(n+1)//2
    assert sum(counts['binding'].values())==y[0]-D
    for design,hist in counts.items():
        for k,v in hist.items():
            dist[pop,design,k]+=v
            dist['both',design,k]+=v
    row=dict(pop=pop,key=key,budgets=n,main=chosen)
    for design,hist in counts.items():
        row[design+'_windows']=sum(hist.values())
        row[design+'_positive']=sum(hist.values())-hist[0]
        row[design+'_lists']=sum(i*v for i,v in hist.items())
        row[design+'_max']=max(hist,default=0)
    return row

def main():
    out.mkdir(exist_ok=True)
    curves=defaultdict(list)
    support=defaultdict(list)
    for z in read('Curves'):
        k=z['key']
        assert len(curves[k])==int(z['j'])
        curves[k].append(int(z['moves']))
        support[k].append(int(z['supported']))
    dist=Counter()
    by=[]
    examples=[]
    for z in read('Cases'):
        k=z['key']
        example={}
        by.append(screen(z,curves[k],support[k],dist,example))
        examples.append(example)
    write('ByScreen',by)
    write('Examples',examples)
    write('Counts',[dict(pop=pop,design=design,need=k,windows=v) for (pop,design,k),v in sorted(dist.items())])
    report=[]
    for pop in ('history','vintage','both'):
        for design in ('main','binding','ceiling','all'):
            h={k:v for (a,b,k),v in dist.items() if (a,b)==(pop,design)}
            n=sum(h.values())
            row=dict(pop=pop,design=design,windows=n,zero=h.get(0,0),one=h.get(1,0),
                     two=h.get(2,0),more=sum(v for k,v in h.items() if k>2),
                     worst=max(h),additions=sum(k*v for k,v in h.items()))
            report.append(row)
            if pop=='both':
                print(row)
    assert [q['windows'] for q in report[-4:]]==[198,89052,59004,26884995]
    write('Summary',report)

if __name__=='__main__':
    if not __debug__: raise RuntimeError('Enable assertions.')
    main()
