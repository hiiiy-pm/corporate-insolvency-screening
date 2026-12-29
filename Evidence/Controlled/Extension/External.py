"""Independent observation-window evaluation on dated DILA archives and grouped Dutch logs."""
from pathlib import Path
import pandas as pd, numpy as np,json,duckdb,sys
from Prepare import shards
from batch import w
out=Path(__file__).resolve().parents[2]/'Extension'
db=duckdb.connect();db.execute("set threads=2; set memory_limit='1000MB'")
# The unit is a ruling-firm pair, first appearance within 60 days.
files=shards('court')+[str(w/'court.parquet')]
views=' union all '.join('select sid::bigint sid, judge::date judge,pub::date pub,corp,nature from read_parquet(?)'for _ in files)
cases=db.execute(f"""with ev as (select sid::bigint as sid, judge::date j, min(pub::date) p0
 from ({views}) where sid>0 and corp and nature in (?,?)
 and judge<=pub and pub::date<=judge::date+60 and pub::date<=date '2026-12-28'
 and ((judge::date between date '2025-05-01' and date '2025-10-26') or
 (judge::date between date '2026-05-01' and date '2026-10-26'))
 group by 1,2)
 select year(j) as yr,month(j) as mo, isodow(j) as dow,p0-j as lag,count(*) n from ev group by all order by all""",
 [*files,"Jugement d'ouverture de liquidation judiciaire","Jugement d'ouverture d'une procédure de redressement judiciaire"]).df()
cases.to_csv(out/'CourtLag.csv',index=False)
print(cases.groupby('yr').n.sum(),flush=True)
db.close()
sys.path.insert(0,str(out.parent/'Validation'))
import Workflow
for year in ('12','17'):
 activity='W_Valideren aanvraag' if year=='12' else 'W_Validate application'
 t=Workflow.parse(w/f'bpi{year}.xes.gz',activity)
 if year=='12':dates=('2011-10-01','2012-02-29','2011-12-31','2012-01-01')
 else:dates=('2016-01-01','2016-11-30','2016-06-30','2016-07-01')
 t=t.loc[t.date.between(*dates[:2]) & (t.date.lt(dates[2])|t.date.ge(dates[3]))].copy()
 t['part']=np.where(t.date<dates[2],'fit','test')
 t['late']=(~t.hours.le(24)).astype(int)
 t['tail']=t.hours.gt(24).astype(int)
 t['started']=t.hours.notna().astype(int)
 grp=t.groupby(['date','part']).agg(n=('date','size'),late=('late','sum'),tail=('tail','sum'),started=('started','sum')).reset_index()
 ref=pd.read_csv(out.parent/f'Validation/BPI20{year}/WorkflowDaily.csv')
 assert np.array_equal(grp[['n','started','late']].values,ref[['n','started','late']].values)
 grp.to_csv(out/f'Pairs20{year}.csv',index=False)
 print(year,grp.groupby('part').sum(numeric_only=True).to_dict())
