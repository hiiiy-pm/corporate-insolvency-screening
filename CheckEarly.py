"""S67. Independent check of greedy purchases, packing and priced disclosure.

Use the graded curves and fixed execution portfolios, without importing the
production algorithms or reading the optimal orders from S65. Rebuild the
candidate cells, sweep intervals backwards for marginal point counts, and
check both upper and lower certificates for every returned order.
"""
from collections import defaultdict
from fractions import Fraction as F
from math import ceil
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parent
audit = run_path(str(ROOT/'CheckPoolAudit.py'))
read = audit['read']
fees = (1, 2, 4, 8)
lo, hi = F(300, 190), F(1300, 190)


def cells(Q):
    # Coverage changes only at the cutpoints. Traverse from the right
    # and overwrite earlier representatives of the same coverage.
    cuts = sorted({lo, hi}.union(t for info in Q.values() for t in info[3:] if lo<t<hi),
                  reverse=True)
    reps = {}
    for right, left in zip(cuts, cuts[1:]):
        group = frozenset(j for j in Q if Q[j][3] <= left and Q[j][4] >= right)
        if group:
            reps[group] = (left+right)/2
    return {reps[C]: C for C in reps if not any(C < D for D in reps)}


def count(Q, items):
    point = None
    n = 0
    for j in sorted(items, reverse=True):
        if point is None or Q[j][2] < point:
            n += 1
            point = j
    return n


def check_greedy(Q, prices, row, alpha, rule):
    todo = set(Q)
    seq = list(map(F, row[rule+'_prices'].split()))
    for t in seq+[None]:
        before = count(Q, todo)
        gains = {u: before-count(Q, todo-C) for u, C in prices.items()}
        best = max(gains.values(), default=0)
        if t is None:
            assert best <= alpha
        else:
            tied = [u for u in gains if gains[u] == best]
            assert best > alpha and t == (min if rule == 'greedy' else max)(tied)
            todo -= prices[t]
    assert len(row[rule+'_extra'].split()) == count(Q, todo)


def check_order(Q, y, row, alpha, name, cost, fixed):
    points = audit['as_set'](row[name+'_extra'])
    rates = list(map(F, row[name+'_prices'].split()))
    assert len(rates) == len(set(rates))
    assert all(lo < t < hi for t in rates)
    assert not points & fixed
    values = {t: min(v+t*i for i, v in enumerate(y)) for t in rates}
    for j, (h, (a,c), end, left, right) in Q.items():
        assert any(j<=i<c and y[i]>=h for i in points) or any(
            ceil(v-j*t) >= h for t, v in values.items())
    assert int(row[cost]) == len(fixed) + len(points) + alpha*len(rates)


def check_marks(Q, row, alpha, fixed):
    marks = audit['as_set'](row['marks'])
    assert marks <= Q.keys()
    # Validate disjoint point intervals and the depth of open rate
    # intervals by an independent endpoints sweep.
    assert count(Q, marks) == len(marks)
    depth = 0
    events = []
    for j in marks:
        a,b = Q[j][3:]
        if a < b:
            events.extend([(a,1), (b,-1)])
    for _,change in sorted(events):
        depth += change
        assert 0 <= depth <= alpha
    assert len(fixed)+len(marks) == int(row['lower'])
    # Reconstruct the four sizes with occupancy sets for integer
    # budgets. Ties at the end of a cell do not affect cardinality.
    lengths = []
    for order in [sorted(Q), sorted(Q,reverse=True),
                  sorted(Q,key=lambda j:(Q[j][4]-Q[j][3],j)),
                  sorted(Q,key=lambda j:(Q[j][2]-j,Q[j][4],j))]:
        used = set()
        times = []
        for j in order:
            covered = set(range(j, Q[j][2]+1))
            if covered.isdisjoint(used):
                used.update(covered)
                times.append(Q[j][3:])
        ends = []
        dropped = 0
        for a,b in sorted(times):
            if a < b:
                ends = sorted([v for v in ends if v > a]+[b])
                if len(ends) > alpha:
                    ends.pop()
                    dropped += 1
        lengths.append(len(times)-dropped)
    assert max(lengths) == len(marks)
    assert lengths == list(map(int, row['four_bounds'].split()))


def priced(status):
    # Evaluate edge and one-rate costs from reconstructed intervals,
    # then integrate the count of screens still buying at each unit fee.
    keys = {k for k,e in status}
    columns = ('edge','one','global')
    costs = [sum(status[k,'support'][i] for k in keys) for i in range(3)]
    gains = [[status[k,'point'][i]-status[k,'support'][i] for k in keys] for i in range(3)]
    assert all(min(g)>=0 for g in gains)
    saved = list(read('Limits/early/Support'))
    assert len(saved) == max(map(max, gains))+1
    for fee,row in enumerate(saved):
        assert int(row['fee']) == fee
        assert int(row['saving']) == costs[1]-costs[2]
        for i,mode in enumerate(columns):
            active = sum(v>fee for v in gains[i])
            assert int(row[mode+'_take']) == active and int(row[mode]) == costs[i]
            costs[i] += active


def main():
    cases = {row['key']:row for row in read('Release/tables/Cases')}
    curves, plans = defaultdict(list), defaultdict(dict)
    for row in read('Release/tables/Curves'):
        curves[row['key']].append(int(row['moves']))
    for row in read('Limits/ceilings/Plans'):
        if row['design'] == 'main':
            plans[row['key']][int(row['U'])] = F(row['exact']), audit['as_set'](row['exact_lists'])
    data = list(read('Limits/early/Decisions'))
    detail = {(row['key'],row['evidence'],int(row['alpha'])): row for row in data}
    assert len(data) == len(detail) == 1584
    status = {}
    for key,y in curves.items():
        support = audit['JOINT']['support'](y)
        for scope,pol,n,fixed,Q in audit['prepare'](y,support,cases[key],plans[key]):
            if scope != 'all':
                continue
            # S65 orders even empty spans by their signed endpoints
            # computed from the supported menu. Full-curve bounds can
            # reorder these ties or split a cell without changing its
            # coverage. Rebuild the *ordering* on the menu. Test every
            # actual purchase and packing on the full frontier below.
            menuQ = {}
            for j, (h,block,end,left,right) in Q.items():
                a,b = lo,hi
                for i in support:
                    t = F(h-1-y[i],i-j)
                    if i<j:
                        b = min(b,t)
                    else:
                        a = max(a,t)
                assert (a,b) == (left,right) or (a>=b and left>=right)
                menuQ[j] = h,block,end,a,b
            prices = cells(menuQ)
            assert set(prices.values()) == set(cells(Q).values())
            for alpha in fees:
                row = detail.pop((key,pol,alpha))
                assert (n,len(fixed),len(Q),int(bool(Q))) == tuple(
                    int(row[i]) for i in ('windows','fixed','requirements','nonempty'))
                check_marks(menuQ,row,alpha,fixed)
                for name in ('greedy','reverse'):
                    check_greedy(Q,prices,row,alpha,name)
                    check_order(Q,y,row,alpha,name,name,fixed)
                check_order(Q,y,row,alpha,'final','optimum',fixed)
                lb,ub,opt,rev = (int(row[i]) for i in ('lower','greedy','optimum','reverse'))
                assert lb == opt <= min(ub,rev)
                assert int(row['stops']) == int(lb == ub)
                assert int(row['fallback']) == int(lb < ub)
                assert int(row['reverse_miss']) == int(opt < rev)
                assert len(row['final_prices'].split()) == int(row['prices'])
                assert len(row['final_extra'].split()) == int(row['points'])
                if ub == lb:
                    assert set(row['final_prices'].split()) == set(row['greedy_prices'].split())
                    assert row['final_extra'] == row['greedy_extra']
                if alpha == 4:
                    blocks = {v[1] for v in Q.values()}
                    local = 0
                    for a,c in blocks:
                        group = [j for j in Q if a<j<c]
                        p = count(Q, group)
                        if p > 4:
                            t = max(lo, min(hi, F(y[a]-y[c],c-a)))
                            v = min(vv+t*i for i,vv in enumerate(y))
                            assert all(ceil(v-t*j) >= Q[j][0] for j in group)
                        local += min(4,p)
                    one = min([count(Q,Q)] + [4+count(Q,Q.keys()-C) for C in prices.values()])
                    status[key,pol] = len(fixed)+local, len(fixed)+one, opt
    assert not detail
    groups = {(p,f) for p in ('point','support') for f in fees}
    for row in read('Limits/early/Summary'):
        tag = row['evidence'],int(row['alpha'])
        groups.remove(tag)
        group = [z for z in data if (z['evidence'],int(z['alpha'])) == tag]
        assert len(group) == int(row['screens']) == 198
        for col in set(row)-{'evidence','alpha','screens'}:
            assert sum(int(z[col]) for z in group) == int(row[col])
    assert not groups
    priced(status)
    print('Verified 1,584 greedy and reverse orders, stopping decisions, lower bounds and support fees.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions.')
    main()
