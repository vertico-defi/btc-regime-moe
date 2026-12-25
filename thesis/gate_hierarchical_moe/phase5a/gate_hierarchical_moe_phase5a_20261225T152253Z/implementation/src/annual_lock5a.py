"""Fail-closed 108-account attestation before reading any E outcome label."""
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import hmmfit5a
from keys5a import KEYS

REL='receipts/annual/ALL_VERIFIED.json'
def _read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing receipt '+str(p))
 return json.loads(p.read_text())

def _records(root,design,guard):
 root=Path(root).resolve(strict=True);base=root.parent;p4a=base/'gate_hierarchical_moe_phase4a_20261224T143203Z';p4b=base/'gate_hierarchical_moe_phase4b_20261225T084552Z';mapped={r['key']:r for r in _read(root/'receipts/control_sources.json')['mapped']};records=[]
 if len(mapped)!=54 or hmmfit5a.sha(root/'DESIGN_FROZEN.json')!=design:raise ValueError('annual lock source/design')
 for k in KEYS:
  if guard() is not True:raise RuntimeError('lost resource guard')
  if k.inherited:
   ref=mapped[k.name];p=p4a/'cells'/f'fold{k.fold}_seed{k.e}'/'accounts'/f'X1_{k.arm}_p20' if k.source=='4a' else p4b/'accounts'/k.name
   marker=p/'COMMIT.json';forecast=p4a/'forecasts'/f'fold{k.fold}_seed{k.e}'/'COMMIT.json' if k.source=='4a' else p4b/'forecasts'/k.name/'COMMIT.json'
   audit=root/'receipts/inherited_accounts'/(k.name+'.json');parity=root/'receipts/inherited_forecasts'/(k.name+'.json');a=_read(audit);v=_read(parity)
   if hmmfit5a.sha(marker)!=ref['account_commit_sha256'] or hmmfit5a.sha(forecast)!=ref['forecast_commit_sha256'] or hmmfit5a.sha(p/'account.npz')!=ref['account_sha256'] or a.get('status')!='pass_independent_account_audit' or a.get('key')!=k.name or a.get('account_sha256')!=ref['account_sha256'] or v.get('status')!='pass_exact_forecast' or v.get('key')!=k.name or a.get('forecast_parity_sha256')!=hmmfit5a.sha(parity):raise ValueError('inherited account audit mismatch '+k.name)
   origin=k.source;audits=[hmmfit5a.sha(audit),hmmfit5a.sha(parity)]
  else:
   p=root/'accounts'/k.name;marker=p/'COMMIT.json';forecast=root/'forecasts'/k.name/'COMMIT.json';a=_read(marker);f=_read(forecast)
   spec=a.get('spec',{});lo=int(datetime(k.year,1,1,tzinfo=timezone.utc).timestamp()*1000);end=int(datetime(k.year+1,1,1,tzinfo=timezone.utc).timestamp()*1000);fingerprint=hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
   if a.get('status')!='pass' or a.get('pilot') is not False or spec.get('key')!=k.name or spec.get('design_sha256')!=design or spec.get('forecast_commit_sha256')!=hmmfit5a.sha(forecast) or spec.get('lo')!=lo or spec.get('end')!=end or spec.get('annual_guard_end')!=end or spec.get('screen')!='p20' or a.get('fingerprint')!=fingerprint or a.get('sha256')!=hmmfit5a.sha(p/'account.npz') or f.get('status')!='pass' or f.get('E_labels_accessed') is not False or f.get('spec',{}).get('key')!=k.name:raise ValueError('new annual account mismatch '+k.name)
   fdir=forecast.parent
   if hmmfit5a.sha(fdir/'forecast.npz')!=f.get('forecast_sha256') or hmmfit5a.sha(fdir/'calibration.json')!=f.get('calibration_sha256'):raise ValueError('forecast dependency mismatch '+k.name)
   model=root/'models'/k.name/'COMMIT.json';m=_read(model)
   if hmmfit5a.sha(model)!=f['spec']['model_commit_sha256'] or m.get('status')!='selected' or m.get('key')!=k.name or hmmfit5a.sha(model.parent/'selected.npz')!=m.get('selected_sha256'):raise ValueError('new gate dependency mismatch '+k.name)
   origin='5a';audits=[]
  with np.load(p/'account.npz',allow_pickle=False) as z:daily=z['daily'];ext=z['extrema']
  days=366 if k.year==2024 else 365
  if daily.dtype!=np.float64 or daily.shape!=(days,) or ext.dtype!=np.float64 or ext.shape!=(5,) or not np.isfinite(daily).all() or not np.isfinite(ext).all() or np.any(daily<=-1) or abs(float(np.prod(1+daily))-ext[2])>2e-10:raise ValueError('daily accounting mismatch '+k.name)
  records.append({'key':k.name,'origin':origin,'account_commit_sha256':hmmfit5a.sha(marker),'account_sha256':hmmfit5a.sha(p/'account.npz'),'forecast_commit_sha256':hmmfit5a.sha(forecast),'audits':audits,'days':days})
 return records

def verify(root,design,guard):
 root=Path(root).resolve(strict=True);p=_read(root/REL)
 if p.get('schema')!='phase5a-annual-lock-v1' or p.get('status')!='verified' or p.get('design_sha256')!=design or p.get('counts')!={'accounts':108,'inherited':54,'new':54,'daily':39456}:raise ValueError('invalid annual lock')
 if p['records']!=_records(root,design,guard):raise ValueError('annual lock dependencies changed')
 return {'sha256':hmmfit5a.sha(root/REL),'design_sha256':design,'counts':p['counts']}

def write(root,design,guard,audit_account):
 root=Path(root).resolve(strict=True)
 if guard() is not True or not callable(audit_account):raise RuntimeError('guarded independent audit required')
 records=_records(root,design,guard)
 if len(records)!=108 or sum(r['origin']=='5a' for r in records)!=54 or sum(r['days'] for r in records)!=39456:raise ValueError('annual inventory mismatch')
 for k in KEYS:
  if guard() is not True or audit_account(k) is not True:raise ValueError('independent audit failed '+k.name)
 payload={'schema':'phase5a-annual-lock-v1','status':'verified','design_sha256':design,'counts':{'accounts':108,'inherited':54,'new':54,'daily':39456},'records':records}
 hmmfit5a._write_once(root/REL,(json.dumps(payload,sort_keys=True,allow_nan=False)+'\n').encode());return verify(root,design,guard)
