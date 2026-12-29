"""Consistent print palette for the vector renderers. Colours depend on the graphic role."""
from matplotlib.colors import to_hex,to_rgba
from matplotlib.lines import Line2D
from matplotlib.collections import Collection
from matplotlib.patches import Patch
from matplotlib.text import Text
import numpy as np
# Original shades, linework, surface, annotation
roles=[
 ('142F43 172F43 163147','60789B','98ADCF','354B61'),
 ('00796F 006E69 006B69','339B90','75C1B2','22796F'),
 ('315E91 26598A 466782','568FBE','8FBCE0','396F9B'),
 ('A84617 A34520 A54424','D07A53','EDAB87','A95837'),
 ('8C5816','BD904D','E7C383','90642B'),
 ('675180','8D81AD','B6ABD2','6A5884'),
 ('4A5965 506775','748B9D','AEC2CE','526879'),
 ('D3DFE2 D1DDDE D7E0E3','DDE6EC','DCE7EE','546B7D'),
 ('EEF3F5 EAF0F3','E8F1F7','EDF4F8','446378'),
 ('DCF1EB','DBF0EB','E0F3EF','22796F'),
 ('F7EAE2','F9E9DE','FCEDE6','995636')]
lookup={('#'+c).lower():('#'+stroke,'#'+fill,'#'+typecolor) for variants,stroke,fill,typecolor in roles for c in variants.split()}
def tone(c,role):
 if c is None or isinstance(c,str)and c in ('none','auto','inherit',''):return c
 try:
  k=to_hex(c)
  if k not in lookup:return c
  return to_rgba(lookup[k][role],to_rgba(c)[3])
 except (ValueError,TypeError):return c
def apply(fig):
 for a in fig.findobj():
  if isinstance(a,Text):
   a.set_color(tone(a.get_color(),2))
  elif isinstance(a,Line2D):
   face=a.get_markerfacecolor();ec=a.get_markeredgecolor()
   a.set_color(tone(a.get_color(),0));a.set_markerfacecolor(tone(face,0));a.set_markeredgecolor(tone(ec,0))
  elif isinstance(a,Patch):
   if a.get_fill():a.set_facecolor(tone(a.get_facecolor(),1))
   a.set_edgecolor(tone(a.get_edgecolor(),0))
  elif isinstance(a,Collection):
   face=a.get_facecolors();edge=a.get_edgecolors()
   if len(face):a.set_facecolor([tone(c,0) for c in face])
   if len(edge):a.set_edgecolor([tone(c,0) for c in edge])
