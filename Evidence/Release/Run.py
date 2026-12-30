"""Reconstruct every Release table in a fresh staging directory. Retain measured clocks."""
import sys,subprocess,os,shutil,tempfile
from pathlib import Path
root=Path(__file__).resolve().parent
if not __debug__:raise SystemExit('Assertions are required')
jobs='audit decisions frontier_check recover monthly rates Young Tighten Dated Outcomes Construct Cross Daily'.split()
with tempfile.TemporaryDirectory(prefix='verification-',dir=root.parent) as p:
    stage=Path(p)
    for f in root.iterdir():
        if f.is_file():shutil.copyfile(f,stage/f.name)
    tables=stage/'tables'; tables.mkdir()
    for i,name in enumerate(jobs):
        print('Replaying '+name,flush=True)
        extra=[str(root.parent.parent),str(tables)] if i<6 else []
        subprocess.run([sys.executable,'-B',str(stage/(name+'.py')),*extra],cwd=stage,check=True)
    dest=root/'tables';dest.mkdir(exist_ok=True)
    if list(dest.glob('*.csv')):assert set(t.name for t in dest.glob('*.csv'))==set(t.name for t in tables.glob('*.csv'))
    for f in tables.glob('*.csv'):shutil.copyfile(f,dest/f.name)
print('Release tables rebuilt from inputs')
