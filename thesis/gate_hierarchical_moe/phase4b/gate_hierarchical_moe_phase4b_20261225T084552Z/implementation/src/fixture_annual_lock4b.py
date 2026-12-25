"""Synthetic-only annual scoring lock: verifies 108 real fixture artifacts.

This never inspects production accounts or outcomes and cannot be called on the
production root. It exists solely to exercise the shared post-account stages.
"""
import hashlib,json
from pathlib import Path
import numpy as np
import receipt4b
from cross_keys import KEYS
from initial_stage_handlers4b import once,read

REL='receipts/annual/ALL_VERIFIED.json'
def _root(root):
 p=Path(root).resolve(strict=True);production=(Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase4b_20261225T084552Z').resolve(strict=True)
 if production/'tmp' not in p.parents or receipt4b._scope(p)!='synthetic':raise ValueError('synthetic lock requires marked fixture beneath run/tmp')
 return p

def _records(root,design):
 root=_root(root);records=[]
 if receipt4b.sha(root/'DESIGN_FROZEN.json')!=design:raise ValueError('fixture design mismatch')
 for k in KEYS:
  if k.inherited:
   folder=root/'synthetic_parent/cells'/k.upstream/'accounts'/k.policy.replace('|','_')
   forecast=root/'synthetic_parent/forecasts'/k.upstream/'COMMIT.json';m=read(folder/'COMMIT.json')
   if m.get('status')!='pass_synthetic_inherited' or m.get('scope')!='synthetic-only' or m.get('key')!=k.name:raise ValueError('synthetic inherited key')
   origin='4a'
  else:
   folder=root/'accounts'/k.name;forecast=root/'forecasts'/k.name/'COMMIT.json';m=read(folder/'COMMIT.json');f=read(forecast)
   if m.get('status')!='pass' or m.get('pilot') is not False or m.get('spec',{}).get('key')!=k.name or m['spec'].get('design_sha256')!=design or m['spec'].get('forecast_commit_sha256')!=receipt4b.sha(forecast):raise ValueError('synthetic new account key')
   if f.get('status')!='pass' or f.get('spec',{}).get('key')!=k.name or f.get('E_labels_accessed') is not False:raise ValueError('synthetic new forecast')
   for name,field in (('forecast.npz','forecast_sha256'),('calibration.json','calibration_sha256')):
    if receipt4b.sha(forecast.parent/name)!=f[field]:raise ValueError('synthetic forecast mismatch')
   model=root/'models'/k.name/'COMMIT.json';g=read(model)
   if g.get('status')!='selected' or g.get('key')!=k.name or receipt4b.sha(model)!=f['spec']['model_commit_sha256'] or receipt4b.sha(model.parent/'selected.npz')!=g['selected_sha256']:raise ValueError('synthetic gate mismatch')
   origin='4b'
  ap=folder/'account.npz'
  if receipt4b.sha(ap)!=m['sha256']:raise ValueError('synthetic account bytes')
  with np.load(ap,allow_pickle=False) as z:
   daily=z['daily'];ext=z['extrema'];days=366 if k.year==2024 else 365
   if daily.dtype!=np.float64 or daily.shape!=(days,) or not np.isfinite(daily).all() or ext.dtype!=np.float64 or ext.shape!=(5,) or not np.isfinite(ext).all() or abs(float(np.prod(1+daily))-ext[2])>2e-10:raise ValueError('synthetic account economics')
  records.append({'key':k.name,'origin':origin,'account_commit_sha256':receipt4b.sha(folder/'COMMIT.json'),'account_sha256':receipt4b.sha(ap),'forecast_commit_sha256':receipt4b.sha(forecast),'days':days})
 return records

def verify(root,design):
 root=_root(root);p=read(root/REL)
 if p.get('schema')!='phase4b-synthetic-annual-lock-v1' or p.get('scope')!='synthetic-only' or p.get('status')!='verified' or p.get('design_sha256')!=design or p.get('counts')!={'accounts':108,'inherited':36,'new':72,'daily':39456}:raise ValueError('invalid synthetic annual lock')
 if p.get('records')!=_records(root,design):raise ValueError('synthetic annual artifacts changed')
 return {'sha256':receipt4b.sha(root/REL),'design_sha256':design,'counts':p['counts']}

def write(root,design,*,guard,audit_account):
 root=_root(root)
 if not callable(guard) or guard() is not True or not callable(audit_account):raise RuntimeError('fixture guard and audit required')
 records=_records(root,design)
 if len(records)!=108 or sum(r['origin']=='4a' for r in records)!=36 or sum(r['days'] for r in records)!=39456:raise ValueError('synthetic annual count')
 for k in KEYS:
  if guard() is not True or audit_account(k) is not True:raise ValueError('synthetic independent audit failed '+k.name)
 once(root/REL,{'schema':'phase4b-synthetic-annual-lock-v1','scope':'synthetic-only','status':'verified','design_sha256':design,'counts':{'accounts':108,'inherited':36,'new':72,'daily':39456},'records':records})
 return verify(root,design)
