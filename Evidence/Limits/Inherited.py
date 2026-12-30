"""Sensitivity to the initial records in Y, Online Appendix S37.

Run python -B Limits/Inherited.py from Evidence. The feasible-list replay
sees only retained records, published grouped score data and endpoint
conditions. A different, explicitly retrospective proof task assumes that
all incumbents already attain their true values. A line certifies a cap
only if its own rounded value equals the published minimum there.
"""
import csv
import random
from fractions import Fraction as Q
from functools import lru_cache
from math import ceil
from pathlib import Path
from statistics import median
from ortools.sat.python import cp_model
from Fine import population, get, src

OUT = Path(__file__).resolve().parent / 'inherited'
CAPS = tuple(range(768, 1011))
STRIDES = (42, 16, 8, 4, 2, 1)
SEED = 37811
REPS = 32


def save(name, rows):
    with (OUT/(name+'.csv')).open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def inverse(vector):
    """Invert a monotone turnover vector over the 394 revision capacities."""
    j = 1010
    answer = []
    for b in range(394):
        while j > 768 and vector[j-1] <= j-1+b:
            j -= 1
        assert vector[j] <= j+b and (j == 768 or vector[j-1] > j-1+b)
        answer.append(j)
    return answer


def replay(origins, profiles, attainable, lower, passed):
    """The controller does not receive hidden answers or extra bounds."""
    upper, old = {}, {}
    previous = 1161
    inherited = 1161
    tests = lengths = keys = 0
    for d in CAPS:
        if d in origins:
            inherited = min(inherited, attainable[d])
        old[d] = 1010 if d == 1010 else inherited
        u = min(old[d], previous)
        if lower[d] < u:
            keys += len(origins)
            for c in sorted(origins, key=lambda x:(abs(d-x),x)):
                lengths += 1
                h = len(profiles[c]['cuts'][0])
                if d+h < lower[d]:
                    continue
                for r in range(lower[d], min(u,d+h+1)):
                    tests += 1
                    if passed(c,d,r):
                        u = r
                        break
                break
        assert lower[d] <= u
        upper[d] = previous = u
    return upper, old, dict(scores=tests,keys=keys,lengths=lengths)


def proof_task(Y, lines, nodes, prior):
    """Exact ideal and finite-archive covers conditional on correct lists."""
    active = frozenset(d for d in CAPS[1:-1] if Y[d] > 1010)
    assert len(active)==120
    spans = {}
    for d in active:
        a = max(Q(Y[d]-1-Y[j],j-d) for j in CAPS if j>d)
        b = min(Q(Y[j]+1-Y[d],d-j) for j in CAPS if j<d)
        assert max(0,a)<b
        spans[d] = max(Q(0),a),b

    def ideal(left):
        selected, slopes = [], []
        while left:
            d = min(left,key=lambda j:(spans[j][1],j))
            b = spans[d][1]
            group = {j for j in left if spans[j][0] < b}
            t = (b+max(spans[j][0] for j in group))/2
            assert t>0
            p = min(y+t*i for i,y in Y.items())
            assert all(ceil(p-t*j)==Y[j] for j in group)
            if selected:
                assert spans[selected[-1]][1]<=spans[d][0]
            selected.append(d)
            slopes.append(t)
            left = left-group
        return selected, slopes

    covers = {c:frozenset(j for j in active if line[j]==Y[j])
              for c,line in lines.items()}
    options = {d:tuple(c for c in lines if d in covers[c]) for d in active}
    assert all(options.values())

    @lru_cache(None)
    def oracle(left,weighted):
        # Branch on the fewest available witnesses, ties by increasing cap.
        # Any cover must include one of these lines. Prices are additive.
        if not left:
            return 0,()
        d = min(left,key=lambda j:(len(options[j]),j))
        paths = []
        for c in options[d]:
            value,suffix = oracle(left-covers[c],weighted)
            paths.append((value+(nodes[c] if weighted else 1), (c,)+suffix))
        return min(paths)

    def independent(left,weighted):
        # Binary set cover using the full coefficient matrix.
        model = cp_model.CpModel()
        use = {c:model.NewBoolVar(str(c)) for c in lines}
        for j in sorted(left):
            model.Add(sum(use[c] for c in lines if lines[c][j] >= Y[j])>=1)
        model.Minimize(sum((nodes[c] if weighted else 1)*use[c] for c in lines))
        solver = cp_model.CpSolver()
        solver.parameters.num_search_workers = 1
        assert solver.Solve(model)==cp_model.OPTIMAL
        assert solver.ObjectiveValue()==solver.BestObjectiveBound()
        return int(solver.ObjectiveValue())

    rows = []
    for step in (0,)+STRIDES:
        known = prior[::step] if step else ()
        missing = active.difference(*(covers[c] for c in known))
        packed,slopes = ideal(missing)
        n,subset = oracle(missing,False)
        cost,trees = oracle(missing,True)
        assert n==independent(missing,False) and cost==independent(missing,True)
        for solution in (subset,trees):
            assert not set(solution).intersection(known)
            assert not missing.difference(*(covers[c] for c in solution))
        assert n>=len(packed) and sum(nodes[c] for c in subset)>=cost
        rows.append(dict(k=len(known),stride=step,open=len(missing),ideal=len(packed),
                         archive=n,nodes=cost,prior_nodes=sum(nodes[c] for c in known),
                         nodes_in_size_solution=sum(nodes[c] for c in subset),
                         records_in_node_solution=len(trees),
                         packing=' '.join(map(str,packed)),prices=' '.join(map(str,slopes)),
                         by_size=' '.join(map(str,subset)),by_nodes=' '.join(map(str,trees)),
                         unresolved=' '.join(map(str,sorted(missing)))))
        print('proof',len(known),len(missing),len(packed),n,cost,flush=True)
    assert [(r['open'],r['ideal'],r['archive'],r['nodes']) for r in rows[::len(rows)-1]]==[
        (120,12,19,3109),(19,6,6,846)]
    save('ProofCost',rows)


def main():
    OUT.mkdir(exist_ok=True)
    data,raw,_,_,_,_,gain,goal = population()
    Y = {int(z['d']):int(z['new_upper']) for z in raw}
    U = {int(z['d']):int(z['old_upper']) for z in raw}
    L = {int(z['d']):int(z['old_lower']) for z in raw}
    assert tuple(Y)==CAPS and U[768]==1161 and U[1010]==1010
    receipts = get(src/'Receipts.csv')
    assert len(receipts)==62 and all(int(z['checked']) for z in receipts)
    prior = sorted(int(z['d']) for z in receipts if z['source']=='prior')
    nodes,lines = {},{}
    for z in receipts:
        c = int(z['d'])
        assert c not in nodes
        nodes[c] = int(z['nodes'])
        a,b = Q(z['intercept']), Q(z['slope'])
        lines[c] = {d:ceil(a-d*b) for d in CAPS}
        assert all(lines[c][d]<=Y[d] for d in CAPS)
    profiles = {p['cap']:p for p in data['profiles']}
    assert len(prior)==42 and prior==sorted(profiles)
    assert sum(nodes[c] for c in prior)==7786
    # Initial checks do not count as score queries. No subset receives an
    # old feasible upper bound unless it can inherit it from a retained source.
    for c in prior:
        assert gain(profiles[c],c,U[c])>=goal
        assert len(profiles[c]['cuts'][0])==len(profiles[c]['cuts'][1])
    proof_task(Y,lines,nodes,prior)
    reference = inverse(Y)
    assert reference==[768+int(z['exact']) for z in get(src/'tables'/'Resolved.csv')]

    @lru_cache(None)
    def passed(c,d,r):
        # Each use is charged, including repeated checks across sensitivity runs.
        return gain(profiles[c],d,r)>=goal

    runs,summary = [],[]
    def trial(kind,label,bank,stride=0):
        ids = sorted(bank)
        assert ids[0]==768
        lb = {d:max(1010,max(lines[c][d] for c in ids)) for d in CAPS}
        upper,initial,stats = replay(ids,profiles,{c:U[c] for c in ids},lb,passed)
        if ids==prior:
            assert initial==U and lb==L
        assert all(lb[d]<=Y[d]<=upper[d] for d in CAPS)
        lo,hi = inverse(lb),inverse(upper)
        assert all(i<=v<=j for i,j,v in zip(lo,hi,reference))
        regret = sum(x-y for x,y in zip(hi,reference))
        assert regret==sum(upper[d]-Y[d] for d in CAPS)
        q = dict(kind=kind,k=len(ids),stride=stride,id=label,**stats,
                 hit=sum(upper[d]==Y[d] for d in CAPS),proved=sum(upper[d]==lb[d] for d in CAPS),
                 regret=regret,b_hit=sum(i==j for i,j in zip(hi,reference)),
                 b_proved=sum(i==j for i,j in zip(hi,lo)),prior_nodes=sum(nodes[c] for c in ids),
                 memberships=len({tuple(map(tuple,profiles[c]['cuts'])) for c in ids}),
                 retained=' '.join(map(str,ids)))
        runs.append(q)
        return q
    for step in STRIDES:
        q = trial('stride',step,prior[::step],step)
        print('stride',step,q['k'],q['scores'],q['hit'],q['proved'],q['regret'],
              q['b_hit'],q['b_proved'],q['prior_nodes'],flush=True)
    assert [(r['scores'],r['hit'],r['proved'],r['regret']) for r in runs[-3:]]==[
        (187,232,200,15),(110,242,209,1),(68,242,223,1)]

    def describe(rows):
        out = dict(kind=rows[0]['kind'],k=rows[0]['k'],runs=len(rows))
        for key in ('scores','hit','proved','regret','b_hit','b_proved','prior_nodes'):
            values = [r[key] for r in rows]
            for f in (min,median,max):
                out[key+'_'+f.__name__] = f(values)
        summary.append(out)
        print(out,flush=True)
    describe([trial('omit',c,[v for v in prior if v!=c]) for c in prior[1:]])
    rng = random.Random(SEED)
    orders = [rng.sample(prior[1:],41) for _ in range(REPS)]
    for k in (11,21,32):
        describe([trial('sample',j,[768]+p[:k-1]) for j,p in enumerate(orders,1)])
    save('Reuse',runs)
    save('Spread',summary)


if __name__=='__main__':
    main()

