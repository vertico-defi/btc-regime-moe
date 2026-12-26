"""One restartable new annual account using the frozen historical simulator."""
import hashlib,json
from pathlib import Path
import numpy as np
import fit_stage5b,models5b,replay5b,store5b
from registry5b import Key

def _digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def _read(path):
 path=Path(path).absolute()
 if path.is_symlink() or path.resolve()!=path or not path.is_file():raise ValueError('unsafe/missing production evidence')
 return json.loads(path.read_text())
def production_config(root,design_sha):
 root=Path(root);config=_read(root/'CONFIG_FROZEN.json');pilot=_read(root/'pilot/INTEGRATED_VERIFIED.json');recovery=_read(root/'pilot/RECOVERY_VERIFIED.json')
 expected={'expert_fits':18,'allocation_fits':6,'calibrations':36,'new_annual_accounts':108,'inherited_annual_accounts':18,'annual_accounts':126,'linked_accounts':42,'daily_returns':46032,'contrasts':11,'intervals':33}
 if config.get('status')!='frozen_complete' or config.get('design_sha256')!=design_sha or config.get('inventory')!=expected or config.get('screen')!='p20' or config.get('costs')!=0 or config.get('reserved_start_ms')!=1767225600000:raise ValueError('production configuration incomplete or changed')
 if config.get('pilot_sha256')!=fit_stage5b.bytes_sha(root/'pilot/INTEGRATED_VERIFIED.json') or config.get('recovery_sha256')!=fit_stage5b.bytes_sha(root/'pilot/RECOVERY_VERIFIED.json') or pilot.get('status')!='pass_real_integrated_pilot' or pilot.get('design_sha256')!=design_sha or pilot.get('policy_count')!=14 or recovery.get('status')!='pass_real_recovery' or recovery.get('design_sha256')!=design_sha:raise ValueError('complete pilot and recovery evidence required')
 storage=_read(root/'pilot/STORAGE_BUDGET.json')
 if config.get('storage_budget_sha256')!=fit_stage5b.bytes_sha(root/'pilot/STORAGE_BUDGET.json') or storage.get('status')!='pass_pilot_measured_storage_budget' or storage.get('design_sha256')!=design_sha:raise ValueError('pilot-measured storage budget required')
 return fit_stage5b.bytes_sha(root/'CONFIG_FROZEN.json')

class AccountStages:
 def __init__(self,root,guard,fits,forecasts,rankings,parent):
  self.root=Path(root).resolve(strict=True);self.guard=guard;self.fits=fits;self.forecasts=forecasts;self.rankings=rankings;self.parent=parent;self.cache=None;self.rank_cache={}
  if self.root!=fits.root or self.root!=forecasts.root or self.root!=rankings.root:raise ValueError('account dependency root mismatch')
 def run(self,key):
  if not isinstance(key,Key) or key.inherited:raise ValueError('registered new annual key required')
  if self.guard() is not True:raise RuntimeError('lost resource guard')
  self.fits._verify_design();config_sha=production_config(self.root,self.fits.design_sha)
  if key.fold not in self.rank_cache:
   for window in ('short','broad'):self.rankings.run(key.fold,window)
   self.rank_cache={key.fold:{str(p):fit_stage5b.bytes_sha(p) for window in ('short','broad') for p in (self.root/'rankings'/f'fold{key.fold}_{window}').glob('*.json')}}
   if len(self.rank_cache[key.fold])!=6:raise ValueError('incomplete ranking commitments')
  for path,digest in self.rank_cache[key.fold].items():
   if fit_stage5b.bytes_sha(Path(path))!=digest:raise ValueError('ranking evidence changed during replay')
  ident=(key.fold,key.seed)
  forecast_marker=self.root/'forecasts'/f'fold{key.fold}_e{key.seed}'/'COMMIT.json'
  if self.cache is None or self.cache[0]!=ident:
   stream=self.forecasts.run(*ident);self.cache=(ident,stream,fit_stage5b.bytes_sha(forecast_marker))
  stream=self.cache[1];t=stream['timestamp'];b=stream['breakout'];p=stream['policies'][:,models5b.POLICIES.index(key.policy)]
  forecast_sha=fit_stage5b.bytes_sha(forecast_marker)
  if forecast_sha!=self.cache[2]:raise ValueError('cached forecast commitment changed')
  grid,identity,hashes,exact,simulator=self.parent.market(key.fold);lo,end,guard_end=replay5b._bounds(key,None)
  if set(hashes)!={f'{key.year}-{m:02}' for m in range(1,13)}:raise ValueError('annual grid source inventory')
  binding={'key':key.name,'design_sha256':self.fits.design_sha,'config_sha256':config_sha,'forecast_commit_sha256':forecast_sha,'timestamp_sha256':_digest(t),'breakout_sha256':_digest(b),'direction_sha256':_digest(p),'grid_month_hashes':hashes,'grid_source_identity':list(identity),'lo':lo,'end':end,'annual_guard_end':guard_end,'screen':'p20','costs':0}
  folder=self.root/'accounts'/key.name;out=store5b.verify_arrays(folder,'annual_account',key.name,binding)
  if out is None:
   out=replay5b.replay(key,t,b,p,grid,exact,simulator)
   if set(out)==set(replay5b.FIELDS)|{'terminal'}:out={k:out[k] for k in replay5b.FIELDS}
   if set(out)!=set(replay5b.FIELDS) or any(np.asarray(v).dtype.hasobject for v in out.values()):raise ValueError('account schema')
   replay5b.validate(key,t,b,p,grid,exact,out)
   if self.guard() is not True:raise RuntimeError('lost resource guard')
   store5b.commit_arrays(folder,'annual_account',key.name,binding,out,compress=True);saved=store5b.verify_arrays(folder,'annual_account',key.name,binding);replay5b.compare_recovery(out,saved);out=saved
  replay5b.validate(key,t,b,p,grid,exact,out)
  if fit_stage5b.bytes_sha(forecast_marker)!=forecast_sha:raise ValueError('forecast commitment changed during replay')
  return out
