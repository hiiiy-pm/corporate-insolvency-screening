"""Combine the original and targeted global support inequalities with constructive upper bounds."""
import json,gzip,csv
from fractions import Fraction as F
from pathlib import Path
import pandas as pd
from math import ceil
root=Path(__file__).resolve().parent;tab=root/'tables'
proofs=json.loads(gzip.decompress((root/'Cuts.json.gz').read_bytes()))['cuts']
prior=[v for v in proofs if v['source']=='prior']
extra=[v for v in proofs if v['source']=='new']
with (root/'Receipts.csv').open() as fh:
 receipts=list(csv.DictReader(fh))
assert len(receipts)==len(proofs)
for u,p in zip(sorted(receipts,key=lambda x:int(x['d'])),sorted(proofs,key=lambda x:x['cap'])):
 assert u['source']==p['source'] and int(u['d'])==p['cap'] and u['checked']=='1'
 assert F(u['intercept'])==F(p['A']) and F(u['slope'])==F(p['B'])
y=pd.read_csv(tab/'Young.csv')
assert len(prior)==42 and len(extra)==20 and sorted(v['cap'] for v in extra)==list(y.d[y.closed==0])
def bound(v,d):return F(v['A'])-d*F(v['B'])
ans=[];times=[]
for row in y.itertuples():
 d=row.d
 assert max([1010]+[ceil(bound(v,d)) for v in prior])==row.lower
 winner=max(proofs,key=lambda v:bound(v,d))
 lo=max(1010,ceil(bound(winner,d)));hi=row.after
 if hi>lo:
  from Young import gain,packet,goal
  assert d==packet["last"]["cap"] and gain(packet["last"],lo,d)>=goal
  hi=lo
 assert hi==lo,(d,hi,lo)
 ans.append(dict(d=d,old_lower=row.lower,old_upper=row.before,new_lower=lo,new_upper=hi,cut=winner['cap'],seed=(row.witness if hi==row.after else d),slack=str(row.slack)))
f=pd.DataFrame(ans)
f.drop(columns='slack').to_csv(tab/'Certified.csv',index=False)
v=f.new_lower
assert v.is_monotonic_decreasing
# Evaluate realized vertical distances using all tied solutions on the integer lower hull.
P=[]
for j in range(len(f)):
 while len(P)>1:
  a,b=P[-2:]
  if (v[b]-v[a])*(j-b)<=(v[j]-v[b])*(b-a):break
  P.pop()
 P.append(j)
gap=F(0)
for a,c in zip(P,P[1:]):
 for i in range(a+1,c):
  chord=F(int(v[a])*(c-i)+int(v[c])*(i-a),c-a)
  assert ceil(chord)==v[i]
  gap=max(gap,int(v[i])-chord)
print('all caps proved. supported, largest gap',len(P),float(gap))
rows=[]
for b in range(394):
 i=next(j for j,r in enumerate(v) if r-j-768<=b)
 a=min(max(j,int(v[j])-768-b) for j in P)
 rows.append(dict(b=b,exact=i,amended=a,excess=a-i,total=768+i))
z=pd.DataFrame(rows);z.to_csv(tab/'Resolved.csv',index=False)
print('Y',sum(z.excess>0),z.excess.max(),z.excess.sum(),z[z.excess==z.excess.max()].head(2).to_dict('records'))
print('sensitivity',z.iloc[[100,221,300]].to_string(index=False))
for cut in extra:times.append(dict(d=cut['cap'],calls=cut['terms'],seconds=cut['seconds'],nodes=len(cut['proof']['tree'])))
t=pd.DataFrame(times);t.to_csv(tab/'Refinement.csv',index=False)
print(t[['seconds','calls']].agg(['min','median','max','sum']))
print('time-limited checks at the targeted caps')
limited=[]
for sec in (10,15,20,25):
 ok={q['d'] for q in times if q['seconds']<=sec}
 used=prior+[e for e in extra if e['cap'] in ok]
 lower=[max([1010]+[ceil(bound(v,d)) for v in used]) for d in f.d]
 upper=y.after.copy()
 if 792 in ok:upper.loc[y.d==792]=f.new_upper.loc[y.d==792]
 limited.append(dict(seconds=sec,completed=len(ok),closed=sum(lower==upper),ambiguous=sum(upper-lower)))
pd.DataFrame(limited).to_csv(tab/'Stop.csv',index=False)
print(limited)


