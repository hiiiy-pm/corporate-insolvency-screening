"""Parse official BODACC extensions without writing names, addresses or free text.
Requires original historical registry and court shards listed in Index.csv.
Use 'prepare' before the freeze. Use 'link' only after the decision lock.
"""
from pathlib import Path
import sys,os,re,hashlib,tarfile,io,unicodedata
from datetime import date
from functools import lru_cache
import lxml.etree as ET
import pandas as pd,numpy as np,duckdb
W=Path(__file__).resolve().parent
def dat(x):
 try:return date.fromisoformat(x)
 except (ValueError,TypeError):return None
def corporate_id(p):
 node=p.find('numeroImmatriculation')
 if node is None:return None
 k=''.join((node.findtext('numeroIdentificationRCS') or node.findtext('numeroIdentification') or '').split())
 return int(k) if len(k)==9 and k.isdigit() and int(k)>0 else None
def inner(data):
 if data[:5]==b'<?xml':return data
 with tarfile.open(fileobj=io.BytesIO(data),mode='r:*') as tf:
  items=[m for m in tf if m.isfile() and m.name.lower().endswith('.xml')]
  assert len(items)==1
  return tf.extractfile(items[0]).read()
def norm(s):
    return unicodedata.normalize('NFKD',s or '').encode('ascii','ignore').decode().lower()
# Coarse activity indicators are fixed without outcomes. Discard names, addresses and comments.
patterns=[
r'batiment|renovation|construction|maconner|gros oeuvre|travaux|couverture|electrici|plomb|chauffage|peinture|menuiser|charpente|climatisation|etancheit|carrelage|platrerie',
r'restaur|snack|pizzeria|fast.food|brasserie|boissons|cafe |boulanger|alimentaire|patisserie|traiteur|boucherie',
r'transport|vtc|chauffeur|livraison|logistiqu|messagerie|taxi|fret|coursier',
r'immobi|terrain|immeuble|fonciere|locati.*(logement|bien)|marchand de biens|patrimoine',
r'holding|participation|gestion de titres|societes? filiale|portefeuille',
r'conseil|consulting|formation|expertise|ingenierie|etudes|assistance',
r'informatique|logiciel|internet|numerique|site web|digital|programmation|telecom',
r'commerce|achat|vente|negoce|distribution|import|export|detail|gros',
r'vehicule|automobile|garage|mecanique|voiture|carrosserie',
r'coiff|beaute|esthetique|soins|bien.etre|institut',
r'nettoyage|securite|gardiennage|entretien',
r'sante|medical|pharmaci|infirm|dentaire|kinesither|medecin',
r'location|loueur|hotel|hebergement|touris',
r'fabrication|industrie|production|agric|culture|elevage|usina',
r'assurance|financ|courtage|comptable|avocat',
r'agence|communication|publicit|design|audiovisuel|evenement|spectacle|creation|artistique|sport']
pat=list(map(re.compile,patterns))
@lru_cache(maxsize=60000)
def flag(s):
    if not s:return 0
    a=norm(s)[:1200]
    return 1+sum((2<<i) for i,p in enumerate(pat) if p.search(a))
def part(path):
 data=path.read_bytes();buf=inner(data);name=path.name
 if name.startswith('RCS'):
  k=name[4];rec=[]
  root=ET.fromstring(buf,ET.XMLParser(no_network=True,load_dtd=False,resolve_entities=False,remove_blank_text=True))
  pub=dat(root.findtext('dateParution'));assert pub
  n=0;ok=0;seen=0
  for r in root.find('listeAvis'):
      ta=r.find('typeAnnonce')
      if ta is None or not len(ta) or ta[0].tag!='annonce':continue
      n+=1
      for p in r.iterfind('personnes/personne'):
          pm=p.find('personneMorale')
          if pm is None:continue
          seen+=1
          i=corporate_id(pm if k=='A' else p)
          if i is None:continue
          if k=='A':
              kind=next((a.tag for a in r.iterfind('acte/*')),'other')
              cap=p.findtext('capital/montantCapital') if p.findtext('capital/devise')=='EUR' else None
              try:cap=float(cap.replace(',','.').replace(' ',''))
              except (ValueError,AttributeError):cap=None
              act=flag(r.findtext('etablissement/activite'))
              rec.append((i,pub,kind,cap,act,0))
          else:
              off=r.find('radiationAuRCS') is not None
              d=norm(r.findtext('modificationsGenerales/descriptif'))
              # Confine the wording to unambiguous categories already public at scoring.
              code=sum(1<<j for j,t in enumerate(['capital','administration','siege','activite','dissolution','cessation','perte','denomination']) if t in d)
              rec.append((i,pub,'exit' if off else 'modify',None,0,code))
          ok+=1
 else:
  k='P';rec=[]
  root=ET.fromstring(buf,ET.XMLParser(no_network=True,load_dtd=False,resolve_entities=False))
  pub=dat(root.findtext('dateParution'))
  for row in root.find('annonces'):
   ta=row.find('typeAnnonce')
   if ta is None or not len(ta) or ta[0].tag!='creation':continue
   i=corporate_id(row)
   if i is None:continue
   g=row.find('jugement')
   rec.append((i,pub,dat(g.findtext('date')) if g is not None else None,(g.findtext('nature') or '').strip() if g is not None else '',row.find('personneMorale') is not None))
 return rec,dict(file=name,publication=pub,rows=len(rec),xml_sha256=hashlib.sha256(buf).hexdigest())
def combine(files,name):
 meta=[];buf=[]
 for a in files:
  rec,line=part(a);meta.append(line);buf.extend(rec)
  if len(meta)%50==0:print(name,len(meta),len(buf),flush=True)
 fields='sid pub kind cap act change' if name=='registry' else 'sid pub judge nature corp'
 df=pd.DataFrame(buf,columns=fields.split())
 df.pub=pd.to_datetime(df.pub)
 if name=='registry':
  assert df.pub.min()>pd.Timestamp('2026-04-10') and df.pub.max()<=pd.Timestamp('2026-10-10')
 else:assert df.pub.min()>pd.Timestamp('2026-12-11')
 print(name,len(df),df.pub.min(),df.pub.max(),flush=True)
 df.to_parquet(W/(name+'.parquet'),index=False,compression='zstd')
 pd.DataFrame(meta).to_csv(W/(name+'.csv'),index=False)
def shards(kind):
 table=pd.read_csv(W/'Index.csv')
 paths=[W/p for p in table.loc[table.kind.eq(kind),'file']]
 assert len(paths)==(19 if kind=='registry' else 18)
 return [p.resolve().as_posix() for p in paths]
def extract():
 db=duckdb.connect()
 db.execute("SET threads=3; SET memory_limit='2400MB';SET preserve_insertion_order=false")
 files=shards('registry')+[(W/'registry.parquet').as_posix()]
 db.execute("create view reg as select sid::bigint as sid,pub::date as pub,kind,cap,act,change from read_parquet("+repr(files)+",union_by_name=true) where sid>0 and pub between date '2011-01-01' and date '2026-10-10'")
 # Only public exclusions can enter the October decision.
 db.execute("create temp table bar as select distinct sid::bigint as sid from read_parquet(?,union_by_name=true) where corp and pub<=date '2026-10-10' and sid>0",[shards('court')])
 db.execute("""create temp table intake as with candidates as
  (select distinct sid from reg where kind='modify' and pub between date '2026-01-01' and date '2026-06-30'),
  facts as (select sid,min(pub)filter(where kind in ('vente','immatriculation','creation')) born,
  min(pub)filter(where kind='modify') firstmod,
  count(distinct pub) filter(where kind='modify' and pub<date '2013-07-01') num_previous,
  min(pub)filter(where kind='modify' and pub>=date '2013-07-01') changed
  from reg semi join candidates using(sid) anti join bar using(sid)
  group by sid having count(*)filter(where kind='exit')=0)
  select sid,date '2026-10-10' as stamp,date '2026-01-01' as included,
  case when num_previous=0 then coalesce(born,changed) else coalesce(born,firstmod) end birth,
  case when num_previous=1 then 'Second' when num_previous=2 then 'Third' when num_previous>=3 then 'Frequent'
  when born is null then 'Legacy' when born<=changed-interval '365 days' then 'Seasoned'
  when born<=changed then 'Recent' else null end as panel
  from facts where changed between date '2026-01-01' and date '2026-06-30'""")
 col=', '.join(f'max((act>>{i})&1) as sector{i}' for i in range(17))
 mods=', '.join(f'max((change>>{i})&1) as amend{i}' for i in range(8))
 x=db.execute(f"""select panel,sid,stamp,birth,included,max(pub) as latest,
  min(cap) filter(where kind in ('creation','vente','immatriculation') and cap>=0) as capital,
  count(*) filter(where kind='creation') as creations,count(*) filter(where kind='vente') as sales,
  count(*) filter(where kind='immatriculation') as registrations,count(*) filter(where kind='exit') as exits,
  count(*) filter(where kind='modify') as mods,count(*) filter(where kind='modify' and pub>stamp-interval '90 days') as recent,{col},{mods}
  from intake join reg using(sid) where panel is not null and pub<=stamp group by panel,sid,stamp,birth,included order by panel,stamp,sid""").df()
 assert x.sid.is_unique and (x.latest<=x.stamp).all() and x.exits.eq(0).all() and x.panel.nunique()==6
 print(x.groupby('panel').size())
 for key,sub in x.groupby('panel'):sub.drop(columns='panel').to_parquet(W/('future'+key+'.parquet'),index=False)
 db.close()
if __name__=='__main__':
 if sys.argv[1]=='prepare':
  combine([W/'raw'/f'{t}2026{i:04d}.taz' for i in range(70,195) for t in ['RCS-A_BXA','RCS-B_BXB']],'registry')
  extract()
 if sys.argv[1]=='link':
  assert (W/'Freeze.json').is_file()
  combine([W/'raw'/f'PCL_BXA2026{i:04d}.taz' for i in range(239,250)],'court')