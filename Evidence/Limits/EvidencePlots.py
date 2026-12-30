"""Figures 9--11. Plot only computed tables. All loss data are in pence."""
from pathlib import Path
from fractions import Fraction as Q
import csv
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle


root=Path(__file__).resolve().parent
out=Path(sys.argv[1]) if len(sys.argv)>1 else root.parents[1]/'Source'
out.mkdir(exist_ok=True,parents=True)
navy,teal,rust,gray,pale='#334f67','#14766f','#a84c28','#455e6e','#d5e1e4'
plt.rcParams.update({'font.family':['Arial','DejaVu Sans'],'font.size':10,
    'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,
    'axes.spines.left':False,'axes.edgecolor':'#879da7','axes.axisbelow':True,
    'ytick.major.size':0,'xtick.major.size':3,'text.color':navy,
    'axes.labelcolor':navy,'xtick.color':gray,'ytick.color':gray,'legend.frameon':False})
def rows(s):
    with (root/(s+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)
def note(x,y,t,c=gray,s=9.8,b=False):
    fig.text(x,y,t,color=c,weight='bold' if b else 'normal',fontsize=s,va='center')
def label(x,i,title,sub):
    note(x,.936,i,teal,12,True)
    note(x+.03,.936,title,navy,11.5,True)
    note(x+.03,.852,sub,gray,9.8)
def save(n):
    fig.savefig(out/f'Figure_{n}.pdf',metadata={'CreationDate':None,'ModDate':None,
                 'Creator':'Matplotlib / decision analysis'})
    plt.close(fig)
def axis(x,y,w,h):
    a=fig.add_axes([x,y,w,h])
    a.grid(axis='y',color=pale,lw=.7)
    return a


def percent(n,d):
    return 100*float(n)/float(d)

# The table separates coincident curves. Use an explicitly transformed ordinate
# so that the difference between 3 pence and zero remains legible.
fig=plt.figure(figsize=(8.75,3.58))
label(.005,'A','Worst loss by reserve size','Loss in pence on a log(1 + loss) scale')
a=axis(.058,.187,.39,.572)
data=sorted(rows('optimum/Bounds'),key=lambda r:int(r['k']))
k=np.array([int(v['k']) for v in data])
assert list(k)==list(range(1,7))
for key,title,col,mark,ls,lw,sz in [
        ('geometric_pence','Geometric',navy,'s','-',1.8,6.9),
        ('winner_pence','Grid prefix',rust,'o','--',1.65,4.6),
        ('optimal_pence','Optimal',teal,'^',':',2,4.3)]:
    vals=np.array([int(v[key]) for v in data])
    a.plot(k,np.log1p(vals),ls,color=col,marker=mark,lw=lw,ms=sz,
           mfc=col if key=='optimal_pence' else 'white',mew=1.2,label=title)
ticks=[0,3,10,35,92,189]
a.set(xticks=k,xlim=(.8,6.2),yticks=np.log1p(ticks),yticklabels=ticks,
      ylim=(-.16,5.6),xlabel='Places available')
a.legend(loc='lower left',fontsize=9.2,handlelength=1.9,borderaxespad=.15)
label(.505,'B','When do price winners fall short?','Two places, 21,419 arithmetic states')
# Enumerate the extra tied alternatives on states where restricting to
# designated price winners can lose. Offset zero is forced at t=380.
tied_worst=int(data[1]["optimal_pence"])
failed=0
for v in rows('optimum/States'):
    opt=int(v['optimum2'])
    if int(v['winner_only2'])==opt:
        continue
    P,d,g,s,J=(int(v[n]) for n in ('P','d','g','s','J'))
    j=np.arange(J+1,dtype='int64')
    costs=d*((P*j+g)%s)+np.r_[0:191,380][:,None]*j
    delta=costs-costs.min(axis=1)[:,None]
    win=delta[:,(delta==0).any(axis=0)]
    best=int(np.minimum(delta[:,0,None],win).max(axis=0).min())
    failed+=int(best>opt)
    tied_worst=max(tied_worst,best)
assert failed==499
def table(x,y,w,h,head,rowset,xx,coloured=(),sz=9.6):
    ar=fig.add_axes([x,y,w,h])
    n=len(rowset)
    ar.set(xlim=(0,1),ylim=(0,n+1.1))
    ar.axis('off')
    for lev,items in enumerate([head]+rowset):
        yy=n-lev
        if lev>0 and lev%2:ar.add_patch(Rectangle((0,yy),1,1,facecolor='#edf4f5'))
        for i,(xcol,txt) in enumerate(zip(xx,items)):
            hot=lev and i in coloured
            ar.text(xcol,yy+.5,txt,fontsize=sz if lev else sz-.45,
                    ha='center' if i else 'left',va='center',
                    weight='bold' if not lev or hot else 'normal',
                    color=teal if hot else navy)
    ar.axhline(n,color=navy,lw=.9);ar.axhline(.01,color=navy,lw=.9)
table(.503,.241,.483,.511,['Selection rule','Worst (p)','Misses'],
      [['Prefix',str(data[1]['winner_pence']),f"{int(data[1]['improved']):,}"],
       ['Any designated winners',data[1]['winner_only_pence'],data[1]['need_nonwinner']],
       ['Include every tie',str(tied_worst),f'{failed:,}'],
       ['All budgets',data[1]['optimal_pence'],'0']],
       [.018,.676,.898],(2,),9.9)
note(.514,.148,'Misses count states with avoidable loss.',s=9.5)
note(.514,.074,'Equal maxima can mask different choices.',teal,9.6,True)
save(9)

def stamp(ax,x,y,s,c=navy,size=9.7,b=False,ha='center'):
    ax.text(x,y,str(s),va='center',ha=ha,color=c,fontsize=size,
            weight='bold' if b else 'normal',clip_on=False)
def canvas(p):
    ax=fig.add_axes(p)
    ax.set_axis_off()
    ax.set_xlim(0,1)
    ax.set_ylim(0,1)
    return ax
mist,sea,sky,coral='#ebf6f3','#268d85','#577fb2','#c36136'
fig=plt.figure(figsize=(8.65,3.64))
label(.006,'A','Which proposals recover the optimum?','Misses for each combination of searches')
tots=list(rows('ablate/Totals'))
assert [p['design'] for p in tots]==['inside','broad','transfer','threshold']
assert [int(p['windows']) for p in tots]==[1687248,4052,1473,1473]
c=canvas([.006,.13,.487,.66])
names=['local','greedy','base','nogreedy','four','nobase','near']
marks=['L','G','R','LR','GR','LG','LGR']
ticks=[.043,.117,.191,.37,.536,.727,.907]
for x,title in zip(ticks,('L','G','R','France','Broad','Extra','Repriced')):
    stamp(c,x,.94,title,gray,9.45,True)
for i,(kind,pattern) in enumerate(zip(names,marks)):
    y=.807-i*.119
    if i==6:c.add_patch(Rectangle((.002,y-.058),.993,.116,fc=mist,lw=0))
    if i in [0,3,6]:c.plot([.01,.996],[y+.061]*2,lw=.82,c=pale)
    members=[x for x,bit in zip(ticks,'LGR') if bit in pattern]
    c.plot([min(members),max(members)],[y]*2,c=sea,lw=1.45,zorder=1)
    for x in ticks[:3]:
        member=x in members
        c.scatter(x,y,s=34 if member else 24,fc=sea if member else 'white',
                  ec=sea if member else '#c9d8df',lw=.9,zorder=2)
    for x,d in zip(ticks[3:],tots):
        v=int(d[kind+'_miss'])
        stamp(c,x,y,f'{v:,}',teal if i==6 or v==0 else navy,9.95,v==0 or i==6)
note(.009,.05,'L   Local pairs      G   Greedy      R   Other proposals',gray,9.35)
label(.535,'B','When can search stop?','Window 7–41, loss in pence')
# S66.2 uses a right anchor. Derive each record and its switch loss
# directly from the rounded heights, retaining the nearest tied partner.
ex=next(z for z in rows('near/Misses') if z['design']=='threshold' and
        tuple(int(z[n]) for n in ('w','m','x','U'))==(103,462,7,41))
w,m,x,U,L,H,B=(int(ex[n]) for n in ('w','m','x','U','L','H','B'))
assert L <= B*(m//w-1)
D=[H*(U-j)-B*(m*U//w-m*j//w) for j in range(U,x-1,-1)]
R=[];best=0
for i in sorted(range(1,len(D)),key=lambda i:(-D[i],i)):
    if D[i]>max(0,max(D)-B) and Q(D[i],i)>best:
        best=Q(D[i],i)
        R.append((U-i,max(D)-D[i],max(v-h*best for h,v in enumerate(D))))
partners,gap,sw=zip(*R)
loss=list(map(max,zip(gap,sw)))
j=loss.index(min(loss))
assert Q(ex['near'])==Q(ex['two'])==min(loss[:2])==Q(ex['inward'])
assert gap[2]<min(loss[:2]) and loss[j]==Q(ex['exact']) and gap[j+1]>loss[j]
assert partners[j]==15 and len(partners)==7

a=axis(.591,.258,.391,.48)
a.set(ylim=(-5,200),xlim=(6.4,19.85),xticks=partners,yticks=[0,60,120,180])
a.axvspan(16,19.85,facecolor='#ecf2f7',zorder=-2)
a.plot(partners,gap,color=coral,marker='^',ms=6,ls=(0,(3,2)),mec='white',mew=.6,lw=1.5)
a.plot(partners,list(map(float,sw)),color=sky,marker='s',ms=5.7,mec='white',mew=.65,lw=1.6)
a.vlines(partners[j],0,float(loss[j]),ls=':',lw=1,color=sea)
a.plot(partners[j],float(loss[j]),'o',color=sea,ms=8,mec='white',mew=.8)
stamp(a,8.8,164,f'{float(loss[1]):.1f}',navy,9.5,True)
stamp(a,14.92,155,f'{float(loss[j]):.2f}',teal,9.4,True,'right')
stamp(a,17.88,34,'Skip',gray,9.3)
note(.643,.133,'Partner budget with 41 fixed',s=9.6)
note(.574,.05,'■   Switch loss',sky,9.65,True)
note(.788,.05,'▲   Endpoint gap',rust,9.65,True)
save(10)

fig=plt.figure(figsize=(8.65,3.64))
label(.005,'A','How four rates replace extra points','Archive 2019, two units per rate')
rec=next(q for q in rows('pathaudit/Orders') if
         (q['scope'],q['evidence'],q['key'],q['alpha'])==('positive','point','A2019','2'))
ints=lambda k:[int(i) for i in rec[k].split()]
path=ints('path')
dist=ints('labels')
h=int(rec['h'])
node=np.linspace(.05,.947,h+2)
assert len(dist)==len(node) and dist[-1]+int(rec['fixed'])==int(rec['optimum'])
graph=canvas([.005,.055,.516,.731])
from matplotlib.patches import FancyArrowPatch
stamp(graph,.001,.956,'Rate index',gray,9.3,True,'left')
stamp(graph,.997,.956,'Shortest path',teal,9.3,True,'right')
for i,k in zip(path,path[1:]):
    patharc=FancyArrowPatch((node[i],.66),(node[k],.66),arrowstyle='-|>',
       mutation_scale=9.5,shrinkA=7,shrinkB=7,linewidth=1.6,color=sea,
       connectionstyle='arc3,rad='+str(-.38 if k-i<3 else -.48))
    graph.add_patch(patharc)
for i,x in enumerate(node):
    visit=i in path
    graph.scatter(x,.66,s=171 if visit else 136,fc='#d4f1e9' if visit else '#f4f7fa',
                  ec=sea if visit else '#c3d4e0',lw=1.1 if visit else .7,zorder=2)
    stamp(graph,x,.66,('S' if not i else 'T' if i==h+1 else i),teal if visit else gray,9.4,visit)
    stamp(graph,x,.515,dist[i],navy if visit else gray,9.55,visit)
stamp(graph,.5,.412,'Minimum cost to each node, excluding fixed charges',gray,9.35)
graph.plot([.001,.993],[.33,.33],c=pale,lw=.8)
assert set(rec['prices'].split())==set(rec['reverse_prices'].split())
for y,rule,col,tag in [(.249,'Ties to lower rate',rust,'greedy'),
                       (.133,'Ties to higher rate',navy,'reverse'),(.017,'Shortest path',teal,'optimum')]:
    p,e2=(tag+'_prices',tag+'_extra') if tag!='optimum' else ('prices','extra')
    amt,pt=len(rec[p].split()),len(rec[e2].split())
    fixed=int(rec['fixed'])
    assert fixed+amt*int(rec['alpha'])+pt==int(rec[tag])
    stamp(graph,.003,y,rule,col,9.5,True,'left')
    stamp(graph,.395,y,f'{fixed} fixed + {amt} × 2 + {pt} points',navy,9.2,False,'left')
    stamp(graph,.974,y,rec[tag],col,10.8,True,'right')
label(.556,'B','When do extra rates pay?','Saving across 198 screens, in proof units')
data=list(rows('early/Support'))
fees=[int(v['fee']) for v in data]
ys=[int(v['one'])-int(v['global']) for v in data]
assert fees==list(range(len(fees))) and all(int(q['saving'])==y for y,q in zip(ys,data))
first=next(x for x,y in zip(fees,ys) if y)
last=1+max(x for x,y in zip(fees,ys) if y!=ys[-1])
assert (first,last)==(6,37)
a=axis(.605,.243,.375,.493)
a.set(xticks=[0,5,10,20,30,37,45],yticks=[0,13,26,39,52],xlim=(-.8,45.8),ylim=(-2.6,58))
a.fill_between(fees,ys,0,color='#ddf2ed',zorder=-1)
a.plot(fees,ys,color=sea,lw=1.95)
a.vlines(last,0,ys[last],color=sea,lw=.9,linestyle=':')
a.plot([first,last],[ys[first],ys[last]],'o',mfc=coral,mec='white',mew=.8,ms=6.8)
a.annotate('1 at 6',(first,ys[first]),xytext=(.45,20),color=rust,weight='bold',
           fontsize=9.4,arrowprops=dict(arrowstyle='-',color=coral,lw=.9))
stamp(a,25.5,54.5,'52 at 37',rust,9.5,True)
note(.594,.123,'Fee to verify support on one screen',s=9.55)
note(.599,.05,'One rate suffices up to a fee of 5.',teal,9.5,True)
save(11)
