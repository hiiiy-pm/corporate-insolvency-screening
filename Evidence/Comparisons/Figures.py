"""Figures and timing diagnostics from grouped data."""
from pathlib import Path
import argparse
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,pandas as pd
parser=argparse.ArgumentParser()
parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent/'Data')
d=parser.parse_args().out
matplotlib.rcParams.update({'font.family':['Arial','DejaVu Sans'],'font.size':9,'text.color':'#172F41',
'axes.labelcolor':'#354B5E','xtick.color':'#3D5563','ytick.color':'#3D5563','axes.spines.top':False,
'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#79919A','pdf.fonttype':42,
'axes.axisbelow':True,'savefig.dpi':270,'axes.titlepad':12,'xtick.major.size':3,'ytick.major.size':0})
teal='#127e79'; red='#b95630'; ink='#375874'; muted='#4F6371'; grey='#CAD9DF'
def publish(f,name):
    dest=d.parents[2]/'Source'
    dest.mkdir(exist_ok=True)
    num={'Capacity':'S17','Outcomes':3}.get(name,name)
    f.savefig(dest/f'Figure_{num}.pdf',facecolor='white',metadata={'CreationDate':None,'ModDate':None,'Creator':'Matplotlib / grouped records'})
    plt.close(f)
def title(ax,c,t):
    ax.text(-.01,1.07,c,transform=ax.transAxes,color=teal,weight='bold',fontsize=11)
    ax.text(.072,1.07,t,transform=ax.transAxes,color=ink,weight='bold',fontsize=10.5)
x=pd.read_csv(d/'Capacity.csv').query("pop=='history'").set_index('pct').sort_index()
assert list(x.index)==list(range(101))
f,axs=plt.subplots(1,2,figsize=(8.3,3.39));f.subplots_adjust(left=.066,right=.974,bottom=.19,top=.73,wspace=.19)
for ax,lab,name,field,top,step in zip(axs,['A','B'],['Approvals above the minimum','Screens needing more approvals'],['gap','affected'],[360,80],[90,20]):
    title(ax,lab,name)
    ax.grid(axis='y',c=grey,lw=.6)
    for z,col,ls,n in [('price',red,(0,(3,1.6)),'Price-supported plans only'),('amended',teal,'-','Supported plans with further approvals')]:
        v=x[z+'_'+field];ax.plot(x.index,v,c=col,lw=1.6,ls=ls,label=n)
        ax.scatter([90],[v.loc[90]],s=18,color=col,zorder=4,edgecolor='white',linewidths=.5)
    ax.axvline(90,ls=(0,(2,2)),c=muted,lw=.95)
    ax.set(ylim=(0,top),yticks=np.arange(0,top+1,step),xlim=(0,100),xticks=[0,20,40,60,80,100],xlabel='Immediate revision capacity (%)')
    ax.text(87,top*.881,'90% capacity',ha='right',color=muted,fontsize=9.6)
    for y,z,col in [(.751,'price',red),(.648,'amended',teal)]:
        val=x.loc[90,z+'_'+field]
        ax.text(87,top*y,str(val)+(' approvals' if field=='gap' else ' screens'),ha='right',color=col,fontsize=9.6,weight='bold',bbox={'fc':'white','ec':'none','pad':.2})
f.legend(*axs[0].get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.5,1.002),ncol=2,frameon=False,fontsize=9.6,handlelength=2.8)
publish(f,'Capacity')
q=pd.read_csv(d/'Summary.csv').query("pop=='history' and ordering=='input'").set_index('rule')
st=pd.read_csv(d/'Strata.csv').query("rule=='Exact'").set_index('status').loc[['below','equal','above']]
f,axs=plt.subplots(1,2,figsize=(8.65,3.78),gridspec_kw={'width_ratios':[.89,1.11]})
f.subplots_adjust(left=.115,right=.98,bottom=.185,top=.756,wspace=.395)
a,b=axs;title(a,'A','Warnings lost and gained');title(b,'B','Lowest loss with local choice')
a.grid(axis='x',c=grey,lw=.65)
for shift,col,field,name in [(-.164,red,'lost','Lost'),(.164,teal,'gained','Gained')]:
    aa=a.barh(np.arange(3)+shift,st[field],.25,color=col,label=name)
    for bar,v in zip(aa,st[field]):
        a.text(v+.8,bar.get_y()+.13,str(v),va='center',ha='left',color=col,weight='bold')
a.set(yticks=np.arange(3),yticklabels=[s+'\n('+str(n)+' screens)' for s,n in zip(['Lower','Equal','Higher'],st.one)],xlim=(0,41),ylim=(2.55,-.55),xticks=[0,10,20,30,40],xlabel='Timely warnings compared with Keep')
a.tick_params(axis='y',labelsize=8.5,pad=6)
a.text(-.01,1.293,'Forecast score relative to Keep',transform=a.transAxes,fontsize=9.1,color=muted)
a.legend(ncol=2,loc='lower left',bbox_to_anchor=(0,1.152),borderaxespad=0,frameon=False,handlelength=1.35,columnspacing=1.4,fontsize=9)
# The six fixed plans compete with local choices. Only the rule on the lower envelope is drawn.
limits=d.parents[1]/'Limits'
envelope=pd.read_csv(limits/'robustness/Envelope.csv')
envelope=envelope[envelope['pop']=='history']
assert len(envelope)==9
b.text(-.01,1.293,'Order within sets of tied scores',transform=b.transAxes,fontsize=9.1,color=muted)
b.text(-.01,1.16,'Breakpoints in pounds per warning',transform=b.transAxes,fontsize=9.1,color=muted)
b.set(xlim=(0,2200),ylim=(2.46,-.67),yticks=[0,1,2],yticklabels=['Input','Key','Finer'],xticks=[0,500,1000,1500,2000],xlabel='Value per timely warning (£)')
b.tick_params(axis='y',labelsize=8.6,pad=5)
for i,order in enumerate(['input','tie','fine']):
    for row in envelope[envelope.order==order].itertuples():
        lo=row.from_GBP; hi=row.to_GBP if pd.notna(row.to_GBP) else 2200
        col={'Keep':ink,'Mix650':teal,'Mix0':red,'Cost':'#DEE8EF'}[row.rule]
        b.barh(i,hi-lo,.44,left=lo,color=col,edgecolor='white',linewidth=.7)
        if lo:b.text(lo,i-.28,f'{lo:,.2f}',ha='center',va='bottom',fontsize=8.5,color=muted)
        b.text((lo+hi)/2,i,{'Mix650':'Mix 6.50','Mix0':'Mix 0'}.get(row.rule,row.rule),ha='center',va='center',weight='bold',fontsize=8.6,color=ink if row.rule=='Cost' else 'white')
publish(f,'Outcomes')


# The small example illustrates set distances; all other panels use grouped counts.
from matplotlib.patches import Rectangle,FancyBboxPatch
def rect(f,x,y,w,h,c):
    f.add_artist(Rectangle((x,y),w,h,transform=f.transFigure,color=c,lw=0,zorder=-2))
def tx(f,x,y,lab,sz=9.6,c=ink,weight='normal',ha='left'):
    f.text(x,y,lab,color=c,va='center',ha=ha,fontsize=sz,weight=weight)
def heads(f,left,right):
    for X,C,L in [(.012,'A',left),(.522,'B',right)]:
        tx(f,X,.937,C,11,teal,'bold');tx(f,X+.034,.937,L,10.9,ink,'bold')
def get(n):return pd.read_csv(d.parent.parent/'Bilateral'/(n+'.csv'))
f=plt.figure(figsize=(7.45,3.18))
heads(f,'Three lists for four slots','The first feasible budget')
tx(f,.012,.809,'Illustrative firm identifiers',9.3,muted)
txt=['Scheduled  L','Official  S','Reviewed  T']
sets=[{1,2,3,4},{1,2,3,5},{1,3,5,7}]
a=f.add_axes([.172,.33,.291,.399]);a.axis('off');a.set(xlim=(.5,6.5),ylim=(-.5,2.5))
for row,U in enumerate(sets):
    tx(f,.013,.663-.133*row,txt[row],9.5,ink,'bold')
    for col,k in enumerate([1,2,3,4,5,7]):
        cl=('#DAE7F3' if k<=4 else '#B9E1D9' if k==5 else '#F7D4BE') if k in U else '#F0F4F7'
        a.add_patch(FancyBboxPatch((col+.58,2-row-.37),.84,.74,boxstyle="round,pad=.01,rounding_size=.06",linewidth=0,facecolor=cl))
        if k in U:a.text(col+1,2-row,str(k),color=ink,weight='bold',va='center',ha='center',fontsize=10.5)
assert [len(sets[i]-sets[j]) for i,j in [(1,0),(2,1),(2,0)]]==[1,1,2]
tx(f,.014,.247,'1 revision',9.4,teal,'bold');tx(f,.152,.247,'1 exception',9.4,red,'bold');tx(f,.321,.247,'2 moves',9.4,ink,'bold')
tx(f,.014,.122,'Firm 5 enters the official list.',9.3,muted)
tx(f,.014,.044,'Firm 7 needs a separate approval.',9.3,muted)
z=pd.read_csv(d/'April.csv').set_index('j').loc[10:15]
limit=int(z.capacity.iloc[0])
tx(f,.522,.809,'April 2022   /   official revisions needed',9.3,muted)
a=f.add_axes([.603,.225,.376,.467])
a.set(xlim=(9.78,15.26),ylim=(3362,3476),xticks=range(10,16),yticks=[3375,3405,3435,3465],yticklabels=['3,375','3,405','3,435','3,465'])
a.axhspan(3362,limit,fc='#ECF6F3',zorder=-2)
a.axhline(limit,ls=(0,(3,2)),color=muted,lw=.85)
a.plot(z.index,z.revisions,lw=1.25,c=ink)
for j,row in z.iterrows():
    cl=teal if row.supported else red
    a.scatter(j,row.revisions,c=cl,s=35,marker='o' if row.supported else 'D',edgecolor='white',lw=.75,zorder=4)
for j,dx,dy in [(11,-.30,15),(12,.30,-20),(14,.08,13)]:
    a.text(j+dx,z.loc[j,'revisions']+dy,f"{z.loc[j,'revisions']:,}",ha='center',fontsize=8.8,weight='bold',color=teal if j!=12 else red)
a.text(15.15,limit+6,'Limit',ha='right',fontsize=8.4,color=muted)
tx(f,.79,.075,'Additional approvals above 46',9.3,muted,ha='center')
publish(f,1)
f=plt.figure(figsize=(7.45,3.22))
heads(f,'Can the team release on time?','The same count, different firms')
q=get('ChannelSummary').query('basis=="benchmark" and pct==90')
tx(f,.012,.816,'184 historical screens   /   90% capacity',9.3,muted)
colors=['#a5c5e0','#82cabc','#f4bc99']
for x0,cl,t in zip([.012,.136,.357],colors,['Both','Reselection only','Neither']):
    rect(f,x0,.695,.018,.038,cl);tx(f,x0+.026,.714,t,9)
for i,row in enumerate(q.itertuples()):
    y=.59-.181*i;back=.012
    tx(f,back,y,'γ = '+['0','0.5','1'][i],9.45,ink,'bold')
    tx(f,.466,y,f'{row.fixed_ok}  /  {row.rescued}  /  {row.neither}',9.45,ink,'normal','right')
    for n,cl in zip([row.fixed_ok,row.rescued,row.neither],colors):
        if n:rect(f,back,y-.097,.455*n/184-.001,.057,cl);back+=.455*n/184
tx(f,.012,.048,'Both reselecting rules agree on release.',9.2,muted)
u=get('ArticleRelease').query("group=='April' and share==90").iloc[0]
assert (u.both,u.only_fixed,u.only_reselected)==(18,1,1)
tx(f,.522,.816,'April intake   /   timely warnings',9.3,muted)
a=f.add_axes([.517,.329,.474,.38]);a.axis('off');a.set(xlim=(-1.1,10.1),ylim=(-1.15,2.95))
for xx,ww,clr,dy in [(-.86,9.37,red,-.02),(.41,9.42,teal,.45)]:
    a.add_patch(FancyBboxPatch((xx,-.61+dy),ww,2.31,boxstyle='round,pad=.08,rounding_size=.28',fill=False,lw=1.3,edgecolor=clr))
for r in range(2):a.scatter(np.linspace(.93,8.0,9),np.array([.35+r*.78]*9),s=39,facecolor='#94b7d4',edgecolor='white',lw=.5)
a.scatter([-.22],[.59],s=52,marker='s',c=red);a.scatter([9.16],[.98],s=58,marker='D',c=teal)
tx(f,.524,.716,'Keep   19',9.8,red,'bold');tx(f,.982,.716,'Reselect   19',9.8,teal,'bold','right')
tx(f,.525,.335,'1 only',9,red,'bold');tx(f,.755,.335,'18 shared',10,ink,'bold','center');tx(f,.98,.335,'1 only',9,teal,'bold','right')
rect(f,.522,.244,.46,.004,grey)
tx(f,.524,.161,'Extra approvals',9.4,ink);tx(f,.826,.161,f'{u.extra_fixed:,}',10.3,red,'bold','right');tx(f,.98,.161,f'{u.extra_reselected:,}',10.3,teal,'bold','right')
om=pd.read_csv(d.parent.parent/'Release/tables/Cases.csv').query("pop=='vintage' and key!='C_6'")
assert len(om)==13 and om.keep.sum()==8 and om.exact.sum()==5
tx(f,.524,.05,'Excluding largest group',9.0,ink)
tx(f,.826,.05,str(om.keep.sum()),10,red,'bold','right')
tx(f,.98,.05,str(om.exact.sum()),10,teal,'bold','right')
publish(f,'S18')
f=plt.figure(figsize=(7.45,3.0));heads(f,'Pairwise comparisons','Holding the initial leader')
v=get('DailyPairs');n=int(v.unequal.iloc[0])
tx(f,.012,.815,'April intake   /   30 rules',9.3,muted)
aa=f.add_axes([.016,.21,.448,.49]);aa.set(xlim=(0,535),ylim=(-.5,2.5));aa.axis('off')
for j,(lab,val,cl) in enumerate([('All pairs',435,'#a5c5e0'),('Different assignments',int(v.any_change.iloc[0]),'#83c8b9'),('Different warning counts',n,'#f3be9c')]):
    aa.barh(2-j,val,height=.33,color=cl);aa.text(0,2.29-j,lab,color=ink,va='center',fontsize=9.4)
    aa.text(val+10,2-j,str(val),va='center',color=ink,fontsize=9.4,weight='bold')
tx(f,.013,.075,'One day-31 ruling recurs in 408 pairs.',9.2,muted)
tx(f,.522,.815,'216 pairs with unequal initial counts',9.3,muted)
a=f.add_axes([.596,.231,.377,.474]);a.set(xlim=(0,30),ylim=(-2,218))
xx=np.r_[0,v.days];fall=np.r_[0,v.fall];tie=np.r_[0,v.erased]
a.fill_between(xx,0,fall,step='post',color='#f7c5a8');a.fill_between(xx,fall,fall+tie,step='post',color='#d9e6f6');a.fill_between(xx,fall+tie,n,step='post',color='#9ad5c8')
a.step(xx,fall,where='post',c=red,lw=1.05);a.step(xx,fall+tie,where='post',c=ink,lw=1.05)
a.set_xticks([1,7,14,19,27]);a.set_yticks([0,176,216])
for X,Y,T in [(9.6,82,'176 tied'),(24.6,76,'176\nbehind'),(9.5,188,'40 ahead')]:a.text(X,Y,T,ha='center',c=ink,weight='bold',fontsize=9.2)
tx(f,.79,.066,'Extra days on changed batches',9.3,muted,ha='center')
publish(f,'S16')
