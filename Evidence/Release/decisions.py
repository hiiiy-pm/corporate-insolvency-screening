"""Post hoc decision diagnostics; run after audit.py with the same two arguments. No independent real authorization records are assumed."""
from pathlib import Path
import sys,json
import pandas as pd
import numpy as np
from fractions import Fraction
e=Path(sys.argv[1])/'Evidence';out=Path(sys.argv[2])
rd=lambda name:pd.read_csv(out/(name+'.csv'),dtype={'key':str})
def write(n,d):pd.DataFrame(d).to_csv(out/(n+'.csv'),index=False,encoding='utf-8-sig')
raw=json.loads((e/'Original/Data/Research_Data.json').read_bytes())['datasets']
cases=rd('Cases')
hist=cases[cases['pop']=='history'].copy()
test=cases[cases['pop']=='vintage'].copy()
assert len(hist)==184 and len(test)==14 and hist.date.nunique()==31
h=hist[hist.gap>0].copy()
assert len(h)==6 and h.date.nunique()==5 and h.gap.sum()==8
outcomes=pd.read_csv(e/'Comparisons/Data/Outcomes.csv',dtype={'key':str})
policies=pd.read_csv(e/'Comparisons/Data/Policies.csv',dtype={'key':str})
views=outcomes.merge(policies[['key','rule','extra','moves','revisions','gain','keep_gain']],on=['key','rule'],validate='m:1')
assert len(views)==3396
for s in [cases,hist,test]:
 assert (s.gap==(s.amended-s.exact)).all() and (s.added_revisions==s.added_moves+s.gap).all()
t=views[(views['pop']=='history') & (views.ordering=='input')].groupby('rule',as_index=False)[['extra','moves','revisions','lost','gained','lost_x','gained_x','warnings','openings','vs_exact']].sum()
t['pence']=300*t.extra+190*t.moves
write('Resources',t)
v=t.set_index('rule')
assert v.at['Exact','pence']-v.at['Amended','pence']==5390
assert [v.at[x,'warnings'] for x in ['Keep','Exact','Matched','Amended','Supported','Cost']]==[3975,3960,3960,3959,3959,3933]
for o in ['input','tie','fine']:
 subset=views.query("pop=='history' and ordering==@o and rule=='Amended'")
 a=views.query("pop=='history' and ordering==@o and rule=='Exact'")
 print(o,'warnings of Exact minus Amended',a.warnings.sum()-subset.warnings.sum(), 'lost/gained vs Exact',subset.lost_x.sum(),subset.gained_x.sum())
pa=views.query("pop=='history' and ordering=='input' and rule=='Exact'").copy()
pa['status']=np.sign(pa.gain-pa.keep_gain)
print('score strata',pa.groupby('status')[['extra','lost','gained']].sum().to_dict())
assert pa.lost.sum()==43 and pa.gained.sum()==28
h['admit_from']=h.exact;h['admit_through']=h.amended-1
write('Six',h)
for ix in ['date','cohort']:
 g=hist.groupby(ix,as_index=False).agg(screens=('K','size'),keep=('keep','sum'),exact=('exact','sum'),amended=('amended','sum'),gap=('gap','sum'),moves=('added_moves','sum'),warning_change=('warning_diff','sum'))
 g['remaining_gap_if_omitted']=hist.gap.sum()-g.gap
 write(ix.title(),g)
casegroups={'History':hist,'Binding':hist.query('keep>0'),'April':hist[hist.month==4],'October':hist[hist.month==10],'Through202204':hist[hist.date<='2022-04-10'],'After202204':hist[hist.date>'2022-04-10'],'Later16':hist[hist.date>='2025-10-10'],'New14':test,'NewWithoutC6':test[test.key!='C_6'],'C6only':test[test.key=='C_6']}
sums=[]
for item,s in casegroups.items():
 sums.append(dict(sample=item,screens=len(s),dates=s.date.nunique(),affected=(s.gap>0).sum(),**s[['n','K','keep','exact','amended','gap','added_moves','added_revisions','exact_warn','amend_warn','keep_warn','warning_diff']].sum().to_dict()))
write('Samples',sums)
# Common quota q per screen or per calendar date, all other limits left per screen. No transfer of revision slots.
caps=[]
for mode,df in [('screen',hist),('day',hist.groupby('date',as_index=False)[['exact','amended']].sum())]:
 for q in range(int(df.amended.max())+1):
  extra=df[(df.exact<=q)&(df.amended>q)]
  caps.append(dict(unit=mode,cap=q,exact_fits=int((df.exact<=q).sum()),amended_fits=int((df.amended<=q).sum()),added=len(extra),which=' '.join(extra['key' if mode=='screen' else 'date'].tolist())))
 assert sum(r['added'] for r in caps if r['unit']==mode)==8
write('HardCaps',caps)
# Same proportional limit on extra approvals per K assigned firms, using every breakpoint rather than a chosen rate.
def sweep(df):
 edges={Fraction(0)}
 for v in df.itertuples():
  edges.add(Fraction(v.exact,v.K));edges.add(Fraction(v.amended,v.K))
 rows=[]
 for a,b in zip(sorted(edges),sorted(edges)[1:]):
  triggered=[s.key for s in df.itertuples() if s.exact<=a*s.K<s.amended]
  rows.append(dict(start_incl=str(a),end_excl=str(b),per10000_from=float(a*10000),per10000_to=float(b*10000),extra=len(triggered),keys=' '.join(triggered)))
 return rows
rates=sweep(hist);write('RateCaps',rates)
qmax=max(x['extra'] for x in rates)
print('common rate max',qmax,[s for s in rates if s['extra']==qmax][:4])
# Illustrative expanding-window quota rate. Set at or before each date without consulting that date, then frozen on all screens that date.
# Deliberately use all earlier screens, not firm records or events. Nearest-rank percentiles of prior Amended increases per slot.
batches=rd('Capacity').merge(cases[['key','K']],on='key',validate='m:1')
rates=[]
for beta in [85,89,90,91,95]:
 pool=batches[batches.pct==beta].copy()
 for date,part in pool.groupby('date'):
  older=pool[(pool.date<date)&(pool['pop']=='history')]
  if older.date.nunique()<10:continue
  values=sorted(Fraction(int(t.amended),int(t.K)) for t in older.itertuples())
  for pc in [50,75,90,95]:
   rate=values[(pc*len(values)+99)//100-1]
   for t0 in part.itertuples():
    cap=int(t0.K*rate)
    rates.append(dict(pop=t0.pop,pct=beta,quantile=pc,date=date,key=t0.key,prior=len(older),rate=str(rate),q=cap,x=t0.exact,a=t0.amended,fit_x=int(t0.exact<=cap),fit_a=int(t0.amended<=cap),added=int(t0.exact<=cap<t0.amended)))
rates=pd.DataFrame(rates);write('PriorOnly',rates)
r=rates.groupby(['pop','pct','quantile'],as_index=False).agg(screens=('date','size'),dates=('date','nunique'),fit_x=('fit_x','sum'),fit_a=('fit_a','sum'),added=('added','sum'))
write('PriorSummary',r)
print('prior main',r[r.pct==90].to_string(index=False))
print('prior entire',r.groupby(['pop','pct']).added.apply(list).to_dict())
# Stability of central cases and post hoc chronology.
capgrid=rd('Capacity');z=capgrid[capgrid['pop']=='history'].copy();z['month']=z.date.str.slice(5,7);z['affected']=z.gap>0;z['after']=np.where(z.date>'2022-04-10',z.gap,0)
ts=z.groupby('pct',as_index=False)[['exact','amended','gap','affected','after']].sum()
for month in ['04','10']:ts['month_'+month]=z[z.month==month].groupby('pct').gap.sum().values
assert (ts.month_04+ts.month_10==ts.gap).all()
write('NearCapacity',ts)
stress=rd('Sensitivity');stress=stress[stress['pop']=='history'].copy()
m=stress.groupby('delta').agg(min_total=('low','sum'),max_total=('high','sum'),same_cap_survives=('stays_same_cap','sum')).reset_index()
write('MarginStress',m)
# Conditional summary for staff. A loss of feasibility is distinct from extra approvals on the same feasible cases.
staff=rd('Staff');staff=staff[staff['pop']=='history'].copy();staff['affected']=staff.gap>0
assert not staff.only_exact.any() and (staff.exact_fit==staff.amended_fit).all()
f=staff.groupby('load').agg(n=('exact_fit','size'),fit_x=('exact_fit','sum'),fit_a=('amended_fit','sum'),x=('x','sum'),a=('amended','sum'),premium=('gap','sum'),affected=('affected','sum'),peak=('gap','max')).reset_index()
write('StaffSummary',f)
print(f.to_string(index=False))
# Common local checks on the main instance. Each query can rebuild an assignment, not just authorize the priced one.
res=[]
for t in [0,1,2,5]:
 for label,df in [('Main',hist),('Matched',rd('SameFloor').query("target=='matched' and capacity=='main' and pop=='history'")),('AtEqualTime',staff.query('load==1 and exact_fit==1').rename(columns={'x':'exact'})),('New14',test)]:
  start=df.amended.to_numpy();opt=df.exact.to_numpy();q=start.copy();touch=0;keep=q>0
  for k in range(t):
   touch+=int(keep.sum());keep=keep & ((q-1)>=opt);q[keep]-=1;keep=keep & (q>0)
  assert np.all(q-opt==np.maximum(0,start-opt-t))
  res.append(dict(sample=label,checks=t,attempts=touch,extra=int(q.sum()),optimum=int(opt.sum()),premium=int((q-opt).sum()),affected=int((q>opt).sum())))
write('LocalSummary',res)
print('one/two probes',[a for a in res if a['sample']=='Main'])
# Deterministic bounds on Young (Y). No inference about a rate of observed institutional budgets.
a=raw['Envelope'];env=pd.DataFrame(a['records'],columns=a['fields'])
D=768;R=1010;M=1161
L=env.lower_moves.to_numpy();U=env.feasible_moves.to_numpy();caps=env.approval_cap.to_numpy()
assert np.all(caps==np.arange(D,R+1)) and np.all(U>=L) and np.all(L>=R) and L[0]==U[0]==M and L[-1]==U[-1]==R
assert np.all(np.diff(L)<=0) and np.all(np.diff(U)<=0)
results=[]
for b in range(M-D+1):
 lo=int(min(d0 for d0,lv in zip(caps,L) if lv-d0<=b));hi=int(min(d0 for d0,uv in zip(caps,U) if uv-d0<=b))
 assert hi>=lo and lo>=(R-b)
 results.append(dict(revisions=b,lo=lo,hi=hi,width=hi-lo,indeterminate=' '.join(str(q) for q in range(lo,hi))))
q=pd.DataFrame(results);write('YBounds',q)
print('Y',q.width.value_counts().to_dict(),'area',q.width.sum(),'uncertain',q.width.gt(0).sum(),'all pairs',len(q)*len(caps))
assert q.width.sum()==(U-L).sum()
weights=[]
for cl,cn in [(0,0),(1,4),(5,14),(15,24),(25,49),(50,99),(100,149),(150,199),(200,249),(250,299),(300,349),(350,393)]:
 t=q.query('revisions>=@cl and revisions<=@cn')
 weights.append(dict(start=cl,end=cn,exact=int((t.width==0).sum()),width_le_one=int((t.width<=1).sum()),n=len(t),max=int(t.width.max())))
write('YGroups',weights)
# Independent timing check, no retiming, arithmetic medians on archived trial logs.
times=pd.read_csv(e/'Decision/Times.csv',dtype={'key':str})
assert len(times)==3117 and not times.duplicated(['method','key','trial']).any()
med=times.groupby(['method','key'],as_index=False).elapsed_ns.median()
med['ms']=med.elapsed_ns/1e6
mt=med.pivot(index='key',columns='method',values='ms').join(cases.set_index('key')[['pop','gap','keep']])
tt=[]
for nm,df in [('All198',mt),('Over94',mt.query("pop=='history' and keep>0")),('Six',mt.query("pop=='history' and gap>0"))]:
 for meth in ['Prefix','Sweep','LP','CP','MILP']:
  tt.append(dict(sample=nm,method=meth,n=len(df),median_ms=df[meth].median(),p90=df[meth].quantile(.9),max_ms=df[meth].max(),wins_vs_prefix=int((df[meth]<df.Prefix).sum())))
write('TimesCheck',tt)
print('times',pd.DataFrame(tt).query("method in ['Prefix','Sweep','LP']").to_string(index=False))
print('data tests passed')
