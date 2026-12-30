"""Pool all zero-tolerance capacity decisions on the same supported edge.
Independent routes to the requirements use complete menus and strict slopes.
"""
import csv,sys
from collections import defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parent/'Evidence/Limits'

def read(name):
    with (ROOT/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)

def main():
    curves=defaultdict(list)
    for r in read('../Release/tables/Curves'):
        curves[r['key']].append(int(r['moves']))
    group=defaultdict(list)
    for row in read('procure/Edges'):
        group[row['key'],int(row['a']),int(row['c'])].append(row)
    supply=defaultdict(set)
    for row in read('slots/Plans'):
        if row['x']==row['c']:continue
        k=row['key']
        for j in row['exact4_lists'].split():
            supply[k,int(row['c'])].add(curves[k][int(j)])
    bands=[]
    positions=0
    for (k,a,c),dec in sorted(group.items()):
        y=curves[k]
        assert set(range(a+1,c))=={int(z['x']) for z in dec}
        needed=set()
        slots=0
        for j in range(a+1,c):
            if y[j]!=y[a] and all(190*(y[j]-y[i])<1300*(i-j) for i in range(j+1,c+1)):
                needed.add(y[j])
                slots+=1
        assert needed==supply[k,c]
        positions+=slots
        proof=set()
        for z in dec:
            j0=max(1,-int(z['u']))
            proof.update(range(j0,j0+int(z['checks0'])))
        assert proof==set(range(1,c-a))
        bands.append(dict(key=k,a=a,c=c,decisions=len(dec),points=len(proof),positions=slots,lists=len(needed)))
    if len(sys.argv)>1:
        with Path(sys.argv[1]).open('x',newline='',encoding='utf8') as f:
            w=csv.DictWriter(f,fieldnames=list(bands[0]))
            w.writeheader()
            w.writerows(bands)
    assert (len(bands),positions,sum(q['lists'] for q in bands),sum(q['points'] for q in bands))==(4076,9639,7234,17024)
    print('Winning positions',positions)
    print('Edges, decisions, points, lists',len(bands),*[sum(q[z] for q in bands) for z in ('decisions','points','lists')])
    for a,expected in zip((.25,.5,1,2,4,8,16),(7933,8632,10030,11708,13716,15436,16531)):
        s=sum(min(q['points'],q['lists']+a) for q in bands)
        assert s==expected
        print(a,s,sum(q['points']>q['lists']+a for q in bands))

if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    main()
