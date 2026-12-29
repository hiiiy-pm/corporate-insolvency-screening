"""Exploratory monthly refits. Run in Controlled after the primary trial. No outcomes."""
import os,sys,hashlib,subprocess,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from importlib import import_module
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
root=Path(__file__).resolve().parent
data=root/'panels_month'
out=root/'flex'
out.mkdir(exist_ok=True)
def prepare(pct):
 import Screening,Alternate
 # Only the existing ceiling at 10 percent changes. Include the earlier calibration boundary.
 s=Path(Screening.__file__).read_text(encoding='utf8')
 assert hashlib.sha256(s.encode()).hexdigest()=='2051b7fdb0375fdb4130ea95d787d93f1b07a8ed7f0d586027fea37ad50c8d63' or hashlib.sha256(s.replace('\n','\r\n').encode()).hexdigest()=='2051b7fdb0375fdb4130ea95d787d93f1b07a8ed7f0d586027fea37ad50c8d63'
 for var,n in [('n',2),('len(f)',3),('len(x0)',1),('len(ref)',1)]:
  token='('+var+' + 9) // 10'
  assert s.count(token)==n
  s=s.replace(token,'('+var+' * '+str(pct)+' + 99) // 100')
 a=Path(Alternate.__file__).read_text(encoding='utf8')
 assert a.count('(n+9)//10')==1
 (out/f'Screen{pct}.py').write_text(s,encoding='utf8')
 (out/f'Alt{pct}.py').write_text(a.replace('(n+9)//10',f'(n*{pct}+99)//100'),encoding='utf8')
def solve(pct,key):
 sys.path.insert(0,str(out))
 import pandas as pd,numpy as np
 from threadpoolctl import threadpool_limits
 alg=import_module(f'Screen{pct}');import_module(f'Alt{pct}').install(alg)
 tr=pd.read_parquet(data/f'T{key}.parquet');te=pd.read_parquet(data/f'X{key}.parquet')
 assert not {'event','by6','lead','lead30'}&set(te)
 assert tr.sid.is_unique and te.sid.is_unique and not te.sid.isin(tr.sid).any()
 with threadpool_limits(limits=1):
  plans,detail=alg.screen_protected(tr,te)
  assert all(not q.get('status',0)for q in detail['records'].values())
  cfg=detail['settings']
  f=alg.one_overflow(alg.fit_grades(tr,te)).sort_values(['u','tie'],ascending=[False,True]).reset_index(drop=True)
  assert np.array_equal(f.sid,plans.index) and plans.shape[1]==24
  k=int(cfg['k']);assert k==(pct*len(te)+99)//100
  f['old']=(f.index<k).astype(int);f['band']=f.u.eq(f.u.iat[k-1]).astype(int)
  f['cell']=np.where(f.old,f.band,3-f.band)
  def hist(cols):return list(f.groupby(cols).size().reset_index().itertuples(index=False,name=None))
  front,w=alg.quota_frontier(hist(['u','old']),hist(['old','band','s']))
  assert min(front)==cfg['d'] and front[min(front)][0]==cfg['rmin']
  assert (2*w[0]+w[1]+1)//2==cfg['target']
  ab=alg.annual_bounds(f,alg.annual_forecasts(tr,te),tr.lead30.sum()/tr.event.sum())
  inside=plans.any(axis=1).to_numpy(bool);base=plans.Minimum.to_numpy(bool)
  ids=np.ones(len(f),bool);new=f.cell.ge(2).to_numpy()
  g=int(cfg['g']);rate=int(cfg['rate'])
  if pct==10:
   lock=pd.read_parquet(data/f'P{key}.parquet')
   assert np.array_equal(plans.index,lock.index) and np.array_equal(plans,lock[plans.columns])
  rec=[];masks=pd.DataFrame(index=plans.index)
  def opt(ref,allow,q):
   v=np.where(ref,ab.High,ab.Low)
   pick,resp=alg.entry_oracle(f,q,g,allow,v,35,ref)
   assert resp['status']==0
   net=v-q['rate']*new
   gain=int(net[pick].sum()-net[ref].sum())
   assert gain>=0
   if gain==0:pick=ref.copy()
   assert pick.sum()==k and q['rmin']<=(pick&new).sum()<=g and f.s.to_numpy()[pick].sum()>=q['target']
   assert max((~pick&f.cell.eq(0).to_numpy()).sum(),(pick&f.cell.eq(3).to_numpy()).sum())<=q['d']
   return pick
  for tier,d in enumerate([min(front),(min(front)+max(front))//2,max(front)]):
   for price in [0,1,2]:
    q=dict(cfg,d=d,rmin=front[d][0],rate=rate*price)
    ca=opt(base,inside,q);ra=opt(ca,ids,q)
    assert (ra&~inside).any()==(ra&~ca).any()
    if pct==10 and tier==0 and price==1:assert np.array_equal(ca,lock.Closed)and np.array_equal(ra,lock.Reopen)
    code=str(tier)+str(price)
    masks['C'+code]=ca;masks['R'+code]=ra
    rec.append(dict(screen=key,pct=pct,k=k,tier=tier,d=d,price=price,rate=price*rate,cap=g,minimum=int(q['rmin']),changed=int((ra&~ca).sum()),outside=int((ra&~inside).sum()),closed_moves=int((ca&new).sum()),reopen_moves=int((ra&new).sum())))
  masks.to_parquet(out/f'F{pct}_{key}.parquet')
  pd.DataFrame(rec).to_csv(out/f'F{pct}_{key}.csv',index=False)
def run(pair):
 pct,key=pair
 log=out/f'job{pct}_{key}.txt'
 z=subprocess.run([sys.executable,'-B','-W','ignore:Unknown solver options',__file__,str(pct),key],text=True,capture_output=True,encoding='utf8',errors='replace')
 log.write_text(z.stdout+z.stderr,encoding='utf8')
 print(pair,z.returncode,z.stderr[-220:]if z.returncode else '',flush=True)
 return z.returncode
if __name__=='__main__':
 if len(sys.argv)>1:solve(int(sys.argv[1]),sys.argv[2])
 else:
  from batch import groups
  for p in (5,10,15):prepare(p)
  seq=[(p,f.stem[1:]) for f in sorted(data.glob('X*.parquet')) if 'O_Frequent' not in f.stem for p in (15,10,5)]
  with ThreadPoolExecutor(max_workers=2)as pool:result=list(pool.map(run,seq))
  print('failures',sum(i!=0 for i in result))