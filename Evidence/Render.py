"""Rebuild the 59 publication figures in the adjacent Source directory."""
from pathlib import Path
import sys,subprocess
p=Path(__file__).resolve().parent
sys.path.insert(0,str(p/'Original/Code'))
from matplotlib import pyplot as plt
import Figures as f
from Palette import apply
out=p.parent/'Source'
out.mkdir(exist_ok=True)
f.evidence=f.load_data()
f.destination=out
orig=f.save
def save(fig,idx):
 apply(fig)
 orig(fig,idx)
f.save=save
names={3:'D2',4:'D3',5:'E1',6:'E2',7:'E3'}
for idx in [*names,'S1','S2','S4','S5','S6','S7']:
 getattr(f,'figure_'+str(idx))()
 if idx in names:(out/f'Figure_{idx}.pdf').replace(out/f'Figure_{names[idx]}.pdf')
subprocess.run([sys.executable,'-B',str(p/'Extension/Additional.py')],check=True)
subprocess.run([sys.executable,'-B',str(p/'Bilateral/Plots.py')],check=True)
subprocess.run([sys.executable,'-B',str(p/'Decision/Display.py')],check=True)

subprocess.run([sys.executable,'-B',str(p/'Comparisons/Figures.py')],check=True)
subprocess.run([sys.executable,'-B',str(p/'Release/Plots.py')],check=True)

subprocess.run([sys.executable,'-B',str(p/'Limits/Pair.py')],check=True)

subprocess.run([sys.executable,'-B',str(p/'Limits/EvidencePlots.py')],check=True)
