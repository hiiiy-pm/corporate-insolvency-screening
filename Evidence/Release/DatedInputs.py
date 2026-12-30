"""Optional controlled population extract. Usage: python DatedInputs.py folder output_directory"""
from pathlib import Path
import sys,json,pandas as pd,hashlib
root=Path(__file__).resolve().parent
lock=json.loads((root.parent/'Extension/Lock.json').read_bytes())['files']
folder,out=map(Path,sys.argv[1:])
a=[];b=[]
for code in ('A','O'):
 for f in sorted(folder.glob('P'+code+'_*.parquet')):
  name='L'+f.stem[1:]+'.json'
  v=json.loads((folder/name).read_bytes())
  for fn in (f.name,name):assert hashlib.sha256((folder/fn).read_bytes()).hexdigest()==lock[fn]
  frame=pd.read_parquet(f)
  assert len(frame)==v['n'] and frame.Minimum.sum()==v['k'] and frame.index.is_unique
  if 's' not in frame:
   assert v['n']==v['k']==1 and v['forced']
   frame['s']=0;frame['cell']=1
  key=f.stem[1:]
  for (cell,s),h in frame.groupby(['cell','s']).size().items():
   a.append(dict(key=key,cell=cell,score=s,count=h))
  b.append(dict(key=key,date='2026-04-26' if code=='A' else '2026-10-12',n=v['n'],K=v['k'],M=v['rmin'],D=v['d'],H=v['g'],target=v.get('target',0)))
assert len(b)==12
pd.DataFrame(a).to_csv(out/'AdjacentCounts.csv',index=False)
pd.DataFrame(b).to_csv(out/'Adjacent.csv',index=False)
print(pd.DataFrame(b).groupby('date')[['n','K','M']].sum())
