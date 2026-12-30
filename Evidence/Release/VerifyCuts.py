"""Controlled proof replay from the unlinked original forecast packet.
Run VerifyCuts.py path/to/Y_decision.json.gz receipts.csv [start-index].
Integers throughout, with outward-rounded logarithms. No model or price search is needed.
"""
from pathlib import Path
import csv,gzip,hashlib,json,sys
from itertools import groupby
from fractions import Fraction as F
from cross_cert import cert,B,Q
r=Path(__file__).resolve().parent
obj=json.loads(gzip.decompress((r/'Cuts.json.gz').read_bytes()))
path,dest=map(Path,sys.argv[1:3]);h=path.read_bytes()
assert hashlib.sha256(h).hexdigest()==obj['source']
z=json.loads(gzip.decompress(h))[0];u=[v for v,_,_,n in z['upper']['pairs'] for _ in range(n)]
k=(len(u)+9)//10;w=z['weights'];assert len(w)==len(u)==122230
z2=sum(w[:k])+sum(sorted(w,reverse=True)[:k]);M=1<<50
assert B%M==0 and Q%(B*2)==0
def replay(v):
 p=v['proof'];a,b,tau=(p[j] for j in ('a','b','tau'));sel=set(p['sel'])
 assert 0<a<=b<M and tau>0 and len(sel)==k and 0<=min(sel)<=max(sel)<len(u)
 j=B//M;t=[(x+j-1)//j+tau*int(i<k) for i,x in enumerate(w)]
 costs=[min(b,max(a,x))*j for x in t]
 groups=groupby((x,y,int(i in sel)) for i,(x,y) in enumerate(zip(u,costs)))
 result=cert(dict(p,pairs=[[x,y,f,sum(1 for _ in g)] for (x,y,f),g in groups]))
 bound=result['bound']+sum(max(x-b,0) for x in t)*(Q//M)
 A=k+F(z2*(Q//B)//2-bound,tau*(Q//M));slope=F(b-a,tau)
 assert A==F(v['A']) and slope==F(v['B'])
 return dict(d=v['cap'],source=v['source'],intercept=str(A),slope=str(slope),nodes=result['nodes'],checked=1)
if __name__=='__main__':
 if not __debug__:raise RuntimeError('enable assertions')
 start=int(sys.argv[3]) if len(sys.argv)>3 else 0
 with dest.open('w',newline='',encoding='utf8') as f:
  for num,v in enumerate(obj['cuts'][start:],start):
   z=replay(v)
   if num==start:wr=csv.DictWriter(f,list(z));wr.writeheader()
   wr.writerow(z);f.flush();print(num,z['d'],'verified',flush=True)
