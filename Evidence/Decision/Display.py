"""Dated calibration and queue comparisons."""
from Model import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
out=src.parent/'Source'
ink='#375874';blue='#426da0';teal='#137d75';rust='#b85630';grid='#d3e1e6';gray='#466271'
plt.rcParams.update({'font.family':'Arial','font.size':9.5,'axes.labelcolor':gray,'xtick.color':gray,'ytick.color':gray,
    'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,
    'axes.titleweight':'bold','axes.titlecolor':ink,'axes.titlesize':10.6,'pdf.fonttype':42,'xtick.major.size':0,'ytick.major.size':0})
def finish(f,i):
    f.savefig(out/f'Figure_{i}.pdf',metadata={'CreationDate':None,'ModDate':None,'Creator':'Matplotlib, grouped evidence'})
    plt.close(f)
def add(f,x,y,text,size=9,col=gray,bold=False,ha='left'):
    f.text(x,y,text,color=col,weight='bold' if bold else 'normal',fontsize=size,va='center',ha=ha)
def block(f,x,y,w,h):
    a=f.add_axes([x,y,w,h]);a.grid(axis='y',color=grid,lw=.65);a.set_axisbelow(True)
    return a
def calibration():
    df=pd.read_csv(here/'ForecastChecks.csv').query("pop=='history' and model in ['grade','slope']").copy()
    df['year']=df.stamp.str[:4].astype(int)
    g=df.groupby(['model','year'])[['events','expected']].sum()
    f=plt.figure(figsize=(7.06,3.38))
    add(f,.012,.934,'A    Openings relative to the forecast',10.6,ink,True)
    add(f,.544,.934,'B    Timely warnings during a hold',10.6,ink,True)
    add(f,.012,.836,'180 screens with mature training data',9.2)
    add(f,.544,.836,'Timely warnings, all 184 screens',9.2)
    a=block(f,.069,.22,.396,.475);a.set(xlim=(2011.6,2026.3),ylim=(0,2.1))
    a.set_xticks([2012,2016,2020,2023,2026],['2012','2016','2020','2023','2026']);a.set_yticks([0,.5,1,1.5,2])
    a.axhline(1,c=ink,lw=.82,ls=(0,(3,3)))
    for name,c,m,ls in [('grade',blue,'o','-'),('slope',teal,'D','--')]:
        x=g.loc[name];o=x.events/x.expected
        a.plot(o.index,o,c=c,ls=ls,marker=m,ms=4,mec='white',mew=.4,lw=1.45)
        if o.max()>=2.05:a.set_ylim(0,o.max()*1.07)
    add(f,.071,.751,'    Original grade',8.9,blue,True)
    add(f,.276,.751,'    Recalibrated',8.9,teal,True)
    add(f,.265,.062,'Screening year',9.0,ha='center')
    h=pd.read_csv(here/'Thresholds.csv').query("pop=='history' and lead==30 and wait<=7").groupby('wait')[['queued','select']].sum()
    for x,m,c in [(.076,'o',blue),(.281,'D',teal)]:f.add_artist(plt.Line2D([x],[.751],transform=f.transFigure,color=c,marker=m,ms=4.1,ls='None'))
    a=block(f,.615,.22,.345,.48);a.set(xlim=(-.28,7.38),ylim=(3832,3999));a.set_xticks(range(8))
    a.set_yticks([3850,3900,3950,4000],['3,850','3,900','3,950','4,000'])
    a.plot(h.index,h['select'],c=teal,ls='--',lw=1.5)
    a.plot(h.index,h.queued,c=rust,marker='o',mec='white',mew=.4,ms=4.8,lw=1.55)
    a.text(2.0,3972,'Reselect now   3,960',c=teal,fontsize=9,weight='bold')
    a.text(.15,3860,'Keep and wait',color=rust,fontsize=9,weight='bold')
    a.text(5,3839,'3,856',c=rust,fontsize=9.3,weight='bold')
    add(f,.782,.062,'Days on hold for 94 over-limit lists',9.0,ha='center')
    finish(f,4)
if __name__=='__main__':
    calibration()
