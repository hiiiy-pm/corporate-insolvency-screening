"""Exact single-ceiling stress experiment. Prices and losses in pence.
All costs are relative to the list at zero approvals. No sampled observations.
"""
from pathlib import Path
import csv
from fractions import Fraction as F
from math import gcd

OUT = Path(__file__).resolve().parent/'fibonacci'
GRID = (0, 1, 10, 50, 100, 500, 1000)
def table(name, head, data):
    with (OUT/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(head.split())
        writer.writerows(data)

def hull(xs, y):
    chain = []
    for j in xs:
        while len(chain)>1:
            a,b = chain[-2:]
            if (y[b]-y[a])*(j-b) < (y[j]-y[b])*(b-a):
                break
            chain.pop()
        chain.append(j)
    return chain

def price(i,j,y):
    return F(190*(y[i]-y[j]),j-i)-300

def spans(w,y,h,eps):
    # A list is acceptable exactly on the intersection of half-lines
    # from strict vertices. Zero's list must be supplemented to three.
    for j in range(w+1):
        left,right=F(0),F(1000)
        u = 3 if j==0 else j
        for i in h:
            v = 190*(y[i]-y[j])+eps
            if i<u:
                right=min(right,F(v,u-i)-300)
            elif i>u:
                left=max(left,F(v,u-i)-300)
            elif v<0:
                right=F(-1)
            if right<left:
                break
        if left<=right:
            yield (left,right,j)

def cover(raw,w,step):
    # Cover from the lowest allowance. A free prefix or suffix takes priority.
    spans=[]
    for l,r,j in raw:
        if step:
            l,r = -((-l)//step), r//step
        if l<=r:
            spans.append((l,r,j))
    edge=0
    chosen=[]
    while True:
        options = [(i in (0,w),r,i) for l,r,i in spans if l<=edge<=r and (step or r>edge)]
        free,right,j=max(options)
        if not free:
            chosen.append(j)
        if right>=(1000//step if step else 1000):
            return chosen
        edge=right+int(bool(step))

def main():
    OUT.mkdir(exist_ok=True)
    fib=[0,1]
    for _ in range(31):
        fib.append(sum(fib[-2:]))
    runs,anchors,sensitivity=[],[],[]
    for k in range(4,15):
        w,m=fib[2*k+1],fib[2*k+3]
        K=2*w+m
        g=(10*(w+m-3)+8)//9
        b=9*g//10
        assert w+m<=g<=K and b==w+m-3 and gcd(w,m)==1
        y=[w+m-m*j//w for j in range(w+1)]
        assert y[0]>b and y[1]-1==b
        assert hull(range(w+1),y)==[0,w]
        h=hull(range(1,w+1),y)
        assert h==fib[1:2*k+2:2]
        ties=[price(i,j,y) for i,j in zip(h,h[1:])]
        assert 1000>ties[0] and ties[-1]>0
        assert all(ties[i]-ties[i+1]==F(190,fib[2*i+2]*fib[2*i+4]) for i in range(k-1))
        for j,u in enumerate(h):
            anchors.append((k,j,u,y[u],ties[j] if j<k else 0,ties[j-1] if j else 1000, int(u<w)))
        for step in GRID:
            ids=h if step==0 else sorted({min(h,key=lambda j:(300+p)*j+190*y[j]) for p in range(0,1001,step)})
            runs.append((k,w,m,K,10*K,g,b,step,len(ids)-1,' '.join(map(str,ids[:-1]))))
        if k<=9:
            for eps in GRID:
                raw=list(spans(w,y,h,eps))
                for step in GRID:
                    chosen=cover(raw,w,step)
                    if eps==step==0:
                        assert sorted(chosen)==h[:-1]
                    sensitivity.append((k,step,eps,len(chosen),' '.join(map(str,chosen))))
    table('Scales','k width drop slots firms greedy b step_pence earliest additions',runs)
    table('Vertices','k index cap turnover low_pence high_pence new',anchors)
    table('Tolerance','k step_pence tolerance_pence count chosen',sensitivity)
    print('Fibonacci stress tests:',len(runs),len(anchors),len(sensitivity))

if __name__=='__main__':
    main()
