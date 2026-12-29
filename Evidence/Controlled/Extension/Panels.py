"""Run with the controlled layer as the import directory. Writes unlinked test panels."""
import os,sys
import pandas as pd, duckdb, numpy as np
from pathlib import Path
from batch import R, groups,w
from Prepare import shards
dst=Path(__file__).resolve().parent/'panels_month'
dst.mkdir(exist_ok=True)
def create():
 db=duckdb.connect()
 db.execute("SET threads=2; SET memory_limit='1500MB';SET preserve_insertion_order=false")
 reg=shards('registry')+[(w/'registry.parquet').as_posix()]
 courts=shards('court')
 db.execute("create temp table candidate as select distinct sid::bigint as sid from read_parquet(?,union_by_name=true) where kind='modify' and sid>0 and (pub between date '2026-01-01' and date '2026-04-25' or pub between date '2026-10-01' and date '2026-10-09')",[reg])
 db.execute("create temp table reg as select sid::bigint as sid,pub::date as pub,kind,cap,act,change from read_parquet(?,union_by_name=true) semi join candidate using(sid) where pub between date '2011-01-01' and date '2026-10-10'",[reg])
 db.execute("create temp table barred as select sid::bigint sid,min(pub::date) firstbar from read_parquet(?,union_by_name=true) semi join candidate using(sid) where corp and pub<=date '2026-10-12' group by sid",[courts])
 old=[p.as_posix() for i in range(83,88) for p in (R(i)/'data').glob('inputs_*.parquet')]
 assert len(old)==184
 db.execute('create temp table former as select distinct sid::bigint sid from read_parquet(?,union_by_name=true) semi join candidate using(sid)',[old])
 sectors=', '.join(f'max((act>>{i})&1) as sector{i}' for i in range(17))
 mods=', '.join(f'max((change>>{i})&1) as amend{i}' for i in range(8))
 accounts=[];frames=[];training=[]
 def train(gr,month):
  i,_=groups[gr]
  return pd.read_parquet(R(i)/'data'/f'train{gr}{month}.parquet')
 used=set()
 for m in [4,10]:
  for gr in groups:used.update(train(gr,m).sid)
 prev=set(db.execute("select sid from former").df().sid)
 for mo in ['A','R','O']:
    stamp=pd.Timestamp('2026-10-12' if mo=='O' else '2026-04-26')
    start=pd.Timestamp('2026-10-01' if mo=='O' else '2026-01-01')
    end=pd.Timestamp('2026-10-10' if mo=='O' else '2026-04-26')
    month=stamp.month
    cond="changed<date '2026-01-01' and lastmod>=? and lastmod<?" if mo=="R" else "changed>=? and changed<?"
    print('test',mo,flush=True)
    db.execute(f"""create or replace temp table intake as with facts as
    (select sid,min(pub) filter(where kind in ('vente','immatriculation','creation')) born,min(pub)filter(where kind='modify') firstmod,
     count(distinct pub) filter(where kind='modify' and pub<date '2013-07-01') nprior,
     max(pub)filter(where kind='modify' and pub<?::date) lastmod,min(pub)filter(where kind='modify' and pub>=date '2013-07-01') changed
     from reg where pub<=? group by sid having count(*)filter(where kind='exit')=0)
    select sid,?::date as stamp, ?::date as included,
     case when nprior=0 then coalesce(born,changed) else coalesce(born,firstmod) end birth,
     case when nprior=1 then 'Second' when nprior=2 then 'Third' when nprior>=3 then 'Frequent'
     when born is null then 'Legacy' when born<=changed-interval '365 days' then 'Seasoned'
     when born<=changed then 'Recent' else null end as panel
    from facts left join barred using(sid) where {cond} and (firstbar is null or firstbar>?)""",[end,stamp,stamp,start,start,end,stamp])
    df=db.execute(f"""select panel,sid,stamp,birth,included,max(pub) as latest,
     min(cap) filter(where kind in ('creation','vente','immatriculation') and cap>=0) as capital,
     count(*) filter(where kind='creation') as creations,count(*) filter(where kind='vente') as sales,
     count(*) filter(where kind='immatriculation') as registrations,count(*) filter(where kind='exit') as exits,
     count(*) filter(where kind='modify') as mods,count(*) filter(where kind='modify' and pub>stamp-interval '90 days') as recent,{sectors},{mods}
     from intake join reg using(sid) where panel is not null and pub<=stamp group by panel,sid,stamp,birth,included order by panel,stamp,sid""").df()
    assert df.sid.is_unique and (df.latest<=stamp).all() and (df.exits==0).all()
    before=df.copy()
    df=df[~df.sid.isin(prev|used)].reset_index(drop=True)
    assert df.sid.is_unique
    frames.append(df.sid)
    for g in (['Repeat'] if mo=='R' else groups):
      if mo=='R':
       one=pd.concat([train(h,month)for h in groups],ignore_index=True)
       two=df.drop(columns='panel')
       first=before
      else:
       one=train(g,month);two=df[df.panel==g].drop(columns='panel').reset_index(drop=True)
       first=before[before.panel==g]
      assert one.sid.is_unique and not one.sid.isin(two.sid).any()
      assert one.stamp.nunique()==2
      print(g,len(two),len(first),flush=True)
      accounts.append(dict(test=mo,group=g,eligible=len(first),prior=first.sid.isin(prev).sum(),train_extra=(~first.sid.isin(prev)&first.sid.isin(used)).sum(),n=len(two),train=len(one),events_train=one.event.sum()))
      if len(two):
       one.to_parquet(dst/f'T{mo}_{g}.parquet',index=False)
       two.to_parquet(dst/f'X{mo}_{g}.parquet',index=False)
 assert pd.concat(frames).is_unique
 pd.DataFrame(accounts).to_csv(dst/'MonthlyFlow.csv',index=False)
 db.close()
if __name__=='__main__':create()