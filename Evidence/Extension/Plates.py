"""Vector plots from grouped historical results."""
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
f=frame(4.56)
label(f,.016,.955,'a','Reopen alone waits one day on changed batches')
tx(f,.016,.888,'Reopen minus Closed. Dots mark zero. If both wait on changed batches, the net gain stays at +2.',9.6,muted)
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
  stamp=pd.Timestamp(d.month[j]);st=stamp.strftime('%b %Y')
  tx(a,j+(-.58 if st=='Apr 2016' else .57 if st=='Oct 2017' else 0),2.46 if d.gain[j]!=0 else -.87,st,8.35,muted,'normal','center')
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
save(f,'S12')
q=pd.read_csv(g/'history_checks.csv').query('flag==1').sort_values('nseat')
assert q.loss31.iloc[36:].sum()==10 and q.loss31.iloc[:36].sum()==0
