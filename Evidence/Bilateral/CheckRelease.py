"""Integrity and decision checks for the grouped research release. No individual files."""
from Dual import *
def read(k):return pd.read_csv(root/(k+'.csv'))
def exact(x,x0):
 assert list(map(int,x))==x0,(x,x0)
b=read('Capacity')
assert len(b)==2208 and b.key.nunique()==184 and b.groupby('key').size().eq(12).all()
assert (b.extra<=b.immediate).all() and (b.immediate<=b.frozen).all()
for pc,u,v in [(80,11416,1651),(90,4853,461),(95,1811,150),(100,0,0)]:
 w=b[(b.share==pc)&(b.lag==7)]
 exact([w.frozen.sum(),w.immediate.sum(),w.extra.sum()],[u,v,v])
f=read('FieldCost');assert len(f)==360
u=f.query('share==90 and lag==7').groupby('pop')[['frozen','immediate','at0','old','ihits','restored']].sum()
exact(u.loc['later'],[382,30,299,293,298,298])
exact(u.loc['vintage'],[271,25,19,18,19,19])
v=read('Vintage')
assert len(v)==420
assert read('PrimaryPairs').query('a=="Closed" and b=="Reopen"').swaps.sum()==0
assert read('PrimaryPairs').query('a=="Closed" and b=="Reopen"').shape[0]==70
e=read('Deleted').groupby('method').wrong.sum()
exact(e.reindex(['Substitutions','Averages','Size','Logs10','Logs50','Logs200','Exposure']),[6253,4289,3917,698,332,143,0])
assert not read('Partial').error.sum()
r=read('RepeatRace');z=pd.read_csv(root.parent/'Extension/Interleaved.csv')
for y,tot in [(r,[99,75,75,63]),(z,[99,64,67,62])]:
 assert len(y)==396 and not y.duplicated(['screen','case','method','rep']).any()
 exact(y.query('status==0').groupby('method').size().reindex(['Core','Binary','Grouped','CP']),tot)
 assert y.assign(t=y.seconds.where(y.status==0,15)).groupby(['screen','case','method']).t.median().unstack('method').idxmin(axis=1).eq('Core').sum()==31
assert pd.concat([r,z]).query('status==0').groupby(['screen','case']).objective.nunique().eq(1).all()
p=read('RepeatPipeline')
assert len(p)==36 and p.same.sum()==36 and p.nonzero.sum()==0
p=read('RepeatScale')
assert len(p)==24 and not p[['status1','status2']].to_numpy().any()
q=read('Process').set_index('key').loc[s.index]
exact([sum(q.atX*q.trigX),sum(q.atY*q.trigY),sum(q.atCommon*(q.moveX>q.moveY))],[18,18,1])
print('Release checks passed. Paired counts refer to the same realized histories.')
print(u.to_string())