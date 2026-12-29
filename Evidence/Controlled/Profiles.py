"""Construct anonymous count profiles from the locked annual screens. No outcomes."""
from batch import w,groups,paths
import pandas as pd,numpy as np,json
from pathlib import Path
from threadpoolctl import threadpool_limits
from Screening import annual_forecasts,annual_bounds
from concurrent.futures import ThreadPoolExecutor
folder=Path(__file__).resolve().parent/'bench_input'
folder.mkdir(exist_ok=True)
def setup(pair):
 y,g=pair
 stem=w/f'run{y}_{g}_1'
 d=json.loads(stem.with_suffix('.json').read_text())
 j=pd.read_parquet(stem.with_suffix('.parquet'))
 tr,te=map(pd.read_parquet,paths(g,y))
 te=te[te.stamp.dt.year==y].reset_index(drop=True)
 assert set(j.index)==set(te.sid)
 assert 'event' not in te and tr.sid.is_unique
 f=j.reset_index()
 ab=annual_bounds(f,annual_forecasts(tr,te),tr.lead30.sum()/tr.event.sum())
 f['a']=np.where(f.Closed,ab.High,ab.Low)
 f['b']=np.where(f.FloorClosed,ab.High,ab.Low)
 # Rebuild optimal policy value and decision reference separately.
 cfg={a:int(d[b]) for a,b in zip(['k','d','m','g','z','rate'],['k','authority','minimum','greedy','target','rate'])}
 for t,policy in [('a','Reopen'),('b','Floor')]:
  mask=f[policy];r=cfg['g'] if t=='a' else cfg['m']
  assert f.s[mask].sum()>=cfg['z'] and mask.sum()==cfg['k']
  cfg[t+'_obj']=int((f[t]-cfg['rate']*(f.cell>=2))[mask].sum())
  cfg[t+'_mv']=int((mask&(f.cell>=2)).sum())
  assert cfg[t+'_mv']<=r
  a=f.groupby(['cell','s',t]).size().reset_index(name='count').rename(columns={t:'v'})
  a.to_csv(folder/f'{g}{y}_{t}.csv',index=False)
 print(g,y,len(f),cfg,flush=True)
 return f'{g}{y}',cfg
if __name__=='__main__':
 with threadpool_limits(1),ThreadPoolExecutor(max_workers=2) as pool:
  tab=dict(pool.map(setup,[(y,g) for g in groups for y in (2025,2026)]))
 (folder/'spec.json').write_text(json.dumps(tab,indent=2),encoding='utf-8')