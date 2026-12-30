"""Decision-boundary and numerical certificate figures. No sampled or simulated marks."""
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd,numpy as np
root=Path(__file__).resolve().parent;d=root/'tables'
out=Path(sys.argv[1]) if len(sys.argv)>1 else root.parents[1]/'Source'
out.mkdir(exist_ok=True,parents=True)
teal='#127e79';red='#b95630';ink='#375874';grey='#D1DDDF';muted='#496377'
matplotlib.rcParams.update({'font.family':['Arial','DejaVu Sans'],'font.size':9.35,'text.color':ink,'axes.labelcolor':ink,'xtick.color':muted,'ytick.color':muted,'axes.spines.top':False,'axes.spines.left':False,'axes.spines.right':False,'axes.edgecolor':'#879DA7','pdf.fonttype':42,'axes.axisbelow':True,'ytick.major.size':0,'xtick.major.size':3})
def read(n):return pd.read_csv(d/(n+'.csv'))
def save(f,x):
 f.savefig(out/f'Figure_{x}.pdf',metadata={'CreationDate':None,'ModDate':None,'Creator':'Matplotlib / decision records'})
 plt.close(f)
def label(f,x,y,t,c=ink,sz=10.4,bold=True,ha='left'):
 f.text(x,y,t,color=c,ha=ha,va='center',weight='bold' if bold else 'normal',fontsize=sz)
def head(f,t1,t2,x=.5):
 for pos,letter,t in [(0.007,'A',t1),(x,'B',t2)]:
  label(f,pos,.933,letter,teal,11.4);label(f,pos+.031,.933,t)
f=plt.figure(figsize=(8.55,3.1))
head(f,'Extra approvals under Amended','Ceilings that change a release',.492)
a=f.add_axes([.052,.207,.378,.537]);z=read('GridMax').query("pop=='history'")
a.grid(axis='y',color=grey,lw=.6);a.plot(z.pct,z.delta,color=teal,lw=1.55)
a.axvline(90,color=muted,ls=(0,(2,2)),lw=.8)
a.set(xlim=(0,100),ylim=(0,80),yticks=[0,20,40,60,80],xlabel='Revision capacity (%)')
assert z.loc[z.pct.isin([39,90]),'delta'].tolist()==[73,8] and int(z.delta.max())==73
a.scatter([39,90],[73,8],s=29,c=[teal,red],edgecolor='white',linewidth=.6,zorder=4)
a.annotate('73',xy=(39,73),xytext=(28,69),color=teal,weight='bold',fontsize=9)
a.annotate('8 at 90%',xy=(90,8),xytext=(76,55),arrowprops=dict(arrowstyle='-',color=red,lw=.8),weight='bold',color=red,bbox=dict(fc='white',ec='none',pad=.3),fontsize=9.4,ha='left')
b=f.add_axes([.635,.207,.344,.537]);w=read('Six').sort_values(['year','cohort'])
b.set(xlim=(-.2,23),ylim=(5.65,-.6),yticks=range(6),xticks=[0,3,6,9,12,15,18,21],xlabel='Common ceiling on extra approvals')
b.set_yticklabels([str(v.year)+'  '+v.cohort for v in w.itertuples()],fontsize=9.2)
b.axvspan(20.55,21.45,color='#F5DDCA',lw=0)
for j,t in enumerate(w.itertuples()):
 b.axhline(j,color=grey,lw=.6,zorder=1)
 for x in range(t.exact,t.amended):b.scatter(x,j,s=35,color=red if x==21 else teal,zorder=4,marker='D' if x==21 else 'o',edgecolor='white',linewidth=.5)
label(f,.038,.818,'Total above the minimum across 184 screens',muted,9,False)
label(f,.523,.818,'At 90% capacity, a ceiling of 21 affects two screens',muted,9,False)
save(f,2)
