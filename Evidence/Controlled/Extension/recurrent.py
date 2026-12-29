from pathlib import Path
from batch import groups,paths,w
import datetime as dt,sys,subprocess,json,hashlib,shutil,os,time
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
x=Path(__file__).resolve().parent
v=x.parents[1]/'Validation';old=x/'reruns'
old.mkdir(exist_ok=True)
def one(k):
 y,g,r=k
 m=f'run{y}_{g}_{r}'
 out=old/m
 a,b=paths(g,y)
 if not out.with_suffix('.json').exists():
  cmd=[sys.executable,'-B','-W','ignore:Unknown solver options',str(w/'Bench.py'),str(a),str(b),str(y),str(out)]
  cp=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace')
  if cp.returncode:raise RuntimeError(cp.stdout[-600:])
 ref=json.loads((w/f'{m}.json').read_bytes())
 run=json.loads(out.with_suffix('.json').read_bytes())
 same=all(ref[k]==run[k] for k in ('n','signature','milp','nonzero','final_nonzero','target','authority','reopen_moves','closed_moves','minimum','greedy','rate','steps'))
 print(m,same,round(run['total'],2),flush=True)
 return dict(year=y,group=g,rep=r,same=int(same),milp=run['milp'],nonzero=run['nonzero'],sec=run['total'],peak=run['peak_mib'])
if __name__=='__main__':
 with ThreadPoolExecutor(max_workers=3) as pool:
  runs=list(pool.map(one,[(y,g,i) for i in range(1,4)for y in (2025,2026) for g in groups]))
 pd.DataFrame(runs).to_csv(x/'reruns/Checks.csv',index=False)
 test=x/'scaleagain/Validation';test.mkdir(parents=True,exist_ok=True)
 for j in ['Scale.py','ScaleConfig.json','Scale_BO2025.csv','Scale_SO2025.csv']:shutil.copy2(v/j,test/j)
 shutil.copytree(x.parents[1]/'Original/Code',test.parent/'Original/Code',dirs_exist_ok=True)
 subprocess.run([sys.executable,'-B',str(test/'Scale.py')],check=True)
 base=pd.read_csv(v/'Scaling.csv');new=pd.read_csv(test/'Scaling.csv')
 cols=['key','factor','rep','n','recomputed','naive','status1','status2','gain1','gain2','outside']
 print('agreements pooled',base[cols].eq(new[cols]).all(axis=1).sum(),len(base),flush=True)