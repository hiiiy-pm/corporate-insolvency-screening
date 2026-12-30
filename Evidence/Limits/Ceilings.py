"""Two places, continuous allowances, a revision limit and an approval ceiling.

All costs are in pence, indexed by t = 300 + allowance in [300,1300].
List indices in the output are absolute. Local computation translates x and
y[x] to zero. Worst losses refer to one release decision at a time.
"""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import csv

from Precision import read, choices
from Slots import graph

OUT = Path(__file__).resolve().parent / 'ceilings'
RULES = ('filtered', 'greedy', 'ends', 'prices', 'best', 'exact')


def chain(lines):
    """Strict lower chain in increasing budget order, retaining the cheapest tie."""
    stack = []
    for i, h in sorted(lines):
        if stack and stack[-1][0] == i:
            continue
        while len(stack) > 1:
            a, b = stack[-2]
            c, d = stack[-1]
            if (b-d)*(i-c) > (d-h)*(c-a):
                break
            stack.pop()
        stack.append((i,h))
    return stack


def knots(hull):
    """Interior breakpoints of the lower envelope."""
    for (i,u),(j,v) in zip(hull,hull[1:]):
        p = 190*(u-v)
        if 300*(j-i) < p < 1300*(j-i):
            yield Q(p,j-i)


@lru_cache(4096)
def active(y):
    h = chain(enumerate(y))
    return tuple(i for k,(i,v) in enumerate(h)
        if (not k or 190*(h[k-1][1]-v) > 300*(i-h[k-1][0]))
        and (k+1 == len(h) or 190*(v-h[k+1][1]) < 1300*(h[k+1][0]-i)))


def bottleneck(y, held, vertices):
    """Two paid nodes at most, with a path allowed to start on a paid line.

    The free menu can be empty when neither support endpoint is feasible.
    The source, sink and crossing weights are the ones in Slots.graph.
    """
    lines, start, end, arcs = graph(y,held,vertices)
    dp = {}
    best = None
    for k,line in enumerate(lines):
        paid = () if line in held else (line[0],)
        label = dp[line] = {len(paid):(start[line],paid)}
        for prior in lines[:k]:
            if (prior,line) not in arcs:
                continue
            for budget,(loss,idx) in dp[prior].items():
                cost = budget+len(paid)
                candidate = max(loss,arcs[prior,line]), paid+idx
                if cost<=2 and (cost not in label or candidate<label[cost]):
                    label[cost] = candidate
        for n,(loss,idx) in label.items():
            val = max(loss,end[line]),n,idx
            if best is None or val<best:
                best = val
    return best[0],best[2]


def score(selected, reference):
    """Check both endpoints and every switch of the selected lines."""
    h = chain(selected)
    result = 0
    for t in (300,1300,*knots(h)):
        a,b = t.numerator, t.denominator
        gap = min(a*i+190*b*u for i,u in h)-min(a*i+190*b*u for i,u in reference)
        if gap > b*result:
            result = Q(gap,b)
    return result


def gate(y, held, target, loss, plan):
    """Try exclusion and small price witnesses, without the optimal pair.

    A positive loss can be certified by proving that every chosen paid
    line is mandatory under this tolerance. Alternatively a strict improvement
    must cover the finite tested prices at errors strictly below the loss.
    For each paid line the prices it covers are consecutive. A greedy scan
    produces three incompatible prices if two paid lines cannot suffice.
    """
    if not loss:
        return 'zero', ()
    all_lines = set(enumerate(y)) | set(held)
    selected = {(i,y[i]) for i in plan}
    if len(plan)==2 and all(score(all_lines-{l},target)>loss for l in selected):
        return 'forced', ()
    points = {300,1300,*knots(target),*knots(chain(selected|set(held)))}
    for l in selected:
        points.update(knots(chain(all_lines-{l})))
    witnesses = []
    used = set()
    for t in sorted(points):
        a,b = t.numerator,t.denominator
        threshold = min(a*i+190*b*h for i,h in target)+loss*b
        cover = {line for line in all_lines if a*line[0]+190*b*line[1]<threshold}
        if cover.intersection(held) or cover.intersection(used):
            continue
        witnesses.append(t-300)
        used.update(cover)
        if len(witnesses)==3:
            return 'triple',tuple(witnesses)
    return 'path', ()


def strict_cover(y,held,target,e):
    """Full strict test. Endpoints are open before restricting to [300,1300].

    A sentinel of 1301 means that 1300 itself is covered. At an uncovered
    price exhaust a free interval first. If none applies, charge the
    farthest-reaching paid interval containing this price and record a
    witness. No line containing that witness can cover the next one.
    """
    spans = []
    for i,u in sorted(set(enumerate(y))|set(held)):
        lo,hi = 299,1301
        for j,v in target:
            rhs = Q(e)+190*(v-u)
            if i==j and rhs<=0:
                hi=299
                break
            if i<j:
                lo = max(lo,rhs/(i-j))
            elif i>j:
                hi = min(hi,rhs/(i-j))
        if hi>lo:
            spans.append((lo,hi,(i,u) in held,i))
    p = 300
    witnesses,plan = [],[]
    while p<=1300:
        free,r,neg = max((f,b,-i) for a,b,f,i in spans if a<p<b)
        if not free:
            witnesses.append(p-300)
            plan.append(-neg)
            if len(witnesses)==3:
                return 'dual',tuple(witnesses),()
        p = r
    return 'improve',(),tuple(sorted(plan))


@lru_cache(8192)
def solve(y,held):
    paid = tuple(i for i,h in enumerate(y) if (i,h) not in held)
    strict = active(y)
    target = tuple((i,y[i]) for i in strict)
    need = tuple(i for i in strict if i in paid)

    @lru_cache(None)
    def risk(plan):
        return score(held+tuple((i,y[i]) for i in plan),target)

    def choose(idx):
        sel = tuple(sorted(set(idx).intersection(paid)))
        return risk(sel),sel

    ans = dict(filtered=choose(need[:2]), ends=choose([0,len(y)-1]),
               prices=choose([strict[0],strict[-1]]))
    seed = ()
    for k in range(2):
        if (held or seed) and risk(seed)==0:
            break
        seed = min((tuple(sorted(seed+(i,))) for i in paid if i not in seed),
                   key=lambda p:(risk(p),p))
    ans['greedy'] = risk(seed),seed
    ans['best'] = min(ans.values(),key=lambda x:(x[0],len(x[1]),x[1]))
    stage, proof = gate(y,held,target,*ans['best'])
    refine,trial = stage,ans['best']
    trace = [trial]
    if stage=='path':
        while True:
            decision, proof, plan = strict_cover(y,held,target,trace[-1][0])
            if decision=='dual':
                break
            trace.append((risk(plan),plan))
            assert trace[-1][0]<trace[-2][0]
            if trace[-1][0]==0:
                break
        refine = 'dual' if len(trace)==1 else 'improve'
        trial = trace[min(len(trace)-1,1)]
    # Ex post audit only. No optimum or exact-policy feedback enters the gate.
    ans['exact'] = (0,need) if len(need)<=2 else bottleneck(y,held,strict)
    assert ans['best'][0]>=ans['exact'][0]==risk(ans['exact'][1])
    assert (refine=='improve')==(ans['exact'][0]<ans['best'][0])
    assert trial[0]>=trace[-1][0]==ans['exact'][0]
    return len(need),ans,stage,proof,refine,trial,trace


def plan(y,P,x,U,u,lo,hi):
    """Skip bulk solves when the free lines and at most one addition suffice.

    lo,hi optimize the minimum and maximum prices, breaking ties towards
    the interior price range. An uncut edge contributes no paid vertex.
    """
    a = bisect_left(P,x)
    c = bisect_right(P,U)
    def edge(i,j):
        return {i+s for s in active(tuple(y[t]-y[i] for t in range(i,j+1)))}
    cand = edge(x,U) if a==c else edge(x,P[a])|edge(P[c-1],U)
    free = set(P[a:c])
    if a and y[P[a-1]]==y[x]:
        free.add(x)
    addon = tuple(sorted(j-x for j in cand-free))
    if not addon or (len(addon)==1 and x+addon[0] in (x,U)):
        def sel(seq):
            return tuple(sorted(j-x for j in set(seq)-free))
        ans = {rule:(0,addon) for rule in RULES}
        ans['ends'] = 0,sel((x,U))
        ans['prices'] = 0,sel((lo,hi))
        assert set(addon).issubset(ans['prices'][1])
        return len(addon),ans,'zero',(),'zero',ans['best'],[ans['best']]
    val = solve(*choices(y,P,x,U,u))
    assert len(addon)==val[0] and addon[:2]==val[1]['filtered'][1]
    return val


def cases(k,r,y,P):
    D,B,X,H = (int(r[j]) for j in ('D','b','exact','H'))
    def window(design,x,last,b):
        lo = hi = x
        for U in range(x,last+1):
            if 300*(U-lo)<190*(y[lo]-y[U]):
                lo = U
            if 1300*(U-hi)<=190*(y[hi]-y[U]):
                hi = U
            n,ans,stage,proof,refine,trial,trace = plan(y,P,x,U,b+D,lo,hi)
            row = dict(design=design,pop=r['pop'],key=k,b=b,x=x,U=U,need=n,
                       band=int(85*(H-D)//100<=b<=95*(H-D)//100))
            for rule in RULES:
                v,sel = ans[rule]
                row[rule] = v
                row[rule+'_lists'] = ' '.join(str(i+x) for i in sel)
            row.update(stage=stage,proof=' '.join(str(p) for p in proof),refine=refine,
                       trial=trial[0],trial_lists=' '.join(str(i+x) for i in trial[1]),
                       updates=len(trace)-1)
            yield row
    yield from window('main',X,len(y)-1,B)
    for a,c in zip(P,P[1:]):
        for x in range(a+1,c):
            b = y[x]-D-x
            assert b>=0
            yield from window('inside',x,c-1,b)


def main():
    OUT.mkdir(exist_ok=True)
    # A small instance under the probability construction of S49.
    w,m,G = 16,39,55
    x,U,b = 2,9,9*G//10
    y = tuple(w+m-m*i//w for i in range(w+1))
    args = choices(y,[0,w],x,U,b)
    n,ans,stage,proof,refine,trial,trace = solve(*args)
    with (OUT/'Sequence.csv').open('w',encoding='utf8',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['w','m','G','x','U','b','step','lists','max_pence','proof'])
        for idx,(val,plan) in enumerate(trace):
            witness = ' '.join(map(str,proof)) if idx==len(trace)-1 else ''
            writer.writerow([w,m,G,x,U,b,idx,' '.join(str(i+x) for i in plan),val,witness])
    data = {r['key']:r for r in read('Cases')}
    curves,menus = defaultdict(list),defaultdict(list)
    for r in read('Curves'):
        k = r['key']
        i = int(r['j'])
        assert i==len(curves[k])
        curves[k].append(int(r['moves']))
        if int(r['supported']):
            menus[k].append(i)
    counts = defaultdict(Counter)
    groups = defaultdict(set)
    wins = defaultdict(set)
    tests = Counter()
    with (OUT/'Plans.csv').open('w',encoding='utf8',newline='') as f:
        writer = None
        for k,r in data.items():
            for row in cases(k,r,curves[k],menus[k]):
                if writer is None:
                    writer = csv.DictWriter(f,fieldnames=list(row))
                    writer.writeheader()
                writer.writerow(row)
                d = row['design']
                tests[d]+=1
                tags = ['all',r['pop']]
                if row['band']:
                    tags.append('band')
                if r['pop']=='history':
                    tags.append('later' if r['date']>'2022-04-30' else 'earlier')
                if row['need']>2:
                    tags.append('over')
                for tag in tags:
                    a = counts[d,tag]
                    groups[d,tag].add(k)
                    a['windows']+=1
                    a[row['stage']]+=1
                    if row['refine']!=row['stage']:
                        a[row['refine']]+=1
                    if row['trial']>row['exact']:
                        a['trial_gap']+=1
                        a['trial_max']=max(a['trial_max'],row['trial']-row['exact'])
                    for name in RULES:
                        v = row[name]
                        if v:
                            a[name+'_positive']+=1
                            a[name+'_max'] = max(a[name+'_max'],v)
                        if v>row['exact']:
                            gap = v-row['exact']
                            a[name+'_gap']+=1
                            a[name+'_max_gap']=max(a[name+'_max_gap'],gap)
                            wins[d,tag,name].add(k)
                            if not row['exact']:
                                a[name+'_zero_opt']+=1
                    if min(row['filtered'],row['greedy'])>row['exact']:
                        a['both']+=1
    assert tests==dict(main=59004,inside=93736)
    with (OUT/'Summary.csv').open('w',encoding='utf8',newline='') as f:
        writer = None
        for d,t in sorted(counts):
            a = counts[d,t]
            for name in RULES:
                row = dict(design=d,stratum=t,rule=name,windows=a['windows'],
                           screens=len(groups[d,t]),positive=a[name+'_positive'],
                           max_pence=a[name+'_max'],worse=a[name+'_gap'],
                           gap_screens=len(wins[d,t,name]),max_gap_pence=a[name+'_max_gap'],
                           solved_at_zero=a[name+'_zero_opt'],both=a['both'],
                           zero=a['zero'],forced=a['forced'],triple=a['triple'],path=a['path'],
                           dual=a['dual'],improve=a['improve'],
                           trial_gap=a['trial_gap'],trial_max_pence=a['trial_max'])
                if writer is None:
                    writer = csv.DictWriter(f,fieldnames=list(row))
                    writer.writeheader()
                writer.writerow(row)
                if t=='all':
                    print(row)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()
