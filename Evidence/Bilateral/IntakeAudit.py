"""Rebuild all 168 resource scenarios on the separate April intake from non-identifying grade counts."""
from pathlib import Path
from Rescue import Profile
from collections import defaultdict
import pandas as pd
p=Path(__file__).resolve().parent
def rd(k):return pd.read_csv(p/(k+'.csv'))
def check():
    v=rd('VintageCheck').set_index('key')
    grade=rd('IntakeGrades')
    field=rd('FieldCost').query('pop=="vintage"').set_index(['key','share','lag'])
    assert grade['count'].sum()==v.n.sum()==92951 and set(v.index)==set(grade.key)
    results=[]
    for key,r in v.iterrows():
        items=grade[grade.key==key][['cell','s','count']]
        assert items['count'].sum()==r.n
        u=Profile(list(items.itertuples(index=False,name=None)),int(r.slots))
        D,M,G=map(int,[r.charges,r.rmin,r.cap])
        assert u.evaluate(D,G,r.slots,0)[0]==M
        assert D==0 or u.evaluate(D-1,r.slots,r.slots,0)[0] is None
        for pc in [80,90,95,100]:
            b=(G-D)*pc//100
            frozen=max(0,M-D-b)
            # Scan every budget up to the first qualifying budget, independently of binary search.
            for x in range(frozen+1):
                m=u.evaluate(D+x,G,r.slots,0)[0]
                if m<=D+x+b:break
            assert m<=D+x+b
            for lag in [1,7,14]:
                row=field.loc[(key,pc,lag)]
                assert (frozen,x,m)==(row.frozen,row.immediate,row.imoves)
                e,y,t=u.rescue(D,G,b,lag)
                assert (e,y,t)==(row.extra,row.newmoves,row.wait)
                results.append([key,pc,lag,D,M,G,b,frozen,x,m,e,y,t])
    assert len(results)==168
    out=pd.DataFrame(results,columns='key share lag D M G capacity fixed_extra new_extra new_moves allow_extra allow_moves delay'.split())
    out.to_csv(p/'IntakeResource.csv',index=False)
    print(out.query('lag==7').groupby('share').sum(numeric_only=True).to_string())
if __name__=='__main__':check()
