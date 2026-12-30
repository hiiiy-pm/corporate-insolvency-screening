"""Prior test for a twofold guarantee with local proofs.

Only the initial attainable and certified vectors enter risk(). Score the
chosen rule against saved replies *after* choosing it. No cost for physical
requests is inferred from these simulated counts.
"""
import csv
from pathlib import Path
from collections import defaultdict
from itertools import groupby

here = Path(__file__).resolve().parent
out = here/'screen'
def read(path):
    with (here/path).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def risk(u, low):
    """Can the necessary pattern for a discarded step survive initial bounds?"""
    n = len(u)
    if n < 5:
        return False
    # Form the smallest possible later anchor value in each suffix.
    possible = [None]*n
    best = None
    for i in range(n-2,0,-1):
        y = max(low[i]+1,u[-1]+2)
        if y < u[i]:
            best = y if best is None else min(y,best)
        possible[i] = best
    left = None
    for p in range(3,n-2):
        d = p-2
        if low[d]<u[d]:
            val = low[d]+d+1
            left = val if left is None else min(left,val)
        if left is None or possible[p+1] is None:
            continue
        if max(possible[p+1],low[p],left-p)<=u[p]-2:
            return True
    return False

def brute(u,low):
    return any(max(low[j]+1,u[-1]+2)<u[j] and low[d]<u[d] and
               max(low[j]+1,u[-1]+2,low[p],low[d]+1+d-p)<=u[p]-2
               for p in range(3,len(u)-2) for d in range(1,p-1) for j in range(p+1,len(u)-1))

def score(group,key,seed,start,u,low,z):
    assert len(u)==len(low) and u[0]==low[0] and u[-1]==low[-1]
    assert all(x>=y for x,y in zip(u,low))
    assert all(a>=b for a,b in zip(u,u[1:]))
    use = risk(u,low)
    if len(u)<=34:
        assert use==brute(u,low)
    plan = 'hull' if use else 'raw'
    q = int(z['minimum'])
    cost = int(z[plan])
    assert q<=cost<=2*q
    return dict(group=group,key=key,seed=seed,start=start,caps=len(u),active=int(q>0),
                cleared=int(q>0 and not use),flagged=int(use and q>0),choice=plan,
                minimum=q,raw=int(z['raw']),hull=int(z['hull']),selected=cost)

def save(name,rows):
    with (out/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)

def run():
    out.mkdir(exist_ok=True)
    groups=defaultdict(list)
    for x in read('joint/Bounds.csv'):
        groups[x['pop'],x['key'],x['seed']].append(x)
    tests=[]
    for z in read('classify/Replay.csv'):
        g=groups.pop((z['pop'],z['key'],z['seed']))
        g.sort(key=lambda x:int(x['i']))
        u,low=([int(x[k]) for x in g] for k in ['U','L'])
        tests.append(score('replay',z['key'],z['seed'],0,u,low,z))
    assert len(tests)==644 and not groups
    curves=defaultdict(list)
    for z in read('../Release/tables/Curves.csv'):
        curves[z['key']].append(int(z['moves']))
    base={z['key']:int(z['D']) for z in read('../Release/tables/Cases.csv')}
    seen=set()
    for z in read('classify/Windows.csv'):
        key,seed=z['key'],z['seed']
        left,n=int(z['start']),int(z['caps'])
        identity=(z['pop'],key,seed,left,n)
        if identity in seen:
            continue
        seen.add(identity)
        j=left-base[key]
        step={'full':1,'quarter':4,'ends':n}[seed]
        v=curves[key]
        u=[v[j+i-i%step] for i in range(n-1)]+[v[j+n-1]]
        low=[u[0]]+[u[-1]]*(n-1)
        tests.append(score('windows',key,seed,left,u,low,z))
    assert len(seen)==4014
    cases=[x for x in read('selectors/Examples.csv') if x['case']=='no_hull']
    u,low=([int(x[k])+23 for x in cases] for k in ['U','L'])
    assert risk(u,low) and brute(u,low)
    totals=[]
    for name,part in groupby(tests,key=lambda x:x['group']):
        rows=list(part)
        for cat in ['all','cleared','flagged']:
            pick=[x for x in rows if x['active'] and (cat=='all' or x[cat])]
            z=dict(group=name,decision=cat,active=len(pick))
            z.update({key:sum(x[key] for x in pick)for key in ('minimum','raw','hull','selected')})
            totals.append(z)
            print(z)
    save('Filter.csv',tests)
    save('Summary.csv',totals)
if __name__=='__main__':
    run()
