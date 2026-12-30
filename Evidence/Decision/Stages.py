"""Stage times and Windows process peak working set. Run --measure on a copy."""
import subprocess,tempfile,json
from Benchmark import *
def run(mode):
    import psutil
    P=psutil.Process();rows=[]
    data=list(records())
    process=lambda:getattr(P.memory_info(),'peak_wset',None)
    before=process()
    t=time.perf_counter_ns
    for key,r,items in data:
        d,b,h=map(int,(r['d'],r['b'],r['limit']));target=int(r['extra'])
        if mode!='Stages':
            if mode=='Binary' and sum(k for _,_,k in items)>2000:continue
            st,v,_=solve(items,d,h,b,mode)
            assert st!='optimal' or v==target
            continue
        for trial in range(3):
            a=t();p=Prefix(items);g=p.target();e=t()
            x=p.solve(d,h,b,g);f=t()
            R=p.moves(p.K,g);M=p.moves(d,g);y=p.curve(d,R,M,g);i=t()
            H,gap=hull(y);j=t()
            price=H[first(0,len(H)-1,lambda a:y[H[a]]<=b+d+H[a])];k=t()
            chord=from_chord(y,H,d,b);l=t()
            assert x==target==chord<=price
            rows.append(dict(key=key,trial=trial+1,setup=e-a,threshold=f-e,curve=i-f,
                    hull=j-i,price=k-j,chord=l-k))
    if rows:save(here/'Stages.csv',rows)
    print(json.dumps(dict(method=mode,initial_peak=before,peak=process())))
if __name__=='__main__':
    import pandas as pd
    if '--worker' in sys.argv:run(sys.argv[-1]);sys.exit(0)
    if '--measure' in sys.argv:
        rows=[]
        for m in ['Stages','Prefix','Sweep','LP','MILP','CP','Binary']:
            row=json.loads(subprocess.check_output([sys.executable,'-B',__file__,'--worker',m]))
            print(row,flush=True);rows.append(row)
        save(here/'Memory.csv',rows)
    d=pd.read_csv(here/'Stages.csv',dtype={'key':str})
    assert d.key.nunique()==198 and len(d)==594
    print('Stage medians (microseconds), by input')
    print(d.groupby('key').median().drop(columns='trial').median()/1000)
    print(pd.read_csv(here/'Memory.csv').set_index('method')/2**20)
