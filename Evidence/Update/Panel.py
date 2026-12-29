"""Render the exploratory quota experiment from grouped counts."""
from pathlib import Path
import pandas as pd,numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
p=Path(__file__).resolve().parent
out=p.parents[1]/'Source'
out.mkdir(exist_ok=True)
d=pd.read_csv(p/'Flex.csv')
assert len(d)==486
g=d.groupby(['pct','tier','price'])[['k','changed','gain','lost','closed','reopen']].sum()
assert (g.gain-g.lost==g.reopen-g.closed).all()
ink='#2F4A60';slate='#536D80';teal='#24796F';orange='#A75833'
cmap=LinearSegmentedColormap.from_list('mild',['#F1F7FA','#DCEEF0','#BADFD9','#92CFC2'])
plt.rcParams.update({'pdf.fonttype':42,'font.family':'DejaVu Sans','text.color':ink,'font.size':8.2,'axes.titlecolor':ink})
fig,axs=plt.subplots(1,3,figsize=(7.05,2.06))
fig.subplots_adjust(left=.113,right=.995,bottom=.165,top=.78,wspace=.14)
maximum=g.changed.max()
for j,(pct,ax) in enumerate(zip([5,10,15],axs)):
 ax.set(xlim=(0,3),ylim=(0,3));ax.axis('off')
 ax.set_title('ABC'[j]+'   '+str(pct)+'%  ·  '+format(int(g.loc[pct,0,0].k),',')+' slots',fontweight='bold',loc='left',fontsize=9.1,pad=10)
 for tier in range(3):
  y=2-tier
  if j==0:ax.text(-.09,y+.5,['Minimum','Midpoint','Direct'][tier],ha='right',va='center',fontsize=8,color=slate)
  for price in range(3):
   rec=g.loc[pct,tier,price]
   ax.add_patch(Rectangle((price+.017,y+.036),.966,.928,fc=cmap(float(rec.changed)/maximum),lw=0))
   change=int(rec.gain-rec.lost)
   ax.text(price+.5,y+.5,str(int(rec.changed)),ha='center',va='center',fontsize=9.5,color=ink,fontweight='bold'if change else 'normal')
   if change!=0:ax.text(price+.975,y+.8,('+' if change>0 else '−')+str(abs(change)),fontsize=6.7,ha='right',va='center',color=teal if change>0 else orange,fontweight='bold')
   if tier==2:ax.text(price+.5,-.11,['Free','Base','Double'][price],fontsize=7.9,color=slate,ha='center',va='top')
   if pct==10 and tier==0 and price==1:
    ax.add_patch(Rectangle((price+.024,y+.05),.952,.90,fc='none',ec='#4682B4',lw=1.25))
fig.savefig(out/'Quotas.pdf',bbox_inches='tight',pad_inches=.045,metadata={'CreationDate':None,'ModDate':None})
plt.close(fig)