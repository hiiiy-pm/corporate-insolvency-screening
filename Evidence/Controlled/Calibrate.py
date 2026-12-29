"""Independent checks on the local research archive. Reads only; exports screen counts. No IDs or row-level traces are written. Python 3.12, pandas, duckdb, numpy, pyarrow.
Usage: python Calibrate.py <prepared_archive> <historical_root> <path_to_Evidence> <new_output_directory>.
The archive consists of the raw DILA index, dated amendments, the author's earlier test panels, evaluation inputs and stored masks. It is not part of the public supplement."""
from pathlib import Path
import sys,json,hashlib
import pandas as pd,numpy as np,duckdb
w,root,e,out=map(Path,sys.argv[1:])
out.mkdir(exist_ok=True,parents=True)
pnl=w/'r3/field/panels_month';mo=w/'r3/work/panels_month'
def fno(i):return next(root.glob(f'{i}_*'))/'data'
paths=[fno(i) for i in range(83,88)]
def find(tag,k):return next(q/f'{tag}_{k}.parquet'for q in (paths[2:]if tag=='event' else paths) if(q/f'{tag}_{k}.parquet').is_file())
book=json.loads((e/'Original/Data/Research_Data.json').read_bytes())['datasets']
def tab(n):return pd.DataFrame(book[n]['records'],columns=book[n]['fields'])
sc=tab('Scope');iss=tab('Issued').set_index(['Date','Policy'])
rec=[]
for v in sc.itertuples():
 if (v.Year,v.Month)>(2024,10):continue
 k=v.Date
 F=pd.read_parquet(find('inputs',k),columns=['sid','cell','stamp'])
 T=pd.read_parquet(find('event',k),columns=['sid','lead','stamp']).set_index('sid').loc[F.sid]
 a=F.cell.to_numpy()<2;d=T.lead.to_numpy()
 assert sum(d>30)==v.Early
 for q in [0,1,7,14]:
  rec.append(dict(day=q,scheduled=int(sum(a&(d>30+q))),outside=int(sum((~a)&(d>30+q)))))
assert len(rec)==640
tot=pd.DataFrame(rec).groupby('day').sum();print(tot);tot.to_csv(out/'LeadFit.csv')
