"""Freeze production only after the actual pilot, recovery and disk budget."""
import json,math,shutil
from pathlib import Path
import fit_stage5b,store5b
GIB=1024**3
INVENTORY={'expert_fits':18,'allocation_fits':6,'calibrations':36,'new_annual_accounts':108,'inherited_annual_accounts':18,'annual_accounts':126,'linked_accounts':42,'daily_returns':46032,'contrasts':11,'intervals':33}
def _read(p):
 p=Path(p).absolute()
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing production configuration input')
 return json.loads(p.read_text())
class Config:
 def __init__(self,root,guard,core,recovery):self.root=Path(root).resolve(strict=True);self.guard=guard;self.core=core;self.recovery=recovery
 def run(self):
  if self.guard() is not True:raise RuntimeError('lost resource guard')
  self.core.fits._verify_design();design=self.core.fits.design_sha;pilot=_read(self.root/'pilot/INTEGRATED_VERIFIED.json');prefix=_read(self.root/'pilot/PREFIX_VERIFIED.json');inspection=_read(self.root/'pilot/INSPECTION_VERIFIED.json');recovery=self.recovery.run()
  if pilot.get('status')!='pass_real_integrated_pilot' or pilot.get('design_sha256')!=design or pilot.get('policy_count')!=14 or pilot.get('prefix_sha256')!=fit_stage5b.bytes_sha(self.root/'pilot/PREFIX_VERIFIED.json') or pilot.get('inspection_sha256')!=fit_stage5b.bytes_sha(self.root/'pilot/INSPECTION_VERIFIED.json') or prefix.get('status')!='pass_pilot_prefixes' or inspection.get('status')!='pass_pilot_inspector' or inspection.get('reserved_timestamp_rejected') is not True or recovery.get('status')!='pass_real_recovery' or recovery.get('design_sha256')!=design or recovery.get('corrupted_commit_rejected') is not True or set(recovery.get('operations',{}))!={'expert','allocation','replay'}:raise ValueError('incomplete pilot or recovery')
  days=pilot['days'];samples=[(self.root/'pilot/accounts'/key/'arrays.npz').stat().st_size for key in prefix['account_commit_sha256']];forecast=(self.root/'forecasts/fold1_e42/arrays.npz').stat().st_size
  if len(samples)!=14 or days<7 or forecast<=0 or not samples:raise ValueError('pilot storage samples')
  projection=8*forecast*2+108*max(samples)*math.ceil(366/days)*2+2*GIB;budget=_read(self.root/'space_budget.json');reserve=budget['reserve_bytes'];free=shutil.disk_usage(self.root).free;path=self.root/'pilot/STORAGE_BUDGET.json'
  if path.exists():
   storage=_read(path)
   if storage.get('design_sha256')!=design or storage.get('pilot_sha256')!=fit_stage5b.bytes_sha(self.root/'pilot/INTEGRATED_VERIFIED.json') or storage.get('remaining_peak_projection_bytes')!=projection or storage.get('reserve_bytes')!=reserve:raise ValueError('storage projection changed')
  else:
   if free<reserve+6*GIB+projection:raise RuntimeError('insufficient protected disk headroom for projected production')
   storage={'status':'pass_pilot_measured_storage_budget','design_sha256':design,'pilot_sha256':fit_stage5b.bytes_sha(self.root/'pilot/INTEGRATED_VERIFIED.json'),'pilot_days':days,'largest_pilot_account_bytes':max(samples),'pilot_forecast_bytes':forecast,'remaining_peak_projection_bytes':projection,'reserve_bytes':reserve,'additional_guard_headroom_bytes':6*GIB,'available_bytes_at_freeze':free};store5b.put_once(path,store5b.encode(storage))
  if free<reserve+6*GIB:raise RuntimeError('protected disk reserve reached')
  value={'status':'frozen_complete','design_sha256':design,'pilot_sha256':fit_stage5b.bytes_sha(self.root/'pilot/INTEGRATED_VERIFIED.json'),'recovery_sha256':fit_stage5b.bytes_sha(self.root/'pilot/RECOVERY_VERIFIED.json'),'storage_budget_sha256':fit_stage5b.bytes_sha(path),'inventory':INVENTORY,'screen':'p20','costs':0,'reserved_start_ms':1767225600000,'upstream_seeds':[42,43,44],'gate_seed_axis':False}
  store5b.put_once(self.root/'CONFIG_FROZEN.json',store5b.encode(value));return value
