"""Maximum-score replies with polynomial populations (Online Appendix S43).

Run with assertions enabled. Probabilities are measured in millionths.
B losses are expanded only after the common long prefix. The exact
tree calculation charges for both compulsory boundary inspections.
"""
import csv
from fractions import Fraction as Q
from functools import cache
from pathlib import Path
import Protected

OUT = Path(__file__).resolve().parent / 'dyadic'
SIZES = [*range(4,32),34,48,64,66,128,130,256,512,1024]


def output(name, rows):
    with (OUT/(name+'.csv')).open('w', newline='', encoding='utf8') as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def prefix(m, s, N, J, L):
    """Return the nontrivial part of N times cumulative loss."""
    a = N-s+1
    j, value, last = L, L, 1
    tail = {}
    for h in range(s.bit_length()):
        w = 2**h
        right = a+((L-a)//w+1)*w-1
        x = right+w
        y = N+1+2*s*(w*w-1)//3
        step, rem = divmod(y-value, x-j)
        assert not rem and last<=step<=s*s
        for t in range(j+1,x+1):
            tail[t] = value+(t-j)*step
        j, value, last = x, y, step
    assert j==N+s<=J and 4*s*s<N
    for t in range(j+1,J+1):
        tail[t] = value+(t-j)*s*s
    assert tail[L+1]==N+1 and tail[J]<2*N
    return tail


def protected(m, s, M, J, N, end):
    """Aggregate identical official vectors. Only B challenger scores vary."""
    total = Q(end,N)+Q(8*M-J,4)
    groups = Protected.reverse_inputs(M,m+2)
    B = dict(groups[3], count=8*M, s=28616+50*(1-total/(8*M)))
    groups = groups[:3]+[B]+groups[8:]
    E = 1200-(10364-50*total/M)/776
    groups[-1]['s'] = E
    assert 0<E<28616 and 0<total<8*M
    Protected.certify('dyadic',groups,88*M)
    return E


def matrix(m, s, instances, replies):
    M = m*s*s
    N, J, H = 2*M+m-1, 2*M+2*m+2, 4*M+2
    base = M*(80*900000+8*28616)
    end = N+1+2*s*(s*s-1)//3+(m+3-s)*s*s
    E = protected(m,s,M,J,N,end)
    outcomes = {}
    for k in range(m+2,m+2+s):
        L = J-1-k
        assert N-s+1<=L<=N and k<=2*m-1 and J<8*M
        loss = prefix(m,s,N,J,L)
        assert loss[J]==end
        def S(j):
            return j if j<=L else loss[j]
        column = []
        for i in range(2*m+1):
            d = 2*M-2*m+i
            if i==2*m:
                r,c,b = H-2,4*M,0
            else:
                assert 2*M+d<4*M
                r = next(t for t in range(H-2,H+1) if (t-4*M)*N>=S(t-d))
                c,b = d,r-d
                assert 0<b<=J and 0<=8*M-r<=6*M
                if r==H:
                    assert b>=L+2 and S(L)<=N<S(L+1)
                else:
                    assert b<=L
            gain = r*N-S(b)
            total = N*base+50*gain
            assert gain>=4*M*N and r==H-(i>=k)-(i==2*m)
            if 0<i<2*m:
                assert m*r>m*H-i
            column.append((r,total))
            if m in (6,18):
                replies.append(dict(m=m,k=k,i=i,d=d,turnover=r,B=b,C=c,retained_A=8*M-r,
                                    loss_numerator=S(b),N=N,aggregate_millionths=Q(total,N)))
        # Endpoint chord cannot prove the last high. H-1 at k is a missing
        # list. The two point replies close all other caps by transfer.
        assert m<k-1<2*m and column[k-1][0]==H and column[k][0]==H-1
        low = [H]+[H-1]*(2*m-1)+[H-2]
        up = [H]*(2*m)+[H-2]
        low[k-1], up[k] = H,H-1
        for i in range(2*m):
            up[i+1] = min(up[i+1],up[i])
            low[-i-2] = max(low[-i-2],low[-i-1])
        assert low==up==[z[0] for z in column]
        outcomes[k] = column
        instances.append(dict(m=m,k=k,L=L,N=N,J=J,leaf_jump=N+1-L,terminal_loss=Q(end,N),
                              left=k-1,right=k))
    assert len({(z[0],z[-1]) for z in outcomes.values()})==1
    # Test the adversarial sub-block for every query at every level.
    checks = 0
    for h in range(2,s.bit_length()):
        w = 2**h
        for u in range(N-s+1,N+1,w):
            for i in range(1,2*m):
                if J-i<=u+w//2+1:
                    keep = range(u+w//2,u+w)
                else:
                    keep = range(u,u+w//4)
                assert len({outcomes[J-1-L][i] for L in keep})==1
                checks += 1
    return outcomes, E, N, checks


def tree(m, s, outcomes, N, service, policies):
    """Bit-mask minimax with two boundary flags. The optimizer is replayed."""
    start = m+2
    H = 4*m*s*s+2
    def signal(i,k):
        r,g = outcomes[k][i]
        if service=='individual':
            # A high reply contains the first B where cumulative loss exceeds 1.
            return r,k if r==H else 0
        if service=='binary':
            return r,0
        if service=='exact':
            return r,g
        return r,g//(N*(1000 if service=='coarse' else 1))

    tests = []
    for i in range(1,2*m):
        masks = {}
        for k in outcomes:
            ans = signal(i,k)
            masks[ans] = masks.get(ans,0) | (1<<(k-start))
        if len(masks)>1:
            tests.append((i,tuple(masks.values())))

    def branch(mask,low,high,i,child):
        a = mask & -mask
        b = 1<<(mask.bit_length()-1)
        x = child & -child
        y = 1<<(child.bit_length()-1)
        return (child,(low and x==a) or x.bit_length()+start-2==i,
                (high and y==b) or y.bit_length()+start-1==i)

    @cache
    def solve(mask,low,high):
        if not mask&(mask-1):
            return 2-low-high,None
        best = (2*m+1,None)
        for i,groups in tests:
            worst = 0
            for g in groups:
                child = g&mask
                if not child:
                    continue
                if child==mask:  # A nonsplitting check can be postponed.
                    break
                worst=max(worst,solve(*branch(mask,low,high,i,child))[0])
                if worst+1>=best[0]:
                    break
            else:
                best = (worst+1,i)
        assert best[1] is not None
        return best

    initial = ((1<<s)-1,False,False)
    depth = solve(*initial)[0]
    observed = 0
    for k in outcomes:
        state = initial
        cuts = []
        while (i:=solve(*state)[1]) is not None:
            cuts.append(i)
            z = signal(i,k)
            mask = sum(1<<(j-start) for j in outcomes if signal(i,j)==z)
            state = branch(*state,i,state[0]&mask)
        assert state[0]==1<<(k-start)
        assert state[1:]==(k-1 in cuts,k in cuts)
        cuts.extend(j for j in (k-1,k) if j not in cuts)
        observed = max(observed,len(cuts))
        policies.append(dict(m=m,service=service,k=k,queries=len(cuts),
                             cuts=' '.join(map(str,cuts))))
    assert observed==depth
    solve.cache_clear()
    return depth


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    OUT.mkdir(exist_ok=True)
    summary,instances,replies,policies = [],[],[],[]
    for m in SIZES:
        s = 1<<((m-2).bit_length()-1)
        M = m*s*s
        cols,E,N,count = matrix(m,s,instances,replies)
        binary = (s+1).bit_length()
        # Matched thresholds on the earlier families. A last-interior
        # maximum-score diagnostic in S41 identifies every threshold.
        old = {Q(2*m+2,4*m+1-k) for k in cols}
        assert len(old)==s and Protected.tree(s,1,1)==binary
        row = dict(m=m,s=s,M=M,firms=880*M,caps=2*m+1,thresholds=s,offline=2,
                   binary=binary,coarse='',micro='',exact='',individual=2 if s==2 else 3,
                   old_designated=binary,old_max=2 if s==2 else 3,shifted_firms=8800*m*9**m,
                   shifted=binary,E=E,point_replies=s*(2*m+1),block_checks=count)
        if s<=64:
            for service in ('binary','coarse','micro','exact','individual'):
                value = tree(m,s,cols,N,service,policies)
                if row[service]!='':
                    assert row[service]==value
                row[service]=value
            assert 2<=row['individual']<=row['exact']<=row['micro']<=row['coarse']<=binary
        summary.append(row)
    for name,table in (('Summary',summary),('Instances',instances),('Replies',replies),
                       ('Policies',policies)):
        output(name,table)
    print(len(summary),'scales,',len(instances),'instances,',len(policies),'tree paths,',
          sum(v['point_replies'] for v in summary),'replies,',
          sum(v['block_checks'] for v in summary),'block checks.')


if __name__=='__main__':
    main()
