"""Independent verification of fixed-size reserves for continuous prices.

No imports from the experiments. Extract the lower envelopes of the selected
lines. Reject every improvement by interval reachability at a rational
predecessor of the claimed optimum. Check the constructed cases by enumeration.
"""
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations
from math import gcd
from pathlib import Path

E = Path(__file__).resolve().parent/'Evidence'
S = E/'Limits'/'slots'
T = E/'Release'/'tables'
RULES = ['geometry','greedy','exact','spacing','adjacent']
TOL = [0,1,10,25,50,100,190]


def read(folder,name):
    with (folder/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)


def chain(y,strict):
    stack=[]
    for i in range(len(y)):
        while len(stack)>1:
            a,b=stack[-2:]
            diff=(y[a]-y[b])*(i-b)-(y[b]-y[i])*(b-a)
            if diff>0 or (diff==0 and not strict):
                break
            stack.pop()
        stack.append(i)
    return stack


def gap(y,menu,paid):
    """Compute endpoint errors on each piece of the selected lower envelope."""
    lines=sorted(menu+tuple((i,y[i]) for i in paid),key=lambda v:(-v[0],v[1]))
    active=[]
    for i,v in lines:
        if active and i==active[-1][1]:
            continue
        while active:
            z,j,h=active[-1]
            at=Q(190*(v-h),j-i)
            if at>z:
                break
            active.pop()
        if active and at>=1300:
            continue
        active.append((at if active else Q(300),i,v))
    active.append((Q(1300),active[-1][1],active[-1][2]))
    worst=0
    for t,i,v in active:
        a,b=t.numerator,190*t.denominator
        g=a*i+b*v-min(a*j+b*h for j,h in enumerate(y))
        worst=max(worst,Q(g,t.denominator))
    return worst


def need(y,menu,e):
    """Minimum fee to bridge [300,1300] by closed admissible intervals."""
    g,d=e.numerator,e.denominator
    spans=[]
    for i,u in set(menu)|set(enumerate(y)):
        lo,ln,hi,hn=300,1,1300,1
        for j,h in enumerate(y):
            b=(h-u)*190*d+g
            a=(i-j)*d
            if a>0 and b*hn<hi*a:
                hi,hn=b,a
            elif a<0 and -b*ln>-lo*a:
                lo,ln=-b,-a
            elif a==0 and b<0:
                break
            if hi*ln<lo*hn:
                break
        else:
            spans.append((Q(hi,hn),Q(lo,ln),int((i,u) not in menu)))
    # A transition reaches the right endpoint from anywhere in the interval.
    opts={300:0}
    for r,l,w in sorted(spans):
        c=min((p for t,p in opts.items() if t>=l),default=len(y)+1)
        opts[r]=min(opts.get(r,len(y)+1),c+w)
    return opts[1300]


@lru_cache(None)
def audit(y,menu,report):
    c=len(y)-1
    v=chain(y,True)
    labels=dict(report)
    access={i for i,w in menu if w==y[i]}
    loss=lambda plan:gap(y,menu,plan)
    assert (loss(()),())==labels['menu']
    base=()
    bound=labels['menu'][0]
    for k in range(1,5):
        if 'exact'+str(k) not in labels:
            break
        if loss(base):
            candidates=[tuple(sorted(base+(i,))) for i in range(c)
                        if i not in access and i not in base]
            base=min(candidates,key=lambda plan:(loss(plan),plan))
        prescribed=dict(adjacent=range(min(c,k)),geometry=v[:k],
                        spacing=[c*j//k for j in range(k)],greedy=base)
        target,solution=labels['exact'+str(k)]
        assert target<=bound
        bound=target
        if target:
            # Errors occur at endpoints or line crossings, so reduced
            # denominators are <= c. Every strictly smaller error is tested.
            smaller=target-Q(1,c*target.denominator)
            assert need(y,menu,smaller)>k
        assert need(y,menu,target)==len(solution)
        for rule in RULES:
            value,sel=labels[rule+str(k)]
            assert len(sel)<=k and len(set(sel))==len(sel)
            assert all(0<=i<c and i not in access for i in sel)
            if rule in prescribed:
                assert sel==tuple(sorted(set(prescribed[rule])-access))
            assert value==loss(sel)>=target


def examples():
    z=defaultdict(dict)
    for r in read(S,'Examples'):
        p=tuple(int(r[k]) for k in ('w','m','x','b','G','K','n'))
        j=r['rule']+(r['slots'] if int(r['slots']) else '')
        assert j not in z[p]
        z[p][j]=Q(r['max_pence']),tuple(int(i)-p[2] for i in r['lists'].split())
    assert len(z)==2
    for (w,m,x,b,G,K,n),report in z.items():
        assert gcd(w,m)==1 and w+m<=G<=K and 9*G//10==b and K==2*w+m and n==10*K
        # S44 weight rescaling and the count needed at each budget.
        scale=Q(12*K,100)/(20*K+G-Q(K-G,2)+w+m)
        assert 0<scale*(3+Q(m,w))<1
        y=tuple(next(r for r in range(w+m+1)
                     if r*w+min(j,r)*m>=(w+m)*w) for j in range(w+1))
        assert chain(y,False)==[0,w] and x==next(i for i,r in enumerate(y) if r-i<=b)
        z0=y[x:]
        menu=((y[0]-b-x,y[0]),(w-x,y[-1]))
        audit(z0,menu,tuple(report.items()))
        results=[]
        for k in (1,2):
            ans=report['exact'+str(k)]
            all_sets=[(gap(z0,menu,t),t) for t in combinations(range(w-x),k)]
            assert min(all_sets)==ans and sum(v==ans[0] for v,t in all_sets)==1
            results.append(ans[1])
        if w==40:
            assert not set(results[0]) & set(results[1])


def designs(y,menu,case):
    D,H,B=[int(case[j]) for j in ('D','H','b')]
    threshold=[j+D-h for j,h in enumerate(y)]
    for b in range(max(-threshold[0],B+1)-1,-1,-1):
        x=bisect_left(threshold,-b)
        if b!=B and x==0:
            continue
        c=menu[bisect_left(menu,x)]
        tags=['binding',case['pop']] if x else []
        if x and 85*(H-D)//100<=b<=95*(H-D)//100:
            tags.append('band')
        if b==B:
            tags.append('main')
        yield x,c,b,tags


def main():
    examples()
    ys=defaultdict(list)
    for r in read(T,'Curves'):
        ys[r['key']].append(int(r['moves']))
    cases={r['key']:r for r in read(T,'Cases')}
    expect={}
    menus={}
    for key,case in cases.items():
        menus[key]=chain(ys[key],False)
        for x,c,b,tags in designs(ys[key],menus[key],case):
            expect[key,b]=x,c,tags
    effort=defaultdict(Counter)
    counts=defaultdict(Counter)
    hits=defaultdict(set)
    for row in read(S,'Plans'):
        key,b=row['key'],int(row['b'])
        x,c,tags=expect.pop((key,b))
        assert (int(row['x']),int(row['c']))==(x,c)
        assert row['pop']==cases[key]['pop']
        for field in ('binding','main','band'):
            assert int(row[field])==int(field in tags)
        y=ys[key]
        for tag in tags:
            effort[tag]['windows']+=1
        if x==c:
            part,menu=(0,),((0,0),)
        else:
            u=b+int(cases[key]['D'])
            part=tuple(v-y[x] for v in y[x:c+1])
            # Start from every executable free line and remove those beaten
            # in both coordinates by another free alternative.
            options=set()
            for j in menus[key]:
                if j>c:
                    break
                t=max(j,y[j]-u)
                if t<=c:
                    options.add((t-x,y[j]-y[x]))
            frontier=[]
            for p in sorted(options):
                if not frontier or p[1]<frontier[-1][1]:
                    frontier.append(p)
            menu=tuple(frontier)
            a=menus[key][bisect_left(menus[key],x)-1]
            assert (y[x]-1)*(c-a)<(c-x)*y[a]+(x-a)*y[c]<=y[x]*(c-a)
            h=y[a]-u
            lines=set(enumerate(part))
            if h<=c:
                lines.add((h-x,y[a]-y[x]))
            crossings=0
            for (i,s),(j,t) in combinations(lines,2):
                # Crossing occurs iff relative order flips or ties at an endpoint.
                crossings+=int((300*(i-j)+190*(s-t))*(1300*(i-j)+190*(s-t))<=0)
            v=chain(part,True)
            for tag in tags:
                z=effort[tag]
                z.update(edges=1,ratios2=c-x,ratios4=sum(c-x-i for i in v[:3]),
                         nodes=len(lines),pairs=len(lines)*(len(lines)-1)//2,
                         crossings=crossings,crossing_values=len(v)*crossings)
                z['largest_width']=max(z['largest_width'],c-x)
        data=[]
        for k in range(5):
            for rule in RULES if k else ['menu']:
                f=rule+str(k) if k else rule
                loss=Q(row[f]) if row[f]!='0' else Q(0)
                plan=tuple(int(j)-x for j in row.get(f+'_lists','').split())
                data.append((f,(loss,plan)))
                for tag in tags:
                    h=tag,rule,k
                    z=counts[h]
                    z['windows']+=1
                    z['additions']+=len(plan)
                    if loss:
                        z['misses']+=1
                        z['max_pence']=max(z['max_pence'],loss)
                        hits[h].add((key,x))
        audit(part,menu,tuple(data))
        values=dict(data)
        for tol in TOL:
            n=next(k for k in range(5) if values['exact'+str(k) if k else 'menu'][0]<=tol)
            assert n==int(row['need'+str(tol)])
        for k in '1234':
            assert values['geometry'+k][0]==values['greedy'+k][0]==values['exact'+k][0]
    assert not expect
    for r in read(S,'Summary'):
        h=r['design'],r['rule'],int(r['slots'])
        z=counts.pop(h)
        z['starts']=len(hits[h])
        z['screens']=len({q for q,x in hits[h]})
        for field in ['starts','windows','misses','screens','max_pence','additions']:
            assert Q(r[field])==z[field]
    assert not counts
    work=list(read(S,'Work'))
    assert len(work)==len(effort)
    for row in work:
        z=effort[row['design']]
        for f,v in z.items():
            assert int(row[f])==v,(f,z,row)
    print('Fixed reserves passed. Verified pointwise minimax equality on grouped curves.')
    print('Both constructed nonnested or suboptimal choices checked by exhaustive search.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()

