"""Reserve design for continuous allowances and a cap on newly prepared lists.

Run beside Precision.py. Losses and tolerances are in pence. We keep every
executable free line on the clipped edge, including a supplemented plan even
when its move count exceeds the point minimum. Duplicates have zero cost.
"""
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path

from Precision import read, choices

OUT = Path(__file__).resolve().parent/'slots'
RULES = ('adjacent', 'geometry', 'spacing', 'greedy', 'exact')
TOLS = (0, 1, 10, 25, 50, 100, 190)
LIMIT = 4


def vertices(y):
    """Greedy slope walk, including the first point and the free endpoint."""
    v = [0]
    while v[-1] < len(y)-1:
        a = v[-1]
        z = a+1
        for j in range(a+2, len(y)):
            if (y[a]-y[j])*(z-a) >= (y[a]-y[z])*(j-a):
                z = j
        v.append(z)
    return v


def graph(y, free, verts):
    """Costs of the source, sink and all feasible pair crossings."""
    lines = sorted(set(enumerate(y)) | set(free),reverse=True)
    source, sink, arcs = {}, {}, {}
    # A restricted line minus the optimum is convex. For cost evaluation
    # check endpoints and crossings. Any maximum over a chain is a bottleneck.
    a = min(300*i+190*y[i] for i in verts)
    b = min(1300*i+190*y[i] for i in verts)
    for k,l in enumerate(lines):
        j,v = l
        source[l] = 300*j+190*v-a
        sink[l] = 1300*j+190*v-b
        for h in lines[:k]:
            i,u = h
            if i==j:
                continue
            d = i-j
            t = 190*(v-u)
            if 300*d <= t <= 1300*d:
                z = min(t*r+190*d*y[r] for r in verts)
                arcs[h,l] = F(t*j+190*d*v-z,d)
    return lines,source,sink,arcs


def path(y, free, graph_data, cap):
    """Minimize maximum regret over portfolios of at most k new lists, k<=cap.

    A directed arc joins lines of decreasing slope at a crossing. A path
    covers the price interval even if successive crossings are not ordered.
    Conversely the active lines of an optimal portfolio give an ordered path.
    """
    lines,start,end,arcs = graph_data
    labels = {}
    opt = [None]*(cap+1)
    for k,l in enumerate(lines):
        add = () if l in free else (l[0],)
        n = len(add)
        now = labels[l] = {n:(start[l],add)}
        for h in lines[:k]:
            w = arcs.get((h,l))
            if w is None:
                continue
            for used,(prev,who) in labels[h].items():
                s = used+n
                if s<=cap:
                    candidate = (max(prev,w),add+who)
                    if s not in now or candidate<now[s]:
                        now[s] = candidate
        for size,(d,sel) in now.items():
            score = max(d,end[l]),size,sel
            if opt[size] is None or score<opt[size]:
                opt[size] = score
    assert opt[0] is not None
    for i in range(1,cap+1):
        if opt[i] is None or opt[i-1]<opt[i]:
            opt[i] = opt[i-1]
    return [(loss,plan) for loss,_,plan in opt]


@lru_cache(None)
def solve(y, held):
    """Local indices relative to x and move differences relative to y_x."""
    free = set(held)
    verts = vertices(y)
    g = graph(y,free,verts)
    _,start,end,arcs = g
    exact = path(y,free,g,LIMIT)
    assert exact[-1][0]==0  # property of the released curves

    @lru_cache(None)
    def loss(plan):
        lines = sorted(free | {(i,y[i]) for i in plan},reverse=True)
        d = max(min(start[l] for l in lines), min(end[l] for l in lines))
        for k,l in enumerate(lines):
            j,v = l
            for h in lines[:k]:
                e = arcs.get((h,l))
                if e is None or e<=d:
                    continue
                i,u = h
                if all((v-u)*(r-j)+(i-j)*(z-v)>=0 for r,z in lines):
                    d = e
        return d

    def paid(positions):
        return tuple(sorted({j for j in positions if (j,y[j]) not in free}))

    out = {('menu',0):(loss(()),())}
    assert exact[0] == out['menu',0]
    greedy = ()
    c = len(y)-1
    for k in range(1,LIMIT+1):
        # Geometric and adjacent rules decide without observing any allowance.
        # Positions already available do not consume a slot or trigger a refill.
        for rule,idx in [('adjacent',range(min(k,c))),
                         ('geometry',verts[:k]),
                         ('spacing',[i*c//k for i in range(k)])]:
            plan = paid(idx)
            out[rule,k] = loss(plan),plan
        if loss(greedy):
            possible = [paid(greedy+(j,)) for j in range(c)
                        if j not in greedy and (j,y[j]) not in free]
            greedy = min(possible,key=lambda plan:(loss(plan),plan))
        out['greedy',k] = loss(greedy),greedy
        out['exact',k] = exact[k]
        assert loss(exact[k][1])==exact[k][0]
        assert all(out[rule,k][0]>=exact[k][0] for rule in RULES)
    return out


@lru_cache(None)
def work(y, held):
    """Primitive counts without caching, only for nontrivial clipped edges."""
    verts=vertices(y)
    lines,_,_,arcs=graph(y,held,verts)
    n=len(lines)
    w=len(y)-1
    return dict(edges=1,ratios2=w,largest_width=w,
                ratios4=sum(w-i for i in verts[:3]),
                nodes=n,pairs=n*(n-1)//2,crossings=len(arcs),
                crossing_values=len(arcs)*len(verts))


def examples():
    """Stress the two-slot rules at the same 90% capacity convention."""
    with (OUT/'Examples.csv').open('w',encoding='utf8',newline='') as f:
        writer = None
        for w,m,x in [(40,273,1),(44,69,5)]:
            y = [w+m-m*j//w for j in range(w+1)]
            K,b = 2*w+m,y[x]-x
            G = (10*b+8)//9
            assert w+m<=G<=K and 9*G//10==b
            data = solve(*choices(y,[0,w],x,w,b))
            for (rule,k),(gap,sel) in data.items():
                if k>2:
                    continue
                row = dict(w=w,m=m,x=x,b=b,G=G,K=K,n=10*K,rule=rule,slots=k,
                           lists=' '.join(str(i+x) for i in sel),max_pence=gap)
                if writer is None:
                    writer = csv.DictWriter(f,fieldnames=list(row))
                    writer.writeheader()
                writer.writerow(row)


def main():
    OUT.mkdir(exist_ok=True)
    examples()
    cases = {row['key']:row for row in read('Cases')}
    curves,menus = defaultdict(list),defaultdict(list)
    for row in read('Curves'):
        k = row['key']
        assert int(row['j'])==len(curves[k])
        curves[k].append(int(row['moves']))
        if int(row['supported']):
            menus[k].append(int(row['j']))
    stats = defaultdict(Counter)
    missed = defaultdict(set)
    totals = Counter()
    effort = defaultdict(Counter)
    with (OUT/'Plans.csv').open('w',encoding='utf8',newline='') as f:
        writer = None
        for key,r in cases.items():
            y,menu = curves[key],menus[key]
            D,H,B = map(int,(r['D'],r['H'],r['b']))
            for x,w in enumerate(y):
                c = menu[bisect_left(menu,x)]
                for b in (range(w-D-x,y[x-1]-D-x+1) if x else
                          ([B] if B>=w-D else [])):
                    near = x>0 and 85*(H-D)//100<=b<=95*(H-D)//100
                    row = dict(pop=r['pop'],key=key,b=b,x=x,c=c,main=int(b==B),
                               band=int(near),binding=int(x>0))
                    tags = (['binding',r['pop']] if x else []) + (
                        ['band'] if near else []) + (['main'] if b==B else [])
                    totals.update(tags)
                    if x<c:
                        left=menu[bisect_left(menu,x)-1]
                        assert w==y[left]-(x-left)*(y[left]-y[c])//(c-left)
                        request=choices(y,menu,x,c,b+D)
                        data=solve(*request)
                        for tag in tags:
                            for field,v in work(*request).items():
                                if field=='largest_width':
                                    effort[tag][field]=max(effort[tag][field],v)
                                else:
                                    effort[tag][field]+=v
                    else:
                        data=solve((0,),((0,0),))
                    for (rule,k),(err,sel) in data.items():
                        field = rule+str(k) if k else rule
                        row[field] = err
                        if k:
                            row[field+'_lists'] = ' '.join(str(i+x) for i in sel)
                        for tag in tags:
                            z = stats[tag,rule,k]
                            if err:
                                missed[tag,rule,k].add((key,x))
                                z['misses']+=1
                                z['max_pence'] = max(z['max_pence'],err)
                            z['additions']+=len(sel)
                    for tol in TOLS:
                        row['need'+str(tol)] = next(k for k in range(LIMIT+1)
                            if row['exact'+str(k) if k else 'menu']<=tol)
                    if writer is None:
                        writer = csv.DictWriter(f,fieldnames=list(row))
                        writer.writeheader()
                    writer.writerow(row)
    assert totals==dict(binding=89052,history=85755,vintage=3297,band=6692,main=198)
    with (OUT/'Work.csv').open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['design','windows',*effort['binding']])
        writer.writeheader()
        for tag in sorted(effort):
            writer.writerow(dict(design=tag,windows=totals[tag],**effort[tag]))
    with (OUT/'Summary.csv').open('w',encoding='utf8',newline='') as f:
        writer = None
        for item in sorted(stats):
            tag,rule,k = item
            z = stats[item]
            row = dict(design=tag,rule=rule,slots=k,windows=totals[tag],
                       misses=z['misses'],starts=len(missed[item]),
                       screens=len({k for k,_ in missed[item]}),
                       max_pence=z['max_pence'],additions=z['additions'])
            if writer is None:
                writer = csv.DictWriter(f,fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
    print('Verified counts by design:',dict(totals))
    print('Cached local instances:',solve.cache_info().currsize)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()

