from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys,os,time,json,subprocess,hashlib
w=Path(__file__).resolve().parent
b=w.parent
root=w/'panels'
def R(i):return root/str(i)
groups={'Seasoned':(85,'S'),'Recent':(86,'R'),'Legacy':(85,'B'),'Second':(86,'Q'),'Third':(87,'T3'),'Frequent':(87,'F4')}
def paths(g,year):
 i,k=groups[g];tr=R(i)/'data'/f'train{g}10.parquet'
 te=R(i)/'data'/f'eval{g}10.parquet' if year==2025 else w/f'future{g}.parquet'
 return tr,te
def task(arg):
 year,g,j=arg
 tr,te=paths(g,year)
 prefix=f'run{year}_{g}_{j}'
 if (w/(prefix+'.json')).exists():return
 t=time.perf_counter()
 with open(w/(prefix+'.log'),'w',encoding='utf8') as fp:
  a=subprocess.run([sys.executable,'-B','-W','ignore:Unknown solver options','Bench.py',str(tr),str(te),str(year),prefix],cwd=w,stdout=fp,stderr=subprocess.STDOUT)
 print(prefix,'status',a.returncode,round(time.perf_counter()-t,2),flush=True)
 if a.returncode:
  print((w/(prefix+'.log')).read_text(encoding='utf-8',errors='replace')[-580:],flush=True)
if __name__=='__main__':
 tasks=[(int(sys.argv[1]),g,i)for i in [1,2,3] for g in groups]
 with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(task,tasks))