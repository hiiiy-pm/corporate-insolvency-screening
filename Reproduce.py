"""Run from the Replication Package directory. No network access or firm records needed."""
from pathlib import Path
from time import perf_counter
import argparse, json, os, shutil, subprocess, sys
base=Path(__file__).resolve().parent
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--output',required=True,type=Path,help='New directory outside Evidence')
    a.add_argument('--full',action='store_true',help='Also run the extended solver checks and historical grouped audits')
    a.add_argument('--parallel',action='store_true',help='Overlap only the independent OriginalChecks branch with the remaining jobs')
    opt=a.parse_args()
    if not __debug__:raise SystemExit('Run without -O. The numerical checks use assertions.')
    src=base/'Evidence'
    out=opt.output.resolve()
    if out.is_relative_to(src) or out.exists():raise SystemExit('Use a new output directory outside Evidence.')
    out.mkdir(parents=True)
    cwd=out/'Evidence';shutil.copytree(src,cwd)
    for family in ('certify','information','reuse','transfer','acquisition','proofs','policies','robustness','choices','inherited','joint','charges','sharing','neighborhood','tariff','compact','selectors','guard','classify','matched','euclid','protected','edgebench','portfolio','screen','disclosure','retention','equalwork','reserve','dyadic','fibonacci','precision','access','slots','penny','fair','procure','geometry','ceilings','portable','optimum','logpairs','four','anchor','direct','jointaudit','span','stop','poolaudit','band','near','early','ablate','pathaudit'):
        for tab in (cwd/'Limits'/family).glob('*.csv'):
            tab.unlink()
    (out/'logs').mkdir()
    jobs=['Original/Code/Reproduce.py '+('--full' if opt.full else '--tables-only')+' --output ../OriginalChecks']
    if opt.full:
        jobs += ['Replay.py','proof/verify.py','Validation/Check.py','Validation/Opportunity.py',
            'Update/Delay.py','Update/Verify.py','Extension/review.py','Extension/extra.py',
            'Extension/math_probe.py','Extension/Heterogeneity.py','Extension/Observed.py',
            'Extension/Performance.py','Extension/Audit33.py','Update/Audit.py']
    jobs += ['Bilateral/Rescue.py','Bilateral/Dual.py --detail ../BilateralScenarios.csv',
            'Bilateral/Deletion.py','Bilateral/Transfer.py','Bilateral/CapacityAudit.py',
            'Bilateral/CheckRelease.py','Bilateral/IntakeAudit.py','Bilateral/ArticleTables.py',
            'Decision/Model.py','Decision/Theory.py','Decision/Forecast.py','Decision/Benchmark.py',
            'Decision/Stages.py','Decision/Ablation.py','Decision/Tables.py',
            'Comparisons/CapacityAudit.py','Comparisons/ScreenAudit.py','Comparisons/CostAudit.py',
            'Comparisons/CheckOptima.py','Comparisons/Summaries.py','Comparisons/Runtime.py','Comparisons/PriceCheck.py','Release/Run.py',
            'Limits/Search.py','Limits/Decisions.py','Limits/PriceWindow.py','Limits/Fine.py',
            'Limits/Information.py','Limits/Transfer.py','Limits/Reuse.py','Limits/Certify.py',
            'Limits/Acquisition.py','Limits/Proof.py','Limits/Policies.py','Limits/Robustness.py',
            'Limits/Choices.py','Limits/Inherited.py','Limits/Joint.py','Limits/Charges.py',
            'Limits/Neighborhood.py','Limits/TransferProof.py','Limits/Tariff.py',
            'Limits/Compact.py','Limits/Selector.py','Limits/Guard.py','Limits/Classify.py','Limits/Matched.py','Limits/Euclid.py','Limits/Protected.py','Limits/EdgeBench.py','Limits/Portfolio.py','Limits/Screen.py','Limits/Disclosure.py','Limits/Retention.py','Limits/EqualWork.py','Limits/Reserve.py',
            'Limits/Dyadic.py','Limits/Fibonacci.py','Limits/Precision.py','Limits/Access.py',
            'Limits/Penny.py','Limits/Slots.py','Limits/Fair.py','Limits/Procure.py',
            'Limits/Geometry.py','Limits/Grid.py','Limits/Ceilings.py','Limits/Fifth.py',
            'Limits/Portable.py','Limits/OptimalGrid.py','Limits/LogPairs.py',
            'Limits/Four.py','Limits/Anchor.py','Limits/DirectWitness.py',
            'Limits/JointAudit.py','Limits/Span.py','Limits/Stop.py','Limits/PoolAudit.py',
            'Limits/Band.py','Limits/Near.py','Limits/Early.py',
            'Limits/PathAudit.py','Limits/AblateNear.py','Render.py']
    env=dict(os.environ,PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',MPLBACKEND='Agg',PYTHONIOENCODING='utf-8')
    from concurrent.futures import ThreadPoolExecutor
    completed={}
    def run(i,job):
        target=out/'logs'/('%02d_'%i+job.split()[0].replace('/','_')+'.txt')
        t=perf_counter()
        with target.open('wb')as f:
            pr=subprocess.run([sys.executable,'-B',*job.split()],cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT)
        return {'command':job,'status':pr.returncode,'elapsed_s':round(perf_counter()-t,2)},target
    def record(i,pair):
        result,target=pair
        completed[i]=result
        (out/'checks.json').write_text(json.dumps([completed[k] for k in sorted(completed)],indent=2),encoding='utf8')
        print('%d/%d  %s  %.1fs'%(len(completed),len(jobs),result['command'],result['elapsed_s']),flush=True)
        if result['status']:raise SystemExit('See '+str(target))
    with ThreadPoolExecutor(max_workers=1) as worker:
        pending=worker.submit(run,1,jobs[0]) if opt.parallel else None
        for i,job in enumerate(jobs,1):
            if i==1 and pending is not None:continue
            record(i,run(i,job))
            if pending is not None and pending.done():
                record(1,pending.result())
                pending=None
        if pending is not None:record(1,pending.result())
    assert len(completed)==len(jobs)
    import pandas as pd
    files=sorted((src/'Bilateral').glob('*.csv'))+sorted((src/'Decision').glob('*.csv'))
    files+=sorted((src/'Comparisons'/'Data').glob('*.csv'))
    files+=sorted((src/'Release'/'tables').glob('*.csv'))
    import csv
    additions=sorted((src/'Limits').glob('*/*.csv'))
    files+=additions
    def read(name):
        with (cwd/'Limits'/name).open(encoding='utf-8-sig',newline='') as stream:
            return list(csv.DictReader(stream))
    a=read('decisions/CostPairs.csv')
    x=read('prices/CostWindows.csv')
    assert len(a)==len(x)==57421
    bills={(v['key'],v['q']):v['X_pence'] for v in a}
    assert len(bills)==len(a) and all(bills[v['key'],v['q']]==v['optimum_pence'] for v in x)
    assert sum(int(v['endpoint_gap'])>0 for v in a)==24
    for a in files:
        b=cwd/a.relative_to(src)
        if a.read_bytes()!=b.read_bytes():
            pd.testing.assert_frame_equal(pd.read_csv(a),pd.read_csv(b),check_dtype=False,rtol=2e-7,atol=2e-9)
    charts=list((out/'Source').glob('Figure_*.pdf'))
    assert len(charts)==59 and all((out/'Source'/('Figure_'+str(i)+'.pdf')).exists() for i in [1,2,3,4,5,6,7,8,9,10,11,'S38','S37','S36','S35','S34','S33','S32','S31','S30','S29','S28','S27','S26','S25','S24','S23','S22','S21','S20','S19','S18','S17','S12','S13','S14','S15','S16'])
    print('The outcome linkage uses supplied grouped exports. Read Release/README.md and Comparisons/README.md for the controlled rebuild.')
    print('Verified %d grouped and benchmark tables. All %d figure files present.'%(len(files),len(charts)))
    print('Paired cost verification across 57,421 ceilings passed.')
    print('Summary and raw process logs:',out)
if __name__=='__main__':main()
