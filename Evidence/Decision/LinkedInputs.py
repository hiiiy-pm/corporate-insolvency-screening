"""Controlled extension. Arguments: prepared extract directory, historical root, output folder.
The first two paths follow Controlled/Calibrate.py. Requires prepared linked, dated panels.
The default grouped reproduction does not invoke this program."""
from Forecast import *
import sys,collections,hashlib,duckdb
w,archive,here=map(Path,sys.argv[1:])
here.mkdir(exist_ok=True,parents=True)
pkg=src
bank={};suff=collections.defaultdict(list);delta=collections.Counter();order=[]
v=w/'r4/field/panels_month'
man=pd.read_csv(pkg/'Controlled/ArchiveIndex.csv')
idx=pd.read_csv(w/'Index.csv'); idx=idx.loc[idx.kind=='court']
files=[(w/f).resolve() for f in idx.file]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert all(sha(p)==d and d in man.sha256.values for p,d in zip(files,idx.sha256))
seals=json.loads((pkg/'Bilateral/Seal.json').read_bytes())['files']
assert all(sha(v/k)==dig for k,dig in seals.items())
print('Checked hashes of indexed court shards and April files',len(files),len(seals),'late extract separate')
def data(i):return next(archive.glob(str(i)+'_*'))/'data'
inputs={p.stem[7:]:p for i in range(83,88) for p in data(i).glob('inputs_*.parquet')}
outcomes={p.stem[6:]:p for i in range(85,88) for p in data(i).glob('event_*.parquet')}
assert set(inputs)==set(outcomes) and len(inputs)==184
hist=pd.read_csv(pkg/'Bilateral/ChannelPaired.csv',dtype={'key':str}).query('share==90').set_index('key')
con=duckdb.connect()
con.execute("set threads=3")
allcourt=[str(f) for f in files]+[str(w/'court.parquet')]
print('publication range',con.execute('select min(pub),max(pub) from read_parquet(?,union_by_name=true)',[allcourt]).fetchone())
names=["Jugement d'ouverture de liquidation judiciaire","Jugement d'ouverture d'une procédure de redressement judiciaire"]
df=pd.concat([con.execute("select distinct sid::bigint sid,judge::date jd,pub::date pub from read_parquet(?,union_by_name=true) where sid>0 and corp and nature in (?,?) and judge<=pub and year(judge)>=2011",[fl]+names).df() for fl in allcourt],ignore_index=True)
df['jd']=pd.to_datetime(df.jd);df['pub']=pd.to_datetime(df.pub)
april_ids=pd.Index(np.concatenate([pd.read_parquet(v/f'P{k}.parquet',columns=[]).index.to_numpy() for k in hist.loc[hist['pop']=='vintage'].index]))
assert april_ids.is_unique and len(april_ids)==92951
# Check firm overlap separately from forward-time separation.
training=list(p for i in range(82,88) for p in data(i).glob('train*.parquet'))+list((w/'r3/work/panels_month').glob('T*.parquet'))+list(v.glob('T*.parquet'))
for src in [list(inputs.values()),training,list((w/'r3/field/panels_month').glob('XA*.parquet'))]:
    x=pd.DataFrame({'sid':april_ids}); overlap=con.execute('select count(*) from x semi join read_parquet(?,union_by_name=true) t on x.sid=t.sid',[[str(q) for q in src]]).fetchone()[0]
    assert overlap==0
    print('April overlaps in files, count',len(src),overlap)
con.close()
cache={}
def leads(t,ids):
    if t not in cache:
        h=df[(df.jd>t)&(df.jd<=t+pd.DateOffset(months=6))&(df.pub<=t+pd.DateOffset(months=8))]
        cache[t]=(h.groupby('sid').jd.min()-t).dt.days
    return cache[t].reindex(ids).fillna(0).to_numpy(int)
stats=[]; transitions=[]; inconsist=[]
for key,r in hist.iterrows():
    if r['pop']=='history':
        a=pd.read_parquet(inputs[key],columns=['sid','stamp','s','u','cell','fine','tie']).set_index('sid')
        t=a.stamp.iloc[0];assert a.stamp.nunique()==1
        L=leads(t,a.index)
        old=pd.read_parquet(outcomes[key],columns=['sid','lead']).set_index('sid').lead.reindex(a.index).to_numpy()
        if (old!=L).any():inconsist.append((key,int((old!=L).sum()),int((old>30).sum()-(L>30).sum())))
    else:
        a=pd.read_parquet(v/f'P{key}.parquet');t=pd.Timestamp('2026-04-28');L=leads(t,a.index)
    assert a.index.is_unique
    c=a.cell.to_numpy(int);grade=a.s.to_numpy(int);sched=c<2
    assert sum(sched)==r.slots
    s=grade*(a.u.sum()/1e6)/grade.sum()
    # Independent mask reconstruction: start at L, edit in score order, permit at
    # most d of the outer grade on each side. Use input order last.
    def choose(m,d,how='input'):
        take=sched.copy()
        for inside in [True,False]:
            sign=1 if inside else -1
            j=np.flatnonzero(sched==inside)
            far=((c[j]==0)|(c[j]==3)).astype(int)
            aux=j if how=='input' else (a.tie.to_numpy()[j] if how=='tie' else sign*a.fine.to_numpy()[j])
            k=np.lexsort((j,aux,far,sign*grade[j]))
            j=j[k][(np.cumsum(far[k])<=d)|(far[k]==0)][:m]
            assert len(j)==m
            take[j]=not inside
        return take
    F=choose(r.r_fixed,r.d);T=choose(r.r_reselect,r.d+r.extra)
    def hit(mask,cut=30):return int(np.count_nonzero(mask&(L>cut)))
    y=[hit(F&T),hit(F&~T),hit(T&~F),hit(F,30+7*int(r.frozen>0)),np.count_nonzero(F&~T)]
    expected=[r.common,r.only_fixed,r.only_reselect,r.late_fixed,r.swaps]
    if y!=expected: print('diff from paired file',key,y,expected)
    row=dict(pop=r['pop'],screen=key,stamp=str(t.date()),firms=len(c),events=hit(True,0),timely=hit(True),scheduled=hit(sched),expected_u=a.u.sum()/1e6,
        expected_scheduled=s[sched].sum(),expected_F=s[F].sum(),expected_T=s[T].sum(),observed_scheduled=hit(sched,0),observed_F=hit(F,0),observed_T=hit(T,0),
        common=y[0],fixed_only=y[1],new_only=y[2],wait=y[3],swaps=y[4],match=int(y==expected),same_mask=int(np.array_equal(F,T)))
    for label in (['tie','fine'] if r['pop']=='history' else []):
        A=choose(r.r_fixed,r.d,label);B=choose(r.r_reselect,r.d+r.extra,label)
        assert grade[F].sum()==grade[A].sum() and grade[T].sum()==grade[B].sum()
        row[label+'_fixed']=hit(A);row[label+'_new']=hit(B)
    for cutoff in [0,14,21,30,45,60,90]:
        for wait in ([0,1,2,3,4,5,6,7,14] if cutoff==30 else [0,7]):
            transitions.append([r['pop'],key,cutoff,wait,hit(F),hit(T),hit(F,cutoff+wait*int(r.frozen>0)),hit(T,cutoff),hit(F,cutoff)])
    stats.append(row)

    assert y==expected and not inconsist
    bank[key]=(a,L,t,s,r)
    if r['pop']=='history':
        j=np.flatnonzero(F^T)
        for i in j:
            if L[i]>30:
                sid=a.index[i]
                delta[sid]+=1 if T[i] else -1
                order.append((sid,t,int(T[i])-int(F[i])))
    u,n=np.unique(np.clip(s,1e-9,1-1e-9),return_counts=True)
    suff[t].append((logit(u),n,{v:(int((L>v).sum()),logit(np.clip(s[L>v],1e-9,1-1e-9)).sum()) for v in (0,30,37)}))

pd.DataFrame(stats).to_csv(here/'Linked.csv',index=False)
c=pd.DataFrame(transitions,columns='pop key lead wait keep30 new30 queued select keep'.split())
c=c.merge(pd.DataFrame(stats)[['screen','stamp']],left_on='key',right_on='screen')
c.groupby(['pop','stamp','lead','wait'])[['queued','keep','select']].sum().reset_index().to_csv(here/'Thresholds.csv',index=False)
pd.DataFrame([dict(discordances=len(order),unique_firms=len(delta),singletons=sum(abs(v)==1 for v in delta.values()),largest=max(map(abs,delta.values())),net=sum(delta.values()),positive=sum(v>0 for v in delta.values()),negative=sum(v<0 for v in delta.values()))]).to_csv(here/'Recurrence.csv',index=False)
data={};moment=[]
for t in sorted(suff):
    z=suff[t];x,w=[np.concatenate([row[i] for row in z]) for i in range(2)]
    y={l:tuple(sum(row[2][l][i] for row in z) for i in (0,1)) for l in (0,30,37)}
    data[t]=(x,w,y)
    moment.append({'stamp':str(t.date()),**{f'{k}{l}':y[l][i] for l in y for i,k in enumerate(('e','sum'))}})
pd.DataFrame(moment).to_csv(here/'Moments.csv',index=False)
co=coefficients(data).set_index('stamp')
print('historical linkage and sufficient statistics ready',len(bank),len(co),flush=True)
out=[];measures=[];waits=[]
from sklearn.metrics import average_precision_score
from threadpoolctl import threadpool_limits
from scipy.special import expit
def evaluate(key,t,a,L,s,r,kind,y,threshold):
    c=a.cell.to_numpy(int);K=int(r.slots);b=int(r.b);tag=str(t.date());truth=(L>threshold)
    v=a.s.to_numpy(int) if kind=='grade' else profile(y)
    def pools(d):
        for inside in (True,False):
            sign=1 if inside else -1
            j=np.flatnonzero((c<2)==inside)
            far=((c[j]==0)|(c[j]==3)).astype(int)
            order=np.lexsort((j,far,sign*v[j]))
            yield j[order][(np.cumsum(far[order])<=d)|(far[order]==0)]
    groups=[]
    for i in range(4):
        vs,ns=np.unique(v[c==i],return_counts=True)
        groups.extend([(i,int(z),int(w)) for z,w in zip(vs,ns)])
    p=Prefix(groups);g=p.target();D,R,M=p.limits(g);ex=p.solve(D,K,b,g);m=p.moves(D+ex,g)
    def mask(d,n):
        leave,join=pools(d);take=(c<2)
        take[leave[:n]]=False;take[join[:n]]=True
        assert take.sum()==K and int(v[take].sum())-p.inc==p.gain(d,n)
        return take
    keep=mask(D,M);flex=mask(D+ex,m)
    common_d=int(r.d+r.extra);cap=min(int(r.limit),common_d+b)
    best=mask(common_d,p.peak(common_d,cap))
    top=np.argsort(-v,kind='stable')[:K]
    def hits(idx):return int(truth[idx].sum())
    out.append(dict(key=key,pop=r['pop'],stamp=tag,model=kind,lead=threshold,n=len(s),K=K,expected=y.sum(),events=hits(slice(None)),
                    expected_top=y[top].sum(),observed_top=hits(top),D=D,R=R,M=M,fixed=max(0,M-D-b),extra=ex,
                    moves=m,keep_hits=hits(keep),flex_hits=hits(flex),keep_early=int((L[keep]>30).sum()),
                    flex_early=int((L[flex]>30).sum()),fixed_caps=hits(best),fixed_cap_moves=int((best&(c>=2)).sum()),
                    keep37=int((L[keep]>37).sum()),flex37=int((L[flex]>37).sum())))
    return keep,flex
with threadpool_limits(limits=1):
 for t in sorted(data):
    tag=str(t.date())
    if tag not in co.index:continue
    h=co.loc[tag]
    assert pd.Timestamp(h['last'])+pd.DateOffset(months=8)<t
    summary=collections.defaultdict(list)
    for key,(a,L,stamp,s,r) in bank.items():
        if t!=stamp:continue
        for kind in ['grade','fine','offset','slope','joint30','joint37','proxy30','proxy37']:
            if kind=='fine' and 'fine' not in a:continue
            threshold=30 if kind.endswith('30') else (37 if kind.endswith('37') else 0)
            y=a.fine.to_numpy() if kind=='fine' else scoring(s,h,kind)
            assert np.all((y>=0)&(y<=1))
            summary[kind].append((y,(L>threshold).astype(int)))
            keep,flex=evaluate(key,t,a,L,s,r,kind,y,threshold)
            if kind in ('joint30','proxy30'):
                q7=scoring(s,h,kind[:5]+'37')
                p0=profile(y);p7=profile(q7)
                assert np.all(p7<=p0)
                groups=[]
                for i in range(4):
                    vs,ns=np.unique(p7[a.cell.to_numpy()==i],return_counts=True)
                    groups.extend((i,int(z),int(w)) for z,w in zip(vs,ns))
                f=Prefix(groups);q=out[-1];D=q['D'];M=q['M']
                floor=(int(p0[a.cell.to_numpy()<2].sum())+int(np.sort(p0)[-f.K:].sum())+1)//2
                can=f.crosses(D,f.K,floor-f.inc)
                ok=int(p7[keep].sum())>=floor
                assert not ok or can
                waits.append(dict(key=key,pop=r['pop'],stamp=tag,method=kind,over=int(q['fixed']>0),delayed_keep=int(ok),delayed_any=int(can)))
    for kind,vv in summary.items():
        p,y=map(np.concatenate,zip(*vv));x=logit(np.clip(p,1e-9,1-1e-9));xx,w=np.unique(x,return_counts=True)
        off,alpha,beta=fit(xx,w,y.sum(),x[y>0].sum())
        measures.append(dict(stamp=tag,model=kind,N=len(x),events=y.sum(),expected=p.sum(),brier=np.mean((p-y)**2),
                        AP=average_precision_score(y,p),offset=off,intercept=alpha,slope=beta))
    print('forecast tests through',tag,flush=True)
pd.DataFrame(out).to_csv(here/'ForecastChecks.csv',index=False)
pd.DataFrame(measures).to_csv(here/'ByDate.csv',index=False)
pd.DataFrame(waits).to_csv(here/'MatureWait.csv',index=False)
print('Completed',len(out),'comparisons. No IDs or individual outcomes written.')
