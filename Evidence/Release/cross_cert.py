"""Verify wide-range inputs and variable fill anchors using integer arithmetic.

Uses the same tested directed logarithm primitive and scale as weights_proof.
No optimizer or firm files are loaded. Costs below the fill level are allowed.
"""
from collections import Counter
from itertools import repeat
from functools import lru_cache
from weights_proof import B,Q,E,log_floor,log_ceil,score_hash,D,up,clip
import gzip,json,hashlib,sys,time

def low(x,y):
    assert x>0 and y>0
    if x==y:return 0
    # Range reduction by powers of 2 if required, maintaining outward bounds.
    k=0
    while x>2*y:y+=y;k+=1
    while y>2*x:x+=x;k-=1
    return log_floor(x,y)+k*(log_floor(2,1) if k>=0 else log_ceil(2,1))
def high(x,y):return -low(y,x)
def cert(data):
    n=data['n'];k=(n+9)//10
    u=[];s=[];m=[]
    for a,b,z,r in data['pairs']:
        assert all(type(v)==int for v in (a,b,z,r))
        assert 0<a<B and 0<b<B and z in (0,1) and 0<r<=n
        assert int((a/B)*B)==a and int((b/B)*B)==b
        u.extend(repeat(a<<20,r));s.extend(repeat(b<<20,r));m.extend(repeat(z,r))
    assert n==len(u) and sum(m)==k and sorted(u,reverse=True)==u
    M=sum(u)
    G=up(M,1000*n);g=M//(1000*n)
    lhs=[up(20*x*Q,21*Q-x) for x in u]
    rhs=[21*x*Q//(20*Q+x) for x in u]
    # A lower enclosure of f. The effect of one unit of uncertainty in e^-rho
    # on the anchor is below one unit for every u in (0,1).
    f=[x*E.numerator*Q//(x*E.numerator+(Q-x)*E.denominator) for x in u]
    assert all(0<a<b<b+2<c<Q for a,b,c in zip(lhs,f,rhs))
    t=clip(data['z'],max(z for z,yes in zip(lhs,m) if not yes),
           min(z for z,yes in zip(rhs,m) if yes)-G)
    L=[max(l,t+G) if yes else l for l,yes in zip(lhs,m)]
    H=[h if yes else min(h,t) for h,yes in zip(rhs,m)]
    assert all(a<=b for a,b in zip(L,H))
    nu=data['nu']
    def init(x):
        if nu>Q:return max(x,Q-Q*Q//nu)
        if nu<-Q:return min(x,Q*Q//(-nu))
        return x
    trial=[clip(init(y),a,b) for y,a,b in zip(f,L,H)]
    diff=M-sum(trial)
    i=max(range(n),key=lambda i:(H[i]-trial[i]) if diff>=0 else (trial[i]-L[i]))
    trial[i]+=diff
    assert sum(trial)==M and all(a<=x<=b for x,a,b in zip(trial,L,H))
    assert min(y for y,j in zip(trial,m) if j)>=max(y for y,j in zip(trial,m) if not j)+G
    expense=sum(r*max(high(x,y)-Q//200,high(Q-x,Q-y)) for (x,y),r in Counter(zip(u,trial)).items())
    assert expense<=0
    score=sum(x*y for x,y in zip(s,m));ideal=sum(sorted(s,reverse=True)[:k])
    tree=data['tree']
    row=dict(id=data['id'],n=n,k=k,incumbent=sum(s[:k]),unrestricted=ideal,achieved=score,swaps=sum(m[k:]),
             primal_upper=expense,score_hash=score_hash(data['pairs']),nodes=len(tree))
    if not tree:
        assert score==ideal
        return row|dict(bound=score,gap=0,optimal=True,leaves=0)
    c=data['c'];assert 0<c<Q
    def nu_lo(x):return x*Q//(Q-c)
    def nu_hi(x):return up(x*Q,Q-c)
    # w_i lies in [w,w+2] after scaling by Q.
    w=[min(h,max(c,z)) for h,z in zip(rhs,f)]
    assert max(w)+2<Q
    S=sum(j*(high(Q-y,Q-x)+nu_hi(y+2-x)) for (x,y),j in Counter(zip(u,w)).items())
    assert S>=0
    left,right=data['window']
    first=tree[0][1];last=tree[0][2]
    assert 0<=left<=k<=right<=n and 0<first<=last<Q-G
    assert last>=rhs[k-1]+1-g
    assert first<=lhs[k]-1 or (first<f[k] and low(f[k],first)+nu_lo(f[k]-first)>S)
    assert (not left or lhs[left-1]-1>last) and (right==n or rhs[right]+1<first+g)
    rng=range(left,right);width=right-left;needed=k-left
    fixed=sum(s[:left]);values=s[left:right]
    @lru_cache(maxsize=32)
    def cost_in(z):
        # The potential difference uses log((1-w)/(1-z)) - nu (z-w).
        return [max(0,low(Q-w[i]-2,Q-z)-nu_hi(z-w[i])) if z>w[i]+2 else 0 for i in rng]
    @lru_cache(maxsize=32)
    def cost_out(z):
        # Permit w>f. Below the anchor add the positive log-odds deficit.
        return [max(0,low(Q-w[i]-2,Q-z)+nu_lo(w[i]-z)+
                 max(0,low(f[i]*(Q-z),z*(Q-f[i])))) if z<w[i] else 0 for i in rng]
    children=[[] for _ in tree]
    for i,(parent,a,b,op,v) in enumerate(tree):
        assert all(type(r)==int for r in (parent,a,b)) and (type(v)==int or v is None)
        assert first<=a<=b<=last
        if i:
            assert 0<=parent<i
            children[parent].append(i)
        else:assert parent==-1
    def leaf(a,b,yes,no,rate):
        p=cost_in(a+g);q=cost_out(b)
        take=set(j for j in range(width) if q[j]>S or lhs[j+left]-1>b)
        drop=set(j for j in range(width) if p[j]>S or rhs[j+left]+1<a+g)
        for j in yes:take.update(i for i in range(j+1) if values[i]>=values[j])
        for j in no:drop.update(i for i in range(j,width) if values[i]<=values[j])
        k0=needed-len(take)
        if k0<0 or len(drop)>width-needed or take.intersection(drop):return 'boxes',None
        # Express costs in reference to all flexible elements not selected.
        free=[i for i in range(width) if i not in take and i not in drop]
        residual=S-sum(p[j] if j in take else q[j] for j in range(width))
        if sum(sorted(p[i]-q[i] for i in free)[:k0])>residual:return 'cost',None
        assert rate is not None and rate>=0
        fixed0=fixed+sum(values[i] for i in take)
        extra=sorted((values[i]*Q-rate*(p[i]-q[i]) for i in free),reverse=True)
        num=fixed0*Q+rate*residual+sum(extra[:k0])
        return 'price' if rate else 'order',up(num,Q)
    queue=[(0,(),())];counts=Counter();best=score;seen=set()
    while queue:
        i,y,n0=queue.pop()
        assert i not in seen
        seen.add(i)
        _,a,b,op,v=tree[i]
        sub=children[i]
        if op=='leaf':
            assert not sub
            label,val=leaf(a,b,y,n0,v);counts[label]+=1
            if val is not None:best=max(best,val)
            continue
        assert len(sub)==2
        h,j=sub
        if op=='split':
            assert a<v<b and tree[h][1:3]==[a,v] and tree[j][1:3]==[v,b]
            queue.extend(((h,y,n0),(j,y,n0)))
        else:
            assert op=='item' and 0<=v<width and tree[h][1:3]==tree[j][1:3]==[a,b]
            queue.extend(((h,y+(v,),n0),(j,y,n0+(v,))))
    assert len(seen)==len(tree)
    best=min(ideal,best)
    return row|dict(bound=best,gap=best-score,optimal=best==score,leaves=sum(counts.values()),categories=dict(counts))
def run(tag='X',save=False):
    f=D/f'weighted_{tag}_pack.json.gz'
    raw=f.read_bytes();pkg=json.loads(gzip.decompress(raw))
    tick=time.perf_counter();checks=[]
    for a in pkg:
        result=cert(a)
        checks.append(result)
        print(a['id'],result['nodes'],result['gap']/Q,round(time.perf_counter()-tick,2),flush=True)
    assert checks
    x=D/f'weighted_{tag}_verify.json'
    content=dict(scale=Q,packed_sha=hashlib.sha256(raw).hexdigest(),problems=checks)
    if tag in ('V','W'):
        earlier=json.loads(x.read_bytes())
        for a,b in zip(earlier['problems'],checks,strict=True):
            assert all(a[k]==b[k] for k in ('id','n','k','achieved','swaps','score_hash','bound','gap'))
    else:
        if save:x.write_text(json.dumps(content,indent=2),encoding='utf8')
        assert content==json.loads(x.read_bytes())
    return checks
if __name__=='__main__':
    assert not sys.flags.optimize
    for tag in [r for r in sys.argv[1:] if r!='--save'] or ['X']:run(tag,'--save' in sys.argv)
