"""Independent reconstruction of Online Appendix S43.

No generation code is imported. Rebuild marginal losses backwards,
check every disclosed optimum and the retained adversarial blocks.
Confirm attainable depth by replay, and exclude one less query using a
depth-limited search over experiments and outstanding obligations.
"""
import csv
from fractions import Fraction as Q
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent / 'Evidence' / 'Limits' / 'dyadic'


def rows(name):
    with (ROOT/(name+'.csv')).open(encoding='utf-8-sig', newline='') as fp:
        return list(csv.DictReader(fp))


def official():
    """Check per-scale odds, total, log-loss tangent bounds and grade protection."""
    count = [80,6,2,8,2,6,776]
    u = [900000,30000,27850,27850,27340,27340,1200]
    def total(x):
        return sum(n*y for n,y in zip(count,x))
    unit = 10**6
    gap = Q(total(u),1000*sum(count))
    lower = [Q(20*unit*x,21*unit-x) for x in u]
    upper = [Q(21*unit*x,20*unit+x) for x in u]
    assert lower[0]>max(upper[1:]) and upper[4]<lower[1]+gap
    assert upper[-1]<min(lower[:-1])
    witnesses = [([899560,29090,27850,29190,27340,27340,1200+Q(29940,776)],{0,3}),
                 ([899560,30000,27850,27850,28660,27340,1200+Q(32560,776)],{0,1,4})]
    for v,kept in witnesses:
        assert total(v)==total(u) and sum(count[j] for j in kept)==88
        assert all(a<=z<=b for a,b,z in zip(lower,upper,v))
        assert min(v[j]-v[i] for j in kept for i in set(range(7))-kept)>=gap
        assert total([max(Q(x-y,y)-Q(1,200), Q(y-x,unit-y)) for x,y in zip(u,v)])<0
    return total(u)


def backward(L,N,J,s):
    """Starting at the root use child locations and the two possible slopes."""
    u,v = N+1-s,N
    t = v+s
    p = {t:N+1+s*sum(2*4**h for h in range(s.bit_length()-1))}
    for j in range(t+1,J+1):
        p[j]=p[j-1]+s*s
    slope = s*s
    while u<v:
        w = (v-u+1)//2
        if L<u+w:
            v-=w
            step = s*w
        else:
            u+=w
            step = 2*s*w
        assert step<=slope
        while t>v+w:
            p[t-1]=p[t]-step
            t-=1
        slope=step
    assert t==L+1 and p[t]==N+1 and 1<=p[t]-L<=slope
    assert 4*s*s<N and p[J]<2*N
    return p


def smaller_impossible(keys,table,depth):
    """Try to satisfy all obligations with depth-1 tests.

    The state carries a set of hypotheses and a bit set of missing point
    queries. Only tested caps that can be needed by a surviving hypothesis
    matter. A test giving one possible answer can wait until a leaf.
    """
    options = []
    for i,labels in table.items():
        cells = {}
        for k,lab in zip(keys,labels):
            cells[lab]=cells.get(lab,0)|(1<<k)
        if len(cells)>1:
            options.append((1<<i,tuple(cells.values())))
    @cache
    def feasible(H,missing,d):
        if missing.bit_count()<=d:
            return True
        if d<2:
            return False  # distinct k require distinct remaining tests
        for bit,cells in options:
            parts = [h&H for h in cells if h&H]
            if len(parts)==1:
                continue
            for h in sorted(parts,key=int.bit_count,reverse=True):
                need = (h|(h>>1)) & missing & ~bit
                if not feasible(h,need,d-1):
                    break
            else:
                return True
        return False
    all_keys = sum(1<<k for k in keys)
    assert not feasible(all_keys,all_keys|(all_keys>>1),depth-1)
    feasible.cache_clear()


def verify_trees(row,responses,paths,N):
    m,s = int(row['m']),int(row['s'])
    keys = sorted(responses)
    for service in ('binary','coarse','micro','exact','individual'):
        def observation(k,i):
            r,z = responses[k][i]
            if service=='individual':
                return r,k if i<k else 0
            if service=='binary':
                return r
            if service=='exact':
                return r,z
            return r,z//(N*{'micro':1,'coarse':1000}[service])
        table = {i:tuple(observation(k,i) for k in keys) for i in range(1,2*m)}
        # Two identical transcripts must lead to the same action or stop.
        decisions = {}
        worst=0
        for a,k in enumerate(keys):
            rec = paths.pop((m,service,k))
            cuts = list(map(int,rec['cuts'].split()))
            assert len(cuts)==int(rec['queries']) and {k-1,k}<=set(cuts)
            worst=max(worst,len(cuts))
            transcript=()
            for i in cuts:
                assert decisions.setdefault(transcript,i)==i
                transcript+=((i,table[i][a]),)
            assert decisions.setdefault(transcript,None) is None
        assert worst==int(row[service])
        smaller_impossible(keys,table,worst)


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    unit = official()
    instances = {(int(x['m']),int(x['k'])):x for x in rows('Instances')}
    sample = {(int(x['m']),int(x['k']),int(x['i'])):x for x in rows('Replies')}
    paths = {(int(x['m']),x['service'],int(x['k'])):x for x in rows('Policies')}
    sizes = rows('Summary')
    assert [int(x['m']) for x in sizes]==list(range(4,32))+[34,48,64,66,128,130,256,512,1024]
    assert (len(instances),len(sample),len(paths))==(1556,644,2660)
    visits=blocks=trees=0
    for row in sizes:
        m,s,M = (int(row[c]) for c in ('m','s','M'))
        assert s<=m-2<2*s and not s&(s-1) and M==m*s*s
        assert int(row['firms'])==880*M and int(row['caps'])==2*m+1
        assert int(row['thresholds'])==s and int(row['offline'])==2
        assert int(row['shifted_firms'])==8800*m*9**m
        assert int(row['shifted'])==int(row['old_designated'])==int(row['binary'])==s.bit_length()
        assert int(row['old_max'])==int(row['individual'])==(2 if s==2 else 3)
        H=4*M+2
        first=2*M-2*m
        J=H-first
        N=J-m-3
        E=Q(row['E'])
        costs={}
        root=None
        scans=tests=0
        for k in range(m+2,m+2+s):
            L=H-1-(first+k)
            rec=instances.pop((m,k))
            assert [int(rec[z]) for z in ('L','J','N','leaf_jump','left','right')]==[L,J,N,N+1-L,k-1,k]
            p=backward(L,N,J,s)
            assert Q(rec['terminal_loss'])==Q(p[J],N)
            total=Q(p[J],N)+Q(8*M-J,4)
            assert 0<E<28616 and unit*M==(80*900000+8*28616+16*28666+776*E)*M-50*total
            sch=(80*900000+8*28616)*M
            col=[]
            for i in range(2*m+1):
                d=first+i
                if d==2*M:
                    r,b,c,z=H-2,0,4*M,0
                else:
                    assert d+2*M<4*M
                    # Fixed d and t moves: use all d C entrants then the
                    # cheapest loss prefix. Test the target from both sides.
                    b0=H-1-d
                    assert p.get(b0-1,b0-1)>0
                    r=H-1 if p.get(b0,b0)<=N else H
                    b,c=r-d,d
                    assert 0<b<=J and 0<=8*M-r<=6*M
                    z=p.get(b,b)
                    if r==H:
                        assert b>=L+2 and p[L+1]>N and L<=N
                    else:
                        assert b<=L
                assert r==H-int(i>=k)-int(i==2*m)
                value=sch*N+50*(r*N-z)
                assert value>=(sch+200*M)*N
                col.append((r,value))
                if m in (6,18):
                    entry=sample.pop((m,k,i))
                    assert [int(entry[v]) for v in ('d','turnover','B','C','retained_A','loss_numerator','N')]==[d,r,b,c,8*M-r,z,N]
                    assert Q(entry['aggregate_millionths'])==Q(value,N)
                if 0<i<2*m:
                    assert i+m*r>m*H
                scans+=1
            # Price proof at the last high is insufficient even on the
            # endpoint chord. Forward reuse has no first low list at k.
            assert H*m-(k-1)<=(H-1)*m and col[k-1][0]>col[k][0]
            assert all(r==H if i<k else r==H-1 for i,(r,z) in enumerate(col[:-1]))
            endpoints=(col[0],col[-1])
            if root is None:
                root=endpoints
            assert endpoints==root
            costs[k]=col
        # Rephrase the adversary directly in threshold rather than L order.
        for h in range(2,s.bit_length()):
            w=2**h
            for lo in range(m+2,m+2+s,w):
                mid=lo+w//2
                for i in range(1,2*m):
                    group=range(lo,mid) if i>=mid-1 else range(lo+3*w//4,lo+w)
                    assert len({costs[k][i] for k in group})==1
                    tests+=1
        assert tests==int(row['block_checks']) and scans==int(row['point_replies'])
        blocks+=tests
        visits+=scans
        if s<=64:
            verify_trees(row,costs,paths,N)
            trees+=5
        else:
            assert not any(row[x] for x in ('exact','coarse','micro'))
    assert not instances and not sample and not paths
    print('Verified probability conditions,',visits,'responses,',blocks,'block tests,',
          trees,'minimax depths and all returned policies.')


if __name__=='__main__':
    main()
