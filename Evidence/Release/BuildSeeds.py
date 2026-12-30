"""Optional controlled preparation. Arguments: forecast packets, first certificate root,
second certificate root, destination JSON. No identifiers, ranks outside the pools or events exported."""
import sys,json,hashlib,csv,gzip,collections
from pathlib import Path
from itertools import groupby
from cross_cert import B,cert
if not __debug__:raise RuntimeError("enable checks")
origin,first,second,out=map(Path,sys.argv[1:])
def checked(path,digest):
 raw=path.read_bytes()
 assert hashlib.sha256(raw).hexdigest()==digest
 return json.loads(gzip.decompress(raw) if path.suffix=='.gz' else raw)
z=checked(origin/'Y_decision.json.gz',json.loads((origin/'Y_audit.json').read_bytes())['sha'])[0]
u=[a for a,_,_,m in z['upper']['pairs'] for _ in range(m)]
w=z['weights'];n=len(w);k=(n+9)//10
assert k==12223 and n==len(u)==122230 and sorted(u,reverse=True)==u
goal=(sum(sorted(w,reverse=True)[:k])-sum(w[:k])+1)//2
def packets():
 for root,file in [(first,'Ycaps'),(second,'French_new')]:
  for row in csv.DictReader((root/'results'/(file+'.csv')).open(encoding='utf8')):
   cap=int(row['cap']);obj=checked(root/'proof'/row.get('file',f'Y_{cap}.json'),row['sha'])
   if root==first:pk=next(q for q in obj['updates'] if q['name']==row['id_feasible'])
   else:pk=obj['pr']
   yield cap,row['sha'],pk,row['intercept'],row['slope']
seeds=[]
for cap,sha,pk,A,Beta in packets():
 S=set(pk['sel'])
 assert len(S)==k and 0<=min(S)<=max(S)<n
 pairs=[[a,B//2,z,sum(1 for _ in g)] for (a,z),g in groupby((a,int(i in S)) for i,a in enumerate(u))]
 cert(dict(id='feas',n=n,tree=[],z=pk['z'],nu=pk['nu'],pairs=pairs))
 L=set(range(k))
 depart=sorted(k-i for i in L-S);enter=sorted(i-k+1 for i in S-L)
 seeds.append(dict(cap=cap,sha=sha,intercept=A,slope=Beta,cuts=[depart,enter]))
 print(cap,len(enter),max(depart,default=0),max(enter,default=0),flush=True)
# Ordered matching only compares ranks to recorded eligibility limits. Group within their common refinement.
# A free tail has no restricted position. The top 1161 entries there suffice for every query.
extra=json.loads(Path(__file__).with_name("ExtraWitness.json").read_bytes())
L=set(range(k));S=(L-set(extra["leave"]))|set(extra["enter"])
assert len(S)==k and 0<=min(S)<=max(S)<n
pairs=[[a,B//2,z,sum(1 for _ in g)] for (a,z),g in groupby((a,int(i in S)) for i,a in enumerate(u))]
cert(dict(id="add",n=n,tree=[],z=extra["z"],nu=extra["nu"],pairs=pairs))
last=dict(cap=792,cuts=[sorted(k-i for i in L-S),sorted(i-k+1 for i in S-L)])
def compressed(j,a):
 endpoints=sorted({x for v in seeds+[last] for x in v['cuts'][j]})
 prev=0;blocks=[]
 for r in endpoints+[len(a)]:
  group=a[prev:r]
  if r==len(a):group=sorted(group,reverse=True)[:1161]
  blocks.append([r,sorted(collections.Counter(group).items(),reverse=True)])
  prev=r
 return blocks
obj=dict(last=last,goal=goal,profiles=sorted(seeds,key=lambda q:q['cap']),blocks=[compressed(0,[-x for x in reversed(w[:k])]),compressed(1,w[k:])])
out.write_text(json.dumps(obj,separators=(',',':')),encoding='utf8')
print('OK',len(seeds),goal)


