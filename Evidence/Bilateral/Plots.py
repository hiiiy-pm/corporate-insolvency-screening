"""Create the main release comparisons and supporting panels from the grouped evidence."""
from pathlib import Path
import pandas as pd,numpy as np
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle, Circle
p=Path(__file__).resolve().parent;dest=p.parent.parent/'Source';dest.mkdir(exist_ok=True)
def rd(k):return pd.read_csv(p/(k+'.csv'))
mpl.rcParams.update({'font.family':'Arial','font.size':9.6,'pdf.fonttype':42,'axes.linewidth':.7,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'xtick.major.size':0,'ytick.major.size':0,'xtick.major.pad':4,'ytick.major.pad':4,'axes.unicode_minus':True})
ink='#374F66';gray='#52697C';sea='#288F85';rust='#C86D46';blue='#728CB7';lav='#9485B1';gold='#E39B69';pale='#E4F4F1';peach='#FCEDE4';line='#D8E4EA';ice='#F2F6FA';white='#FFFFFF'
def frame(h):
 global f
 f=plt.figure(figsize=(7.06,h),facecolor=white)
def tx(x,y,lab,sz=9.5,c=ink,w='normal',ha='left',**kw):
 f.text(x,y,lab,va='center',ha=ha,fontsize=sz,color=c,weight=w,**kw)
def rect(x,y,w,h,c):f.add_artist(Rectangle((x,y),w,h,transform=f.transFigure,fc=c,ec='none',zorder=-1))
def ax(box,xx,yy):
 a=f.add_axes(box);a.set(xlim=xx,ylim=yy);a.tick_params(colors=gray,labelsize=8.8)
 return a
def head(x,text,tag):
 tx(x,.937,tag,11,sea,'bold');tx(x+.038,.937,text,10.4,ink,'bold')
def save(i):
 f.savefig(dest/('Figure_'+str(i)+'.pdf'),metadata={'CreationDate':None,'ModDate':None,'Creator':'Matplotlib / grouped results'})
 plt.close(f)
def num(x):
 return ('%+.2f'%x).rstrip('0').rstrip('.').replace('-','−').replace('+0','0') if abs(x)>1e-7 else '0'
def vgrid(a,xs):
 for v in xs:a.axvline(v,color=line,lw=.7,zorder=0)
def panel3():
 frame(3.28);head(.012,'What average rates identify','A');head(.510,'When Reopen covers fewer','B')
 tx(.014,.833,'Identified ranges, not confidence intervals',9.05,gray)
 g=rd('GapBounds').query('days==0 and slack==1 and pi==.5')
 a=ax([.196,.209,.269,.533],[-9.7,13.5],[-.55,3.55]);a.axvspan(-9.6,0,color='#fdf3eb')
 a.axvline(0,c='#93a7b5',lw=.85,ls='--')
 for n,(d,k)in enumerate([(0,0),(0,1),(.05,1),(.2,1)]):
  v=g[(g.delta==d)&(g.order==k)].iloc[0];y=3-n;x1,x2=v.low,v.high
  a.plot([x1,x2],[y,y],lw=3.2,c='#96cabf',solid_capstyle='round')
  a.scatter([x1,x2],[y,y],c=sea,s=23,zorder=4)
  for x in set([x1,x2]):a.text(x,y+.125,num(x),ha='center',va='bottom',color=ink,fontsize=8.75)
  ypos=.209+.533*(y+.55)/4.1
  tx(.014,ypos,'Free' if not k else 'Ordered',8.95,gray)
  tx(.18,ypos,f'{d:.0%}',9,ink,'bold','right')
 a.set_xticks([-8,0,12]);a.set_yticks([])
 tx(.017,.047,'Rows give the mean gap in hold rates',8.8,gray)
 q=rd('Cases').query('days==0').pivot(index='law',columns='rule',values='loss')*100
 labs=['Uniform','By slots','By changes']
 tx(.512,.833,'Probability of a loss at fixed marginal rates',9.05,gray)
 xs=[.645,.74,.837,.932]
 for x,col in zip(xs,['High','Indep.','Low','Date']):tx(x,.711,col,8.85,gray,'bold','center')
 for i,name in enumerate(['Equal','Slots','Names']):
  y=.596-.154*i;tx(.505,y,labs[i],8.35,ink)
  for x,col in zip(xs,['paired','separate','opposite','daily']):
   v=q.loc[col,name];shade=np.array([.949,.971,.98])*(1-v/47)+np.array([.979,.755,.616])*v/47
   rect(x-.045,y-.062,.09,.124,mpl.colors.to_hex(shade))
   tx(x,y,f'{v:.1f}%',8.95,ink,'bold'if v>30 else 'normal','center')
 tx(.514,.131,'High / Low = extreme joint hold rates',8.7,gray)
 tx(.514,.05,'Date uses one common draw per day',8.7,gray)
 save('S13')
def panel4():
 frame(3.38);head(.012,'Decisions changed by missing information','A');head(.62,'Audits that settle the choice','B')
 u=rd('Deleted').groupby('method').sum(numeric_only=True)
 v=rd('AuditOrder').groupby(['order','k']).sum(numeric_only=True)
 a=ax([.277,.174,.256,.635],[-.5,37],[-.45,6.5]);a.set_yticks([]);a.set_xticks([0,10,20,30],['0','10','20','30%']);vgrid(a,[0,10,20,30])
 for i,(m,n)in enumerate([('Substitutions','Changed files only'),('Averages','Policy averages'),('Size','Two workload classes'),('Logs10','10 records per rate'),('Logs50','50 records per rate'),('Logs200','200 records per rate'),('Exposure','Exact rates and counts')]):
  val=100*u.loc[m,'wrong']/u.loc[m,'reps'];y=6-i;c=[rust,rust,rust,blue,blue,blue,sea][i]
  a.plot([0,val],[y,y],color=c,lw=2.8,alpha=.58);a.scatter(val,y,s=29,c=c,zorder=3,edgecolor=white,lw=.55);tx(.016,.174+.635*(y+.45)/6.95,n,9.25)
  a.text(val+1.6,y,f'{val:.1f}%',color=ink,va='center',fontsize=9.0,clip_on=False)
 tx(.012,.034,'18,000 simulated histories   /   9 designs',8.8,gray)
 b=ax([.679,.174,.284,.624],[2,29],[-3,104]);b.set_xticks([3,7,14,28]);b.set_yticks([0,50,100],['0','50','100%'])
 for z in [0,50,100]:b.axhline(z,color=line,lw=.8)
 for c,mark,n in [(sea,'o','Exposure'),(blue,'s','Size'),(rust,'^','Uniform')]:
  q=v.loc[n];yy=100*q.decisive/q.n
  b.plot(q.index,yy,c=c,lw=1.7,marker=mark,markersize=5,mec=white,mew=.6)
  if n=='Exposure':b.text(9,73,'76.3%',color=c,fontsize=9.5,weight='bold')
 b.text(16,87,'Exposure',fontsize=9,color=sea);b.text(21,44,'Size',fontsize=9,color=blue);b.text(9,22,'Random',fontsize=9,color=rust)
 tx(.81,.034,'Exact rate pairs, equal cost',8.9,gray,ha='center')
 save('S14')
def panel6():
 frame(3.35);head(.012,'Secondary assignment objective','A');head(.55,'Certificates out of 99 trials','B')
 src=[pd.read_csv(p.parent/'Extension/Interleaved.csv'),rd('RepeatRace')]
 names=['Core','Binary','Grouped','CP'];colors=[sea,blue,lav,rust]
 a=ax([.069,.211,.39,.55],[.001,17],[-3,104]);a.set_xscale('log');a.tick_params(which='minor',length=0);a.set_xticks([.001,.01,.1,1,15],['.001','.01','.1','1','15'])
 for y in [0,25,50,75,99]:a.axhline(y,c=line,lw=.8)
 a.set_yticks([0,25,50,75,99]);tx(.016,.824,'Repeat run   /   cumulative count',9.05,gray)
 tx(.58,.823,'First run',9,blue,'bold');tx(.82,.823,'Repeat run',9,sea,'bold')
 from matplotlib.lines import Line2D
 for xx,cl,fc in [(.562,blue,white),(.803,sea,sea)]:f.add_artist(Line2D([xx],[.823],marker='o',ms=4.85,markeredgecolor=cl,markerfacecolor=fc,linewidth=0,transform=f.transFigure))
 b=ax([.704,.193,.257,.546],[56,104],[-.5,3.5]);b.set_yticks([]);b.set_xticks([60,75,90,99]);vgrid(b,[60,75,90,99])
 for i,(n,c)in enumerate(zip(names,colors)):
  y=3-i;tt=[v[(v.method==n)&(v.status==0)]for v in src];k,l=map(len,tt)
  tm=sorted(tt[1].seconds)
  a.step([.00001,*tm,16],[*range(l+1),l],where='post',c=c,alpha=.95,lw=1.65,ls=['-','--',':','-.'][i])
  a.plot([tm[-1]],[l],marker='os^D'[i],ms=4.7,c=c,mew=.4,mec='white')
  tx(.55,.193+.546*(y+.5)/4,['Core','Binary','Grouped','CP-SAT'][i],9.5,c,'bold')
  f.add_artist(Line2D([.497,.537],[.193+.546*(y+.5)/4]*2,transform=f.transFigure,color=c,lw=1.7,ls=['-','--',':','-.'][i]))
  b.plot([k,l],[y]*2,color='#a4b7c1',lw=2)
  b.scatter([k],[y],s=47,edgecolor=blue,facecolor='white',lw=1.15,zorder=2)
  b.scatter([l],[y],s=32,edgecolor=white,facecolor=sea,lw=.7,zorder=3)
  b.text(k-2.8,y,str(k),ha='right',va='center',color=ink,fontsize=9)
  b.text(l+2.6,y,str(l),ha='left',va='center',color=ink,fontsize=9,fontweight='bold')
 tx(.258,.042,'Seconds on a logarithmic scale',8.8,gray,ha='center')
 tx(.56,.044,'33 inputs   /   3 blocks   /   15 s limit',8.9,gray)
 save('S15')
def appendix9():
 frame(4.48);head(.012,'Who waits matters even at the same average hold rate','A')
 d=rd('../Extension/NormalRates')
 tx(.017,.847,'Hold rates, small / large',9,gray,'bold')
 tx(.274,.847,'Probability of fewer warnings',9,gray,'bold')
 tx(.978,.847,'Mean gain',9,gray,'bold','right')
 a=ax([.294,.573,.515,.226],[-3,87],[-.5,4.5]);vgrid(a,[0,20,40,60,80]);a.set_xticks([0,20,40,60,80],['0%','20%','40%','60%','80%']);a.set_yticks([])
 for i,(delta,h) in enumerate(d.groupby('delta')):
  y=4-i;xx=h.sort_values('shared').loss.to_numpy()*100;yy=.573+.226*(y+.5)/5
  tx(.034,yy,f'{.2-delta:.0%}   /   {.2+delta:.0%}',9.4,ink,'bold' if i==2 else 'normal')
  tx(.922,yy,num(h['mean'].iloc[0]),9.85,ink,'bold','center')
  a.plot([0,xx[0]],[y,y],lw=3,color='#d4e5ed',zorder=2)
  a.plot(xx[0],y+.095,'o',c=sea,ms=5.4,mew=.45,mec='white')
  a.plot(xx[1],y-.095,'D',c=rust,ms=4.5,mew=.45,mec='white')
  a.text(max(xx)+2.1,y,('{:.1f}'.format(xx[0]) if abs(xx[0]-xx[1])<.05 else '{:.1f} / {:.1f}'.format(*xx)),fontsize=8.1,va='center',color=ink,clip_on=False)
 from matplotlib.lines import Line2D
 for xx,marker,col in [(.025,'o',sea),(.262,'D',rust)]:
  f.add_artist(Line2D([xx],[.457],marker=marker,ms=5.1,linewidth=0,transform=f.transFigure,color=col))
 tx(.044,.457,'Separate draws',9.1,sea,'bold');tx(.285,.457,'Shared daily draw',9.1,rust,'bold');tx(.98,.457,'Mean rate across batches   20%',9,gray,'normal','right')
 rect(.014,.411,.965,.002,line)
 tx(.012,.37,'B',10.6,sea,'bold');tx(.051,.37,'Break-even probability for each required lead',10.3,ink,'bold')
 v=rd('../Extension/deadlines').query('15<=deadline<=60');t=v.deadline.to_numpy();prob=(v.before/v.lossday*100).to_numpy()
 a=ax([.084,.121,.874,.188],[14.3,60.7],[-2,70])
 for yy in [0,20,40,60]:a.axhline(yy,c=line,lw=.7)
 a.vlines(t,0,prob,color='#afcbd9',lw=.9)
 a.scatter(t,prob,c=blue,s=14)
 for k,xx,yy in [(30,26,54),(38,45,53)]:
  val=prob[t==k][0];a.scatter(k,val,c=rust,marker='D',s=26)
  a.annotate(f'{k} days, {val:.1f}%',xy=(k,val),xytext=(xx,yy),ha='center',va='center',fontsize=8.75,color=rust,weight='bold',bbox=dict(fc='white',ec='none',pad=.5),arrowprops=dict(arrowstyle='-',lw=.85,color=rust))
 a.set_yticks([0,20,40,60],['0%','20%','40%','60%']);a.set_xticks(range(15,61,5))
 tx(.52,.028,'Minimum lead in days',9.0,gray,ha='center')
 save('S9')
def appendixD():
 import json
 d=json.loads((p.parent/'Original/Data/Research_Data.json').read_bytes())['datasets']['Rankings']
 raw=pd.DataFrame(d['records'],columns=d['fields']).query("design=='Raw'")
 frame(3.30);tx(.012,.936,'Which of the new detections pass the odds test?',11.1,ink,'bold')
 for xx,c,t in [(.105,'#f0b08e','Lost'),(.261,sea,'Gained, pass'),(.486,'#a7d6ce','Gained, fail')]:
  rect(xx,.806,.022,.034,c);tx(xx+.031,.822,t,9.15,gray)
 for x,t in [(.77,'Pass'),(.88,'Gain'),(.981,'Net')]:tx(x,.821,t,9.05,gray,'bold','right')
 a=ax([.114,.093,.527,.66],[-70,96],[-.6,5.6]);a.axvline(0,color=gray,lw=.8);a.set_xticks([-60,-30,0,30,60,90]);a.set_yticks([])
 for i,r in enumerate(raw.itertuples()):
  y=5-i;yp=.093+.66*(y+.6)/6.2
  tx(.018,yp,str(r.sample),9.6,ink,'bold')
  a.barh(y,-r.lost,height=.44,color='#f0b08e')
  a.barh(y,r.ready,height=.44,color=sea);a.barh(y,r.entered_excluded,left=r.ready,height=.44,color='#a7d6ce')
  a.text(-r.lost-2,y,str(int(r.lost)),color=rust,fontsize=8.75,va='center',ha='right')
  for xx,v in zip([.77,.88,.981],[str(int(r.ready)),str(int(r.gained)),num(r.net)]):tx(xx,yp,v,9.8,(sea if r.net>=0 else rust) if xx>.95 else ink,'bold' if xx>.95 else 'normal','right')
 save('D1')
if __name__=='__main__':
 for proc in (panel3,panel4,panel6,appendix9,appendixD):proc()
