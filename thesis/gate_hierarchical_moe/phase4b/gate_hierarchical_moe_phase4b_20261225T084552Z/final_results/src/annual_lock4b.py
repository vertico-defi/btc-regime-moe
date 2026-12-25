"""Fail-closed gate for E-outcome scoring after all annual accounts.

This attestation cannot be produced without a separate, per-account economic
and state audit callback. Verifying its hash links never reads E outcomes.
"""
import hashlib,json,os,tempfile
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
from cross_keys import KEYS,PARENT_DESIGN

SCIENCE_SHA='22d7f120d46affa5bc3974d34709fa374d1f5cf8e4cfc15ab6364fa6c23fbda0'
ATTESTATION='receipts/annual/ALL_VERIFIED.json'

def sha(p):
 p=Path(p)
 if p.is_symlink() or not p.is_file() or p.resolve()!=p:raise ValueError('unsafe/missing input '+str(p))
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def _read(p):
 if p.is_symlink() or not p.is_file() or p.resolve()!=p:raise ValueError('unsafe/missing receipt '+str(p))
 return json.loads(p.read_bytes())

def _ms(y):return int(datetime(y,1,1,tzinfo=timezone.utc).timestamp()*1000)

def _account(root,parent,science,k,design):
 # Recompute the immutable key -> source mapping rather than trust stored paths.
 if k.inherited:
  cell=parent/'cells'/k.upstream;cm=cell/'COMMIT.json'
  if sha(cm)!=science['files'][str(cm.relative_to(parent))]:raise ValueError('inherited cell commit changed')
  c=_read(cm)
  if c['status']!='pass' or c['pilot'] is not False or c['design_sha256']!=PARENT_DESIGN:raise ValueError('invalid inherited cell')
  path=cell/'accounts'/k.policy.replace('|','_');marker=path/'COMMIT.json';m=_read(marker)
  if sha(marker)!=c['accounts'][k.policy] or m['status']!='pass' or m['pilot'] is not False:raise ValueError('invalid inherited account commit')
  checks=[]
  for prefix,kind in (('model_parity_','pass_diagonal_model_parity'),('account_state_','pass_diagonal_account_state')):
   rp=root/'receipts'/(prefix+k.name+'.json');a=_read(rp)
   if a.get('status')!=kind or a.get('key')!=k.name or a.get('science_sha256')!=SCIENCE_SHA:raise ValueError('missing inherited independent audit')
   checks.append(sha(rp))
  forecast=parent/'forecasts'/k.upstream/'COMMIT.json'
  if sha(forecast)!=science['files'][str(forecast.relative_to(parent))]:raise ValueError('inherited forecast changed')
  origin='4a';fp=sha(forecast)
 else:
  path=root/'accounts'/k.name;marker=path/'COMMIT.json';m=_read(marker);spec=m.get('spec',{})
  fp_path=root/'forecasts'/k.name/'COMMIT.json';forecast=_read(fp_path);fp=sha(fp_path)
  if (m.get('status')!='pass' or m.get('pilot') is not False or spec.get('key')!=k.name or spec.get('design_sha256')!=design or spec.get('forecast_commit_sha256')!=fp or spec.get('lo')!=_ms(k.year) or spec.get('end')!=_ms(k.year+1) or spec.get('annual_guard_end')!=_ms(k.year+1) or spec.get('screen')!='p20'):raise ValueError('invalid new account identity')
  digest=hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
  if m.get('fingerprint')!=digest or forecast.get('status')!='pass' or forecast.get('E_labels_accessed') is not False or forecast.get('spec',{}).get('key')!=k.name:raise ValueError('new account or forecast fingerprint')
  for name,field in (('forecast.npz','forecast_sha256'),('calibration.json','calibration_sha256')):
   if sha(fp_path.parent/name)!=forecast[field]:raise ValueError('forecast artifact changed')
  gate=root/'models'/k.name/'COMMIT.json';gm=_read(gate)
  if sha(gate)!=forecast['spec']['model_commit_sha256'] or gm.get('status')!='selected' or gm.get('key')!=k.name or gm.get('design_sha256')!=design or sha(gate.parent/'selected.npz')!=gm['selected_sha256']:raise ValueError('new gate identity')
  checks=[];origin='4b'
 npz=path/'account.npz'
 if sha(npz)!=m.get('sha256'):raise ValueError('annual account changed '+k.name)
 with np.load(npz,allow_pickle=False) as z:
  if len(z.files)!=len(set(z.files)):raise ValueError('duplicate account arrays')
  d=z['daily'];ext=z['extrema'];days=366 if k.year==2024 else 365
  if d.dtype!=np.float64 or d.shape!=(days,) or not np.isfinite(d).all() or np.any(d<=-1) or ext.dtype!=np.float64 or ext.shape!=(5,) or not np.isfinite(ext).all() or abs(float(np.prod(1+d))-ext[2])>2e-10:raise ValueError('invalid annual daily accounting '+k.name)
 return {'key':k.name,'origin':origin,'account_commit_sha256':sha(marker),'account_sha256':sha(npz),'forecast_commit_sha256':fp,'prior_audits_sha256':checks,'days':days}

def _records(root,design):
 root=Path(root).resolve(strict=True);parent=root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';science_path=parent/'SCIENCE_COMPLETE.json'
 if sha(science_path)!=SCIENCE_SHA:raise ValueError('parent science changed')
 science=_read(science_path)
 if science.get('status')!='pass' or science.get('design_sha256')!=PARENT_DESIGN:raise ValueError('parent science identity')
 if not isinstance(design,str) or len(design)!=64 or sha(root/'DESIGN_FROZEN.json')!=design:raise ValueError('4B design identity')
 return [_account(root,parent,science,k,design) for k in KEYS]

def verify(root,design_sha256):
 """Re-authenticate attestation and every account/forecast/gate artifact.

 Call immediately before a bounded E-outcome reader opens a source. The reader
 must independently enforce its calendar and physical source bounds.
 """
 root=Path(root).resolve(strict=True);path=root/ATTESTATION;p=_read(path)
 if set(p)!={'schema','status','design_sha256','parent_science_sha256','counts','records'} or p['schema']!='phase4b-annual-lock-v1' or p['status']!='verified' or p['design_sha256']!=design_sha256 or p['parent_science_sha256']!=SCIENCE_SHA or p['counts']!={'accounts':108,'inherited':36,'new':72,'daily':39456}:raise ValueError('invalid annual scoring lock')
 records=_records(root,design_sha256)
 if records!=p['records']:raise ValueError('annual scoring lock dependencies changed')
 return {'sha256':sha(path),'design_sha256':design_sha256,'counts':p['counts']}

def write(root,design_sha256,*,guard,audit_account):
 """Audit and immutably record completeness. `audit_account(key)` must
 reconstruct economic and state correctness from its verified artifacts.
 """
 root=Path(root).resolve(strict=True)
 if not callable(guard) or guard() is not True or not callable(audit_account):raise RuntimeError('guard and independent account audit required')
 records=_records(root,design_sha256)
 if len(records)!=108 or sum(r['origin']=='4a' for r in records)!=36 or sum(r['days'] for r in records)!=39456:raise ValueError('annual inventory')
 for k in KEYS:
  if guard() is not True:raise RuntimeError('guard lost')
  if audit_account(k) is not True:raise ValueError('independent account audit failed '+k.name)
 payload={'schema':'phase4b-annual-lock-v1','status':'verified','design_sha256':design_sha256,'parent_science_sha256':SCIENCE_SHA,'counts':{'accounts':108,'inherited':36,'new':72,'daily':39456},'records':records}
 data=(json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode();path=root/ATTESTATION;path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 if path.parent.resolve()!=path.parent:raise ValueError('unsafe annual lock directory')
 if path.exists():
  if path.is_symlink() or path.read_bytes()!=data:raise ValueError('annual lock already committed with different content')
 else:
  fd,tmp=tempfile.mkstemp(prefix='.annual-',dir=path.parent)
  try:
   with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
   os.link(tmp,path);d=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
   try:os.fsync(d)
   finally:os.close(d)
  finally:os.unlink(tmp)
 return verify(root,design_sha256)
