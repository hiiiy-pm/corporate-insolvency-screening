"""Post hoc grid extrema. These counts are sensitivity checks, not recommended operating settings."""
import sys
from collections import Counter
from pathlib import Path
from fractions import Fraction
import pandas as pd
p=Path(sys.argv[2])
z=pd.read_csv(p/'Capacity.csv',dtype={'key':str})
ans=[]
for (tag,beta),f in z.groupby(['pop','pct']):
 edges=Counter(q for x in f.itertuples() for q in range(x.exact,x.amended))
 m=max(edges.values(),default=0)
 assert sum(edges.values())==f.gap.sum()
 s=int(f.amended.sum())
 ans.append(dict(pop=tag,pct=beta,extra=s,best=int(f.exact.sum()),delta=int(f.gap.sum()),pct_saved=float(100*Fraction(int(f.gap.sum()),s)) if s else None,affected=int((f.gap>0).sum()),most_changed_one_q=m,q_if_positive=' '.join(str(t) for t in sorted(edges) if edges[t]==m)))
r=pd.DataFrame(ans);r.to_csv(p/'GridMax.csv',index=False)
h=r[r['pop']=='history']
for c in ['delta','pct_saved','affected','most_changed_one_q']:
 print(c,h[h[c]==h[c].max()].to_string(index=False)[:430])
print('90%',h[h.pct==90].to_string(index=False))
