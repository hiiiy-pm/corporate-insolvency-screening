"""Read-only grouped checks. No private panel is required. Run after Delay.py."""
from pathlib import Path
import hashlib,sys,json
import pandas as pd,numpy as np
root=Path(__file__).resolve().parent
e=root.parent
sys.path[:0]=[str(e/'Original/Code'),str(e/'Controlled')]
import Screening as alg
from Alternate import balance
def read(k):return pd.read_csv(root/(k+'.csv'))
def val(k):return pd.read_csv(e/'Validation'/(k+'.csv'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
seal=json.loads((root/'SealMonth.json').read_bytes())
assert len(seal['files'])==91
design_hashes = (
    'c46748d8c55c0eebb81407b78bf87b374fb5117b1b1c0e035498a7b59781f6ed',
    '8c49f0546a0a036256cf3f3208fd75a66d528b506f80dadcd03330dae8185eca',
)
if (seal['programs'].get('Design.md'), sha(root/'Design.md')) != design_hashes:
    raise ValueError('Monthly screening protocol checksum mismatch')
for f,h in seal['programs'].items():
 if f == 'Design.md':
  continue
 p=next(i for i in [root/f,e/'Controlled'/f,e/'Original/Code'/f] if i.exists())
 assert sha(p)==h or hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h,f
assert sha(root/'MonthlyFlow.csv')==seal['files']['MonthlyFlow.csv'] or hashlib.sha256((root/'MonthlyFlow.csv').read_bytes().replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')).hexdigest()==seal['files']['MonthlyFlow.csv']
keys=['month','group']
grades=read('MonthlyGrades')
flow=read('MonthlyFlow').set_index(keys)
dec=read('MonthlyDecisions').set_index(keys)
pairs=read('MonthlyPairs')
sc=read('MonthlyScores').set_index(keys+['policy']).sort_index()
assert len(flow)==len(dec)==18 and flow.index.is_unique and dec.index.is_unique and len(sc)==540 and sc.index.is_unique
assert (flow.n+flow.history_removed==flow.eligible).all()
assert flow[['eligible','history_removed','n']].sum().tolist()==[46840,23975,22865]
for idx,g in grades.groupby(keys):
 a=dec.loc[idx];q=flow.loc[idx]
 levels=[tuple(map(int,r))for r in g[['value','incumbent','n']].values]
 assert sum(r[2]for r in levels)==a.n==q.n
 if a.tick:
  try:alg.grade_witness(levels)
  except AssertionError:pass
  else:raise AssertionError('Alternative not needed')
 check=balance(levels,int(a.tick))if a.tick else alg.grade_witness(levels)
 assert abs(float(check[3])-a.loss)<1e-13 and check[3]<=0
 assert hashlib.sha256(json.dumps(levels).encode()).hexdigest()==seal['files'][f'G{idx[0]}_{idx[1]}.json']
 b=sc.loc[idx];assert len(b)==30
 assert (b.k==a.k).all() and a.k==(a.n+9)//10 and (b.n==a.n).all()
 assert b.moves.between(a.rmin,a.g).all() and (b.hits<=b.opportunities).all() and (b.hits<=b.covered).all()
 assert a.bad_status==0 and b.loc['Reopen','outside']==a.outside
for r in pairs.itertuples():
 a=sc.loc[r.month,r.group,r.policy];b=sc.loc[r.month,r.group,r.against]
 assert r.ins==r.outs and a.hits-b.hits==r.gain-r.lost and a.moves-b.moves==r.newmoves
 assert a.covered-b.covered==r.new_any-r.drop_any
 assert r.batch_loss==a.at31*int(r.ins>0)
sub=sc.xs('Reopen',level='policy')
assert sub[['n','k','events','opportunities','outside_opp','hits','moves']].sum().tolist()==[22865,2295,25,13,11,1,518]
assert pairs.query("policy=='Reopen' and against=='Closed'")[['ins','gain','lost','batch_loss']].sum().tolist()==[2,0,0,0]
assert dec.tick.gt(0).sum()==4
print('18 screens, 540 lists, grouped grade certificates and monthly totals verified.')
n=read('Normal');cc=read('Conditional');rr=read('RandomDelay')
a=cc.query("rule=='batch' and extra==1")
assert len(cc)==1620 and len(rr)==216 and len(a)==108
assert n[n.rule=='batch'].groupby('extra')['drop'].sum().tolist()==[0,10,17,29,69]
assert n[n.rule=='admit']['drop'].sum()==0
assert (a.expected.min(),a.expected.max())==(-11.75,-3.5)
assert np.allclose(sorted(a.threshold.unique())[:1],[2/37]) and np.isclose(a.threshold.max(),4/11)
for d in [rr,cc,read('Risk')]:
 assert np.allclose(d.win+d.loss+d.tie,1,atol=2e-10,rtol=0)
 assert np.allclose(d.reopen-d.closed,d.expected)
m=rr[rr.dependence=='batch'].expected
assert [(m<0).sum(),(m==0).sum(),(m>0).sum()]==[54,27,27]
v=read('ChecksMC')
assert len(v)==20 and v.n.sum()==2000000
assert np.max(abs(v.expected-v.sim_mean))<.03042
assert max((v[k]-v['sim_'+k]).abs().max() for k in ['loss','tie','win'])<.00374
print('Unequal waits, transition probabilities and simulation cross-checks verified.')
d=pd.concat([read('Solvers'),read('SolversCP')],ignore_index=True)
assert len(d)==432 and not d.duplicated(['rep','screen','case','method']).any()
assert d.groupby(['screen','case','method']).size().eq(3).all() and d.seconds.between(0,15).all()
q=d[d.status==0]
assert q.groupby('method').size().to_dict()=={'Binary':77,'CP':72,'Core':108,'Grouped':83}
assert q.archive_equal.dropna().eq(1).all() and q.gap.eq(0).all() and (q.objective==q.bound).all()
assert q.groupby(['screen','case']).objective.nunique().eq(1).all()
cfg=json.loads((root/'bench_input/spec.json').read_bytes())
for r in q.itertuples():
 sp=cfg[r.screen]
 assert r.objective==r.net*(r.cap-sp['m']+1)-r.moves and sp['m']<=r.moves<=r.cap
assert d.groupby(['case','screen','method']).seconds.median().unstack().idxmin(axis=1).eq('Core').sum()==34
audit=read('Audit');assert len(audit)==8 and audit.improvement.eq('INFEASIBLE').all()
for r in audit.itertuples():
 a=q[(q.screen==r.screen)&(q.case==r.case)]
 assert a.method.nunique()==1 and a.objective.eq(r.value).all()
k=read('RepeatPipeline')
assert len(k)==36 and k.same.eq(1).all() and k.milp.sum()==747 and k.nonzero.eq(0).all()
cols=['key','factor','rep','n','recomputed','naive','status1','status2','gain1','gain2','outside']
assert read('RepeatScale')[cols].equals(val('Scaling')[cols])
print('432 timing records, 340 optimal completions and 8 separate checks verified.')
print('Stored repeat records for 36 fits and 24 pooled instances agree.')
t=read('Ties')
assert len(t)==t.screen.nunique()==184
q=t[t.found==1]
assert len(q)==34 and q.first_swaps.eq(1).all()
assert q.final_swaps.value_counts().to_dict()=={1:24,0:10}
assert q[['delta_closed','delta_reopen','warning_swaps','repeat_changes']].eq(0).all().all()
assert q.old_entries.eq(q.alt_entries).all() and q.old_out.eq(q.alt_out).all() and q.old_out.sum()==94
assert q.base_gain.eq(q.alt_gain).all() and q.positive.eq(1).all()
assert t.old_entries.sum()==232 and t.old_out.sum()==170
a=read('Flex')
assert len(a)==486 and not a.duplicated(['screen','pct','tier','price']).any()
assert a.groupby(['pct','tier','price']).size().eq(18).all()
assert a.drop_duplicates(['screen','pct','d','rate']).shape[0]==367
assert (a.closed+a.gain-a.lost==a.reopen).all() and (a.changed>=a.outside).all()
assert a.closed_moves.between(a.minimum,a.cap).all() and a.reopen_moves.between(a.minimum,a.cap).all()
for row in a.itertuples():
 m,g=row.screen.split('_')
 assert row.k==(flow.loc[(int(m),g),'n']*row.pct+99)//100
 if (row.pct,row.tier,row.price)==(10,0,1):
  assert row.closed==sc.loc[(int(m),g,'Closed'),'hits']
  assert row.reopen==sc.loc[(int(m),g,'Reopen'),'hits']
  assert row.changed==dec.loc[(int(m),g),'switches']
assert a.lost.sum()==0 and a.gain.sum()==3 and a.batch_loss.sum()==0
assert set(a.loc[a.gain>0,'screen'])=={'8_Legacy'}
r=a.groupby(['pct','tier','price']).sum(numeric_only=True)
assert r.k.unique().tolist()==[1152,2295,3438] and (r.changed.min(),r.changed.max())==(1,266)
assert r.index[r.gain>0].tolist()==[(15,i,0)for i in range(3)]
assert (r.reopen_moves-r.closed_moves)[r.gain>0].tolist()==[72,94,97]
print('34 paired tie checks and 486 exploratory policy comparisons verified.')
