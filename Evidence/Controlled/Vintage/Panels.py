"""Use prepared registry / proceeding shards and archived panels. Set PANEL_ROOT to prepared_archive, HISTORY to historical_root."""
import os,sys,json
import pandas as pd,duckdb
from pathlib import Path
w=Path(os.environ['PANEL_ROOT']);root=Path(os.environ['HISTORY'])
dst=Path(__file__).parent/'panels_month';dst.mkdir(exist_ok=True)
def source(k):return [str((w/x).resolve()) for x in pd.read_csv(w/'Index.csv').query('kind==@k').file]
def folder(i):return next(root.glob(str(i)+'_*'))/'data'
def build():
 db=duckdb.connect();db.execute("set threads=4;set memory_limit='3200MB';set preserve_insertion_order=false")
 db.execute("""create temp table reg as select sid::bigint sid,pub::date pub,kind,cap,act,change from read_parquet(?,union_by_name=true) where pub between date '2011-01-01' and date '2026-04-28' and sid>0""",[source('registry')+[str(w/'registry.parquet')]])
 db.execute("create temp table barred as select sid::bigint sid,min(pub::date) bar from read_parquet(?,union_by_name=true) where corp and sid>0 and pub<=date '2026-04-28' group by 1",[source('court')])
 db.execute("""create temp table births as with bb as (select sid,min(pub) filter(where kind in ('creation','vente','immatriculation')) born,min(pub) filter(where kind='creation') firstcreate,min(pub) filter(where kind='exit') gone from reg group by 1) select sid,born,if(firstcreate=born,'C','T') series,gone,bar from bb left join barred using(sid) where year(born)>=2015""")
 sect=', '.join(f'max((act>>{i})&1) as sector{i}'for i in range(17));amend=', '.join(f'max((change>>{i})&1) as amend{i}'for i in range(8))
 old=[str(p)for i in range(83,88)for p in folder(i).glob('inputs_*.parquet')];assert len(old)==184
 train=[str(p)for i in range(82,88) for p in folder(i).glob('train*.parquet')]+[str(p) for p in (w/'r3/work/panels_month').glob('T*.parquet')]
 prior=[str(p)for p in (w/'r3/field/panels_month').glob('XA*.parquet')]
 assert len(prior)==6
 for name,s in [('historic',old),('learning',train),('april',prior)]:
  db.execute(f'create temp table {name} as select distinct sid::bigint sid,1 as {name} from read_parquet(?,union_by_name=true)',[s])
 print('files',len(old),len(train),len(prior),flush=True)
 fits=[];flow=[]
 for yr in [2018,2019,2026]:
  stamp=pd.Timestamp(yr,4,28)
  db.execute(f"""create or replace temp table members as select sid,?::date as stamp,born as birth,series,cast(2*(year(born)-{yr-3})+if(month(born)>6,1,0) as integer) as vintage,make_date(year(born),if(month(born)>6,7,1),1) as included from births where (gone is null or gone>?) and (bar is null or bar>?) and born between ? and ?""",[stamp,stamp,stamp,pd.Timestamp(yr-3,1,1),stamp])
  if yr==2026:
   db.execute("create temp table labels as select sid,series,vintage,case when historic=1 then 'history' when learning=1 then 'priorfit' when april=1 then 'april26' when already=1 then 'newfit' else 'kept' end outcome from members left join historic using(sid) left join learning using(sid) left join april using(sid) left join fitids using(sid)")
   v=db.sql("select series,vintage,outcome,count(*) n from labels group by all order by 1,2,3").df()
   print(v.groupby('outcome').n.sum(),flush=True);v.to_csv(dst/'MonthlyFlow.csv',index=False)
   db.execute("delete from members where sid in (select sid from labels where outcome!='kept')")
  df=db.execute(f"""select series,vintage,sid,stamp,birth,included,max(pub) as latest,min(cap)filter(where kind in ('creation','vente','immatriculation') and cap>=0)as capital,count(*)filter(where kind='creation')as creations,count(*)filter(where kind='vente')as sales,count(*)filter(where kind='immatriculation') as registrations,count(*)filter(where kind='exit')as exits,count(*)filter(where kind='modify')as mods,count(*)filter(where kind='modify'and pub>stamp-interval '90 days')as recent,{sect},{amend} from members join reg using(sid)where pub<=stamp group by series,vintage,sid,stamp,birth,included order by series,vintage,sid""").df()
  assert df.sid.is_unique and (df.latest<=stamp).all() and (df.exits==0).all()
  if yr!=2026:
   code=["Jugement d'ouverture de liquidation judiciaire","Jugement d'ouverture d'une procédure de redressement judiciaire"]
   ref=db.execute("""select sid::bigint sid,min(judge::date) dd from read_parquet(?,union_by_name=true) semi join members using(sid) where corp and judge>? and judge<=? and judge<=pub and pub<=? and nature in (?,?) group by sid""",[source('court'),stamp,stamp+pd.DateOffset(months=6),stamp+pd.DateOffset(months=8),*code]).df()
   days=(ref.set_index('sid').dd.reindex(df.sid)-stamp).dt.days.fillna(0).to_numpy()
   df['event']=(days>0).astype(int);df['lead30']=(days>30).astype(int)
   # by6 is not used for the assignments
   df['by6']=df.event
   if not fits:db.execute('create temp table fitids as select sid,1 as already from members')
   else:db.execute('insert into fitids select sid,1 as already from members')
   fits.append(df);print('TRAIN',yr,len(df),df.event.sum(),flush=True)
  else:
   hist=pd.concat(fits,ignore_index=True)
   for (kind,v),g in df.groupby(['series','vintage']):
    key=str(kind)+'_'+str(v)
    tr=hist[(hist.series==kind)&(hist.vintage==v)].drop_duplicates('sid')
    assert len(tr.stamp.unique())==2 and not tr.sid.isin(g.sid).any()
    print(key,len(tr),len(g),flush=True)
    tr.drop(columns=['series','vintage']).to_parquet(dst/f'T{key}.parquet',index=False)
    g.drop(columns=['series','vintage']).to_parquet(dst/f'X{key}.parquet',index=False)
 db.close()
if __name__=='__main__':build()