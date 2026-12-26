"""Lock all independently checked annual accounts before E-label access."""
import json
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import account_stage5b,fit_stage5b,store5b
from registry5b import KEYS

REL='receipts/annual/ALL_VERIFIED.json'
COUNTS={'accounts':126,'inherited':18,'new':108,'daily':46032}
def _read(p):
 p=Path(p).absolute()
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing annual evidence')
 return json.loads(p.read_text())
def _records(root,design,guard):
 root=Path(root).resolve(strict=True);p4a=root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';summary=_read(root/'receipts/legacy_accounts.json');records=[];config_sha=account_stage5b.production_config(root,design)
 import receipt5b
 fixture=receipt5b._scope(root)=='synthetic'
 if summary.get('status')!='pass_18_inherited_accounts' or summary.get('accounts')!=18 or fit_stage5b.bytes_sha(root/'DESIGN_FROZEN.json')!=design:raise ValueError('invalid annual source/design')
 for key in KEYS:
  if guard() is not True:raise RuntimeError('lost resource guard')
  if key.inherited:
   audit=root/'receipts/legacy'/f'{key.name}.json';a=_read(audit)
   if fixture:
    directory=root/'synthetic_parent/accounts'/key.name;file=directory/'arrays.npz';forecast=root/'synthetic_parent/forecasts'/f'fold{key.fold}_e{key.seed}.npz'
   else:
    directory=p4a/'cells'/f'fold{key.fold}_seed{key.seed}'/'accounts'/('X1_F_p20' if key.policy=='OP' else 'X3_F_p20');file=directory/'account.npz';forecast=p4a/'forecasts'/f'fold{key.fold}_seed{key.seed}'/'COMMIT.json'
   marker=directory/'COMMIT.json'
   expected_status='pass_synthetic_inherited_audit' if fixture else 'pass_inherited_account_audit'
   execution_ok=(a.get('synthetic_simulation_executed') is True if fixture else a.get('no_replay_executed') is True)
   if summary['receipts'].get(key.name)!=fit_stage5b.bytes_sha(audit) or a.get('status')!=expected_status or a.get('key')!=key.name or not execution_ok or a.get('account_commit_sha256')!=fit_stage5b.bytes_sha(marker) or a.get('account_sha256')!=fit_stage5b.bytes_sha(file) or a.get('forecast_commit_sha256')!=fit_stage5b.bytes_sha(forecast):raise ValueError('inherited account audit mismatch '+key.name)
   if fixture:
    binding=_read(directory/'binding.json');value=store5b.verify_arrays(directory,'fixture_inherited',key.name,binding)
    if value is None or binding.get('scope')!='synthetic-only':raise ValueError('synthetic control commitment')
    daily=value['daily'];ext=value['extrema']
   else:
    with np.load(file,allow_pickle=False) as z:daily=z['daily'];ext=z['extrema']
   origin='inherited';audit_sha=fit_stage5b.bytes_sha(audit)
  else:
   directory=root/'accounts'/key.name;marker=directory/'COMMIT.json';file=directory/'arrays.npz';forecast=root/'forecasts'/f'fold{key.fold}_e{key.seed}'/'COMMIT.json';binding=_read(directory/'binding.json');lo=int(datetime(key.year,1,1,tzinfo=timezone.utc).timestamp()*1000);end=int(datetime(key.year+1,1,1,tzinfo=timezone.utc).timestamp()*1000)
   if binding.get('key')!=key.name or binding.get('design_sha256')!=design or binding.get('config_sha256')!=config_sha or binding.get('forecast_commit_sha256')!=fit_stage5b.bytes_sha(forecast) or (binding.get('lo'),binding.get('end'),binding.get('annual_guard_end'))!=(lo,end,end) or binding.get('screen')!='p20' or binding.get('costs')!=0:raise ValueError('new annual dependency mismatch '+key.name)
   out=store5b.verify_arrays(directory,'annual_account',key.name,binding)
   if out is None:raise ValueError('uncommitted annual account '+key.name)
   daily=out['daily'];ext=out['extrema'];origin='new';audit_sha=None
  days=366 if key.year==2024 else 365
  if daily.dtype!=np.float64 or daily.shape!=(days,) or ext.dtype!=np.float64 or ext.shape!=(5,) or not np.isfinite(daily).all() or not np.isfinite(ext).all() or np.any(daily<=-1) or abs(float(np.prod(1+daily))-float(ext[2]))>2e-10:raise ValueError('annual accounting mismatch '+key.name)
  records.append({'key':key.name,'origin':origin,'account_commit_sha256':fit_stage5b.bytes_sha(marker),'account_sha256':fit_stage5b.bytes_sha(file),'forecast_commit_sha256':fit_stage5b.bytes_sha(forecast),'inherited_audit_sha256':audit_sha,'days':days})
 if len(records)!=126 or sum(r['origin']=='inherited' for r in records)!=18 or sum(r['days'] for r in records)!=46032:raise ValueError('annual inventory mismatch')
 return records

def verify(root,design,guard):
 root=Path(root).resolve(strict=True);p=_read(root/REL)
 if p.get('schema')!='phase5b-annual-lock-v1' or p.get('status')!='verified' or p.get('design_sha256')!=design or p.get('counts')!=COUNTS:raise ValueError('invalid annual lock')
 if p.get('records')!=_records(root,design,guard):raise ValueError('annual lock dependencies changed')
 return {'sha256':fit_stage5b.bytes_sha(root/REL),'design_sha256':design,'counts':COUNTS}

def write(root,design,guard,audit_account):
 root=Path(root).resolve(strict=True)
 if guard() is not True or not callable(audit_account):raise RuntimeError('guarded independent audit required')
 records=_records(root,design,guard)
 for key in KEYS:
  if guard() is not True or audit_account(key) is not True:raise ValueError('independent account audit failed '+key.name)
 value={'schema':'phase5b-annual-lock-v1','status':'verified','design_sha256':design,'counts':COUNTS,'records':records}
 store5b.put_once(root/REL,store5b.encode(value));return verify(root,design,guard)
