"""Manuscript panels assembled from grouped inputs. PDF text and marks remain vector objects."""
from Plates import *
import json,sys
from fractions import Fraction
e=g.parent;v=e/'Validation';u=e/'Update'
book=json.loads((e/'Original/Data/Research_Data.json').read_bytes())['datasets']
def dat(name):
 d=book[name];return pd.DataFrame(d['records'],columns=d['fields'])
def top(f,s0,s1):
 tx(f,.012,.945,s0,11.8,ink,'bold');tx(f,.012,.858,s1,9.55,muted)
def hline(f,y):
 f.add_artist(Line2D([.015,.98],[y,y],transform=f.transFigure,c=line,lw=.75))
# Figure 4. A shared lead axis above, a connected lower-bound ladder below.
f=frame(4.04);label(f,.013,.94,'a','Archive   /   Which rulings enter or leave the list?')
tx(f,.013,.853,'Reopen compared with Minimum. The shaded interval is too short for a timely warning.',9.4,muted)
a=axes(f,[.164,.563,.808,.225],(0,185),(-.67,1.68))
cases=dat('ChangedCases').query("Sample=='Archive' and Policy=='Reopen' and Against=='Minimum'")
a.axvspan(0,30,fc=ice);ln(a,30,-.62,30,1.65,blue,.9,'--')
for typ,y0,nm,col,mk in [('In',1,'Gained',teal,'o'),('Out',0,'Lost',orange,'v')]:
 tx(a,-5,y0,nm,10,ink,'bold','right');ln(a,0,y0,183,y0,line)
 for row in cases.query("Side==@typ").itertuples():
  dot(a,row.Days,y0,col,mk,45)
  tx(a,row.Days,y0+(.49 if typ=='In'else -.46),str(row.Days),9.05,muted,ha='center')
  if not row.Inside: dot(a,row.Days,y0,'none','o',113,col)
tx(f,.566,.514,'Days from screening to ruling',9.45,muted,ha='center')
hline(f,.454);label(f,.013,.39,'b','Second   /   How many timely warnings fit at minimum turnover?')
opt=dat('OrderLimits').query("Sample=='Second'")
lim=dat('Freedom').query("Sample=='Second' and Lead==30")
a=axes(f,[.015,.007,.975,.327],(0,100),(-.55,3.44))
for j,(name,n0)in enumerate(zip(['Observed','Lower estimate','Both estimates','No priority order'],[88,89,90,92])):
 yy=2.91-j*.98
 tx(a,0,yy,name,9.6,ink,'bold'if j==0 else 'normal')
 tx(a,30,yy,n0,10.05,ink,'bold','right')
 for k in range(4):dot(a,35+3.05*k,yy,green if k<n0-88 else 'white','s',45,green if k<n0-88 else '#BDCAD2')
 tx(a,50,yy,['All 30 rules cover the same 88 rulings','Respect the lower estimate when ranking','Require both estimates to support priority','Keep only quotas and the score target'][j],9.25,muted)
save(f,'4')
# Figure 5. Aligned numeric tracks show coincident values exactly.
rad=json.loads((e/'proof/witness.json').read_text(encoding='utf-8-sig'))
vv=dat('CommonPrice').query('Q>0').sort_values('Q')
z0=np.array([[(k.Best-k.With)for k in vv.itertuples()]]+[[float(Fraction(it['radius']))for it in item['by_q']]for item in rad[::-1]])
assert z0[1,5]==99.5 and z0[2,5]==96
f=frame(3.74);top(f,'How far must values move to admit the April 2022 firm?','Each column has its own linear scale. Shading marks the smallest change in that column.')
a=axes(f,[.017,.112,.968,.64],(0,100),(-.6,7.9))
tx(a,0,7.28,'Outside seats',9.55,muted,'bold')
for i in range(7):tx(a,5,6-i,str(i+1),10.15,ink,'bold','center')
for j,(tit,co,mark)in enumerate(zip(['Focal firm only','Outsiders','All firms'],[slate,orange,teal],['D','s','o'])):
 b=17+28.8*j
 tx(a,b+.05,7.28,tit,9.85,ink,'bold')
 for k,val in enumerate(z0[j]):
  yy=6-k;win=abs(val-z0[j].min())<1e-9
  if win:a.add_patch(Rectangle((b-1.65,yy-.43),25.4,.86,fc=[ice,pink,mint][j],ec='none'))
  ln(a,b,yy,b+12.4,yy,line,1)
  ln(a,b,yy,b+12.4*val/z0[j].max(),yy,co,1.7)
  dot(a,b+12.4*val/z0[j].max(),yy,co,mark,28)
  tx(a,b+23,yy,(f'{val:,.2f}'.rstrip('0').rstrip('.')),9.6,ink,'bold' if win else 'normal','right')
tx(f,.5,.046,'Maximum change per affected firm, in millionths of a projected warning',9.35,muted,ha='center')
save(f,'5')
# Figure 6. Past screen forecast verification, then a fresh year transport check.
f=frame(4.02);label(f,.012,.936,'a','How many judgments are visible by day 60?')
g1=pd.read_csv(v/'VisibilityScores.csv').query('day==60 and model=="Distribution"')
a=axes(f,[.202,.555,.48,.272],(37,86),(-.5,3.5))
for i,row in enumerate(g1.itertuples()):
 y=3-i
 tx(a,35,y,pd.Timestamp(row.stamp).strftime('%b %Y'),9.65,ink,ha='right')
 ln(a,row.observed,y,row.n,y,line,2.8)
 dot(a,row.n,y,slate,'s',40);dot(a,row.observed,y,teal,'o',44)
 dot(a,row.forecast,y,orange,'D',34)
 for k,cc in enumerate([row.observed,row.forecast,row.n]):tx(f,[.74,.844,.95][k],.555+(y+.5)*.272/4,f'{cc:.1f}'if k==1 else int(cc),9.65,ink,ha='center')
for xx,lab,co in zip([.74,.844,.95],['Seen','Forecast','Final'],[teal,rust,slate]):tx(f,xx,.854,lab,9.3,co,'bold','center')
a.set_xticks([40,50,60,70,80]);tx(f,.015,.493,'Number of rulings',9.25,muted)
hline(f,.446);label(f,.012,.379,'b','Do publication lags transfer from 2025 to 2026?')
d=pd.read_csv(g/'CourtTest.csv').groupby(['h','model']).sum(numeric_only=True)
for xx,lab in zip([.029,.302,.472,.65,.855],['Horizon','Visible','Immediate','Pooled','By weekday']):tx(f,xx,.286,lab,9.45,muted,'bold','left'if xx<.1 else 'center')
for j,k in enumerate([7,14,30]):
 yy=.215-j*.078;dd=d.loc[k]
 tx(f,.03,yy,f'{k} days',9.65,ink,'bold');tx(f,.302,yy,f"{dd.observed.iloc[0]:,}",9.7,ink,ha='center')
 err=(dd.sse/dd.n)
 for xx,key in zip([.472,.65,.855],['Immediate','Pooled','Weekday']):
  win=err[key]==err.min()
  if win:f.add_artist(Rectangle((xx-.067,yy-.034),.134,.068,transform=f.transFigure,fc=mint,ec='none',zorder=0))
  tx(f,xx,yy,f'{err[key]:.5f}',9.7,teal if win else ink,'bold' if win else 'normal','center')
save(f,'6')
# Figure 7. Match all groups, not just sorted averages.
base=pd.read_csv(v/'Benchmarks.csv')
repeat=pd.read_csv(g/'Pipeline.csv')
tt=base.merge(repeat,on=['year','group','rep'],suffixes=('','_second'),validate='1:1');assert len(tt)==36
f=frame(4.2);top(f,'End-to-end time varies across cohorts and runs','Each segment joins medians of three complete runs. Points use the same data and screening rules.')
for i,yr in enumerate([2025,2026]):
 l=.181+.414*i
 a=axes(f,[l,.215,.36,.482],(-.02,1.02),(-.52,5.55))
 tx(f,l,.762,str(yr)+'   /   October',10,ink,'bold')
 mm=np.ceil(max(tt.total.max(),tt.sec.max())/20)*20
 mm=np.ceil(max(tt.groupby(['year','group']).sec.median().max(),tt.groupby(['year','group']).total.median().max())/20)*20
 a.set_xlim(0,mm)
 for z1 in np.linspace(0,mm,5):ln(a,z1,-.5,z1,5.5,fine,.9)
 for j,nm in enumerate(['Legacy','Seasoned','Recent','Second','Third','Frequent']):
  y=5-j
  if i==0:tx(a,-.046*mm,y,nm,9.65,ink,'bold','right')
  yk=tt[(tt.year==yr)&(tt.group==nm)]
  ti=yk.total.median();t2=yk.sec.median()
  ln(a,ti,y,t2,y,'#A7BCC6',1.65)
  dot(a,ti,y,teal,'o',40)
  dot(a,t2,y,'none','D',54,orange)
 a.set_xticks(np.linspace(0,mm,5),[f'{i:g}' for i in np.linspace(0,mm,5)])
for x0,c0,k0,n0 in [(.205,teal,'o','First run series'),(.51,orange,'D','Current repeat')]:
 f.add_artist(Line2D([x0],[.061],transform=f.transFigure,c=c0,marker=k0,ls='None',mfc=c0 if k0=='o'else'white',ms=5))
 tx(f,x0+.02,.061,n0,9.6,ink)
tx(f,.954,.061,'Seconds',9.6,muted,ha='right')
save(f,'7')
# S3. Equal calendar positions, including missing screens.
data=dat('Scope');pairs=dat('ScopePairs').query("Policy=='Reopen' and Against=='Closed'").groupby("Sample")[["Moves","In30","Out30"]].sum()
f=frame(5.14)
tx(f,.014,.954,'When does the wider search change the list?',11.8,ink,'bold')
for xx,nm,co,mk in [(.026,'Keep Minimum',muted,'_'),(.305,'Reorder within pool',slate,'s'),(.654,'Admit outsiders',teal,'o')]:
 f.add_artist(Line2D([xx],[.889],ls='None',marker=mk,mfc='white' if mk=='s' else co,mec=co,ms=4.8,transform=f.transFigure));tx(f,xx+.019,.889,nm,9.5,muted)
a=axes(f,[.17,.122,.561,.678],(-.8,30.8),(-.7,15.67))
for yy,v0 in enumerate(['Archive','Late','Legacy','Seasoned','Recent','Second','Third','Frequent','H','Known','First','Repeat','Trade','Arrival','Capped','Reused']):
 ii=15-yy;tx(a,-1.32,ii,v0,9.45,ink,ha='right')
 if yy%2==0:a.axhspan(ii-.5,ii+.5,color='#F5F8FA',lw=0,zorder=-2)
 x0=data[data.Sample==v0]
 for b0 in x0.itertuples():
  pos=2*(b0.Year-2011)+int(b0.Month==10)
  if b0.Fee>0:dot(a,pos,ii,teal,'o',19,'none')
  elif b0.Internal>0:dot(a,pos,ii,'white','s',13,slate)
  else:ln(a,pos-.245,ii,pos+.245,ii,muted,1.15)
 for xx,msg in zip([34.7,40.2,45],[int(x0.Introduced.sum()),signed(pairs.at[v0,'Moves']),signed(pairs.at[v0,'In30']-pairs.at[v0,'Out30'])]):tx(a,xx,ii,msg,9.35,ink,'normal','right')
for xx,st in zip([34.7,40.2,45],['New','Moves','Net']):tx(a,xx,16.25,st,9.3,muted,'bold','right')
a.set_xticks(range(0,31,6),range(2011,2027,3));a.tick_params(axis='x',pad=5)
for i0 in range(0,31,6):ln(a,i0,-.5,i0,15.5,line,.8,':',zorder=-1)
tx(f,.45,.027,'April and October screens',9.4,muted,ha='center')
save(f,'S3')
