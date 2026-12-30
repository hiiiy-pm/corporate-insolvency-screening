"""Vector figures 5--8 and S19--S38. Run after the supplementary experiments."""
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib import rcParams
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Rectangle
import pandas as pd
import numpy as np
root=Path(__file__).resolve().parent
dest=Path(sys.argv[1]) if len(sys.argv)>1 else root.parents[1]/'Source'
dest.mkdir(exist_ok=True,parents=True)
ink='#375874';teal='#127e79';red='#b95429';muted='#435D71';grey='#CCDADD'
rcParams.update({'font.family':['Arial','DejaVu Sans'],'font.size':9.3,'pdf.fonttype':42,
'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#879DA7',
'axes.axisbelow':True,'ytick.major.size':0,'xtick.major.size':3,'text.color':ink,'axes.labelcolor':ink,
'xtick.color':muted,'ytick.color':muted,'xtick.labelsize':8.8,'ytick.labelsize':8.8})
def read(name):
    return pd.read_csv(root/(name+'.csv'),dtype={'key':str})
def note(x,y,t,col=muted,bold=False,sz=9.3,ha='left'):
    f.text(x,y,t,ha=ha,va='center',color=col,weight='bold' if bold else 'normal',fontsize=sz)
def header(x,s,t):
    note(x,.936,s,teal,True,11.2);note(x+.03,.936,t,ink,True,10.25)
def save(i):
    f.savefig(dest/f'Figure_{i}.pdf',metadata={'CreationDate':None,'ModDate':None,'Creator':'Matplotlib / decision analysis'})
    plt.close(f)
def axis(x,w):
    a=f.add_axes([x,.20,w,.54]);a.grid(axis='y',lw=.6,color=grey)
    return a

f=plt.figure(figsize=(8.75,3.23))
header(.008,'A','Worst search depth')
header(.318,'B','One fragile miss')
header(.652,'C','Separate intake')
note(.038,.825,'184 historical screens')
note(.348,.825,'Apr 2016 · intercept refit')
note(.682,.825,'Largest group, April 2026')
a=axis(.044,.226)
q=read('transfer/Depth')
z=q[(q['pop']=='history')&(q.model=='grade')].depth
n=[(z==0).sum(),z.between(1,2).sum(),z.between(3,15).sum()]
assert n==[74,45,65]
a.bar(range(3),n,color=[teal,teal,red],width=.62)
a.set(xlim=(-.58,2.58),ylim=(0,88),yticks=range(0,81,20),xticks=range(3),xticklabels=['0','1–2','3–15'],xlabel='Successful reductions')
for j,v in enumerate(n):a.text(j,v+2,str(v),ha='center',weight='bold')
a=axis(.368,.232)
q=read('transfer/Archive');q=q[q.j.between(18,23)]
for model,col,m in [('grade',ink,'o'),('offset',red,'s')]:
    u=q[q.model==model]
    a.plot(u.j,u.revisions,color=col,marker=m,ms=4.5,lw=1.25)
assert q.b.unique().tolist()==[1127]
a.axhline(1127,color=teal,lw=1.2,ls='--')
a.set(xticks=range(18,24),yticks=[1115,1120,1127,1130,1136],ylim=(1113,1139),xlabel='Extra approvals')
a.text(20,1135.1,'Grades',color=ink,weight='bold',fontsize=8.9)
a.text(18,1116,'Recalibrated',color=red,weight='bold',fontsize=8.9)
a.text(21.15,1128.1,'Limit',color=teal,weight='bold',fontsize=8.9)
a=axis(.693,.276)
g=read('transfer/IntakeGrid')
u=g[(g.key=='C_6')&g.b.between(1100,1196)]
assert u[u.b==1148][['A','P2','X']].values.tolist()==[[528,526,503]]
a.fill_between(u.b,u.X,u.P2,color='#F6E1D4',step='post')
a.axvline(1148,color=muted,lw=.8,ls=':')
for k,col,ls in [('A',ink,'-'),('P2',red,'--'),('X',teal,'-')]:
    a.step(u.b,u[k],where='post',color=col,ls=ls,lw=1.45)
    a.scatter([1148],[u[u.b==1148][k].iloc[0]],color=col,ec='white',lw=.45,s=24,zorder=5)
a.set(xticks=[1100,1148,1196],yticks=[480,500,520,540],xlim=(1099,1197),ylim=(474,550),xlabel='Revision capacity')
a.text(1152,539,'Menu 528',color=ink,weight='bold',fontsize=8.8)
a.text(1152,531,'Two 526',color=red,weight='bold',fontsize=8.8)
a.text(1101,484,'Minimum 503',color=teal,weight='bold',fontsize=8.8)
save(5)

f=plt.figure(figsize=(8.75,3.05))
header(.008,'A','What the search has established')
header(.551,'B','Proofs still needed')
note(.038,.822,'Status at 243 approval caps')
note(.581,.822,'All lists optimal   /   endpoints certified')
s=read('acquisition/Contrast').set_index('method')
labels=['Prior bounds','+ list reuse','+ witness only','+ bounds only','+ both']
keys=['Lines','Joint','JointPlus','Refined','RefinedPlus']
cells=[(int(x.proved),int(x.hit-x.proved),243-int(x.hit)) for x in s.loc[keys].itertuples()]
assert cells[1:3]==[(223,19,1),(224,19,0)]
note(.014,.062,'Last three rows each start from list reuse.',muted,False,8.75)
for j,lab in enumerate(['Proved','Found only','Missed']):
    note(.238+.111*j,.696,lab,muted,True,8.8,'center')
for i,(lab,row) in enumerate(zip(labels,cells)):
    y=.601-i*.104
    note(.014,y,lab,ink,False,9.45)
    for j,k in enumerate(row):
        col=[teal,ink,red][j]
        f.add_artist(Rectangle((.186+j*.111,y-.047),.104,.094,transform=f.transFigure,
                     facecolor=col,alpha=(.14 if k else .032),edgecolor='none'))
        note(.238+j*.111,y,f'{k}',col if k else muted,True,9.6,'center')
g=read('inherited/ProofCost')
assert list(g.k)==[0,1,3,6,11,21,42]
a=f.add_axes([.597,.218,.37,.43])
a.grid(axis='y',lw=.6,color=grey)
a.set(xticks=range(len(g)),xticklabels=g.k,ylim=(3.5,20.5),yticks=[6,10,12,16,19],xlabel='Earlier inequalities retained')
for i,(_,v) in enumerate(g.iterrows()):
    a.plot([i,i],[v.ideal,v.archive],color=grey,lw=2)
a.scatter(range(len(g)),g.archive,s=31,marker='s',facecolors='white',edgecolors=red,lw=1.35,zorder=4)
a.scatter(range(len(g)),g.ideal,s=17,marker='o',color=teal,zorder=5)
note(.584,.72,'Archived lines',red,True,9)
note(.771,.72,'Exact price replies',teal,True,9)
note(.559,.716,'□',red,True,12)
note(.748,.716,'●',teal,True,10)
save(6)

f=plt.figure(figsize=(8.75,3.45))
header(.008,'A','Same menu, different decisions')
header(.504,'B','Same lists, different first queries')
note(.038,.828,'Minimum moves at each cap, scale 8')

df=read('fine/StressFrontiers')
a=axis(.051,.398)
for name,col,sym in [('flat',ink,'o'),('split60',teal,'s')]:
    g=df[(df.m==8)&(df.pattern==name)&(df.d<=18)]
    assert g.loc[g.d==8,'r'].iloc[0]==(56 if name=='flat' else 52)
    a.plot(g.d,g.r,c=col,lw=1.4,marker=sym,ms=3.6)
a.plot(g.d,g.h,c=muted,lw=1.15,ls='--')
a.set(xticks=[0,4,8,12,16],yticks=[32,40,48,56,64],xlim=(-.25,18.4),ylim=(29,68),xlabel='Total approvals allowed')
a.vlines(8,29,56,color=red,lw=.95,linestyles=':')
a.scatter([8,8],[56,52],s=37,c=red,edgecolor='white',lw=.65,zorder=5)
a.text(9.1,59,'Equal gains   56',weight='bold',color=ink,fontsize=9)
a.text(1.9,34,'Price bound',weight='bold',color=muted,fontsize=8.9)
a.plot([6.9,11.5],[35,41],lw=.8,c=muted)
a.text(.55,43.4,'Split gains   52',weight='bold',color=teal,fontsize=8.9)
a.plot([5.7,7.94],[46.2,51.5],lw=.8,c=teal)
q=read('joint/Pair')
u=q[q.instance=='A'].sort_values('d')
v=q[q.instance=='B'].sort_values('d')
assert list(u.r)==[6,5,5,5,4] and list(v.r)==[6,6,5,4,4]
from fractions import Fraction as Q
# Intersect the region returning the missing witness with the prices closing
# the remaining proofs. Witness ties go to the smaller index.
def available(g):
    y=list(g.r)
    i=next(k for k in range(5) if y[k]!=g.upper.iloc[k])
    L=[(Q(y[i]-y[j],j-i),False) for j in range(i+1,5)]
    R=[Q(y[j]-y[i],i-j) for j in range(i)]
    for j in range(1,4):
        if j<i:L.append((Q(y[j]-1-y[i],i-j),True))
        if j>i:R.append(Q(y[i]+1-y[j],j-i))
    return max(L),min(R)
assert available(u)==((Q(1,3),False),Q(1,2)) and available(v)==((Q(1,2),True),Q(2,3))
for k,(lab,data,col) in enumerate([('Cap',u.d,muted),('Initial list',u.upper,ink),
                                  ('Case A',u.r,teal),('Case B',v.r,red)]):
    y=.793-.071*k
    note(.537,y,lab,col,True,9.25)
    for j,x in enumerate(data):
        X=.668+j*.071
        if k>1 and x!=u.upper.iloc[j]:
            f.add_artist(Rectangle((X-.028,y-.032),.056,.064,transform=f.transFigure,
                                    facecolor=col,edgecolor='none'))
            note(X,y,str(x),'white',True,9.4,'center')
        else:note(X,y,str(x),col,False,9.25,'center')
note(.536,.478,'Prices that finish in one request',ink,True,9.45)
c=f.add_axes([.60,.157,.35,.258])
c.set(xlim=(.28,.72),ylim=(-.45,1.45),xticks=[1/3, .5, 2/3],xticklabels=['1/3','1/2','2/3'],
      yticks=[0,1],yticklabels=['B','A'])
c.axvline(.5,ls=':',lw=1.0,color=muted)
for row,a0,b0,col in [(1,1/3,.5,teal),(0,.5,2/3,red)]:
    c.plot([a0,b0],[row,row],color=col,lw=2.75)
    c.scatter([a0,b0],[row,row],s=33,ec=col,lw=1.35,fc=[col if row else 'white','white'],zorder=4)
note(.534,.044,'Open circles exclude the endpoint.',muted,False,8.9)
factor=3.45/4.50
f.set_size_inches(8.75,4.50)
for ax in f.axes:
    x,y,ww,hh=ax.get_position().bounds
    ax.set_position([x,1-factor+factor*y,ww,hh*factor])
for text in f.texts:
    x,y=text.get_position()
    text.set_position([x,1-factor+factor*y])
for rect in f.artists:
    if isinstance(rect,Rectangle):
        rect.set_y(1-factor+factor*rect.get_y())
        rect.set_height(factor*rect.get_height())
f.add_artist(Line2D([.012,.982],[.226,.226],color=grey,lw=.8,transform=f.transFigure))
h=read('sharing/Windows')
hist=h[(h.key=='T3O2017')&(h.seed=='ends')].iloc[0]
p=read('sharing/Responses')
p=p[(p.key==hist.key)&(p.seed=='ends')]
r=p[p.rule=='naive'].returned.to_list()
assert r==[26,24,23,22] and int(p[p.rule=='adaptive'].iloc[0].returned)==22
note(.008,.177,'C',teal,True,11.2)
note(.038,.177,'One list for nine caps',ink,True,10.25)
note(.038,.108,'Historical screen T3O2017',muted,False,9.25)
note(.038,.048,'Certified endpoints at 21 and 31',muted,False,9.1)
for row,(lab,col,which) in enumerate([('Separate',ink,'optimum'),('Direct transfer',red,'naive'),('Hull rule',teal,'adaptive')]):
    y=.177-row*.064
    note(.403,y,lab,col,True,9.25,'right')
    for j in range(22,31):
        x=.437+(j-22)*.051
        filled=row==0 or (row==1 and j in r) or (row==2 and j==22)
        f.add_artist(Rectangle((x-.022,y-.026),.044,.052,fc=col if filled else '#e6eff0',ec='none',transform=f.transFigure))
        note(x,y,str(j),'white' if filled else muted,filled,9.1,'center')
    val=int(hist[which])
    note(.889,y,str(val)+' call'+('s' if val>1 else ''),col,True,9.1)
save(7)

f=plt.figure(figsize=(8.75,3.48))
header(.008,'A','How far past the minimum?')
header(.51,'B','How many replies does each rule use?')
note(.038,.821,'Limits with a gap at some scarcity charge')
note(.54,.821,'Reusable lists   /   408 active starts')
rg=read('neighborhood/Radius')
c=f.add_axes([.065,.24,.392,.484])
c.set(xlim=(-.15,4.15),xticks=range(5),yticks=[0,200,400,600],ylim=(-15,665),xlabel='Extra budgets after the first feasible one')
c.grid(axis='y',color=grey,lw=.65)
for pop,col,mark in [('history',ink,'o'),('vintage',teal,'s')]:
    z=rg[(rg['pop']==pop)&(rg.window=='all')].sort_values('radius')
    c.plot(z.radius,z.misses,marker=mark,color=col,ms=4,lw=1.9)
    assert z.misses.iloc[-1]==0
    if pop=='history':
        c.text(.2,575,'History   564',color=col,weight='bold',fontsize=9.5)
        c.text(1.0,146,'89',ha='center',color=col,weight='bold',fontsize=9.3)
    else:c.text(1.06,295,'Intake   139',color=col,weight='bold',fontsize=9.3)
    c.plot([.06,.3 if pop=='history' else 1.02],[.96*z.misses.iloc[0],550 if pop=='history' else 298],c=col,lw=.75)
c.text(3.15,96,'0 in both',ha='center',color=ink,fontsize=9.1)
c.plot([3.65,3.98],[88,10],color=ink,lw=.7)
s=read('selectors/Groups').set_index('pop').loc['all']
assert int(s.active)==408
for x,lab in [(.523,'Policy'),(.784,'Calls'),(.876,'Exact'),(.977,'Over 2×')]:
    note(x,.697,lab,muted,True,8.75,'left' if x==.523 else 'right')
for i,(tag,key,col) in enumerate([('Direct transfer','direct',red),('First open cap','priority',ink),('Left','raw',ink),('Hull','hull',teal),('Offline minimum','minimum',ink)]):
    y=.609-.093*i-(.023 if i==4 else 0)
    if i==3:
        f.add_artist(Rectangle((.514,y-.043),.474,.086,transform=f.transFigure,fc='#e0f0ed',ec='none'))
    note(.523,y,tag,col,True,9.25)
    for x,val in [(.784,int(s[key])),(.876,int(s[key+'_exact']) if i<4 else None),(.977,int(s[key+'_over_two']) if i<4 else None)]:
        note(x,y,f'{val:,}' if val is not None else '–',col,True,9.45,'right')
note(.521,.066,'Last two columns count starts relative to the minimum.',muted,False,8.9)
save('S27')
f=plt.figure(figsize=(8.75,3.03))
for x,y,text in [(.014,.935,'Decision'),(.301,.935,'What the desk can check'),(.684,.935,'When to stop')]:
    note(x,y,text,teal,True,10.25)
for y in [.865,.601,.337,.073]:
    f.add_artist(Line2D([.012,.988],[y,y],color=grey,lw=.85,transform=f.transFigure))
for i,(question,action,result) in enumerate([
    ('Release at a fixed cap','Use a feasible menu plan if one fits.\nOtherwise test the cap once.','A feasible list or a proof\nof infeasibility settles release.'),
    ('Fewest approvals','Use the rounded frontier when valid.\nOtherwise narrow the feasible range.','Stop when an attainable budget\nmeets its lower bound.'),
    ('Certify many caps','Check if lists can carry forward.\nUse the matching query rule.','Stop when every cap has a list\nmatching its lower bound.')]):
    y=.735-.264*i
    note(.014,y,question,ink,True,9.55)
    note(.301,y,action,ink,False,9.35)
    note(.684,y,result,ink,False,9.35)
    for x in [.26,.642]:
        f.add_artist(FancyArrowPatch((x,y),(x+.026,y),arrowstyle='-|>',mutation_scale=10.5,color=teal,lw=1.1,transform=f.transFigure))
save('S23')


f=plt.figure(figsize=(8.75,3.5))
header(.008,'A','When does preparation pay?')
header(.524,'B','Which searches can be skipped?')
note(.038,.834,'184 screens   /   paired median over nine runs')
note(.554,.834,'Population Y   /   additional records requested')
a=f.add_axes([.079,.22,.39,.515])
a.grid(axis='y',color=grey,lw=.65)
a.axhline(0,color=muted,lw=1,ls='--')
c=read('acquisition/Batch')
for name,col,sty in [('Round',red,'--'),('Array',teal,'-')]:
    z=c[c.method==name]
    a.plot(z.n,z.paired_delta_ms,lw=1.5,ls=sty,color=col)
    u=z[z.paired_delta_ms<0].iloc[0]
    a.scatter(u.n,u.paired_delta_ms,ec='white',fc=col,s=36,zorder=5)
a.text(18,20,'Price menu',color=red,weight='bold')
a.text(11,-139,'Full array',color=teal,weight='bold')
a.set(xlim=(.4,32.5),xticks=[1,5,10,16,24,32],ylim=(-211,108),yticks=[-200,-100,0,100],
      xlabel='Capacity requests per screen')
note(.038,.062,'Milliseconds above direct search, including setup.',ink,False,9)
g=read('policies/Summary').set_index('policy')
q=['batch','uniform','longest','overlap','posthoc']
for i,(name,lab) in enumerate(zip(q,['Batch','Uniform','Longest run','Overlap','Best subset'])):
    y=.685-i*.112
    note(.526,y,lab,ink,False,9.35)
    x=g.loc[name,'count']
    col=[muted,ink,teal,teal,red][i]
    f.add_artist(Rectangle((.66,y-.028),.013*x,.056,transform=f.transFigure,
                     facecolor=col,edgecolor='none'))
    note(.67+.013*x,y,f'{x:.2f}' if i==1 else f'{x:.0f}',col,True,9.5)
note(.526,.062,'Uniform gives the mean. Best subset uses hindsight.',ink,False,9)
save('S19')

f=plt.figure(figsize=(8.75,3.45))
header(.008,'A','Where the menu costs approvals')
header(.504,'B','How many budgets fit the records?')
note(.038,.828,'Population Y   /   394 revision capacities')
note(.534,.828,'Possible minima at scale 256, capacity 1,536')
w=read('../Release/tables/Resolved')
a=axis(.058,.393)
u=w[w.excess>0]
assert len(u)==44
a.vlines(u.b,0,u.excess,color=teal,lw=.95)
a.scatter(u.b,u.excess,s=12,color=teal)
a.scatter([279],[0],s=32,marker='D',color=red,zorder=5)
a.scatter([14],[1.69],s=26,color=red,marker='D')
a.text(29,1.69,'Menu optimal\nat capacity 279',color=red,va='center',fontsize=8.9,weight='bold')
a.set(xlim=(-3,396),ylim=(-.14,2.28),yticks=[0,1,2],xticks=[0,100,200,279,393],xlabel='Revision capacity')
h=read('information/Hidden')
iv=read('information/Intervals')
row=iv[(iv.m==256)&(iv.b==1536)].iloc[0]
assert len(h)==513 and h.minimum.nunique()==row['count']==52 and h.calls.max()==row.depth==6
c=f.add_axes([.557,.331,.408,.404]);c.grid(axis='y',color=grey,lw=.6)
c.step(h.k,h.minimum,color=teal,lw=1.6,where='post')
c.set(xticks=[0,128,256,384,512],yticks=[205,220,240,256],ylim=(201,261),xlim=(-4,516),xlabel='Pairs with unequal gains')
c.text(232,249,'52 possible values',color=ink,fontsize=9.2,weight='bold')
c.text(4,210,'6 binary queries suffice',color=teal,fontsize=9.05,weight='bold')
z=read('fine/StressSearch');p=read('information/Prefix')
assert list(z[(z.m==256)&(z.pattern=='split60')].first_proof)==[308,9]
assert p[(p.m==256)&(p.pattern=='split60')&(p.b==1536)].minimum.iloc[0]==205
note(.518,.098,'At 512 pairs     308 unit tests    /    9 by bisection',ink,True,9.1)
note(.518,.035,'With score prefixes the formula gives 205 directly.',muted,False,9.1)

save('S20')

f=plt.figure(figsize=(8.75,3.65))
header(.008,'A','Where do two probes fall short?')
header(.539,'B','When does a price query pay?')
note(.038,.83,'Cost misses   /   all binding revision capacities')
note(.568,.83,'Population Y   /   20 open caps')
u=read('choices/Grid').groupby('pop').sum(numeric_only=True)
assert int(u.loc['history','fail_0'])==242
for x,lab in [(.02,'Sample'),(.205,'Rate'),(.319,'Two probes'),(.494,'Exact cap')]:
    note(x,.693,lab,muted,True,8.85,'left' if x==.02 else 'right')
for i,(pop,r) in enumerate([('history','0'),('history','10'),('vintage','0'),('vintage','10')]):
    y=.586-i*.113
    if i%2==0:
        note(.02,y,'History' if pop=='history' else 'Intake',ink,True,9.2)
        note(.02,y-.105,f"{int(u.loc[pop,'capacities']):,} cases",muted,False,8.5)
    for x,lab,col in [(.205,'£'+r,ink),(.319,f"{int(u.loc[pop,'two_'+r]):,}",red),
                      (.494,f"{int(u.loc[pop,'fail_'+r]):,}",teal)]:
        note(x,y,lab,col,True,9.5,'right')
    if i==1:f.add_artist(Line2D([.02,.495],[.412,.412],transform=f.transFigure,color=grey,lw=.7))
note(.02,.106,'Rate is the scarcity allowance per extra approval.',muted,False,8.9)
note(.02,.045,'Both rules can keep any supplemented menu plan.',muted,False,8.9)
g=read('charges/Windows')
q=g[(g['pop']=='Y')&(g.seed=='first')&(g.alpha<=16)]
c=f.add_axes([.596,.233,.375,.497])
c.set(xlim=(.4,16.7),ylim=(4.2,23),xticks=[1,2,4,8,11,16],yticks=[5,10,15,20],xlabel='Cost per price in point checks')
c.grid(axis='y',color=grey,lw=.55)
c.axhline(20,ls='--',color=ink,lw=1.25)
c.axvline(11,ls=':',color=muted,lw=.9)
c.scatter(q.alpha,q.cost,s=29,color=teal,zorder=4)
assert q.threshold.unique().tolist()==[11] and q.open.unique().tolist()==[20]
c.scatter([11],[20],s=46,marker='D',fc='white',ec=red,lw=1.3,zorder=5)
c.text(.78,21.1,'Point checks only',weight='bold',color=ink,fontsize=9)
c.text(5,8.5,'Least total cost',color=teal,weight='bold',fontsize=9)
c.text(11.42,16.9,'Tie at 11',color=red,weight='bold',fontsize=9)
note(.558,.045,'Vertical axis measures total cost in point checks.',muted,False,8.9)
save('S21')

f=plt.figure(figsize=(8.75,3.83))
cost=read('tariff/Summary')
for i,(mode,name) in enumerate([('separate','Separate lists'),('reuse','Lists carried forward')]):
    header(.008+.504*i,'AB'[i],name)
    a=f.add_axes([.082+.49*i,.271,.389,.56])
    v=cost[(cost['mode']==mode)&(cost.alpha<=11)].sort_values('alpha')
    a.grid(axis='y',color=grey,lw=.65)
    a.set(xticks=[1,2,4,6,8,10,11],xlim=(.72,11.3),yticks=[2,5,8,11,14],ylim=(2,14.3),xlabel='Price charge in point checks')
    a.set_ylabel('Total cost (thousands)')
    for k,col,sym,style in [('unit_rule',red,'^','-'),('points_only',muted,None,'--'),('tariff_rule',teal,'s','-'),('ideal',ink,'o',':')]:
        a.plot(v.alpha,v[k]/1000,ls=style,color=col,marker=sym,lw=1.65,ms=4)
for x,col,lab,style,sym in [(.035,red,'Unit-cost rule','-','^'),(.279,muted,'Points only','--',None),(.501,teal,'Charge-aware rule','-','s'),(.777,ink,'Offline minimum',':','o')]:
    f.add_artist(Line2D([x,x+.044],[.047,.047],lw=1.6,color=col,ls=style,marker=sym,ms=3.3,transform=f.transFigure))
    note(x+.055,.047,lab,col,True,9.35)
save('S22')

f=plt.figure(figsize=(8.75,3.55))
header(.008,'A','When to buy a price reply')
header(.511,'B','Worst cost relative to hindsight')
note(.038,.818,'31 unresolved caps   /   price costs 8 points')
note(.541,.818,'Same block   /   varying the price charge')
q=read('guard/Family')
u=q[(q.m==31)&(q.alpha==8)]
assert list(u.k.unique())==[3]
a=f.add_axes([.075,.25,.385,.48]);a.grid(axis='y',lw=.6,color=grey)
for key,col,sty in [('guard',muted,':'),('minimax',teal,'-'),('tariff',red,'--')]:
    a.step(u.first_low,u[key],where='mid',color=col,lw=1.6,ls=sty)
a.set(xlim=(.6,32.5),ylim=(0,34),xticks=[1,8,16,24,32],yticks=[0,8,16,24,32],
      xlabel='First low position (32 if none)',ylabel='Cost in points')
a.text(14.8,26,'Points only',color=muted,weight='bold',fontsize=9)
a.text(21,13,'Minimax   11',color=teal,weight='bold',fontsize=9.2)
a.text(14,4,'Buy now   8',color=red,weight='bold',fontsize=9)
a=f.add_axes([.573,.25,.394,.48]);a.grid(axis='y',lw=.6,color=grey)
v=q[(q.m==31)&(q.alpha.between(2,16))]
rates=sorted(v.alpha.unique())
worst=(v['minimax']/v['ideal']).groupby(v.alpha).max()
assert abs(worst[8]-1.375)<1e-9
early=[min(31/a,2-1/a) for a in rates]
a.plot(rates,early,marker='^',ms=4,color=red,lw=1.4,ls='--')
a.plot(rates,worst,marker='o',ms=4,color=teal,lw=1.5)
a.set(xlim=(1.5,16.6),ylim=(1,2.03),xticks=[2,4,8,11,16],yticks=[1,1.25,1.5,1.75,2],xlabel='Price charge in points')
a.text(8.8,1.71,'Sequential scan',color=red,weight='bold',fontsize=9.3)
a.text(3.55,1.135,'Minimax',color=teal,weight='bold',fontsize=9.3)
note(.017,.046,'The dashed line at 8 also gives the offline cost from position 8. Panel B shows the tested charges.',muted,False,9)
save('S24')

d=read('classify/Widths')
f=plt.figure(figsize=(8.75,3.83))
header(.008,'A','Which windows favour the hull?')
header(.531,'B','How often does the policy matter?')
note(.038,.824,'Net saving in calls relative to Left')
note(.561,.824,'Where the number of calls differs')
for j,(key,title) in enumerate([('left','Low'),('centre','Central'),('amended','Amended'),('right','High')]):
    q=d[d.position==key].sort_values('width')
    assert list(q.width)==[33,65,129,257]
    note(.012,.566-j*.121,title,muted,True,9.25)
    for k,x in enumerate(q.itertuples()):
        gain=x.raw-x.hull
        col=teal if gain>0 else red if gain<0 else muted
        xp=.143+k*.105; yp=.566-j*.121
        f.add_artist(Rectangle((xp-.003,yp-.056),.098,.108,fc=col,alpha=(.11+.58*min(1,abs(gain)/80)) if gain else .045,ec='none',transform=f.transFigure))
        note(xp+.046,yp,f'{gain:+,}' if gain else '0',ink,True,10.5,'center')
q=d.groupby('width').sum(numeric_only=True)
for k,width in enumerate(q.index):
    note(.189+k*.105,.69,str(width),ink,True,9.65,'center')
ax=f.add_axes([.631,.25,.35,.442])
xx=np.arange(4)
for vals,cc,off,label in [(q.hull_wins_raw,teal,-.18,'Hull saves'),(q.hull_losses_raw,red,.18,'Left saves')]:
    bars=ax.bar(xx+off,vals,width=.335,color=cc,label=label)
    ax.bar_label(bars,fontsize=8.8,padding=1.8,color=cc,fontweight='bold')
ax.set_xticks(xx,[str(a) for a in q.index])
ax.set_ylim(0,max(q.hull_wins_raw.max(),q.hull_losses_raw.max())*1.28)
ax.set_ylabel('Starts');ax.grid(axis='y',color=grey,lw=.65)
ax.legend(loc='lower center',bbox_to_anchor=(.47,.92),frameon=False,ncol=2,fontsize=9,handlelength=1.0,columnspacing=1.5)
note(.337,.085,'Requested number of caps',muted,False,9.3,'center')
note(.804,.085,'Requested number of caps',muted,False,9.3,'center')
save('S25')

from fractions import Fraction
f=plt.figure(figsize=(8.75,3.84))
header(.008,'A','What can a proof settle?')
header(.515,'B','Does the extra probe pay?')
note(.038,.825,'Optimal worst-case ratio for a 31-cap block')
note(.545,.825,'Block policy less matched scan, in point units')
z=read('matched/Reverse')
z=z[(z.m==31)&(z.alpha>1)].sort_values('alpha')
r=read('guard/Family')
r=r[(r.m==31)&(r.alpha>1)]
rat=(r.minimax/r.ideal).groupby(r.alpha).max()
a=f.add_axes([.072,.245,.399,.465]);a.grid(axis='y',lw=.65,color=grey)
a.plot(range(len(z)),[float(Fraction(v)) for v in z.formula],color=red,marker='s',ms=4,lw=1.6)
a.plot(range(len(z)),rat.loc[z.alpha],color=teal,marker='o',ms=4,lw=1.6)
a.set(xticks=range(len(z)),xticklabels=list(z.alpha),yticks=[1,1.5,2,2.5,3],ylim=(.92,3.22),xlabel='Price charge in point units')
a.text(2.25,2.6,'Proofs pass back',color=red,weight='bold',fontsize=9.4)
a.text(2.22,1.79,'Local point proofs',color=teal,weight='bold',fontsize=9.4)
v=read('matched/Summary')
v=v[(v.subset=='all')&(v.alpha!='all')].copy()
v['alpha']=v.alpha.astype(int);v=v[v.alpha>1].sort_values('alpha')
assert list(v.alpha)==list(z.alpha)
a=f.add_axes([.572,.245,.398,.465]);a.grid(axis='y',lw=.65,color=grey)
bars=a.bar(range(len(v)),v.block_minus_scan,color=ink,width=.65)
a.bar_label(bars,fontsize=9,padding=2,color=ink,fontweight='bold')
a.set(xticks=range(len(v)),xticklabels=list(z.alpha),yticks=[0,5,10,15,20,25],ylim=(0,26),xlabel='Price charge in point units')
note(.02,.047,'Each charge has its own offline benchmark in A. In B, positive values favour scanning across 408 starts.',muted,False,9.2)
save('S26')

# Complete probability protection. The left data are the shift of the recorded
# eleven-cap example, checked independently against Protected.py.
f=plt.figure(figsize=(8.75,3.64))
header(.008,'A','When the price choice matters')
header(.508,'B','When the proof travels backwards')
note(.038,.82,'480 firms    /    48 slots    /    three open caps')
note(.538,.82,'Hidden change at cap 12    /    17 budgets')
ax=f.add_axes([.069,.247,.395,.487])
v=read('selectors/Examples')
v=v[v['case']=='no_hull']
x=v.i.to_numpy()+12
y=v.r.to_numpy()+23
u=v.U.to_numpy()+23
ax.grid(axis='y',lw=.55,color=grey)
ax.set(xlim=(11.65,22.35),ylim=(22.4,32.6),xticks=[12,14,16,18,20,22],yticks=[23,26,29,32],xlabel='Approval cap',ylabel='Moves')
ax.plot(x,y,marker='o',ms=4,c=ink,lw=1.37,zorder=3)
for j in (16,17):
    ax.plot([j,j],[28,30],color=red,lw=1.15,ls='--')
ax.scatter([16,17],[30,30],facecolors='white',edgecolors=red,s=28,zorder=4,marker='s',linewidths=1.35)
ax.text(16.82,31.13,'Lists in hand',color=red,fontsize=9.2,fontweight='bold')
ax.scatter([16],[28],s=98,edgecolors=teal,facecolors='none',lw=1.6,zorder=4)
ax.annotate('Hull returns 16',xy=(15.97,27.55),xytext=(12.13,25.23),color=teal,fontsize=9.1,fontweight='bold',
            arrowprops=dict(arrowstyle='-',lw=1,color=teal))
ax.scatter([22],[23],s=85,edgecolors=red,facecolors='none',lw=1.5,zorder=4)
ax.annotate('Left returns 22',xy=(21.99,23.47),xytext=(22.08,26.87),ha='right',color=red,fontsize=9.1,fontweight='bold',
            arrowprops=dict(arrowstyle='-',lw=1,color=red))
ax=f.add_axes([.57,.247,.405,.487])
ax.set(xlim=(-.56,16.52),ylim=(31.83,34.25),xticks=[0,4,8,12,16],yticks=[32,33,34],xlabel='Approval cap',ylabel='Moves')
ax.grid(axis='y',lw=.55,color=grey)
ax.plot([0,16],[34,32],lw=1.4,color=red,ls='--')
js=np.arange(17)
ys=np.where(js<12,34,np.where(js<16,33,32))
ax.plot(js,ys,marker='o',ms=3.6,c=ink,lw=1.35)
ax.scatter([11,12],[34,33],s=88,facecolors='none',edgecolors=teal,linewidths=1.7,zorder=4)
ax.text(7.4,33.60,'Last high',color=teal,fontsize=9.15,fontweight='bold')
ax.text(13.85,33.3,'First low',color=teal,ha='center',fontsize=9.15,fontweight='bold')
ax.text(.35,32.54,'Price bound',color=red,fontsize=9.2,fontweight='bold')
ax.annotate('',xy=(7.8,33.02),xytext=(4.45,32.71),arrowprops=dict(arrowstyle='-',color=red,lw=1))
note(.013,.044,'First replies shown. Left needs two more calls.',muted,False,9.05)
note(.519,.044,'Only the endpoints can answer a price query.',muted,False,9.05)
save('S29')

f=plt.figure(figsize=(8.75,3.69))
header(.008,'A','When enumeration becomes expensive')
header(.526,'B','What the graded screens require')
note(.038,.818,'Constructed edges with a distant optimum')
note(.556,.818,'178,104 decisions at the two stated rates')
s=read('edgebench/Scale')
a=f.add_axes([.088,.25,.386,.468])
a.set_yscale('log')
a.set(xlim=(4,26),xticks=[5,10,15,20,25],ylim=(1,2e5),yticks=[1,10,100,1000,10000,100000],
      yticklabels=['1','10','100','1,000','10,000','100,000'],xlabel='Fibonacci index for the denominator')
a.tick_params(axis='y',which='minor',left=False)
a.grid(axis='y',lw=.58,color=grey)
for fam,what,col,marker in [('Fibonacci','scan_terms',red,'s'),('Fibonacci','levels',teal,'o'),('Linear','levels',ink,'^')]:
    z=s[(s.family==fam)&(s.order<=25)]
    a.plot(z.order,z[what],color=col,lw=1.45,marker=marker,ms=3.95)
a.text(8.9,13500,'Scan positions',color=red,weight='bold',fontsize=9.3)
a.text(14.5,50,'Levels, consecutive',color=teal,weight='bold',fontsize=8.9)
a.text(13.2,3.05,'Levels, linear',color=ink,weight='bold',fontsize=8.9)
z=read('edgebench/Summary')
q=z[(z['pop']=='all')&(z.design=='binding')&(z.lambda_pence.astype(str).isin(['0','1000']))]
assert q.pairs.sum()==178104
total=int(q.pairs.sum())
counts=[total-int(q.reduced_calls.sum()),int(q.single.sum()),int(q.two.sum()),int(q.more.sum())]
assert sum(counts)==total
for k,(label,n) in enumerate(zip(['Direct choice','One position','Two positions','Three to seven'],counts)):
    y=.66-.132*k
    note(.537,y,label,ink,True,9.3)
    col=ink if k==0 else teal
    f.add_artist(Rectangle((.714,y-.026),.18*n/max(counts),.052,fc=col,ec='none',transform=f.transFigure))
    note(.981,y,f'{n:,}',col,True,9.65,'right')
note(.746,.124,'Positions evaluated after finding the feasible edge',muted,False,8.85,'center')
note(.016,.043,'Panel A counts arithmetic steps of different kinds. Panel B uses the same support information for every rule.',muted,False,9.15)
save('S28')


records=read('retention/Summary')
D=records[records.split=='test'].set_index('design')
f=plt.figure(figsize=(8.75,3.25))
header(.009,'A','Moving the retained lists')
header(.507,'B','Which rule costs less?')
note(.039,.825,'Replies by the selected rule minus Hull')
note(.537,.825,'Relative charge for one price reply')
cx=f.add_axes([.092,.244,.335,.46])
rows=['shift-2','shift-1','h4','shift+1','shift+2']
for i,k in enumerate(rows):
    d=int(D.loc[k,'mix_minus_hull'])
    col=red if d>0 else teal
    cx.bar(i,d,color=col,width=.62)
    cx.text(i,d+(2 if d>0 else -2),f'{d:+d}',ha='center',va='bottom' if d>0 else 'top',fontsize=9.6,color=col,fontweight='bold')
cx.axhline(0,lw=.8,color=ink)
cx.set(ylim=(-56,22),yticks=[-40,-20,0,20],xticks=range(5),xticklabels=['−2','−1','0','+1','+2'],xlabel='Shift in budget positions')
cx.grid(axis='y',color=grey,lw=.52)
cx.set_xlim(-.61,4.61)
for i,tau in enumerate([.5,1,1.5,2,3]):
    note(.68+i*.066,.708,str(tau).rstrip('.0') if tau!=.5 else '0.5',ink,tau==1,9.2,'center')
for i,(k,name) in enumerate(zip(['h4','shift-2','shift+2','h16','paired'],['Every fourth','Shift by −2','Shift by +2','Every 16th','With proofs'])):
    y=.61-i*.096
    note(.534,y,name,ink,False,9.25)
    for j,alpha in enumerate([.5,1,1.5,2,3]):
        diff=D.loc[k,'point_delta']+D.loc[k,'price_delta']*alpha
        color=teal if diff<0 else red if diff>0 else '#DFE7EA'
        x0=.68+j*.066
        f.add_artist(Rectangle((x0-.0316,y-.044),.0632,.088,fc=color,ec='none',transform=f.transFigure))
        note(x0,y,('S' if diff<0 else 'H' if diff>0 else '='),'white' if diff else ink,True,9.15,'center')
note(.009,.046,'Earlier positions are negative. Storage count is fixed in A.',muted,False,8.6)
note(.532,.046,'S   Selected',teal,True,9.1)
note(.689,.046,'H   Hull',red,True,9.1)
note(.824,.046,'=   Equal cost',muted,True,9.1)
save('S36')

f=plt.figure(figsize=(8.75,3.65))
header(.009,'A','When Left needs three replies')
header(.505,'B','When disclosing the score helps')
note(.039,.824,'Near gains in millionths, with the same official rules')
note(.537,.824,'Checks needed with the highest score disclosed')
x=read('disclosure/Parameter')
region=read('disclosure/Regions')
from fractions import Fraction as Fr
ax=f.add_axes([.072,.235,.37,.468])
for col,c,label,ls in [('left',red,'Left','-'),('hull',teal,'Hull','--'),('minimum',ink,'Minimum',':')]:
    pairs=[(float(Fr(str(r.begin))),int(getattr(r,col))) for r in region.itertuples()]
    ax.step([a for a,_ in pairs]+[900],[v for _,v in pairs]+[pairs[-1][1]],where='post',label=label,color=c,ls=ls,lw=2.5 if col=='left' else 1.85)
ax.axvspan(887.5,12500/14,color=red,alpha=.10)
ax.set(xlim=(881,900),ylim=(.72,3.45),yticks=[1,2,3],xticks=[882,886,890,894,898],xlabel='Near gain')
ax.grid(axis='y',color=grey,lw=.6)
ax.legend(ncol=3,loc='upper center',frameon=False,bbox_to_anchor=(.48,1.205),fontsize=8.9,handlelength=1.65,handletextpad=.35,columnspacing=.83)
s=read('disclosure/Summary')
ax=f.add_axes([.58,.235,.38,.468])
ax.step(range(4,129),[(i-1).bit_length() for i in range(4,129)],where='post',color=teal,lw=2)
ax.scatter(s.m,s.minimax,color=teal,s=10,zorder=4)
ax.axhline(3,ls='--',lw=1.45,c=red)
ax.axhline(2,ls=':',lw=1.85,c=ink)
ax.set(xscale='log',xlim=(3.7,145),xticks=[4,8,16,32,64,128],xticklabels=[4,8,16,32,64,128],ylim=(1.5,7.7),yticks=[2,3,4,5,6,7],xlabel='Window parameter m')
ax.minorticks_off()
ax.grid(axis='y',color=grey,lw=.6)
ax.text(4.35,6.55,'Shifted family',color=teal,weight='bold',fontsize=9.4)
ax.text(22,3.36,'Earlier family, at most 3',color=red,weight='bold',fontsize=8.85)
note(.018,.043,'A shows the transition near 891. In B the offline minimum is two. Dots mark the tested sizes.',muted,False,9.2)
save('S30')

z=read('reserve/Counts')
z=z[(z['pop']=='both')&(z.design=='all')]
s=read('reserve/Examples')
w=s[s.need==6].iloc[0]
selected={int(j) for j in w['add'].split()}
vs=[int(j) for j in w.vertices.split()]
src=pd.read_csv(root.parent/'Release'/'tables'/'Curves.csv',dtype={'key':str})
ss=src[src.key==w.key].set_index('j').moves
f=plt.figure(figsize=(8.75,3.53))
header(.009,'A','How many new lists cover all prices?')
header(.505,'B','A window that requires six')
note(.039,.826,'All 26,884,995 intervals on 198 curves')
note(.536,.826,'Additional budgets 53 to 113 on screen '+w.key)
ax=f.add_axes([.064,.241,.39,.484])
ax.set_yscale('log')
ax.bar(z.need,z.windows,color=[ink]+[teal]*5+[red],width=.63)
ax.set(ylim=(1,1.5e8),xticks=list(z.need),yticks=[1,100,1e4,1e6,1e8],yticklabels=['1','100','10k','1m','100m'],xlabel='Additional lists required')
ax.grid(axis='y',lw=.5,color=grey)
for q in z.itertuples():
    n=q.windows
    spec=f'{n/1e6:.2f}m' if n>=1e6 else f'{n/1e3:.1f}k' if n>=10000 else f'{n:,}'
    ax.text(q.need,n*1.7,spec,fontsize=8.55,ha='center',fontweight='bold',color=ink)
for i,grp in enumerate((vs[:4],vs[-4:])):
    ax=f.add_axes([.558+.23*i,.241,.177,.474])
    x0=grp[0];x1=grp[-1]
    v=ss.loc[x0:x1]
    ax.plot(v.index,v.values,c=grey,lw=.85,marker='.',ms=3)
    ax.plot(grp,[ss.loc[j] for j in grp],color=ink,lw=1.12)
    for j in grp:
        new=j in selected
        ax.scatter([j],[ss.loc[j]],s=28 if new else 32,marker='o' if new else 's',c=red if new else teal,zorder=4)
    ax.tick_params(labelsize=8.4)
    ax.set_xticks(grp,labels=grp,rotation=48)
    ax.set_ylim(v.min()-1,v.max()+1)
    ax.set_xlim(x0-.7,x1+.7)
    ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(nbins=4,integer=True))
    ax.grid(axis='y',lw=.5,color=grey)
note(.018,.043,'A uses a logarithmic count axis.',muted,False,9.1)
note(.505,.043,'B   Moves at the two ends',muted,False,9.0)
note(.768,.043,'Circles   New',red,True,8.85)
note(.893,.043,'Squares   Held',teal,True,8.85)
save('S31')

# Compare only matched threshold sets.
q=read('dyadic/Summary').set_index('m')
ms=[6,10,18,34,66]
d=q.loc[ms].copy()
f=plt.figure(figsize=(8.75,3.47))
header(.009,'A','How many firms are needed?')
header(.51,'B','What does a reply disclose?')
note(.039,.825,'Logarithm of the constructed population (base 10)')
note(.54,.825,'Worst number of checks for an optimal policy')
ax=f.add_axes([.067,.234,.389,.493])
u=np.arange(len(ms))
for name,colour,marker in [('shifted_firms',red,'o'),('firms',teal,'s')]:
    a=np.log10(d[name].astype(float))
    ax.plot(u,a,lw=1.55,marker=marker,ms=5,c=colour)
ax.text(.14,34,'Exponential',color=red,weight='bold')
ax.text(2.16,13,'Polynomial',color=teal,weight='bold')
ax.grid(axis='y',lw=.6,color=grey)
ax.set(xticks=u,xticklabels=d.caps,yticks=[0,20,40,60],ylim=(0,75),xlabel='Audited budgets')
for j,t in enumerate(d.caps):
    note(.716+.06*j,.699,str(t),ink,True,9.2,'center')
note(.534,.699,'Budgets',muted,False,9.2)
for i,(key,name) in enumerate([('binary','List only'),('micro','To a millionth'),('exact','Exact total'),('individual','Individual'),('offline','Offline')]):
    y=.607-.095*i
    note(.535,y,name,ink,key=='exact')
    for j,n in enumerate(d[key].astype(int)):
        x=.716+.06*j
        f.add_artist(Rectangle((x-.0285,y-.043),.057,.086,fc={2:'#E2EAED',3:'#B4DAD2',4:'#74C1B4',5:teal,6:'#245470',7:ink}[n],ec='none',transform=f.transFigure))
        note(x,y,str(n),ink if n<=4 else 'white',True,9.6,'center')
note(.012,.048,'B uses the polynomial construction. All policies must obtain both boundary certificates.',muted,False,9.2)
save('S32')

f=plt.figure(figsize=(8.75,3.52))
header(.009,'A','A fixed capacity rule')
header(.511,'B','How much accuracy is needed?')
note(.039,.824,'New lists at 90% capacity, earliest optimum')
note(.54,.824,'New lists for 28,170 firms, objective value only')
ax=f.add_axes([.066,.242,.38,.473])
q=read('fibonacci/Scales')
for step,col,lab,mk in [(0,teal,'Continuous','o'),(1,ink,'Penny grid','s'),(100,red,'Pound grid','D')]:
    v=q.loc[q.step_pence==step]
    ax.plot(v.k,v.earliest,c=col,lw=1.55,marker=mk,ms=4)
    ax.text(14.5,v.earliest.iloc[-1],lab,va='center',ha='left',weight='bold',color=col,fontsize=8.6)
ax.grid(axis='y',lw=.6,color=grey)
ax.set(ylim=(0,15.4),yticks=[0,4,8,12],xticks=[4,6,8,10,12,14],xlim=(3.6,20.8),xlabel='Family index k')
ax=f.add_axes([.565,.242,.406,.473])
v=read('fibonacci/Tolerance')
v=v.loc[(v.k==7)&(v.step_pence==0)]
ax.bar(range(7),v['count'],width=.62,color=[ink]+[teal]*6)
for j,t in enumerate(v['count']):ax.text(j,t+.17,str(t),ha='center',weight='bold')
ax.set(xticks=range(7),xticklabels=['0','1p','10p','50p','£1','£5','£10'],yticks=[0,2,4,6,8],ylim=(0,8.4),xlabel='Allowed loss at each price')
ax.grid(axis='y',lw=.6,color=grey)
note(.012,.046,'The allowance ranges from £0 to £10. B uses all prices in the interval. Resource limits remain binding.',muted,False,9.0)
save('S33')

# Capacity settings reuse the same screens.
f=plt.figure(figsize=(8.75,3.42))
header(.009,'A','When do two or more lists matter?')
header(.514,'B','The price of using a short menu')
note(.039,.82,'Capacity comparisons requiring at least two additions')
note(.542,.82,'Worst loss at any allowance from £0 to £10')
q=read('precision/Summary')
ax=f.add_axes([.075,.243,.389,.468])
for step,offset,col,lab in [(0,-.18,teal,'Continuous'),(100,.18,ink,'Pound grid')]:
    v=q.loc[(q.design=='binding')&(q.step_pence==step)&(q.criterion=='value') & (q.tolerance_pence.isin([0,10,50,100,500]))]
    y=v.two+v.more
    ax.bar(np.arange(len(y))+offset,y,width=.326,color=col,label=lab)
    for j,t in enumerate(y):
        ax.text(j+offset,t+16,str(t),ha='center',color=col,fontsize=8.15,weight='bold')
ax.set(xticks=range(5),xticklabels=['0','10p','50p','£1','£5'],yticks=[0,250,500,750],ylim=(0,895),xlabel='Allowed loss at each price')
ax.grid(axis='y',lw=.6,color=grey)
ax.legend(frameon=False,fontsize=8.7,loc='upper right',handlelength=1)
d=read('precision/Risk')
for x,txt in [(.535,'Add to menu'),(.804,'All limits'),(.942,'85–95%')]:
    note(x,.691,txt,muted,True,8.95,'left' if x<.7 else 'center')
for i,(r,lab) in enumerate([('menu','None'),('P2','Two probes'),('x','First feasible x'),('pair','x and x + 1')]):
    y=.593-.104*i
    f.add_artist(Rectangle((.525,y-.048),.465,.096,fc='#EFF5F6' if i%2==0 else '#DDEFEA',ec='none',transform=f.transFigure))
    note(.536,y,lab,ink,i==3,9.3)
    for x,key in [(.804,'binding'),(.942,'band')]:
        value=Fr(str(d.loc[(d.design==key)&(d.rule==r),'max_pence'].iloc[0]))/100
        note(x,y,'£%.2f'%float(value),teal if i>1 else ink,True,9.25,'center')
note(.012,.048,'A covers 89,052 capacity comparisons. B rounds to the nearest penny and assumes the price menu is available.',muted,False,8.85)
save('S34')

f=plt.figure(figsize=(8.75,3.48))
header(.009,'A','Which query rule is selected?')
header(.512,'B','When is a vertex file worth buying?')
note(.039,.824,'Active designs by rule, out of 832')
note(.542,.824,'Cost in point units at equal query charges')
d=read('access/Bills')
v=d.loc[(d.design=='base') & (d.arm=='Adaptive')].sort_values('tariff')
ax=f.add_axes([.07,.243,.39,.432])
base=np.zeros(7)
for k,c in [('First',ink),('Left','#8EB5C7'),('Hull',teal),('Sweep','#90C8B8'),('Scan',red)]:
    counts=v['use_'+k].values
    ax.bar(range(7),counts,width=.75,bottom=base,color=c,label=k)
    base+=counts
assert all(base==832)
ax.legend(frameon=False,loc='upper center',bbox_to_anchor=(.48,1.26),ncol=5,fontsize=8.25,handlelength=.74,columnspacing=.64,handletextpad=.32)
ax.set(ylim=(0,850),yticks=[0,416,832],xticks=range(7),xticklabels=['0.25','0.5','1','2','4','8','16'],xlabel='Price query charge in point units')
ax=f.add_axes([.589,.243,.38,.477])
u=v.loc[v.tariff==1].iloc[0]
a0=u.cost
xx=np.linspace(0,.6,101)
h0=(a0-u.trusted)/u.vertices
ax.plot(xx,u.trusted+u.vertices*xx,c=teal,lw=2)
ax.axhline(a0,c=ink,lw=1.6,ls='--')
ax.scatter([h0],[a0],s=32,c=red,zorder=5)
ax.text(.011,a0+300,'Adaptive',c=ink,weight='bold')
ax.text(.367,26840,'Vertex file',c=teal,weight='bold')
ax.text(h0+.005,a0-700,f'{h0:.3f}',c=red,weight='bold')
ax.grid(axis='y',color=grey,lw=.6)
ax.set(xlim=(0,.60),ylim=(21400,28100),xticks=[0,.2,.4,.6],yticks=[22000,24000,26000,28000],yticklabels=['22k','24k','26k','28k'],xlabel='Charge per additional vertex')
note(.012,.047,'B assumes verified coordinates cover every proof. Constructing the same evidence by price queries costs more.',muted,False,8.9)
save('S35')

# The panels use different experimental units.
f=plt.figure(figsize=(8.75,3.57))
header(.009,'A','Certifying every budget')
header(.512,'B','Certifying a local reserve')
note(.039,.816,'Excess cost over the offline minimum (%)')
note(.542,.816,'Saving over the cheaper fixed procedure (%)')
d=read('fair/Summary')
ax=f.add_axes([.061,.247,.397,.411])
labs=['¼','½','1','2','4','8','16']
for method,col,mark,sty in [('Adaptive',red,'s','--'),('Tariff',ink,'^',':'),('Eight',teal,'o','-')]:
    sub=d[d.arm==method].sort_values('tariff')
    ax.plot(range(7),100*(sub.cost/sub.optimum-1),color=col,marker=mark,ms=4.3,
            label=method,lw=1.55,ls=sty,mfc='white' if method=='Tariff' else col)
ax.grid(axis='y',color=grey,lw=.55)
ax.set(ylim=(0,34),xticks=range(7),xticklabels=labs,yticks=[0,10,20,30],xlabel='Charge for a price reply')
ax.legend(loc='upper left',ncol=3,bbox_to_anchor=(-.06,1.36),frameon=False,fontsize=8.6,handlelength=1.6,columnspacing=1.1,handletextpad=.44)
ax.text(5,30.9,'29.6',ha='center',color=red,weight='bold',fontsize=8.65)
ax.text(5,5.6,'10.2',ha='center',color=teal,weight='bold',fontsize=8.65)
d=read('procure/Costs')
base=d[(d.design=='binding')&(d.h==0)&(d.g==0)&(d.tolerance==0)].sort_values('alpha')
gain=100*(1-base.choose/base[['points_only','chord_only']].min(axis=1))
ax=f.add_axes([.571,.247,.401,.463])
ax.bar(range(7),gain,color=[teal if a<b else ink for a,b in zip(base.chord_only,base.points_only)],width=.61)
for j,g in enumerate(gain):
    ax.text(j,g+.85,f'{g:.1f}',ha='center',va='bottom',weight='bold',fontsize=8.65)
ax.set(xticks=range(7),xticklabels=labs,yticks=[0,10,20,30],ylim=(0,31.5),xlabel='Charge for a price reply')
ax.grid(axis='y',color=grey,lw=.55)
note(.009,.048,'A    1,344 designs. Each rule can respond to the fee.',muted,False,8.75)
note(.514,.048,'B    Fixed rule buys a chord up to 2, then uses points.',muted,False,8.65)
save(8)

# Vertical residuals remove a common affine trend to reveal a narrow hull.
f=plt.figure(figsize=(8.75,3.62))
header(.009,'A','Choosing the next vertex')
header(.509,'B','What two slots can achieve')
note(.039,.819,'Moves above the original chord')
note(.539,.819,'Maximum loss across allowances, in pence')
r=read('slots/Examples')
r=r[(r.w==40)&(r.slots==2)].set_index('rule')
w=int(r.w.iloc[0])
m=int(r.m.iloc[0])
assert r.loc['geometry','lists']=='1 5' and r.loc['exact','lists']=='5 17'
ax=f.add_axes([.066,.249,.39,.46])
xx=np.arange(1,w+1)
yy=xx*m%w/w
jj=np.array([1,5,17,40])
ax.plot(jj,yy[jj-1],lw=1.5,c=teal)
ax.scatter(xx,yy,s=11,c='#89A2AF')
ax.scatter(jj,yy[jj-1],s=31,c=teal,zorder=3)
ax.scatter([11],yy[10],s=40,c=red,marker='D',zorder=4)
ax.set(xlim=(-.5,42),ylim=(-.065,1.075),xticks=[1,5,11,17,30,40],yticks=[0,.5,1],xlabel='Approval budget')
ax.grid(axis='y',lw=.55,color=grey)
ax.annotate('One-slot optimum',xy=(11,yy[10]),xytext=(16,.45),fontsize=8.65,color=red,weight='bold',bbox=dict(fc='white',ec='none',pad=.45),arrowprops=dict(arrowstyle='->',color=red,lw=.9))
for i,(name,method) in enumerate([('Adjacent','adjacent'),('Geometry','geometry'),('Greedy','greedy'),('Exact','exact')]):
    y=.59-.107*i
    f.add_artist(Rectangle((.535,y-.05),.444,.10,fc='#EDF4F5' if i!=3 else '#DBEFE9',ec='none',transform=f.transFigure))
    note(.546,y,name,ink,i==3,9.7)
    note(.77,y,r.loc[method,'lists'].replace(' ',', '),ink,i==3,9.75,'center')
    note(.954,y,'%.2f'%float(Fr(str(r.loc[method,'max_pence']))),teal if i==3 else ink,True,9.7,'right')
note(.546,.699,'Rule',muted,True,8.85)
note(.77,.699,'Budgets',muted,True,8.85,'center')
note(.954,.699,'Loss',muted,True,8.85,'right')
note(.009,.048,'The green line joins the strict vertices after clipping. The best single addition at budget 11 is absent from the best pair.',muted,False,9.05)
save('S37')

f=plt.figure(figsize=(8.75,3.59))
header(.009,'A','When is a chord cheaper?')
header(.51,'B','What is trusted evidence worth?')
note(.039,.815,'Share of local windows with a strict saving (%)')
note(.54,.815,'Break-even fee per local window, in point units')
for i in (0,1):
    ax=f.add_axes([.069+.503*i,.247,.389,.406])
    for g,col,mark in [(0,ink,'o'),(1,red,'s'),(4,teal,'^')]:
        x=d[(d.design=='binding')&(d.h==0)&(d.g==g)&(d.tolerance==0)].sort_values('alpha')
        v=x.file_break_even if i else 100*x.price_cheaper/x.windows
        ax.plot(range(7),v,lw=1.4,ms=4.15,marker=mark,color=col,label=f'g = {g}')
    ax.grid(axis='y',lw=.55,color=grey)
    ax.set(xticks=range(7),xticklabels=labs,xlabel='Charge for a price reply',ylim=(-2,104) if not i else (-.3,13.9),yticks=[0,25,50,75,100] if not i else [0,3,6,9,12])
    ax.legend(frameon=False,loc='upper left',ncol=3,bbox_to_anchor=(-.04,1.37),fontsize=8.65,handlelength=1.6,columnspacing=1.25,handletextpad=.42)
note(.009,.047,'Each reply incurs a production fee g. The 27,449 local windows require zero loss. Confirmed coordinates still leave lists to obtain.',muted,False,8.85)
save('S38')

