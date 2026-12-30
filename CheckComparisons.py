"""Cross-check S40 from disaggregated tables. Standard library, no production imports."""
import csv
from fractions import Fraction as F
from pathlib import Path
from collections import Counter
root = Path(__file__).resolve().parent / 'Evidence' / 'Limits'

def data(name):
    with (root / (name+'.csv')).open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream))

def sums(rows,*fields):
    return tuple(sum(F(z[f]) for z in rows) for f in fields)

def windows():
    a = data('classify/Windows')
    assert len(a)==9504 and all(z['rounded']=='1' for z in a)
    assert sums(a,'discarded','disc_one')==(10,10)
    for w,count,delta in zip([33,65,129,257],[125,116,91,69],[73,104,133,161]):
        left = [z for z in a if z['width']==str(w) and z['position']=='left']
        assert sum(int(z['caps'])==w for z in left)==count*3
        assert sum(int(z['raw'])-int(z['hull']) for z in left)==delta
        print('Low window',w,'Left minus Hull by seed',
              {k:sum(int(z['raw'])-int(z['hull']) for z in left if z['seed']==k)
               for k in sorted({z['seed'] for z in left})})
    for side,expected in [('centre',(5558,5564,5535)),('left',(16908,17057,16934))]:
        keep = [z for z in a if z['caps']=='257' and z['position']==side]
        assert len(keep)==207 and sums(keep,'priority','raw','hull')==expected
    assert sums(data('euclid/Sharp'),'pairs','local_misses')==(17962,17812)

def costs():
    z = data('euclid/ByScreen')
    for design,n,cases,miss in [('binding',187,89052,(0,0,50,50)),('ceiling',198,59004,(18,0,0,0))]:
        for rate,d in zip(['0','1000','225/4','3865/78'],miss):
            rows = [x for x in z if x['design']==design and x['lambda_pence']==rate and int(x['pairs'])]
            assert len(rows)==n and sums(rows,'pairs','local_miss','local_tie')==(cases,d,0)
    rows = [x for x in z if x['design']=='binding' and x['lambda_pence'] in ('0','1000')]
    assert sums(rows,'pairs','edge_calls','levels','scan_terms','slope_checks_once','start_checks','edge_checks') == (178104,47940,52668,182323,2308,1752414,1304625)
    assert max(int(x['max_levels']) for x in rows)==3
    for design,rate,loss in [('binding','225/4',F(6365,4)),('ceiling','0',490)]:
        q = [x for x in z if x['design']==design and x['lambda_pence']==rate]
        assert sums(q,'loss_pence')==(loss,)
    for x in data('euclid/Switching'):
        assert int(x['net_warnings'])==int(x['warnings_gained'])-int(x['warnings_lost'])
        assert int(x['pence'])==300*int(x['extra'])+190*int(x['moves'])
        for p in [100,200,400,403,404,500]:
            assert int(x[f'net_at_{p}p'])==int(x['pence'])-p*int(x['changes'])
    print('All eight cost designs, scan counts, switching prices and sharp examples agree.')

def paired():
    x = data('matched/Pairs')
    assert len(x)==4080
    assert sums(x,'win','tie','loss','plan_skip','reached_skip')==(4,4022,54,79,52)
    assert sum(int(d['block'])-int(d['scan']) for d in x)==57
    assert sums([d for d in x if int(d['reached_skip'])],'win','tie','loss')==(0,3,49)
    assert sum(int(d['m'])>0 for d in x)==2231
    r = data('matched/Reverse')
    assert len(r)==340 and sums(r,'thresholds')==(7540,)
    assert all(F(z['formula'])==F(z['dp'])==F(z['replay']) for z in r)
    x = data('matched/Windows')
    assert len(x)==14256
    unique = {}
    for z in x:
        key = tuple(z[k] for k in ('pop','key','seed','start','caps','alpha'))
        val = {k:v for k,v in z.items() if k not in ('width','position')}
        assert unique.setdefault(key,val)==val
    for a,total,ratios in [('2',(56967,57455,57063),(2,19,F(3,2))),('8',(83924,83809,83758),(8,F(19,4),F(11,8)))]:
        rows = [z for z in unique.values() if z['alpha']==a]
        assert len(rows)==3330 and sum(int(z['scan'])>0 for z in rows)==2102
        kinds = ['coverage','scan','block']
        assert sums(rows,*kinds)==total
        maxima = tuple(max(F(z[k+'_res'])/F(z['forward_opt']) for z in rows if int(z['m'])) for k in kinds)
        assert maxima==ratios
        print('Charge',a,'totals',total,'worst residual ratios',list(map(str,maxima)))
        if a=='8':
            assert sums(rows,'win','tie','loss','reached_skip')==(5,3298,27,37)
            diffs = Counter()
            for z in rows:
                diffs[z['key']]+=int(z['block'])-int(z['scan'])
            assert diffs.total()==-51 and diffs.total()-diffs['2026']==28
            print('Change without H',diffs.total()-diffs['2026'],'range across single-screen deletions',
                  min(diffs.total()-v for v in diffs.values()),max(diffs.total()-v for v in diffs.values()))

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled.')
    windows()
    costs()
    paired()

