"""Independent checks of bounded HMM emission origins and price transformations."""
import hashlib,json,os,sys
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));import guard_identity6a
if not guard_identity6a.guarded():raise RuntimeError('verified resource guard required')
EX=ROOT.parent;A=EX/'gate_hierarchical_moe_phase4a_20261224T143203Z';H=EX/'gate_hierarchical_moe_phase5a_20261225T152253Z';P2=EX/'gate_hierarchical_moe_phase2_20261221T095433Z';SRC=A/'phase4a_runner/src'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(1048576),b''):h.update(x)
 return h.hexdigest()
clock=json.loads((H/'receipts/hmm_clock_join.json').read_text());data=H/'data/hmm_emissions.npz'
if sha(data)!=clock['output_sha256']:raise ValueError('HMM clock evidence')
with np.load(data,allow_pickle=False) as z:t=z['timestamp'];raw=z['raw']
if t.shape!=(2040251,) or raw.shape!=(len(t),2) or np.any(t>=1767225600000) or not np.isfinite(raw).all():raise ValueError('emission boundary')
cfg=P2/'CONFIG_FROZEN.json';head=P2/'HEAD_FIT_CONFIG.json'
if sha(cfg)!='dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5' or sha(head)!=json.loads(cfg.read_text())['artifact_sha256']['HEAD_FIT_CONFIG.json']:raise ValueError('phase2 transform config')
refs=json.loads(head.read_text())['dependencies']['transform_hashes'];transforms={}
for fold in (1,2,3):
 p=EX/f'gate_hierarchical_moe/runs/phase1/fold{fold}_seed42/transforms.json'
 if sha(p)!=refs[f'fold{fold}_seed42']:raise ValueError('transform hash')
 v=json.loads(p.read_text());transforms[fold]=(float(v['mean'][0]),max(float(v['std'][0]),1e-8))
design=json.loads((A/'DESIGN_FROZEN.json').read_text());maximum=0.;uerr=0.
for year in range(2022,2026):
 for month in range(1,13):
  if not guard_identity6a.guarded():raise RuntimeError('lost resource guard')
  key=f'{year:04d}-{month:02d}';path=A/'features'/f'{key}.npz'
  if sha(path)!=design['feature_months'][key]:raise ValueError('feature hash '+key)
  with np.load(path,allow_pickle=False) as z:
   ts=z['selected_timestamp'];idx=np.searchsorted(t,ts)
   if np.any(idx>=len(t)) or not np.array_equal(t[idx],ts):raise ValueError('emission clock join')
   U=z['U'];uerr=max(uerr,float(np.max(abs(U[:,1]-raw[idx,1]))))
   for fold,(mean,sd) in transforms.items():
    err=float(np.max(abs(z[f'h_fold{fold}'][:,0]-(raw[idx,0]-mean)/sd)));maximum=max(maximum,err)
 if uerr>1e-12 or maximum>1e-12:raise ValueError('emission feature transform mismatch '+key)
manifest=A/'CODE_MANIFEST.json'
if sha(manifest)!='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5':raise ValueError('4A reader manifest')
m=json.loads(manifest.read_text())
for name in ('grid4a.py','inputs4a.py'):
 if sha(SRC/name)!=m['src/'+name]:raise ValueError('reader hash')
sys.path.insert(0,str(SRC));import grid4a,inputs4a
if Path(grid4a.__file__).resolve()!=SRC/'grid4a.py' or Path(inputs4a.__file__).resolve()!=SRC/'inputs4a.py':raise ValueError('reader import origin')
grid=grid4a.Grid();max_grid=np.zeros(2);samples=[]
for year in range(2022,2026):
 for month in (2,5,8,11):
  if not guard_identity6a.guarded():raise RuntimeError('lost resource guard')
  point=int(datetime(year,month,15,tzinfo=timezone.utc).timestamp()*1000);i=int(np.searchsorted(t,point));at=int(t[i]);prices=grid.read(at-1800000,at+100)[::600]
  if len(prices)!=31 or np.any(~np.isfinite(prices)) or np.any(prices<=0):raise ValueError('invalid sampled price window')
  x=np.log(prices);v=max(float(np.std(np.diff(x))),1e-8);independent=np.array([np.log(v),(x[-1]-x[-11])/(np.sqrt(10)*v)]);err=abs(independent-raw[i]);max_grid=np.maximum(max_grid,err)
  if np.any(err>1e-10):raise ValueError('bounded-grid emission mismatch')
  samples.append(at)
out={'status':'pass_independent_hmm_emission_audit','monthly_clock_rows':len(t),'raw_displacement_max_error':uerr,'phase2_transform_max_error':maximum,'bounded_grid_samples':len(samples),'bounded_grid_max_errors':max_grid.tolist(),'limitations':'price-grid checks sampled, full rows checked against feature transformations'};path=ROOT/'receipts/HMM_EMISSION_AUDIT.json';fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'w') as f:json.dump(out,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(out),flush=True)
