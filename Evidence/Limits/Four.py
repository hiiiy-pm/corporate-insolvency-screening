"""Positive two-list regret. Run after Limits/Ceilings.py.

A free supported budget has its list and proof. For each original edge we
may buy its chord lower bound or use point replies only. A point supplies
a feasible list and an integer lower bound. The latter travels at most r
places backwards on the edge. A forward-supplemented proof witness is
unnecessary here. Every positive window has strictly falling heights and a
tighter executing envelope than any pre-window supplemented line.

This is an offline cost under the explicit two-sided protocol in S59.
Checking the proposed lists uses lower bounds on all possible competitors.
Ruling out a better pair additionally needs *feasible* witness lists.
Sharing applies only inside a screen, with requests announced jointly.
"""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import csv
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'four'
RADII = (0, 1, 2, 4, 8, 16, 'all')
FEES4 = (1, 2, 4, 8, 16, 32, 64)  # quarter units


def read(name):
    with (ROOT / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)


def write(name, data):
    with (OUT / (name + '.csv')).open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def serialize(seq):
    return ' '.join(str(i) for i in sorted(seq))


def prices(lines, y):
    """Endpoints and switches of a portfolio with known heights."""
    hull = []
    for j in sorted(lines):
        while len(hull) >= 2:
            a, b = hull[-2:]
            if (y[a]-y[b])*(j-b) > (y[b]-y[j])*(b-a):
                break
            hull.pop()
        hull.append(j)
    yield 300, 1
    yield 1300, 1
    for a, b in zip(hull, hull[1:]):
        p, s = 190*(y[a]-y[b]), b-a
        if 300*s < p < 1300*s:
            yield p, s


def requirements(y, x, U, free, selected, regret):
    """Each competing pair needs at least one witness from its hit set.

    At a switch t=p/s of T, j is a witness if C_T(t)-C_j(t) >= regret.
    The difference against a fixed j attains its maximum at a tested rate.
    Use integer comparisons. Also check the exact regret of the selected pair
    and uniqueness among pairs with all feasible heights known.
    """
    available = range(x, U+1)
    paid = sorted(set(available)-free)
    certified = free | selected
    extra, tied = set(), []
    assert len(selected) == 2 and not free & selected
    for pair in combinations(paid, 2):
        lines = free.union(pair)
        witness = set()
        strict = False
        for p, s in prices(lines, y):
            scores = {i: p*i + 190*s*y[i] for i in available}
            threshold = min(scores[i] for i in lines)*regret.denominator - s*regret.numerator
            for i, score in scores.items():
                scaled = score*regret.denominator
                if scaled <= threshold:
                    witness.add(i)
                    strict |= scaled < threshold
        assert witness
        if not strict:
            tied.append(set(pair))
        if not witness & certified:
            extra.add(frozenset(witness))
    assert tied == [selected]
    # Subsumed constraints remain satisfied whenever the smaller one is.
    return {q for q in extra if not any(z < q for z in extra)}


@lru_cache(None)
def cover(sets):
    """Fewest distinct extra points, then lexicographically least solution."""
    if not sets:
        return ()
    first = min(sets, key=lambda s: (len(s), sorted(s)))
    def add(i):
        rest = frozenset(s for s in sets if i not in s)
        return tuple(sorted((i,) + cover(rest)))
    return min((add(i) for i in first), key=lambda z: (len(z), z))


def test_edge(y, a, c, x, U, u, portfolio, regret):
    """Check the data conditions used by the no-price lower bound."""
    w, m = c-a, y[a]-y[c]
    assert 300*w <= 190*m <= 1300*w
    assert all(y[j] == y[a] - m*(j-a)//w for j in range(a+1, c))
    affected = set(range(max(x,a+1), min(U+1,c)))
    # If j is skipped, even the best possible later point bound y[j+1]
    # contradicts the proposed upper guarantee at the chord rate.
    cost = min(190*(m*i + w*y[i]) for i in portfolio)
    for j in affected:
        assert cost - 190*(m*j + w*y[j+1]) > w*regret
    prior = set()
    for j in range(a+1, min(c,x)):
        if y[c] > u+j:
            continue
        # These cases have u+x=y[x]. A nearby point through x proves
        # infeasibility, while a smaller lower bound can beat the proposal.
        assert x < c and u+x == y[x]
        assert min(1300*i + 190*y[i] for i in portfolio) - 1300*j - 190*(u+j) > regret
        prior.add((j,x))
    return affected, prior


def purchase(group):
    """Unite on each edge before choosing a certificate.

    In these data the reduced witness sets each lie in a single edge.
    Every feasible unsupported position needs its own local point without
    a chord. To prove infeasibility before x, earlier points may also help.
    """
    sets, base, required, prior = set(), set(), set(), set()
    for need, selected, affected, early in group:
        sets.update(need)
        base.update(selected)
        required.update(affected)
        prior.update(early)
    extra = cover(frozenset(s for s in sets if not s & base))
    paid = base.union(extra)
    assert paid <= required and all(s & paid for s in sets)
    info = dict(executing=len(base), with_chord=len(paid), orders=serialize(paid))
    counts = []
    for r in RADII:
        plan = required.copy()
        spans = sorted((min(x, j+r) if r != 'all' else x, j) for j,x in prior)
        for end, j in spans:
            if not any(j <= k <= end for k in plan):
                plan.add(end)
        assert all(any(j <= i <= end for i in plan) for end, j in spans)
        counts.append(len(plan))
        info['points_'+str(r)] = len(plan)
        if r in (0,'all'):
            info['orders_'+str(r)] = serialize(plan)
    assert counts == sorted(counts, reverse=True)
    return info


def collect(key, y, P, D, row):
    x,U,b = (int(row[j]) for j in ('x','U','b'))
    u, regret = b+D, F(row['exact'])
    assert 0 < regret < 190 and y[x] <= u+x and y[x-1] > u+x-1
    selected = set(map(int, row['exact_lists'].split()))
    changed = F(row['best']) > regret
    proposal = {x,U-1} if changed else set(map(int,row['best_lists'].split()))
    assert selected == proposal
    free = {i for i in P if x <= i <= U}
    port = free | selected
    blocks = {}
    left = bisect_left(P, x)-1
    last = bisect_right(P, U)
    # All five main requests cross several full-price edges. At a
    # supported x, x-1 is supported here. For other requests the tight
    # revision ceiling rules out all earlier lists as useful witnesses.
    assert x > 0 and U < P[-1] and left >= 0
    assert (x in free and P[left] == x-1) or u+x == y[x]
    assert all(y[i] > y[i+1] for i in range(P[left],P[last]))
    for a, c in zip(P[left:last], P[left+1:last+1]):
        if c-a > 1 and a < U and c > x:
            affected, prior = test_edge(y, a, c, x, U, u, port, regret)
            assert affected
            blocks[a,c] = (set(), selected & affected, affected, prior)
    need = requirements(y,x,U,free,selected,regret)
    for s in need:
        where = [z for z in blocks.values() if s <= z[2]]
        assert len(where) == 1
        where[0][0].add(s)
    tags = (['main'] if row['design']=='main' else
            ['inside', 'improved' if changed else 'unchanged'])
    assert ('main' in tags) == (len(blocks)>1)
    if len(blocks)==1:
        # The forced endpoint is unique by the two-move slope separation.
        a,c = next(iter(blocks))
        high = 1300*(c-a)-190*(y[a]-y[c]) >= 380*(c-a)
        j,p = (x,1300) if high else (U,300)
        assert j in selected and all(p*(i-j)+190*(y[i]-y[j]) > 190 for i in range(x,U+1) if i!=j)
    return dict(design=row['design'], pop=row['pop'], key=key, x=x, U=U, b=b,
                improved=int(changed), loss_pence=str(regret), pair=serialize(selected)), tags, blocks


def summary(groups, size):
    rows = []
    for (tag, scope), units in sorted(groups.items()):
        for r in RADII:
            for q in FEES4:
                alpha = q/4
                points = [v['points_'+str(r)] for v in units]
                cost = [v['with_chord']+alpha for v in units]
                wins = sum(c<p for p,c in zip(points,cost))
                ties = sum(c==p for p,c in zip(points,cost))
                value = sum(min(p,c) for p,c in zip(points,cost))
                rows.append(dict(design=tag, scope=scope, radius=r, alpha=alpha,
                                 windows=size[tag], purchases=len(units),
                                 points_only=sum(points), chord_only=sum(cost), choose=value,
                                 price_cheaper=wins, ties=ties,
                                 retained=sum(v['executing'] for v in units),
                                 with_chord=sum(v['with_chord'] for v in units)))
    return rows


def main():
    cases = {z['key']:z for z in read('../Release/tables/Cases')}
    curves, menus = defaultdict(list), defaultdict(list)
    for z in read('../Release/tables/Curves'):
        k = z['key']
        assert len(curves[k]) == int(z['j'])
        curves[k].append(int(z['moves']))
        if int(z['supported']):
            menus[k].append(int(z['j']))
    # The service schedules use only support endpoints to forecast the
    # heights. The recorded interior heights are checked after planning.
    forecasts = {}
    for key, menu in menus.items():
        y = curves[key]
        predicted = [y[menu[0]]]
        for i,j in zip(menu,menu[1:]):
            predicted.extend(y[i]-(y[i]-y[j])*(h-i)//(j-i) for h in range(i+1,j+1))
        forecasts[key] = predicted
    separate, pooled, groups = [], [], defaultdict(list)
    joint, counts, sizes = defaultdict(list), Counter(), Counter()
    for z in read('ceilings/Plans'):
        if z['exact']=='0':
            continue
        key = z['key']
        case, tags, blocks = collect(key, forecasts[key], menus[key], int(cases[key]['D']), z)
        counts.update(tags)
        pieces = []
        for (a,c), part in sorted(blocks.items()):
            data = purchase([part])
            pieces.append(data)
            for tag in tags:
                joint[tag,key,a,c].append(part)
                groups[tag,'separate'].append(data)
        case['edges'] = len(blocks)
        case['with_chord'] = sum(v['with_chord'] for v in pieces)
        case['orders'] = ' '.join(v['orders'] for v in pieces if v['orders'])
        for d in RADII:
            col = 'points_'+str(d)
            case[col] = sum(v[col] for v in pieces)
        case['choose4_all'] = sum(min(v['points_all'],4+v['with_chord']) for v in pieces)
        separate.append(case)
        sizes[case['design'],case['with_chord']] += 1
    for (tag,key,a,c), members in sorted(joint.items()):
        data = purchase(members)
        groups[tag,'pooled'].append(data)
        pooled.append(dict(design=tag,key=key,a=a,c=c,requests=len(members),**data))
    assert forecasts == curves
    table = summary(groups,counts)
    print('Positive windows:',dict(counts))
    print('Witness sizes:',dict(sizes))
    for z in table:
        if z['alpha'] in (1,4) and z['radius'] in (0,'all'):
            print(*(z[j] for j in ('design','scope','radius','alpha','points_only','choose',
                                   'price_cheaper','purchases','with_chord')))
    OUT.mkdir(exist_ok=True)
    write('Separate',separate)
    write('Pooled',pooled)
    write('Costs',table)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Use Python with assertions enabled.')
    main()
