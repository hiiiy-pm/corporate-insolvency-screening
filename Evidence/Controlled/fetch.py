from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests,sys,time,tarfile,hashlib,threading
W=Path(__file__).resolve().parent
d=W/'raw';d.mkdir(exist_ok=True)
url='https://echanges.dila.gouv.fr/OPENDATA/BODACC/FluxAnneeCourante/'
local=threading.local()
def download(name):
 dst=d/name
 if not dst.exists() and (W/name).exists():dst.write_bytes((W/name).read_bytes())
 try:
  if not dst.exists():
   if not hasattr(local,'s'):local.s=requests.Session()
   time.sleep(.27)
   r=local.s.get(url+name,timeout=(20,56))
   r.raise_for_status()
   if len(r.content)<300:raise ValueError('tiny')
   dst.write_bytes(r.content)
  with tarfile.open(dst,'r:*') as tf: assert tf.next()
  print('ok',name,dst.stat().st_size,hashlib.sha256(dst.read_bytes()).hexdigest(),flush=True)
  return True
 except Exception as e:
  print('failed',name,str(e)[:110],flush=True)
  return False
jobs=[f'{typ}2026{i:04d}.taz' for i in range(70,195) for typ in ('RCS-A_BXA','RCS-B_BXB')]+[f'PCL_BXA2026{i:04d}.taz' for i in range(239,250)]
for j in range(3):
 with ThreadPoolExecutor(5) as pool:jobs=[k for k,ok in zip(jobs,pool.map(download,jobs)) if not ok]
 if not jobs:break
print('Missing',jobs,flush=True)