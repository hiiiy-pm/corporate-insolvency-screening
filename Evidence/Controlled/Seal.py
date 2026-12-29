"""Commit the input, decision and protocol checksums locally before joining outcomes."""
from batch import *
import datetime,pandas as pd
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not (w/'Freeze.json').exists() and not (w/'court.parquet').exists()
assert sha(w/'Protocol.md')=='134e82ce0a620c9b07adf41760e894053248d52e33913e701ea4adf5d30faff9'
items=['Protocol.md','Bench.py','Screening.py','Prepare.py','Index.csv','Seal.py','registry.csv','registry.parquet']
out=dict(time=datetime.datetime.now(datetime.timezone.utc).isoformat(),note='Local only. No external registration or prospective claim.',groups={},files={})
keys=[]
for g in groups:
 k='run2026_'+g+'_1'
 a=json.loads((w/(k+'.json')).read_text(encoding='utf8'))
 t=pd.read_parquet(w/(k+'.parquet'))
 assert (t.shape==(a['n'],33) and not t.isna().any().any() and t.index.is_unique and t.iloc[:,:30].sum().eq(a['k']).all())
 assert set(t.index)==set(pd.read_parquet(paths(g,2026)[1],columns=['sid']).sid)
 out['groups'][g]=dict(n=a['n'],k=a['k'],digest=a['signature'],train=sha(paths(g,2026)[0]),status=a['final_nonzero'])
 keys.extend(t.index)
 items.extend([k+'.json',k+'.parquet','future'+g+'.parquet'])
assert len(set(keys))==len(keys)
out['files']={k:sha(w/k)for k in items}
(w/'Freeze.json').write_text(json.dumps(out,indent=2),encoding='utf8')
print(out['time'],len(keys),sum(v['k']for v in out['groups'].values()),sha(w/'Freeze.json'))