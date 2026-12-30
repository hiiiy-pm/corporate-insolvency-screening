"""S66. Vary the upper charge on fixed French windows.

The unit is one penny. L,H,B are integers and the interval [L,H] is real.
Compare the uniform length threshold with the coarse slope tests, their
length refinement and a benchmark that prices the two ends on each clip.
The comparisons concern forced inclusion, not improvement in the objective.
"""
import csv
from fractions import Fraction as Q
from pathlib import Path

from LogPairs import frames
from Span import threshold, solve

OUT = Path(__file__).resolve().parent / 'band'
L, B = 300, 190


def residuals():
    """At H=680,...,759 only p=2 can evade both S60 slope tests.

    Keep this stratum unchanged at H=760 as a boundary control. All rows
    with N<2 or a sufficient free menu are outside this comparison.
    """
    windows = eligible = 0
    clips = []
    for (w,m,x,U), z, a in frames():
        windows += 1
        n = U-x
        if n < 2 or m*x < w:
            continue
        eligible += 1
        p = m//w
        if p != 2:
            assert 680 >= B*(p+2) or L <= B*(p-1)
            continue
        # Heights in pence relative to the left support. At every tested
        # H the minimum at H is x and at L it is U. The cheapest rival at
        # either end is its neighbour. A free predecessor cannot beat it.
        v = [-B*(m*j//w) for j in range(x,U+1)]
        assert all(u-r in (2*B,3*B) for u,r in zip(v,v[1:]))
        # The loss of {x,U} peaks at the crossing in [2B,3B].
        loss = Q(max(i*(v[-1]-v[0])-n*(u-v[0]) for i,u in enumerate(v)),n)
        assert 0 <= loss <= Q(B*(n-1),n)
        clips.append((w,m,x,U,z,a,loss,v[0]-v[1],v[-2]-v[-1]))
    return windows, eligible, clips


def audit(w,m,x,U,z,a,H,loss,first,last):
    """Run S63 on every additional window at every eligible integer H."""
    e, pair, _, anchor = solve(w,m,x,U,L,H,B)
    assert anchor == x and x in pair and e <= loss
    return dict(key=z['key'],pop=z['pop'],a=a,c=a+w,b=int(z['b']),
                x=x+a,U=U+a,N=U-x,band=int(z['band']),
                start_H=L+threshold(U-x,B),end_H=4*B-1,
                first_drop_pence=first,last_drop_pence=last,
                ends_loss=loss,optimum=e)


def write(name, data):
    with (OUT/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def main():
    windows, eligible, clips = residuals()
    summaries, extra = [], {}
    # H<681 cannot satisfy the uniform length bound for any N>=2.
    # H>=760 leaves no p for which both S60 slope tests fail.
    for H in range(680,761):
        old = uniform = refined = instance = fixed_gap = 0
        passed = []
        for w,m,x,U,z,a,loss,first,last in clips:
            n = U-x
            E = B*(n-1)//n
            coarse = H >= 4*B or L <= B
            length = H-L >= threshold(n,B)
            local = H >= 3*B+E+1 or L <= 2*B-E-1
            gap = max(H-first,last-L)
            assert not (coarse or length) or local
            assert not local or gap > loss
            old += coarse
            uniform += length
            refined += local
            instance += gap > loss
            fixed_gap += gap >= B
            if not length or coarse:
                continue
            row = audit(w,m,x,U,z,a,H,loss,first,last)
            # Compress repeated rows only after checking that the optimum
            # value is unchanged across the eligible upper endpoints.
            key = z['key'],a+x,a+U
            assert extra.setdefault(key,row) == row
            passed.append((row,gap))
        assert len(passed) == len({(r['key'],r['x'],r['U']) for r,_ in passed})
        summaries.append(dict(L=L,H=H,B=B,windows=windows,eligible=eligible,
                              p2=len(clips),coarse=old,uniform=uniform,
                              local=refined,gap_B=fixed_gap,instance=instance,
                              added=len(passed),screens=len({r['key'] for r,_ in passed}),
                              positive=sum(r['optimum']>0 for r,_ in passed),
                              band=sum(r['band'] for r,_ in passed),
                              positive_band=sum(r['band'] for r,_ in passed if r['optimum']>0),
                              below_B=sum(gap<B for r,gap in passed),
                              ends_worse=sum(r['ends_loss']>r['optimum'] for r,_ in passed)))
    assert windows == 93736 and eligible == 31279 and len(clips) == 948
    OUT.mkdir(exist_ok=True)
    write('Summary',summaries)
    write('Clips',[extra[k] for k in sorted(extra)])
    print('Uniform versus coarse:',len(extra),'distinct additional windows,',
          sum(r['added'] for r in summaries),'window and upper-charge combinations.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()
