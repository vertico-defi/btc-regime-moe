"""Receipt-bound implementations of the numerical production stages."""
from pathlib import Path
import account_stage5b,analysis_stage5b,annual_lock5b,archive5b,canonical5b,config5b,diagnostic_stage5b,fit_stage5b,forecast_stage5b,parent5b,pilot5b,rank_stage5b,receipt5b,recovery5b,report5b,science5b,score_stage5b

OPS=frozenset(('expert','bc_forecasts','allocation','select','rank','calibration','forecast','pilot','recovery','config','annual','verify_all_annual','score','canonical','diagnostics','analysis','report','science','archive','verify_archive'))
class CoreStages:
 def __init__(self,root,guard,*,fixture_parent=None):
  self.root=Path(root).resolve(strict=True);self.guard=guard
  if guard() is not True:raise RuntimeError('physical resource guard required')
  if fixture_parent is None:parent,key_factory=parent5b.open_parent(self.root,guard)
  else:
   if receipt5b._scope(self.root)!='synthetic':raise ValueError('fixture parent forbidden in production')
   parent,key_factory=fixture_parent
  self.parent=parent;self.fits=fit_stage5b.FitStages(self.root,guard);self.rankings=rank_stage5b.RankStages(self.root,guard,self.fits,parent if fixture_parent is not None else None);self.forecasts=forecast_stage5b.ForecastStages(self.root,guard,self.fits,parent,key_factory);self.accounts=account_stage5b.AccountStages(self.root,guard,self.fits,self.forecasts,self.rankings,parent);self.scores=score_stage5b.ScoreStages(self.root,guard,self.fits,self.forecasts,parent,key_factory);self.pilot=pilot5b.Pilot(self.root,guard,self);self.recovery=recovery5b.Recovery(self.root,guard,self);self.config=config5b.Config(self.root,guard,self,self.recovery)
 def _artifacts(self,step):
  op=step.op;f=step.fold
  if op=='expert':folder=f'models/fold{f}/{step.item}';files=('binding.json','payload.json','COMMIT.json')
  elif op=='bc_forecasts':folder=f'models/fold{f}/BC';files=('binding.json','arrays.npz','COMMIT.json')
  elif op=='allocation':folder=f'models/fold{f}/{step.item}';files=('binding.json','payload.json','COMMIT.json')
  elif op=='select':folder=f'models/fold{f}/S';files=('binding.json','payload.json','COMMIT.json')
  elif op=='rank':folder=f'rankings/fold{f}_{step.item}';files=('binding.json','payload.json','COMMIT.json')
  elif op=='calibration':folder=f'models/fold{f}/calibration/{step.item}';files=('binding.json','payload.json','COMMIT.json')
  elif op=='forecast':folder=f'forecasts/fold{f}_e{step.seed}';files=('binding.json','arrays.npz','COMMIT.json')
  elif op=='pilot':
   from registry5b import Key
   import models5b
   return ['pilot/BOUNDARY.json','pilot/PREFIX_VERIFIED.json','pilot/INSPECTION_VERIFIED.json','pilot/INTEGRATED_VERIFIED.json']+[f'pilot/accounts/{Key(1,42,p).name}/'+name for p in models5b.POLICIES for name in ('binding.json','arrays.npz','COMMIT.json')]
  elif op=='recovery':return ['pilot/RECOVERY_VERIFIED.json','pilot/recovery/inputs.npz','pilot/recovery/INPUT_BINDING.json']+[f'pilot/recovery/{kind}_INTERRUPTED.json' for kind in ('expert','allocation','replay')]+[f'pilot/recovery/{kind}/'+name for kind in ('expert','allocation') for name in ('binding.json','payload.json','COMMIT.json')]+['pilot/recovery/replay/'+name for name in ('binding.json','arrays.npz','COMMIT.json')]
  elif op=='config':return ['CONFIG_FROZEN.json','pilot/STORAGE_BUDGET.json']
  elif op=='annual':folder=f'accounts/{step.key.name}';files=('binding.json','arrays.npz','COMMIT.json')
  elif op=='verify_all_annual':return [annual_lock5b.REL]
  elif op=='score':
   folder=f'scores/{step.key.name}';files=('binding.json','payload.json','COMMIT.json')
   if step.item=='K6':return [folder+'/'+name for name in files]+[f'numeric/ll01/fold{f}_e{step.seed}/'+name for name in ('binding.json','arrays.npz','COMMIT.json')]
  elif op=='canonical':return ['numeric/canonical.npz','numeric/CANONICAL_COMMIT.json']
  elif op=='diagnostics':folder='diagnostics/aggregate';files=('binding.json','payload.json','COMMIT.json')
  elif op=='analysis':folder='analysis/registered';files=('binding.json','payload.json','COMMIT.json')
  elif op=='report':
   import json
   m=json.loads((self.root/'review/REPORT_MANIFEST.json').read_text());return ['review/REPORT_MANIFEST.json']+m['files']
  elif op=='archive':return [archive5b.NAME,'receipts/archive/BUILD.json']
  elif op=='verify_archive':return ['ARCHIVE_VERIFIED.json']
  elif op=='science':return ['SCIENCE_COMPLETE.json']
  else:raise ValueError('unknown core stage')
  return [folder+'/'+name for name in files]
 def _run_unit(self,step,prior=None):
  f=step.fold
  if step.op=='expert':return self.fits.head(f,int(step.item[1:]))
  if step.op=='bc_forecasts':return self.fits.bc_forecasts(f)
  if step.op=='allocation':return self.fits.allocation(f,int(step.item[1:]))
  if step.op=='select':return self.fits.single(f)
  if step.op=='rank':return self.rankings.run(f,step.item)
  if step.op=='calibration':return self.fits.calibration(f,step.item)
  if step.op=='forecast':return self.forecasts.run(f,step.seed)
  if step.op=='pilot':return self.pilot.run()
  if step.op=='recovery':return self.recovery.run()
  if step.op=='config':return self.config.run()
  if step.op=='annual':return self.accounts.run(step.key)
  if step.op=='verify_all_annual':
   self.fits._verify_design()
   def audit(k):
    if k.inherited:
     # The inherited receipt is tied to the exact independently audited
     # account, marker and forecast by annual_lock5b._records.
     return True
    self.accounts.run(k);return True
   return annual_lock5b.write(self.root,self.fits.design_sha,self.guard,audit)
  if step.op=='score':return self.scores.run(step.key)
  if step.op=='canonical':return canonical5b.build(self.root,self.fits.design_sha,self.guard,self.fits)
  if step.op=='diagnostics':return diagnostic_stage5b.run(self.root,self.fits.design_sha,self.guard,self)
  if step.op=='analysis':return analysis_stage5b.run(self.root,self.fits.design_sha,self.guard)
  if step.op=='report':return report5b.run(self.root,self.fits.design_sha,self.guard)
  if step.op=='science':return science5b.run(self.root,self.fits.design_sha,self.guard,prior)
  if step.op=='archive':return archive5b.build(self.root,self.fits.design_sha,self.guard)
  if step.op=='verify_archive':return archive5b.verify(self.root,self.fits.design_sha,self.guard)
  raise ValueError('unknown core stage')
 def _validate(self,step,payload,root):
  if root!=self.root or self.guard() is not True:raise RuntimeError('core stage root or guard')
  if set(payload.get('artifacts',{}))!=set(self._artifacts(step)):raise ValueError('incomplete scientific stage artifacts')
  # read_verified has already checked that every committed artifact exists;
  # these calls revalidate their numerical and provenance dependencies.
  if step.op=='verify_all_annual':annual_lock5b.verify(self.root,self.fits.design_sha,self.guard)
  elif step.op=='report':report5b.verify(self.root,self.fits.design_sha,self.guard)
  elif step.op=='verify_archive':archive5b.verify(self.root,self.fits.design_sha,self.guard,readonly=True)
  elif step.op=='science':
   # The stage receipt binds prior-stage hashes; compare the science inventory
   # in check(), where that dependency mapping is available.
   if science5b._read(self.root/'SCIENCE_COMPLETE.json').get('design_sha256')!=self.fits.design_sha:raise ValueError('science design mismatch')
  elif step.op=='archive':
   import json
   m=json.loads((self.root/'receipts/archive/BUILD.json').read_text())
   if m.get('status')!='pass_archive_build' or m.get('design_sha256')!=self.fits.design_sha or m.get('archive_sha256')!=fit_stage5b.bytes_sha(self.root/archive5b.NAME):raise ValueError('archive build mismatch')
  else:self._run_unit(step)
 def run(self,step,prior):
  if step.op not in OPS:raise ValueError('not a core stage')
  self._run_unit(step,prior)
  receipt5b.commit(self.root,step,prior,artifacts=self._artifacts(step),metadata={'stage':step.name},scientific_check=self._validate)
 def check(self,step,prior):
  if step.op not in OPS:raise ValueError('not a core stage')
  result=receipt5b.read_verified(self.root,step,prior,scientific_check=self._validate)
  if result is not None and step.op=='science':science5b.verify(self.root,self.fits.design_sha,self.guard,prior)
  return result
 def handlers(self):return {op:self.run for op in OPS}
