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
 db.execute("SET threads=4; SET memory_limit='3600MB';SET preserve_insertion_order=false")
 reg=shards('registry')+[(w/'registry.parquet').as_posix()]
 courts=shards('court')
 db.execute("create temp table candidate as select distinct sid::bigint as sid from read_parquet(?,union_by_name=true) where kind='modify' and sid>0 and (pub between date '2014-02-01' and date '2014-09-30' or pub between date '2015-02-01' and date '2015-09-30' or pub between date '2026-07-01' and date '2026-09-30')",[reg])
 db.execute("create temp table reg as select sid::bigint as sid,pub::date as pub,kind,cap,act,change from read_parquet(?,union_by_name=true) semi join candidate using(sid) where pub between date '2011-01-01' and date '2026-10-10'",[reg])
 db.execute("create temp table barred as select sid::bigint sid,min(pub::date) firstbar from read_parquet(?,union_by_name=true) semi join candidate using(sid) where corp and pub<=date '2026-10-10' group by sid",[courts])
 db.execute("""create temp table lab as select sid::bigint sid,judge::date judge,min(pub::date) pub from read_parquet(?,union_by_name=true) semi join candidate using(sid)
 where corp and judge<=pub and pub<=date '2016-06-10' and nature in (?,?) group by sid,judge::date""",[courts,"Jugement d'ouverture de liquidation judiciaire","Jugement d'ouverture d'une procédure de redressement judiciaire"])
 old=[p.as_posix() for i in range(83,88) for p in (R(i)/'data').glob('inputs_*.parquet')]
 assert len(old)==184
 db.execute('create temp table former as select distinct sid::bigint sid from read_parquet(?,union_by_name=true) semi join candidate using(sid)',[old])
 octids=pd.concat([pd.read_parquet(w/f'run2026_{g}_1.parquet',columns=[]).reset_index()[['sid']] for g in groups])
 assert len(octids)==89852
 db.register('octids',octids)
 sectors=', '.join(f'max((act>>{i})&1) as sector{i}' for i in range(17))
 mods=', '.join(f'max((change>>{i})&1) as amend{i}' for i in range(8))
 accounts=[];frames=[];training=[]
 for mo in [8,9,10]:
  train=[]
  for y in [2014,2015,2026]:
   stamp=pd.Timestamp(y,mo,10)
   start=stamp.replace(day=1)-pd.DateOffset(months=(1 if y==2026 else 6))
   end=stamp.replace(day=1)
   db.execute("""create or replace temp table intake as with facts as
   (select sid,min(pub) filter(where kind in ('vente','immatriculation','creation')) born,min(pub)filter(where kind='modify') firstmod,
    count(distinct pub) filter(where kind='modify' and pub<date '2013-07-01') nprior,
    min(pub)filter(where kind='modify' and pub>=date '2013-07-01') changed
    from reg where pub<=? group by sid having count(*)filter(where kind='exit')=0)
   select sid,?::date as stamp, ?::date as included,
    case when nprior=0 then coalesce(born,changed) else coalesce(born,firstmod) end birth,
    case when nprior=1 then 'Second' when nprior=2 then 'Third' when nprior>=3 then 'Frequent'
    when born is null then 'Legacy' when born<=changed-interval '365 days' then 'Seasoned'
    when born<=changed then 'Recent' else null end as panel
   from facts left join barred using(sid) where changed>=? and changed<? and (firstbar is null or firstbar>?)""",[stamp,stamp,start,start,end,stamp])
   df=db.execute(f"""select panel,sid,stamp,birth,included,max(pub) as latest,
    min(cap) filter(where kind in ('creation','vente','immatriculation') and cap>=0) as capital,
    count(*) filter(where kind='creation') as creations,count(*) filter(where kind='vente') as sales,
    count(*) filter(where kind='immatriculation') as registrations,count(*) filter(where kind='exit') as exits,
    count(*) filter(where kind='modify') as mods,count(*) filter(where kind='modify' and pub>stamp-interval '90 days') as recent,{sectors},{mods}
    from intake join reg using(sid) where panel is not null and pub<=stamp group by panel,sid,stamp,birth,included order by panel,stamp,sid""").df()
   assert df.sid.is_unique and (df.latest<=stamp).all() and (df.exits==0).all()
   if y!=2026:
    label=db.execute("""select sid,min(judge) as judge from intake join lab using(sid) where judge>stamp and judge<=stamp+interval '6 months' and pub<=stamp+interval '8 months' group by sid""").df()
    lead=(df.sid.map(label.set_index('sid').judge)-stamp).dt.days
    df['event']=lead.gt(0);df['lead30']=lead.gt(30);df['by6']=df.event
    train.append(df)
    print(y,mo,df.groupby('panel').event.agg(['count','sum']).T.to_dict(),flush=True)
   else:
    hist=db.execute("select sid from former").df().sid
    assert not df.sid.isin(octids.sid).any()
    before=df.groupby('panel').size()
    df=df[~df.sid.isin(hist)].reset_index(drop=True)
    tr=pd.concat(train,ignore_index=True)
    assert tr.sid.is_unique and not tr.sid.isin(df.sid).any()
    frames.append(df.sid);training.append(tr.sid)
    for g in groups:
     one=tr[tr.panel==g].drop(columns='panel').sort_values(['stamp','sid']).reset_index(drop=True)
     two=df[df.panel==g].drop(columns='panel').reset_index(drop=True)
     assert len(two) and one.stamp.nunique()==2
     one.to_parquet(dst/f'T{mo}_{g}.parquet',index=False)
     two.to_parquet(dst/f'X{mo}_{g}.parquet',index=False)
     accounts.append(dict(month=mo,group=g,eligible=int(before.loc[g]),history_removed=int(before.loc[g])-len(two),n=len(two),train=len(one),train_events=one.event.sum(),train_early=one.lead30.sum()))
    print(mo,'eligible',before.sum(),'new',len(df),flush=True)
 assert pd.concat(frames).is_unique and not pd.concat(frames).isin(pd.concat(training)).any()
 pd.DataFrame(accounts).to_csv(dst/'MonthlyFlow.csv',index=False)
 db.close()
if __name__=='__main__':create()