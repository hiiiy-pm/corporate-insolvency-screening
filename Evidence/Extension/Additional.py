"""Three supplementary comparisons and the timing diagnostic. All plates use grouped inputs."""
from Views import *
flow=pd.read_csv(g/'Pairs2012.csv').query("part=='test'").sort_values('date')
f=frame(3.76)
label(f,.018,.943,'a','Files scheduled for validation on the same day')
tx(f,.02,.854,'43 test dates',9.6,muted)
for xx,col,txt in [(.30,teal,'Started within 24 h'),(.64,orange,'Late or never started')]:
 f.add_artist(Rectangle((xx,.84),.017,.029,transform=f.transFigure,fc=col,ec='none'))
 tx(f,xx+.027,.854,txt,9.4,muted)
a=axes(f,[.075,.462,.885,.303],(-.6,42.6),(0,80))
for y in range(0,81,20):ln(a,-.6,y,42.6,y)
a.set_yticks(range(0,81,20))
z1=flow.n-flow.late
assert (flow.n.max()<=80)and ((z1>0)&(flow.late>0)).sum()==42
a.bar(range(43),z1,color=teal,width=.72,zorder=3)
a.bar(range(43),flow.late,bottom=z1,color='#DC9473',width=.72,zorder=3)
ticks=[0,10,20,30,42];a.set_xticks(ticks,[pd.Timestamp(flow.date.iloc[q]).strftime('%d %b')for q in ticks])
label(f,.018,.307,'b','How often do two files cross the deadline differently?')
a=axes(f,[.024,.13,.602,.072],(0,24055),(0,1))
late=int((flow.late*(flow.late-1)/2).sum());early=int((z1*(z1-1)/2).sum())
for left,cnt,txt,cl in [(0,early,'Both early',mint),(early,8331,'Different',ice),(early+8331,late,'Both late',pink)]:
 a.add_patch(Rectangle((left,0),cnt,1,ec='white',fc=cl))
 tx(a,left+cnt/2,.5,f'{cnt:,}',9.4,ink,'bold','center')
 tx(a,left+cnt/2,-.73,txt,8.8,muted,'normal','center')
tx(f,.668,.175,'8,331 of 24,055 pairs',10.3,slate,'bold')
tx(f,.668,.088,'34.6% disagree',10,muted)
save(f,'S8')
ms=pd.read_csv(g/'monthly.csv')
lat=pd.read_csv(g/'Later.csv').query("test=='O' and sample=='all' and policy=='Reopen'")
q=pd.read_csv(g/'LaterPairs.csv').query("test=='O' and policy=='Reopen' and base=='Closed'")
assert lat.n.sum()==2681 and lat.covered.sum()==0 and lat.available.sum()==2 and q.swaps.sum()==0 and lat.outside_events.sum()>=2
ms.loc[len(ms)]=[12,lat.n.sum(),lat.k.sum(),lat.available.sum(),lat.covered.sum(),2,q.swaps.sum()]
f=frame(3.25)
tx(f,.018,.93,'Who was within reach of either search?',11.7,ink,'bold')
tx(f,.018,.83,'Each mark represents one ruling on days 31–60 published by day 77.',9.65,muted)
a=axes(f,[.02,.224,.955,.525],(0,100),(-.55,4.65))
for xx,msg,ha in [(0,'2026','left'),(20,'Firms','right'),(31,'Slots','right'),(43,'Swaps','right'),(62,'Eligible rulings','center'),(85,'Closed','center'),(97,'Reopen','center')]:
 tx(a,xx,4.32,msg,9.45,muted,'bold',ha)
for j,o in enumerate(ms.itertuples()):
 y=3.25-j*1.06
 if j==3:a.add_patch(Rectangle((-.15,y-.49),100,.98,fc='#EFF7F5',ec='none'))
 ln(a,0,y+.54,100,y+.54,line,.75)
 for xx,msg,ha in [(0,['Aug','Sep','Oct','12 Oct'][j],'left'),(20,f'{o.n:,}','right'),(31,f'{o.k:,}','right'),(43,str(o.swaps),'right'),(85,str(o.hits),'center'),(97,str(o.hits),'center')]:
  tx(a,xx,y,msg,10.1,teal if j==3 else ink,'bold' if xx in (0,43)else 'normal',ha)
 for l in range(int(o.opportunities)):
  xx=50+4.85*l
  if l<o.hits:dot(a,xx,y,teal,'o',69)
  elif l<o.opportunities-o.outside_opp:dot(a,xx,y,'white','o',49,teal)
  else:dot(a,xx,y,'#AAB9D8','D',48,'white')
for xx,txt,mk,cc,ec in [(0.8,'Covered by both','o',teal,'white'),(30,'In the pool, missed','o','white',teal),(64,'Outside the pool','D','#AAB9D8','white')]:
 dot(a,xx,-1.62,cc,mk,52,ec)
 tx(a,xx+2.65,-1.62,txt,9.65,muted)
save(f,'S10')
later=pd.read_csv(g/'LaterFlex.csv')
f=frame(4.95)
tx(f,.018,.953,'When do substitutions change coverage?',11.8,ink,'bold')
tx(f,.018,.88,'Numbers count substitutions. Green cells add one timely warning. Outlines mark the fixed rule.',9.5,muted)
for j,(st,h) in enumerate([('Aug–Oct',pd.read_csv(g.parent/'Update/Flex.csv')),('26 Apr',later[later.screen.str.startswith('A')]),('12 Oct',later[later.screen.str.startswith('O')])]):
 a=axes(f,[.249,.637-.249*j,.727,.187],(-.5,9.21),(-.55,2.65))
 tx(a,-3.57,1,st,10.1,ink,'bold')
 for i,nm in enumerate(['Min.','Mid.','Full']):tx(a,-.67,2-i,nm,9.1,muted,'normal','right')
 for ip,share in enumerate([5,10,15]):
  off=ip*3.36
  if j==0:tx(a,off+1,3.14,f'{share}% of firms',9.8,slate,'bold','center')
  sub=h.query('pct==@share').groupby(['tier','price'])[['changed','closed','reopen']].sum()
  for (tr,pr),r in sub.iterrows():
   cx,cy=off+pr,2-tr;pos=r.reopen-r.closed
   assert pos in (0,1)
   main=(pr==1 and tr==0 and share==10)
   a.add_patch(Rectangle((cx-.474,cy-.458),.948,.916,fc='#B9E3D9' if pos else('#F0F4F8' if r.changed else '#FAFAFA'),ec=slate if main else 'none',lw=1.6))
   tx(a,cx,cy,str(r.changed)+('*' if pos else ''),9.9,teal if pos else(ink if r.changed else muted),'bold'if pos or main else 'normal','center')
  if j==2:
   for l in range(3):tx(a,off+l,-1.12,str(l)+'×',9.5,muted,'normal','center')
tx(f,.018,.046,'Rows vary approvals. Columns vary move prices. * Reopen covers one more timely ruling.',9.5,muted)
save(f,'S11')
