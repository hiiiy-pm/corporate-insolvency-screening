"""Recheck every date of Second from date and grade histograms.

Reconstruct individual reach and the priority threshold at the minimum
turnover. These are conditional calculations on the supplied records.
"""
from pathlib import Path
from collections import Counter
from itertools import accumulate
from fractions import Fraction
import sys
import json

here=Path(__file__).resolve().parent
path=(Path(sys.argv[1]) if len(sys.argv)>1 else
      here.parent/"Original"/"Data"/"Research_Data.json")
datasets=json.loads(path.read_text(encoding="utf8"))["datasets"]
def rows(name):
    t=datasets[name]
    return [dict(zip(t["fields"],r)) for r in t["records"]]
def run():
    scopes=[t for t in rows("Scope") if t["Sample"]=="Second"]
    marked=rows("Marked")
    outside=rows("Precedence")
    floor={r["Date"]:r for r in rows("Issued") if r["Sample"]=="Second" and r["Policy"]=="Floor"}
    tallies=[]
    marks=covered=available=0
    for t in scopes:
        date=t["Date"]
        k,d,m,z=(t[f] for f in ["K","D","M","Target"])
        inventory=[Counter() for _ in range(4)]
        news=Counter()
        for row in marked:
            if row["Date"]!=date: continue
            c=row["Cell"]
            for field in row["Terms"].split():
                g,n,chosen,common,missed=map(int,field.split("/"))
                inventory[c][g]+=n
                if row["Class"]==2:
                    marks+=n
                    covered+=n-missed
                if missed:news[c,g,int(row["Class"]==2)]+=missed
        assert sum(news.values())==t["Firms"]-t["Union"]
        assert sum(map(lambda x:sum(x.values()),inventory))==t["Firms"]
        assert floor[date]["Early"]==t["Early"]-sum(n for (c,g,y),n in news.items() if y)
        assert floor[date]["Moves"]==m and floor[date]["Found"]==0
        def prefixes(a):
            return [0]+list(accumulate(sorted(a.elements(),reverse=True)))
        base=[prefixes(x) for x in inventory]
        low=max(0,len(base[0])-1-d,k-m-len(base[1])+1)
        high=min(k-m,len(base[0])-1)
        crosslo=max(0,m-len(base[2])+1)
        crosshi=min(m,d,len(base[3])-1)
        feasible=[]
        for a in range(low,high+1):
            for b in range(crosslo,crosshi+1):
                counts=(a,k-m-a,m-b,b)
                spare=sum(p[q] for p,q in zip(base,counts))-z
                if spare>=0:feasible.append((counts,spare))
        assert feasible
        # Also exclude smaller turnovers with the exact branch maxima.
        for j in range(m):
            u=max((base[0][a]+base[1][k-j-a] for a in range(
                  max(0,len(base[0])-1-d,k-j-len(base[1])+1),min(k-j,len(base[0])-1)+1)),default=-10**14)
            v=max((base[2][j-b]+base[3][b] for b in range(
                  max(0,j-len(base[2])+1),min(d,j,len(base[3])-1)+1)),default=-10**14)
            assert u+v<z
        def qualifies(c,requested):
            count=sum(requested.values())
            assert not (requested-inventory[c])
            p=prefixes(inventory[c]-requested)
            stake=sum(x*n for x,n in requested.items())
            for q,s in feasible:
                if q[c]>=count and stake+p[q[c]-count]+s>=base[c][q[c]]:
                    return True
            return False
        allowed=Counter()
        for (c,g,y),n in news.items():
            if qualifies(c,Counter([g])):allowed[c,g,y]=n
        present=[x for x in outside if x["Date"]==date]
        assert Counter((x["Cell"],x["Grade"],x["Early"]) for x in present)==allowed
        available+=len(present)
        for x in present:
            if not x["Early"]:continue
            c=x["Cell"]
            gaps=sorted([(p["Low"]-x["Low"],p["Grade"]) for p in present
                         if p["Cell"]==c and p["Grade"]>=x["Grade"] and p["Low"]>x["Low"]],reverse=True)
            # A candidate reachable individually has all predecessors
            # individually reachable by exchange. They are all in present.
            thresholds=sorted(set([0]+[a for a,_ in gaps]))
            def passes(g):
                return qualifies(c,Counter([x["Grade"]]+[b for a,b in gaps if a>g]))
            left,right=0,len(thresholds)-1
            while left<right:
                mid=(left+right)//2
                if passes(thresholds[mid]):right=mid
                else:left=mid+1
            gap=thresholds[left]
            assert passes(gap) and (not left or not passes(thresholds[left-1]))
            assert gap==x["Gap"] and int(gap>0)==x["Blocked"]
            tallies.append(dict(date=date,cell=c,grade=x["Grade"],lead_days=x["Days"],
                                gap=gap,lower_radius=str(Fraction(gap,2))))
    assert (len(scopes),marks,covered,available,len(tallies))==(21,504,88,1488,12)
    assert min(x["gap"] for x in tallies if x["gap"])==1204
    assert [x["date"] for x in tallies if not x["gap"]]==["QA2022"]
    print(json.dumps(dict(dates=len(scopes),warnings=marks,in_union=covered,
                          reachable_outsiders=available,reachable_warnings=tallies),indent=2))

if __name__=="__main__":run()

