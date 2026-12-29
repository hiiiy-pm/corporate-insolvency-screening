"""Exact stress test for April 2022 in Second.

Only Python 3.10+ and Research_Data.json are needed. Auxiliary weights
can be perturbed independently. Primary grades, the proposal union,
quotas, minimum turnover and the reference stay fixed. A payment
may be chosen separately for each outside count. Outcomes are used
only to identify the focal case for retrospective evaluation.
"""
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
import sys
import json

def read_inputs(path):
    d = json.loads(path.read_text(encoding="utf8"))["datasets"]
    def rows(name):
        return [dict(zip(d[name]["fields"], row)) for row in d[name]["records"]]
    base, = [x for x in rows("Scope") if x["Sample"] == "Second" and x["Date"] == "QA2022"]
    k, dmax, m, target = (base[x] for x in ("K", "D", "M", "Target"))
    cells = [sorted([(r["Grade"], r["Value"], r["Outside"], r["Focal"])
                     for r in rows("AprilInputs") if r["Cell"] == c
                     for _ in range(r["Count"])], reverse=True) for c in range(4)]
    assert sum(map(len, cells)) == base["Firms"]
    assert sum(1-o for v in cells for g,w,o,f in v) == base["Union"]
    # At the minimum turnover m, the two branch sizes are K-m and m.
    attainable = []
    for i in range(max(0,len(cells[0])-dmax), min(k-m,len(cells[0]))+1):
        for j in range(min(dmax,m,len(cells[3]))+1):
            counts = [i, k-m-i, m-j, j]
            if any(len(v)<b for v,b in zip(cells,counts)):
                continue
            grade = sum(g for v,b in zip(cells,counts) for g,_,_,_ in v[:b])
            if grade >= target:
                attainable.append((counts,grade-target))
    (counts,slack), = attainable
    assert counts == [252,142,51,16] and slack == 1972
    # Exchange bits refer to deviations from the highest grade in each cell.
    # For fixed counts the grade shortfall is additive relative to the
    # boundary grade. No single edit may cost more than the total slack.
    # A label argument using cell, grade and outside status only. No
    # firm-level join between auxiliary weights and realized labels is needed.
    marks = []
    hist = Counter()
    for item in rows("Marked"):
        if item["Date"] != "QA2022": continue
        for t in item["Terms"].split():
            g,nz,selected,common,missed = map(int,t.split("/"))
            c = item["Cell"]
            hist[c,g,0] += nz-missed
            hist[c,g,1] += missed
            if item["Class"] == 2:
                marks.extend([(c,g,0)]*(nz-missed)+[(c,g,1)]*missed)
    assert +hist == Counter((i,g,o) for i,v in enumerate(cells) for g,w,o,f in v)
    assert sorted((c,g) for c,g,o in marks if not o) == [(0,8726),(1,5923)]
    assert len(marks)==8
    focal, = [(i,g,o) for i,v in enumerate(cells) for g,w,o,f in v if f]
    assert focal == (0,319,1) and marks.count(focal)==1
    forced_loss = cells[0][counts[0]-1][0]-319
    lose_c0 = 8726-cells[0][counts[0]][0]
    lose_c1 = 5923-cells[1][counts[1]][0]
    assert (forced_loss,lose_c0,lose_c1)==(377,8095,1906)
    assert lose_c0>slack and lose_c1+forced_loss>slack
    for c,g,o in marks:
        if o and (c,g,o)!=focal:
            assert cells[c][counts[c]-1][0]-g > slack
    per_cell = []
    values, indices = {}, {}
    offset = 0
    roster = outside = 0
    for v,b in zip(cells,counts):
        boundary = v[b-1][0]
        items = []
        for j,(g,w,o,f) in enumerate(v):
            loss = abs(g-boundary)
            if loss > slack:
                assert not f
                continue
            bit = 1 << len(values)
            values[bit] = w
            indices[bit] = offset+j
            if j < b: roster |= bit
            if o: outside |= bit
            items.append((loss,w,o,f,bit,-1 if j<b else 1))
        per_cell.append(items)
        offset += len(v)
    assert sum(f for v in per_cell for x,w,o,f,k,sgn in v)==1
    assert not (roster & outside)
    priors = [x["Gap"] for x in rows("Precedence")
              if x["Sample"]=="Second" and x["Early"]==1 and x["Blocked"]==1]
    assert len(priors)==11
    assert min(priors)==1204
    # Upper support for a single additive count bonus, independently
    # reconstructed below from the best forced and unforced values.
    base_value = sum(w for v,b in zip(cells,counts) for g,w,o,f in v[:b])
    common = {r["Q"]:(int(r["Without"]),None if r["With"] is None else int(r["With"]))
              for r in rows("CommonPrice")}
    return per_cell,values,roster,outside,slack,base_value,common,indices

def forced_menu(z, slack):
    """All local subsets retaining the leaf count, with focal inclusion."""
    drops = sorted((x,w,o,b) for x,w,o,f,b,s in z if s<0)
    adds = sorted((x,w,o,b) for x,w,o,f,b,s in z if s>0 and not f)
    anchor = [(x,w,o,b) for x,w,o,f,b,s in z if f]
    def visit(i,j,loss,score,q,mask,need_drop):
        if need_drop:
            for u in range(i,len(drops)):
                x,w,o,b = drops[u]
                if loss+x > slack: break
                yield from visit(u+1,j,loss+x,score-w,q-o,mask|b,False)
        else:
            yield loss,score,q,mask
            for u in range(j,len(adds)):
                x,w,o,b = adds[u]
                if loss+x > slack: break
                yield from visit(i,u+1,loss+x,score+w,q+o,mask|b,True)
    yield from visit(0,0,*(anchor[0] if anchor else (0,0,0,0)),bool(anchor))

def rival_menu(z,weights,slack,force):
    """Maximize auxiliary value with focal inclusion fixed.

    For fixed headcount and outside count, a lower grade loss and weakly
    higher value dominate, independent of subsequent completions.
    """
    dp = {(0,0): [(0,0,0)]}
    for loss,w,q,f,bit,sign in z:
        if f and not force: continue
        nxt = {} if f else dp.copy()
        for (num,cnt),st in dp.items():
            nc = num+sign,cnt+sign*q
            candidates = [(a+loss,b+weights[bit]*sign,h|bit)
                          for a,b,h in st if a+loss<=slack]
            if not candidates: continue
            mx = None
            front = []
            for a,b,h in sorted(nxt.get(nc,[])+candidates,key=lambda r:(r[0],-r[1])):
                if mx is None or b>mx:
                    front.append((a,b,h))
                    mx = b
            nxt[nc] = front
        dp = nxt
    return {(q,a):(b,m) for (u,q),st in dp.items() if u==0 for a,b,m in st}

def rivals(cells,weights,slack,force=False):
    dp = {(0,0):(0,0)}
    for z in cells:
        menu = rival_menu(z,weights,slack,force)
        nxt = {}
        for (q,a),(v,t) in dp.items():
            for (k,x),(w,b) in menu.items():
                if a+x>slack: continue
                idx = q+k,a+x
                if idx not in nxt or nxt[idx][0]<v+w:
                    nxt[idx] = v+w,t|b
        dp = nxt
    return {q:max(v for (k,_),v in dp.items() if k==q) for q in {k for k,_ in dp}}

def describe(change,cells,indices):
    """Represent the witness as a multiset of exchanges from the grade maximum."""
    drops,adds = [],[]
    for i,z in enumerate(cells):
        for loss,w,o,f,b,sgn in z:
            if change&b:
                edge = [696,4217,6217,13473][i]
                (adds if sgn>0 else drops).append([i,edge-loss*sgn,w,o,f])
    return {"drop":drops,"add":adds,"toggle":[j for bit,j in indices.items() if bit&change]}

def verify(cells, values, roster, outside, slack, base, common, indices, menus, only_outside):
    """Every candidate containing i is enumerated. For each count separately,
    keep the lowest blocking ratio seen so far. A certified competitor with
    a ratio at least this big safely eliminates a candidate. Otherwise solve
    the exact maximization among lists omitting i, using modified weights.
    """
    mask = outside if only_outside else ~0
    baseline = rivals(cells,values,slack)
    forced = rivals(cells,values,slack,True)
    assert set(baseline)==set(range(8)) and set(forced)==set(range(1,8))
    recovered = {q:(base+baseline[q][0],base+forced[q][0] if q else None) for q in baseline}
    assert recovered == common
    radius = {q:F(1+sum(abs(w) for w in values.values())) for q in forced}
    saved = {q:[result] for q,result in baseline.items()}
    tally = Counter()
    witness = {}
    def weights(t,r):
        # These weights maximize the advantage of candidate t over
        # every rival simultaneously. The denominator clears fractions.
        return {bit:r.denominator*w+(r.numerator if (roster^t)&bit else -r.numerator)
                if bit&mask else r.denominator*w for bit,w in values.items()}
    def solve(q,t,r):
        _,s = rivals(cells,weights(t,r),slack)[q]
        gain = sum((1 if not bit&roster else -1)*w for bit,w in values.items() if s&bit)
        return gain,s
    def evaluate(c,loss,v,q,t):
        if c < 4:
            for x,w,k,b in menus[c]:
                if loss+x>slack: break
                evaluate(c+1,loss+x,v+w,q+k,t|b)
            return
        tally[q]+=1
        current = radius[q]
        def dist(s): return ((s^t)&mask).bit_count()
        for w,s in saved[q]:
            if (w-v)*current.denominator >= current.numerator*dist(s): return
        w,s = solve(q,t,current)
        saved[q].append((w,s))
        if (w-v)*current.denominator >= current.numerator*dist(s): return
        # This candidate improves the current radius. Starting at the
        # first rival ratio, raise it to the largest attained ratio.
        r = max(F(0),F(w-v,dist(s)))
        while True:
            w,s = solve(q,t,r)
            saved[q].append((w,s))
            if (w-v)*r.denominator <= r.numerator*dist(s): break
            r = F(w-v,dist(s))
        assert F(w-v,dist(s)) == r < current
        radius[q]=r
        witness[q]=(t,v,s,w,loss)
    evaluate(0,0,0,0,0)
    assert sum(tally.values())==2922283
    records=[]
    for q in sorted(radius):
        t,v,s,w,loss = witness[q]
        r = radius[q]
        neww = weights(t,r)
        neg = rivals(cells,neww,slack)
        pos = rivals(cells,neww,slack,True)
        value_t = sum((1 if not bit&roster else -1)*val for bit,val in neww.items() if t&bit)
        assert neg[q][0]==pos[q][0]==value_t
        # For a linear bonus b per outsider, compare the chosen q
        # to both forced and unforced solutions at each other count.
        best = {j:max(neg[j][0],pos[j][0]) if j else neg[j][0] for j in neg}
        lo = max([F(0)]+[F(best[j]-best[q], (q-j)*r.denominator) for j in best if j<q])
        hi = min([F(best[q]-best[j], (j-q)*r.denominator) for j in best if j>q],default=None)
        interval = None if hi is not None and hi<lo else [str(lo),str(hi) if hi is not None else "infinity"]
        # One sufficient (not necessarily minimal) count-specific bonus.
        bonus = F(max(best.values())-best[q],r.denominator)+1
        records.append(dict(q=q,forced_lists=tally[q],radius=str(r),forced_value=v+base,
                    excluding_value=w+base,grade_slack=slack-loss,difference=w-v,
                    affected_disagreements=((s^t)&mask).bit_count(),
                    bonus_for_this_count_only=str(bonus),linear_bonus_interval=interval,
                    forced=describe(t,cells,indices),excluding=describe(s,cells,indices),
                    blockers=[ [j for bit,j in indices.items() if bit&z]
                                for z in sorted({c for _,c in saved[q]})]))
    return dict(mode="outsiders" if only_outside else "all",radius=str(min(radius.values())),
                outside_counts=[q for q in sorted(radius) if radius[q]==min(radius.values())],
                total=sum(tally.values()),by_q=records)

def main(path):
    data = read_inputs(path)
    cells,values,roster,outside,slack,base,common,indices = data
    menus = [sorted(forced_menu(z,slack)) for z in cells]
    result = [verify(*data,menus,mode) for mode in [False,True]]
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    default = Path(__file__).resolve().parents[1] / "Original" / "Data" / "Research_Data.json"
    main(Path(sys.argv[1]) if len(sys.argv)>1 else default)

