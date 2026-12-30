"""Exact quota and support tests from dated integer grade counts. No outcomes."""
from pathlib import Path
import csv,json,collections
from fractions import Fraction as F
import numpy as np
here=Path(__file__).resolve().parent
src=here.parent
def read_csv(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def save(p,rows):
    rows=list(rows)
    with p.open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def records():
    archive=json.loads((src/'Original/Data/Research_Data.json').read_bytes())['datasets']
    def rows(label):
        a=archive[label]
        for v in a['records']:yield dict(zip(a['fields'],v))
    gr=collections.defaultdict(list)
    for r in rows('PrimaryGroups'):
        for term in r['Terms'].split():
            v,n,*_=map(int,term[1:].split('/'))
            gr[r['Date']].append((int(r['Cell']),v,n))
    for label in ('TargetGrades','IntakeScores'):
        for r in rows(label):
            b=int(r['band']);gr[r['Date']].append((b if r['old'] else 3-b,int(r['s']),int(r['Count'])))
    for r in read_csv(src/'Bilateral/IntakeGrades.csv'):
        gr[r['key']].append(tuple(int(r[a]) for a in ('cell','s','count')))
    meta={r['key']:r for r in read_csv(src/'Bilateral/ChannelPaired.csv') if r['share']=='90'}
    assert len(meta)==198 and meta.keys()==gr.keys()
    for key in sorted(meta):
        m=meta[key]; C=collections.Counter()
        for c,v,n in gr[key]:C[c,v]+=n
        data=[(c,v,C[c,v]) for c,v in sorted(C)]
        yield key,m,data
def first(a,b,valid):
    while a<b:
        t=(a+b)//2
        if valid(t):b=t
        else:a=t+1
    return a
def pre(x):return [0]+np.cumsum(x,dtype=np.int64).tolist()
class Prefix:
    def __init__(self,items):
        cell=[np.repeat(np.array([s for c,s,n in items if c==j],dtype='int64'),
                        np.array([n for c,s,n in items if c==j],dtype='int64')) for j in range(4)]
        self.c=cell; self.K=len(cell[0])+len(cell[1]);self.inc=int(cell[0].sum()+cell[1].sum())
        self.maxr=min(self.K,len(cell[2])+len(cell[3]))
        self.pools=[]
        for near,far in ((-cell[1],-cell[0]),(cell[2][::-1],cell[3][::-1])):
            assert (np.diff(near)<=0).all() and (np.diff(far)<=0).all()
            a=np.r_[near,far];ix=np.argsort(-a,kind='stable')[:self.maxr]
            self.pools.append((pre(a[ix]),pre(ix>=len(near)),pre(near),pre(far)))
        self.best=self.gain(self.K,self.peak(self.K))
        assert self.best>=0
    def target(self,pct=50):return (self.best*pct+99)//100
    def gain(self,d,r):
        ans=0
        for allv,nfar,near,far in self.pools:
            if nfar[r]<=d:ans+=allv[r]
            elif r-d<len(near):ans+=far[d]+near[r-d]
            else:return -10**30
        return ans
    def peak(self,d,H=None):
        b=min(self.maxr if H is None else min(H,self.maxr),*(len(p[2])-1+d for p in self.pools))
        return first(0,b,lambda r:self.gain(d,r)>=self.gain(d,r+1))
    def crosses(self,d,H,g):return self.gain(d,self.peak(d,H))>=g
    def moves(self,d,g):
        h=self.peak(d)
        if self.gain(d,h)<g:return self.K+1
        return first(0,h,lambda r:self.gain(d,r)>=g)
    def limits(self,g):
        R=self.moves(self.K,g);D=first(0,R,lambda d:self.crosses(d,self.K,g))
        M=self.moves(D,g)
        assert D<=R<=M<=self.K and (D==0 or not self.crosses(D-1,self.K,g))
        return D,R,M
    def solve(self,D,H,b,g):
        assert self.crosses(D,H,g)
        def ok(d):return self.crosses(d,min(H,d+b),g)
        d=first(D,min(D+max(0,H-D-b),self.K),ok)
        assert ok(d) and (d==D or not ok(d-1))
        return d-D
    def curve(self,D,R,M,g):
        vals=[];h=M
        for d in range(D,R+1):
            h=first(R,h,lambda r:self.gain(d,r)>=g)
            assert self.gain(d,h)>=g and (h==0 or self.gain(d,h-1)<g)
            vals.append(h)
        assert vals[0]==M and vals[-1]==R
        return vals
def hull(y):
    H=[]
    for i in range(len(y)):
        while len(H)>1:
            a,b=H[-2:]
            if (y[b]-y[a])*(i-b)<=(y[i]-y[b])*(b-a):break
            H.pop()
        H.append(i)
    gap=F(0)
    for a,b in zip(H,H[1:]):
        for j in range(a+1,b):
            q=F((b-j)*y[a]+(j-a)*y[b],b-a)
            assert y[j]-1<q<y[j]
            gap=max(gap,y[j]-q)
    return H,gap
def from_chord(y,H,D,b):
    # The first integer d for which the supporting chord meets the revision cap.
    j=first(0,len(H)-1,lambda k:y[H[k]]<=b+D+H[k])
    if j==0:return 0
    a,t=H[j-1:j+1];den=t-a+y[a]-y[t]
    return a+((y[a]-b-D-a)*(t-a)+den-1)//den
def all_screens():
    rows=[];stress=[]
    for key,r,items in records():
        p=Prefix(items);g=p.target();D,R,M=p.limits(g)
        b=int(r['b']);H=int(r['limit'])
        assert (D,M,p.K)==tuple(int(r[k]) for k in ('d','r_fixed','slots'))
        y=p.curve(D,R,M,g); ix,gap=hull(y)
        x=p.solve(D,H,b,g)
        price=next(i for i in ix if y[i]<=D+i+b)
        assert from_chord(y,ix,D,b)==x==int(r['extra']) and y[x]==int(r['r_reselect'])
        checks=sorted({a for i,v in enumerate(y) for a in (v-D-i,v-D-i-1) if a>=0})
        assert all(from_chord(y,ix,D,a)==first(0,R-D,lambda j:y[j]<=D+j+a) for a in checks)
        shared={f'load{j}':int(min(4*(v-D)+(j-4)*i for i,v in enumerate(y))<=4*b) for j in (4,5,6,8,12,16)}
        rows.append(dict(key=key,pop=r['pop'],K=p.K,D=D,R=R,M=M,H=H,b=b,points=len(y),unpriced=len(y)-len(ix),
                         max_gap=str(gap),fixed=int(r['frozen']),direct=x,priced=price,chord=from_chord(y,ix,D,b),
                         checks=len(checks),**shared))
        for t in (25,50,75,100):
            g=p.target(t);d,q,m=p.limits(g);a=p.K//5
            u=p.solve(d,p.K,a,g)
            stress.append(dict(key=key,pop=r['pop'],pct=t,cap=a,D=d,R=q,M=m,fixed=max(m-d-a,0),flex=u,
                               fixed_unit=int(m-d<=a),flex_unit=int(q-d<=a)))
    save(here/'Frontier.csv',rows);save(here/'Strength.csv',stress)
    for name in ('history','vintage'):
        sub=[r for r in rows if r['pop']==name]
        print(name,{k:sum(v[k] for v in sub) for k in ('points','checks','unpriced','fixed','direct','priced','chord','load4','load5','load6','load8','load12','load16')},
              'price misses',sum(v['priced']>v['direct'] for v in sub),'max gap',max(F(v['max_gap']) for v in sub))
if __name__=='__main__':all_screens()
