from pathlib import Path
import json,pandas as pd
here=Path(__file__).resolve().parent
out=[]
for f in sorted(here.glob('run*.json')):
 year,group,rep=f.stem.split('_')
 out.append(dict(year=int(year[-4:]),group=group,rep=int(rep),**json.loads(f.read_text())))
frame=pd.DataFrame(out)
assert len(frame)==36 and frame.groupby(['year','group']).signature.nunique().max()==1
frame.to_csv(here/'Benchmarks.csv',index=False)