"""Secondary timing stress test, specified after the primary analysis.
Preserve the sealed primary lists. Deterministic ties in frozen input order."""
from Panels import *
import numpy as np
dst=Path(os.environ.get('FRENCH_VINTAGE',dst))
out=Path(os.environ['GROUPED']);sys.path.insert(0,str(out))
from Rescue import Profile,rates,s
from Rescue import base as denom
from itertools import product
d=duckdb.connect()
d.execute("set threads=3;set memory_limit='1700MB'")
files=source('court')+[str(w/'court.parquet')]
t=pd.Timestamp('2026-04-28')
code=["Jugement d'ouverture de liquidation judiciaire","Jugement d'ouverture d'une procédure de redressement judiciaire"]
clause="corp and sid>0 and judge>? and judge<=? and judge<=pub and pub<=? and nature in (?,?)"
dates=d.execute('select sid::bigint sid,min(judge::date) j from read_parquet(?,union_by_name=true) where '+clause+' group by sid',[files,t,t+pd.DateOffset(months=6),t+pd.DateOffset(months=8),*code]).df().set_index('sid').j
def evalone(f,key,pop,days,k,D,M,G):
 a=f.cell.to_numpy();b=f.s.to_numpy()
 assert len(days)==len(f) and not np.isnan(days).any()
 z=Profile(list(f.groupby(['cell','s']).size().reset_index().itertuples(index=False,name=None)),k)
 assert z.evaluate(D,G,k,0)[0]==M
 def pick(r,d,priority=None):
  keep=(a<2)
  for group in range(2):
   ids=np.flatnonzero((a>=2)==group)
   extra=np.isin(a,[0,3])
   tie=0*ids if priority is None else (1-2*group)*priority[ids]
   ordered=ids[np.lexsort((ids,extra[ids],tie,(1-2*group)*b[ids]))]
   sel=ordered[:r]
   if extra[sel].sum()>d:sel=np.r_[ordered[extra[ordered]][:d],ordered[~extra[ordered]][:r-d]]
   assert len(sel)==r
   keep[sel]=bool(group)
  assert keep.sum()==k and max((keep&(a==3)).sum(),((~keep)&(a==0)).sum())<=d
  return keep
 old=pick(M,D)
 for pc,h in product([80,90,95,100],[7]):
  fast=(G-D)*pc//100
  before=h*int(M-D>fast)
  ext,r,delay=z.rescue(D,G,fast,h)
  frozen=max(0,M-D-fast)
  lo=D-1;hi=D+frozen
  while hi-lo>1:
   mid=(lo+hi)//2
   if z.evaluate(mid,G,fast,0)[0]<=mid+fast:hi=mid
   else:lo=mid
  now=hi-D;rn=z.evaluate(hi,G,fast,0)[0];instant=pick(rn,hi)
  assert rn<=hi+fast and ext<=now<=frozen
  def test(sel,lag):
   p,q=rates[lag]
   return int(2*(p*int(b[sel&(a<2)].sum())+q*int(b[sel&(a>=2)].sum()))>=denom*z.target)
  assert test(instant,0)==1
  covered=lambda sel,lag:sum(sel&(days>30+lag))
  def extremes(y,r,d):
   masks=[pick(r,d,sign*(days>30))for sign in [-1,1]]
   assert all(b[m].sum()==b[y].sum()for m in masks)
   assert all(test(m,0) for m in masks)
   low,high=[covered(m,0)for m in masks]
   assert low<=covered(y,0)<=high
   return low,high
  if h==7:
   oL,oH=extremes(old,M,D)
   iL,iH=extremes(instant,rn,D+now)
   y=days>30
   assert test(old,0) and test(instant,0)
   if pc==90 and np.any(instant!=old):
    tab=pd.DataFrame(dict(cell=a,grade=b,obs=y.astype(int),orig=old.astype(int),opt=instant.astype(int),away=(instant&~old).astype(int),lost=(old&~instant).astype(int)))
    tab['size']=1
    agg=tab.groupby(['cell','grade'],sort=False).sum()
    assert ((agg.away==0)|(agg.lost==0)).all()
    segment='intake' if pop=='vintage' else ('later' if s.loc[key,'Year']*100+s.loc[key,'Month']>=202510 else 'earlier')
    for v in agg[agg.orig!=agg.opt].itertuples():
     tieblocks.append([segment,v.size,v.obs,v.opt-v.orig])
   rec.append(dict(pop=pop,key=key,share=pc,slots=k,d=D,limit=G,b=fast,frozen=frozen,extra=now,r_fixed=M,r_reselect=rn,swaps=sum(old&~instant),timely=sum(y),common=sum(old&instant&y),only_fixed=sum(old&~instant&y),only_reselect=sum(instant&~old&y),late_fixed=covered(old,before),old_lo=oL,old_hi=oH,new_lo=iL,new_hi=iH))
rec=[];tieblocks=[];grades=[]
for key,row in s.iterrows():
 def find(tag):return next(folder(i)/(tag+'_'+key+'.parquet')for i in range(85 if tag=="event" else 83,88)if (folder(i)/(tag+'_'+key+'.parquet')).is_file())
 f=pd.read_parquet(find('inputs'),columns=['sid','s','cell'])
 day=pd.read_parquet(find('event'),columns=['sid','lead']).set_index('sid').lead.reindex(f.sid).to_numpy(int)
 evalone(f,key,'history',day,row.K,row.D,row.M,row.G)
for path in sorted(dst.glob('P*.parquet')):
 key=path.stem[1:];f=pd.read_parquet(path)
 day=(dates.reindex(f.index)-t).dt.days.fillna(0).to_numpy(int)
 z=json.loads((dst/f'L{key}.json').read_bytes())
 grouped=f.groupby(['cell','s']).size().reset_index(name='count')
 grouped.insert(0,'key',key)
 grades.append(grouped)
 evalone(f,key,'vintage',day,z['k'],z['d'],z['rmin'],z['g'])
res=pd.DataFrame(rec)
assert len(res)==792
res.to_csv(out/'ChannelPaired.csv',index=False)
print(res.groupby(['pop','share'])[['d','frozen','extra','swaps','common','only_fixed','only_reselect','late_fixed','old_lo','old_hi','new_lo','new_hi']].sum().to_string())

t=pd.DataFrame(tieblocks,columns=['segment','n','events','change'])
t.groupby(list(t.columns)).size().reset_index(name='count').to_csv(out/'ChannelBlocks.csv',index=False)

pd.concat(grades,ignore_index=True).to_csv(out/'IntakeGrades.csv',index=False)
