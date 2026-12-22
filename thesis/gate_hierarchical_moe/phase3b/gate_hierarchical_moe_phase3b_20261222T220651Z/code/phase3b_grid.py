"""Authenticated bounded grid and exact-price resolver, no run side effects."""
import datetime,hashlib,json,os,sys
from pathlib import Path
import numpy as np
from fit_core import sha
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1]
A=ROOT/'experiments/gate_hierarchical_moe';F=ROOT/'experiments/gate_hierarchical_moe_phase1f_20261220T173246Z'
BASE=1625097600000;STOP=1767225600000;_GRID_VERIFIED={}
def resolver():
 p=A/'decimal_midpoint.py';prov=F/'review/provenance.json';cf=F/'CONFIG_FROZEN.json';assert sha(prov)==json.loads(cf.read_text())['provenance_sha'];source=json.loads(prov.read_text())['sources'];assert sha(p)==source[p.relative_to(ROOT).as_posix()];sys.path.insert(1,str(A));import decimal_midpoint
 assert Path(decimal_midpoint.__file__).resolve()==p.resolve();r=decimal_midpoint.DecimalMidpoint()
 def exact(x,y):
  if not (BASE<=x<y<STOP):raise ValueError('decimal lookup outside permitted period')
  return r.direction(x,y)
 return exact
def year_grid(lo,hi):
 if not (BASE<=lo<hi<=STOP and (lo-BASE)%100==0 and (hi-lo)%100==0):raise ValueError('grid exceeds permitted interval')
 source=ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat'
 manifest=A/'RUN_MANIFEST.json';hashes=A/'data/midpoint_hashes.json'
 if sha(manifest)!='f332fe6bb95e30f32314eaf6e15e6790a3883d88ef8574e8710ac0c361b062bf' or sha(hashes)!=json.loads(manifest.read_text())['files']['data/midpoint_hashes.json']:raise ValueError('grid manifest identity mismatch')
 prepath=P/'review/preflight.json';design=P/'DESIGN_FROZEN.json'
 if design.exists() and sha(prepath)!=json.loads(design.read_text())['preflight_sha256']:raise ValueError('grid preflight digest changed after design freeze')
 pre=json.loads(prepath.read_text());expected={r['month']:r for r in pre['grid_months']}
 if pre.get('status')!='pass' or len(expected)!=49:raise ValueError('grid preflight missing or incomplete')
 first=datetime.datetime.fromtimestamp(lo/1000,datetime.timezone.utc).strftime('%Y-%m');last=datetime.datetime.fromtimestamp((hi-1)/1000,datetime.timezone.utc).strftime('%Y-%m')
 st=source.stat();identity=(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns);months=json.loads(hashes.read_text())['months'];offset=0;selected=[]
 with source.open('rb',buffering=0) as f:
  for month,item in months.items():
   if month>'2025-12':break
   size=item['bytes']
   if first<=month<=last:
    row=expected.get(month)
    if row is None or row['bytes']!=size or row['sha256']!=item['sha256']:raise ValueError('grid preflight identity mismatch: '+month)
    if _GRID_VERIFIED.get(month)!=identity:
     f.seek(offset);h=hashlib.sha256();left=size
     while left:
      chunk=f.read(min(4*1024*1024,left))
      if not chunk:raise ValueError('truncated grid: '+month)
      h.update(chunk);left-=len(chunk)
     if h.hexdigest()!=item['sha256']:raise ValueError('grid digest mismatch: '+month)
     _GRID_VERIFIED[month]=identity
     print('GRID_REVALIDATED',month,flush=True)
    selected.append(month)
   offset+=size
  after=os.fstat(f.fileno())
  if (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)!=identity:raise ValueError('grid changed during verification')
 if not selected or selected[0]!=first or selected[-1]!=last:raise ValueError('grid months do not cover requested bounds')
 return np.memmap(source,mode='r',dtype='float64',offset=(lo-BASE)//100*8,shape=((hi-lo)//100,))
