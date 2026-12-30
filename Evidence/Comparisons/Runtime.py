"""Reclassify archived baseline solver measurements. No new runtime measurements."""
from pathlib import Path
import argparse,pandas as pd
root=Path(__file__).resolve().parent
arg=argparse.ArgumentParser()
arg.add_argument('package',nargs='?',type=Path,default=root.parent.parent)
arg.add_argument('--out',type=Path,default=root/'Data')
opt=arg.parse_args();out=opt.out;ev=opt.package.resolve()/'Evidence'
m=pd.read_csv(ev/'Decision/Times.csv',dtype={'key':str})
a=pd.read_csv(out/'Baseline.csv',dtype={'key':str})
assert len(m)==3117 and (m.status=='optimal').all() and m.extra.eq(m.reference).all()
t=m.groupby(['key','method'],as_index=False).elapsed_ns.median().merge(a[['key','pop','keep','amended_gap']],on='key',validate='m:1')
t['ms']=t.elapsed_ns/1e6
rows=[]
for name,r in [('all',t),('history_keep_fits',t[(t['pop']=='history')&(t.keep==0)]),('history_binding',t[(t['pop']=='history')&(t.keep>0)]),('history_amended_gap',t[(t['pop']=='history')&(t.amended_gap>0)])]:
    for group,l in r.groupby('method'):
        rows.append(dict(subset=name,method=group,n=len(l),median_ms=l.ms.median(),p90_ms=l.ms.quantile(.9),max_ms=l.ms.max()))
res=pd.DataFrame(rows)
print(res.round(3).to_string(index=False))
res.to_csv(out/'Runtime.csv',index=False,lineterminator='\n')

