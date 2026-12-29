"""Run from the extracted Replication Package. No network access or firm records needed."""
from pathlib import Path
from time import perf_counter
import argparse, hashlib, json, os, shutil, subprocess, sys
base=Path(__file__).resolve().parent
def checksum(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(src):
    for line in (base/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines():
        digest, filename = line.split('  ',1)
        if checksum(base/filename)!=digest:
            raise ValueError('Changed input: '+filename)
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--output',required=True,type=Path,help='New directory outside Evidence')
    a.add_argument('--full',action='store_true',help='Also run the extended legacy solver checks and all historical grouped audits')
    opt=a.parse_args()
    if not __debug__:raise SystemExit('Run without -O. The numerical checks use assertions.')
    src=base/'Evidence'
    verify(src)
    out=opt.output.resolve()
    if out.is_relative_to(src) or out.exists():raise SystemExit('Use a new output directory outside Evidence.')
    out.mkdir(parents=True)
    cwd=out/'Evidence';shutil.copytree(src,cwd)
    (out/'logs').mkdir()
    jobs=['Original/Code/Reproduce.py '+('--full' if opt.full else '--tables-only')+' --output ../OriginalChecks']
    if opt.full:
        jobs += ['Replay.py','proof/verify.py','Validation/Check.py','Validation/Opportunity.py',
            'Update/Delay.py','Update/Verify.py','Extension/review.py','Extension/extra.py',
            'Extension/math_probe.py','Extension/Heterogeneity.py','Extension/Observed.py',
            'Extension/Performance.py','Extension/Audit33.py','Update/Audit.py']
    jobs += ['Bilateral/Rescue.py','Bilateral/Dual.py --detail ../BilateralScenarios.csv',
            'Bilateral/Deletion.py','Bilateral/Transfer.py','Bilateral/CapacityAudit.py',
            'Bilateral/CheckRelease.py','Bilateral/IntakeAudit.py','Bilateral/ArticleTables.py','Render.py']
    env=dict(os.environ,PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',MPLBACKEND='Agg',PYTHONIOENCODING='utf-8')
    log=[]
    for i,job in enumerate(jobs,1):
        target=out/'logs'/('%02d_'%i+job.split()[0].replace('/','_')+'.txt')
        t=perf_counter()
        with target.open('wb')as f:
            pr=subprocess.run([sys.executable,'-B',*job.split()],cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT)
        log.append({'command':job,'status':pr.returncode,'elapsed_s':round(perf_counter()-t,2)})
        (out/'checks.json').write_text(json.dumps(log,indent=2),encoding='utf8')
        print('%d/%d  %s  %.1fs'%(i,len(jobs),job,log[-1]['elapsed_s']),flush=True)
        if pr.returncode:raise SystemExit('See '+str(target))
    import pandas as pd
    files=sorted((src/'Bilateral').glob('*.csv'))
    for a in files:
        b=cwd/'Bilateral'/a.name
        if a.read_bytes()!=b.read_bytes():
            pd.testing.assert_frame_equal(pd.read_csv(a),pd.read_csv(b),check_dtype=False,rtol=2e-7,atol=2e-9)
    charts=list((out/'Source').glob('Figure_*.pdf'))
    assert len(charts)==27
    print('Verified %d grouped tables. All %d figure files present.'%(len(files),len(charts)))
    print('Summary and raw process logs:',out)
if __name__=='__main__':main()
