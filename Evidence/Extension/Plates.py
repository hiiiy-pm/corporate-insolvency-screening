"""Vector plots from grouped historical results. Each graphic uses only aggregate inputs. Edits are local."""
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch, Polygon
import numpy as np,pandas as pd
g=Path(__file__).resolve().parent
figs=g.parents[1]/'Source';figs.mkdir(exist_ok=True)
mpl.rcParams.update({'svg.fonttype':'none','pdf.fonttype':42,'ps.fonttype':42,'font.family':'DejaVu Sans','font.size':9.7,'axes.spines.right':False,'axes.spines.top':False,'axes.spines.left':False,'axes.spines.bottom':False,'xtick.major.size':0,'ytick.major.size':0,'xtick.minor.size':0,'ytick.minor.size':0,'xtick.labelsize':9.4,'ytick.labelsize':9.4,'axes.unicode_minus':True,'axes.labelpad':5,'lines.solid_capstyle':'round','savefig.facecolor':'white'})
ink='#243F53';muted='#496378';line='#D7E2E6';fine='#E9EFF2';teal='#248478';green='#4BA899';mint='#DEEFEB';blue='#627FC3';ice='#ECF0FA';slate='#5573B2';lav='#9174AD';pink='#F9E6DD';orange='#D47F57';rust='#B45634'
mpl.rcParams.update({'text.color':ink,'xtick.color':muted,'ytick.color':muted,'axes.labelcolor':ink})
def frame(ht=4):
 return plt.figure(figsize=(7.4,ht),facecolor='white')
def tx(o,x,y,msg,sz=10,cl=ink,wt='normal',ha='left',va='center',**kw):
 return o.text(x,y,msg,fontsize=sz,color=cl,weight=wt,ha=ha,va=va,**kw)
def label(f,x,y,letter,msg):
 tx(f,x,y,letter,11.6,teal,'bold')
 tx(f,x+.039,y,msg,11.6,ink,'bold')
def save(f,stem):
 f.savefig(figs/('Figure_'+stem+'.pdf'),metadata={'CreationDate':None,'ModDate':None});plt.close(f)
def axes(f,rect,limx,limy):
 a=f.add_axes(rect);a.set_xlim(limx);a.set_ylim(limy);a.set_xticks([]);a.set_yticks([]);return a
def dot(a,x,y,color,marker='o',size=30,ec='white',z=5):
 a.scatter(x,y,s=size,marker=marker,c=color,lw=.85,edgecolors=ec,zorder=z,clip_on=False)
def ln(a,x0,y0,x1,y1,co=line,lw=.85,ls='-',**kw):
 a.plot([x0,x1],[y0,y1],lw=lw,color=co,ls=ls,clip_on=False,**kw)
def signed(x):return ('+'if x>0 else '−' if x<0 else '')+str(abs(int(x)))
d=pd.read_csv(g/'timeline.csv');x=np.arange(len(d))
assert d.gain.sum()==2 and d.loss31.sum()==10 and d.held.iloc[-1]==-8
# Plate 1: align every decision date on each of two ledgers.
f=frame(4.56)
label(f,.016,.955,'a','Where do the extra warnings arise and expire?')
tx(f,.016,.888,'Reopen minus Closed at normal capacity. Dots denote zero. Labels give the month and year.',9.6,muted)
L=.209;R=.878
a=axes(f,[L,.586,R-L,.237],(-.5,30.5),(-1.07,2.68))
for j in x:
 if j%2==0:a.axvspan(j-.48,j+.48,color='#F3F7F8',lw=0,zorder=0)
for j,row in d.iterrows():
 for yy,q in [(1.56,row.gain),(.02,-row.loss31)]:
  if q:
   cl=teal if q>0 else rust
   tx(a,j,yy,signed(q),9.9,cl,'bold','center')
   ln(a,j-.34,yy-.36,j+.34,yy-.36,green if q>0 else orange,1.75)
  else:dot(a,j,yy,'#B6C9CF','o',6,'none')
for xx,yy,val in [(-.9,1.56,'Selection'),(-.9,.02,'Batch delay')]:
 tx(a,xx,yy,val,9.7,muted,'bold','right')
for y,st,col in [(1.56,'+2',teal),(.02,'−10',rust)]:
 tx(a,31.28,y,st,12,col,'bold')
for j in x:
 if d.gain[j]!=0 or d.loss31[j]>0:
  stamp=pd.Timestamp(d.month[j]);st=stamp.strftime('%b %y')
  tx(a,j,2.46 if d.gain[j]!=0 else -.87,st,8.9,muted,'normal','center')
label(f,.016,.526,'b','Cumulative difference in timely warnings')
a=axes(f,[L,.125,R-L,.328],(-.5,30.5),(-8.65,3.77))
for j in x:
 if d.gain[j]!=0 or d.loss31[j]>0:
  ln(a,j,-8.5,j,3.7,fine,.8,':',zorder=0)
for t in [2,0,-2,-4,-6,-8]:ln(a,-.5,t,30.5,t,'#A2B6C0' if t==0 else fine,.93 if t==0 else .8,'--' if t==0 else '-',zorder=0)
a.set_yticks([2,0,-2,-4,-6,-8],['+2','0','−2','−4','−6','−8'])
a.tick_params(axis='y',pad=7)
XX=np.r_[-.5,x,30.5]
D=np.r_[0,d.direct,2];H=np.r_[0,d.held,-8]
a.fill_between(XX,H,D,step='post',color='#F8EFEA',zorder=.2,lw=0)
for values,co,mark in [(H,orange,'s'),(D,teal,'o')]:
 a.step(XX,values,where='post',lw=1.95,color=co)
 ii=np.where(np.diff(values)!=0)[0]+1
 dot(a,XX[ii],values[ii],co,mark,25)
for yy,st,cl in [(2,'+2',teal),(-8,'−8',rust)]:tx(a,31.28,yy,st,12,cl,'bold')
tx(a,32.68,-3,'10 lost',9.4,rust,'bold','center',rotation=90)
a.annotate('',(31.58,1.0),(31.58,-7.0),arrowprops=dict(arrowstyle='<->',lw=1,color=rust),annotation_clip=False)
tx(f,.018,.400,'Same day',9.7,teal,'bold');tx(f,.018,.355,'or new files',9.5,muted);tx(f,.018,.314,'held alone',9.5,muted)
tx(f,.018,.184,'Changed',9.7,rust,'bold');tx(f,.018,.143,'batches held',9.5,rust,'bold')
a.set_xticks(np.arange(0,31,6),[d.month[j][:4]for j in range(0,31,6)]);a.tick_params(axis='x',pad=5)
tx(f,.542,.028,'Screening date, April and October',9.5,muted,ha='center')
save(f,'2')
# Plate 2. Partial identification across the actual 72 changed batches.
q=pd.read_csv(g/'history_checks.csv').query('flag==1').sort_values('nseat')
bb=pd.read_csv(g/'bounds.csv');lo=q.iloc[:36];hi=q.iloc[36:]
assert hi.loss31.sum()==10 and lo.loss31.sum()==0
f=frame(3.84);label(f,.012,.942,'a','What the average delay rate leaves unknown')
tx(f,.012,.864,'Reopen minus Closed  ·  normal capacity  ·  72 changed batches  ·  one extra day',9.6,muted)
a=axes(f,[.084,.205,.458,.553],(0,100),(-8.37,2.37))
for yy in [-8,-6,-4,-2,0,2]:ln(a,0,yy,100,yy,line,.6,zorder=0)
p=bb.qbar.to_numpy()*100
a.fill_between(p,bb.lo,bb.hi,color='#DFEBF3',lw=0)
for curv in [bb.lo,bb.hi]:a.plot(p,curv,c='#82A8C4',lw=1.5)
ln(a,0,0,100,0,'#8499A6',.9,'--');ln(a,20,-8,20,2,slate,1.2,':')
ln(a,0,2,100,-8,teal,1.95)
dot(a,20,0,teal,'o',43)
for yy in [-8,2]:dot(a,20,yy,blue,'s',24)
tx(a,25,.67,'20% if rates are equal',9.3,teal,'bold')
tx(a,31,-6.52,'Feasible range',9.5,'#486C88')
a.set_xticks(range(0,101,20),[f'{t}%'for t in range(0,101,20)]);a.tick_params(axis='x',pad=7)
a.set_yticks(range(-8,3,2),[signed(t)for t in range(-8,3,2)]);a.tick_params(axis='y',pad=5)
tx(f,.083,.804,'Expected difference in warnings',9.7,ink,'bold')
tx(f,.309,.061,'Mean hold probability across batches',9.45,muted,ha='center')
tx(f,.606,.804,'b',11.4,teal,'bold')
tx(f,.645,.804,'Same mean of 20%',10.6,ink,'bold')
for x0,txt in zip([.664,.791,.921],['Smaller','Larger','Net']):
 tx(f,x0,.695,txt,9.7,muted,'bold','center')
for j,ps in enumerate([.3,.2,.1]):
 pl=.4-ps;change=2-lo.loss31.sum()*ps-hi.loss31.sum()*pl
 yy=.598-.121*j
 tx(f,.664,yy,f'{ps:.0%}',10.7,ink,ha='center');tx(f,.791,yy,f'{pl:.0%}',10.7,ink,ha='center')
 tx(f,.921,yy,signed(round(change)),11.5,[teal,ink,rust][j],'bold','center')
 f.add_artist(Line2D([.608,.981],[yy-.056]*2,transform=f.transFigure,c=line,lw=.8))
tx(f,.609,.224,'36 batches per size group.',9.6,muted)
tx(f,.609,.147,'All 10 marginal warnings',9.6,ink,'bold')
tx(f,.609,.088,'fall in the larger half.',9.6,ink,'bold')
save(f,'3')
# Plate 4. All trials stay in the denominator, including runs without a proof.
ss=pd.read_csv(g/'Interleaved.csv')
methods=['Core','CP','Grouped','Binary'];cols=[teal,slate,lav,orange];marks=['o','D','s','^']
f=frame(4.12);tx(f,.015,.944,'How often does a solver prove optimality within the time limit?',11.6,ink,'bold')
tx(f,.015,.867,'Fixed second-stage objective  ·  99 trials per method  ·  15-second limit',9.6,muted)
a=axes(f,[.088,.189,.507,.555],(.00015,15),(-1,103));a.set_xscale('log')
for yy in [0,25,50,75,99]:ln(a,.00015,yy,15,yy,line,.78,'-',zorder=0)
a.set_yticks([0,25,50,75,99]);a.tick_params(axis='y',pad=6)
a.set_xticks([.0002,.001,.01,.1,1,15],['0.2 ms','1 ms','10 ms','0.1 s','1 s','15 s']);a.tick_params(axis='x',pad=8)
ln(a,1,0,1,99,muted,.8,'--')
tx(f,.086,.793,'Completed trials',9.6,muted);tx(f,.342,.052,'Time budget on a logarithmic scale',9.6,muted,ha='center')
for pos,s0 in zip([.653,.846,.957],['Solver','1 s','15 s']):tx(f,pos,.793,s0,9.9,muted,'bold','left'if pos<.7 else 'center')
for i,(key,col,mk) in enumerate(zip(methods,cols,marks)):
 tt=np.sort(ss.query('status==0 and method==@key').seconds.to_numpy())
 tc=np.r_[.00015,tt,15];yc=np.r_[0,np.arange(len(tt))+1,len(tt)]
 a.step(tc,yc,where='post',lw=1.9 if i==0 else 1.5,c=col,alpha=.97)
 dot(a,1,(tt<=1).sum(),col,mk,34 if i!=2 else 58)
 dot(a,15,len(tt),col,mk,32)
 yy=.68-.105*i
 f.add_artist(Line2D([.636],[yy],marker=mk,c=col,transform=f.transFigure,ls='None',ms=5.6))
 tx(f,.657,yy,'CP-SAT' if key=='CP' else key,9.4,ink)
 tx(f,.846,yy,int((tt<=1).sum()),10,ink,ha='center');tx(f,.957,yy,len(tt),10,ink,'bold','center')
tx(f,.634,.223,'Unfinished trials remain',9.2,muted);tx(f,.634,.166,'in the denominator.',9.2,muted)
save(f,'8')

# Plate 5. A clock and a ledger are linked by the same strict threshold.
hist=pd.read_csv(g/'deadlines.csv').set_index('deadline').loc[30]
f=frame(4.55)
label(f,.015,.949,'a','Why a retained warning can expire')
tx(f,.015,.88,'One retained file, schematic timeline. A timely warning requires more than 30 days of lead.',9.6,muted)
a=axes(f,[.016,.558,.968,.273],(0,100),(-.5,2.18))
for X,lab in [(24,'Day 0'),(36,'Day 1'),(77,'Day 31')]:
 tx(a,X,1.94,lab,9.8,muted,'bold','center');ln(a,X,-.15,X,1.58,line,.9,':',zorder=.1)
for j,(y,st,co,cl,msg,result)in enumerate([(1.14,'On schedule',green,teal,'31 days','Timely'),(.02,'Held one day',orange,rust,'30 days','Too late')]):
 tx(a,.1,y,st,10.2,ink,'bold')
 xx=[24,36][j];dot(a,xx,y,co,'s',50)
 if j:ln(a,24,y,36,y,orange,1.3,':');dot(a,24,y,'white','s',35,orange)
 ln(a,xx,y,77,y,co,1.7);dot(a,77,y,ink,'o',48)
 for xr in (65,66):ln(a,xr-.32,y-.11,xr+.32,y+.11,'white',2.85,zorder=3);ln(a,xr-.25,y-.095,xr+.25,y+.095,muted,.85,zorder=4)
 tx(a,(xx+77)/2,y,msg,10.2,cl,'bold','center',bbox=dict(facecolor='white',edgecolor='none',pad=2.5))
 tx(a,83,y,result,10.1,cl,'bold')
tx(f,.249,.531,'Release',9.5,muted,ha='center');tx(f,.76,.531,'Ruling',9.5,muted,ha='center')
label(f,.015,.444,'b','Which files wait for approval?')
tx(f,.015,.376,'Normal capacity. Reopen covers 3,978 warnings on schedule. Closed covers 3,976 in every row.',9.45,muted)
a=axes(f,[.015,.02,.96,.315],(0,100),(-.5,3.8))
for xx,msg,ha in [(.2,'Files held for one day','left'),(53,'Warnings lost','center'),(82,'Reopen','center'),(96,'Net','center')]:
 tx(a,xx,3.36,msg,9.45,muted,'bold',ha)
for i,(row,word) in enumerate([('admit_plus1','New admissions only'),('batch_plus1','Changed batches'),('all_plus1','All Reopen batches')]):
 y=2.27-i*1.11
 v0=int(hist[row]);loss=int(hist.Reopen)-v0
 tx(a,.2,y,word,9.65,ink,'bold' if i==1 else 'normal')
 xx=np.arange(18)*1.75+34+(np.arange(18)//5)*.62
 for j in range(18):
  dot(a,xx[j],y,(orange if j<loss else '#EDF2F4'),'o',35,'white')
 tx(a,71.55,y,loss,10,rust if loss else muted,'bold','right')
 tx(a,82,y,f'{v0:,}',10,ink,'normal','center')
 tx(a,96,y,signed(v0-hist.Closed),10.5,rust if v0<hist.Closed else teal,'bold','center')
save(f,'1')
