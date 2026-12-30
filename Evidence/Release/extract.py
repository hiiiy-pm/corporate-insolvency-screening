from pathlib import Path
import sys,json,hashlib,pandas as pd
mp,rp,ad=map(Path,sys.argv[1:])
loc=rp/'Evidence'/'Update'
seal=json.loads((loc/'SealMonth.json').read_bytes())['files']
out=[]
for v in pd.read_csv(loc/'MonthlyDecisions.csv').itertuples():
 fname='P%d_%s.parquet'%(v.month,v.group)
 file=mp/fname
 assert hashlib.sha256(file.read_bytes()).hexdigest()==seal[fname]
 z=pd.read_parquet(file,columns=['cell','s','u','Minimum','Greedy'])
 assert len(z)==v.n and (z.cell<2).sum()==v.k and z.index.is_unique
 assert z.Minimum.sum()==v.k and z.Greedy.sum()==v.k
 assert (z.Minimum&(z.cell>=2)).sum()==v.rmin and (z.Greedy&(z.cell>=2)).sum()==v.g
 assert min(z.loc[z.Minimum,'s'].sum(),z.loc[z.Greedy,'s'].sum())>=v.target
 assert z.loc[z.cell==1,'u'].nunique()<=1 and z.loc[z.cell==2,'u'].nunique()<=1
 for (c,s),h in z.groupby(['cell','s']).size().items():out.append(dict(month=v.month,group=v.group,cell=c,score=s,count=h))
pd.DataFrame(out).to_csv(ad/'MonthlyCounts.csv',index=False)
print('verified',len(out),sum(x['count'] for x in out))
